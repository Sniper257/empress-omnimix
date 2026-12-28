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
            subprocess.run(['gcc', '-std=gnu11', '-Wall', '-Werror', '-I', OFFDISC, OFFDISC / 'test_profile_location.c', '-o', exe], check=True)
            subprocess.run([exe], check=True)
        self.assertEqual(read('profile_location.h'), read('launcher', 'profile_location.h'))

    def test_the_launcher_names_it(self):
        launcher = read('launcher', 'main.c')
        target = launcher[launcher.index('static ml_target save_target(void)'):]
        target = target[:target.index('\n}')]
        words = [bytes(int(h, 16) for h in re.findall(r'\\x(\w\w)', s)).decode('shift_jis') for s in re.findall(r'"((?:\\x\w\w)+)"', target)]
        self.assertEqual(words, ['１６　ＥＭＰＲＥＳＳ', '１７　ＳＩＲＩＵＳ'])
        self.assertIn('if (!sirius_ps2) return selected_profile;', target)
        self.assertIn('"skins/menus/sirius/%s"' % M.SAVE_ICON, launcher)

    def test_no_save_of_empress_is_read(self):
        """Without its files the load ends there: only a result of 2 goes on to EMPRESS's older ones."""
        load = read('save_compact.c')
        absent = load[load.index('if(mp_tx_absent(pc_job->transaction)){'):]
        managed = absent[absent.index('if(save_location.managed){'):absent.index('return pc_finish(MP_MISSING);')]
        self.assertEqual(managed.count('return 2;'), 1)
        self.assertIn('action==ML_IMPORT){pc_job_free();return 2;}', managed)


if __name__ == '__main__':
    unittest.main()
