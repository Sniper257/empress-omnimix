#!/usr/bin/env python3
"""Convert an arcade IIDX song (.1 chart + .2dx keysounds, loose or in an .ifs) to
EMPRESS files.

  python3 arcade_convert.py <id>.ifs OUT [--native] [--hell]

HCN charts are found by themselves: an HCN Ver. song has the
same notes as the normal song plus one type-13 event at time 0 in every chart.

Writes, per chart present (SPN/SPH/SPA/SPB/SPL, DPN/DPH/DPA/DPB/DPL):
  OUT/<chart>.bin   EMPRESS chart: encrypted chart-LZ (chart_transform 'empress'),
                    with the hold list after the terminator when the chart has holds
  OUT/*.bank        the keysounds, in EMPRESS's bank format (keysound_bank.py)
  OUT/stream*.bin   EMPRESS backing streams (needs numpy)
  OUT/convert.json  what was converted, note/hold counts, BPM range, warnings

EMPRESS chart events are (u32 tick, u8 cmd, u8 c2, u16 value), with the type
in cmd's low nibble and lane/side in its high nibble (chart_transform.normalize):
  0/1 note: cmd = type | column << 4          2/3 keysound: value = slot (0 = none)
  4 tempo: integer BPM = c2 + (cmd >> 4) * 256 (the reader at 0x13c280)
  5 meter, 8 timing window: c2 = value         7 BGM: value 1 starts the stream
  12 measure bar: cmd = 12 | side << 4          6 end
Ticks are 60 Hz frames: tick = ms * 1000 / 16683. Arcade note-count events
(type 16) do not fit the 4-bit type and are dropped.
"""
import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path
import struct
import sys

import arcade_data as A
import holds_format as H
import song_levels

CLOCK = 16683
SLOTS = {0: 'SPH', 1: 'SPN', 2: 'SPA', 3: 'SPB', 4: 'SPL', 6: 'DPH', 7: 'DPN', 8: 'DPA', 9: 'DPB', 10: 'DPL'}
END = 0x7fff


# --native: the CS disc's own timing. The CS charts put each event at floor(ms * 60/1001 + 1.63) frames (0 stays 0),
# about one frame later than round(ms / 16.683): the time the console needs to start the stream, which begins at frame 0.
NATIVE_LEAD = 163   # hundredths of a frame
STREAM_EARLY = 7.5   # ms, measured in recordings of AUTO PLAY: a stream sounds 11.4 ms after its event, the notes NATIVE_LEAD's 18.9 ms after the arcade's time
native_timing = False


# Largest keysound bank, in bytes. The play workspace is one block: freed and taken again at the bank's
# size when a chart starts (asset_memory.c asset_grow); the chart's other assets are taken from what the bank
# leaves of it, so a bank much past this fails the chart's load.
BANK_BUDGET = 15000000

def track_tick(ms, head=0.0):
    """The frame a stream that begins with `head` ms of silence is started at for its track to sound at ms: without NATIVE_LEAD, which
    allows for that start."""
    return ms * 1000 // CLOCK if head else round(ms * 1000 / CLOCK)


def track_head(ms):
    """The silence in front of a track that starts at ms, from the frame before it, and what NATIVE_LEAD has more than the stream's start takes."""
    return ms - ms * 1000 // CLOCK * CLOCK / 1000 + STREAM_EARLY if ms else 0.0


