import struct
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lane_beams as B  # noqa: E402
import text_native as T  # noqa: E402
from test_explosion_packs import records  # noqa: E402


def art(width, rows, colour):
    a = np.zeros((725, width, 3), np.uint8)
    a[725 - rows:] = colour
    return Image.fromarray(a)


def three(rows=500):
    return [art(92, rows, (255, 0, 0)), art(54, rows, (0, 255, 0)), art(42, rows, (0, 0, 255))]


class LaneBeams(unittest.TestCase):
    def test_animations_as_the_game_reads_them(self):
        c = T.Container(B.container(B.fitted(three())))
        self.assertEqual(c.sizes, [(128, 256)])                 # small: it is loaded beside a song's samples
        self.assertEqual(len(c.meta) % 16, 0)
        for k, (_, width, left, anchor) in enumerate(B.PARTS):
            r, end = records(c.meta, k)
            self.assertEqual(r[:9], (0, k, 2, 100, 0, 60, 0, anchor, 255))
            self.assertEqual((end[5], end[7], end[8]), (60, width // 2, 128))
            self.assertEqual(struct.unpack_from('<3H', c.meta, r[9]), (0, left, 256))
            sizes = [struct.unpack_from('<4H', c.meta, r[10] + 8 * n) for n in range(5)]
            self.assertEqual(sizes[1], (4, 100, 100, 0))        # full height at the tick a held key shows
            self.assertEqual((sizes[3][:3], sizes[4][0]), ((20, 0, 100), 0xffff))
            self.assertEqual([struct.unpack_from('<H', c.meta, r[11] + 4 * n)[0] for n in range(3)], [6, 20, 0xffff])
            w, h, px = c.sprite(k)
            got = np.array(px, np.uint8).reshape(h, w, 4)
            self.assertEqual((w, h), (width, 255))
            self.assertGreater(int(got[-1, w // 2, k]), 240)
            self.assertLess(int(got[5, w // 2, :3].max()), 8)

    def test_a_tall_beam_is_lowered_not_cut(self):
        a = B.fitted([art(92, 700, (255, 0, 0)), *three(300)[1:]])
        self.assertGreater(int(a[0][1].max()), 200)
        self.assertLess(int(a[1][120].max()), 8)                # the others keep their share of its height

    def test_build_keeps_ids_and_other_tools_lines(self):
        with tempfile.TemporaryDirectory() as d:
            graphic, megamix = Path(d) / 'c' / 'data' / 'graphic', Path(d) / 'm'
            graphic.mkdir(parents=True)
            (megamix / 'custom').mkdir(parents=True)
            (megamix / 'custom' / 'catalog.txt').write_text('MMCA1\n3 1 1 0 0 custom/compiled/x.bin Lane cover 000\n')
            for n in ('beam00', 'beam00_long', 'beam04', 'beam09'):
                (graphic / (n + '.ifs')).write_bytes(n.encode())
            pictures = mock.Mock(side_effect=lambda p: None if p.stem == 'beam04' else three())
            with mock.patch.object(B, 'pictures', pictures):
                for _ in range(2):
                    made = B.build(Path(d) / 'c', megamix, lambda s: None)
            self.assertEqual(pictures.call_count, 4)            # the animated one is looked at again, the rest are kept
            lines = (megamix / 'custom' / 'catalog.txt').read_text().splitlines()
            self.assertEqual([l.split()[:2] for l in lines[1:]], [['3', '1'], ['4', '1'], ['4', '10']])
            self.assertTrue(lines[-1].endswith(' Flame'))
            self.assertEqual(sorted(made), sorted(p.name for p in (megamix / 'custom' / 'compiled').glob('*.bin')))


if __name__ == '__main__':
    unittest.main()
