"""SIRIUS PS2's credits: what the converter calls them is what the launcher installs."""
import json
from pathlib import Path
import re
import unittest

import sirius_ending
import sirius_menus as M
import sirius_thanks as T

OFFDISC = Path(__file__).resolve().parents[1] / 'offdisc'


class Credits(unittest.TestCase):
    def test_the_launcher_installs_what_is_made(self):
        main = (OFFDISC / 'launcher/main.c').read_text(encoding='utf-8')
        self.assertEqual(M.PS2 % sirius_ending.CONTAINER, '1ps2.if')
        self.assertEqual(int(re.search(r'#define CREDITS_SOUND (\d+)', main)[1]), sirius_ending.SOUND)

    def test_every_letter_of_the_thanks_is_there(self):
        self.assertLessEqual({c for _, names in T.THANKS for text in names for c in text} - {' '}, {*T.LETTERS, *'fx37'})
        self.assertEqual({c for title, _ in T.THANKS for c in title} - {*' F'}, {*T.HEADINGS})

    def test_the_roll_is_longer_and_ends_when_it_did(self):
        from types import SimpleNamespace
        from PIL import Image
        import native_anim as N
        record = lambda what, y: N.Record(N.SPRITE, what, 0, 0, 7200, (0, 0), [[(0, 320, y, 0)], [], [], []])
        pictures = {n: Image.new('RGBA', (600, 26), (255, 255, 255, 255)) for n, *_ in (*T.LETTERS.values(), *T.HEADINGS.values())}
        first, last = (N.Sprite(Image.new('RGBA', (90, 20))) for _ in range(2))
        roll = N.Animation([record(first, 0), record(last, 1000)], 7200, (320, 600))
        way = N.Animation([N.Record(N.ANIMATION, roll, 0, 180, 5400, (320, 600), [[(180, 320, 1081, 0), (5112, 320, -500, 0)], [], [], []])], 5400)
        arcade = SimpleNamespace(animations={T.ROLL: roll, 'ENDING': way}, image=pictures.__getitem__, named=lambda r: T.NEXT if r.what is last else '')
        T.added(arcade, N.Sprite)
        lines = sum(bool(title) + len(names) for title, names in T.THANKS)
        self.assertEqual(len(roll.records), 2 + lines)
        more = next(r for r in roll.records if r.what is last).keys[0][0][2] - 1000
        tops = sorted(r.keys[0][0][2] - r.pivot[1] for r in roll.records)
        self.assertEqual((tops[0], tops[1], tops[-1] - tops[-2]), (0, 1000 - T.STILL + T.HEADING, T.STILL))
        r = way.records[0]
        self.assertEqual([y - r.pivot[1] for _, _, y, _ in r.keys[0]], [481, -1100 - more])          # the last line stands where it did at the end
        self.assertTrue(all(0 <= r.start < r.end and r.end - r.start < 1200 for r in roll.records))
        self.assertGreaterEqual(2 * roll.middle[1], 1200 + more)

    def test_two_letters_of_the_copyright_change_places(self):
        import numpy as np
        size, a, m, end = sirius_ending.KONAMI
        from PIL import Image
        line = Image.fromarray(np.arange(size[0], dtype='uint16').astype('uint8')[None].repeat(size[1], 0))
        columns = [int(v) for v in np.asarray(sirius_ending.konmai(line, dict.fromkeys(sirius_ending.YEAR[0], np.zeros((T.HIGH, 9)))))[0, a:end]]
        self.assertEqual(columns, [*range(m, end), m - 1, *range(a, m - 1)])
        self.assertLessEqual({*sirius_ending.YEAR[0]}, {*T.LETTERS, '7'})

    def test_the_windows_words_stand_once(self):
        main = (OFFDISC / 'launcher/main.c').read_text(encoding='utf-8')
        table = main[main.index('SCORE_WINDOW[][3]'):]
        places = re.findall(r'\{ (0x[0-9a-f]+), -?\w+, -?\w+ \}', table[:table.index('};')])
        hooks = json.loads((OFFDISC / 'reference-words.json').read_text())
        words = next(v for v in hooks.values() if isinstance(v, dict) and '22b1cc' in v)
        self.assertEqual(len(places), len(set(places)))
        self.assertFalse({p[2:] for p in places} & set(words))


if __name__ == '__main__':
    unittest.main()
