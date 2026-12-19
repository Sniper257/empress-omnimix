#!/usr/bin/env python3
"""Arcade menu music loops for the launcher's Select music choice.

  py select_music.py MEGAMIX [CONTENTS ...]

converts the wanted loops of each CONTENTS and of every arcade folder in MEGAMIX/music/sources.txt (other versions'
arcade data added in the Builder for their menu music alone: their songs are not imported).

Every menu loop of an arcade version the importer reads (CONTENTS/data/sound/system/0/syssd_bgm_*.sd9: song select,
season, events, BPL, STEP UP ...; loops() lists them) can be a choice; MEGAMIX/music/wanted.txt says which
(`<style folder> <loop>` lines, the Builder's picker writes it; a version it does not name gives its song select
loop, TRACKS). Each becomes an EMPRESS menu stream that loops as the game's own do, its intro played once
(spu_adpcm.stream), as loud as EMPRESS's select music, in MEGAMIX/music/<style folder>/<loop>-<hash>.bin;
music/music.txt lists them as `select <file> <name>`, and a loop's decide jingle (played once when a song is picked;
decide_of) as `decide <loop file> <jingle file>`. The launcher puts the chosen loop in the place of file 44, EMPRESS's
own select music, and its jingle, or silence for a loop without one, in the place of the sound a pick plays.
"""
import argparse
import hashlib
import math
import struct
import sys
import wave
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import arcade_batch as B  # noqa: E402
import arcade_data as A  # noqa: E402
import spu_adpcm as S  # noqa: E402

# each arcade version's song select loop, the first found: BISTROVER (28) to ZINRAI (34) name it default_l3 (l2 is the
# same loop with an intro, played first); an earlier version's name goes here once its data has been looked at
TRACKS = ('syssd_bgm_default_l3', 'syssd_bgm_default')
LOUDNESS = 4120          # EMPRESS's select music (file 44): RMS of its decoded samples x its volume 0x33 / 0x7f
LIST = 'music.txt'
WANTED = 'wanted.txt'
SOURCES = 'sources.txt'
NONE = '-'                # a wanted.txt line `<style folder> -`: none of that version's loops
NAME_MAX = 27             # the launcher's names (main.c musics[].name)
DECIDE = '_decide'        # a jingle after a pick
LAYERS = ('_l0', '_l1', '_l2')             # the select loop's layers, and itself with its intro
FILE_TABLE, FILE_LBA0, EMPRESS_FILE = 0x23c2f0, 0x1c7b1, 44    # launcher/main.c: the game's file table, file 44


def folder_of(contents):
    return Path(contents) / 'data' / 'sound' / 'system' / '0'


def source(contents):
    """The select loop's .sd9, or None."""
    folder = folder_of(contents)
    return next((folder / (t + '.sd9') for t in TRACKS if (folder / (t + '.sd9')).is_file()), None)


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


