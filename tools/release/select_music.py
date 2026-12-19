#!/usr/bin/env python3
"""The arcade's song select music for the launcher's Select music choice.

  py select_music.py CONTENTS MEGAMIX

Any arcade version the importer reads gives its own choice, named after its style: CONTENTS/data/sound/system/0 holds
its song select loop (TRACKS). It becomes an EMPRESS menu stream that loops as the game's own do (spu_adpcm.stream),
as loud as EMPRESS's select music, in MEGAMIX/music/select_<style>-<hash>.bin; music/music.txt lists one
`select <file> <name>` line per arcade version imported. The launcher puts the chosen one in the place of file 44,
EMPRESS's own select music.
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
FILE_TABLE, FILE_LBA0, EMPRESS_FILE = 0x23c2f0, 0x1c7b1, 44    # launcher/main.c: the game's file table, file 44


def source(contents):
    """The select loop's .sd9, or None."""
    folder = Path(contents) / 'data' / 'sound' / 'system' / '0'
    return next((folder / (t + '.sd9') for t in TRACKS if (folder / (t + '.sd9')).is_file()), None)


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
    return folder, name + ' (AC)'


def stream(sd9):
    """The .sd9's sound as a looping EMPRESS stream."""
    import numpy as np
    data = Path(sd9).read_bytes()
    at = data.find(b'RIFF')
    if at < 0:
        raise ValueError('%s holds no WAV' % sd9)
    rate, pcm = A.pcm(data[at:])
    mono = pcm.astype(np.float64).mean(0)
    rms = math.sqrt(float((mono ** 2).mean())) or 1.0
    volume = max(1, min(0x7f, round(LOUDNESS * 0x7f / rms)))
    return S.stream([pcm[0], pcm[-1]], rate, volume=volume, loop=True)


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


def read_list(megamix):
    path = Path(megamix) / 'music' / LIST
    lines = path.read_text(encoding='utf-8').splitlines() if path.is_file() else []
    return [l.split(' ', 2) for l in lines if l.startswith('select ') and len(l.split(' ', 2)) == 3]


def build(contents, megamix, progress=print):
    """Adds or refreshes this arcade version's select music; returns its music.txt name, or None."""
    sd9, found = source(contents), style(contents)
    if not sd9 or not found:
        progress('no song select music in %s' % contents)
        return None
    folder, name = found
    data = stream(sd9)
    out = Path(megamix) / 'music'
    out.mkdir(exist_ok=True)
    rel = 'music/select_%s-%s.bin' % (folder, hashlib.sha256(data).hexdigest()[:12])
    target = Path(megamix) / rel
    if not target.is_file():
        tmp = target.with_suffix('.tmp')
        tmp.write_bytes(data)
        tmp.replace(target)
    kept = [e for e in read_list(megamix) if e[2] != name]
    for _, old, _ in (e for e in read_list(megamix) if e[2] == name and e[1] != rel):
        (Path(megamix) / old).unlink(missing_ok=True)
    tmp = out / (LIST + '.tmp')
    tmp.write_text(''.join('select %s %s\n' % (r, n) for _, r, n in kept + [['select', rel, name]]), encoding='utf-8')
    tmp.replace(out / LIST)
    progress('%s: %s (%d KB)' % (name, rel, len(data) // 1024))
    return name


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('contents', type=Path)
    p.add_argument('megamix', type=Path)
    a = p.parse_args(argv)
    build(a.contents, a.megamix)


if __name__ == '__main__':
    main()
