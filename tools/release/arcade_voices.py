#!/usr/bin/env python3
"""Arcade folder voices for the music select: "SIRIUS!", "LEVEL 12!", "FULL COMBO!".

  py arcade_voices.py CONTENTS MEGAMIX [--older ARCADE]

EMPRESS says a folder's name when it opens: folder voice n plays sound n of the music-select bank, which the game
builds from three files at boot (SLPM_552.21 file table 0x23c2f0: file 2, the pick of CUSTOMIZE's select music, file 3
to 37, then the voice bank of the navigator chosen there: file 39..42). The voice bank's slot k is sound 15 + k; the folder table 0x25d590
gives each of the game's folders its sound. The whole bank must end below the preview stream the select screen
loads at +0x4a9000 of the sound work area (0x13a630; the game stops otherwise), and its slots must be contiguous
(0x13eb50 counts them up to the first empty one: a bank with fewer slots than the others repeats its last).

The arcade has two narrators (CONTENTS/data/sound/system/0 and 1, syssd_category_voice_<name>.sd9): the current
version's and the previous one's, in whichever folder goes with the newest song list (arcade_import.system_folders).
This writes up to six variants of each navigator's bank to MEGAMIX/voices, which the launcher's "Folder voices" picks:
  0 EMPRESS   the game's own voices, and the current narrator's for styles newer than EMPRESS
  1, 2        the current or the previous narrator for every folder it has a voice for: styles, levels, alphabet,
              DJ levels, clear lamps, favourites, rival, no score (the game's own stay for the rest)
  3 SIRIUS    the SIRIUS arcade's narrator (--older), always used by SIRIUS PS2: its sys_voice.2dx. OLD VERSION has its ALL
              VERSION, which sounds nearly the same; folders it never names (FAVORITE, later styles, ..) are silent
  4 RESORT    the Resort Anthem arcade's (--older), always used by its PS2 game: from its sys_sound.ssp, as loud beside its
              music as in the arcade (resort_sounds.py); silent as SIRIUS's
  5 LINCLE    the Lincle arcade's, in the same way (lincle_sounds.py); a folder it never names opens with the arcade's sound for one
A PS2 game can have more than one narrator (HOME_NARRATORS): each has the bank of one of EMPRESS's navigators, so CUSTOMIZE's
CATEGORY VOICE chooses, and one bank is in memory at a time.
Newer styles take the same added slots in every variant. Voices are mono (in both channels: the game always plays two), silence and echo tails trimmed, at the
loudness of EMPRESS's own, at 32 to 20 kHz (most of EMPRESS's own are at 24): the best that
leaves room for them all, every ADPCM shift tried.
voices.txt, which the launcher reads:
  bank <variant> <file id> voices/<file>  the launcher puts the file at fresh sectors and points the file table there
  narrators <variant> <number>            of a PS2 game that has several, in the first banks
  style <style folder> <folder voice>     a newer style's added voice
  folder <arcade name> <folder voice>     a folder's that EMPRESS does not have (ReMOD's EX-HARD CLEAR, the PS2 games' FAILED), or DECIDES
"""
import argparse
import hashlib
import math
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import arcade_data as A  # noqa: E402
import folder_presentation as F  # noqa: E402
import keysound_bank as K  # noqa: E402
import select_music  # noqa: E402
import spu_adpcm as S  # noqa: E402
from title_colours import plain  # noqa: E402

TABLE_VA, LBA_BASE = 0x23c2f0, 0x1c7b1        # file table, and the sector its first 0x38 files count from
FOLDER_VOICES_VA = 0x25d590
BANK_IDS = (39, 40, 41, 42)
FIRST_SOUND = 15                               # sounds 1..15 come from the first two files
SYSTEM_BANK = 1994736                          # the first file; ours are never larger than EMPRESS's
SELECT_ROOM = 0x4a9000 - SYSTEM_BANK - select_music.LARGEST_BANK - 0x4000      # the voice bank's share of the work area, less a 16 KB margin
RATES = (32000, 24000, 22050, 20000)
TARGET_DB = 75.2                               # RMS (dB re 1) of EMPRESS's own voices, over their voiced part
QUIET = 64
TAIL_DB = {'0': 36, '1': 27, 'sirius': 30}     # an echo tail is cut this far below the voice's peak (the previous's long echoes
                                               # shorter, so all its voices fit in stereo), 36 for others...
