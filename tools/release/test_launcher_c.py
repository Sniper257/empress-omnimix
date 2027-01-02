"""Launcher C tests, built 32-bit on the host (the launcher keeps pointers in u32 fields).
Skipped where no 32-bit C compiler is available."""
import shutil, subprocess, tempfile, unittest
from pathlib import Path

OFFDISC = Path(__file__).resolve().parent.parent / 'offdisc'
LAUNCHER = OFFDISC / 'launcher'


def _cc():
    cc = shutil.which('gcc') or shutil.which('cc')
    if not cc:
        return None
    with tempfile.TemporaryDirectory() as d:
        src = Path(d) / 'm.c'
        src.write_text('int main(void){return sizeof(void*)!=4;}\n')
        r = subprocess.run([cc, '-m32', str(src), '-o', str(Path(d) / 'm')], capture_output=True)
        if r.returncode or subprocess.run([str(Path(d) / 'm')]).returncode:
            return None
    return cc


class LauncherC(unittest.TestCase):
    def run_test(self, name):
        cc = _cc()
        if not cc:
            self.skipTest('no 32-bit C compiler')
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / name
            r = subprocess.run([cc, '-m32', '-std=gnu99', '-DHOST_TEST', '-w', '-I' + str(LAUNCHER), '-I' + str(OFFDISC),
                                '-I' + str(OFFDISC / 'usb_hid'), str(LAUNCHER / (name + '.c')), str(LAUNCHER / 'cont.c'),
                                '-o', str(out)], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr[-2000:])
            r = subprocess.run([str(out)], capture_output=True, text=True, cwd=d)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_share_runs(self):
        self.run_test('test_share_runs')

    def test_cover_packs(self):
        self.run_test('test_cover_packs')

    def test_remod_heading(self):
        self.run_test('test_remod_heading')

    def test_select_music(self):
        self.run_test('test_select_music')

    def test_settings_save(self):
        self.run_test('test_settings_save')

    def test_cache_folder(self):
        self.run_test('test_cache_folder')

    def test_game_paths(self):
        self.run_test('test_game_paths')

    def test_courses(self):
        self.run_test('test_courses')

    def test_catalog_lines(self):
        self.run_test('test_catalog_lines')

    def test_the_black_another_stays_in_sirius_ps2(self):
        """EMPRESS's own art for the fourth difficulty is not painted over there, and its records keep that chart."""
        text = (LAUNCHER / 'main.c').read_text(encoding='utf-8')
        self.assertIn('badge_black = home_game;', text)
        self.assertNotIn('0x18b4e0', text)
        self.assertIn('if (badge_black && !b->badge) return 0;', (LAUNCHER / 'badges.h').read_text(encoding='utf-8'))

    def test_an_iso_gets_the_same_words_as_a_boot(self):
        main = (LAUNCHER / 'main.c').read_text(encoding='utf-8')
        builder = (LAUNCHER.parent / 'cache_builder.c').read_text(encoding='utf-8')
        self.assertEqual((builder.count('game_words()'), builder.count('remod_apply()'), builder.count('lift_words()')), (2, 0, 0))
        self.assertEqual((main.count('game_words()'), main.count('remod_apply()'), main.count('lift_words()')), (1, 1, 1))

    def test_what_remod_needs_is_read_at_every_boot(self):
        """build_inner is skipped with a prepared cache; what it reads of the runtime's addresses is gone then."""
        text = (Path(__file__).resolve().parents[1] / 'offdisc' / 'launcher' / 'main.c').read_text(encoding='utf-8')
        body = lambda name: text[text.index('static int %s(' % name):].split('\n}\n')[0]
        for name in ('remod_fs_at', 'remod_gsm_at', 'lift_words_at', 'option_lit_at', 'option_box_at'):
            self.assertRegex(body('shared_settings_bind'), name + ' ?=')
            self.assertNotRegex(body('build_inner'), name + ' ?=')


if __name__ == '__main__':
    unittest.main()
