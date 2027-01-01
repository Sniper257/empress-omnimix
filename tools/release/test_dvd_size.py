import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import arcade_movie as V
import builder_core as B
import dvd_size as D
import megamix as M

A, KEPT, SHARED, GAME, SHOWN = 'a/00/01', 'a/00/02', 'a/00/03', 'a/00/04', 'a/00/05'


class DvdSize(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        songs = {'empress/id_1': 'E 1 1 9 a/00/01\nE 2 1 9 a/00/03\nE 3 1 9 a/00/05\n', 'red/id_2': 'E 4 1 9 a/00/01\nE 9 1 9 a/00/04\n',
                 'old_version/one': 'F c0 4 /a/00/03\nF 58 4 movie.mpg\n', 'sirius/two': 'F 58 4 /movies/05da.mpg\n'}
        for name, text in songs.items():
            self.put('songs/%s/song.txt' % name, text.encode())
        self.put('songs/old_version/index.txt', b'one\n')
        for name in (A, KEPT, SHARED, GAME, SHOWN):
            self.put(name, b'x' * 5000)
        self.put('EMPRESS/base.txt', b'E 9 1 9 a/00/04\n')
        self.put('launcher/preview/movie.txt', b'a/00/05\n')
        self.put('EMPRESS/ROMRS.DAT', b'x' * 5000)
        files = {n: dict(bytes=5000, sha256=M.hash_file(self.root / n)) for n in (A, KEPT, SHARED, GAME, SHOWN)}
        files.update({'songs/%s/song.txt' % n: dict(bytes=1, sha256=M.hash_file(self.root / 'songs' / n / 'song.txt')) for n in ('empress/id_1', 'red/id_2')})
        files['EMPRESS/ROMRS.DAT'] = files[GAME]
        self.files = files
        self.state = {'packages': {'id': {'files': files, 'songs': [dict(style='empress', dir='id_1'), dict(style='red', dir='id_2')]}}}
        self.put('.megamix/installed.json', json.dumps(self.state).encode())

    def put(self, name, data):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)

    def drop(self):
        with mock.patch.object(M, 'reindex') as reindex:
            return D.drop(self.root, lambda *a: None), reindex.called

    def test_only_what_no_one_else_needs_goes(self):
        self.assertEqual(D.hidden(self.root, self.state), frozenset())
        self.assertEqual(self.drop(), (5000 + 5000 + 48 + 32, True))
        there = {n for n in self.files if (self.root / n).is_file()}
        self.assertEqual(there, {KEPT, SHARED, GAME, SHOWN})
        self.assertFalse((self.root / 'songs/red/id_2').exists())
        self.assertEqual(D.hidden(self.root, self.state), {('empress', 'id_1'), ('red', 'id_2')})
        self.assertEqual(M.check_files(self.root, self.files), [])
        (self.root / KEPT).unlink()
        self.assertEqual(len(M.check_files(self.root, self.files)), 1)          # only the listed ones may be missing
        self.assertEqual(self.drop(), (0, False))

    def test_a_folder_made_before_loses_what_is_there_twice(self):
        D.save(self.root, dict(dropped=[A]))
        for name in ('empress/id_1', 'red/id_2'):
            (self.root / 'songs' / name / 'song.txt').unlink()
        self.assertEqual(self.drop()[0], 10000)
        self.assertEqual(D.dropped(self.root), {A, 'EMPRESS/ROMRS.DAT'})
        self.assertTrue((self.root / GAME).is_file() and (self.root / 'EMPRESS/base.txt').is_file())

    def test_a_dual_layer_dvd_and_back(self):
        self.drop()
        self.assertEqual(D.limit(self.root), D.LIMIT)
        for limit, movies in ((None, {'x': 1}), (D.DUAL_LAYER, {}), (D.LIMIT, {'x': 1})):    # with more room the movies are made better
            D.save(self.root, dict(D.load(self.root), movies={'x': 1}))
            D.drop(self.root, lambda *a: None, limit)
            self.assertEqual((D.limit(self.root), D.load(self.root)['movies']), (limit or D.LIMIT, movies))
        self.assertIn('4.7', B.dvd_state(self.root)[1]['limit'])

    def test_a_stopped_run_goes_on(self):
        with mock.patch.object(Path, 'unlink', side_effect=OSError), self.assertRaises(OSError):
            self.drop()
        self.drop()
        self.assertFalse((self.root / A).exists())
        self.assertEqual(M.check_files(self.root, self.files), [])

    def test_only_a_sirius_folder(self):
        (self.root / 'songs/old_version/index.txt').unlink()
        self.assertEqual(self.drop(), (0, False))
        self.assertFalse(D.enabled(self.root))
        self.assertTrue((self.root / A).is_file())
        self.assertIsNone(B.dvd_state(self.root))

    def test_whole_sectors(self):
        self.assertEqual(D.size(self.root / 'a'), 5 * 3 * D.SECTOR)
        self.assertEqual(D.size(self.root / 'a', [self.root / A]), 4 * 3 * D.SECTOR)

    def test_movies_share_the_room_by_what_they_need(self):
        samples, seconds = {'busy': [4e8, 2e8, 1e8, 5e7], 'calm': [1e8, 5e7, 2.5e7, 1.25e7]}, {'busy': 100, 'calm': 100}
        rates = D.share(samples, seconds, 2.5e8 / 8, 9e9)
        self.assertAlmostEqual(sum(rates.values()) * 100, 2.5e8, delta=2.5e5)
        self.assertAlmostEqual(rates['busy'] / rates['calm'], 4, places=3)
        self.assertEqual(D.share(samples, seconds, 1e9, 3e6), {'busy': 3e6, 'calm': 1e6})         # all the room there is
        with self.assertRaises(ValueError):
            D.share(samples, seconds, 1e6, 9e9)
        self.assertEqual(D.share(samples, seconds, 1e9, 9e9, least=5), {'busy': 2e6, 'calm': 5e5})  # no better than the ones that are made
        self.assertAlmostEqual(D.quantiser(samples['busy'], 2e8), 5, places=4)

    def test_movies_are_made_again_only_when_the_room_changes(self):
        self.drop()
        source = self.root / 'src.mp4'
        source.write_bytes(b'1')
        jobs = [dict(kind='own', src=source, dst=self.root / 'songs/old_version/one/movie.mpg', seconds=None, users=[]),
                dict(kind='shared', src=source, dst=self.root / 'movies/05da.mpg', seconds=60, users=[])]

        class Pool:
            def __init__(self, n): pass
            def __enter__(self): return self
            def __exit__(self, *a): pass
            map = staticmethod(map)
        with mock.patch.object(V, 'ProcessPoolExecutor', Pool), mock.patch.object(V, 'sample', return_value=[100, [4e8, 2e8, 1e8, 5e7]]) as sample:
            self.assertEqual(V.fit(self.root, jobs, 1), {j['dst'] for j in jobs})
            self.assertEqual(jobs[0]['rate'], V.RATE)
            for job in jobs:
                self.put(job['dst'].relative_to(self.root).as_posix(), b'm' * 100)
            record = D.load(self.root)
            record['movies'] = {j['dst'].relative_to(self.root).as_posix(): j['rate'] for j in jobs}
            D.save(self.root, record)
            self.assertEqual(V.fit(self.root, jobs, 1), set())
            self.assertEqual(sample.call_count, 2)
            third = dict(kind='shared', src=source, dst=self.root / 'movies/new.mpg', seconds=60, users=[])
            names = {j['dst'].relative_to(self.root).as_posix() for j in jobs}
            with mock.patch.object(D, 'limit', return_value=D.DUAL_LAYER):
                self.assertEqual(V.fit(self.root, jobs + [third], 1), {third['dst']})      # the other DVD's longer list: only the new one
                self.assertEqual(third['rate'], V.RATE)
            self.assertEqual(V.fit(self.root, jobs[:1], 1), set())                         # a shorter list: nothing, and the other is not forgotten
            self.assertEqual(set(D.load(self.root)['movies']), names)
            self.assertEqual(V.fit(self.root, jobs, 1), set())
            self.assertEqual(sample.call_count, 3)
            with mock.patch.object(D, 'limit', return_value=D.CACHE + 30_000_000):
                self.assertEqual(V.fit(self.root, jobs, 1), set())                 # they fit as they are
                others = D.size(self.root, [j['dst'] for j in jobs]) + D.CACHE - D.size(self.root / 'cache')
                self.put('songs/old_version/one/movie.mpg', b'm' * (D.limit(self.root) - others - 1_000))
                self.assertEqual(V.fit(self.root, jobs, 1), set())                 # .. to the last of the room
                self.put('songs/old_version/one/movie.mpg', b'm' * 40_000_000)
                self.assertEqual(V.fit(self.root, jobs, 1), {j['dst'] for j in jobs})
                self.assertLess(jobs[0]['rate'], V.RATE)
            (self.root / 'songs/old_version/one/movie.mpg').write_bytes(b'm')
            D.save(self.root, dict(record, plan=1))                                # made when the room was shared in another way
            self.assertEqual(V.fit(self.root, jobs, 1), {j['dst'] for j in jobs})
            self.assertEqual(D.load(self.root)['plan'], D.PLAN)


if __name__ == '__main__':
    unittest.main()
