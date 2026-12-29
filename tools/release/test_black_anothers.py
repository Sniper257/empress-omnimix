import hashlib
import json
import tempfile
import unittest
import zipfile
from pathlib import Path

try:
    import numpy  # noqa: F401
    import arcade_convert as C
    import black_anothers as B
except ImportError:
    B = None

HERE = Path(__file__).resolve().parent


@unittest.skipIf(B is None, 'numpy is not installed')
class BlackAnothers(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.d = Path(folder.name)

    def test_an_unlisted_one_gets_its_level(self):
        songs = [{'id': 14012, 'levels': {'SPA': 9, 'SPX': 0}}, {'id': 17016, 'levels': {'SPA': 12, 'SPX': 0}}]
        B.in_arcade(songs)
        self.assertEqual([s['levels']['SPX'] for s in songs], [10, 0])

    def test_every_disc_file_is_one_the_builder_can_make(self):
        recipes = HERE.parents[1] / 'release-inputs' / 'recipes'
        if not recipes.is_dir():
            self.skipTest('no recipes')
        made = {s: json.loads((recipes / f).read_text(encoding='utf-8'))['files'] for s, f in (('id', 'id-console.json'), ('djt', 'djt-append.json'), ('pb', 'pb-append.json'))}
        for number, (source, levels, charts, keys, music) in B.DISC.items():
            self.assertEqual([bool(l) for l in levels], [bool(c) for c in charts], number)
            for name in filter(None, (*charts, keys, music)):
                self.assertIn(made[source][name]['op'], ('copy', 'chart'), number)

    def test_a_disc_is_read_as_the_release_says_and_checked(self):
        (self.d / 'a.iso').write_bytes(b'....sounds..')
        row = lambda data: {'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest()}
        recipe = {'files': {'a/00/01': {'op': 'copy', 'offset': 4}, 'a/00/02': {'op': 'copy', 'offset': 5}},
                  'package': {'files': {'a/00/01': row(b'sounds'), 'a/00/02': row(b'sounds')}}}
        with zipfile.ZipFile(self.d / 'r.mmr', 'w') as z:
            z.writestr('release.json', json.dumps({'discs': [{'source': 'djt', 'recipes': {'append': 'r'}}]}))
            z.writestr('r', json.dumps(recipe))
        disc = B.Disc(self.d / 'a.iso', 'djt', self.d / 'r.mmr')
        self.assertEqual(disc.read('a/00/01'), b'sounds')
        with self.assertRaises(ValueError):
            disc.read('a/00/02')

    def test_later_files_change_a_songs(self):
        for name in '17001.ifs', '17001-p0.ifs', '17001_pre.ifs':
            (self.d / name).write_bytes(b'')
        self.assertEqual([f.name for f in C.later_files(self.d / '17001.ifs')], ['17001-p0.ifs'])
        self.assertEqual(C.later_files(self.d), [])


if __name__ == '__main__':
    unittest.main()