def tick(ms):
    if native_timing and ms:
        t = (ms * 6000 + NATIVE_LEAD * 1001) // 100100
    else:
        t = (ms * 1000 + CLOCK // 2) // CLOCK
    if t >= END:
        raise ValueError('Chart is longer than EMPRESS charts allow (%d ms)' % ms)
    return t


TAIL_SHIFT = 2   # holds.h HOLDS_TAIL_SHIFT


def tail_tick(start, stop, taken, after=False):
    """Tick for a hold's tail note: its end, or the nearest tick within TAIL_SHIFT (earlier first)
    that has no other note. The game judges all notes at one tick as a row, and a never-judged tail
    in another hold's head row left that head unjudged until its window ran out.

    after=True (a multi-spin scratch joint: the next section starts on the same turntable where this one
    ends): later ticks first, so the next section's head comes before the tail in the lane. With the
    tail first, the reversal at the joint found the never-judged tail and the game showed an empty POOR."""
    for off in ((1, 2, -1, -2) if after else (0, -1, 1, -2, 2)):
        t = stop + off
        if t > start and t not in taken:
            return t
    return stop


def empress_events(events, holds=(), keysounds=False, bgm_slots=False, tail_notes=True, head=0.0):
    """Arcade events (ms) -> EMPRESS ply bytes (header, events, terminator, optional hold trailer).

    tail_notes=True: every hold also gets a note at its end tick, same lane. The game scrolls and
    draws it like any note; the HOLDS runtime (holds_spawn_hook) makes it never judged, so the hold
    renderer knows where the tail is on screen. Without a HOLDS runtime it would be a normal note.

    keysounds=False: type 2/3 values become 0 (no sound; the stream carries everything).
    keysounds=True: the events already hold bank slots (keysound_bank.remap) and are kept.
    bgm_slots=True: BGM is keysounded from the bank as in EMPRESS's own songs: (tick, 0x87, 0, slot)
    per type-7 event (values already remapped); otherwise one stream start (0, 7, 0, 1).
    head: the silence in ms the stream that slot 1 starts begins with."""
    out = []
    warnings = set()
    end = 0
    started = False
    for t, kind, param, value in sorted(events, key=lambda e: (e[0], e[1] == 6)):
        k = tick(t)
        if kind in (0, 1):
            out.append((k, kind | (param & 15) << 4, 0, 0))            # hold length lives in the trailer
        elif kind in (2, 3):
            if keysounds and not 0 <= value <= 0x800:
                raise ValueError('keysound slot %d outside the bank' % value)
            out.append((k, kind | (param & 15) << 4, 0, value if keysounds else 0))
        elif kind == 4:
            bpm = round(value / param) if param else value     # a fractional BPM: scroll speed only, note times stay exact
            if not 1 <= bpm <= 4095:
                raise ValueError('BPM %r outside EMPRESS range' % bpm)
            out.append((k, 4 | (bpm >> 8) << 4, bpm & 0xff, 0))
        elif kind == 5:
            out.append((k, 5 | (param & 15) << 4, value & 0xff, value & 0xffff))
        elif kind == 6:
            end = max(end, k)
        elif kind == 7 and bgm_slots:
            if value:
                if not 0 < value <= 0x7ff:
                    raise ValueError('BGM slot %d outside the bank' % value)
                out.append((track_tick(t, head) if value == 1 else k, 7 | 8 << 4, 0, value))
        elif kind == 7:
            if not started:                                             # one stream start; the stream has all BGM
                out.append((0, 7, 0, 1))
                started = True
        elif kind == 8:
            out.append((k, 8 | (param & 15) << 4, value & 0xff, 0))
        elif kind == 12:
            out.append((k, 12 | (param & 15) << 4, 0, 0))
        elif kind in (13, 16):   # 13 HCN flag (carried by the hold trailer), 16 note count
            continue
        else:
            warnings.add('dropped event type %d' % kind)
    if not started and not bgm_slots:
        out.append((0, 7, 0, 1))
    if tail_notes:
        starts = {(h[0], h[2]) for h in holds}
        for start, stop, lane, kind, tick64 in holds:
            out.append((tail_tick(start, stop, {e[0] for e in out if e[1] & 15 in (0, 1)}, after=(stop, lane) in starts),
                        (lane >> 3) | (lane & 7) << 4, 0, 0))
    end = max([end] + [e[0] for e in out]) + 1
    out.append((end, 6, 0, 0))
    out.sort(key=lambda e: (e[0], e[1] & 15 == 6))
    body = b''.join(struct.pack('<IBBH', *e) for e in out)
    ply = struct.pack('<II', 8, CLOCK) + body + struct.pack('<IBBH', END, 0, 0, 0)
    if holds:
        ply += H.pack(holds)
    return ply, sorted(warnings)


def encrypt(ply):
    from chart_lz import lz_encode_opt
    from chart_transform import crypt
    return crypt(lz_encode_opt(ply), 'empress')


def later_files(path):
    """The files beside a song's .ifs with what was changed since, <id>-p0.ifs: new charts (LEGGENDARIA), at times new sounds."""
    path = Path(path)
    return sorted(path.parent.glob(path.stem + '-p[0-9].ifs')) if path.suffix.lower() == '.ifs' else []


def song_files(path):
    """({name: bytes}, song id) of an .ifs or a folder with <id>.1/.2dx."""
    path = Path(path)
    if path.is_file() and path.suffix.lower() == '.ifs':
        import ifs
        files = ifs.read(path.read_bytes())
        for patch in later_files(path):
            try:
                files.update(ifs.read(patch.read_bytes()))
            except ValueError:                              # a few are empty
                pass
        one = next((k.rsplit('/', 1)[-1] for k in files if k.lower().endswith('.1')), None)
        return files, one[:-2] if one else path.stem         # the song id the files inside are named by
    return {f.name: f.read_bytes() for f in path.iterdir() if f.is_file() and not f.name.startswith('.')}, path.name


def _song_files(path):
    """(get(name suffix) -> bytes or None, song id) of a song's .ifs or folder."""
    path = Path(path)
    if path.is_dir():
        sid = path.name
        return (lambda suffix: (path / (sid + suffix)).read_bytes() if (path / (sid + suffix)).is_file() else None), sid
    import ifs
    names = {}
    for archive in (path, *later_files(path)):
        try:
            with open(archive, 'rb') as file:
                names.update({k.rsplit('/', 1)[-1]: (archive, *place) for k, place in ifs.places(file).items()})
        except ValueError:                                  # a few of the later ones are empty
            if archive == path:
                raise
    sid = next((k[:-2] for k in names if k.lower().endswith('.1')), path.stem)
    names = {k.lower(): place for k, place in names.items()}

    def get(suffix):
        archive, at, size = names.get((sid + suffix).lower(), (None, 0, 0))
        if not archive:
            return None
        with open(archive, 'rb') as file:
            file.seek(at)
            return file.read(size)
    return get, sid


MIDDLE = 64
STEP_DB = .375                                      # the arcade's -375 * (attenuation - 1) / 10 (bm2dx.exe 2009122100, 0x493d40)


def own_level(entry):
    """(left, right) gain of a .2dx sound as the arcade plays it: every step of its attenuation above 1 takes STEP_DB, and its place
    (0 left, 127 right) takes from the side it is away from (0x493e30)."""
    gain = 10 ** (-STEP_DB * (min(127, max(1, entry['attenuation'])) - 1) / 20)
    place = entry['place'] * 100 // 128 * 2 - 100
    away = gain * max(2, 100 - abs(place)) / 100
    return (away if place > 0 else gain), (away if place < 0 else gain)


def levelled(entry):
    """The sound with its own level and place in its samples, so that all that follows has it."""
    import numpy as np
    left, right = own_level(entry)
    if left == right == 1:
        return entry
    rate, pcm = A.pcm(entry['wav'])
    pcm = np.round(np.vstack([pcm[0] * left, pcm[-1] * right])).astype('<i2').T.tobytes()
    head = struct.pack('<4sI4s4sIHHIIHH4sI', b'RIFF', 36 + len(pcm), b'WAVE', b'fmt ', 16, 1, 2, rate, rate * 4, 4, 16, b'data', len(pcm))
    return {**entry, 'wav': head + pcm}


def has_levels(path, variants=''):
    """Whether some sound of a song has a level or a place of its own; until NATIVE_REVISION 8 and STREAMED_REVISION 5 it was as loud as the others."""
    get, sid = _song_files(path)
    files = [get(tail + '.2dx') for tail in sorted({'' if c == '0' else c for c in variants or '0'})]
    return any(own_level(e) != (1, 1) for data in files if data for e in A.read_2dx(data)[1])


def load_keys(path, code='0'):
    """The keysound entries of one keysound file: '0' is <id>.2dx (or .s3p), another code c is the
    <id><c>.2dx some charts use instead (music_data +0x684; bm2dx.dll "%05d/%05d%c.2dx")."""
    get, sid = _song_files(path)
    tail = '' if code == '0' else code
    two = get(tail + '.2dx')
    if two:
        return [levelled(e) for e in A.read_2dx(two)[1]]
    s3p = get(tail + '.s3p')
    if s3p:
        return s3p_keys(s3p)
    if code != '0':                                 # missing from the data (GOBBLE (CS 4th), 23566a): the song's own
        print('%s: no %s%s.2dx or .s3p; those charts use %s.2dx' % (path, sid, tail, sid))
        return load_keys(path)
    return []


def own_charts(charts, keys, variants=''):
    """charts without another song's left in the .1 (Saturday Night Gallop's BEGINNER, which has no level: two fifths of its
    sounds are past the end of the song's file); a stray sound number past the end is no sound (0)."""
    codes = chart_codes(variants, [SLOTS.get(slot, 'slot%d' % slot) for slot in charts])
    out = {}
    for slot, events in charts.items():
        sounds = {v for _, k, _, v in events if v and k in (2, 3, 7)}
        past = {v for v in sounds if v > len(keys)} if keys and codes[SLOTS.get(slot, 'slot%d' % slot)] == '0' else set()
        if len(past) > FOREIGN * len(sounds):
            print('%s: another song\'s chart, left out' % SLOTS.get(slot, 'slot%d' % slot))
            continue
        out[slot] = [(t, k, p, 0 if v in past and k in (2, 3, 7) else v) for t, k, p, v in events] if past else events
    return out or charts


def load_song(path, variants=''):
    """(charts {slot: events}, keysound entries, song id) from an .ifs or a folder with <id>.1/.2dx."""
    get, sid = _song_files(path)
    one = get('.1')
    if one is None:
        raise ValueError('No .1 chart in ' + str(path))
    keys = load_keys(path)
    return own_charts(A.read_charts(one), keys, variants), keys, sid


FOREIGN = 0.1                                       # a chart with more of its sounds missing is another song's
WMA_BATCH = 32                                      # keysounds per ffmpeg run: starting ffmpeg costs more than a decode


def _wma_to_wav(audios):
    """WMA keysounds -> WAV bytes, one ffmpeg run for the lot (an input and an output each), through temporary
    files rather than pipes (on Windows, with Python 3.15, ffmpeg fed through stdin/stdout pipes from several
    threads could hang without using CPU), with a time limit so a stuck decode fails the song instead of stopping
    the batch."""
    import os
    import struct
    import subprocess
    import tempfile
    with tempfile.TemporaryDirectory(prefix='s3p') as tmp:
        args = ['ffmpeg', '-nostdin', '-v', 'error', '-y']
        for i, audio in enumerate(audios):
            src = os.path.join(tmp, '%d.wma' % i)
            with open(src, 'wb') as f:
                f.write(audio)
            args += ['-f', 'asf', '-i', src]
        for i in range(len(audios)):
            args += ['-map', '%d:a' % i, '-f', 'wav', '-acodec', 'pcm_s16le', os.path.join(tmp, '%d.wav' % i)]
        subprocess.run(args, stdin=subprocess.DEVNULL, check=True, timeout=300)
        outs = []
        for i in range(len(audios)):
            with open(os.path.join(tmp, '%d.wav' % i), 'rb') as f:
                out = f.read()
            # the RIFF / data sizes, as a pipe left them unknown: written here from what is there
            at = out.find(b'data')
            if at < 0:
                raise ValueError('ffmpeg wrote no WAV data')
            out = bytearray(out)
            struct.pack_into('<I', out, 4, len(out) - 8)
            struct.pack_into('<I', out, at + 4, len(out) - at - 8)
            outs.append(bytes(out))
    return outs


_s3p_decoded = {}                                   # sha1 of the last few .s3p -> their decoded WAVs


def s3p_keys(data):
    """Keysounds of an .s3p (newer arcade games: one WMA per sound), decoded with ffmpeg into the
    entry shape read_2dx gives ({'index', 'wav'}). The S3V0 header holds no length or volume, so
    ffmpeg's own WMA trimming decides the length."""
    from concurrent.futures import ThreadPoolExecutor
    import hashlib
    entries = A.read_s3p(data)
    digest = hashlib.sha1(data).digest()
    wavs = _s3p_decoded.get(digest)
    if wavs is None:                                # decoded once per song and process: arcade_batch converts a busy
        groups = [entries[i:i + WMA_BATCH] for i in range(0, len(entries), WMA_BATCH)]
        with ThreadPoolExecutor(8) as pool:         # song twice (native, then legacy) and counts its voices too
            wavs = [w for ws in pool.map(lambda g: _wma_to_wav([e['audio'] for e in g]), groups) for w in ws]
        while len(_s3p_decoded) >= 3:               # a song's keysound files (charts can use another one)
            del _s3p_decoded[next(iter(_s3p_decoded))]
        _s3p_decoded[digest] = wavs
    return [{'index': e['index'], 'track': 0, 'attenuation': 1, 'place': MIDDLE, 'loop': 0, 'unk': 0, 'wav': w}
            for e, w in zip(entries, wavs)]


def render(events, keys, rate=44100, bgm_only=False):
    """Mix the keysounds the chart plays: BGM and note sounds as in autoplay, or BGM only. Returns (rate,
    the unscaled mix, info). Needs numpy."""
    import numpy as np
    current = {}
    plays = []
    for t, kind, param, value in sorted(events):
        if kind in (2, 3):
            current[(kind - 2, param)] = value
        elif kind in (0, 1) and not bgm_only:
            s = current.get((kind, param), 0)
            if s:
                plays.append((t, s))
        elif kind == 7 and value:
            plays.append((t, value))
    cache = {}
    length = 0
    for t, s in plays:
        if s not in cache and 0 < s <= len(keys) and keys[s - 1].get('wav'):
            r, a = A.pcm(keys[s - 1]['wav'])
            if r != rate:
                raise ValueError('Keysound %d is %d Hz, expected %d' % (s, r, rate))
            if a.shape[0] == 1:
                a = np.vstack([a, a])
            cache[s] = a
        if s in cache:
            length = max(length, t * rate // 1000 + cache[s].shape[1])
    mix = np.zeros((2, length), dtype=np.int32)
    for t, s in plays:
        if s in cache:
            at = t * rate // 1000
            mix[:, at:at + cache[s].shape[1]] += cache[s]
    return rate, mix, {'keysounds_played': len(plays), 'peak': int(np.abs(mix).max()) if length else 0}


HCN_FLAG = 13  # .1 event type: this chart's holds are HCN/HBSS


# Bank groups, as the record has them (FUN_001e4050 / FUN_001e3f30; difficulty = 0x205de0(), 0 N 1 H 2 A 3 B 4 X =
# Leggendaria as BLACK ANOTHER): 0xe8 H, 0xf0 A, 0xf8 N and B, 0x100 X. The game's own B read 0x100 and X 0xe8; the
# runtime's patch (build_vdisc DATA, 0x1e40b8 / 0x1e40c4 and 0x1e3f98 / 0x1e3fa4) moves them, so each Leggendaria chart
# pair has a bank of its own instead of crowding H's, and BEGINNER shares NORMAL's, much of whose BGM it plays alike. An
# unset group falls back to 0xe8. In DP the game asks for the group's second bank and stream first (field + 2, 0x1e2c80
# and 0x1e2be0) and takes SP's when a record has none.
DIFFICULTY_GROUPS = {'H': (0, 6), 'A': (2, 8), 'N': (1, 7, 3, 9), 'L': (4, 10)}
DIFFICULTY_FIELDS = {'H': 0xe8, 'A': 0xf0, 'N': 0xf8, 'L': 0x100}
STREAMED_REVISION = 5       # 2: BGM in a stream each for SP and DP (before: premixed into the banks); 3: at the arcade's volume; 4: notes in NATIVE_LEAD's time; 5: own_level
PIECE_TICKS = 30
# The premixed BGM goes through keysound_bank.soft_limit for what goes over full scale.


def premix_bgm(charts, keys):
    """Each chart's BGM (type-7 events) mixed into one track and cut into PIECE_TICKS pieces (0.5 s),
    each a new keysound started on its tick, for BGM no stream carries. Returns (charts, keys)."""
    import numpy as np
    keys = list(keys)
    out = {}
    for slot, events in charts.items():
        bgm = [e for e in events if e[1] == 7 and e[3]]
        rest = [e for e in events if not (e[1] == 7)]
        if not bgm:
            out[slot] = rest
            continue
        rate, mix, _ = render(bgm, keys, bgm_only=True)
        pieces = []
        k = 0
        while True:
            a = round(k * PIECE_TICKS * CLOCK * rate / 1e6)
            if a >= mix.shape[1]:
                break
            b = round((k + 1) * PIECE_TICKS * CLOCK * rate / 1e6)
            part = mix[:, a:b]
            if np.abs(part).max() > 0:                                       # silent pieces need no sound
                keys.append({'pcm': (rate, part)})
                ms = round(k * PIECE_TICKS * CLOCK / 1000)
                assert tick(ms) == k * PIECE_TICKS
                pieces.append((ms, 7, 0, len(keys)))
            k += 1
        out[slot] = sorted(rest + pieces, key=lambda e: e[0])
    return out, keys


def stream_charts(charts, members):
    """The charts (of one side of a difficulty group) that play its stream: the stream holds the BGM they all play alike
    and a chart starts it with its slot-1 event, so a chart left out keeps its whole BGM premixed. Chosen to leave the
    fewest BGM events to premix (the most charts on a tie): BEGINNER does not always share NORMAL's."""
    import itertools
    bgm = {m: {(t, v) for t, k, p, v in charts[m] if k == 7 and v} for m in members}
    best = None
    for n in range(len(members), 0, -1):
        for chosen in itertools.combinations(members, n):
            shared = set.intersection(*(bgm[m] for m in chosen))
            left = sum(len(bgm[m]) - (len(shared) if m in chosen else 0) for m in members)
            if best is None or left < best[0]:
                best = (left, chosen, shared)
    return list(best[1]), best[2]


def group_stream(events, keys, gain, seconds):
    """A difficulty group's stream: its shared BGM from 0 ms (the chart starts it with a slot-1 BGM event at tick 0,
    the game's stream start), as loud as its bank's sounds. At least `seconds` long:
    the game reads a stream header even for a group without shared BGM."""
    import numpy as np
    import keysound_bank as KB
    import spu_adpcm as S
    rate, mix, _ = render([(t, 7, 0, v) for t, v in sorted(events)], keys, bgm_only=True) if events \
        else (44100, np.zeros((2, 0)), None)
    mix = KB.soft_limit(mix * gain)
    n = max(mix.shape[1], round(seconds * rate))
    pcm = np.zeros((2, NATIVE_STREAM_LEAD + n), np.int16)
    pcm[:, NATIVE_STREAM_LEAD:NATIVE_STREAM_LEAD + mix.shape[1]] = np.clip(np.round(mix), -32768, 32767)
    return S.stream(pcm, rate, volume=song_levels.MIXED[1]), round(pcm.shape[1] / rate, 2)


def is_hell(events):
    return any(e[1] == HCN_FLAG for e in events)


NATIVE_MAX_SLOTS = 2047      # keysound_bank.MAX_SLOT: slots of an EMPRESS bank
NATIVE_REVISION = 8          # 2: the stream starts with the track (the game starts it at the track's event); 3: per-chart keysound files;
                             # 4: a song at the voice limit has its shared BGM in the stream (eased); slot 1 is the stream's start;
                             # 5: a track that starts after 0 ms is not started NATIVE_LEAD late, nor on the next frame; 6: STREAM_EARLY;
                             # 7: a track that some charts start at another time (Blue Rain's LEGGENDARIA) is one, too; 8: own_level
NATIVE_STREAM_LEAD = 28      # samples of silence the CS stream starts with (one ADPCM frame), as its bank samples do
NATIVE_STREAM_GAIN = 0.965    # the CS disc's backing streams against the arcade's


def keyed_sounds(charts):
    """Arcade sounds some note plays in any chart (the sample assigned to its lane when it is hit)."""
    out = set()
    for ev in charts.values():
        cur = {}
        for t, typ, p, v in sorted(ev, key=lambda e: e[0]):
            if typ in (2, 3):
                cur[(typ - 2, p)] = v
            elif typ in (0, 1) and cur.get((typ, p)):
                out.add(cur[(typ, p)])
    return out


def music_pieces(charts, keys):
    """{sound: its frames}: the BGM sounds that every chart starts once and no note plays."""
    keyed = keyed_sounds(charts)
    counts = [Counter(e[3] for e in ev if e[1] == 7 and e[3]) for ev in charts.values()]
    again = {v for c in counts for v, n in c.items() if n > 1}                  # would hang the stream
    common = set.intersection(*(set(c) for c in counts)) - keyed - again if counts else set()
    import keysound_bank as KB
    return {v: len(KB.stereo(keys[v - 1]['wav'])[1][0]) for v in sorted(common)}


def backing_track(charts, keys):
    """The arcade sound the stream carries: the longest of its music_pieces. None if none."""
    pieces = music_pieces(charts, keys)
    return max(pieces, key=pieces.get) if pieces else None


def opening_track(charts, keys):
    """(track, long pieces) of a song whose stream carries more than its track: the first of the long pieces, so that the others
    come after it (R5: an opening of 18 s, then its main part)."""
    pieces = music_pieces(charts, keys)
    if not pieces:
        return None, []
    long = [v for v, n in pieces.items() if n >= LONG_PIECE] or [max(pieces, key=pieces.get)]
    first = next(iter(charts.values()))
    return min(long, key=lambda v: (track_start(first, v), -pieces[v])), long


def track_start(ev, track):
    return next((t for t, k, p, v in ev if k == 7 and v == track), None)


def eased_events(charts, track):
    """{(ms, sound)}: the BGM every chart of a song starts at the same time, from the stream's track on: what the
    stream can play beside its track for all of them, so that the bank's sounds need fewer voices."""
    sets = [set((t, v) for t, k, p, v in ev if k == 7 and v) for ev in charts.values()]
    start = min(t for ev in charts.values() for t, k, p, v in ev if k == 7 and v == track)
    return {(t, v) for t, v in set.intersection(*sets) if v != track and t >= start}


def track_missed(report, source):
    """Whether a conversion from before NATIVE_REVISION 8 has music in its bank that belongs in its stream."""
    if set((report.get('variants') or {}).values()) - {'0'}:
        return False
    charts, keys, sid = load_song(source)
    track, long = opening_track(charts, keys)
    had = {s.get('sound') for s in (report.get('streams') or {}).values()}
    if len(long) > 1 or max((report.get('voices') or {'': 0}).values()) >= BUSY_VOICES:
        return had != {track} - {None} or 'eased' not in report
    return had != {backing_track(charts, keys)} - {None}


def misplaced(report):
    """Whether a conversion from before NATIVE_REVISION 4 has a slot 1 that is not its stream's start: the stream came late or
    not at all, and hung when that sound came again."""
    banks, streams = report.get('banks', {}).values(), report.get('streams', {}).values()
    return not streams or any(s.get('sound') != 1 for s in streams) or any(len(b.get('files', ())) > 1 for b in banks)


def _bank_plays(ev, keys, track, lengths):
    """[(ms, sound, length ms, frames)] the bank plays in a chart's autoplay: note sounds and BGM, the stream's
    track left out; lengths caches (keys id, sound) -> (ms, frames) of the trimmed sample."""
    import keysound_bank as KB
    cur, out = {}, []
    for t, k, p, v in sorted(ev):
        if k in (2, 3):
            cur[(k - 2, p)] = v
            continue
        s = cur.get((k, p), 0) if k in (0, 1) else v if k == 7 else 0
        if not s or not 0 < s <= len(keys) or (k == 7 and s == track) or not keys[s - 1].get('wav'):
            continue
        key = (id(keys), s)
        if key not in lengths:
            rate, pcm = KB.stereo(keys[s - 1]['wav'])
            lengths[key] = (pcm.shape[1] * 1000 // rate if pcm.shape[1] else 0, pcm.shape[1])
        if lengths[key][0]:
            out.append((t, s, k == 7) + lengths[key])
    return out


def chart_load(charts, keys_for, track_for=lambda slot: None, window=1000, lengths=None):
    """{slot: {voices, starts, bgm_starts, kbps}}: the most bank sounds at once, and in the busiest `window` ms the
    sounds started (all, and BGM only) and the KB of sample data they start (stereo SPU-ADPCM, 16 bytes per 28
    frames per channel). The game has 22 voices, but the voice count alone does not say which songs fail."""
    lengths, out = {} if lengths is None else lengths, {}
    for slot, ev in charts.items():
        plays = _bank_plays(ev, keys_for(slot), track_for(slot), lengths)
        spans = sorted([(t, 1) for t, s, b, ms, f in plays] + [(t + ms, -1) for t, s, b, ms, f in plays])
        n = voices = 0
        for _, d in spans:                          # an end before a start at the same time
            n += d
            voices = max(voices, n)
        starts = sorted((t, b, f * 2 * 16 / 28 / 1024) for t, s, b, ms, f in plays)
        best = [0, 0, 0.0]
        lo, cnt, bgm, kb = 0, 0, 0, 0.0
        for t, b, size in starts:
            cnt += 1; bgm += b; kb += size
            while starts[lo][0] <= t - window:
                cnt -= 1; bgm -= starts[lo][1]; kb -= starts[lo][2]; lo += 1
            best = [max(best[0], cnt), max(best[1], bgm), max(best[2], kb)]
        out[slot] = {'voices': voices, 'starts': best[0], 'bgm_starts': best[1], 'kbps': round(best[2])}
    return out


def chart_timeline(ev, keys, track=None, step=1000, lengths=None):
    """[(ms, voices, starts, bgm starts, KB started)] per `step` ms of one chart's autoplay in the native layout:
    the most bank sounds at once in the step, and the sounds and sample data started in it."""
    plays = _bank_plays(ev, keys, track, {} if lengths is None else lengths)  # lengths: shared by a song's charts
    if not plays:
        return []
    end = max(t + ms for t, s, b, ms, f in plays)
    rows = [[i * step, 0, 0, 0, 0.0] for i in range(end // step + 1)]
    for t, s, b, ms, f in plays:
        r = rows[t // step]
        r[2] += 1; r[3] += b; r[4] += f * 2 * 16 / 28 / 1024
    spans = sorted([(t, 1) for t, s, b, ms, f in plays] + [(t + ms, -1) for t, s, b, ms, f in plays])
    n = 0
    for t, d in spans:                              # the most at once in each step: the level at every change
        n += d
        rows[min(t // step, len(rows) - 1)][1] = max(rows[min(t // step, len(rows) - 1)][1], n)
    level, j = 0, 0
    for i, r in enumerate(rows):                    # carry the level into steps where nothing starts or ends
        while j < len(spans) and spans[j][0] < r[0]:
            level += spans[j][1]; j += 1
        r[1] = max(r[1], level)
    return [(r[0], r[1], r[2], r[3], round(r[4])) for r in rows]


def voice_peaks(charts, keys_for, track_for=lambda slot: None):
    """{slot: the most sounds playing at once in the chart's autoplay}: every note's sound and every BGM sound
    from its start for its length (silence trimmed, as the bank stores it), the stream's track (track_for)
    left out. The game has 22 voices and cuts nothing on its own (every slot's exclusive group is 0xff), so
    a chart above that loses sounds where it is busiest."""
    return {slot: v['voices'] for slot, v in chart_load(charts, keys_for, track_for).items()}


def native_load(source, variants=''):
    """{chart name: chart_load} for the --native layout of a song's source, without converting it."""
    charts, keys, sid = load_song(source, variants)
    names = {slot: SLOTS.get(slot, 'slot%d' % slot) for slot in charts}
    codes = chart_codes(variants, names.values())
    files = {'0': keys}
    for c in sorted(set(codes.values()) - {'0'}):
        files[c] = load_keys(source, c)
    by_code = {c: {slot: ev for slot, ev in charts.items() if codes[names[slot]] == c} for c in files}
    tracks = {c: backing_track(chs, files[c]) if chs else None for c, chs in by_code.items()}
    keys_for, track_for = lambda slot: files[codes[names[slot]]], lambda slot: tracks[codes[names[slot]]]
    lengths = {}
    load = chart_load(charts, keys_for, track_for, lengths=lengths)
    for slot, v in load.items():
        line = chart_timeline(charts[slot], keys_for(slot), track_for(slot), 100, lengths)
        for n in (8, 11, 14):
            v['over%d_s' % n] = round(sum(1 for r in line if r[1] > n) / 10, 1)
        v['rush_s'] = round(sum(1 for i in range(len(line)) if sum(r[2] for r in line[i:i + 10]) > RUSH_STARTS) / 10, 1)
        v['timeline'] = chart_timeline(charts[slot], keys_for(slot), track_for(slot), 5000, lengths)
    return {names[slot]: v for slot, v in load.items()}


SPU_ROOM = 1900000    # bytes: a bank's sound is copied whole into the sound chip's memory before it plays (0x145c10); one that does not fit
                      # (39 s in two channels) is never heard. B4U's music was one, until its stream began 47 s into the song
BUSY_VOICES = 11      # 22 voices, two per stereo sound: above this many sounds at once the game starts losing them
LONG_PIECE = 5 * 44100
BUSY_SECONDS = 15     # a chart above BUSY_VOICES this long glitches
RUSH_STARTS = 70      # sounds started in 1 s above which the game drops them
RUSH_SECONDS = 3      # ... for this long


def busy_load(charts, keys_for, track_for=lambda slot: None, level=BUSY_VOICES, rush=RUSH_STARTS, lengths=None):
    """({slot: seconds with more than `level` bank sounds playing at once},
    {slot: seconds inside a 1 s span that starts more than `rush` sounds}) of each chart's autoplay, in 0.1 s steps."""
    busy, rushed, lengths = {}, {}, {} if lengths is None else lengths
    for slot, ev in charts.items():
        line = chart_timeline(ev, keys_for(slot), track_for(slot), 100, lengths)
        busy[slot] = round(sum(1 for r in line if r[1] > level) / 10, 1)
        acc = [0]
        for r in line:
            acc.append(acc[-1] + r[2])
        rushed[slot] = round(sum(1 for i in range(len(line)) if acc[min(i + 10, len(line))] - acc[i] > rush) / 10, 1)
    return busy, rushed


def native_busy(source, variants='', level=BUSY_VOICES, rush=RUSH_STARTS):
    """busy_load by chart name for the --native layout of a song's source, without converting it."""
    charts, keys, sid = load_song(source, variants)
    names = {slot: SLOTS.get(slot, 'slot%d' % slot) for slot in charts}
    codes = chart_codes(variants, names.values())
    files = {'0': keys}
    for c in sorted(set(codes.values()) - {'0'}):
        files[c] = load_keys(source, c)
    by_code = {c: {slot: ev for slot, ev in charts.items() if codes[names[slot]] == c} for c in files}
    tracks = {c: backing_track(chs, files[c]) if chs else None for c, chs in by_code.items()}
    busy, rushed = busy_load(charts, lambda slot: files[codes[names[slot]]], lambda slot: tracks[codes[names[slot]]],
                             level, rush)
    return {names[k]: v for k, v in busy.items()}, {names[k]: v for k, v in rushed.items()}


def stream_start(source):
    """ms at which the --native stream's track (backing_track) starts in the charts; None without one."""
    charts, keys, sid = load_song(source)
    track = backing_track(charts, keys)
    if not track:
        return None
    return min(t for ev in charts.values() for t, k, p, v in ev if k == 7 and v == track)


# music_data +0x684: one character per chart in this order; '0' = the song's own keysound file
VARIANT_ORDER = ['SPB', 'SPN', 'SPH', 'SPA', 'SPX', 'DPB', 'DPN', 'DPH', 'DPA', 'DPX']
# record bank groups (bank +0, stream +4), picked by difficulty (DIFFICULTY_GROUPS); 0xe8 is the fallback
GROUP_FIELD = {'H': 0xe8, 'A': 0xf0, 'N': 0xf8, 'B': 0xf8, 'X': 0x100, 'L': 0x100}
from keysound_bank import RATES_REVISION  # noqa: E402
GROUPS_REV = 2         # convert.json 'groups_rev': 2 = BEGINNER with NORMAL, Leggendaria alone (before: B alone, X with H)


def chart_codes(variants, names):
    """{chart name: keysound file code} from the 10-character +0x684 string ('0' when absent)."""
    v = (variants or '').ljust(10, '0')[:10]
    of = {name.replace('X', 'L'): code for name, code in zip(VARIANT_ORDER, v)}         # SLOTS says SPL for its SPX
    return {n: of.get(n.replace('X', 'L'), '0').replace('\0', '0') or '0' for n in names}


def one_numbering(song, charts, keys, variants):
    """(charts, keys) with every keysound file the charts use (--variants) in one list, the files one after another
    and each chart's sounds renumbered into it: the legacy layout then builds its banks as for one file."""
    names = {slot: SLOTS.get(slot, 'slot%d' % slot) for slot in charts}
    codes = chart_codes(variants, names.values())
    if set(codes.values()) <= {'0'}:
        return charts, keys
    offset, combined = {'0': 0}, list(keys)
    for c in sorted(set(codes.values()) - {'0'}):
        offset[c] = len(combined)
        combined += load_keys(song, c)
    return ({slot: [(t, k, p, v + offset[codes[names[slot]]] if v and k in (2, 3, 7) else v) for t, k, p, v in ev]
             for slot, ev in charts.items()}, combined)


def write_chart(a, report, name, events, played, head=0.0, **more):
    """OUT/<name>.bin and its report row. events: the arcade's; played: the same with the bank's slots."""
    hell = a.hell or is_hell(events)
    holds = H.from_events(events, hell=hell, time=tick, ticks_per_ms=1000 / CLOCK)
    ply, warnings = empress_events(played, holds, keysounds=True, bgm_slots=True, head=head)
    (a.output / (name + '.bin')).write_bytes(encrypt(ply))
    notes = sum(1 for e in events if e[1] in (0, 1))
    bpms = sorted({round(e[3] / e[2], 2) if e[2] else e[3] for e in events if e[1] == 4})
    report['charts'][name] = {'notes': notes, 'holds': len(holds), 'mss_joints': len(A.mss_joints(events)), 'hcn': hell,
                              'total': notes + len(holds), 'bpm': [bpms[0], bpms[-1]] if bpms else None,
                              'warnings': warnings, **more}
    if warnings:                                        # counts: in convert.json
        print('%s: %s' % (name, '; '.join(warnings)))


def write_report(a, report):
    report.update(bank_budget=a.bank_budget, levelled=True)
    (a.output / 'convert.json').write_text(json.dumps(report, indent=1) + '\n', encoding='utf-8')


def unheard_music(charts, keys_for, track_for, codes, names, files, tracks, lengths):
    """The charts whose bank would hold BGM beyond SPU_ROOM: their own, or the track of a keysound file that is not their group's stream."""
    from keysound_bank import adpcm_bytes
    out = {names[slot] for slot, ev in charts.items()
           if any(b and adpcm_bytes(n) > SPU_ROOM for t, s, b, ms, n in _bank_plays(ev, keys_for(slot), track_for(slot), lengths))}
    for field in {GROUP_FIELD.get(n[-1], 0xe8) for n in names.values()}:
        here = [n for n in names.values() if GROUP_FIELD.get(n[-1], 0xe8) == field]
        if len({files[codes[n]][tracks[codes[n]] - 1].get('wav') for n in here if tracks.get(codes[n])}) > 1:
            out |= set(here)
    return sorted(out)


class TooBusy(Exception):
    """A song not for the native layout: ({chart: busy s}, {chart: rush s}), as in its convert.json."""


def native(a, charts, keys, sid, too_busy=None):
    """--native: the CS disc's layout (see the --native help). With per-chart keysound files
    (--variants), each difficulty group (GROUP_FIELD) gets a bank of the files its charts use, one after
    another, and a stream of the backing track of the file most of them use."""
    import numpy as np
    import keysound_bank as KB
    import spu_adpcm as S
    global native_timing
    native_timing = True
    names = {slot: SLOTS.get(slot, 'slot%d' % slot) for slot in charts}
    codes = chart_codes(a.variants, names.values())
    files = {'0': keys}
    for c in sorted(set(codes.values()) - {'0'}):
        files[c] = load_keys(a.song, c)
    by_code = {c: {slot: ev for slot, ev in charts.items() if codes[names[slot]] == c} for c in files}
    tracks = {c: backing_track(chs, files[c]) if chs else None for c, chs in by_code.items()}
    report = {'song': sid, 'keysounds': len(keys), 'charts': {}, 'layout': 'native', 'native_revision': NATIVE_REVISION,
              'variants': {n: c for n, c in codes.items() if c != '0'}, 'banks': {}, 'groups': {}, 'groups_rev': GROUPS_REV,
              'rates_revision': RATES_REVISION}
    lengths = {}                                            # each sound decoded once for every chart's count
    keys_of, track_of = lambda slot: files[codes[names[slot]]], lambda slot: tracks[codes[names[slot]]]
    peaks = {slot: v['voices'] for slot, v in chart_load(charts, keys_of, track_of, lengths=lengths).items()}
    report['voices'] = {names[slot]: v for slot, v in peaks.items()}
    busy, rushed = busy_load(charts, keys_of, track_of, lengths=lengths)
    report['busy'] = {'level': BUSY_VOICES, 'seconds': {names[slot]: v for slot, v in busy.items()},
                      'rush_level': RUSH_STARTS, 'rush': {names[slot]: v for slot, v in rushed.items()}}
    if too_busy and too_busy(report['busy']['seconds'], report['busy']['rush']):
        raise TooBusy(report['busy']['seconds'], report['busy']['rush'])
    simple = set(codes.values()) == {'0'}
    groups = {}
    for slot, n in names.items():
        groups.setdefault(GROUP_FIELD.get(n[-1], 0xe8), []).append(slot)
    if 0xe8 not in groups:                                   # the fallback group must hold a bank
        groups[0xe8] = []
    opening, long = opening_track(charts, keys) if simple else (None, [])
    easing = opening and (len(long) > 1 or max(peaks.values(), default=0) >= BUSY_VOICES)
    if easing:
        tracks['0'] = opening
    else:
        long = []
    # when a group's music starts, its track first: the groups with other times have a stream of their own
    starts_of = {field: min((tuple(track_start(charts[s], v) for v in [track_of(s)] + long) for s in here if track_of(s)), default=None)
                 for field, here in groups.items()}
    eased_at = {}
    for starts in set(starts_of.values()) - {None} if easing else ():
        eased_at[starts] = eased_events({s: charts[s] for field, here in groups.items() if starts_of[field] == starts for s in here}, tracks['0'])
    eased_in = {slot: eased_at.get(starts_of[field], set()) for field, here in groups.items() for slot in here}
    eased = set().union(*eased_at.values())
    left = {slot: [e for e in ev if not (e[1] == 7 and (e[0], e[3]) in eased_in[slot])] for slot, ev in charts.items()}
    unheard = unheard_music(left, keys_of, track_of, codes, names, files, tracks, lengths)
    if unheard and too_busy:
        raise TooBusy(report['busy']['seconds'], report['busy']['rush'])
    if unheard:
        print('music too long for the sound memory stays in the bank: ' + ', '.join(unheard))
    if eased:
        after = chart_load(left, keys_of, track_of, lengths=lengths)
        report['eased'] = {'events': len(eased), 'voices': {names[slot]: v['voices'] for slot, v in after.items()}}
        print('%d sounds at once, the game has voices for %d: %d BGM events every chart shares play from the stream, %d at once left'
              % (max(peaks.values()), BUSY_VOICES, len(eased), max(v['voices'] for v in after.values())))
    built = {}
    sound_volume, volume = song_levels.of_volume(a.volume)
    for field in sorted(groups):
        slots_here = groups[field]
        used = [codes[names[s]] for s in slots_here] or ['0']
        order = sorted(set(used), key=lambda c: (c != '0', c))
        lead = max(order, key=lambda c: (used.count(c), c == '0'))      # the file whose backing track streams
        key = (tuple(order), lead, starts_of[field])
        if key not in built or built[key][4] and not eased:    # a stream mixed for its slots is the group's own
            tag = '' if simple else '_' + ''.join(order) + ('' if len(order) == 1 else '-' + lead)
            # one numbering for the group: the files one after another; with several files a sound that is
            # byte-identical to one already in (KAI-DEN's SP and DP files are mostly the same) is that one
            index, combined, seen = {}, [], {}
            for c in order:
                for v in range(1, len(files[c]) + 1):
                    w = files[c][v - 1].get('wav') or b''
                    h = hashlib.sha256(w).digest() if len(order) > 1 and w else None
                    if h is not None and h in seen:
                        index[(c, v)] = seen[h]
                    else:
                        combined.append(files[c][v - 1])
                        index[(c, v)] = len(combined)
                        if h is not None:
                            seen[h] = len(combined)
            gev = {s_: [(t, k, p, index.get((codes[names[s_]], v), 0) if v and k in (2, 3, 7) else v)
                        for t, k, p, v in charts[s_]] for s_ in slots_here}
            track = index.get((lead, tracks[lead])) if tracks.get(lead) else None
            sounds = list(range(1, len(combined) + 1))
            mixed = eased_at.get(starts_of[field], set())   # (ms, sound) BGM events this group's stream carries
            if eased:
                sounds = sorted({v for ev in left.values() for t, k, p, v in ev if v and k in (2, 3, 7)} | {track})
                if len(sounds) > NATIVE_MAX_SLOTS:
                    raise ValueError('%d sounds still played; an EMPRESS bank has %d slots' % (len(sounds), NATIVE_MAX_SLOTS))
            elif len(sounds) + (not track) > NATIVE_MAX_SLOTS:
                # More sounds than a bank has slots. The BGM every chart of the group plays at the same
                # time, from sounds no note of them plays, goes into the group's stream with the backing track (the
                # layout of --stream common); the bank keeps what the charts still play.
                if not track:
                    raise ValueError('%d sounds and no backing track to mix BGM into; an EMPRESS bank has %d slots'
                                     % (len(combined), NATIVE_MAX_SLOTS))
                keyed = keyed_sounds(gev)
                sets_ = [set((t, v) for t, k, p, v in ev if k == 7 and v) for ev in gev.values()]
                start_ = min(t for ev in gev.values() for t, k, p, v in ev if k == 7 and v == track)
                common_ = set.intersection(*sets_) if sets_ else set()
                mixed = {(t, v) for t, v in common_ if v not in keyed and v != track and t >= start_}
                used_here = {v for ev in gev.values() for t, k, p, v in ev
                             if v and ((k in (2, 3)) or (k == 7 and (t, v) not in mixed))}
                used_here.add(track)
                sounds = sorted(used_here)
                print('%d sounds, more than a bank\'s %d slots: %d BGM events mixed into the stream, %d sounds left'
                      % (len(combined), NATIVE_MAX_SLOTS, len(mixed), len(sounds)))
                if len(sounds) > NATIVE_MAX_SLOTS:
                    raise ValueError('%d sounds still played by the %s charts; an EMPRESS bank has %d slots'
                                     % (len(sounds), '/'.join(names[s_] for s_ in slots_here), NATIVE_MAX_SLOTS))
            # The game takes slot 1 for the stream's start and plays nothing of its own there (0x1ebc40, 0x13ca88)
            if not track:
                combined.append({'pcm': (44100, np.zeros((2, 28), np.int16))})
            first = track or len(combined)
            sounds = [first] + [x for x in sounds if x != first]
            alias = sounds[1] if track and len(sounds) > 1 else None
            data, slots, info = KB.build('SP', sounds, combined, sound_volume, 1.0, a.bank_budget or None,
                                         aliases={track: alias} if track and alias else None)
            bank = 'keys_%x.bank' % field if mixed and not eased else 'keys%s.bank' % tag
            (a.output / bank).write_bytes(data)
            report['banks'][bank] = dict(info, files=order)
            bank_warning(bank, info)
            stream, head = None, 0.0
            if track:
                # The game starts the stream at the chart's event for the track's slot (the stream replaces that slot),
                # not at the chart's start: so the stream begins with the track itself (silence in front would make
                # the backing track late).
                start = min(t for ev in gev.values() for t, k, p, v in ev if k == 7 and v == track)
                head = track_head(start)
                rate, mix, rinfo = render([(0, 7, 0, track)] + [(t - start, 7, 0, v) for t, v in sorted(mixed)],
                                          combined, bgm_only=True)
                loud, heard = int(np.abs(mix).max()) * NATIVE_STREAM_GAIN, volume
                if mixed and loud > 32767:                  # more than a sample holds: quieter data, played that much louder
                    heard = min(127, -(-volume * loud // 32767))
                mix = np.clip(np.round(mix * NATIVE_STREAM_GAIN * volume / heard), -32768, 32767).astype(np.int16)
                mix = np.hstack([np.zeros((2, NATIVE_STREAM_LEAD + round(head * rate / 1000)), np.int16), mix])
                stream = 'stream%s.bin' % (('_%x' % field) if mixed and not eased else '' if simple else '_' + lead)
                if stream in report.get('streams', {}) and any(k[1] == lead and k[2] != starts_of[field] for k in built):
                    stream = 'stream_%x.bin' % field
                if not (a.output / stream).is_file():
                    (a.output / stream).write_bytes(S.stream(mix, rate, volume=int(heard)))
                report.setdefault('streams', {})[stream] = dict(rinfo, file=lead, sound=tracks[lead], start_ms=start, head_ms=head,
                                                                seconds=round(mix.shape[1] / rate, 2), volume=int(heard))
            built[key] = (bank, stream, slots, index, mixed, head)
        bank, stream, slots, index, mixed, head = built[key]
        report['groups']['%#x' % field] = {'bank': bank, 'stream': stream, 'charts': [names[s] for s in slots_here]}
        for slot in slots_here:
            events, name, c = charts[slot], names[slot], codes[names[slot]]
            ev = [(t, k, p, index.get((c, v), 0) if v and k in (2, 3, 7) else v) for t, k, p, v in events]
            if mixed:                                   # these play from the stream
                ev = [e for e in ev if not (e[1] == 7 and (e[0], e[3]) in mixed)]
            write_chart(a, report, name, events, KB.remap(ev, slots, bgm=True), head=head, keysound_file=c)
    # the single-file case keeps the earlier report fields
    if simple:
        report['stream'] = next(iter(report.get('streams', {}).values()), None)
    write_report(a, report)


def bank_warning(bank, info):
    """A bank's statistics stay in convert.json; only a warning from building it is shown."""
    if 'warning' in info:
        print('%s: %s' % (bank, info['warning']))


def bank_shares(sides, sounds_of, keys, budget):
    """The sides (SP, DP) of a difficulty group by the bank they use: one for both where that costs no sound quality,
    else one each."""
    if len(sides) < 2 or not budget:
        return [sides]
    import keysound_bank as KB
    both = sounds_of([m for _, members in sides for m in members])
    fits = len(set(KB.identical(both, keys).values())) <= KB.MAX_SLOT and KB.full_bytes(both, keys) <= budget
    return [sides] if fits else [[side] for side in sides]


def streamed(a, charts, keys, sid):
    """Without --native, for songs with more sounds at once than the game has voices: SP and DP of every difficulty have
    a stream with the BGM, and a bank with the sounds of their notes (one for both where it fits). BGM a stream cannot
    carry (BEGINNER's own, beside NORMAL) is premixed into the bank."""
    import numpy as np
    import keysound_bank as KB
    charts, keys = one_numbering(a.song, charts, keys, a.variants)
    names = {slot: SLOTS.get(slot, 'slot%d' % slot) for slot in charts}
    global native_timing
    report = {'song': sid, 'keysounds': len(keys), 'charts': {}, 'groups_rev': GROUPS_REV, 'layout': 'split',
              'rates_revision': RATES_REVISION,
              'streamed_revision': STREAMED_REVISION, 'groups': {}, 'banks': {},
              'variants': {n: c for n, c in chart_codes(a.variants, names.values()).items() if c != '0'}}
    whole, sides_of, streams = charts, {}, {}
    for group, members in DIFFICULTY_GROUPS.items():
        for dp in (0, 1):
            side = [m for m in members if m in charts and (m >= 6) == dp]
            if side:
                field = DIFFICULTY_FIELDS[group] + 2 * dp
                sides_of.setdefault(group, []).append((field, side))
                streams[field] = stream_charts(whole, side)
    start_with = {m: shared for members, shared in streams.values() for m in members}
    rest = {m: [e for e in ev if not (e[1] == 7 and e[3] and (e[0], e[3]) in start_with.get(m, ()))] for m, ev in whole.items()}
    charts, keys = premix_bgm(rest, keys)
    native_timing = True                                # the notes allow for the stream's start, and so does the premixed BGM, from its first piece on
    charts = {m: [(max(e[0], 1), *e[1:]) if e[1] == 7 else e for e in ev] for m, ev in charts.items()}
    gain = song_levels.stored(a.volume)                 # as loud as the arcade has the song, all its charts alike
    keys = keys + [{'pcm': (44100, np.zeros((2, 28), np.int16))}]                   # slot 1: the stream's start
    start = len(keys)
    charts = {m: [(0, 7, 0, start)] * (m in start_with) + ev for m, ev in charts.items()}

    def sounds_of(members):
        notes = KB.player_sounds(*(charts[m] for m in members))
        return [start] + notes + [v for v in KB.bgm_sounds(*(charts[m] for m in members)) if v not in {start, *notes}]
    seconds = max(max(e[0] for e in ev) for ev in whole.values()) / 1000 + 2
    slots_of, written = {}, {}
    for group, sides in sides_of.items():
        for users in bank_shares(sides, sounds_of, keys, a.bank_budget):
            members = [m for _, side in users for m in side]
            tag = group if len(users) == len(sides) else group + ('_DP' if members[0] >= 6 else '_SP')
            sounds = sounds_of(members)
            same = KB.identical(sounds, keys)                                       # one slot for sounds with the same audio
            data, slots, info = KB.build('SP', [v for v in sounds if same[v] == v], keys, song_levels.MIXED[0], gain, a.bank_budget or None)
            slots.update({v: slots[same[v]] for v in sounds if same[v] != v})
            slots_of.update({m: slots for m in members})
            bank = 'keys_%s.bank' % tag
            (a.output / bank).write_bytes(data)
            report['banks'][tag] = info
            bank_warning(bank, info)
            for field, side in users:
                in_stream, shared = streams[field]
                data, length = group_stream(shared, keys, gain, seconds)
                stream = 'stream_%x.bin' % field
                name = written.setdefault(hashlib.sha256(data).digest(), stream)
                if name == stream:                                                  # an identical one is shared, not copied
                    (a.output / name).write_bytes(data)
                report['groups']['%#x' % field] = {'bank': bank, 'stream': name, 'charts': [names[m] for m in side],
                                                   'stream_charts': [names[m] for m in in_stream],
                                                   'shared_bgm_events': len(shared), 'seconds': length}
    for slot, events in sorted(charts.items()):
        write_chart(a, report, names[slot], events, KB.remap(events, slots_of[slot], bgm=True))
    write_report(a, report)


def main(argv=None, too_busy=None):
    """too_busy: of {chart: busy s} and {chart: rush s}, whether --native is to stop there with TooBusy."""
    # a conversion starts from the module's first state: arcade_batch runs several in one process (native,
    # then the legacy layout for a busy song), and native timing left on broke premix_bgm's piece ticks
    global native_timing
    native_timing = False
    A.pcm_clear()                                       # decoded keysounds of the last song
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('song', type=Path, help='<id>.ifs, or a folder holding <id>.1 and <id>.2dx')
    p.add_argument('output', type=Path)
    p.add_argument('--bank-budget', type=int, default=BANK_BUDGET,
                   help='largest bank in bytes (default %d: what the play workspace holds; sounds up to 6 s go to '
                        '32 or 24 kHz to fit. 0 = no limit' % BANK_BUDGET)
    p.add_argument('--native', action='store_true',
                   help='EMPRESS\'s own layout, as on the CS disc: every arcade sound in one bank at full level, slot n = arcade sound n, every chart\'s '
                        'events kept (BGM bank-triggered), and a stream of the backing track (the BGM sound every chart '
                        'starts, no note plays) at 0.965, its own slot pointed at the next sound\'s sample, both at the arcade '
                        'volume (--volume). Without it: each chart\'s BGM in a stream, little but the notes\' sounds in '
                        'the banks (streamed)')
    p.add_argument('--variants', default='', help='music_data +0x684, the keysound file per chart '
                   '(10 characters, %s; 0 = <id>.2dx, c = <id>c.2dx)' % ' '.join(VARIANT_ORDER))
    p.add_argument('--volume', type=int, default=127, help='the song\'s arcade volume (music_data +0x680, 0..127); '
                   'with --native the sounds and the stream play by it (song_levels.py)')
    p.add_argument('--hell', action='store_true', help='treat holds as HCN/HBSS even without the type-13 HCN event')
    a = p.parse_args(argv)
    charts, keys, sid = load_song(a.song, a.variants)
    a.output.mkdir(parents=True, exist_ok=True)
    if a.native:
        return native(a, charts, keys, sid, too_busy)
    streamed(a, charts, keys, sid)


if __name__ == '__main__':
    try:
        main()
    except (ValueError, OSError) as e:
        print('arcade_convert: ' + str(e), file=sys.stderr)
        sys.exit(1)
