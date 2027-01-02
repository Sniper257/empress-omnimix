"""arcade_batch: song discovery, folder names, versions, and --install into a built base."""
import re
import struct
import json, shutil, unittest
from pathlib import Path
import pytest
import arcade_batch as B
import megamix as M
import test_release as TR


class Batch(unittest.TestCase):
    def test_drop_duplicates(self):
        import tempfile
        with tempfile.TemporaryDirectory() as t:
            songs = Path(t) / 'songs'
            for folder, ident in (('catch_our_fire', 26033), ('catch_our_fire_2', 26033), ('other', 26034)):
                (songs / 'rootage' / folder).mkdir(parents=True)
                (songs / 'rootage' / folder / 'song.txt').write_text('name x\nrecord record.bin\narcade %d\n' % ident)
            (songs / 'rootage' / 'index.txt').write_text('catch_our_fire\nother\ncatch_our_fire_2\n')
            B.drop_duplicates(songs, [{'id': 26033, 'style': 'rootage', 'folder': 'catch_our_fire_2'},
                                      {'id': 26034, 'style': 'rootage', 'folder': 'other'}])
            self.assertEqual(sorted(d.name for d in (songs / 'rootage').iterdir() if d.is_dir()),
                             ['catch_our_fire_2', 'other'])
            self.assertEqual((songs / 'rootage' / 'index.txt').read_text().split(), ['other', 'catch_our_fire_2'])

    def test_drop_duplicates_renames_a_copy_whose_new_name_is_free(self):
        import tempfile
        with tempfile.TemporaryDirectory() as t:
            songs = Path(t) / 'songs'
            for folder, ident in (('first', 1), ('heroes_2', 33003), ('last', 2)):
                (songs / 'sparkle_shower' / folder).mkdir(parents=True)
                (songs / 'sparkle_shower' / folder / 'song.txt').write_text('arcade %d\n' % ident)
            (songs / 'sparkle_shower' / 'heroes_2' / 'movie.mpg').write_bytes(b'm')
            (songs / 'sparkle_shower' / 'index.txt').write_text('first\nheroes_2\nlast\n')
            B.drop_duplicates(songs, [{'id': 33003, 'style': 'sparkle_shower', 'folder': 'heroes'}])
            self.assertEqual((songs / 'sparkle_shower' / 'heroes' / 'movie.mpg').read_bytes(), b'm')
            self.assertFalse((songs / 'sparkle_shower' / 'heroes_2').exists())
            self.assertEqual((songs / 'sparkle_shower' / 'index.txt').read_text().split(), ['first', 'heroes', 'last'])

    def test_auto_jobs(self):
        from unittest import mock
        with mock.patch.object(B, 'free_memory', return_value=16.0), mock.patch.object(B.os, 'cpu_count', return_value=24), \
                mock.patch.object(B.os, 'process_cpu_count', return_value=24, create=True):
            self.assertEqual(B.auto_jobs()[0], 12)                      # (16 - 1) / 1.25 GB
        with mock.patch.object(B, 'free_memory', return_value=64.0), \
                mock.patch.object(B.os, 'process_cpu_count', return_value=8, create=True):
            self.assertEqual(B.auto_jobs()[0], 8)                       # one per CPU thread
        with mock.patch.object(B, 'free_memory', return_value=0.5), \
                mock.patch.object(B.os, 'process_cpu_count', return_value=8, create=True):
            self.assertEqual(B.auto_jobs()[0], 1)
        with mock.patch.object(B, 'free_memory', return_value=None), \
                mock.patch.object(B.os, 'process_cpu_count', return_value=6, create=True):
            self.assertEqual(B.auto_jobs()[0], 6)

    setUp, tearDown, bundle = TR.ReleaseTests.setUp, TR.ReleaseTests.tearDown, TR.ReleaseTests.bundle

    def test_source_print_follows_what_the_song_is_built_from(self):
        import base64, tempfile
        with tempfile.TemporaryDirectory() as d:
            src = Path(d, '1001')
            src.mkdir()
            (src / '1001.1').write_bytes(b'charts')
            (src / '1001.2dx').write_bytes(b'keys')
            song = {'texts': {'title': 'A'}, 'levels': [1, 2], 'entry': base64.b64encode(bytes(0x700)).decode(), 'version': 30}
            first = B.source_print(song, src)
            self.assertEqual(B.source_print(song, src), first)
            for name in ('._1001.1', '._1001.2dx', '.DS_Store'):                    # a Mac's copy of the same data
                (src / name).write_bytes(b'mac')
            self.assertEqual(B.source_print(song, src), first)
            (src / '1001.1').write_bytes(b'charts!')
            second = B.source_print(song, src)
            self.assertNotEqual(second, first)
            self.assertNotEqual(B.source_print(dict(song, levels=[1, 3]), src), second)
            (src / '1001.2dx').write_bytes(b'keys, longer')
            self.assertNotEqual(B.source_print(song, src), second)

    def test_find_sources_and_versions(self):
        r = self.root / 'ac'
        (r / 'loose' / '32083').mkdir(parents=True)
        (r / 'loose' / '32083' / '32083.1').write_bytes(b'x')
        (r / 'loose' / '32083_pre').mkdir()
        (r / 'ifs').mkdir()
        (r / 'ifs' / '29025.ifs').write_bytes(b'x')
        (r / 'ifs' / '29025_pre.ifs').write_bytes(b'x')
        found = B.find_sources(r)
        self.assertEqual(sorted(found), [29025, 32083])
        self.assertEqual(B.parse_versions('17-19,32'), {17, 18, 19, 32})
        self.assertEqual(B.parse_styles('pinky_crush, 17,Copula'), {32, 17, 23})
        with self.assertRaises(SystemExit):
            B.parse_styles('nope')
        # a contents folder: data/sound plus data_mods/*/sound, the mods winning
        c = self.root / 'contents'
        (c / 'data' / 'sound').mkdir(parents=True)
        (c / 'data' / 'sound' / '17000.ifs').write_bytes(b'x')
        (c / 'data' / 'sound' / '18000.ifs').write_bytes(b'x')
        for mod in ('omnimix_32', 'omnimix_33'):
            (c / 'data_mods' / mod / 'sound').mkdir(parents=True)
        (c / 'data_mods' / 'omnimix_32' / 'sound' / '18000.ifs').write_bytes(b'x')
        (c / 'data_mods' / 'omnimix_33' / 'sound' / '32083').mkdir()
        (c / 'data_mods' / 'omnimix_33' / 'sound' / '32083' / '32083.1').write_bytes(b'x')
        (c / 'data' / 'movie').mkdir()
        (c / 'data' / 'movie' / '99999.ifs').write_bytes(b'x')              # not a sound folder: not searched
        found = B.find_sources(c)
        self.assertEqual(sorted(found), [17000, 18000, 32083])
        self.assertIn('omnimix_32', str(found[18000]))
        used = set()
        self.assertEqual([B.slug(t, used) for t in ('Kailua (HCN Ver.)', 'kailua hcn ver', '!!!')],
                         ['kailua_hcn_ver', 'kailua_hcn_ver_2', 'song'])

    def test_newest_first(self):
        O = B
        release = ['empress', 'dj_troopers', '1st_style', 'custom']
        order = ['sirius', 'mine', 'sparkle_shower', 'empress', '1st_style', 'dj_troopers', 'custom', 'Lincle']
        self.assertEqual(O.newest_first(order, release, O.style_versions(self.root, order)),
                         ['sparkle_shower', 'mine', 'Lincle', 'sirius', 'empress', 'dj_troopers', '1st_style', 'custom'])
        # styles after the built-in names: a folder's own version line, or an iidx_<n> folder
        (self.root / 'next_one').mkdir()
        (self.root / 'next_one' / 'style.txt').write_text('name Next\nversion 35\n')
        order = ['zinrai', 'mine', 'iidx_36', 'sirius', 'next_one', 'empress', 'custom']
        self.assertEqual(O.newest_first(order, release, O.style_versions(self.root, order)),
                         ['iidx_36', 'mine', 'next_one', 'zinrai', 'sirius', 'empress', 'custom'])

    def test_install_lists_songs_and_styles(self):
        bundle = self.bundle(('id',)); base = self.root / 'MEGAMIX'
        M.build(self.root / 'id.iso', base, bundle, progress=lambda _: None)
        out = self.root / 'batch'
        for style, folder in (('pinky_crush', 'mesmerizer'), ('sirius', 'elisha'), ('resort_anthem', 'kailua')):
            d = out / 'songs' / style / folder; d.mkdir(parents=True)
            (d / 'song.txt').write_text('name X\n')
            (out / 'songs' / style / 'style.txt').write_text('name %s\n' % style)
        (base / 'songs' / 'styles.txt').write_text('sirius\n' + (base / 'songs' / 'styles.txt').read_text())
        (base / 'songs' / 'sirius').mkdir(exist_ok=True)
        done = [{'id': 1, 'style': 'pinky_crush', 'folder': 'mesmerizer'}, {'id': 2, 'style': 'sirius', 'folder': 'elisha'},
                {'id': 3, 'style': 'resort_anthem', 'folder': 'kailua'}]
        B.install(base, out, done)
        styles = (base / 'songs' / 'styles.txt').read_text().split()
        self.assertEqual(styles[:3], ['pinky_crush', 'resort_anthem', 'sirius'])    # arcade styles newest first
        self.assertIn('elisha', (base / 'songs' / 'sirius' / 'index.txt').read_text().split())
        self.assertTrue((base / 'songs' / 'pinky_crush' / 'mesmerizer' / 'song.txt').is_file())
        self.assertEqual(M.verify(base), [])
        (base / 'songs' / 'styles.txt').write_text('sirius\nresort_anthem\npinky_crush\n' + ''.join(
            l + '\n' for l in styles[3:]))
        B.install(base, out, done)                                                    # puts them back in order
        self.assertEqual((base / 'songs' / 'styles.txt').read_text().split(), styles)
        self.assertEqual(M.verify(base), [])
        B.install(base, out, done)                                                    # again: nothing doubled
        self.assertEqual((base / 'songs' / 'sirius' / 'index.txt').read_text().split().count('elisha'), 1)
        anthem = base / 'songs/resort_anthem/style.txt'
        self.assertIn('version 18', anthem.read_text().splitlines())
        state = base / '.megamix/installed.json'; installed = json.loads(state.read_text())   # a style the release owns
        installed['packages']['id']['files']['songs/resort_anthem/style.txt'] = {}
        state.write_text(json.dumps(installed))
        B.install(base, out, done)                                                    # stays as the release made it
        self.assertEqual(anthem.read_text(), 'name resort_anthem\n')
        # a later run copies only what it converted (and what MEGAMIX lacks)
        kept = (out / 'songs/pinky_crush/mesmerizer/song.txt').read_text() + 'F 58 4 /movies/26he.mpg\n'   # with a movie
        for song, text in (('pinky_crush/mesmerizer', kept), ('sirius/elisha', 'installed\n')):
            (base / 'songs' / song / 'song.txt').write_text(text)
        shutil.rmtree(base / 'songs/resort_anthem/kailua')
        B.install(base, out, done, fresh={2})
        self.assertEqual((base / 'songs/pinky_crush/mesmerizer/song.txt').read_text(), kept)
        self.assertEqual((base / 'songs/sirius/elisha/song.txt').read_text(), 'name X\n')
        self.assertTrue((base / 'songs/resort_anthem/kailua/song.txt').is_file())


