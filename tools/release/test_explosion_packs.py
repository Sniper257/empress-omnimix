import struct
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import explosion_packs as X  # noqa: E402
import text_native as T  # noqa: E402


def frames(n=6, size=40):
    out = []
    for k in range(n):
        f = np.zeros((size, size, 3), np.uint8)
        r = 3 + 2 * k
        f[size // 2 - r:size // 2 + r, size // 2 - r + 4:size // 2 + r + 4] = (40 * k, 200, 255 - 30 * k)
        out.append(f)
    out.append(np.zeros((size, size, 3), np.uint8))
    return out


def records(meta, clip=0):
    at = struct.unpack_from('<I', meta, struct.unpack_from('<4H2I', meta)[5] + 4 * clip)[0]
    out = []
    while True:
        r = struct.unpack_from('<6HI2H4I', meta, at)
        out.append(r)
        at += 36
        if r[1] == 0xffff:
            return out


class Container(unittest.TestCase):
    def test_round_trip_through_the_native_reader(self):
        fs = frames()
        crops = X.trimmed(fs, (20, 20))
        data = X.container([[(crops, (20, 20), 1)]])
        c = T.Container(data)
        recs = records(c.meta)
        self.assertEqual(len(recs), 7)              # the blank tail is dropped
        self.assertEqual([(r[4], r[5]) for r in recs[:-1]], [(k, k + 1) for k in range(6)])
        self.assertEqual(recs[-1][1:], (0xffff, 0, 0xffff, 0, 6, 0, 20, 20, 0, 0, 0, 0))
        for k, r in enumerate(recs[:-1]):
            x0, y0, crop = crops[k]
            self.assertEqual((r[2], r[7] + x0, r[8] + y0), (2, 20, 20))            # additive, anchored on the hit
            w, h, px = c.sprite(r[1])
            got = np.array(px, np.uint8).reshape(h, w, 4)
            self.assertEqual((h, w), crop.shape[:2])
            self.assertTrue((got[:, :, 3] == 0x80).all())
            self.assertLessEqual(int(np.abs(got[:, :, :3].astype(int) - crop.astype(int)).max()), 8)
            keys = struct.unpack_from('<H6xH6xH6x', c.meta, r[9])
            self.assertEqual(keys, (r[4], r[5], 0xffff))
            self.assertEqual(struct.unpack_from('<H2BH', c.meta, r[11]), (r[4], 100, 100, 0xffff))   # level keys, as EMPRESS's

    def test_held_note_effects_two_sheets_of_three_animations(self):
        fs = frames()[:6]
        clip = lambda step: (X.trimmed(fs[::step], (20, 20)), (20, 20), 4 * step)
        c = T.Container(X.container([[clip(1)] * 3, [clip(2)] * 3]))
        self.assertEqual((len(c.sizes), struct.unpack_from('<H', c.meta, 4)[0], len(c.meta) % 16), (2, 6, 0))
        for a in range(6):
            recs, step = records(c.meta, a), 1 + a // 3
            self.assertEqual((len(recs) - 1, recs[-1][5]), (6 // step, 24))
            for k, r in enumerate(recs[:-1]):                   # each its own art, back to back over the whole loop
                self.assertEqual((r[4], r[5]), (4 * step * k, 4 * step * (k + 1)))
                self.assertEqual(c.rects[r[1]][1] // 1024, a // 3)
                x0, y0, crop = clip(step)[0][k]
                w, h, px = c.sprite(r[1])
                self.assertEqual((r[7] + x0, r[8] + y0), (20, 20))
                got = np.array(px, np.uint8).reshape(h, w, 4)[:, :, :3].astype(int)
                self.assertLessEqual(int(np.abs(got - crop.astype(int)).max()), 8)

    def test_every_frame_on_one_sheet_without_overlap(self):
        data = X.container([[(X.trimmed(frames(size=120), (60, 60)), (60, 60), 1)]])
        c = T.Container(data)
        self.assertEqual(len(c.sizes), 1)                       # one texture, as EMPRESS's explosions
        (sw, sh), = c.sizes
        self.assertTrue(sw % 128 == 0 and sh % 64 == 0)
        boxes = [(x, y, x + w, y + h) for x, y, w, h in c.rects]
        self.assertTrue(all(x1 <= sw and y1 <= sh for _, _, x1, y1 in boxes))
        for k, a in enumerate(boxes):                           # a pixel apart: filtering reads black between frames
            for b in boxes[k + 1:]:
                self.assertTrue(a[2] < b[0] or b[2] < a[0] or a[3] < b[1] or b[3] < a[1])

    def test_the_sheet_starts_on_a_quadword_for_any_frame_count(self):
        for n in range(1, 18):                                  # the game DMAs it from the metadata's end, rounded down
            fs = frames()
            data = X.container([[(X.trimmed((fs * 4)[:n], (20, 20)), (20, 20), 1)]])
            self.assertEqual(len(T.Container(data).meta) % 16, 0, n)

    def test_anchor_stays_inside_off_centre_art(self):
        f = np.zeros((40, 40, 3), np.uint8)
        f[30:36, 30:38] = 255
        (x0, y0, crop), = X.trimmed([f], (10, 10))
        self.assertEqual((x0, y0, crop.shape[:2]), (10, 10, (26, 28)))

    def test_big_packs_halve_their_frames_then_shrink(self):
        old = X.BUDGET
        try:
            big = [np.kron(f, np.ones((8, 8, 1), np.uint8)) for f in frames(size=80)]   # art past one page
            X.BUDGET = 60000
            crops, step, shrink = X.fit(big, (320, 320))
            self.assertEqual(step, 2)
            self.assertLess(shrink, 1)
            self.assertLessEqual(X.cost(crops), X.BUDGET)
            X.BUDGET = 9000                                     # under one page: cannot fit
            with self.assertRaises(ValueError):
                X.fit(big, (320, 320))
        finally:
            X.BUDGET = old


class Catalog(unittest.TestCase):
    def test_ids_follow_the_arcade_number_and_other_packs_stay(self):
        with tempfile.TemporaryDirectory() as d:
            contents, megamix = Path(d, 'contents'), Path(d, 'MEGAMIX')
            (contents / 'data' / 'graphic').mkdir(parents=True)
            for n in ('00', '05', '13'):
                (contents / 'data' / 'graphic' / ('exp%s.ifs' % n)).write_bytes(n.encode())
            (contents / 'data' / 'graphic' / X.HOLDS).write_bytes(b'held')
            (megamix / 'custom' / 'compiled').mkdir(parents=True)
            (megamix / 'custom' / 'catalog.txt').write_text(
                'MMCA1\n0 3 1 0 0 custom/compiled/mine.bin MY NOTES\n1 6 9 20 20 custom/compiled/mine2.bin MINE\n'
                '1 2 9 20 20 custom/compiled/arcade_exp01-old.bin ARCADE 01\n')
            (megamix / 'custom' / 'compiled' / 'arcade_exp01-old.bin').write_bytes(b'x')
            old, old_holds = X.build_pack, X.build_holds
            X.build_holds = lambda p: (Path(p).read_bytes(), 24, (0, 0))
            X.build_pack = lambda p: (Path(p).read_bytes() * 10, 12, (30, 31))
            try:
                X.build(contents, megamix, progress=lambda *_: None)
            finally:
                X.build_pack, X.build_holds = old, old_holds
            lines = (megamix / 'custom' / 'catalog.txt').read_text().splitlines()
            self.assertEqual(lines[0], 'MMCA1')
            self.assertEqual((lines[1], lines[3]), ('0 3 1 0 0 custom/compiled/mine.bin MY NOTES',
                                                    '1 6 9 20 20 custom/compiled/mine2.bin MINE'))
            self.assertRegex(lines[2], r'^0 63 24 0 0 custom/compiled/arcade_hold-\w+\.bin HELD NOTES$')
            ours = [l.split() for l in lines[4:]]
            self.assertEqual([(l[1], l[2], l[3], l[4], ' '.join(l[6:])) for l in ours],
                             [('1', '12', '30', '31', 'Arcade 00 (AC)'), ('14', '12', '30', '31', 'Arcade 13')])   # 05 is taken
            names = sorted(p.name for p in (megamix / 'custom' / 'compiled').glob('arcade_exp*'))
            self.assertEqual([n.split('-')[0] for n in names], ['arcade_exp00', 'arcade_exp13'])


if __name__ == '__main__':
    unittest.main()
