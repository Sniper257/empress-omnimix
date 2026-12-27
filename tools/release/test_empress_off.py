"""EMPRESS's own songs switched off: what the game would take from them comes from the added songs."""
import json
import unittest
from pathlib import Path

OFFDISC = Path(__file__).resolve().parents[1] / 'offdisc'


def read(name):
    return (OFFDISC / name).read_text(encoding='utf-8')


class EmpressOff(unittest.TestCase):
    def test_the_title_demo_asks_for_its_songs_at_both_places(self):
        words = json.loads(read('reference-words.json'))['words']
        self.assertEqual({words['1a2a00'], words['1a2bc0']}, {'%08x' % (3 << 26 | 0x1a2c10 >> 2)})
        self.assertIn("for va in (0x1a2a00,0x1a2bc0):", read('build_vdisc.py'))
        self.assertIn('CCALL demo_hook, title_demo', read('songdb.S'))

    def test_the_folder_can_be_switched_off_and_its_files_stay_mapped(self):
        main = read('launcher/main.c')
        self.assertNotIn('style_locked', main)
        build = main[main.index('EMPRESS song: its sectors'):main.index('sdb->present[sg->id] = 1;')]
        self.assertLess(build.index('ext_line('), build.index('if (!on) continue;'))
        self.assertIn('if (s->on) seq[n++] = 1;', main)
        self.assertIn('id == 1 && !empress_on()', read('songdb.c'))


if __name__ == '__main__':
    unittest.main()