if __name__ == '__main__':
    unittest.main()


def test_over_budget(tmp_path):
    import json
    import arcade_batch as B
    c = tmp_path / 'convert.json'
    c.write_text(json.dumps({'banks': {'SP': {'bytes': 15999000}, 'DP': {'bytes': 9000000}}}))
    assert B.over_budget(c, 15000000)
    assert not B.over_budget(c, 16000000)
    assert not B.over_budget(c, 0) and not B.over_budget(c, None)
    assert not B.over_budget(tmp_path / 'missing.json', 15000000)
    c.write_text(json.dumps({'bank_budget': 15000000, 'banks': {'SP': {'bytes': 15999000}}}))
    assert not B.over_budget(c, 15000000)          # converted with this budget already: not again


def test_a_busy_song_is_streamed_before_its_native_banks_are_made(tmp_path, monkeypatch):
    import arcade_convert as C
    job = {'id': 1, 'title': 'T', 'style': 's', 'folder': 'f', 'source_print': 'p', 'empress_audio': True, 'source': 'x',
           'work': str(tmp_path / 'work'), 'dest': str(tmp_path / 'dest'), 'busy_seconds': 5, 'rush_seconds': 0}
    calls = []

    def convert(args, too_busy=None):
        calls.append(('--native' in args, bool(too_busy)))
        (tmp_path / 'work').mkdir(exist_ok=True)
        if too_busy and too_busy({'SPA': 9}, {'SPA': 0}):
            raise C.TooBusy({'SPA': 9}, {'SPA': 0})
        if '--native' not in args:
            raise ValueError('no room')
        (tmp_path / 'work' / 'convert.json').write_text('{"layout": "native"}')
        raise SystemExit                                    # the song's folder is another test's
    monkeypatch.setattr(C, 'main', convert)
    with pytest.raises(SystemExit):
        B.convert_song(job)
    assert calls == [(True, True), (False, False), (True, False)]       # the streamed layout failed: native after all
    calls.clear()
    with pytest.raises(SystemExit):
        shutil.rmtree(tmp_path / 'work')
        B.convert_song(dict(job, busy_seconds=20))
    assert calls == [(True, True)]


