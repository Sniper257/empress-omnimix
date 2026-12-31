"""Arcade songs' music at 32 kHz where everything has to fit on a 4.7 GB DVD (dvd_size.py): a quarter smaller, for better movies.

The disc has music at 32 kHz too: the game takes a stream's rate from its header. The sounds that keys play stay.
The sound chip steps in 1/4096 of 48 kHz: 32 kHz plays at 2730/4096, 31992 Hz, and falls 29 ms behind the keys in two
minutes. The music is made at the rate it plays at (EVEN). What was made waits in a folder for the next time.
"""
import hashlib
import os
import shutil
import struct
import subprocess
from concurrent.futures import ProcessPoolExecutor
from fractions import Fraction
from itertools import repeat
from pathlib import Path

import spu_adpcm as S

RATE = 32000
PLAYED = Fraction(48000 * (RATE * 4096 // 48000), 4096)
HEADER, RATE_AT, VOLUME_AT, EVEN_AT = 0x800, 0x18, 0x28, 0x7f0
EVEN = b'EVEN'          # in the header's unused end
REVISION = b'1'         # raised when music is lowered in another way


def rate(path):
    """A stream's rate, None if it is not one."""
    with open(path, 'rb') as f:
        head = f.read(HEADER)
    if len(head) < HEADER or struct.unpack_from('<I', head)[0] != S.STREAM_MAGIC:
        return None
    return struct.unpack_from('<I', head, RATE_AT)[0]


def unlike(folder, whole):
    """Whether a song's music was lowered to RATE although it is wanted whole, or without allowing for the rate it plays at."""
    for path in Path(folder).glob('stream*.bin'):
        if rate(path) == RATE:
            with open(path, 'rb') as f:
                f.seek(EVEN_AT)
                return whole or f.read(len(EVEN)) != EVEN
    return False


def lower(path, kept=None):
    """Make a stream again at RATE, or take it from the folder `kept`, which gets it otherwise. Returns its name there."""
    data = path.read_bytes()
    name = hashlib.sha256(REVISION + data).hexdigest()[:32] + '.bin'
    tmp = path.with_name(path.name + '.tmp')
    if kept and (kept / name).is_file():
        shutil.copyfile(kept / name, tmp)
    else:
        tmp.write_bytes(lowered(data, path))
        if kept:
            part = kept / (name + '.%d.tmp' % os.getpid())
            shutil.copyfile(tmp, part)
            os.replace(part, kept / name)
    os.replace(tmp, path)
    return name


def lowered(data, path):
    """A stream at RATE, as loud as it was."""
    import numpy as np
    _, _, start, size, loop, _, was, channels, _, interleave, volume, _ = struct.unpack_from('<12I', data)
    if channels != 2 or interleave != 16 or loop or start + size > len(data):
        raise ValueError('%s: not an arcade song\'s stream' % path)
    frames = np.frombuffer(S.disguise(data[start:start + size], S.STREAM_DELTA, reverse=True), np.uint8).reshape(-1, 2, 16)
    pcm = np.stack([S.decode(frames[:, c].tobytes()) for c in (0, 1)], 1).astype('<i2')
    ratio = PLAYED / was
    scale = max(1, was // ratio.denominator)                     # ffmpeg takes whole rates: only their ratio counts
    cmd = ['ffmpeg', '-nostdin', '-v', 'error', '-f', 's16le', '-ar', str(ratio.denominator * scale), '-ac', '2', '-i', '-', '-af',
           'aresample=%d:filter_size=128:cutoff=0.97' % (ratio.numerator * scale), '-f', 's16le', '-']
    out = np.frombuffer(subprocess.run(cmd, input=pcm.tobytes(), stdout=subprocess.PIPE, check=True).stdout, '<i2').reshape(-1, 2)
    made = bytearray(S.stream([out[:, 0], out[:, 1]], RATE, volume=volume))
    made[EVEN_AT:EVEN_AT + len(EVEN)] = EVEN
    return made


def lower_all(root, progress=print, kept=None):
    """The music of every arcade song in the folder that is not at RATE yet; kept: the folder for what was made. Returns how
    many files were changed."""
    music = {p: rate(p) for p in sorted(Path(root).glob('songs/*/*/stream*.bin'))}
    due = [p for p, r in music.items() if (r or 0) > RATE]
    if not due:
        return 0
    progress('music: %d files to 32 kHz, which leaves more room for the movies' % len(due))
    before = sum(p.stat().st_size for p in due)
    if kept:
        kept.mkdir(parents=True, exist_ok=True)
    names = set()
    with ProcessPoolExecutor(os.cpu_count() or 2) as pool:
        for n, name in enumerate(pool.map(lower, due, repeat(kept)), 1):
            names.add(name)
            if n % 50 == 0:
                progress('music: %d of %d' % (n, len(due)))
    if kept and RATE not in music.values():                 # all of it was looked at: the rest is of songs as they were
        for path in kept.iterdir():
            if path.name not in names:
                path.unlink()
    progress('music: %.2f GB less' % ((before - sum(p.stat().st_size for p in due)) / 1e9))
    return len(due)