WHOLE_DB = 90                                  # of a sound that is no voice
FADE = 0.03                                    # ...and faded out over this many seconds
HOMES = 'sirius', 'resort', 'lincle'                  # the narrators of the arcades that have a PS2 game
HOME_NARRATORS = {'resort': ('resort', 'resort_makino', 'resort_massive'), 'lincle': ('lincle', 'lincle_mirin', 'lincle_mitsuru')}      # of those with more
                                               # than one, the default first: at most as many as BANK_IDS; their names on the screen: resort_customize.py, lincle_customize.py
NARRATORS = '0', '1', *HOMES                   # the current narrator, the previous one
OLD = {'2dx1': '1st_style', '2dxss': 'substream', '2dx2': '2nd_style', '2dx3': '3rd_style', '2dx4': '4th_style',
       '2dx5': '5th_style', '2dx6': '6th_style', '2dx7': '7th_style', '2dx8': '8th_style', '2dx9': '9th_style',
       '2dx10': '10th_style', '2dxred': 'red', 'happy': 'happy_sky', 'dist': 'distorted', 'gold': 'gold',
       'troopers': 'dj_troopers', 'empress': 'empress'}
RENAMED = {'resort': 'resort_anthem'}
# EMPRESS's folders (as in its folder tables) and the arcade's voice for each; OLD VERSION, NO CLEAR (the arcade's FAILED is
# another folder), EMPRESS PLACE and SETTINGS have none
FOLDERS = {0: 'allver', 1: 'empress', **{3 + k: 'lv%d' % (k + 1) for k in range(12)},
           15: 'a2d', 16: 'e2h', 17: 'i2l', 18: 'm2p', 19: 'q2t', 20: 'u2z', 21: 'others',
           22: 'aaa', 23: 'aa', 24: 'a', 25: 'b', 26: 'c', 27: 'd', 28: 'e', 29: 'f',
           30: 'noplay', 31: 'full', 32: 'hard', 33: 'clear', 34: 'easy', 35: 'aeasy',
           37: 'favorite', 38: 'favorite', 39: 'rival', 40: 'rival', 41: 'noscore'}

SILENT = ''                                    # the name of a voice that is none
HOME_FOLDERS = {2: 'allver', 36: SILENT, 37: SILENT, 38: SILENT, 42: SILENT}     # OLD VERSION, NO CLEAR, FAVORITE, PARALLEL ROTATION
ADDED = 'exhard', 'failed'                     # folders EMPRESS has no voice for
DECIDES = tuple('decide%d' % n for n in range(5))      # not voices: a chosen song's sound in each of PARALLEL ROTATION's folders, SIRIUS's only
DECIDE_SECONDS, DECIDE_GAIN = 4.5, .695        # the song comes then; EMPRESS's own decide sound is as loud as SIRIUS's (26) at this

# sys_voice.2dx in its order; BEMANI, all of the alphabet, all levels, WEEKLY VOTE, MY BEST and LOCAL WIN have no folder here
SIRIUS_CALLS = ('2dx1', '2dxss', '2dx2', '2dx3', '2dx4', '2dx5', '2dx6', '2dx7', '2dx8', '2dx9', '2dx10', '2dxred', 'happy',
                'dist', 'gold', 'troopers', 'empress', 'sirius', *('lv%d' % n for n in range(1, 13)),
                'aaa', 'aa', 'a', 'b', 'c', 'd', 'e', 'f', 'a2d', 'e2h', 'i2l', 'm2p', 'q2t', 'u2z', 'others',
                '', '', '', 'allver', 'full', 'hard', 'easy', 'clear', 'failed', 'rival', '', 'noplay', 'noscore', 'aeasy', '', '')
