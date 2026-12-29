"""What compiled.py has is what the plain Python of its modules gives."""
import random
import struct
import sys
import unittest
from pathlib import Path
from unittest import mock

import arcade_data
import arcade_frame
import chart_lz
import text_raster

sys.path.insert(0, str(Path(__file__).resolve().parent / 'vendor'))
from bemani.protocol.lz77 import Lz77Decompress, LzException  # noqa: E402

FAST = arcade_data.compiled()


def wave(rng, channels, block, per_block, size, predictors=7):
    coefs = [(256, 0), (512, -256), (0, 0), (192, 64), (240, 0), (460, -208), (392, -232)]
    data = bytearray(rng.randbytes(size))
    for start in range(0, size, block):
        for k in range(channels):
            if start + k < size:
                data[start + k] = rng.randrange(predictors)
    return {'channels': channels, 'block': block, 'data': bytes(data),
            'extra': struct.pack('<HH', per_block, 7) + b''.join(struct.pack('<hh', *c) for c in coefs)}


def plain(samples):
    return samples.tolist() if isinstance(samples, FAST.np.ndarray) else samples


@unittest.skipUnless(FAST, 'numba is missing')
class Compiled(unittest.TestCase):
    def test_msadpcm(self):
        rng = random.Random(1)
        for channels in (1, 2):
            for block, per_block in (128 * channels, 244), (70 * channels, 128), (70 * channels, 90), (70 * channels, 300):
                for size in (0, 5, block, 3 * block, 3 * block + 9 * channels, 4 * block + 3, 5 * block + 40):
                    info = wave(rng, channels, block, per_block, size)
                    self.assertEqual(plain(arcade_data._msadpcm(info, FAST)), arcade_data._msadpcm(info))
                    quiet = dict(info, data=bytes(b & 0x33 if n % block >= 7 * channels else b
                                                  for n, b in enumerate(info['data'])))
                    fast = arcade_data._msadpcm(quiet, FAST)
                    self.assertIsInstance(fast, FAST.np.ndarray)
                    self.assertEqual(plain(fast), arcade_data._msadpcm(quiet))
        info = wave(rng, 2, 256, 244, 2000)
        info['data'] = info['data'][:256] + b'\7' + info['data'][257:]
        for how in (None, FAST):
            self.assertRaises(arcade_data.FormatError, arcade_data._msadpcm, info, how)

    def test_chart_steps(self):
        rng = random.Random(3)
        for turn in range(120):
            size, kinds = rng.randint(0, 900), rng.choice((2, 5, 256))
            data = bytes(rng.randrange(kinds) for _ in range(size))
            data = (data * 3)[:rng.randint(size, 2 * size)] + bytes(rng.randint(0, 80)) if turn % 2 else data
            fast = FAST.chart_steps(FAST.np.frombuffer(data, 'u1'))
            self.assertEqual([tuple(s) for s in fast.tolist()], chart_lz.steps(data))

    def test_lz77(self):
        rng, plain_too = random.Random(4), 0
        for turn in range(600):
            data = bytes(rng.randrange(256) if rng.random() < .6 else rng.randrange(4) for _ in range(rng.randint(0, 120)))
            try:
                plain_one = b''.join(Lz77Decompress(data).decompress_bytes())
            except (IndexError, LzException):
                plain_one = None
            fast = FAST.lz77(FAST.np.frombuffer(data, 'u1'))
            self.assertEqual(plain_one, None if fast is None else fast.tobytes())
            plain_too += fast is None
        self.assertTrue(0 < plain_too < 600)

    def test_letters(self):
        rng = random.Random(5)
        for turn in range(150):
            w, h, x, y = (rng.randint(1, 60) for _ in range(4))
            size = rng.randint(1, 70), rng.randint(1, 70)
            pixels = bytes(rng.choice((0, 0, 255, rng.randrange(256))) for _ in range(w * h))
            made = []
            for fast in FAST, None:
                with mock.patch.object(text_raster, 'compiled', lambda: fast):
                    out = text_raster.Mask(w, h, pixels).resize(*size)
                    out.paste(text_raster.Mask(w, h, pixels), x - 40, y - 40)
                    made.append(bytes(out.p))
            self.assertEqual(*made)

    def test_places(self):
        rng, np = random.Random(2), FAST.np
        for turn in range(400):
            most = rng.choice((12, 40, 200))
            sizes = [(rng.randint(1, most), rng.randint(1, most)) for _ in range(rng.randint(1, 45))]
            sizes += sizes[:rng.randint(0, 3)]
            order = sorted(range(len(sizes)), key=lambda i: (-max(sizes[i]), -min(sizes[i])))
            for width in (256, 512):
                fast = FAST.places(np.array(sizes), np.array(order), width, 1024)
                self.assertEqual([tuple(p) for p in fast.tolist()], arcade_frame.places(sizes, order, width, 1024))


if __name__ == '__main__':
    unittest.main()