def test_legacy_for_load(tmp_path):
    import json
    import arcade_batch as B
    made = tmp_path / 'convert.json'
    made.write_text(json.dumps({'layout': 'native', 'busy': {'level': 11, 'seconds': {'SPA': 30.8, 'SPN': 2.0},
                                                             'rush_level': 70, 'rush': {'SPA': 0.0, 'SPN': 4.0}}}))
    job = {'source': 'unused', 'busy_voices': 11, 'busy_seconds': 15, 'rush_starts': 70, 'rush_seconds': 0}
    assert B.legacy_for_load(job, made) == (True, {'SPA': 30.8, 'SPN': 2.0}, {'SPA': 0.0, 'SPN': 4.0})
    assert B.legacy_for_load(dict(job, busy_seconds=40), made)[0] is False
    assert B.legacy_for_load(dict(job, busy_seconds=0), made)[0] is False            # 0: never
    assert B.legacy_for_load(dict(job, busy_seconds=40, rush_seconds=3), made)[0] is True   # starts too fast
    assert B.legacy_for_load(dict(job, busy_seconds=40, rush_seconds=5), made)[0] is False


def test_json_survives_a_stop(tmp_path):
    import arcade_batch as B
    p = tmp_path / 'convert.json'
    B.write_json(p, {'a': 1})
    assert B.read_json(p) == {'a': 1} and not (tmp_path / 'convert.json.tmp').exists()
    p.write_text('{"a": ')                         # what a stop mid-write used to leave
    assert B.read_json(p) is None
    assert B.read_json(tmp_path / 'missing.json') is None


