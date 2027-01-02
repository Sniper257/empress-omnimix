#!/usr/bin/env python3
"""Arcade menu music loops for the launcher's Select music choice.

  py select_music.py MEGAMIX [CONTENTS ...]

converts the wanted loops of each CONTENTS and of every arcade folder in MEGAMIX/music/sources.txt (other versions'
arcade data added in the Builder for their menu music alone: their songs are not imported).

Every menu loop of an arcade version the importer reads (CONTENTS/data/sound/system/<newest>/syssd_bgm_*.sd9: song select,
season, events, BPL, STEP UP ...; loops() lists them) can be a choice; MEGAMIX/music/wanted.txt says which
(`<style folder> <loop>` lines, the Builder's picker writes it; a version it does not name gives its song select
loop, TRACKS). Each becomes an EMPRESS menu stream that loops as the game's own do, its intro played once
(spu_adpcm.stream), as loud as EMPRESS's select music, in MEGAMIX/music/<style folder>/<loop>-<hash>.bin;
music/music.txt lists them as `select <file> <name>`, and a loop's decide jingle (decide_of) as `decide <loop file>
<bank file>`: EMPRESS's system bank (file 2, always loaded) with the jingle as its sound 3, the decide sound the game
plays when a mode or song is picked (jingle_bank). A menus' look with a system bank of its own (skins/menus/<look>/2.snd)
has that jingle in a copy of it, `decide/<look> <loop file> <bank file>` (look_banks). The launcher puts the chosen loop in the place of file 44, EMPRESS's
own select music, and that bank in the place of file 2; a loop without a jingle keeps EMPRESS's.

The SIRIUS, Resort Anthem and Lincle arcades' loops (older_sounds.py) are offered too; they are only numbered, so none
is taken until it is ticked.
"""
import argparse
import functools
import hashlib
import math
import struct
import sys
import wave
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import arcade_batch as B  # noqa: E402
import arcade_data as A  # noqa: E402
import older_sounds  # noqa: E402
import spu_adpcm as S  # noqa: E402

# each arcade version's song select loop, the first found: BISTROVER (28) to ZINRAI (34) name it default_l3 (l2 is the
# same loop with an intro, played first); an earlier version's name goes here once its data has been looked at
TRACKS = ('syssd_bgm_default_l3', 'syssd_bgm_default')
LOUDNESS = 4120          # EMPRESS's select music (file 44): RMS of its decoded samples x its volume 0x33 / 0x7f
LIST = 'music.txt'
WANTED = 'wanted.txt'
SOURCES = 'sources.txt'
NONE = '-'                # a wanted.txt line `<style folder> -`: none of that version's loops
LOOPS_MAX = 64            # as many as the launcher reads (main.c MUSIC_MAX)
NAME_MAX = 27             # the launcher's names (main.c musics[].name)
DECIDE = '_decide'        # a jingle after a pick
SELECT_DECIDE = 'syssd_music_decide_se'    # the song select loop's (TRACKS): the arcade's own song decide
LAYERS = ('_l0', '_l1', '_l2')             # the select loop's layers, and itself with its intro
FILE_TABLE, FILE_LBA0, EMPRESS_FILE = 0x23c2f0, 0x1c7b1, 44    # launcher/main.c: the game's file table, file 44
LARGEST_BANK = 287712     # of EMPRESS's files with the sound of a pick for one of her select musics (19)
SYSTEM_BANK, DECIDE_SLOT = 2, 3              # sound 3 of file 2: the decide sound (0x140260 (3) at every pick)


def folder_of(contents):
    """The newest version's menu sounds (arcade_import.system_folders)."""
    import arcade_import
    return next(iter(arcade_import.system_folders(contents)), Path(contents) / 'data' / 'sound' / 'system' / '0')


def source(contents):
    """The select loop's .sd9, or None."""
    return select_loop(folder_of(contents))


def select_loop(system):
    """A system folder's song select loop, or None."""
    return next((system / (t + '.sd9') for t in TRACKS if (system / (t + '.sd9')).is_file()), None)


