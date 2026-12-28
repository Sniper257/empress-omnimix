import struct
import unittest

from PIL import Image

import folder_presentation
import sirius_names


class Names(unittest.TestCase):
    def test_every_older_style_has_one(self):
        self.assertEqual(set(sirius_names.STYLES), {*folder_presentation.STYLES, 'empress', 'sirius'})

    def test_a_sprite_takes_the_nearest_colours(self):
        image = Image.new('RGBA', (3, 1))
        image.putpixel((1, 0), (250, 250, 250, 255))
        image.putpixel((2, 0), (10, 0, 0, 255))
        data = sirius_names.sprite(image, [(255, 255, 255, 128), (0, 0, 0, 0), (0, 0, 0, 128)], 12)
        self.assertEqual(data, b'SPR1' + struct.pack('<3H2B', 3, 1, 12, 1, 0) + bytes((1, 0, 2)))


if __name__ == '__main__':
    unittest.main()
