"""Lincle's pictures for what was won."""
import re
import unittest
from types import SimpleNamespace
from unittest import mock

from PIL import Image

import lincle_popups as P
from test_resort_popups import COURSES


class Popups(unittest.TestCase):
    def test_numbers_are_the_launchers(self):
        text = COURSES.read_text()
        rows = re.findall(r'\{([\d, ]+)\}', text[text.index('= {', text.index('u16 event_songs[][EVENT_SONGS]')) + 3:].split(';')[0])
        self.assertEqual(tuple(map(int, rows[2].split(','))), P.EVENTS)

    def test_a_title_is_dark_and_fits_its_line(self):
        title = Image.new('RGBA', (400, 30), (0, 0, 0, 255))
        title.paste((255, 255, 255, 255), (10, 10, 390, 20))
        out = P.pressed(title)
        self.assertEqual((out.width, out.getpixel((100, 2))), (205, P.GREY + (255,)))

    def test_every_prize_has_its_picture(self):
        art = SimpleNamespace(image=lambda name: Image.new('RGBA', (456, 86) if name == 'open_bg_0' else P.P.SIZE, (200, 200, 200, 255)))
        arts = mock.Mock(return_value=art)
        with mock.patch.object(P.older_frames, 'txp2', lambda *_: ((Image.new('RGBA', P.P.SIZE), None), None)):
            made = dict(P.pictures(arts, {}, {}))
        prizes = len(P.lincle_customize.NARRATORS) + len(P.older_frames.LINCLE) - 1
        first = P.HOME_SONGS + len(P.EVENTS)
        self.assertEqual(sorted(made), list(range(first, first + prizes)))
        self.assertEqual({p.size for p in made.values()}, {P.P.SIZE})
        self.assertEqual(made[first].getpixel((5, 5)), (100, 100, 100, 255))


if __name__ == '__main__':
    unittest.main()
