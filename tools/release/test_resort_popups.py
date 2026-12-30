"""Resort Anthem's pictures for what was won."""
import re
import unittest
from pathlib import Path

from PIL import Image, ImageDraw

import resort_popups as P

COURSES = Path(__file__).resolve().parents[1] / 'offdisc/launcher/courses.h'


class Popups(unittest.TestCase):
    def test_numbers_are_the_launchers(self):
        text = COURSES.read_text()
        for name, mine in ('event_songs[][EVENT_SONGS]', P.EVENTS), ('home_songs[][HOME_SONGS]', P.HOME):
            rows = re.findall(r'\{([\d, ]+)\}', text[text.index('= {', text.index('u16 ' + name)) + 3:].split(';')[0])
            self.assertEqual(tuple(map(int, rows[1].split(','))), mine)

    def test_words_keep_their_rim_and_black(self):
        picture = Image.new('RGBA', P.P.SIZE, (10, 10, 0, 255))
        draw = ImageDraw.Draw(picture)
        draw.rectangle((240, 364, 300, 380), fill=(255, 255, 255))
        draw.rectangle((244, 368, 296, 376), fill=(0, 0, 0))
        words = P.words(picture)
        self.assertEqual(words.size, (61, 17))
        self.assertEqual((words.getpixel((0, 0)), words.getpixel((20, 8))), ((255, 255, 255, 255), (0, 0, 0, 255)))


if __name__ == '__main__':
    unittest.main()
