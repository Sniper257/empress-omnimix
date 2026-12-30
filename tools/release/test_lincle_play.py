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

    def test_the_gauges_cells(self):
        from PIL import Image

        class Art:
            def image(self, name):
                return Image.frombytes('L', (4, 1), bytes((9, 1, 2, 8))).resize((4, 15)).convert('RGBA')
        thin, mark, wide, _ = (sprite.image for sprite in P.gauge(Art()))
        self.assertEqual((thin.size, mark.size, wide.size), ((4, 15), (4, 15), (7, 15)))
        self.assertEqual([wide.getpixel((x, 7))[0] for x in range(7)], [9, 1, 1, 1, 1, 1, 8])

    def test_the_light_over_the_percentage_stands_where_the_arcades_does(self):
        # its places 197, 337 and 320, 314 less the middle of its picture; EMPRESS's 197, 336 and 320, 310 less that of its own
        for (_, at), there, empress in zip(P.BOX, ((197 - 38, 337 - 17), (320 - 38, 314 - 18)), ((197 - 46, 336 - 30), (320 - 32, 310 - 28))):
            self.assertEqual((at[0] + empress[0], at[1] + empress[1]), there)
        self.assertEqual(set(P.LIGHTS), set(R.NOTES))

    def test_the_runtime_names_the_same_sprites(self):
        offdisc = Path(__file__).resolve().parents[1] / 'offdisc'
        source = (offdisc / 'arcade_frame.c').read_text(encoding='utf-8')
        first = re.search(r'DIGITS=(\d+)<<16\|(\d+), WORDS=DIGITS\+10', source)
        self.assertEqual(tuple(map(int, first.groups())), (sirius_play.CONTAINER, sirius_play.SPRITES + 5))      # after EFFECTOR OFF and the gauge
        self.assertIn('CELL=%d<<16|%d,' % (sirius_play.CONTAINER, sirius_play.SPRITES + 1), source)
        main = (offdisc / 'launcher' / 'main.c').read_text(encoding='utf-8')
        names = re.search(r'lincle\[EVENT_FRAMES\] = \{ (.+?) \}', main)[1].replace('"', '').split(', ')
        self.assertEqual(['lincle', *names], [*F.LINCLE, *P.OTHERS])

    def test_the_choices_are_numbered_as_in_the_runtime(self):
        offdisc = Path(__file__).resolve().parents[1] / 'offdisc'
        for header in 'songdb.h', 'launcher/songdb.h':
            numbers = dict(re.findall(r'#define LINCLE_(\w+) (\d+)', (offdisc / header).read_text(encoding='utf-8')))
            self.assertEqual((int(numbers['COMBOS']), int(numbers['NOTES'])), (len(P.COMBOS) - 1, P.KINDS))
        first = re.search(r'lc_first\[2\] = \{ (\d+), (\d+) \}', (offdisc / 'lincle_choices.c').read_text(encoding='utf-8'))
        self.assertEqual(tuple(map(int, first.groups())), (R.NOTES[109][0], R.NOTES[146][0]))

    def test_notes_keep_their_ends(self):
        from PIL import Image
        short = Image.frombytes('L', (6, 1), bytes((9, 8, 1, 1, 7, 6))).resize((6, 6)).convert('RGBA')
        self.assertEqual([P.longer(short, 10).getpixel((x, 3))[0] for x in range(10)], [9, 8, 1, 1, 1, 1, 1, 1, 7, 6])

    def test_full_combo_on_the_wide_lanes(self):
        from native_anim import SPRITE, Record, Sprite
        from PIL import Image

        def record(size, x, zoom):
            return Record(SPRITE, Sprite(Image.new('RGBA', size)), 0, 0, 9, (0, 0), [[(0, x, 300, 0)], [(0, zoom, 100, 0)], [], []])
        self.assertEqual(P.width(record((72, 40), 97, 200), 97), P.WIDE / P.LANE)       # fills the lane
        self.assertEqual(P.width(record(P.WORDS, 97, 100), 97), 1)
        self.assertEqual(P.width(record((72, 40), 60, 200), 97), R.NOTES[146][4])
        flying = record((100, 4), 9000, 11916)
        P.near(flying)
        self.assertEqual((flying.keys[0], flying.keys[1]), ([(0, P.FAR, 300, 0)], [(0, P.FAR, 100, 0)]))


if __name__ == '__main__':
    unittest.main()
