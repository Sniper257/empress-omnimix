import struct
import tempfile
import unittest
from pathlib import Path

try:
    import numpy  # noqa: F401
    import sirius_charts as S
except ImportError:
    S = None


def charts(**slots):
    """A .1 file: {slot: what its chart holds}."""
    table, body = bytearray(96), b''
    for name, value in slots.items():
        struct.pack_into('<II', table, int(name[1:]) * 8, 96 + len(body), 8)
        body += struct.pack('<Q', value)
    return bytes(table) + body


@unittest.skipIf(S is None, 'numpy is not installed')
class Charts(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.d, self.db, self.sources, self.said = Path(folder.name), {'songs': {}}, {}, []

    def song(self, number, title, data, **levels):
        folder = self.d / 'omnimix' / str(number)
        folder.mkdir(parents=True)
        (folder / ('%d.1' % number)).write_bytes(data)
        self.sources[number] = folder
        self.db['songs'][str(number)] = dict(title=title, ascii_title=title, genre='', artist='', version=number // 1000, entry=title,
                                             levels=dict(dict.fromkeys(('SPN', 'SPH', 'SPA', 'SPX'), 0), **levels))

    def arcade(self, number, data):
        file = S.original(self.d / 'sd_data', number)
        file.parent.mkdir(parents=True)
        file.write_bytes(data)

    def restored(self, *numbers):
        import arcade_batch as B
        songs = [B.song_info(self.db, n) for n in numbers]
        S.restored(songs, self.sources, self.db, self.d / 'sd_data', self.said.append)
        return songs

    def test_the_older_version_stands_in_under_the_songs_own_name(self):
        self.assertEqual(S.original('x', 4006).as_posix(), 'x/0406/0406.1')
        old = charts(s0=1, s1=2, s2=3)
        self.arcade(17042, old)
        self.song(17042, 'A SONG', charts(s0=1, s1=2, s2=9, s4=8), SPN=4, SPH=7, SPA=10, SPX=12)
        self.song(17542, 'A SONG (AC SIR)', old, SPA=9)
        song, = self.restored(17042)
        self.assertEqual((song['id'], song['title'], song['entry']), (17042, 'A SONG', 'A SONG (AC SIR)'))
        self.assertEqual(song['levels'], dict(SPN=4, SPH=7, SPA=9, SPX=0))
        self.assertEqual(self.sources[17042].name, '17542')
        self.assertIn('1 songs in the version of the time: 17042 A SONG', self.said[0])

    def test_what_is_as_it_was_or_newer_than_sirius_stays(self):
        self.arcade(17000, charts(s0=1))
        self.song(17000, 'SAME', charts(s0=1, s4=5), SPX=12)
        self.song(17500, 'SAME (CS 17)', charts(s0=1), SPH=3)
        self.song(21265, 'NEWER', charts(s0=1))
        self.arcade(12002, charts(s0=1, s1=2))
        self.song(12002, 'CHANGED', charts(s0=1, s1=3))
        before = dict(self.sources)
        self.restored(17000, 21265, 12002)
        self.assertEqual(self.sources, before)
        self.assertIn('12002 CHANGED (1 of 2 charts)', self.said[1])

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
