"""SIRIUS PS2's credits: what the converter calls them is what the launcher installs."""
import json
from pathlib import Path
import re
import unittest

import sirius_ending
import sirius_menus as M

OFFDISC = Path(__file__).resolve().parents[1] / 'offdisc'


class Credits(unittest.TestCase):
    def test_the_launcher_installs_what_is_made(self):
        main = (OFFDISC / 'launcher/main.c').read_text(encoding='utf-8')
        self.assertEqual(M.PS2 % sirius_ending.CONTAINER, '1ps2.if')
        self.assertEqual(int(re.search(r'#define CREDITS_SOUND (\d+)', main)[1]), sirius_ending.SOUND)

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