AFTER_SIRIUS = SIRIUS_CALLS.index('sirius') + 1
RESORT_CALLS = (*SIRIUS_CALLS[:AFTER_SIRIUS], 'resort', *SIRIUS_CALLS[AFTER_SIRIUS:])
_FULL = RESORT_CALLS.index('full') + 1
LINCLE_CALLS = (*RESORT_CALLS[:AFTER_SIRIUS + 1], 'lincle', *RESORT_CALLS[AFTER_SIRIUS + 1:_FULL], 'exhard', *RESORT_CALLS[_FULL:])     # then BEGINNER, RANKING, RIVAL BEST, ALL CHARGE
OWN_CALLS = {name: (*of, n) for game, of in (('resort', (18, 'resort_sounds', RESORT_CALLS)), ('lincle', (19, 'lincle_sounds', LINCLE_CALLS)))
             for n, name in enumerate(HOME_NARRATORS[game])}     # older_sounds.version, .., which of its narrators


def rate_code(rate):
    """The key that plays a sample as recorded (note 60 = 48 kHz), rounded up, and 1/128 semitones back from it."""
    key = 60 - 12 * math.log2(rate / 48000)
    return math.ceil(key) << 8 | round((math.ceil(key) - key) * 128)


def arcade_name(style):
    style = plain(style)
    return {v: k for k, v in OLD.items()}.get(style) or {v: k for k, v in RENAMED.items()}.get(style) or style


def sources(contents):
    """{narrator: {arcade voice name: .sd9 path}}, the current narrator first."""
    import arcade_import
    folders = arcade_import.system_folders(contents)
    return {n: {f.stem[len('syssd_category_voice_'):]: f for f in sorted(folder.glob('syssd_category_voice_*.sd9'))}
                if folder else {} for n, folder in zip(NARRATORS, folders + [None] * len(NARRATORS))}


def calls(path, names):
    """{name: sound file} of a .2dx whose sounds are these."""
    data = Path(path).read_bytes()
    count = struct.unpack_from('<I', data, 0x14)[0]
    if count != len(names) or len(data) < 0x48 + 4 * count:
        raise ValueError('%s is not the expected file' % path)
    out = {}
    for name, at in zip(names, struct.unpack_from('<%dI' % count, data, 0x48)):
        magic, header, size = struct.unpack_from('<4s2I', data, at)
        if magic != b'2DX9':
            raise ValueError('%s holds no plain sounds' % path)
        out[name] = data[at + header:at + header + size]
    return out


def sirius_calls(older):
    """The SIRIUS arcade's narrator from the first folder given that has it, {} without one."""
    import older_sounds
    for folder in older:
        found = older_sounds.find(folder)
        path = found and found[2].with_name('sys_voice.2dx')
        if path and older_sounds.version(found[2]) == 17 and path.is_file():
            try:
                import sirius_sounds
                picks = {name: older_sounds.read(older_sounds.sound(found[2], n * sirius_sounds.PER_SOUND)) for name, n in zip(DECIDES, sirius_sounds.PICKS)}
                return {**calls(path, SIRIUS_CALLS), **picks, SILENT: None}
            except (ValueError, struct.error) as e:
                print("SIRIUS's folder voices left out: %s" % e)
    return {}


def home_calls(older, narrator):
    """(one of OWN_CALLS from the first folder given that has it, {} without one; its rows' volume)."""
    import importlib
    import older_sounds
    version, module, names, which = OWN_CALLS[narrator]
    for folder in older:
        found = older_sounds.find(folder)
        if found and older_sounds.version(found[2]) == version:
            try:
                sounds, silent, volume = importlib.import_module(module).narrator(found[2], which)
                return {**dict(zip(names, sounds)), SILENT: silent}, volume
            except (ValueError, struct.error) as e:
                print("%s's folder voices left out: %s" % (found[1], e))
    return {}, None


