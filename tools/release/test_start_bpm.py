import json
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
            for name, lowest, highest in (('mine', 150, 300), ('pack', 150, 300), ('even', 150, -1)):
                song = root / 'songs/a' / name
                song.mkdir(parents=True)
                record = bytearray(0x134)
                struct.pack_into('<3h', record, S.LOWEST, lowest, highest, -1)
                (song / 'record.bin').write_bytes(record)
                (song / 'keys.bank').write_bytes(b'bank')
                (song / 'SPA.bin').write_bytes(chart(300, 150))
                (song / 'song.txt').write_text('name X\nF c8 4 SPA.bin\nF f0 2 keys.bank\n')
                if packed:
                    song_pack.pack_folder(song)
            read = lambda n: struct.unpack_from('<3h', (root / 'songs/a' / n / 'record.bin').read_bytes(), S.LOWEST)
            self.assertEqual(S.apply(root, lambda *_: None), 1)
            self.assertEqual(read('mine'), (150, 300, 300))
            self.assertEqual(read('pack'), (150, 300, -1))              # released files stay as they are
            self.assertEqual(read('even'), (150, -1, -1))
            kept = (root / S.RECORD).read_bytes()
            self.assertEqual(S.apply(root, lambda *_: None), 0)
            self.assertEqual((root / S.RECORD).read_bytes(), kept)


if __name__ == '__main__':
    unittest.main()
