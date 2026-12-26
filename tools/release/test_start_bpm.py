import json
import shutil
import struct
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import arcade_convert as C  # noqa: E402
import song_pack  # noqa: E402
import start_bpm as S  # noqa: E402


def chart(*bpms):
    events = [(1000 * i, 4, 1, b) for i, b in enumerate(bpms)] + [(500, 0, 0, 0), (9000, 6, 0, 0)]
    return C.encrypt(C.empress_events(events)[0])


class StartBpm(unittest.TestCase):
    def test_opening(self):
        self.assertEqual(S.opening(chart(300, 150)), 300)
        self.assertEqual(S.opening(b'not a chart'), 0)

    def test_installed_songs(self):
        for packed in (False, True):
            with self.subTest(packed=packed):
                self.installed(packed)

    def installed(self, packed):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / '.megamix').mkdir()
            (root / '.megamix/installed.json').write_text(json.dumps(
                {'packages': {'x': {'files': {'songs/a/pack/record.bin': {}}}}}))
            for name, lowest, highest, start in (('mine', 150, 300, -1), ('pack', 150, 300, 300), ('bare', 150, 300, -1),
                                                 ('even', 150, -1, -1)):
                song = root / 'songs/a' / name
                song.mkdir(parents=True)
                record = bytearray(0x134)
                struct.pack_into('<3h', record, S.LOWEST, lowest, highest, start)
                (song / 'record.bin').write_bytes(record)
                (song / 'keys.bank').write_bytes(b'bank')
                for chart_name, bpms in (('SPN', (150,)), ('SPA', (300, 150)), ('DPA', (300, 150))):
                    (song / (chart_name + '.bin')).write_bytes(chart(*bpms))
                (song / 'song.txt').write_text('name X\nF d0 4 SPN.bin\nF c8 4 SPA.bin\nF cc 4 DPA.bin\nF f0 2 keys.bank\n')
                if packed:
                    song_pack.pack_folder(song)
            (root / S.RECORD).write_text('{"songs/a/mine": 300}')       # as the first version kept it
            read = lambda n: struct.unpack_from('<3h', (root / 'songs/a' / n / 'record.bin').read_bytes(), S.LOWEST)
            quiet = lambda *_: None
            self.assertEqual(S.apply(root, quiet), 3)
            self.assertEqual(read('mine'), (150, 300, 300))
            self.assertEqual(read('pack'), (150, 300, 300))
            self.assertEqual(read('even'), (150, -1, -1))
            self.assertEqual((root / S.INDEX).read_text(), 'a/bare 0 150\na/mine 0 150\na/pack 0 150\n')
            kept = (root / S.RECORD).read_bytes()
            self.assertEqual(S.apply(root, quiet), 0)
            self.assertEqual((root / S.RECORD).read_bytes(), kept)
            shutil.rmtree(root / 'songs/a/mine')
            S.apply(root, quiet)
            self.assertNotIn('mine', (root / S.INDEX).read_text())

    def test_a_released_record_stays(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            song = root / 'songs/a/pack'
            song.mkdir(parents=True)
            (root / '.megamix').mkdir()
            (root / '.megamix/installed.json').write_text(json.dumps(
                {'packages': {'x': {'files': {'songs/a/pack/record.bin': {}}}}}))
            record = bytearray(0x134)
            struct.pack_into('<3h', record, S.LOWEST, 150, 300, -1)
            (song / 'record.bin').write_bytes(record)
            (song / 'SPA.bin').write_bytes(chart(300, 150))
            (song / 'song.txt').write_text('F c8 4 SPA.bin\n')
            S.apply(root, lambda *_: None)
            self.assertEqual((song / 'record.bin').read_bytes(), bytes(record))
            self.assertEqual((root / S.INDEX).read_text(), 'a/pack 2 300\n')


if __name__ == '__main__':
    unittest.main()
