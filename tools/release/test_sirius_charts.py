import base64
import struct
import tempfile
import unittest
from pathlib import Path

try:
    import numpy  # noqa: F401
    import arcade_convert as C
    import arcade_data as A
    import sirius_charts as S
except ImportError:
    S = None


def charts(late=0, **slots):
    """A .1 file: {slot: the lane of its one note}, everything some ms later."""
    table, body = bytearray(96), b''
    for name, lane in slots.items():
        chart = b''.join(struct.pack('<iBBh', *e) for e in ((0, 2, lane, 1), (1000 + late, 0, lane, 0), (0x7fffffff, 0, 0, 0)))
        struct.pack_into('<II', table, int(name[1:]) * 8, 96 + len(body), len(chart))
        body += chart
    return bytes(table) + body


@unittest.skipIf(S is None, 'numpy is not installed')
class Charts(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.d, self.db, self.sources, self.said = Path(folder.name), {'songs': {}}, {}, []

    def song(self, number, title, data, sounds=b'sounds', **levels):
        folder = self.d / 'omnimix' / str(number)
        folder.mkdir(parents=True)
        (folder / ('%d.1' % number)).write_bytes(data)
        (folder / ('%d.2dx' % number)).write_bytes(sounds)
        self.sources[number] = folder
        self.db['songs'][str(number)] = dict(title=title, ascii_title=title, genre='', artist='', version=number // 1000, entry=base64.b64encode(title.encode().ljust(0x700, b'\0')).decode(),
                                             levels=dict(dict.fromkeys(('SPN', 'SPH', 'SPA', 'SPX'), 0), **levels))

    def arcade(self, number, data):
        file = S.original(self.d / 'sd_data', number)
        file.parent.mkdir(parents=True)
        file.write_bytes(data)

    def restored(self, *numbers):
        import arcade_batch as B
        songs = [B.song_info(self.db, n) for n in numbers]
        S.restored(songs, self.sources, self.db, self.d / 'sd_data', self.d / 'made', self.said.append)
        return songs

    def test_a_folder_with_the_arcades_charts_is_made_once(self):
        self.song(17042, 'A', charts(s0=1, s1=2))
        own = {1: charts(s0=5)[96:]}
        made = S.with_charts(self.sources[17042], 17042, own, self.d / 'made')
        self.assertEqual(A.read_charts((made / '17042.1').read_bytes()), A.read_charts(charts(s0=1, s1=5)))
        first = (made / '17042.1').stat().st_mtime_ns
        self.assertEqual(S.with_charts(self.sources[17042], 17042, own, self.d / 'made'), made)
        self.assertEqual((made / '17042.1').stat().st_mtime_ns, first)
        (self.sources[17042] / '17042.2dx').write_bytes(b'other sounds')
        S.with_charts(self.sources[17042], 17042, own, self.d / 'made')
        self.assertEqual((made / '17042.2dx').read_bytes(), b'other sounds')

    def test_the_older_version_stands_in_under_the_songs_own_name(self):
        self.assertEqual(S.original('x', 4006).as_posix(), 'x/0406/0406.1')
        old = charts(s0=1, s1=2, s2=3)
        self.arcade(17042, old)
        self.song(17042, 'A SONG', charts(s0=1, s1=2, s2=9, s4=8), SPN=4, SPH=7, SPA=10, SPX=12)
        self.song(17542, 'A SONG (AC SIR)', old, SPA=9)
        song, = self.restored(17042)
        self.assertEqual((song['id'], song['title'], base64.b64decode(song['entry']).rstrip(b'\0')), (17042, 'A SONG', b'A SONG (AC SIR)'))
        self.assertEqual(song['levels'], dict(SPN=4, SPH=7, SPA=9, SPX=12))                      # today's fourth chart is in
        self.assertEqual(A.read_charts(C._song_files(self.sources[17042])[0]('.1')), A.read_charts(charts(s0=1, s1=2, s2=3, s4=8)))
        self.assertIn('older versions taken: 17042 A SONG', self.said[0])

    def test_a_fourth_chart_keeps_its_own_sounds_beside_a_stand_in(self):
        import arcade_batch as B
        self.arcade(17042, charts(s0=1, s2=3))
        self.song(17042, 'A SONG', charts(s0=1, s2=9, s4=8), b'today', SPH=7, SPX=12)
        self.song(17542, 'A SONG (AC SIR)', charts(s0=1, s2=3), b'then', SPA=9)
        song, = self.restored(17042)
        self.assertEqual(B.song_variants(song['entry']), '0000x00000')
        get, _ = C._song_files(self.sources[17042])
        self.assertEqual((get('.2dx'), get('x.2dx')), (b'then', b'today'))
        self.song(17043, 'NO FOURTH', charts(s0=1, s2=9), SPH=7)
        self.song(17543, 'NO FOURTH (AC SIR)', charts(s0=1, s2=3), SPA=9)
        self.arcade(17043, charts(s0=1, s2=3))
        self.restored(17043)
        self.assertEqual(self.sources[17043].name, '17543')

    def test_a_chart_that_changed_is_the_arcades_with_the_sounds_of_today(self):
        self.arcade(12054, charts(s0=1, s1=2))
        self.song(12054, 'CHANGED', charts(s0=6, s1=2, s4=5), SPN=7, SPH=10)
        song, = self.restored(12054)
        self.assertEqual(song['levels']['SPH'], 10)
        self.assertIn('charts taken from the arcade: 12054 CHANGED (SPH)', self.said[0])
        self.assertNotEqual(self.sources[12054], self.d / 'omnimix' / '12054')
        get, number = C._song_files(self.sources[12054])
        self.assertEqual((get('.2dx'), number), (b'sounds', '12054'))
        self.assertEqual(A.read_charts(get('.1')), A.read_charts(charts(s0=1, s1=2, s4=5)))

    def test_the_same_notes_and_songs_newer_than_sirius_stay(self):
        self.arcade(17000, charts(s0=1))
        self.song(17000, 'SAME', charts(s0=1, s4=5), SPX=12)
        self.song(17500, 'SAME (CS 17)', charts(s0=1), SPH=3)
        self.arcade(13055, charts(s0=1))
        self.song(13055, 'TIMED BETTER', charts(late=-25, s0=1))
        self.song(21265, 'NEWER', charts(s0=1))
        before = dict(self.sources)
        self.restored(17000, 13055, 21265)
        self.assertEqual(self.sources, before)
        self.assertEqual(len(self.said), 1)
        self.assertIn('1 more songs have the same notes', self.said[0])

    def test_the_sirius_arcade_is_found_among_the_older_ones(self):
        self.assertIsNone(S.folder([]))
        for name, mark in ('other', b'\0'), ('sirius', b'\0DE_17\0'):
            graphics = self.d / name / 'data' / 'graph_data' / 'sys'
            for part, data in ('gmframe0/0.gcz', b''), ('mselect/system.idx', mark):
                (graphics / part).parent.mkdir(parents=True)
                (graphics / part).write_bytes(data)
            (self.d / name / 'data' / 'sd_data').mkdir()
        self.assertEqual(S.folder([self.d / 'other', self.d / 'sirius']), self.d / 'sirius' / 'data' / 'sd_data')
        self.assertIsNone(S.folder([self.d / 'other']))


if __name__ == '__main__':
    unittest.main()
