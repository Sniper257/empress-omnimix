import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

OFFDISC = Path(__file__).resolve().parents[1] / 'offdisc'


class DrawBuffer(unittest.TestCase):
    def test_the_song_list_always_gets_a_draw_buffer(self):
        cc = shutil.which('gcc') or shutil.which('cc')
        if not cc:
            self.skipTest('no C compiler')
        with tempfile.TemporaryDirectory() as d:
            exe = Path(d) / 'test'
            subprocess.run([cc, '-std=c99', '-Wall', '-Wextra', '-Werror', str(OFFDISC / 'test_draw_buffer.c'),
                            '-o', str(exe)], check=True)
            subprocess.run([str(exe)], check=True)


if __name__ == '__main__':
    unittest.main()
