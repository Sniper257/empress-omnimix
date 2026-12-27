import importlib.util
import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sirius_globe as G  # noqa: E402


@unittest.skipUnless(importlib.util.find_spec('numba'), 'needs numba')
class SiriusGlobe(unittest.TestCase):
    CORNERS = np.array([[(0, 0, 0), (1, 0, 0), (0, 1, 0)]], float)

    def test_a_slice_keeps_its_share(self):
        area = lambda pieces: sum(np.linalg.norm(np.cross(b - a, c - a)) / 2 for a, b, c in pieces)
        parts = [G.sliced(self.CORNERS[0], np.array([0., 1., 0.]), low, low + .25) for low in (0, .25, .5, .75)]
        self.assertAlmostEqual(sum(map(area, parts)), .5)
        self.assertAlmostEqual(area(parts[3]), .03125)
        self.assertEqual(G.sliced(self.CORNERS[0], np.zeros(3), 1, 2), [])

    def test_a_round_picture_is_cut_where_its_colour_changes(self):
        image = np.zeros((256, 256, 3), np.uint8)
        image[128, 192:] = 200
        corners, colours = G.painted(self.CORNERS, np.array([[(.5, .5), (1, .5), (.5, 1)]]), image, True)
        self.assertEqual(sorted({int(c[2]) for c in colours}), [0, round(200 * G.DIM[2] / G.SHADES) * G.SHADES])
        self.assertGreater(len(corners), 1)

    def test_other_pictures_give_a_triangle_one_colour(self):
        corners, colours = G.painted(self.CORNERS, np.zeros((1, 3, 2)), np.full((256, 256, 3), 100, np.uint8), False)
        self.assertEqual((len(corners), len(colours)), (1, 1))


if __name__ == '__main__':
    unittest.main()