def test_keep_movie_survives_reinstall(tmp_path):
    old, new = tmp_path / 'songs' / 'x', tmp_path / 'out' / 'x'
    old.mkdir(parents=True)
    new.mkdir(parents=True)
    (old / 'song.txt').write_text('name x\nF 58 4 movie.mpg\n', encoding='utf-8')
    (old / 'movie.mpg').write_bytes(b'mpeg')
    (old / 'movie.layers').write_text('revision 2\nValueError: x\n')
    (new / 'song.txt').write_text('name x\nF c8 4 spa.bin\n', encoding='utf-8')
    restore = B.keep_movie(old)
    shutil.rmtree(old)
    shutil.copytree(new, old)
    restore(old)
    assert (old / 'song.txt').read_text(encoding='utf-8').splitlines() == ['name x', 'F c8 4 spa.bin', 'F 58 4 movie.mpg']
    assert (old / 'movie.mpg').read_bytes() == b'mpeg'
    assert (old / 'movie.layers').read_text() == 'revision 2\nValueError: x\n'


def test_same_song_ignores_the_movie_line(tmp_path):
    a, b = tmp_path / 'a', tmp_path / 'b'
    a.mkdir()
    b.mkdir()
    (a / 'song.txt').write_text('name x\nF e8 2 pack.bin#78+100\n', encoding='utf-8')
    assert not B.same_song(a, b)                                        # not installed
    (b / 'song.txt').write_text('name x\nF e8 2 pack.bin#78+100\nF 58 4 /movies/26he.mpg\n', encoding='utf-8')
    assert B.same_song(a, b)
    (a / 'song.txt').write_text('name x\nF e8 2 pack.bin#78+90\n', encoding='utf-8')   # converted again since
    assert not B.same_song(a, b)


def test_placeholder_folders(tmp_path):
    song = tmp_path / '33130'
    song.mkdir()
    for name in ('33130.1', '33130.s3p', '33130_pre.2dx'):
        (song / name).write_bytes(b'\x72\xf1' * 221)
    (song / '._33130.1').write_bytes(b'mac')
    assert B.placeholder(song)
    (song / '33130.1').write_bytes(b'\0' * 96)
    assert not B.placeholder(song)
    assert not B.placeholder(tmp_path / 'missing.ifs')


def test_mobile_copies(tmp_path):
    def song(sid, chart):
        d = tmp_path / str(sid)
        d.mkdir()
        one = bytearray(96) + chart
        one[0:8] = struct.pack('<II', 96, len(chart))
        (d / ('%d.1' % sid)).write_bytes(bytes(one))
        return d
    sources = {28085: song(28085, b'A' * 16), 28585: song(28585, b'A' * 16), 28600: song(28600, b'B' * 16),
               28100: song(28100, b'C' * 16)}
    songs = [{'id': 28085, 'title': 'OTOKOZAKA'}, {'id': 28585, 'title': 'OTOKOZAKA (UM)'},
             {'id': 28100, 'title': 'Fire Beat'}, {'id': 28600, 'title': 'Fire Beat (UM)'}]
    assert B.mobile_copies(songs, sources) == {28585: 28085}                         # Fire Beat's charts differ


