"""The Builder's jobs: the plan for each, its own update, and the PS2 discs beside the EMPRESS ISO."""
import hashlib
import json
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

import builder_core as B
import discs

TOOLS = {'missing': [], 'ffmpeg': True, 'winget': False}
OPTIONS = dict(movies=True, skins=True, previews=True, discs=True, revived='console', steps=list(B.CUSTOM))
DISCS = [('id', 'EMPRESS Disc1', 100), ('gold', 'GOLD', 200), ('red', 'IIDX RED', 300)]


class Jobs(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.d = Path(d.name)
        self.megamix = self.d / 'pc' / 'MEGAMIX'
        (self.megamix / 'EMPRESS').mkdir(parents=True)
        (self.megamix / '.megamix').mkdir()
        (self.megamix / '.megamix' / 'installed.json').write_text(json.dumps({'packages': {'id': {}, 'red': {}}}))
        (self.d / 'isos').mkdir()
        for name, size in (('EMPRESS.iso', 100), ('gold.ISO', 200), ('red.iso', 300), ('other.iso', 7)):
            (self.d / 'isos' / name).write_bytes(bytes(size))
        (self.d / 'arcade' / 'data').mkdir(parents=True)
        (self.d / 'card').mkdir()
        self.v = dict(release='', megamix=str(self.megamix), iso=str(self.d / 'isos' / 'EMPRESS.iso'), contents=str(self.d / 'arcade'),
                      work='', remod='', copy_to='')
        for p in (mock.patch.object(discs, 'supported', lambda *a: DISCS), mock.patch.object(B, 'free_gb', lambda p: 500)):
            p.start()
            self.addCleanup(p.stop)

    def plan(self, job, tools=TOOLS, **v):
        o = dict(OPTIONS, **v.pop('o', {}))
        self.rows = B.check(job, dict(self.v, **v), o, tools)
        return {r.step or r.field or r.text: r.state for r in self.rows}

    def test_update_needs_only_what_it_has(self):
        self.assertEqual(self.plan('update'), dict(release='skip', update='run', remod='skip', **{'import': 'run'}, cache='run', copy='skip'))
        self.assertEqual(self.plan('update', contents='')['import'], 'skip')
        self.assertEqual(self.plan('update', contents=str(self.d / 'unplugged'))['import'], 'skip')
        self.assertEqual(self.plan('update', iso='')['iso'], 'need')

    def test_an_unplugged_card_is_left_for_next_time_but_not_when_copying_is_the_job(self):
        away = str(self.d / 'gone' / 'deeper')
        self.assertEqual(self.plan('update', copy_to=away)['copy'], 'skip')
        self.assertEqual(self.plan('copy', copy_to=away)['copy'], 'need')
        self.assertEqual(self.plan('copy', copy_to=str(self.d / 'card'))['copy'], 'run')
        self.assertEqual(self.plan('copy', copy_to=str(self.megamix))['copy'], 'need')

    def test_songs_from_discs_or_the_arcade(self):
        self.assertEqual(self.plan('songs')['discs'], 'run')
        self.assertIn('GOLD', next(r for r in self.rows if r.step == 'discs').values['names'])
        self.assertNotIn('RED', next(r for r in self.rows if r.step == 'discs').values['names'])       # in already
        self.assertEqual(self.plan('songs', contents='', o=dict(discs=False))['contents'], 'need')
        self.assertNotIn('need', self.plan('songs', contents='').values())
        self.assertNotIn('need', self.plan('songs', iso='', o=dict(discs=False)).values())

    def test_set_up_makes_a_folder_or_completes_one(self):
        new = str(self.d / 'pc' / 'NEW')
        self.assertEqual(self.plan('full', megamix=new)['base'], 'run')
        self.assertNotIn('update', self.plan('full', megamix=new))
        self.assertEqual((self.plan('full')['base'], self.plan('full')['update']), ('skip', 'run'))
        (self.d / 'pc' / 'photos').mkdir()
        (self.d / 'pc' / 'photos' / 'a.jpg').write_text('x')
        self.assertEqual(self.plan('full', megamix=str(self.d / 'pc' / 'photos'))['base'], 'need')
        self.assertEqual(self.plan('update', megamix=new)['megamix'], 'need')

    def test_missing_tools_are_installed_before_the_step_that_needs_them(self):
        self.plan('update', tools={'missing': ['numba'], 'ffmpeg': False, 'winget': True})
        steps = [r.step for r in self.rows]
        self.assertEqual(steps[steps.index('import') - 2:steps.index('import')], ['pip', 'ffmpeg'])
        self.assertEqual(self.plan('update', tools={'missing': [], 'ffmpeg': False, 'winget': False})['ffmpeg'], 'need')
        self.assertNotIn('ffmpeg', self.plan('settings', tools={'missing': [], 'ffmpeg': False, 'winget': False}))

    def test_advanced_runs_the_ticked_steps_only(self):
        self.assertEqual(self.plan('custom', o=dict(steps=['cache'])), {'cache': 'run'})
        self.assertEqual(list(self.plan('custom', o=dict(steps=[])).values()), ['need'])

    def test_commands(self):
        v = dict(self.v, copy_to=str(self.d / 'card'))
        (self.d / 'card' / 'launcher.cfg').write_text('')
        cmds = B.commands(B.check('update', v, dict(OPTIONS, movies=False), TOOLS), v, dict(OPTIONS, movies=False))
        self.assertEqual(sorted(cmds), ['cache', 'import', 'update'])
        self.assertIn('--skip-movies', cmds['import'])
        self.assertNotIn('--skip-skins', cmds['import'])
        self.assertIn(str(self.d / 'card'), cmds['cache'])
        self.assertEqual(cmds['import'][cmds['import'].index('--out') + 1], str(self.d / 'pc' / 'arcade-batch'))


def release(path, files):
    with zipfile.ZipFile(path, 'w') as z:
        for name, text in files.items():
            z.writestr(name, text)
        z.writestr(B.RELEASE_LIST, json.dumps({n: hashlib.sha256(t.encode()).hexdigest() for n, t in files.items()}))
    return path


class Release(unittest.TestCase):
    OLD = {B.BUILDER: 'old', 'release.mmr': '1', 'gone.py': 'x', 'vendor/a.py': 'a'}
    NEW = {B.BUILDER: 'new', 'release.mmr': '2', 'vendor/b.py': 'b'}

    def test_updates_the_tools_folder_and_keeps_what_is_the_users(self):
        with tempfile.TemporaryDirectory() as d:
            here, d = Path(d, 'tools'), Path(d)
            here.mkdir()
            B.apply_release(release(d / 'omnimix-old.zip', self.OLD), here)
            (here / 'fonts').mkdir()
            (here / 'fonts' / 'mine.ttf').write_text('font')
            self.assertIsNone(B.newer_release([d], here))                                # this very release
            new = release(d / 'omnimix.zip', self.NEW)
            self.assertEqual(B.newer_release([d, d / 'none'], here), new)
            B.apply_release(new, here)
            self.assertEqual(sorted(p.relative_to(here).as_posix() for p in here.rglob('*') if p.is_file()),
                             sorted([*self.NEW, B.RELEASE_LIST, 'fonts/mine.ttf']))
            self.assertEqual((here / B.BUILDER).read_text(), 'new')

    def test_a_damaged_or_wrong_zip_changes_nothing(self):
        with tempfile.TemporaryDirectory() as d:
            here, d = Path(d, 'tools'), Path(d)
            here.mkdir()
            B.apply_release(release(d / 'a.zip', self.OLD), here)
            bad = d / 'omnimix.zip'
            with zipfile.ZipFile(bad, 'w') as z:
                z.writestr(B.BUILDER, 'tampered')
                z.writestr('release.mmr', '2')
                z.writestr(B.RELEASE_LIST, json.dumps({B.BUILDER: '0' * 64, 'release.mmr': '0' * 64}))
            with self.assertRaises(ValueError):
                B.apply_release(bad, here)
            self.assertEqual((here / B.BUILDER).read_text(), 'old')
            with zipfile.ZipFile(d / 'x.zip', 'w') as z:
                z.writestr('readme', '')
            self.assertEqual((B.release_problem(d / 'x.zip'), B.release_problem(d / 'a.zip')), ('x_release', None))


class Discs(unittest.TestCase):
    setUp = Jobs.setUp

    def test_adds_the_discs_not_in_yet_and_passes_over_a_bad_one(self):
        calls = []

        def run(*args):
            calls.append([str(a) for a in args])
            if args[0] != 'install' and Path(args[0]).name == 'red2.iso':
                return 1
            return 0
        (self.megamix / '.megamix' / 'installed.json').write_text(json.dumps({'packages': {'id': {}}}))
        (self.d / 'isos' / 'red.iso').rename(self.d / 'isos' / 'red2.iso')
        with mock.patch.object(discs, 'run', run):
            discs.main([self.v['iso'], str(self.megamix), '--work', str(self.d / 'work')])
        self.assertEqual([(Path(c[0]).name, Path(c[1]).name) for c in calls],
                         [('gold.ISO', 'gold'), ('install', 'gold'), ('red2.iso', 'red')])

    def test_makes_the_folder_first(self):
        calls, new = [], self.d / 'pc' / 'NEW'
        new.mkdir()
        with mock.patch.object(discs, 'run', lambda *a: calls.append(a) or 0):
            discs.main([self.v['iso'], str(new), '--work', str(self.d / 'work'), '--base-only'])
        self.assertEqual((len(calls), new.exists()), (1, False))


if __name__ == '__main__':
    unittest.main()