def loops(contents):
    """[(track, .sd9)] of CONTENTS's menu loops, its song select loop first."""
    folder, select = folder_of(contents), source(contents)
    found = sorted(p for p in folder.glob('syssd_bgm_*.sd9')
                   if p != select and DECIDE not in p.stem and not p.stem.endswith(LAYERS))
    return [(p.stem, p) for p in ([select] if select else []) + found]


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
    (arena_bpl_season3: arena_decide_bpl_season3)."""
    stem, folder = Path(sd9).stem, Path(sd9).parent
    head, _, rest = stem[len('syssd_bgm_'):].partition('_')
    names = [stem + DECIDE] + (['syssd_bgm_%s%s_%s' % (head, DECIDE, rest)] if rest else [])
    return next((folder / (n + '.sd9') for n in names if (folder / (n + '.sd9')).is_file()), None)


def loop_points(sd9):
    """(first, end) samples of the .sd9's repeating part: its header's loop points (bytes of 16-bit stereo, +0x14
    and +0x18, used when +0x1c is set), else all of it (end None)."""
    start, end, on = struct.unpack_from('<IIH', Path(sd9).read_bytes(), 0x14)
    return (start // 4, end // 4) if on and end > start else (0, None)


def stream(sd9, volume=None, loop=True):
    """(EMPRESS stream, its volume) of the .sd9's sound: looping, its intro (before the loop point) played once, as loud
    as EMPRESS's select music; or played once (a jingle, at its loop's volume)."""
    import numpy as np
    data = Path(sd9).read_bytes()
    at = data.find(b'RIFF')
    if at < 0:
        raise ValueError('%s holds no WAV' % sd9)
    rate, pcm = A.pcm(data[at:])
    first, end = loop_points(sd9)
    pcm = pcm[:, :end]
    if first >= pcm.shape[1]:
        first = 0
    if volume is None:
        mono = pcm.astype(np.float64).mean(0)
        rms = math.sqrt(float((mono ** 2).mean())) or 1.0
        volume = max(1, min(0x7f, round(LOUDNESS * 0x7f / rms)))
    return S.stream([pcm[0], pcm[-1]], rate, volume=volume, loop=first if loop else None), volume


def empress(megamix):
    """EMPRESS's own select music (file 44) in MEGAMIX, from the game's file table and EMPRESS/base.txt."""
    m = Path(megamix)
    exe = (m / 'EMPRESS' / 'SLPM_552.21').read_bytes()
    at, _, size = struct.unpack_from('<3I', exe, FILE_TABLE - 0x100000 + 0x80 + 12 * EMPRESS_FILE)
    for line in (m / 'EMPRESS' / 'base.txt').read_text(encoding='utf-8').splitlines():
        p = line.split()
        if len(p) == 5 and p[0] == 'E' and int(p[1]) == FILE_LBA0 + at and int(p[3]) == size:
            return m / p[4]
    raise FileNotFoundError('EMPRESS select music')


def preview(source, wav):
    """A select music (.sd9, or an EMPRESS stream) as a 16-bit WAV, to listen to on the PC."""
    data = Path(source).read_bytes()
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
    """[[style folder, loop, name, .sd9, has a decide jingle]] of CONTENTS's menu loops ([] if it is no arcade data)."""
    found = style(contents)
    if not found:
        return []
    found_loops = loops(contents)
    named = labels(found[1], [t for t, _ in found_loops])
    return [[found[0], t, named[t], str(p), bool(decide_of(p))] for t, p in found_loops]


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
    return None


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


def chosen(contents, megamix):
    """The tracks of CONTENTS's loops() that music/wanted.txt asks for (its song select loop when it names none)."""
    found = style(contents)
    tracks = [t for t, _ in loops(contents)]
    if not found or not tracks:
        return []
    wanted = read_wanted(megamix).get(found[0])
    return [t for t in tracks if t in wanted] if wanted is not None else tracks[:1] if source(contents) else []


def build(contents, megamix, progress=print):
    """This arcade version's wanted loops into music/ (others of its own taken out); returns their names."""
    found = style(contents)
    if not found:
        progress('no arcade version found in %s' % contents)
        return []
    folder, style_name = found
    m, out = Path(megamix), Path(megamix) / 'music' / folder
    files = dict(loops(contents))
    named = labels(style_name, files)
    entries, decides, names = [], [], []
    for track in chosen(contents, megamix):
        data, volume = stream(files[track])
        rel = 'music/%s/%s-%s.bin' % (folder, track[len('syssd_bgm_'):], hashlib.sha256(data).hexdigest()[:12])
        save(m, rel, data)
        name = named[track]
        entries.append(['select', rel, name])
        names.append(name)
        jingle = decide_of(files[track])
        if jingle:
            once, _ = stream(jingle, volume, loop=False)
            jrel = 'music/%s/%s-%s.bin' % (folder, jingle.stem[len('syssd_bgm_'):], hashlib.sha256(once).hexdigest()[:12])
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
    (m / 'music').mkdir(exist_ok=True)
    tmp = m / 'music' / (LIST + '.tmp')
    tmp.write_text(''.join('%s %s %s\n' % tuple(e) for e in keep + entries + keep_decides + decides), encoding='utf-8')
    tmp.replace(m / 'music' / LIST)
    return names


def build_all(megamix, contents=(), progress=print):
    """build() for each of contents and every folder in music/sources.txt, each arcade version once."""
    done = set()
    for c in list(contents) + read_sources(megamix):
        found = style(c)
        if found and found[0] not in done:
            done.add(found[0])
            build(c, megamix, progress)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('megamix', type=Path)
    p.add_argument('contents', type=Path, nargs='*')
    a = p.parse_args(argv)
    build_all(a.megamix, a.contents)


if __name__ == '__main__':
    main()
