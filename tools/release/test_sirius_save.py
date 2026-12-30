"""SIRIUS PS2 has a save of its own, with nothing from EMPRESS's."""
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

import sirius_menus as M

OFFDISC = Path(__file__).resolve().parents[1] / 'offdisc'
read = lambda *p: OFFDISC.joinpath(*p).read_text()


class OwnSave(unittest.TestCase):
    def test_locations(self):
        with tempfile.TemporaryDirectory() as t:
            exe = Path(t) / 'location'
            subprocess.run(['gcc', '-std=gnu11', '-I', OFFDISC, OFFDISC / 'test_profile_location.c', '-o', exe], check=True)
            subprocess.run([exe], check=True)
        self.assertEqual(read('profile_location.h'), read('launcher', 'profile_location.h'))

    def test_the_launcher_names_it(self):
        launcher = read('launcher', 'main.c')
        target = launcher[launcher.index('static ml_target save_target(void)'):]
        target = target[:target.index('\n}')]
        words = lambda text: [bytes(int(h, 16) for h in re.findall(r'\\x(\w\w)', w)).decode('shift_jis') for w in re.findall(r'"((?:\\x\w\w)+)"', text)]
        homes = read('launcher', 'home.h')
        titles, folders = words(homes), re.findall(r'"(BISLPM-573\w+)"', homes)
        self.assertEqual((words(target), titles), (['１６　ＥＭＰＲＥＳＳ'], ['１７　ＳＩＲＩＵＳ', '１８　ＲＥＳＯＲＴ', '１９　ＬＩＮＣＬＥ']))
        self.assertTrue(all(len(t) <= len('１６　ＥＭＰＲＥＳＳ') for t in titles))
        self.assertEqual(folders, ['BISLPM-57317SIRIUS', 'BISLPM-57318RESORT', 'BISLPM-57319LINCLE'])
        self.assertIn('if (!home) return selected_profile;', target)
        self.assertIn('look_file("%s", 0)' % M.SAVE_ICON, launcher)

    def test_no_save_of_empress_is_read(self):
        """Without its files the load ends there: only a result of 2 goes on to EMPRESS's older ones."""
        load = read('save_compact.c')
        absent = load[load.index('if(mp_tx_absent(pc_job->transaction)){'):]
        managed = absent[absent.index('if(save_location.managed){'):absent.index('return pc_finish(MP_MISSING);')]
        self.assertEqual(managed.count('return 2;'), 1)
        self.assertIn('action==ML_IMPORT){pc_job_free();return 2;}', managed)

    def test_a_new_save_starts_with_remod_s_options_off(self):
        """The game clears one of an option record's last four bytes; ReMOD keeps floating hi-speed, its display and the
        offset that adjusts itself in the others."""
        launcher = read('launcher', 'main.c')
        remod = launcher[launcher.index('static int remod_apply(void)'):].split('\n}\n')[0]
        self.assertIn('if (*W(RM_NEW_SAVE) == 0xa0600034) *W(RM_NEW_SAVE) = 0xac600034;', remod)
        self.assertIn('#define RM_NEW_SAVE 0x1d8258u', launcher)

    def test_its_settings_menu_has_the_two_looks_only(self):
        menu = read('mod_menu.c')
        self.assertIn('#define MENU_HOME (skin.home_game?MENU_LOOKS:MENU_ROOT)', menu)
        self.assertIn('menu.page=MENU_HOME;menu.active=1;', menu)


if __name__ == '__main__':
    unittest.main()
