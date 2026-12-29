import hashlib
import json
import struct
import tempfile
import unittest
import zipfile
from pathlib import Path

try:
    import numpy  # noqa: F401
    import arcade_convert as C
    import arcade_data as A
    import black_anothers as B
    import kiraku
except ImportError:
    B = None

HERE = Path(__file__).resolve().parent


def chart(*events, end=30000):
    return b''.join(struct.pack('<iBbh', *e) for e in (*events, (end, 6, 0, 0), (0x7fffffff, 0, 0, 0)))


@unittest.skipIf(B is None, 'numpy is not installed')
class BlackAnothers(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.d = Path(folder.name)

    def test_sounds_of_the_music_go_onto_free_keys(self):
        given = [(0, 16, 0, 1), (0, 7, 0, 1), (200, 0, 6, 0), (500, 2, 0, 5), (1000, 0, 0, 0), (1000, 7, 0, 9), (2000, 7, 0, 9), (2100, 7, 0, 9), (3000, 0, 7, 0)]
        made = list(struct.iter_unpack('<iBbh', kiraku.harder(chart(*given))))
        notes = [e for e in made if e[1] == 0]
        self.assertGreater(len(notes), 3)
        self.assertIn((1000, 0, 0, 0), notes)
        self.assertEqual(sum(e[1] == 7 for e in made), 4 - (len(notes) - 3))                    # nothing sounds twice, nothing is lost
        self.assertEqual(made[0], (0, 16, 0, 1 + len(notes) - 3))
        self.assertEqual(made[-1], (30000, 6, 0, 0))
        self.assertEqual([e[0] for e in made[1:]], sorted(e[0] for e in made[1:]))
        with self.assertRaises(ValueError):
            kiraku.harder(b'\0' * 7 + b'\1')

    def test_a_made_one_is_added_to_the_song(self):
        folder = self.d / '17016'
        folder.mkdir()
        data = chart((0, 7, 0, 1), (1000, 7, 0, 9))
        (folder / '17016.1').write_bytes(bytes(16) + struct.pack('<II', 96, len(data)) + bytes(72) + data)
        songs, sources = [{'id': 17016, 'title': 'A SONG', 'levels': {'SPA': 12, 'SPX': 0}}], {17016: folder}
        B.in_arcade(songs, sources, self.d / 'made', lambda *a: None)
        self.assertEqual(songs[0]['levels'], {'SPA': 12, 'SPX': 12})
        self.assertEqual([slot for slot, _, _ in A.chart_directory(C._song_files(sources[17016])[0]('.1'))], [2, B.SINGLE])
        self.assertEqual(set(A.read_charts(C._song_files(sources[17016])[0]('.1'))), {2, B.SINGLE})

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
