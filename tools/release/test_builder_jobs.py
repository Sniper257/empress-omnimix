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
from home_games import HOMES, RESORT, SIRIUS

TOOLS = {'missing': [], 'ffmpeg': True, 'winget': False}
OPTIONS = dict(movies=True, skins=True, previews=True, discs=True, revived='console', songs='all', steps=list(B.CUSTOM), extras=['movies'])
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
                      work='', remod='', copy_to='', names={})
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
        self.plan('songs', tools={'missing': ['numba'], 'ffmpeg': True, 'winget': True})
        self.assertEqual([r.step for r in self.rows if r.state == 'run'][:2], ['pip', 'discs'])         # much faster with them
        self.plan('custom', o=dict(steps=['discs']), tools={'missing': ['numba'], 'ffmpeg': True, 'winget': True})
        self.assertNotIn('pip', [r.step for r in self.rows])                                            # but they do without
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
        self.assertEqual(cmds['cache'][2:], ['cache', v['megamix'], '--config-dir', cmds['cache'][-1]])
        self.assertTrue(cmds['cache'][-1].startswith(str(self.d / 'card')))
        self.assertEqual(cmds['import'][cmds['import'].index('--out') + 1], str(self.d / 'pc' / 'arcade-batch'))


def music_list(contents, version):
    p = Path(contents) / 'data' / 'info' / '0'
    p.mkdir(parents=True, exist_ok=True)
    (p / 'music_data.bin').write_bytes(b'IIDX' + version.to_bytes(4, 'little'))