def version(contents):
    """The arcade version of CONTENTS (its newest song list's), or 0."""
    import arcade_import
    lists = arcade_import.music_lists(Path(contents))
    try:
        return max(A.read_music_data(f.read_bytes(), raw=True)['version'] for f in lists) if lists else 0
    except (OSError, ValueError, KeyError):
        return 0


def catalogue(contents):
    """[(voice name, [.sd9 of the current and the previous narrator, or None])] for listening: styles newest first,
    then EMPRESS's folders in its order, then any others."""
    import arcade_batch as B
    found = sources(contents)
    have = set().union(*found.values())
    styles = [arcade_name(folder) for _, (folder, _, _) in sorted(B.STYLES.items(), reverse=True)]
    known = list(dict.fromkeys(styles + list(FOLDERS.values())))
    order = [n for n in known if n in have] + sorted(have - set(known))
    return [(n, [found[k].get(n) for k in NARRATORS[:2]]) for n in order]


def pick_pcm(sound):
    """(rate, mono float samples) of one of DECIDES."""
    import numpy as np
    rate, a = A.pcm(sound[sound.find(b'RIFF'):])
    mono = a.astype(np.float64).mean(0)[:int(rate * DECIDE_SECONDS)] * DECIDE_GAIN
    fade = min(len(mono), rate // 2)
    mono[len(mono) - fade:] *= np.linspace(1, 0, fade)
    return rate, mono


def voice_pcm(sound, tail_db, levelled=True):
    """(rate, mono float samples) of a sound file or its bytes: silence and echo tail trimmed, at EMPRESS's loudness or,
    not levelled, as recorded."""
    import numpy as np
    data, sound = (sound, 'a voice') if isinstance(sound, bytes) else (Path(sound).read_bytes(), sound)
    at = data.find(b'RIFF')
    if at < 0:
        raise ValueError('%s holds no WAV' % sound)
    rate, a = A.pcm(data[at:])
    mono = a.astype(np.float64).mean(0)
    loud = np.nonzero(np.abs(mono) > QUIET)[0]
    if not len(loud):
        raise ValueError('%s is silent' % sound)
    mono = mono[loud[0]:loud[-1] + 1].copy()
    win = max(1, rate // 100)
    env = np.sqrt(np.add.reduceat(mono ** 2, np.arange(0, len(mono), win)) / win)
    peak = env.max()
    end = min(len(mono), (int(np.nonzero(env > peak * 10 ** (-tail_db / 20))[0][-1]) + 1) * win)
    if end < len(mono):
        fade = min(int(rate * FADE), end)
        mono = mono[:end]
        mono[end - fade:] *= np.linspace(1, 0, fade)
    if not levelled:
        return rate, mono
    voiced = np.repeat(env > peak / 10, win)[:len(mono)]
    rms = math.sqrt(float((mono[voiced] ** 2).mean()))
    return rate, mono * (10 ** (TARGET_DB / 20) / rms)


class Narrator:
    """One narrator's voices, each read once, and encoded once per rate it is used at. With a volume of their rows they are
    kept as recorded. SILENT may be a sound and how loud it is beside them."""

    def __init__(self, paths, tail_db, volume=None):
        self.paths, self.tail_db, self.volume, self.source, self.pcm, self.encoded = paths, tail_db, volume, {}, {}, {}

    def __contains__(self, name):
        return name in self.paths

    def samples(self, name, rate):
        import numpy as np
        if name == SILENT and not self.paths.get(name):
            return np.zeros(112, np.int16)
        if (name, rate) not in self.pcm:
            if name not in self.source:
                sound, gain = self.paths[name] if name == SILENT else (self.paths[name], 1)
                source, mono = pick_pcm(sound) if name in DECIDES else voice_pcm(sound, WHOLE_DB if name == SILENT else self.tail_db, self.volume is None)
                self.source[name] = source, mono * gain
            src, mono = self.source[name]
            self.pcm[name, rate] = np.clip(np.round(K.resample(mono[None], src, rate)[0]), -32768, 32767).astype(np.int16)
        return self.pcm[name, rate]

    def size(self, name, rate):
        return K.adpcm_bytes(len(self.samples(name, rate)))

    def frames(self, name, rate):
        """(plain ADPCM frames, length in ms)."""
        if (name, rate) not in self.encoded:
            pcm = self.samples(name, rate)
            self.encoded[name, rate] = (K.channel_frames(pcm, thorough=True), math.ceil(len(pcm) * 1000 / rate))
        return self.encoded[name, rate]


def extents(megamix):
    """{sector: (bytes, path)} of the player's files of the game (EMPRESS/base.txt)."""
    lines = (Path(megamix) / 'EMPRESS' / 'base.txt').read_text(encoding='utf-8').splitlines()
    return {int(p[1]): (int(p[3]), p[4]) for p in (line.split(None, 4) for line in lines) if len(p) == 5 and p[0] == 'E'}


def native_banks(megamix):
    """(exe, {file id: bank bytes}) of the game's voice banks, found through its file table and base.txt."""
    megamix = Path(megamix)
    exe = (megamix / 'EMPRESS' / 'SLPM_552.21').read_bytes()
    files, out = extents(megamix), {}
    for i in BANK_IDS:
        off, sectors, size = struct.unpack_from('<3I', exe, TABLE_VA - 0x100000 + 0x80 + i * 12)
        bytes_, rel = files.get(LBA_BASE + off, (None, None))
        if bytes_ != size:
            raise ValueError('voice bank %d not found in EMPRESS/base.txt' % i)
        data = (megamix / rel).read_bytes()
        K.read(data)
        out[i] = data
    return exe, out


def native_slots(exe, more=()):
    """{bank slot: arcade voice name} of the game's own folders and styles, with those of more."""
    table = struct.unpack_from('<60I', exe, FOLDER_VOICES_VA - 0x100000 + 0x80)
    slots = {table[k] - FIRST_SOUND: name for k, name in FOLDERS.items()}
    slots.update({v - FIRST_SOUND: arcade_name(s) for s, v in F.VOICES.items()})
    slots.update({table[k] - FIRST_SOUND: name for k, name in dict(more).items()})
    return slots


def last_slot(bank):
    return max(n for n in range(1, K.MAX_SLOT + 1) if bank[n * 16 + 3])


_parsed = {}


def parse(bank):
    if bank not in _parsed:
        _parsed[bank] = K.read(bank)
    return _parsed[bank]


def layout(bank, replace, voices):
    """(parsed bank, native samples still played, size of the new bank) with the slots in replace no longer playing
    theirs and voices of these sizes added."""
    parsed = parse(bank)
    used = {s['sample'] for n, s in parsed['slots'].items() if n not in replace}
    kept = [i for i in range(len(parsed['samples'])) if i in used]
    data = sum(parsed['samples'][i]['bytes'] * parsed['samples'][i]['channels'] for i in kept)
    data += sum(voices)
    return parsed, kept, K.TABLE + 16 + 16 * (len(kept) + len(voices)) + data


def assemble(bank, replace, append, first, voices, volume=None):
    """The bank with each slot in replace, and slots first, first + 1, ... from append, playing the voice named there,
    voices[name] = ((frames, ms), rate), at its row's volume or the one given. A voice is stored once, in both channels as the game always plays two;
    native samples nothing plays any more are dropped."""
    if first <= last_slot(bank) or first + len(append) - 1 > K.MAX_SLOT:
        raise ValueError('no room in the voice bank')
    parsed, kept, _ = layout(bank, replace, ())
    table = bytearray(bank[:K.TABLE])
    index = {old: new for new, old in enumerate(kept)}
    entries, data, stored = bytearray(), bytearray(), {}
    for old in kept:
        s = parsed['samples'][old]
        entries += struct.pack('<IIBBHI', len(data), s['bytes'], s['channels'], 0, s['rate_code'], 0)
        data += b''.join(s['frames'])

    def put(slot, name, template):
        (frames, ms), rate = voices[name]
        if name not in stored:
            stored[name] = len(entries) // 16
            entries.extend(struct.pack('<IIBBHI', len(data), len(frames), 2, 0, rate_code(rate), 0))
            data.extend(frames + frames)
        row = bytearray(template)
        struct.pack_into('<iBBH', row, 4, ms, row[8], row[9], stored[name])
        row[12] = row[12] if volume is None else volume
        table[slot * 16:slot * 16 + 16] = row

    for n, s in parsed['slots'].items():
        if n in replace:
            put(n, replace[n], bank[n * 16:n * 16 + 16])
        else:
            struct.pack_into('<H', table, n * 16 + 10, index[s['sample']])
    last = last_slot(bank)
    for n in range(last + 1, first):               # a bank with fewer slots than another: no gap before the added
        table[n * 16:n * 16 + 16] = table[last * 16:last * 16 + 16]
    for k, voice in enumerate(append):
        put(first + k, voice, struct.pack('<BBBBiBBHB3x', 0x50, 5, 0x81, 2, 0, 1, 0x7f, 0, 0x55))
    head = struct.pack('<4I', len(entries) // 16, len(data), *struct.unpack_from('<2I', bank, K.TABLE + 8))
    return bytes(table) + head + bytes(entries) + S.disguise(bytes(data), S.BANK_DELTA)


def fit(banks, replace, append, size_of):
    """(slots replaced, {voice: rate}) within SELECT_ROOM in every bank: every appended voice, then as many
    replacements as fit, at the best rates that hold them, the earlier voices at the higher of two. ValueError if the
    appended ones do not fit."""
    order = list(dict.fromkeys(list(append) + list(replace.values())))
    need = len(dict.fromkeys(append))
    for n in range(len(order), need - 1, -1):
        keys = order[:n]
        chosen = {s: k for s, k in replace.items() if k in keys}
        for better, worse in zip(RATES, RATES[1:]):
            for high in range(n, -1, -1):
                rates = {k: better if i < high else worse for i, k in enumerate(keys)}
                if all(size_of(b, chosen, rates) <= SELECT_ROOM for b in banks.values()):
                    return chosen, rates
    raise ValueError('the added voices do not fit')


def installed_styles(megamix):
    path = Path(megamix) / 'songs' / 'styles.txt'
    return [l.strip() for l in path.read_text(encoding='utf-8').splitlines() if l.strip() and not l.startswith('#')]


def build(contents, megamix, older=(), progress=print):
    """{variant: voices replaced or added}; the variants' banks and voices.txt go to MEGAMIX/voices."""
    megamix = Path(megamix)
    own_calls = {n: home_calls(older, n) for n in OWN_CALLS}
    found = {**sources(contents), 'sirius': sirius_calls(older), **{n: calls for n, (calls, _) in own_calls.items()}}
    if not any(found.values()):
        progress('no folder voices under %s/data/sound/system' % contents)
        return {}
    volumes = {n: volume for n, (_, volume) in own_calls.items()}
    narrators = {n: Narrator(calls, TAIL_DB.get(n, 36), volumes.get(n)) for n, calls in found.items()}
    exe, banks = native_banks(megamix)
    own = {n: native_slots(exe, HOME_FOLDERS if n in HOMES else ()) for n in NARRATORS}
    newer = [s for s in installed_styles(megamix)
             if plain(s) not in OLD.values() and any(arcade_name(s) in v for v in narrators.values())]
    first = 1 + max(last_slot(b) for b in banks.values())
    added = [arcade_name(s) for s in newer] + [n for n in (*ADDED, *DECIDES) if any(n in v for v in narrators.values())]

    def frames(key, rates):
        return narrators[key[0]].frames(key[1], rates[key])

    def size_of(bank, replace, rates):
        return layout(bank, replace, [narrators[k[0]].size(k[1], r) for k, r in rates.items()])[2]

    def appended(name, narrator, game):
        """Who says an added voice, which keeps its slot in every variant: another narrator when this one has none, in a PS2 game nobody."""
        others = NARRATORS if game not in HOMES and name not in DECIDES else ()
        return next(((n, name) for n in (narrator, *others) if name in narrators[n]), (narrator, SILENT))

    def banked(narrator, game, replacing, ids):
        """({file id: bank}, voices replaced, added and at which rates) of a narrator."""
        append = [appended(name, narrator, game) for name in added]
        replace = {s: (narrator, name) for s, name in sorted(own[game].items()) if replacing and name in narrators[narrator]}
        chosen, rates = fit({i: banks[i] for i in ids}, replace, append, size_of)
        voices = {k: (frames(k, rates), r) for k, r in rates.items()}
        return {i: assemble(banks[i], chosen, append, first, voices, narrators[narrator].volume) for i in ids}, replace, chosen, rates

    out = megamix / 'voices'
    out.mkdir(exist_ok=True)
    lines, written, done = [], set(), {}
    variants = [(0, NARRATORS[0], False)] + [(1 + k, n, True) for k, n in enumerate(NARRATORS) if found[n]]
    for variant, game, replacing in variants:
        several = HOME_NARRATORS.get(game, (game,))
        several, made = several if all(found[n] for n in several) else (game,), {}
        try:
            for k, narrator in enumerate(several):
                data, replace, chosen, rates = banked(narrator, game, replacing, BANK_IDS if len(several) == 1 else BANK_IDS[k:k + 1])
                made.update(data)
                used = ', '.join('%d at %d kHz' % (n, r // 1000) for r in RATES for n in [list(rates.values()).count(r)] if n)
                progress('folder voices %d%s: %d replaced, %d added (%s)%s' % (
                    variant, ' ' + narrator if len(several) > 1 else '', len(chosen), len(added), used,
                    '; no room for %d more, EMPRESS\'s stay' % (len(replace) - len(chosen)) if len(chosen) < len(replace) else ''))
        except ValueError as e:
            if not variant:
                raise
            progress('folder voices %d: %s' % (variant, e))
            continue
        done[variant] = len(chosen) + len(added)
        for i in BANK_IDS:
            data = made.get(i, made[BANK_IDS[0]])       # what nobody has cannot be chosen: the first's again
            name = '%d-%d-%s.bin' % (variant, i if i in made else BANK_IDS[0], hashlib.sha256(data).hexdigest()[:12])
            if not (out / name).is_file() or (out / name).read_bytes() != data:
                tmp = out / (name + '.tmp')
                tmp.write_bytes(data)
                tmp.replace(out / name)
            written.add(name)
            lines.append('bank %d %d voices/%s' % (variant, i, name))
        lines += ['narrators %d %d' % (variant, len(several))] * (len(several) > 1)
    lines += ['%s %d' % (what, FIRST_SOUND + first + k)
              for k, what in enumerate(['style ' + s for s in newer] + ['folder ' + n for n in added[len(newer):]])]
    tmp = out / 'voices.txt.tmp'
    tmp.write_text('\n'.join(lines) + '\n', encoding='utf-8', newline='\n')
    tmp.replace(out / 'voices.txt')
    for old in out.glob('*.bin'):
        if old.name not in written:
            old.unlink()
    return done


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('contents', type=Path, help="the arcade's contents folder")
    p.add_argument('megamix', type=Path, help='your MEGAMIX folder')
    p.add_argument('--older', type=Path, action='append', default=[], help="the SIRIUS, Resort Anthem or Lincle arcade's folder, for its narrator")
    a = p.parse_args(argv)
    build(a.contents, a.megamix, a.older)


if __name__ == '__main__':
    main()