def test_largest_bank(tmp_path):
    import json
    import arcade_batch as B
    c = tmp_path / 'convert.json'
    assert B.largest_bank(c) == 0
    c.write_text(json.dumps({'banks': {'H': {'bytes': 15400000}, 'A': {'bytes': 9000000}, 'x': 3}}))
    assert B.largest_bank(c) == 15400000


def test_drop_too_big(tmp_path):
    import arcade_batch as B
    songs = tmp_path / 'songs'
    (songs / 'sparkle_shower' / 'shooting_star').mkdir(parents=True)
    (songs / 'sparkle_shower' / 'shooting_star' / 'song.txt').write_text('name x\narcade 33078\n')
    (songs / 'sparkle_shower' / 'index.txt').write_text('shooting_star\n')
    B.drop_duplicates(songs, [], {33078: 'is too big for the PS2'})
    assert not (songs / 'sparkle_shower' / 'shooting_star').exists()
    assert (songs / 'sparkle_shower' / 'index.txt').read_text() == ''


def test_old_split(tmp_path):
    import json
    import arcade_batch as B
    c = tmp_path / 'convert.json'
    import arcade_convert as C
    for made, old in (({'layout': 'split'}, True), ({'layout': 'split', 'streamed_revision': 2}, True),      # 2: before the arcade's volume
                      ({'layout': 'split', 'streamed_revision': C.STREAMED_REVISION}, False), ({'layout': 'native'}, False)):
        c.write_text(json.dumps(made))
        assert B.old_split(c) is old and B.old_split(tmp_path / 'missing.json', made) is old
    assert not B.old_split(tmp_path / 'missing.json', {})                       # a new song


def test_old_groups(tmp_path):
    import json
    import arcade_batch as B
    c = tmp_path / 'convert.json'
    for charts in ({'SPH': {}, 'SPL': {}}, {'SPN': {}, 'SPB': {}}):
        c.write_text(json.dumps({'charts': charts}))
        assert B.old_groups(c)
        c.write_text(json.dumps({'charts': charts, 'groups_rev': 2}))
        assert not B.old_groups(c)
    c.write_text(json.dumps({'charts': {'SPH': {}, 'DPA': {}}}))
    assert not B.old_groups(c)


def test_a_song_without_one_of_its_title_pictures_is_made_again(tmp_path):
    for name in ('wheel', 'genre', 'artist'):
        (tmp_path / (name + '.spr')).write_bytes(b'x')
    assert B.untitled(tmp_path)
    (tmp_path / 'title.spr').write_bytes(b'x')
    assert not B.untitled(tmp_path)


def test_legendaria_missing(tmp_path):
    import json
    import arcade_batch as B
    c, t = tmp_path / 'convert.json', tmp_path / 'song.txt'
    c.write_text(json.dumps({'charts': {'SPH': {}, 'SPL': {}}}))
    t.write_text('F c0 4 pack.bin#0+10\n')
    assert B.legendaria_missing(c, t)
    t.write_text('F c0 4 pack.bin#0+10\nF e0 4 pack.bin#1+10\n')
    assert not B.legendaria_missing(c, t)
    c.write_text(json.dumps({'charts': {'SPH': {}}}))
    t.write_text('F c0 4 pack.bin#0+10\n')
    assert not B.legendaria_missing(c, t)



def test_legendaria_missing_from_the_report_row(tmp_path):
    import arcade_batch as B
    t = tmp_path / 'song.txt'
    t.write_text('F c8 4 pack.bin#8+10\n')
    row = {'charts': ['SPA'], 'busy': {'SPA': 1.0, 'SPL': 1.0}}
    assert B.legendaria_missing(tmp_path / 'convert.json', t, row)
    assert not B.legendaria_missing(tmp_path / 'convert.json', t, {'busy': {'SPA': 1.0}})
    assert not B.legendaria_missing(tmp_path / 'convert.json', t)

def test_move_in_retries(tmp_path, monkeypatch):
    import os
    import time
    import arcade_batch as B
    src, dst = tmp_path / 'new', tmp_path / 'song'
    src.mkdir(); (src / 'a').write_text('new')
    dst.mkdir(); (dst / 'a').write_text('old')
    real, calls = os.replace, []

    def flaky(a, b):
        calls.append(1)
        if len(calls) < 3:
            raise PermissionError(5, 'Access is denied')
        real(a, b)
    monkeypatch.setattr(B.os, 'replace', flaky)
    monkeypatch.setattr(time, 'sleep', lambda s: None)
    B.move_in(src, dst)
    assert (dst / 'a').read_text() == 'new' and not src.exists() and len(calls) == 3


