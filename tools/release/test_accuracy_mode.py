"""ACCURACY MODE: what it takes away by game, and that its parts agree."""
import re
import unittest
from pathlib import Path

OFFDISC = Path(__file__).resolve().parents[1] / 'offdisc'
read = lambda *p: OFFDISC.joinpath(*p).read_text(encoding='utf-8')
NOWHERE = {'RM_DETAIL', 'RM_RRAN', 'RM_ASSIST', 'AC_LANE', 'AC_COUNTS'}


class AccuracyMode(unittest.TestCase):
    def test_each_game_goes_without_what_its_arcade_has_not(self):
        home = read('launcher', 'home.h')
        both = set(re.search(r'#define NO_ARCADE_HAS \((.+)\)', home)[1].split(' | '))
        rows = [set(r.split(' | ')) for r in re.findall(r'(?m), (NO_ARCADE_HAS[^}]*) \},$', home)]
        self.assertEqual(both, NOWHERE)
        self.assertEqual([r - {'NO_ARCADE_HAS'} for r in rows], [{'RM_EXHARD', 'AC_NOTES'}, {'RM_EXHARD', 'AC_NOTES'}, set()])      # Lincle's arcade has both

    def test_its_bits_are_no_others(self):
        header = read('songdb.h')
        self.assertEqual(header, read('launcher', 'songdb.h'))
        bits = [int(v) for v in re.findall(r'#define (?:RM|AC)_[A-Z]+ (\d+)u', header)]
        self.assertEqual(len(bits), len(set(bits)))
        self.assertTrue(all(v & v - 1 == 0 for v in bits))

    def test_the_launcher_keeps_it_and_changes_nothing_while_it_is_off(self):
        launcher = read('launcher', 'main.c')
        self.assertIn('if (!strcmp(l, "accuracy 1")) accurate = 1;', launcher)
        self.assertIn('if(accurate)EMIT("accuracy 1\\n");', launcher)
        self.assertIn('owned[keys++]="accuracy";', launcher)
        self.assertIn('(home && accurate ? home->accurate : 0);', launcher)
        self.assertIn('    if (home && accurate) accurate_apply();', launcher)

    def test_a_save_with_finer_note_timing_stays_valid(self):
        launcher = read('launcher', 'main.c')
        step = re.search(r'static int rm_timing_step\(u32 at\) \{ return (.+); \}', launcher)[1]
        kept = lambda at: eval(step.replace('||', ' or ').replace('&&', ' and '), {'at': at})
        self.assertTrue(all(kept(at) for at in (0x16a8cc, 0x16a8d8, 0x1bf208, 0x1bf48c, 0x26a168, 0x26a174)))      # the game's check of a save, its page, its format
        self.assertFalse(any(kept(at) for at in (0x1e7218, 0x1e7c3c, 0x20f088, 0x1bf490)))                        # ReMOD's own judging, its option page
        self.assertIn('static s32 note_timing(s32 v){return accurate()?v/2:v;}', read('mod_menu.c'))


if __name__ == '__main__':
    unittest.main()
