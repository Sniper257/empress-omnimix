import shutil
import tempfile
import unittest
from pathlib import Path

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
            self.assertEqual(R.lower_all(folder, lambda *a: None), 1)
            self.assertEqual(R.lower_all(folder, lambda *a: None), 0)
            self.assertEqual(R.rate(music), 32000)
            data = music.read_bytes()
            self.assertEqual(data[R.VOLUME_AT], 85)
            raw = np.frombuffer(S.disguise(data[R.HEADER:], S.STREAM_DELTA, reverse=True), np.uint8).reshape(-1, 2, 16)
            for side, (hertz, level) in enumerate(((1000, 9000), (440, 4000))):
                pcm = np.array(S.decode(raw[:, side].tobytes()), float)
                self.assertAlmostEqual(len(pcm) / 32000, 1, delta=.002)
                heard = np.abs(np.fft.rfft(pcm[4000:20000] * np.hanning(16000)))
                self.assertAlmostEqual(np.argmax(heard) * 2, hertz, delta=2)
                self.assertAlmostEqual(np.abs(pcm[4000:20000]).max() / level, 1, delta=.03)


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
