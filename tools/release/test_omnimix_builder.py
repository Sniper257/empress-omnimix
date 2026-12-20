import importlib.machinery
import importlib.util
import os
import tempfile
import unittest
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
loader = importlib.machinery.SourceFileLoader('omnimix_builder', str(HERE / 'omnimix_builder.pyw'))
spec = importlib.util.spec_from_loader('omnimix_builder', loader)
builder = importlib.util.module_from_spec(spec)
loader.exec_module(builder)


class Paths(unittest.TestCase):
    def test_game_path_from_a_windows_folder(self):
        self.assertEqual(builder.game_path('mmce1', r'E:\omnimix'), 'mmce1:/omnimix/')
        self.assertEqual(builder.game_path('usb', 'F:\\games\\MEGAMIX\\'), 'mass:/games/MEGAMIX/')
        self.assertEqual(builder.game_path('mmce0', 'E:\\'), 'mmce0:/')

    def test_game_paths_the_launcher_accepts(self):
        for good in ('mmce0:/MEGAMIX/', 'mass:/a/b/', 'mmce1:/'):
            self.assertTrue(builder.valid_game_path(good), good)
        for bad in ('mmce0:/MEGAMIX', 'E:/MEGAMIX/', 'mmce2:/x/', 'mass:\\x\\'):
            self.assertFalse(builder.valid_game_path(bad), bad)

    def test_a_whole_drive_gets_the_megamix_folder_name(self):
        root = Path(os.path.abspath(os.sep))
        self.assertEqual(builder.copy_target(root, Path('D:/x/OMNIMIX')), root / 'OMNIMIX')
        self.assertEqual(builder.copy_target(root / 'card', 'D:/x/OMNIMIX'), root / 'card')


class Copy(unittest.TestCase):
    def test_copies_new_and_changed_files_and_keeps_the_ps2_settings(self):
        with tempfile.TemporaryDirectory() as d:
            src, dst = Path(d, 'pc'), Path(d, 'card')
            for p, text in (('songs/a.bin', 'aa'), ('songs/b.bin', 'b'), ('launcher.cfg', 'pc'), ('new.txt', 'n'),
                            ('controllers.0', 'pc'), ('debug.cfg', 'pc')):
                (src / p).parent.mkdir(parents=True, exist_ok=True)
                (src / p).write_text(text)
            for p, text in (('songs/a.bin', 'aa'), ('songs/b.bin', 'bb'), ('launcher.cfg', 'card'),
                            ('controllers.0', 'card')):
                (dst / p).parent.mkdir(parents=True, exist_ok=True)
                (dst / p).write_text(text)
            os.utime(dst / 'songs/a.bin', (os.stat(src / 'songs/a.bin').st_mtime,) * 2)
            todo, size, same, kept = builder.copy_plan(src, dst)
            self.assertEqual(sorted(p.as_posix() for p, _ in todo), ['debug.cfg', 'new.txt', 'songs/b.bin'])
            self.assertEqual((size, same), (4, 1))
            self.assertEqual(sorted(kept), ['controllers.0', 'launcher.cfg'])