def test_folder_names_ignore_this_runs_own_installed_copies(tmp_path):
    megamix, out = tmp_path / 'm', tmp_path / 'o'
    style = B.style_of(33)[0]
    def song(sid, title):
        return {'id': sid, 'version': 33, 'ascii': title}
    def installed(folder, sid):
        d = megamix / 'songs' / style / folder
        d.mkdir(parents=True)
        (d / 'song.txt').write_text('arcade %d\n' % sid if sid else 'title other\n')
    installed('song_a', 33001)                       # installed by a run whose report is gone
    installed('song_b_2', 33002)                     # an earlier run's needless suffix
    installed('song_c', 0)                           # someone else's folder: still taken
    conv = out / 'songs' / style / 'song_b_2'
    conv.mkdir(parents=True)
    (conv / 'song.txt').write_text('x')
    songs = [song(33001, 'Song A'), song(33002, 'Song B'), song(33003, 'Song C')]
    previous = {33002: {'id': 33002, 'style': style, 'folder': 'song_b_2'}}
    B.name_folders(songs, previous, megamix, out)
    assert [s['folder'] for s in songs] == ['song_a', 'song_b', 'song_c_2']
    assert previous[33002]['folder'] == 'song_b'
    assert (out / 'songs' / style / 'song_b' / 'song.txt').read_text() == 'x' and not conv.exists()
    B.name_folders(songs, previous, megamix, out)    # a rerun names alike
    assert [s['folder'] for s in songs] == ['song_a', 'song_b', 'song_c_2']


def test_folder_renames_survive_a_swap(tmp_path):
    megamix, out = tmp_path / 'm', tmp_path / 'o'
    style = B.style_of(33)[0]
    for folder, text in (('same', 'first'), ('same_2', 'second')):
        (out / 'songs' / style / folder).mkdir(parents=True)
        (out / 'songs' / style / folder / 'song.txt').write_text(text)
    songs = [{'id': 1, 'version': 33, 'ascii': 'Same'}, {'id': 2, 'version': 33, 'ascii': 'Same'}]
    previous = {1: {'id': 1, 'style': style, 'folder': 'same_2'}, 2: {'id': 2, 'style': style, 'folder': 'same'}}
    B.name_folders(songs, previous, megamix, out)
    assert (out / 'songs' / style / 'same' / 'song.txt').read_text() == 'second'
    assert (out / 'songs' / style / 'same_2' / 'song.txt').read_text() == 'first'


def test_layered_movies_drawn_again_after_a_better_revision(tmp_path):
    import arcade_movie as V
    f = tmp_path / V.LAYERS
    assert V.layers_due(f)                                                     # drawn before movies recorded it
    f.write_text('revision %d\n' % V.LAYER_REVISION)
    assert not V.layers_due(f)
    f.write_text('revision %d\nException: x\n' % V.LAYER_REVISION)
    assert not V.layers_due(f)
    f.write_text('revision %d\n' % (V.DRAWN_REVISION - 1))
    assert V.layers_due(f)
    f.write_text('revision %d\n' % V.DRAWN_REVISION)                         # drew: kept when only failures were fixed
    assert not V.layers_due(f)
    assert V.layers_due(f, V.OLDER_REVISION)                                   # clips of the Resort Anthem arcade: again
    f.write_text('revision %d\nIndexError: list index out of range\n' % (V.LAYER_REVISION - 1))
    assert V.layers_due(f)                                                     # failed with an older renderer


def test_same_song_ignores_shared_holds(tmp_path):
    a, b = tmp_path / 'a', tmp_path / 'b'
    a.mkdir(), b.mkdir()
    (a / 'song.txt').write_text('name x\nS 6d 0 holds/cn_white_start.spr\n')
    (b / 'song.txt').write_text('name x\nS 6d 0 /holds/cn_white_start.spr\nF 58 4 movie.mpg\n')   # after megamix.py
    assert B.same_song(a, b)
    (b / 'song.txt').write_text('name y\nS 6d 0 /holds/cn_white_start.spr\n')
    assert not B.same_song(a, b)


LIST = Path(__file__).with_name('song-list.txt')


def test_song_list(tmp_path):
    f = tmp_path / 'list.txt'
    f.write_text('\ufeff# a note\n\n17000\n 18001  # another\n#19000\n', encoding='utf-8')
    assert B.song_list(f) == {17000: None, 18001: None}
    for text in ('17000\nElisha\n', '# nothing\n'):
        f.write_text(text, encoding='utf-8')
        with unittest.TestCase().assertRaises(SystemExit):
            B.song_list(f)


