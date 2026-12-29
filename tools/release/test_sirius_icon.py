"""The save file's icon: the solid S made of the arcade's flat pictures of it."""
import struct
import unittest

import numpy as np
from PIL import Image, ImageDraw

import sirius_icon as I

SHAPE = [(10, 5), (60, 90), (100, 60), (140, 100), (95, 85), (55, 120)]


class Turning:
    """The picture that faces us, and the one a quarter turn on."""
    def image(self, name):
        out = Image.new('RGBA', (150, 190))
        draw = ImageDraw.Draw(out)
        if name == I.FRONT:
            draw.line(SHAPE + SHAPE[:1], (255, 255, 255, 255), 1)
        else:
            draw.line([(20, 10), (120, 180)], (90, 120, 140, 255), 24)
        return out


class SaveIcon(unittest.TestCase):
    def test_corners_are_those_of_the_shape(self):
        paths = I.outlines(I.filled(Turning().image(I.FRONT)))
        self.assertEqual(len(paths), 1)
        found = I.corners(paths[0]) - 1                     # the edge is around the pixels, on a wider picture
        self.assertEqual(len(found), len(SHAPE))
        for corner in SHAPE:
            self.assertLess(np.abs(found - corner).sum(1).min(), 5)

    def test_triangles_fill_the_shape(self):
        shape = I.corners(I.outlines(I.filled(Turning().image(I.FRONT)))[0])
        area = lambda p: ((p[:, 0] * np.roll(p[:, 1], -1)) - (p[:, 1] * np.roll(p[:, 0], -1))).sum() / 2
        parts = I.triangles(shape)
        self.assertEqual(len(parts), len(shape) - 2)
        self.assertAlmostEqual(sum(area(shape[list(t)]) for t in parts), area(shape))

    def test_file(self):
        data = I.icon(Turning())
        magic, shapes, kind, one, corners = struct.unpack_from('<5I', data)
        self.assertEqual((magic, shapes, kind, one), (0x10000, 1, 7, 0x3f800000))
        self.assertEqual(corners % 3, 0)
        at = 20 + corners * 24
        self.assertEqual(struct.unpack_from('<IIfII2I4f', data, at), (1, I.FRAMES, 1, 0, 1, 0, 2, 0, 1, I.FRAMES, 1))      # it stands still
        at += 44
        self.assertEqual(len(data) - at, 2 * I.TEXTURE ** 2)
        self.assertLessEqual(len(data), I.MOST)


if __name__ == '__main__':
    unittest.main()
