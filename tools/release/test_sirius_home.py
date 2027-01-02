import unittest
from pathlib import Path
from unittest import mock

import numpy as np
from PIL import Image, ImageDraw

import lincle_screens
import resort_home
import resort_screens
import sirius_home as H
import sirius_menus
import sirius_rest
from sirius_screens import rosy


class Home(unittest.TestCase):
    def test_boxes_from_their_shapes(self):
        shape = Image.new('RGBA', (100, 60))
        boxes = [(3, 0, 60, 20), (62, 0, 99, 40), (3, 24, 60, 44)]
        for left, top, right, bottom in boxes:
            shape.paste((255, 255, 255, 255), (left, top, right, bottom))
        self.assertEqual(H.places_of(shape), boxes)

    def test_words_stay_and_stars_go(self):
        class Parts(dict):
            def image(self, name):
                return Image.new('RGBA', (119, 32), (0, 0, 0, 255))
        image = Image.new('RGBA', (230, 24), (10, 30, 60, 255))
        draw = ImageDraw.Draw(image)
        for x in range(20, 60, 6):
            draw.rectangle((x, 6, x + 2, 17), fill=(255, 255, 255, 255))
        draw.rectangle((120, 11, 121, 12), fill=(200, 210, 210, 255))
        out = H.boxed(image, [(0, 0, 230, 24)], {'mode': Parts()}, sirius_menus).convert('L')
        self.assertGreater(out.getpixel((33, 12)), 200)
        self.assertLess(out.getpixel((120, 11)), 60)

    def test_orange_plates_become_yellow_ones_with_black_letters(self):
        image = Image.new('RGBA', (40, 20), (255, 90, 0, 255))
        image.paste((255, 255, 255, 255), (10, 5, 20, 15))
        out = H.golden(image)
        r, g, b, _ = out.getpixel((2, 9))
        self.assertTrue(r > g > 150 > b)
        self.assertLess(max(out.getpixel((15, 9))[:3]), 20)

    def test_what_was_on_her_frame_is_on_ours(self):
        page, new = Image.new('RGBA', (8, 8), (50, 50, 50, 255)), Image.new('RGBA', (8, 8), (9, 9, 9, 255))
        old = page.copy()
        old.putpixel((3, 3), (0, 255, 0, 255))
        out = H.carried_over(old, page, new)
        self.assertEqual((out.getpixel((3, 3)), out.getpixel((0, 0))), ((0, 255, 0, 255), (9, 9, 9, 255)))

    def test_the_boxes_of_statistics_have_the_colours_of_their_ring(self):
        boxes = {'GREAT': (54, 190, 196), 'great': (43, 146, 75), 'GOOD': (156, 152, 38), 'BAD': (150, 95, 30), 'POOR': (121, 34, 33),
                 'AAA': (18, 93, 144), 'AA': (18, 142, 91), 'A': (91, 142, 18), 'B': (142, 142, 18), 'C': (142, 93, 15), 'D': (124, 60, 15),
                 'E': (142, 18, 91), 'F': (91, 18, 142), 'ANOTHER': (136, 4, 4)}
        own = Image.new('RGBA', (len(boxes) + 2, 1))
        own.putdata([(*c, 255) for c in boxes.values()] + [(255, 212, 241, 255), (0, 2, 39, 255)])        # and a pale letter with its edge
        looks = lambda c: rosy(sirius_menus.blue(c)), *(lambda c, hue=hue: resort_home.own_colours(c, hue) for hue in (resort_screens.ORANGE, lincle_screens.TEAL))
        for look in looks:
            recoloured = sirius_menus.bluer(own, look)
            self.assertNotEqual(np.asarray(recoloured)[0].tolist(), np.asarray(own)[0].tolist())
            native = mock.Mock(palettes={0: look}, sprites=[mock.Mock(image=None)], image=lambda n: own)
            H.her_reds(native, [0], lambda n: recoloured)
            out = native.sprites[0].image
            self.assertEqual(np.asarray(out)[0].tolist()[:-2], np.asarray(own)[0].tolist()[:-2])
            self.assertEqual(np.asarray(out)[0].tolist()[-2:], np.asarray(recoloured)[0].tolist()[-2:])
        self.assertTrue({11, 309} <= {*H.STATISTICS_REDS})

    def test_each_screen_is_one_that_is_made(self):
        self.assertTrue(set(H.CHANGES) <= set(sirius_rest.ART))
        stamp = (Path(__file__).parent / 'sirius_menus.py').read_text(encoding='utf-8')
        self.assertIn("HERE.glob('sirius_*.py')", stamp)


if __name__ == '__main__':
    unittest.main()