class Extras(unittest.TestCase):
    setUp, plan = Jobs.setUp, Jobs.plan

    def command(self, job, **o):
        o = dict(OPTIONS, **o)
        return B.commands(B.check(job, self.v, o, TOOLS), self.v, o)

    def test_only_what_is_ticked(self):
        self.assertEqual(self.plan('extras'), dict(extras='run', cache='run', copy='skip'))
        self.assertEqual(self.plan('extras', o=dict(extras=[]))['extras'], 'need')
        self.assertEqual(self.plan('extras', contents='')['extras'], 'need')
        self.assertEqual(self.command('extras', extras=['skins', 'music'])['extras'][-2:], ['--only', 'skins,music,voices'])
        none = {'missing': [], 'ffmpeg': False, 'winget': True}
        self.assertIn('ffmpeg', self.plan('extras', tools=none))
        self.assertNotIn('ffmpeg', self.plan('extras', tools=none, o=dict(extras=['skins'])))

    def test_the_listed_songs_only_when_chosen(self):
        self.assertNotIn('--song-list', self.command('songs')['import'])
        for choice, name in B.SONG_LISTS.items():
            if name:
                line = self.command('songs', songs=choice)['import']
                self.assertTrue(Path(line[line.index('--song-list') + 1]).is_file())

    def arcade(self):
        """The SIRIUS arcade's folder, and Resort Anthem's beside it."""
        resort = self.d / 'JDZ' / 'contents' / 'data' / 'graph_data' / 'sys'
        resort.mkdir(parents=True)
        for name in ('gmframe0.bin', 'mselect.bin', 'mlist.bin', 'common.bin'):
            (resort / name).touch()
        select = self.d / 'IIDX17' / 'data' / 'graph_data' / 'sys' / 'mselect'
        select.mkdir(parents=True)
        (select.parent / 'gmframe0.bin').write_bytes(b'')
        (select / 'system.idx').write_bytes(b'\0DE_17\0')
        return str(self.d / 'IIDX17')

    def test_sirius_cs_from_nothing_to_an_iso(self):
        new, o, zipped = str(self.d / 'pc' / 'NEW'), dict(songs='sirius', disc=True), self.d / B.REMOD_NAME
        zipped.write_text('')
        chosen = dict(megamix=new, older=self.arcade(), remod=str(zipped), o=o)
        self.assertEqual(self.plan('sirius', **chosen), dict(release='skip', base='run', remod='run', **{'import': 'run'}, cache='run', image='run', copy='skip'))
        self.assertEqual(self.rows[-2].values['path'], str(Path(new).parent / 'SIRIUS.DVD5.ISO'))
        self.assertEqual(self.plan('sirius', **dict(chosen, contents=''))['import'], 'need')
        self.assertEqual(self.plan('sirius', **dict(chosen, older=''))['older'], 'need')
        self.assertEqual(self.plan('sirius', **dict(chosen, older=str(self.d / 'arcade')))['older'], 'need')
        self.assertEqual(self.plan('sirius', **dict(chosen, remod=''))['image'], 'need')
        self.assertEqual(self.plan('sirius', **dict(chosen, remod='', o=dict(o, disc=False)))['image'], 'skip')
        self.assertEqual(self.plan('sirius', **dict(chosen, image=str(Path(new) / 'a.iso')))['image'], 'need')
        self.assertEqual(self.plan('sirius', **dict(chosen, megamix=''))['megamix'], 'need')
        commands = lambda **more: B.commands(self.rows, dict(self.v, megamix=new, older='', release='', copy_to='', work='', names={}), dict(OPTIONS, **{**o, **more}))['import']
        self.assertEqual([[f in c for f in ('--fit-dvd', '--dual-layer', '--best')] for c in (commands(dvd=True), commands(dvd=True, dual=True), commands(dvd=True, best=True))],
                         [[True, False, False], [True, True, False], [True, False, True]])
        for job in ('full', 'update', 'songs', 'custom'):
            self.assertFalse({'image', 'sprites'} & {*B.JOBS.get(job, B.CUSTOM), *B.FIELDS[job]})
        self.assertIn('sprites', B.MORE['sirius'])

    def test_a_readme_of_your_own_for_the_iso(self):
        (self.megamix / 'remod').mkdir()
        (self.megamix / 'remod' / B.REMOD_NAME).touch()
        mine, o = self.d / 'my readme.txt', dict(songs='sirius', disc=True)
        command = lambda: B.commands(self.rows, dict(self.v, readme=str(mine), release='', copy_to='', work='', names={}), dict(OPTIONS, **o))['image']
        self.plan('iso', readme=str(mine), o=o)
        self.assertIn('w_readme', [r.text for r in self.rows])
        self.assertNotIn('--readme', command())
        mine.write_text('hello')
        self.plan('iso', readme=str(mine), o=o)
        self.assertNotIn('w_readme', [r.text for r in self.rows])
        self.assertEqual(command()[-2:], ['--readme', str(mine)])

    def test_the_iso_alone(self):
        o = dict(songs='sirius', disc=False)
        self.assertEqual((self.plan('iso', o=o), self.rows[-1].text), (dict(image='need'), 'x_iso_remod'))
        (self.megamix / 'remod').mkdir()
        (self.megamix / 'remod' / B.REMOD_NAME).write_text('')
        self.assertEqual(self.plan('iso', o=o), dict(image='run'))
        self.assertEqual(self.rows[-1].values['path'], str(self.megamix.absolute().parent / 'SIRIUS.DVD5.ISO'))
        self.assertEqual(self.plan('iso', megamix=str(self.d / 'none'), o=o)['megamix'], 'need')

    def test_resort_anthem_cs_from_nothing_to_an_iso(self):
        new, zipped, key = str(self.d / 'pc' / 'NEW'), self.d / B.REMOD_NAME, RESORT.key
        zipped.write_text('')
        self.arcade()
        jdz = str(self.d / 'JDZ')
        chosen = dict(megamix=new, older=jdz, remod=str(zipped), o=dict(songs=key, disc=True, dvd=True, dual=True))
        self.assertEqual(self.plan(key, **chosen), dict(release='skip', base='run', remod='run', **{'import': 'run'}, cache='run', image='run', copy='skip'))
        v = dict(self.v, megamix=new, older=jdz)
        line = B.commands(self.rows, v, dict(OPTIONS, **chosen['o']))['import']
        self.assertEqual((Path(line[line.index('--song-list') + 1]).name, line[line.index('--older') + 1]), (RESORT.songs, jdz))
        self.assertTrue({'--fit-dvd', '--dual-layer', '--disc'} <= set(line) and '--resort' not in line and '--notes' not in line)
        notes = B.commands(self.rows, dict(v, lincle_notes=jdz), dict(OPTIONS, **chosen['o']))['import']
        self.assertEqual(notes[notes.index('--notes') + 1], jdz)
        self.assertEqual(['lincle_notes' in B.FIELDS[h.key] for h in HOMES], [True, True, False])
        self.assertEqual(['resort' in B.FIELDS[h.key] for h in HOMES], [True, False, True])
        self.assertEqual([Path(B.work_folder(dict(v, work_name=h.work))).name for h in HOMES], ['arcade-batch', 'arcade-batch-resort', 'arcade-batch-lincle'])
        for wrong in ('', str(self.d / 'IIDX17'), str(self.d / 'arcade')):
            self.assertEqual(self.plan(key, **dict(chosen, older=wrong))['older'], 'need')
        self.assertEqual(self.rows[0].values, {'name': 'RESORT ANTHEM'})
        self.assertEqual(self.plan(key, **dict(chosen, contents=jdz + '/contents'))['import'], 'need')       # the two arcades swapped
        self.assertIn('x_home_contents', [r.text for r in self.rows])
        self.assertEqual(self.plan(SIRIUS.key, **dict(chosen, o=dict(songs=SIRIUS.key, disc=False)))['older'], 'need')

    def test_each_home_game_has_its_own_files_and_the_same_job(self):
        self.assertEqual([B.JOBS[h.key] for h in HOMES[1:]], [B.JOBS[SIRIUS.key]] * (len(HOMES) - 1))
        names = [set(B.OWN[h.key].values()) for h in HOMES]
        every = set().union(*names)
        self.assertFalse(len(every) < sum(map(len, names)) or every & {'megamix', 'older', 'copy_to', 'resort'})
        for lang in B.TEXT.values():
            for h in HOMES:
                self.assertTrue(lang['d_' + h.key] and lang['dual_' + h.key])
        import arcade_batch
        for h in HOMES:
            few, more = (len(arcade_batch.song_list(B.HERE / n)) for n in (h.songs, h.more))
            for lang in B.TEXT.values():
                self.assertTrue(str(few) in lang['dual_' + h.key] and str(few + more) in lang['dual_' + h.key], h.key)

    def test_the_tabs_folders_stay_apart(self):
        songs, o = self.megamix / 'songs', dict(songs='sirius', disc=False)
        for style in ('empress', 'sirius', 'red', 'gold'):
            (songs / style).mkdir(parents=True)
            (songs / style / 'index.txt').write_text('' if style == 'gold' else 'a_song\n')
        (songs / 'styles.txt').write_text('sirius\nempress\ngold\nred\n')
        self.assertEqual(self.plan('sirius', older=self.arcade(), o=o)['megamix'], 'need')
        (songs / 'red' / 'index.txt').write_text('')
        self.assertNotIn('megamix', self.plan('sirius', older=str(self.d / 'IIDX17'), o=o))
        (songs / 'old_version').mkdir()
        (songs / 'old_version' / 'index.txt').write_text('a_song\n')
        self.assertEqual(self.plan('update')['megamix'], 'need')
        (songs / 'red' / 'index.txt').write_text('a_song\n')                    # OMNIMIX with OLD VERSION beside its styles
        self.assertNotIn('megamix', self.plan('update'))
        (songs / 'red' / 'index.txt').write_text('')
        self.assertNotIn('megamix', self.plan('sirius', older=str(self.d / 'IIDX17'), o=o))
        jdz, theirs = str(self.d / 'JDZ'), dict(songs=RESORT.key, disc=False)
        self.plan(RESORT.key, older=jdz, o=theirs)
        self.assertEqual((self.rows[0].text, self.rows[0].values['tab']), ('x_is_home', 'SIRIUS CS'))
        (songs / 'sirius').rename(songs / 'resort_anthem')
        self.assertNotIn('megamix', self.plan(RESORT.key, older=jdz, o=theirs))
        self.plan('sirius', older=str(self.d / 'IIDX17'), o=o)
        self.assertEqual((self.rows[0].text, self.rows[0].values['tab']), ('x_is_home', 'RESORT ANTHEM CS'))
        self.assertEqual(self.plan('update')['megamix'], 'need')
        (songs / 'resort_anthem' / 'index.txt').unlink()                        # an import that stopped after some older songs
        self.assertNotIn('megamix', self.plan(RESORT.key, older=jdz, o=theirs))

    def test_the_room_for_a_disc_has_words_of_its_own(self):
        v = dict(megamix=str(Path(__file__).parent), work='')
        with mock.patch.object(B, 'free_gb', lambda p: 30):
            said = lambda disc: [(r.text, r.values.get('room')) for r in B.warnings(v, {'import'}, disc)]
            self.assertEqual((said(None), said(20), said(35)), ([('w_space', None)], [], [('w_space_disc', 35)]))

    def test_a_home_games_settings_once(self):
        self.assertEqual(B.home_options('video 1\n', SIRIUS), 'video 1\nstyleoff empress\nmenus sirius_ps2\nframe sirius\n')
        self.assertEqual(B.home_options('styleoff empress\nmenus lincle\nframe gold\n', RESORT), 'styleoff empress\nmenus resort_anthem_ps2\nframe resort_anthem\n')
        self.assertEqual(B.settings_mark(self.d, SIRIUS), self.d / '.megamix' / 'sirius-settings')      # as Builders before have named it

    def test_every_command_is_one_its_tool_takes(self):
        """The import runs its parts, and no others, for the command of each job."""
        import arcade_batch
        import arcade_import
        modules = dict(arcade_batch='songs', note_skins='skins', judge_skins='skins', explosion_packs='skins', lane_covers='skins', lane_beams='skins', choice_art='skins', sirius_boxes='skins', wheel_titles='skins', arcade_songdb='skins',
                       arcade_voices='voices', select_music='music', previews='previews', arcade_movie='movies')
        ran, args = set(), []

        def fake(part):
            m = mock.MagicMock()
            for f in ('main', 'build', 'build_all'):
                getattr(m, f).side_effect = lambda *a, **k: (ran.add(part), args.extend(a[0] if isinstance(a[0], list) else []))
            return m
        everything = {'songs', 'skins', 'voices', 'music', 'previews', 'movies'}
        music_list(self.v['contents'], 35)
        self.v['names'] = {35: 'NEXT GAME'}
        for job, o, parts in (('songs', {}, everything), ('update', dict(movies=False, previews=False), everything - {'movies', 'previews'}),
                              ('extras', dict(extras=['movies']), {'movies'}), ('extras', dict(extras=['previews', 'skins']), {'previews', 'skins'}),
                              ('extras', dict(extras=['music']), {'music', 'voices'})):
            ran.clear()
            args.clear()
            cmds = self.command(job, **o)
            line = (cmds.get('import') or cmds.get('extras'))[2:]
            with mock.patch.dict('sys.modules', {m: fake(p) for m, p in modules.items()}), \
                    mock.patch.object(arcade_import, 'need_packages'), mock.patch('builtins.print'):
                arcade_import.main(line)
            self.assertEqual(ran, parts, job)
            self.assertEqual('35=NEXT GAME' in args, 'songs' in parts)

    def test_a_newer_game_is_asked_for_its_name_once(self):
        work = self.d / 'pc' / 'arcade-batch'
        music_list(self.v['contents'], 34)
        self.assertEqual(B.new_versions(self.v['contents'], work), [])
        music_list(self.v['contents'], 35)
        self.assertEqual(B.new_versions(self.v['contents'], work), [35])
        self.assertNotIn('need', self.plan('songs').values())                       # a name is optional
        self.assertIn('need', self.plan('songs', names={35: 'Zinrai'}).values())    # a folder there is already
        work.mkdir()
        (work / 'batch.json').write_text(json.dumps({'style_names': {'35': ['next', 'NEXT', 'Next']}}))
        self.assertEqual(B.new_versions(self.v['contents'], work), [])


def release(path, files):
    with zipfile.ZipFile(path, 'w') as z:
        for name, text in files.items():
            z.writestr(name, text)
        z.writestr(B.RELEASE_LIST, json.dumps({n: hashlib.sha256(t.encode()).hexdigest() for n, t in files.items()}))
    return path


class Release(unittest.TestCase):
    OLD = {B.BUILDER: 'old', 'release.mmr': '1', B.RELEASED: '1700000000', 'gone.py': 'x', 'vendor/a.py': 'a'}
    NEW = {B.BUILDER: 'new', 'release.mmr': '2', B.RELEASED: '1700000001', 'vendor/b.py': 'b'}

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
            for name, files in ('omnimix-old.zip', self.OLD), ('omnimix (3).zip', {B.BUILDER: 'before', 'release.mmr': '0'}):
                release(d / name, files)                                                 # copied later, made before
            self.assertIsNone(B.newer_release([d], here))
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