def test_the_released_list_has_each_games_new_songs_and_no_names():
    ids = B.song_list(LIST)
    assert [sum(n // 1000 == v for n in ids) for v in (17, 18, 19)] == [66, 73, 74] and len(ids) == 213
    lines = LIST.read_text(encoding='utf-8').splitlines()
    assert all(l.lstrip('#').isdecimal() for l in lines if l.lstrip('#')[:1].isdecimal())


@pytest.mark.parametrize('name, version, homes, header, courses, prizes', [('sirius-ps2.txt', 17, 13, 'courses.h', 144, 0), ('resort-ps2.txt', 18, 13, 'courses_resort.h', 149, 0),
                                                                           ('lincle-ps2.txt', 19, 0, 'courses_lincle.h', 159, 5)])
def test_a_home_games_list_has_every_course_song_and_its_own_as_in_the_other_list(name, version, homes, header, courses, prizes):
    ids = B.song_list(LIST.with_name(name))
    home = {n for n, moved in ids.items() if moved}
    assert len(home) == homes and {ids[n] for n in home} <= {version} and min(home, default=99999) >= (version + 1) * 1000
    ids = set(ids) - home
    own = {n for n in ids if n // 1000 == version}
    assert own == {n for n in B.song_list(LIST) if n // 1000 == version}
    text = (LIST.parents[1] / 'offdisc/launcher' / header).read_text(encoding='utf-8')
    course = {int(n) for n in re.findall(r'arcade:(\d+)"', text)}
    assert len(course) == courses and course <= ids and len(ids - own - course) == prizes


def test_older_songs_share_one_folder(monkeypatch):
    monkeypatch.setattr(B, 'STYLES', dict(B.BUILT_IN_STYLES))
    songs = [{'id': 1000, 'version': 0}, {'id': 16001, 'version': 16}, {'id': 17000, 'version': 17}]
    assert [s['id'] for s in B.older_songs(songs[2:])] == [] and list(B.STYLES)[0] == B.FIRST_STYLE
    assert [s['id'] for s in B.older_songs(songs)] == [1000, 16001]
    assert [B.style_of(s['version'])[0] for s in songs] == ['old_version', 'old_version', 'sirius']
    assert list(B.STYLES)[:2] == [16, 17]


def test_older_songs_can_have_their_styles_folders(monkeypatch):
    import folder_presentation
    import title_colours
    monkeypatch.setattr(B, 'STYLES', dict(B.BUILT_IN_STYLES))
    songs = [{'id': n, 'version': v} for n, v in ((17000, 17), (1000, 0), (16001, 16), (11015, 11))]
    assert B.older_songs(songs, True) == songs[1:]
    assert [B.style_of(s['version'])[0] for s in songs] == ['sirius', 'ac_1st_style', 'ac_empress', 'ac_red']
    assert list(B.STYLES)[:18] == list(range(18)) and set(songs[1]) == {'id', 'version', 'listed_as'}
    folders = {B.OLDER[1][0], *(s for s, _, _ in B.OLDER_STYLES.values())}
    assert folders == {*B.OLDER_VOICES, 'ac_sirius'} == title_colours.LEFT_GREY and len(folders) == 19
    assert set(folder_presentation.VOICES.values()) | {17, 18} == set(B.OLDER_VOICES.values())


def test_a_later_home_game_has_a_folder_for_siriuss_songs_too(monkeypatch):
    monkeypatch.setattr(B, 'STYLES', dict(B.BUILT_IN_STYLES))
    songs = [{'id': n, 'version': n // 1000} for n in (18000, 17001, 16001)]
    assert B.older_songs(songs, True, 18) == songs[1:]
    assert [B.style_of(s['version'])[0] for s in songs] == ['resort_anthem', 'ac_sirius', 'ac_empress']


def test_another_folder_is_no_reason_to_convert_a_song_again(tmp_path, monkeypatch):
    monkeypatch.setattr(B, 'song_volume', lambda e: 1)
    monkeypatch.setattr(B, 'song_variants', lambda e: '')
    song = lambda: {'id': 11040, 'version': 11, 'texts': {}, 'levels': {}, 'entry': ''}
    one, apart = song(), song()
    B.older_songs([one])
    B.older_songs([apart], True)
    assert one['version'] != apart['version'] and B.source_print(one, tmp_path) == B.source_print(apart, tmp_path)


def test_an_installed_song_moves_to_its_new_folder_with_its_movie(tmp_path):
    old = tmp_path / 'old_version' / 'aa'
    old.mkdir(parents=True)
    (old / 'song.txt').write_text('arcade 11040\n')
    (old / 'movie.mpg').write_bytes(b'm')
    (old.parent / 'index.txt').write_text('aa\n')
    (old.parent / 'style.txt').write_text('version 16\n')
    assert B.installed_ids(tmp_path) == {11040}
    B.drop_duplicates(tmp_path, [{'id': 11040, 'style': 'ac_red', 'folder': 'aa'}])
    assert (tmp_path / 'ac_red/aa/movie.mpg').is_file() and not old.exists()
    assert B.without_empty(tmp_path, ['sirius', 'ac_red', 'old_version']) == ['sirius', 'ac_red']
    assert not old.parent.exists()


def test_the_dual_layer_list_is_the_rest_of_party_mode():
    more, ids = (set(B.song_list(LIST.with_name(n))) for n in ('sirius-ps2-dl.txt', 'sirius-ps2.txt'))
    table = (LIST.parent.parent / 'offdisc/launcher/courses.h').read_text().split('party_songs[PARTY_EVENTS]', 1)[1].split('};')[0]
    party = {int(n) for n in re.findall(r'(\d+), \d+, \d+, \d+', table)} - {0}
    assert not more & ids and party <= more | ids and more <= party


def test_resort_anthems_dual_layer_list_adds_songs_of_its_arcade_and_older_ones():
    more, ids = (set(B.song_list(LIST.with_name(n))) for n in ('resort-ps2-dl.txt', 'resort-ps2.txt'))
    assert len(more) == 66 and not more & ids and {n // 1000 for n in more} == set(range(2, 18))


def test_a_listed_song_can_go_into_another_versions_folder(tmp_path, monkeypatch):
    monkeypatch.setattr(B, 'find_sources', lambda root: {n: tmp_path for n in (17000, 31249)})
    monkeypatch.setattr(B, 'placeholder', lambda source: False)
    monkeypatch.setattr(B, 'song_info', lambda db, sid: {'id': sid, 'version': sid // 1000})
    monkeypatch.setattr(B, 'mobile_copies', lambda songs, sources: set())
    monkeypatch.setattr('arcade_songdb.load', lambda path: {})
    seen = []
    monkeypatch.setattr(B, 'older_songs', lambda songs, apart, first: seen.extend(s['version'] for s in songs) or songs.clear())
    (tmp_path / 'list.txt').write_text('17000\n31249 > 17\n')
    with pytest.raises(SystemExit):
        B.main([str(tmp_path), str(tmp_path / 'mm'), '--db', str(tmp_path / 'db.json'), '--song-list', str(tmp_path / 'list.txt')])
    assert seen == [17, 17]
    (tmp_path / 'list.txt').write_text('31249 > x\n')
    with pytest.raises(SystemExit):
        B.song_list(tmp_path / 'list.txt')


def test_only_listed_songs_are_imported(tmp_path, monkeypatch):
    here = {n: tmp_path for n in (4000, 17000, 17100, 18000, 20000)}
    monkeypatch.setattr(B, 'find_sources', lambda root: here)
    monkeypatch.setattr(B, 'placeholder', lambda source: False)
    monkeypatch.setattr(B, 'song_info', lambda db, sid: {'id': sid, 'version': sid // 1000})
    monkeypatch.setattr('arcade_songdb.load', lambda path: {})
    class Chosen(Exception):
        pass
    def stop(songs, sources):
        raise Chosen([s['id'] for s in songs])
    monkeypatch.setattr(B, 'mobile_copies', stop)
    listed = tmp_path / 'list.txt'
    listed.write_text('17000\n18000\n19000\n')
    older = tmp_path / 'older.txt'
    older.write_text('4000\n17000 > 17  # as it is\n')
    for more, ids in (([], [17000, 17100, 18000, 20000]), (['--song-list', str(listed)], [17000, 18000]),
                      (['--song-list', str(older)], [4000, 17000]), (['--song-list', str(listed), '--ids', '18000,20000'], [18000])):
        try:
            B.main([str(tmp_path), str(tmp_path / 'mm'), '--db', str(tmp_path / 'db.json')] + more)
        except Chosen as e:
            assert e.args[0] == ids
        else:
            raise AssertionError('nothing chosen')


def test_lowered_music_is_found_in_another_styles_folder(tmp_path):
    """From the one-layer DVD's folders to the dual-layer one's: moved as they were, 96 songs kept their music at 32 kHz."""
    import stream_rate as R
    for folder, sid, rate in (('old_version/aa', 11040, R.RATE), ('sirius/bb', 17000, 44100)):
        song = tmp_path / 'songs' / folder
        song.mkdir(parents=True)
        (song / 'song.txt').write_text('arcade %d\n' % sid)
        head = bytearray(R.HEADER)
        struct.pack_into('<I', head, 0, R.S.STREAM_MAGIC)
        struct.pack_into('<I', head, R.RATE_AT, rate)
        head[R.EVEN_AT:R.EVEN_AT + len(R.EVEN)] = R.EVEN
        (song / 'stream0.bin').write_bytes(head)
    assert B.lowered_songs(tmp_path, True) == {11040} and B.lowered_songs(tmp_path, False) == set()