class Remod(unittest.TestCase):
    def test_takes_the_empress_patch_from_the_pnach_zip(self):
        with tempfile.TemporaryDirectory() as d:
            z = Path(d, builder.REMOD_ZIP)
            with zipfile.ZipFile(z, 'w') as f:
                f.writestr('PS2 IIDX ReMOD pnach (PCSX2)/SLPM-55221_44111A43.pnach', 'empress')
                f.writestr('PS2 IIDX ReMOD pnach (PCSX2)/SLPM-66621_X.pnach', 'other')
            Path(d, 'MEGAMIX').mkdir()
            target = builder.remod_install(z, Path(d, 'MEGAMIX'))
            self.assertEqual(target, Path(d, 'MEGAMIX', 'remod', builder.REMOD_NAME))
            self.assertEqual(target.read_text(), 'empress')

    def test_a_zip_without_the_empress_patch_is_refused(self):
        with tempfile.TemporaryDirectory() as d:
            z = Path(d, 'other.zip')
            with zipfile.ZipFile(z, 'w') as f:
                f.writestr('x.pnach', 'x')
            with self.assertRaises(FileNotFoundError):
                builder.remod_install(z, Path(d, 'MEGAMIX'))

    def test_the_build_for_the_original_megamix_is_named(self):
        with tempfile.TemporaryDirectory() as d:
            pnach, mods, other = Path(d, builder.REMOD_ZIP), Path(d, 'mods.zip'), Path(d, 'other.zip')
            with zipfile.ZipFile(pnach, 'w') as f:
                f.writestr('PS2 IIDX ReMOD pnach (PCSX2)/SLPM-55221_44111A43.pnach', 'empress')
            with zipfile.ZipFile(mods, 'w') as f:
                f.writestr('PS2_IIDX_ReMOD_Patcher(EMPRESSMEGAMIX)/PS2/remod/mod.txt', 'name PS2 IIDX ReMOD\nW 1 2 3\n')
            with zipfile.ZipFile(other, 'w') as f:
                f.writestr('mod.txt', 'name something else\n')
            self.assertEqual([builder.remod_source(p) for p in (pnach, mods, other, Path(d, builder.REMOD_NAME))],
                             [None, 'remod_megamix', 'remod_missing', None])

    def test_the_build_for_the_original_megamix_is_turned_off(self):
        with tempfile.TemporaryDirectory() as d:
            m = Path(d)
            (m / 'mods' / 'remod').mkdir(parents=True)
            (m / 'mods' / 'remod' / 'mod.txt').write_text('name PS2 IIDX ReMOD\nW 1 2 3\n')
            (m / 'mods' / 'cn').mkdir()
            (m / 'mods' / 'cn' / 'mod.txt').write_text('name Chinese\n')
            (m / 'mods.txt').write_text('cn\nremod\n')
            (m / 'launcher.cfg').write_text('video 1\nmod cn\nmod remod\n')
            self.assertEqual(builder.megamix_remod_off(m), ['remod'])
            self.assertEqual((m / 'mods.txt').read_text(), 'cn\n')
            self.assertEqual((m / 'launcher.cfg').read_text(), 'video 1\nmod cn\n')
            self.assertTrue((m / 'mods' / 'remod' / 'mod.txt').is_file())
            self.assertEqual(builder.megamix_remod_off(m), [])


