"""The save file's icon and the START page of Resort Anthem's PS2 game, from a drawn stand-in of the arcade's title screen."""
import struct
import unittest

import numpy as np
from PIL import Image, ImageDraw

import resort_icon as I
import resort_launcher as L
import sirius_icon as S

LEAVES = [(95, 60), (60, 45), (90, 40), (85, 8), (105, 35), (140, 40), (110, 58), (118, 125), (100, 125)]
SIZES = dict(rogo_orange=(150, 134), rogo=(501, 134), title_bg=(640, 480), title_grd1=(640, 100), yashi1=(416, 569), yashi2=(210, 287))


class Title:
    """A palm beside a letter."""
    def image(self, name):
        if name != I.LOGO:
            return Image.new('RGBA', SIZES[name], (250, 230, 180, 255))
        out = Image.new('RGBA', SIZES[name])
        draw = ImageDraw.Draw(out)
        draw.polygon(LEAVES, (240, 120, 0, 255))
        draw.rectangle((4, 80, 50, 120), (200, 20, 0, 255))
        return out


class Pictures(unittest.TestCase):
    def test_the_palm_alone_as_wide_as_on_the_arcades_screen(self):
        shape, picture = I.palm(Title().image(I.LOGO))
        self.assertEqual(np.asarray(picture)[:, :, 3].min(), 255)
        self.assertLess(abs(shape[:, 0].min() - 60 * 4 / 3), 5)
        self.assertLess(abs(np.ptp(shape[:, 1]) - 117), 4)

    def test_the_icon_is_a_file_the_launcher_takes(self):
        data = I.icon(Title())
        magic, shapes, kind, one, corners = struct.unpack_from('<5I', data)
        self.assertEqual((magic, shapes, kind, one, corners % 3), (0x10000, 1, 7, 0x3f800000, 0))
        self.assertEqual(len(data), 20 + corners * 24 + 44 + 2 * S.TEXTURE ** 2)
        self.assertLessEqual(len(data), S.MOST)

    def test_the_start_page(self):
        data = L.picture(Title())
        logo = L.S.LOGO[0] * L.S.LOGO[1] * 4
        self.assertEqual((data[:4], len(data)), (b'MLK1', 4 + logo + L.S.SKY[0] * L.S.SKY[1] * 4))
        self.assertEqual((max(data[7::4]), set(data[4 + logo + 3::4])), (128, {128}))
        self.assertLess(max(data[4 + logo:][i] for i in range(0, 4000, 4)), 128)       # dark enough for words


if __name__ == '__main__':
    unittest.main()
