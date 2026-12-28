"""Arcade songs' music at 32 kHz where everything has to fit on a DVD (dvd_size.py): a quarter smaller, for better movies.

The disc has music at 32 kHz too: the game takes a stream's rate from its header. The sounds that keys play stay.
"""
import os
import struct
import subprocess
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import spu_adpcm as S

RATE = 32000
HEADER, RATE_AT, VOLUME_AT = 0x800, 0x18, 0x28


def rate(path):
    """A stream's rate, None if it is not one."""
    with open(path, 'rb') as f:
        head = f.read(HEADER)
    if len(head) < HEADER or struct.unpack_from('<I', head)[0] != S.STREAM_MAGIC:
        return None
    return struct.unpack_from('<I', head, RATE_AT)[0]


def lower(path):
    """Make a stream again at RATE, as loud as it was."""
    import numpy as np
    data = path.read_bytes()
    _, _, start, size, loop, _, was, channels, _, interleave, volume, _ = struct.unpack_from('<12I', data)
    if channels != 2 or interleave != 16 or loop or start + size > len(data):
        raise ValueError('%s: not an arcade song\'s stream' % path)
    frames = np.frombuffer(S.disguise(data[start:start + size], S.STREAM_DELTA, reverse=True), np.uint8).reshape(-1, 2, 16)
    pcm = np.stack([S.decode(frames[:, c].tobytes()) for c in (0, 1)], 1).astype('<i2')
    cmd = ['ffmpeg', '-nostdin', '-v', 'error', '-f', 's16le', '-ar', str(was), '-ac', '2', '-i', '-', '-af',
           'aresample=%d:filter_size=128:cutoff=0.97' % RATE, '-f', 's16le', '-']
    out = np.frombuffer(subprocess.run(cmd, input=pcm.tobytes(), stdout=subprocess.PIPE, check=True).stdout, '<i2').reshape(-1, 2)
    tmp = path.with_name(path.name + '.tmp')
    tmp.write_bytes(S.stream([out[:, 0], out[:, 1]], RATE, volume=volume))
    os.replace(tmp, path)


def lower_all(root, progress=print):
    """The music of every arcade song in the folder that is not at RATE yet. Returns how many files were made again."""
    due = [p for p in sorted(Path(root).glob('songs/*/*/stream*.bin')) if (rate(p) or 0) > RATE]
    if not due:
        return 0
    progress('music: %d files to 32 kHz, which leaves more room for the movies' % len(due))
    before = sum(p.stat().st_size for p in due)
    with ProcessPoolExecutor(os.cpu_count() or 2) as pool:
        for n, _ in enumerate(pool.map(lower, due), 1):
            if n % 50 == 0:
                progress('music: %d of %d' % (n, len(due)))
    progress('music: %.2f GB less' % ((before - sum(p.stat().st_size for p in due)) / 1e9))
    return len(due)