def versions(contents):
    """[(style folder, style name, system folder)] of CONTENTS: its newest version (its newest song list's), then an
    older one whose menu sounds it keeps beside them (data/info/<n>, data/sound/system/<n>), each once."""
    import arcade_import
    found = style(contents)
    if not found:
        return []
    out = [(*found, folder_of(contents))]
    for version, system in arcade_import.system_versions(contents)[1:]:
        if version in B.BUILT_IN_STYLES and B.BUILT_IN_STYLES[version][0] not in {x[0] for x in out}:
            out.append((*B.BUILT_IN_STYLES[version][:2], system))
    return out


def labels(style_name, tracks):
    """{track: the choice's name}: '<STYLE> (AC)' for the song select loop, else '<STYLE> <loop>', cut to the
    launcher's length and kept apart (' 2', ' 3' ...) where cutting makes two the same."""
    out, taken = {}, set()
    for track in tracks:
        name = style_name + ' (AC)' if track in TRACKS else \
            ('%s %s' % (style_name, track[len('syssd_bgm_'):].replace('_', ' ')))[:NAME_MAX].rstrip()
        n = 2
        while name in taken:
            tail = ' %d' % n
            name, n = name[:NAME_MAX - len(tail)].rstrip() + tail, n + 1
        taken.add(name)
        out[track] = name
    return out


def loops(contents, system=None, newer=None):
    """[(track, .sd9)] of CONTENTS's menu loops (or a system folder's), its song select loop first, each sound once
    (cardout is the select loop again, arena_result the arena's ...); with newer (the newer version's system folder
    beside it) only those it does not have under any name."""
    seen = {sound(p) for _, p in loops(contents, newer)} if newer else set()
    folder = system or folder_of(contents)
    select = select_loop(folder)
    found = sorted(p for p in folder.glob('syssd_bgm_*.sd9')
                   if p != select and DECIDE not in p.stem and not p.stem.endswith(LAYERS))
    out = []
    for p in ([select] if select else []) + found:
        if sound(p) not in seen:
            seen.add(sound(p))
            out.append((p.stem, p))
    return out


def sound(sd9):
    """What the .sd9 plays, in short: its loop points and its WAV, not the rest of its header (a version's copy of
    another's loop differs at +0x1e, its file number)."""
    try:
        st = older_sounds.file_of(sd9).stat()
    except OSError:
        return str(sd9)                         # gone since the scan: a sound of its own
    return _sound(str(sd9), st.st_size, st.st_mtime_ns)


@functools.lru_cache(maxsize=None)
def _sound(sd9, size, mtime):
    data = older_sounds.read(sd9)
    return hashlib.sha1(data[0x14:0x1e] + data[max(data.find(b'RIFF'), 0):]).hexdigest()


def parts(contents):
    """[(style folder, style name, [(track, .sd9)])] of CONTENTS's versions: the newest's loops, then an older one's
    that differ from the newest's; a SIRIUS, Resort Anthem or Lincle arcade's."""
    found = versions(contents)
    older = None if found else older_sounds.find(contents)
    if older:
        return [(*older[:2], older_sounds.loops(older[2]))]
    return [(folder, name, loops(contents, system, None if i == 0 else found[0][2]))
            for i, (folder, name, system) in enumerate(found)]


def style(contents):
    """(folder, name) of the arcade version CONTENTS is: its newest song list's (some keep the last version's too)."""
    import arcade_import
    lists = arcade_import.music_lists(Path(contents))
    if not lists:
        return None
    version = max(A.read_music_data(f.read_bytes(), raw=True)['version'] for f in lists)
    if version not in B.BUILT_IN_STYLES:
        return None
    folder, name, _ = B.BUILT_IN_STYLES[version]
    return folder, name


def decide_of(sd9):
    """The loop's decide jingle beside it, or None: <loop>_decide, or _decide after its first word
    (arena_bpl_season3: arena_decide_bpl_season3); the song select loop's is SELECT_DECIDE."""
    stem, folder = Path(sd9).stem, Path(sd9).parent
    if folder.name == older_sounds.FILE:
        return older_sounds.decide_of(sd9)
    head, _, rest = stem[len('syssd_bgm_'):].partition('_')
    names = [SELECT_DECIDE] if stem in TRACKS else \
        [stem + DECIDE] + (['syssd_bgm_%s%s_%s' % (head, DECIDE, rest)] if rest else [])
    return next((folder / (n + '.sd9') for n in names if (folder / (n + '.sd9')).is_file()), None)