class LauncherOptions(unittest.TestCase):
    CFG = 'gamepath mmce1:/omnimix/\nvideo 1\nlanebright 12\nnoteskin arcade06\nmod cn\nstyleoff sirius\nsaveformat 2\n'

    def test_select_music_is_kept_by_name(self):
        o = builder.read_options(self.CFG + 'selectmusic ZINRAI (AC)\n')
        self.assertEqual(o['selectmusic'], 'ZINRAI (AC)')
        self.assertIn('\nselectmusic ZINRAI (AC)\n', builder.apply_options(self.CFG, o))
        self.assertNotIn('selectmusic', builder.apply_options(self.CFG + 'selectmusic ZINRAI (AC)\n', dict(o, selectmusic='')))

    def test_autoboot_is_written_after_autosave(self):
        o = builder.read_options(self.CFG + 'autoboot 1\n')
        self.assertEqual(o['autoboot'], 1)
        self.assertIn('video 1\nautoboot 1\n', builder.apply_options(self.CFG, o))
        self.assertNotIn('autoboot', builder.apply_options(self.CFG + 'autoboot 1\n', dict(o, autoboot=0)))

    def test_reads_the_cache_settings(self):
        o = builder.read_options(self.CFG)
        self.assertEqual((o['video'], o['noteskin'], o['judgeskin'], o['styleoff']), (1, 'arcade06', '', ['sirius']))

    def test_replaces_only_the_cache_settings(self):
        o = dict(video=2, savebatch=1, noteskin='', judgeskin='arcade13',
                 styleoff=['iidx_34', 'custom'])
        out = builder.apply_options(self.CFG, o)
        self.assertEqual(out, 'gamepath mmce1:/omnimix/\nvideo 2\nsavebatch 1\njudgeskin arcade13\n'
                              'styleoff iidx_34\nstyleoff custom\nlanebright 12\nmod cn\nsaveformat 2\n')     # mod lines: the launcher's
        self.assertEqual(builder.read_options(out)['styleoff'], ['iidx_34', 'custom'])

    def test_folder_voices_setting(self):
        o = dict(builder.read_options(self.CFG + 'foldervoice 1\n'))
        self.assertEqual(o['foldervoice'], 1)
        self.assertIn('\nfoldervoice 1\n', builder.apply_options(self.CFG, o))
        self.assertNotIn('foldervoice', builder.apply_options(self.CFG + 'foldervoice 1\n', dict(o, foldervoice=0)))
        self.assertIn('\nfoldervoice 2\n', builder.apply_options(self.CFG, dict(o, foldervoice=2)))

    def test_lane_brightness_and_beam_length(self):
        o = dict(builder.read_options(self.CFG + 'lanebright 15\nbeamlen 0\n'))
        self.assertEqual((o['lanebright'], o['beamlen']), (15, 1))                   # kept in the launcher's range
        out = builder.apply_options(self.CFG + 'lanebright 3\n', dict(o, lanebright=12))
        self.assertIn('\nlanebright 12\n', out)
        self.assertEqual(out.count('lanebright'), 1)
        self.assertEqual(builder.read_options('')['beamlen'], 10)

    def test_note_height_and_gauge_auto_shift(self):
        o = dict(builder.read_options(self.CFG + 'noteh 40\nremodgas 0\n'))
        self.assertEqual((o['noteh'], o['remodgas']), (30, 0))
        self.assertIn('\nremodgas 0\n', builder.apply_options(self.CFG, o))
        self.assertNotIn('remodgas', builder.apply_options(self.CFG + 'remodgas 0\n', dict(o, remodgas=1)))   # ON: default
        shown = {k: v for k, v in o.items() if k not in builder.SHOWN_ONLY}           # window without ReMOD
        self.assertIn('\nremodgas 0\n', builder.apply_options(self.CFG + 'remodgas 0\n', shown))
        self.assertIn('\nnoteh 15\n', builder.apply_options(self.CFG, dict(o, noteh=15)))

    def test_explosion_override(self):
        o = dict(builder.read_options(self.CFG + 'bombpack 14\n'))
        self.assertEqual(o['bombpack'], 14)
        self.assertIn('\nbombpack 14\n', builder.apply_options(self.CFG, o))
        self.assertNotIn('bombpack', builder.apply_options(self.CFG, dict(o, bombpack=0)))
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / 'custom').mkdir()
            (Path(d) / 'custom' / 'catalog.txt').write_text(
                'MMCA1\n0 3 1 0 0 custom/compiled/n.bin NOTES\n1 14 12 30 31 custom/compiled/a.bin SPADA\n'
                '1 1 9 56 51 custom/compiled/b.bin Default (AC)\n')
            self.assertEqual(builder.bomb_packs(d), [(14, 'SPADA'), (1, 'Default (AC)')])
            c = builder.launcher_choices(d, (Path(d), dict(notes=[], judge=[], styles=[], bombs=[[2, 'First generation (AC)']])))
            self.assertEqual(sorted(c['bombs']), [(1, 'Default (AC)'), (2, 'First generation (AC)'), (14, 'SPADA')])

    def test_an_unfinished_ps2_save_is_left_alone(self):
        with tempfile.TemporaryDirectory() as d:
            Path(d, 'launcher.cfg').write_text(self.CFG)
            Path(d, 'launcher.cfg.pending').write_bytes(b'MMIXCFG1' + bytes(30))
            with self.assertRaises(RuntimeError):
                builder.write_options(d, builder.read_options(''))
            self.assertEqual(Path(d, 'launcher.cfg').read_text(), self.CFG)

    def test_lists_what_the_launcher_offers(self):
        with tempfile.TemporaryDirectory() as d:
            m = Path(d)
            for path, text in (('skins/notes/list.txt', 'arcade01\nbroken\n'), ('skins/notes/arcade01/skin.txt', 'name Gorgeous\n'),
                               ('songs/styles.txt', 'sirius\ncustom\n'), ('songs/sirius/style.txt', 'name IIDX 17 SIRIUS\n')):
                (m / path).parent.mkdir(parents=True, exist_ok=True)
                (m / path).write_text(text)
            c = builder.launcher_choices(m)
            self.assertEqual(c['notes'], [('arcade01', 'Gorgeous')])
            self.assertEqual(c['styles'], [('sirius', 'IIDX 17 SIRIUS'), ('custom', 'custom')])
            self.assertEqual(c['judge'], [])


