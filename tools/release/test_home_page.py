"""The ISO's page for Resort Anthem and Lincle has all that disc_boot.c shows."""
import unittest
from types import SimpleNamespace
from unittest import mock

from PIL import Image

import home_page as H
import sirius_page as P

SIZES = {'listb': (284, 34), 'ca_waku': (288, 40), '_mselect_line': (19, 342), '_lane_light': (15, 15), 'mini_light': (22, 28), 'logo': (600, 300), 'rogo': (501, 134)}


def image(name):
    out = Image.new('RGBA', SIZES.get(name, (20, 36) if name.startswith('clear') else (284, 33)), (0, 0, 0, 0))
    out.paste((40, 80, 160, 255), (0, 2, out.width, out.height - 2))
    return out


class Page(unittest.TestCase):
    def test_every_part_has_its_size(self):
        titles = SimpleNamespace(written=lambda *words: Image.new('RGBA', (200, 38), (255, 255, 255, 255)))
        arts = mock.Mock(return_value=SimpleNamespace(image=image))
        arts.home = lambda: SimpleNamespace(art=None, titles=titles)

        def screen(art, clip, frame, without, ground):
            ground.paste((10, 200, 30), (0, 0, 640, 40))
            return ground
        for name, look in H.looks().items():
            with mock.patch.object(H.H, 'picture', screen):
                made = dict(zip(P.PARTS, H.parts(arts, look), strict=True))
            self.assertEqual(made['top'].size, (640, look.head))
            self.assertEqual([made['top'].getpixel((600, y))[3] for y in (0, 40 - H.SEEN)], [255, 0])
            for row in 'resolution', 'usb', 'start', 'row':
                self.assertEqual(made[row].size, (P.WIDE, H.ROW), (name, row))
                self.assertEqual(made[row].getpixel((200, 0))[3], 255)
            self.assertEqual(made['chosen'].size, H.CHOSEN)
            self.assertEqual((made['logo'].size, made['logo'].getbbox()[::2]), (P.LOGO, (0, P.LOGO[0])))
            self.assertTrue(all(i.width for i in made.values()))


if __name__ == '__main__':
    unittest.main()
