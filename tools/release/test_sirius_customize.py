"""CUSTOMIZE as SIRIUS PS2 has it: the container, the launcher's lists and the runtime count on the same things."""
import re
import unittest
from pathlib import Path

import older_frames
import sirius_customize as C
import sirius_items as I

OFFDISC = Path(__file__).resolve().parents[1] / 'offdisc'
read = lambda *p: OFFDISC.joinpath(*p).read_text(encoding='utf-8')
number = lambda text, name: int(re.search(r'#define %s (\d+)u?\b' % name, text)[1])


class Customize(unittest.TestCase):
    def test_the_launcher_and_the_runtime_count_on_the_same_choices(self):
        launcher, header = read('launcher', 'main.c'), read('custom_art.h')
        self.assertEqual((number(launcher, 'CUSTOMIZE'), number(launcher, 'ADDED'), number(launcher, 'ADDED_ANIMATION')), (C.SCREEN, *C.FIRST))
        self.assertEqual((number(header, 'SIRIUS_ART_ID'), number(header, 'TURNTABLE_KIND'), number(header, 'SIRIUS_COVER_ID'),
                          number(header, 'SIRIUS_COVERS')), (I.PACK, I.TURN_KIND, I.COVER_PACK, len(I.COVERS)))
        self.assertEqual(number(header, 'SIRIUS_FRAME_EMPRESS'), len(C.FRAMES) + 1)

    def test_the_frames_are_in_the_order_of_the_runtime(self):
        self.assertEqual(set(C.FRAMES), set(older_frames.SIRIUS))
        dirs = re.findall(r'"(\w+)"', re.search(r'dir\[EVENT_FRAMES\] = \{([^}]+)\}', read('launcher', 'main.c'))[1])
        self.assertEqual(C.FRAMES, ('sirius', dirs[5], *dirs[:5]))

    def test_a_plate_has_the_words_white_as_its_letters(self):
        from PIL import Image
        plate, word = Image.new('RGBA', (114, 25), (160, 160, 160, 255)), Image.new('RGBA', (80, 20))
        word.paste((0, 0, 0, 255), (10, 4, 60, 16))
        word.paste((255, 255, 255, 255), (12, 6, 20, 14))
        out = C.named(plate, word)
        self.assertEqual([out.getpixel((x, 12)) for x in (9, 12, 30)], [(160, 160, 160, 255), (0, 0, 0, 255), (160, 160, 160, 255)])


if __name__ == '__main__':
    unittest.main()