class ArcadeScan(unittest.TestCase):
    def test_the_arcade_skins_and_styles_come_first_and_installed_ones_stay(self):
        with tempfile.TemporaryDirectory() as d:
            m = Path(d)
            for path, text in (('skins/notes/list.txt', 'arcade01\nmine\n'), ('skins/notes/arcade01/skin.txt', 'name Old\n'),
                               ('skins/notes/mine/skin.txt', 'name Mine\n'), ('songs/styles.txt', 'empress\nsirius\n')):
                (m / path).parent.mkdir(parents=True, exist_ok=True)
                (m / path).write_text(text)
            index = {'notes': [{'dir': 'arcade01', 'name': 'Gorgeous', 'png': 'notes01.png'}], 'judge': [],
                     'styles': [{'dir': 'epolis', 'name': 'EPOLIS'}, {'dir': 'sirius', 'name': 'SIRIUS'}]}
            c = builder.launcher_choices(m, (Path(d, 'p'), index))
            self.assertEqual(c['notes'], [('arcade01', 'Gorgeous', Path(d, 'p', 'notes01.png')), ('mine', 'Mine')])
            self.assertEqual([x[0] for x in c['styles']], ['epolis', 'empress', 'sirius'])
            self.assertFalse(builder.launcher_choices(m)['voices'])
            self.assertTrue(builder.launcher_choices(m, (Path(d, 'p'), dict(index, voices=True)))['voices'])

    def test_ticked_loops_are_select_music_choices_before_they_are_converted(self):
        with tempfile.TemporaryDirectory() as d:
            m = Path(d)
            loops = [['zinrai', 'syssd_bgm_default_l3', 'ZINRAI (AC)', 'a.sd9', False],
                     ['zinrai', 'syssd_bgm_arena', 'ZINRAI arena', 'b.sd9', True],
                     ['bistrover', 'syssd_bgm_default_l3', 'BISTROVER (AC)', 'c.sd9', False]]
            self.assertEqual([n for n, _ in builder.select_choices(m, loops)], ['ZINRAI (AC)', 'BISTROVER (AC)'])
            builder.select_music.write_wanted(m, {'zinrai': {'syssd_bgm_arena'}, 'bistrover': set()})
            self.assertEqual(builder.select_choices(m, loops), [('ZINRAI arena', 'b.sd9')])
            self.assertEqual(builder.launcher_choices(m, (m, dict(notes=[], judge=[], styles=[], music=loops)))['music'],
                             [('ZINRAI arena', 'b.sd9')])

    def test_empress_can_not_be_switched_off(self):
        o = dict(builder.read_options(''), styleoff=['empress', 'gold'])
        self.assertEqual(builder.read_options(builder.apply_options('', o))['styleoff'], ['gold'])


class Texts(unittest.TestCase):
    def test_every_language_has_every_text_with_the_same_fields(self):
        import string
        fields = lambda t: sorted(f for _, f, _, _ in string.Formatter().parse(t) if f)
        for lang, texts in builder.TEXT.items():
            self.assertEqual(set(texts), set(builder.TEXT['en']), lang)
            for key, text in texts.items():
                self.assertEqual(fields(text), fields(builder.TEXT['en'][key]), (lang, key))


if __name__ == '__main__':
    unittest.main()
