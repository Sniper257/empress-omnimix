import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

OFFDISC = Path(__file__).resolve().parents[1] / 'offdisc'


class SongMixed(unittest.TestCase):
    def test_every_song_shows_and_the_selection_stays(self):
        cc = shutil.which('gcc') or shutil.which('cc')
        if not cc:
            self.skipTest('no C compiler')
        with tempfile.TemporaryDirectory() as d:
            exe = Path(d) / 'test'
            subprocess.run([cc, '-std=c99', '-Wall', '-Wextra', '-Wno-int-to-pointer-cast', '-Werror',
                            str(OFFDISC / 'test_song_mixed.c'), '-o', str(exe)], check=True)
            subprocess.run([str(exe)], check=True)


if __name__ == '__main__':
    unittest.main()