def loop_points(sd9):
    """(first, end) samples of the .sd9's repeating part: its header's loop points (bytes of 16-bit stereo, +0x14
    and +0x18, used when +0x1c is set), else all of it (end None)."""
    start, end, on = struct.unpack_from('<IIH', older_sounds.read(sd9), 0x14)
    return (start // 4, end // 4) if on and end > start else (0, None)


def stream(sd9, repeats=True):
    """The .sd9's sound as an EMPRESS stream: looping, its intro (before the loop point) played once, as loud as
    EMPRESS's select music."""
    data = older_sounds.read(sd9)
    at = data.find(b'RIFF')
    if at < 0:
        raise ValueError('%s holds no WAV' % sd9)
    rate, pcm = A.pcm(data[at:])
    first, end = loop_points(sd9)
    pcm = pcm[:, :end]
    if first >= pcm.shape[1]:
        first = 0
    return S.stream([pcm[0], pcm[-1]], rate, volume=volume(pcm), loop=first if repeats else None)


def volume(pcm):
    """The stream volume that makes the sound as loud as EMPRESS's select music."""
    return max(1, min(0x7f, round(exact_volume(pcm))))


def exact_volume(pcm):
    import numpy as np
    rms = math.sqrt(float((pcm.astype(np.float64).mean(0) ** 2).mean())) or 1.0
    return LOUDNESS * 0x7f / rms


def empress(megamix, file=EMPRESS_FILE):
    """The game's file (its select music, file 44, unless named) in MEGAMIX, from the file table and EMPRESS/base.txt."""
    m = Path(megamix)
    exe = (m / 'EMPRESS' / 'SLPM_552.21').read_bytes()
    at, _, size = struct.unpack_from('<3I', exe, FILE_TABLE - 0x100000 + 0x80 + 12 * file)
    for line in (m / 'EMPRESS' / 'base.txt').read_text(encoding='utf-8').splitlines():
        p = line.split()
        if len(p) == 5 and p[0] == 'E' and int(p[1]) == FILE_LBA0 + at and int(p[3]) == size:
            return m / p[4]
    raise FileNotFoundError('EMPRESS file %d' % file)


def jingle_bank(bank, sd9):
    """EMPRESS's system bank with the .sd9's sound as its decide sound."""
    return with_sounds(bank, {DECIDE_SLOT: sd9})


def with_jingle(bank, other, most):
    """A bank with the decide sound of another one, at most `most` bytes."""
    import keysound_bank as K
    parsed, source = K.read(bank), K.read(other)
    row, table, samples = source['slots'][DECIDE_SLOT], bytearray(bank[:K.TABLE]), list(parsed['samples'])
    at = parsed['slots'][DECIDE_SLOT]['sample']
    if sum(r['sample'] == at for r in parsed['slots'].values()) > 1:
        at = len(samples)
        samples.append(None)
    samples[at] = source['samples'][row['sample']]
    struct.pack_into('<iBBH', table, DECIDE_SLOT * 16 + 4, row['ms'], row['b8'], row['b9'], at)
    return packed(bank, table, samples, most)


def packed(bank, table, samples, most, filled=False):
    """`bank` with this table and these samples; filled: with nothing after them, up to `most` bytes."""
    import keysound_bank as K
    entries, body = bytearray(), bytearray()
    for x in samples:
        entries += struct.pack('<IIBBHI', len(body), x['bytes'], x['channels'], 0, x['rate_code'], 0)
        body += b''.join(x['frames'])
    if filled:
        body += bytes(max(0, most - 16 - len(table) - len(entries) - len(body)))
    head = struct.pack('<4I', len(samples), len(body), *struct.unpack_from('<2I', bank, K.TABLE + 8))
    out = bytes(table) + head + bytes(entries) + S.disguise(bytes(body), S.BANK_DELTA)
    if len(out) > most:
        raise ValueError('no room in the bank')
    return out


def with_sounds(bank, sounds, room=None, most=None, once=()):
    """A bank of EMPRESS's with other sounds, {its slot: .sd9}: each as loud as EMPRESS's own, with as many channels, in
    the room its own takes (the bank stays no bigger, so the game's memory holds it as before): at 32 kHz, 24 kHz when that
    is too long, cut with a short fade past what 24 kHz holds. One that repeats is whole, at 32 kHz, whatever its own takes.
    room, most: the bytes that a sound and the bank may take instead; once: slots that play once where EMPRESS's own repeats."""
    import keysound_bank as K
    parsed = K.read(bank)
    samples, table = list(parsed['samples']), bytearray(bank[:K.TABLE])
    for slot, sd9 in sounds.items():
        row = parsed['slots'][slot]
        sample, ms = fitted(parsed['samples'][row['sample']], sd9, room, slot in once)
        at = row['sample']
        if sum(r['sample'] == at for r in parsed['slots'].values()) > 1:
            samples.append(sample)
            at = len(samples) - 1
        else:
            samples[at] = sample
        struct.pack_into('<iBBH', table, slot * 16 + 4, ms, table[slot * 16 + 8], table[slot * 16 + 9], at)
    return packed(bank, table, samples, most or len(bank))


def alone(bank, slot, other, theirs):
    """A bank with nothing but a sound of another one, its slot `theirs`, in `slot`."""
    import keysound_bank as K
    source, table = K.read(other), bytearray(bank[:K.TABLE])
    table[slot * 16:slot * 16 + 16] = other[theirs * 16:theirs * 16 + 16]
    struct.pack_into('<H', table, slot * 16 + 10, 0)
    return packed(bank, table, [source['samples'][source['slots'][theirs]['sample']]], LARGEST_BANK)


def with_another(bank, slot, like, sd9, most, own=None, room=None):
    """A bank with the .sd9's sound in a slot, as loud as slot `like`'s of `own` (the bank as it was, or this one) and
    no longer, at most `most` bytes; room: how many of them the sound may take."""
    import keysound_bank as K
    parsed, table, was = K.read(bank), bytearray(bank[:K.TABLE]), K.read(own or bank)
    samples, row = list(parsed['samples']), was['slots'][like]
    sample, ms = fitted(was['samples'][row['sample']], sd9, room)
    table[slot * 16:slot * 16 + 16] = (own or bank)[like * 16:like * 16 + 16]
    struct.pack_into('<iBBH', table, slot * 16 + 4, ms, row['b8'], row['b9'], len(samples))
    return packed(bank, table, [*samples, sample], most)


def once(bank, pairs):
    """A bank whose slots of a pair play one sample, each as loud as before."""
    import numpy as np
    import keysound_bank as K
    parsed, table = K.read(bank), bytearray(bank[:K.TABLE])
    rows, samples = parsed['slots'], parsed['samples']
    loud = lambda n: float(np.sqrt(np.mean(np.square(np.array(S.decode(samples[rows[n]['sample']]['frames'][0]), float)))))
    for pair in pairs:
        quiet, louder = sorted(pair, key=loud)
        table[quiet * 16 + 12] = round(rows[quiet]['volume'] * loud(quiet) / loud(louder))
        rows[quiet]['sample'] = rows[louder]['sample']
    kept = sorted({row['sample'] for row in rows.values()})
    for n, row in rows.items():
        struct.pack_into('<H', table, n * 16 + 10, kept.index(row['sample']))
    return packed(bank, table, [samples[k] for k in kept], len(bank))


def fitted(own, sd9, room=None, once=False):
    """(the .sd9 as a bank's sample in the place of its `own`, its milliseconds: 0 for one that repeats, as `own` does unless `once`)."""
    import numpy as np
    import keysound_bank as K
    room = room or own['bytes']
    native = np.array([S.decode(f) for f in own['frames']], dtype=np.float64)
    data = older_sounds.read(sd9)
    rate, pcm = A.pcm(data[data.find(b'RIFF'):])
    pcm = (pcm[[0, -1]] if own['channels'] == 2 else pcm.mean(0, keepdims=True)).astype(np.float64)
    pcm *= math.sqrt(float((native ** 2).mean())) / (math.sqrt(float((pcm ** 2).mean())) or 1.0)
    if own['frames'][0][-15] == S.FLAG_REPEAT | S.FLAG_END and not once:
        frames = [K.looped_frames(K.soft_limit(c).round().clip(-32768, 32767)) for c in around(pcm, rate, 32000)]
        return {'bytes': len(frames[0]), 'channels': len(frames), 'rate_code': K.RATE_CODES[32000], 'frames': frames}, 0
    for to in (32000, 24000):
        out = K.resample(pcm, rate, to)
        if 32 + -(-out.shape[1] // 28) * 16 <= room:
            break
    keep = (room - 32) // 16 * 28
    if out.shape[1] > keep:
        fade = min(keep, to // 5)
        out = out[:, :keep]
        out[:, keep - fade:] *= np.linspace(1, 0, fade)
    frames = [K.channel_frames(K.soft_limit(c).round().clip(-32768, 32767)) for c in out]
    return {'bytes': len(frames[0]), 'channels': len(frames), 'rate_code': K.RATE_CODES[to], 'frames': frames}, round(out.shape[1] * 1000 / to)


def around(pcm, rate, to):
    """A repeating sound at another rate in whole ADPCM frames, its end leading into its start."""
    import numpy as np
    count, length = round(pcm.shape[1] * to / rate / 28) * 28, pcm.shape[1]
    spectrum = np.fft.rfft(pcm)[:, :count // 2]
    return np.fft.irfft(spectrum, count) * (count / length)


def preview(source, wav):
    """A select music (.sd9, or an EMPRESS stream) as a 16-bit WAV, to listen to on the PC."""
    data = older_sounds.read(source)
    if data[:4] == struct.pack('<I', S.STREAM_MAGIC):
        size, rate, channels = struct.unpack_from('<I', data, 12)[0], *struct.unpack_from('<2I', data, 24)
        body = S.disguise(data[0x800:0x800 + size], S.STREAM_DELTA, reverse=True)
        step = 16 * channels
        sides = [S.decode(b''.join(body[i:i + 16] for i in range(c * 16, len(body), step))) for c in range(channels)]
        frames = b''.join(struct.pack('<%dh' % channels, *x) for x in zip(*sides))
    else:
        rate, pcm = A.pcm(data[data.find(b'RIFF'):])
        channels, frames = pcm.shape[0], pcm.T.clip(-32768, 32767).astype('<i2').tobytes()
    with wave.open(str(wav), 'wb') as w:
        w.setnchannels(channels)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(frames)
    return wav


def read_list(megamix, kind='select'):
    """[[kind, file, name or jingle file]] of music/music.txt's `select` (or `decide`) lines."""
    path = Path(megamix) / 'music' / LIST
    lines = path.read_text(encoding='utf-8').splitlines() if path.is_file() else []
    return [l.split(' ', 2) for l in lines if l.startswith(kind + ' ') and len(l.split(' ', 2)) == 3]


def save(m, rel, data):
    if not (m / rel).is_file():
        (m / rel).parent.mkdir(parents=True, exist_ok=True)
        (m / rel).with_suffix('.tmp').write_bytes(data)
        (m / rel).with_suffix('.tmp').replace(m / rel)


def offered(contents):
    """[[style folder, loop, name, .sd9, has a decide jingle, older]] of CONTENTS's menu loops, the newest version's,
    then (older) one's kept beside them that differ from its ([] if it is no arcade data). Of an older one's, or one
    whose song select loop is not known, none is ticked at first."""
    return entries(parts(contents))


def merge_offered(groups):
    """merge() for offered() rows: several arcade folders' rows, each version once."""
    grouped = [[(f, None, [r for r in rows if r[0] == f]) for f in dict.fromkeys(r[0] for r in rows)] for rows in groups]
    return [r for _, _, rows, _ in merge(grouped, lambda r: r[3]) for r in rows]


def entries(found):
    """offered()'s rows of parts."""
    out = []
    for i, (folder, style_name, loops_found, *_) in enumerate(found):
        named = labels(style_name, [t for t, _ in loops_found])
        older = i > 0 or loops_found[0][1].parent.name == older_sounds.FILE if loops_found else False
        out += [[folder, t, named[t], str(p), bool(decide_of(p)), older] for t, p in loops_found]
    return out


def read_sources(megamix):
    """The other arcade folders whose menu music is offered (music/sources.txt), those still there."""
    path = Path(megamix) / 'music' / SOURCES
    lines = path.read_text(encoding='utf-8').splitlines() if path.is_file() else []
    return [Path(l) for l in lines if l.strip() and Path(l).is_dir()]


def add_source(megamix, contents):
    """CONTENTS's menu music offered from now on (music/sources.txt)."""
    known = [str(p) for p in read_sources(megamix)]
    if str(contents) not in known:
        out = Path(megamix) / 'music'
        out.mkdir(parents=True, exist_ok=True)
        (out / (SOURCES + '.tmp')).write_text(''.join(l + '\n' for l in known + [str(contents)]), encoding='utf-8')
        (out / (SOURCES + '.tmp')).replace(out / SOURCES)


def contents_of(folder):
    """The arcade data folder at or just under folder (its contents/), or None."""
    for c in (Path(folder), Path(folder) / 'contents'):
        if (c / 'data' / 'sound' / 'system' / '0').is_dir():
            return c
    return Path(folder) if older_sounds.find(folder) else None


def read_wanted(megamix):
    """{style folder: set of loops} from music/wanted.txt."""
    path = Path(megamix) / 'music' / WANTED
    out = {}
    for line in path.read_text(encoding='utf-8').splitlines() if path.is_file() else []:
        f = line.split()
        if len(f) == 2:
            out.setdefault(f[0], set()).update(() if f[1] == NONE else (f[1],))
    return out


def write_wanted(megamix, wanted):
    """music/wanted.txt from {style folder: loops} (the Builder's picker)."""
    out = Path(megamix) / 'music'
    out.mkdir(parents=True, exist_ok=True)
    lines = ['%s %s' % (f, t) for f in sorted(wanted) for t in sorted(wanted[f]) or [NONE]]
    tmp = out / (WANTED + '.tmp')
    tmp.write_text(''.join(l + '\n' for l in lines), encoding='utf-8')
    tmp.replace(out / WANTED)


def chosen(folder, found, megamix, newest=True):
    """The tracks of found (a version's loops) that music/wanted.txt asks for under folder; when it names none, the
    newest version's song select loop."""
    tracks = [t for t, _ in found]
    wanted = read_wanted(megamix).get(folder)
    if wanted is not None:
        return [t for t in tracks if t in wanted]
    return tracks[:1] if newest and tracks and tracks[0] in TRACKS else []


def build(contents, megamix, progress=print):
    """Each of this arcade data's versions' wanted loops into music/ (others of their own taken out); returns their
    names."""
    found = parts(contents)
    if not found:
        progress('no arcade version found in %s' % contents)
        return []
    return [n for i, (folder, style_name, files) in enumerate(found)
            for n in build_version(megamix, folder, style_name, files, i == 0, progress)]


def build_version(megamix, folder, style_name, found, newest, progress):
    m = Path(megamix)
    files = dict(found)
    named = labels(style_name, files)
    entries, decides, names, system = [], [], [], None
    for track in chosen(folder, found, megamix, newest):
        data = stream(files[track])
        rel = 'music/%s/%s-%s.bin' % (folder, track[len('syssd_bgm_'):], hashlib.sha256(data).hexdigest()[:12])
        save(m, rel, data)
        name = named[track]
        entries.append(['select', rel, name])
        names.append(name)
        jingle = decide_of(files[track])
        if jingle:
            system = system or empress(m, SYSTEM_BANK).read_bytes()
            once = jingle_bank(system, jingle)
            jrel = 'music/%s/%s-%s.bin' % (folder, jingle.stem.removeprefix('syssd_bgm_'), hashlib.sha256(once).hexdigest()[:12])
            save(m, jrel, once)
            decides.append(['decide', rel, jrel])
        progress('%s: %s (%d KB)%s' % (name, rel, len(data) // 1024, ' + decide jingle' if jingle else ''))
    own = ('music/%s/' % folder, 'music/select_%s-' % folder)      # this version's, the old layout's too
    keep = [e for e in read_list(m) if not e[1].startswith(own)]
    keep_decides = [e for e in read_list(m, 'decide') if not e[1].startswith(own)]
    now = {e[1] for e in entries} | {e[2] for e in decides}
    for old in [e[1] for e in read_list(m)] + [e[2] for e in read_list(m, 'decide')]:
        if old.startswith(own) and old not in now:
            (m / old).unlink(missing_ok=True)
    if not entries and not keep and not (m / 'music' / LIST).is_file():
        progress('%s: no menu music chosen' % style_name)
        return []
    write_list(m, keep + entries + keep_decides + decides)
    return names


def write_list(m, entries):
    (m / 'music').mkdir(exist_ok=True)
    tmp = m / 'music' / (LIST + '.tmp')
    tmp.write_text(''.join('%s %s %s\n' % tuple(e) for e in entries), encoding='utf-8')
    tmp.replace(m / 'music' / LIST)


def look_banks(megamix):
    """Each jingle in the system bank of each menus' look that has one: its other sounds stay the look's."""
    m = Path(megamix)
    decides, made = read_list(m, 'decide'), []
    for own in sorted((m / 'skins' / 'menus').glob('*/%d.snd' % SYSTEM_BANK)) if decides else []:
        most = empress(m, SYSTEM_BANK).stat().st_size
        for _, loop, jingle in decides:
            data = with_jingle(own.read_bytes(), (m / jingle).read_bytes(), most)
            rel = 'music/looks/%s.bin' % hashlib.sha256(data).hexdigest()[:12]
            save(m, rel, data)
            made.append(['decide/' + own.parent.name, loop, rel])
    for old in (m / 'music' / 'looks').glob('*.bin'):
        if 'music/looks/' + old.name not in {e[2] for e in made}:
            old.unlink()
    if (m / 'music' / LIST).is_file():
        write_list(m, read_list(m) + decides + made)


def build_all(megamix, contents=(), progress=print):
    """build() for each of contents and every folder in music/sources.txt, each arcade version once."""
    for folder, style_name, files, newest in merge([parts(c) for c in list(contents) + read_sources(megamix)]):
        build_version(megamix, folder, style_name, files, newest, progress)
    look_banks(megamix)
    listed = len(read_list(megamix))
    if listed > LOOPS_MAX:
        progress('Select music: %d loops are listed but the launcher offers the first %d; choose fewer' % (listed, LOOPS_MAX))


def merge(groups, path=lambda x: x[1]):
    """[(*part, newest)] of several arcade folders' parts(), each version once: a folder's newest version wins over
    another's older one kept beside it (an install of that version itself has all of its loops). A loop stays with
    the newest version that has its sound: the older ones' lists leave it out (path: an entry's .sd9)."""
    taken = {}
    for rank in (0, 1):
        for g, found in enumerate(groups):
            for i, part in enumerate(found):
                if (i > 0) == rank and part[0] not in taken:
                    taken[part[0]] = (g, i)
    chosen = [(g, i, part) for g, found in enumerate(groups) for i, part in enumerate(found)
              if taken.get(part[0]) == (g, i)]
    seen, kept = set(), {}
    for g, i, part in sorted(chosen, key=lambda x: -version_of(x[2][0])):
        kept[g, i] = [x for x in part[2] if sound(path(x)) not in seen]
        seen.update(sound(path(x)) for x in part[2])
    return [(part[0], part[1], kept[g, i], *part[3:], i == 0) for g, i, part in chosen]


def version_of(folder):
    return next((v for v, (f, *_) in B.BUILT_IN_STYLES.items() if f == folder), 0)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('megamix', type=Path)
    p.add_argument('contents', type=Path, nargs='*')
    a = p.parse_args(argv)
    build_all(a.megamix, a.contents)


if __name__ == '__main__':
    main()
