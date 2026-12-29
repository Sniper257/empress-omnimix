import struct
import tempfile
import unittest
from pathlib import Path

import song_levels as L


def loud(sound, stream):
    """What the game makes of the two volumes."""
    return (sound * 255 >> 8) * 127 * 11520 / 16383, stream * 126 * 127 * 128 / 16383


class SongLevels(unittest.TestCase):
    def test_a_song_stored_at_its_volume_is_as_loud_as_one_played_at_it(self):
        for volume in (35, 60, 90, 116, 127):
            sound, stream = L.of_volume(volume)
            self.assertAlmostEqual(L.MIXED[0] * L.stored(volume), sound, delta=.6)
            self.assertAlmostEqual(L.MIXED[1] * L.stored(volume), stream * .965, delta=1.2)    # a native stream is stored at .965
        self.assertEqual(L.stored(250), 1.0)

    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.root = Path(d.name)

    def song(self, name, streams, first_ms=900, banks=1, kind='arcade 17001'):
        folder = self.root / 'songs' / 'x' / name
        folder.mkdir(parents=True)
        rows = bytearray(L.ROWS)
        rows[:2] = b'wp'
        for n in range(1, 4):
            struct.pack_into('<BBBBiBBHB', rows, n * 16, 0, 255, 0, 2, first_ms if n == 1 else 500, 1, 127, n, 0 if n == 1 and first_ms > 1 else 76)
        (folder / 'pack.bin').write_bytes(bytes(2048) + bytes(rows) * banks)
        for n, volume in enumerate(streams):
            (folder / ('s%d.bin' % n)).write_bytes(struct.pack('<12I', 0, 0, 0x800, 0, 0, 0, 44100, 2, 1, 16, volume, 1))
        lines = ['name N', kind] + ['F %x 2 pack.bin#%d+%d' % (0xe8 + 8 * b, 1 + 16 * b, L.ROWS) for b in range(banks)]
        lines += ['F %x 2 s%d.bin' % (0xec + 8 * n, n) for n in range(len(streams))]
        (folder / 'song.txt').write_text('\n'.join(lines) + '\n')
        return folder

    def volumes(self, folder, bank=0):
        rows = (folder / 'pack.bin').read_bytes()[2048 + bank * L.ROWS:]
        return [rows[n * 16 + 12] for n in range(1, 5)], struct.unpack_from('<I', (folder / 's0.bin').read_bytes(), 0x28)[0]

    def test_notes_and_backing_track_are_level(self):
        for volume in (32, 65, 100, 127):
            sound, stream = loud(*L.of_volume(volume))
            self.assertAlmostEqual(sound / (stream * .965), 1, delta=.03)
            self.assertLess(sound, 16383)
        sound, stream = loud(*L.MIXED)
        self.assertAlmostEqual(sound / stream, 1, delta=.01)

    def test_a_song_is_levelled_once(self):
        folder = self.song('a', [90])                                           # song volume 114
        self.assertEqual(L.apply(self.root, str), 1)
        sound, stream = L.of_volume(90 * 1.27)
        self.assertEqual(self.volumes(folder), ([0, sound, sound, 0], stream))  # the backing track's row and an empty one stay
        self.assertIn(L.MARK, (folder / 'song.txt').read_text().splitlines())
        self.assertEqual(L.apply(self.root, str), 0)
        self.assertEqual(self.volumes(folder), ([0, sound, sound, 0], stream))

    def test_songs_mixed_to_one_loudness(self):
        premixed, streamed = self.song('p', [127], banks=3), self.song('s', [70], first_ms=1)
        L.apply(self.root, str)
        for bank in range(3):
            self.assertEqual(self.volumes(premixed, bank)[0][1], L.MIXED[0])
        self.assertEqual(self.volumes(streamed), ([L.MIXED[0]] * 3 + [0], L.MIXED[1]))

    def test_disc_songs_and_broken_ones_stay(self):
        disc = self.song('d', [70], kind='gold 5')
        broken = self.song('b', [70])
        (broken / 'pack.bin').write_bytes(bytes(5000))
        said = []
        self.assertEqual(L.apply(self.root, said.append), 0)
        self.assertEqual(self.volumes(disc), ([0, 76, 76, 0], 70))
        self.assertTrue(len(said) == 1 and 'left as they are' in said[0])


if __name__ == '__main__':
    unittest.main()
