#!/usr/bin/env python3
"""Large pictures in parts (resort_screens.lighter) look as before, whichever way they are turned and zoomed about; the sheets by kind."""
import random
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from PIL import Image, ImageDraw  # noqa: E402
import native_anim as N  # noqa: E402
import resort_screens as R  # noqa: E402


class Holder:
    def __init__(self, animations):
        self.sprites, self.animations = [], animations


def frame():
    image = Image.new('RGBA', (608, 436))
    draw = ImageDraw.Draw(image)
    draw.rectangle((4, 0, 603, 435), outline=(200, 90, 20, 255), width=36)
    draw.ellipse((40, 40, 130, 90), fill=(10, 200, 30, 120))
    return image


class Parts(unittest.TestCase):
    def test_nothing_is_lost(self):
        image = frame()
        boxes = R.boxes(image)
        whole = Image.new('RGBA', image.size)
        for b in boxes:
            self.assertIsNone(whole.crop(b).getbbox())      # none over another
            whole.paste(image.crop(b), b[:2])
        self.assertEqual(whole.tobytes(), image.tobytes())
        self.assertLess(sum((c - a) * (d - b) for a, b, c, d in boxes), .6 * image.width * image.height)

    def test_small_and_full_ones_stay(self):
        self.assertEqual(R.boxes(Image.new('RGBA', (100, 40), 'red')), [(0, 0, 100, 40)])
        self.assertEqual(len(R.boxes(Image.new('RGBA', (600, 400), 'red'))), 1)
        self.assertEqual(R.boxes(Image.new('RGBA', (30, 30))), [(0, 0, 1, 1)])

    def test_records_keep_their_middle(self):
        sprite = N.Sprite(frame(), alone=True)
        r = N.Record(N.SPRITE, sprite, 2, 3, 50, (304, 218), [[(3, 320, 240, 0)], [(3, 76, 20, 0)], [], []])
        inside = N.Animation([r])
        holder = Holder([N.Animation([N.Record(N.ANIMATION, inside, 0, 0, 60, (0, 0), [[(0, 0, 0, 0)], [], [], []])])])
        R.lighter(holder)
        self.assertGreater(len(inside.records), 2)
        for part in inside.records:
            x, y = 304 - part.pivot[0], 218 - part.pivot[1]
            self.assertEqual(part.what.image.tobytes(), sprite.image.crop((x, y, x + part.what.image.width, y + part.what.image.height)).tobytes())
            self.assertEqual((part.keys, part.start, part.end, part.blend), (r.keys, 3, 50, 2))
        self.assertEqual(len({p.what.alone for p in inside.records}), 1)

    def test_within_reach(self):
        """No wider than 4096 pixels on the way in, and as before from there on."""
        word = N.Sprite(Image.new('RGBA', (136, 22)))
        r = N.Record(N.SPRITE, word, 2, 1, 87, (68, 11), [[(1, 97, 16, 0)], [(1, 8762, 12, 0), (8, 100, 100, 0), (80, 100, 100, 0)], [], []])
        out = R.within_reach(r)
        for t in range(1, 88):
            was, now = R.key_at(r.keys[1], t), R.key_at(out.keys[1], t)
            self.assertLessEqual(68 * now[0] / 100, 97 + 1700)
            self.assertLessEqual(abs(now[1] - was[1]), 1)
            self.assertLessEqual(abs(now[0] - min(was[0], 2642)), 1)
        self.assertEqual(out.keys[1][-1], (80, 100, 100, 0))
        small = N.Record(N.SPRITE, word, 2, 1, 87, (68, 11), [[(1, 97, 16, 0)], [(1, 300, 300, 0)], [], []])
        self.assertIs(R.within_reach(small), small)

    def test_sheets_by_kind(self):
        rng = random.Random(3)
        sprites = [N.Sprite(Image.new('RGBA', (60, 30)), alone=rng.choice((False, True, 'a', 'b'))) for _ in range(40)]
        sheets = N.sheets_for(sprites)
        for _, _, group in sheets:
            self.assertEqual(len({s.alone for s in group}), 1)
            self.assertTrue(group[0].alone is not True or len(group) == 1)
        self.assertEqual(len(sheets), 3 + sum(s.alone is True for s in sprites))


if __name__ == '__main__':
    unittest.main()
