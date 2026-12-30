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

    def test_the_arcades_fourth_chart_stands_and_the_discs_on_top_of_it_goes(self):
        import tempfile
        from pathlib import Path
        from unittest import mock
        import arcade_songfolder as F
        lines = ['name HIMIKO', 'record record.bin', 'catalog S arcade 16020 2000 a b', 'catalog C arcade 16020 4 1 c', 'catalog C arcade 16020 9 1 d',
                 'catalog C arcade 16020 4 1 c', 'catalog C arcade 16020 9 1 d', 'arcade 16020', 'F e0 4 pack.bin#1+10', 'F e4 4 pack.bin#2+20',
                 'F e8 2 pack.bin#3+30', 'levelled', 'F e0 4 black.bin#0+18290', 'F e4 4 black.bin#9+18714', 'F 100 2 black.bin#19+7237536',
                 'F 104 2 black_music.bin', 'F 58 4 movie.mpg']
        with tempfile.TemporaryDirectory() as t:
            folder = Path(t)
            (folder / 'song.txt').write_text('\n'.join(lines) + '\n', encoding='utf-8')
            (folder / 'record.bin').write_bytes(bytes(0x200))
            (folder / 'pack.bin').write_bytes(bytes(B.SECTOR) + b'S' * 10 + bytes(B.SECTOR - 10) + b'D' * 20)
            for name in (B.PACK, B.MUSIC):
                (folder / name).write_bytes(b'x')
            self.assertEqual(B.fourth(folder), {0xe0: ('pack.bin', 1, 10), 0xe4: ('pack.bin', 2, 20)})
            with mock.patch.object(F, 'ply_counts', side_effect=lambda data: (len(data), 3)):
                self.assertEqual(B.from_discs({16020: folder}, None, levels={16020: {'SPX': 12, 'DPX': 11}}), {16020})
            self.assertEqual((folder / 'song.txt').read_text(encoding='utf-8').splitlines(), lines[:5] + lines[7:12] + lines[16:])
            record = (folder / 'record.bin').read_bytes()
            self.assertEqual((record[0x4e], record[0x53], record[0x110:0x112], record[0x122:0x126]), (12, 11, b'\x0d\0', b'\x14\0\x03\0'))
            self.assertFalse((folder / B.PACK).exists() or (folder / B.MUSIC).exists())
            self.assertEqual(B.from_discs({16020: folder}, None), set())                # nothing from the disc for it

    def test_later_files_change_a_songs(self):
        for name in '17001.ifs', '17001-p0.ifs', '17001_pre.ifs':
            (self.d / name).write_bytes(b'')
        self.assertEqual([f.name for f in C.later_files(self.d / '17001.ifs')], ['17001-p0.ifs'])
        self.assertEqual(C.later_files(self.d), [])


if __name__ == '__main__':
    unittest.main()
