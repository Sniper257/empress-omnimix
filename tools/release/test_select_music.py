import struct
import sys
import tempfile
import unittest
import wave
from io import BytesIO
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import select_music as M  # noqa: E402
import spu_adpcm as S  # noqa: E402


def sd9(samples, rate=44100):
    raw = BytesIO()
    with wave.open(raw, 'wb') as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(b''.join(struct.pack('<hh', s, -s) for s in samples))
    return b'SD9\0' + bytes(28) + raw.getvalue()


def contents(root, version=34, track='syssd_bgm_default_l3'):
    folder = Path(root, 'data', 'sound', 'system', '0')
    folder.mkdir(parents=True)
    (folder / (track + '.sd9')).write_bytes(sd9([(i * 997 % 4000) - 2000 for i in range(28 * 40)]))
    for n, v in ((0, version), (1, version - 1)):                  # info/1: the previous version's list
        info = Path(root, 'data', 'info', str(n))
        info.mkdir(parents=True)
        (info / 'music_data.bin').write_bytes(b'IIDX' + struct.pack('<IHHI', v, 1, 1, 0) + struct.pack('<h', 0) + bytes(0x7f8))
    return Path(root)


class Stream(unittest.TestCase):
    def test_a_looping_stream_is_laid_out_like_the_game_menu_music(self):
        data = S.stream([[1000] * 280, [-1000] * 280], 44100, volume=0x2a, loop=True)
        h = struct.unpack_from('<12I', data, 0)
        body = S.disguise(data[0x800:], S.STREAM_DELTA, reverse=True)
        self.assertEqual((h[3], h[4], h[5], h[10]), (len(body), 0x20, len(body) - 0x20, 0x2a))
        flags = [body[i + 1] for i in range(0, len(body), 16)]
        self.assertEqual(flags[:2] + flags[2:4] + flags[-2:], [0, 0, 6, 6, 3, 3])
        self.assertEqual(set(flags[4:-2]), {2})

    def test_a_song_stream_does_not_loop(self):
        h = struct.unpack_from('<12I', S.stream([[1000] * 280], 44100), 0)
        self.assertEqual((h[4], h[5]), (0, 0))


class Build(unittest.TestCase):
    def test_each_arcade_version_adds_its_choice_and_a_reimport_replaces_it(self):
        with tempfile.TemporaryDirectory() as d:
            mm = Path(d, 'MEGAMIX')
            mm.mkdir()
            self.assertEqual(M.build(contents(Path(d, 'c34')), mm, progress=lambda *_: None), 'ZINRAI (AC)')
            self.assertEqual(M.build(contents(Path(d, 'c33'), 33, 'syssd_bgm_default'), mm, progress=lambda *_: None),
                             'SPARKLE SHOWER (AC)')
            first = M.read_list(mm)
            self.assertEqual([e[2] for e in first], ['ZINRAI (AC)', 'SPARKLE SHOWER (AC)'])
            self.assertTrue(all((mm / e[1]).is_file() and e[1].startswith('music/select_') for e in first))
            (Path(d, 'c34') / 'data/sound/system/0/syssd_bgm_default_l3.sd9').write_bytes(sd9([500] * 28 * 40))
            M.build(Path(d, 'c34'), mm, progress=lambda *_: None)     # a new version of the same arcade's music
            again = M.read_list(mm)
            self.assertEqual([e[2] for e in again], ['SPARKLE SHOWER (AC)', 'ZINRAI (AC)'])
            self.assertFalse((mm / first[0][1]).exists())
            self.assertEqual(sorted(p.name for p in (mm / 'music').iterdir()),
                             sorted(['music.txt'] + [Path(e[1]).name for e in again]))

    def test_no_select_music_is_no_choice(self):
        with tempfile.TemporaryDirectory() as d:
            c = contents(Path(d, 'c'))
            (c / 'data' / 'sound' / 'system' / '0' / 'syssd_bgm_default_l3.sd9').unlink()
            self.assertIsNone(M.build(c, Path(d), progress=lambda *_: None))
            self.assertFalse(Path(d, 'music').exists())


if __name__ == '__main__':
    unittest.main()
