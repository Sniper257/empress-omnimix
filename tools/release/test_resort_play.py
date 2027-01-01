#!/usr/bin/env python3
"""Resort Anthem's play screen: where the numbers are, FULL COMBO over the game's lanes, half turns."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import afp_native as A  # noqa: E402
import older_frames as F  # noqa: E402
import resort_play as P  # noqa: E402
from PIL import Image  # noqa: E402
from native_anim import SPRITE, Record, Sprite  # noqa: E402


class Play(unittest.TestCase):
    def test_every_frame_has_places(self):
        self.assertEqual(set(P.FRAMES), set(F.RESORT))
        for name in F.RESORT:
            calls, places = P.placed(F.RESORT_CALLS, F.RESORT_DOUBLE, name)
            self.assertEqual((set(calls), set(places)), (set(F.RESORT_CALLS), set(F.RESORT_DOUBLE)))
            for before, after in ((F.RESORT_CALLS, calls), (F.RESORT_DOUBLE, places)):
                for n in before:                        # EMPRESS's letters stood there by eye: none is far off
                    self.assertLess(max(abs(p - q) for p, q in zip(before[n][:2], after[n][:2])), 60, (name, n))
            self.assertEqual([calls[15 + k][0] for k in range(3)], [170, 182, 197])

    def test_lights_follow_the_lanes(self):
        lights = [Record(SPRITE, None, 2, 0, 9, (0, 0), [[(0, x, 300, 0), (9, x + 10, 0, 0)], [], [], []]) for x in (225, 415, 470)]
        moved = P.over(lights, (225, 415), (176, 463), lambda *_: 1.3)
        self.assertEqual([r.keys[0][0][1] for r in moved], [176, 463, 534])
        self.assertEqual(moved[0].keys[1], [(0, 130, 100, 0)])
        self.assertEqual(P.over(lights[:1], (225,), (97,), lambda *_: 1)[0].keys[1], [])

    def test_the_screen_goes_black_over_stage_failed(self):
        from types import SimpleNamespace as N
        black = N(start=151, keys=[[], [(151, 4328, 3250, 0)], [(151, 100 << 8), (179, 100)], []])
        failed = N(records=[N(start=151, keys=[[], [], [(151, 100 << 8)], []]), N(start=31, keys=[[], [(31, 100, 100, 0)], [], []]), black])
        self.assertIs(P.left(failed), failed)
        keys = {t: v & 255 for t, v in black.keys[2]}
        self.assertEqual((min(keys), max(keys), keys[151], keys[152], keys[171]), (151, 171, 0, 8, 100))
        self.assertEqual(failed.records[0].keys[2], [(151, 100 << 8)])

    def test_lane_is_filled(self):
        light = lambda x, zoom: Record(SPRITE, Sprite(Image.new('RGBA', (8, 8))), 2, 0, 9, (4, 4), [[(0, x, 300, 0)], [(0, zoom, 100, 0)], [], []])
        self.assertEqual([round(P.width(light(*a), 97), 2) for a in ((97, 1862), (97, 400), (140, 1862))], [1.61, 1.3, 1.3])
        words = Record(SPRITE, Sprite(Image.new('RGBA', P.WORDS)), 2, 0, 9, (0, 0), [[(0, 97, 300, 0)], [(0, 100, 100, 0)], [], []])
        self.assertEqual(P.width(words, 97), 1)

    def test_half_turns_are_mirrored(self):
        drawn = lambda turn: A.Drawn((), 'a', (0, 0), (1.2, -1.05), turn, 1, (1, 1, 1), (0, 0, 0), 0)
        out = A.upright({0: drawn(180.), 1: drawn(-180.)})
        self.assertEqual([(d.turn, d.zoom) for d in out.values()], [(0, (-1.2, 1.05))] * 2)
        turning = {0: drawn(180.), 1: drawn(170.)}
        self.assertIs(A.upright(turning), turning)


if __name__ == '__main__':
    unittest.main()
