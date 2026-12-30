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
