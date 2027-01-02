import struct
import tempfile
import unittest
from pathlib import Path

from PIL import Image

import arcade_titles as A
from text_native import swizzle

LIKE = b'SPR1' + struct.pack('<HHHBB', 1, 1, 2, 7, 0) + b'\0'


def shown(data, palette=None):
    w, h, _, clear, own = struct.unpack_from('<HHHBB', data, 4)
    table = data[12 + w * h:] if own else palette
    assert len(data) == 12 + w * h + 1024 * own
    return [(0, 0, 0, 0) if v == clear else tuple(table[swizzle(v) * 4:swizzle(v) * 4 + 4]) for v in data[12:12 + w * h]]


def picture(*points):
    image = Image.new('RGBA', (len(points), 1))
    image.putdata(points)
    return image


class Titles(unittest.TestCase):
    def test_a_large_title_keeps_every_colour_and_its_soft_edge(self):
        teal = (10, 200, 210, 255), (243, 255, 254, 255), (0, 0, 0, 102), (0, 0, 0, 0)
        data = A.sprite(picture(*teal), LIKE)
        self.assertEqual(data[10], 7)
        self.assertEqual(shown(data), [(10, 200, 210, 128), (243, 255, 254, 128), (0, 0, 0, 51), (0, 0, 0, 0)])

    def test_more_colours_than_there_are_come_close(self):
        many = [(i % 256, 255 - i % 256, i // 4, 255) for i in range(900)]
        data = shown(A.sprite(picture(*many), LIKE))
        self.assertLess(max(abs(a[k] - b[k]) for a, b in zip(many, data) for k in range(3)), 9)

    def test_the_wheels_share_a_palette_only_when_all_have_one(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            one, two = (root / 'songs' / 'resort_anthem' / n for n in ('a', 'b'))
            red, blue = picture((255, 0, 0, 255)), picture((0, 0, 255, 255))
            A.build(root, {one: (red, LIKE), two: (blue, LIKE)}, {one: (red, LIKE)})
            made = A.Made(root)
            names = ['songs/resort_anthem/%s/wheel.spr' % n for n in 'ab']
            palette = made.wheel(names)
            self.assertEqual([shown(made.file(n), palette) for n in names], [[(255, 0, 0, 128)], [(0, 0, 255, 128)]])
            self.assertIsNone(made.wheel(names + ['songs/custom/c/wheel.spr']))
            self.assertIsNone(made.file('songs/resort_anthem/b/title.spr'))
            A.build(root, {}, {})
            self.assertEqual(A.Made(root).id, '')


if __name__ == '__main__':
    unittest.main()
