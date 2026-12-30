#!/usr/bin/env python3
"""Lincle's play screen: its numbers' places, and that the runtime names the sprites that its letters have."""
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lincle_play as P  # noqa: E402
import older_frames as F  # noqa: E402
import resort_play as R  # noqa: E402
import sirius_play  # noqa: E402


class Play(unittest.TestCase):
    def test_every_frame_has_places(self):
        self.assertEqual((set(P.FRAMES), set(P.DOUBLES)), (set(F.LINCLE), set(F.LINCLE)))
        self.assertEqual(P.OTHERS, {n: k for n, k in F.RESORT.items() if n in P.OTHERS})
        for name in (*F.LINCLE, *P.OTHERS):
            one, two = F.moved(F.RESORT_CALLS, name), F.moved(F.RESORT_DOUBLE, name, F.DOUBLE_MOVED)
            calls, places = P.placed(one, two, name)
            self.assertEqual((set(calls), set(places)), (set(one), set(two)))
            for before, after in (one, calls), (two, places):
                for n in before:                        # EMPRESS's letters stood there by eye: none is far off
                    self.assertLess(max(abs(p - q) for p, q in zip(before[n][:2], after[n][:2])), 12, (name, n))
            self.assertEqual([places[7 + k][0] - places[7][0] for k in range(3)], [0, 10, 23])

    def test_resort_anthems_places_are_not_touched(self):
        calls, places = dict(F.RESORT_CALLS), dict(F.RESORT_DOUBLE)
        P.placed(calls, places, 'lincle')
        self.assertEqual((calls, places), (F.RESORT_CALLS, F.RESORT_DOUBLE))
        self.assertEqual(R.placed(calls, places, 'resort_anthem')[0][11], (55, 415, 0, 0))

    def test_the_runtime_names_the_same_sprites(self):
        offdisc = Path(__file__).resolve().parents[1] / 'offdisc'
        source = (offdisc / 'arcade_frame.c').read_text(encoding='utf-8')
        first = re.search(r'DIGITS=(\d+)<<16\|(\d+), WORDS=DIGITS\+10', source)
        self.assertEqual(tuple(map(int, first.groups())), (sirius_play.CONTAINER, sirius_play.SPRITES + 1))      # after EFFECTOR OFF
        main = (offdisc / 'launcher' / 'main.c').read_text(encoding='utf-8')
        names = re.search(r'lincle\[EVENT_FRAMES\] = \{ (.+?) \}', main)[1].replace('"', '').split(', ')
        self.assertEqual(['lincle', *names], [*F.LINCLE, *P.OTHERS])


if __name__ == '__main__':
    unittest.main()
