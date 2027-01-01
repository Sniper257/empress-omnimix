"""Resort Anthem's credits and HOW TO PLAY, and the converter's keys."""
import re
import unittest
from pathlib import Path

import afp_native
import resort_ending as E
import resort_screens as R

OFFDISC = Path(__file__).resolve().parents[1] / 'offdisc'


class Films(unittest.TestCase):
    def test_the_runtime_plays_what_is_made(self):
        text = (OFFDISC / 'credits.c').read_text()
        self.assertEqual(int(re.search(r'CREDITS_FIRST (\d+)', text)[1]), E.S.PLAYED)
        self.assertGreaterEqual(int(re.search(r'GAME_RESORT \? (\d+)', text)[1]), E.LENGTH)
        self.assertLessEqual({'ending', 'howto'}, set(R.FILES))

    def test_the_thanks_stand_before_the_copyright_in_the_same_time(self):
        from types import SimpleNamespace
        from PIL import Image
        import native_anim as N
        picture = lambda name: Image.new('RGBA', (600, 30), (255, 255, 255, 255))
        high, far = 20, 1000
        name = lambda n: N.Record(N.SPRITE, N.Sprite(Image.new('RGBA', (90, high))), 0, 210 + 100 * n, 210 + 100 * n + far, (45, high // 2),
                                  [[(210 + 100 * n, 320, 490, 0), (210 + 100 * n + far, 320, -10, 0)], [], [], []])
        names = [name(n) for n in range(5)]
        sky = N.Record(N.SPRITE, N.Sprite(Image.new('RGBA', (8, 8))), 0, 0, 2000, (4, 4), [[(0, 320, 240, 0)], [], [], []])
        made = {('copyright',): names[3].what}
        art, roll = SimpleNamespace(image=picture, pictures=SimpleNamespace(made=made)), N.Animation([*names, sky], 2000)
        E.thanked(art, roll)
        lines = sum(bool(title) + len(names) for title, names in E.T.THANKS)
        self.assertEqual(len(roll.records), 6 + lines)
        self.assertIs(roll.records[-1], sky)
        self.assertEqual((roll.records[0].start, names[4].end), (210, 210 + 400 + far + 1))
        starts = [r.start for r in (*names[:3], *roll.records[3:3 + lines], *names[3:])]
        self.assertEqual(starts, sorted(starts))
        for r in roll.records[:-1]:
            (_, _, y, _), (_, _, to, _) = r.keys[0]
            self.assertLessEqual(abs(y - r.pivot[1] - E.T.SCREEN), 1)
            self.assertLessEqual(abs(to - r.pivot[1] + r.what.image.height), 1)

    def test_every_letter_of_the_thanks_is_there(self):
        self.assertEqual({*E.LETTERS} - {*E.T.LETTERS}, {'f', 'x'})
        self.assertLessEqual({c for _, names in E.T.THANKS for text in names for c in text} - {' '}, {*E.LETTERS, *'37'})

    def test_long_spans_have_the_same_keys_as_short_ones(self):
        way = {t: (t * 1.37 if t < 90 else 123.3 - (t - 90) * .4, (t % 60) * 2.) for t in range(200)}
        fast, many = afp_native.lines(way, .5), afp_native.MANY_TIMES
        try:
            afp_native.MANY_TIMES = 1000
            self.assertEqual(afp_native.lines(way, .5), fast)
        finally:
            afp_native.MANY_TIMES = many


if __name__ == '__main__':
    unittest.main()
