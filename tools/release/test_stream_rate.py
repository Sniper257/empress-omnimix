import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np

import spu_adpcm as S
import stream_rate as R


@unittest.skipUnless(shutil.which('ffmpeg'), 'ffmpeg needed')
class StreamRate(unittest.TestCase):
    def test_music_keeps_its_length_pitch_and_level(self):
        with tempfile.TemporaryDirectory() as folder:
            song = Path(folder) / 'songs/sirius/one'
            song.mkdir(parents=True)
            t = np.arange(44100) / 44100
            left, right = 9000 * np.sin(2 * np.pi * 1000 * t), 4000 * np.sin(2 * np.pi * 440 * t)
            music = song / 'stream_e8.bin'
            music.write_bytes(S.stream([left.astype(int).tolist(), right.astype(int).tolist()], 44100, volume=85))
            (song / 'stream.bin').write_bytes(b'\0' * 4096)                        # not one
            whole, kept = music.read_bytes(), Path(folder) / 'kept'
            self.assertEqual(R.lower_all(folder, lambda *a: None), 1)
            made = music.read_bytes()
            for _ in range(2):                                             # once made, then taken from there
                music.write_bytes(whole)
                self.assertEqual(R.lower_all(folder, lambda *a: None, kept), 1)
                self.assertEqual(music.read_bytes(), made)
                (kept / 'stale.bin').touch()
            with mock.patch.object(R, 'lowered', side_effect=AssertionError):
                music.write_bytes(whole)
                R.lower(music, kept)
            music.write_bytes(whole)
            self.assertEqual(R.lower_all(folder, lambda *a: None, kept), 1)
            self.assertEqual(R.lower_all(folder, lambda *a: None), 0)
            self.assertEqual(R.rate(music), 32000)
            self.assertEqual(len(list(kept.iterdir())), 1)
            self.assertEqual([R.unlike(song, whole) for whole in (False, True)], [False, True])
            data = music.read_bytes()
            self.assertEqual(data[R.VOLUME_AT], 85)
            raw = np.frombuffer(S.disguise(data[R.HEADER:], S.STREAM_DELTA, reverse=True), np.uint8).reshape(-1, 2, 16)
            for side, (hertz, level) in enumerate(((1000, 9000), (440, 4000))):
                pcm = np.array(S.decode(raw[:, side].tobytes()), float)
                self.assertAlmostEqual(len(pcm) / R.PLAYED, 1, delta=.002)
                heard = np.abs(np.fft.rfft(pcm[4000:20000] * np.hanning(16000)))
                self.assertAlmostEqual(np.argmax(heard) * 2, hertz, delta=2)
                self.assertAlmostEqual(np.abs(pcm[4000:20000]).max() / level, 1, delta=.03)

            data = bytearray(data)
            data[R.EVEN_AT:R.EVEN_AT + 4] = bytes(4)                                 # as lowered before
            music.write_bytes(data)
            self.assertTrue(R.unlike(song, False))

    def test_long_music_ends_with_the_keys(self):
        with tempfile.TemporaryDirectory() as folder:
            music = Path(folder) / 'stream.bin'
            x = np.zeros(44100 * 100, int)
            x[::44100] = 20000                                                       # a click a second
            music.write_bytes(S.stream([x, x], 44100))
            R.lower(music)
            raw = np.frombuffer(S.disguise(music.read_bytes()[R.HEADER:], S.STREAM_DELTA, reverse=True), np.uint8).reshape(-1, 2, 16)
            clicks = np.abs(np.array(S.decode(raw[:, 0].tobytes())))[98 * 31992 - 9000:]
            seconds = (98 * 31992 - 9000 + int(clicks[:18000].argmax())) / R.PLAYED
            self.assertAlmostEqual(float(seconds), 98, delta=.0005)


class Decoder(unittest.TestCase):
    @unittest.skipUnless(S._njit, 'numba needed')
    def test_compiled_as_plain(self):
        coded = bytes(S.encode(np.random.default_rng(1).integers(-32768, 32768, 28 * 50).tolist()))
        fast = S.decode(coded)
        compiled, S._njit = S._njit, None
        try:
            self.assertEqual(S.decode(coded), fast)
        finally:
            S._njit = compiled
        with self.assertRaises(ValueError):
            S.decode(b'\xff' * 16)


if __name__ == '__main__':
    unittest.main()
