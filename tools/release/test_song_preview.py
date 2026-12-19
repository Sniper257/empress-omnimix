import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

OFFDISC = Path(__file__).resolve().parents[1] / 'offdisc'


class SongPreview(unittest.TestCase):
    def test_the_stream_follows_the_cursor(self):
        cc = shutil.which('gcc') or shutil.which('cc')
        if not cc:
            self.skipTest('no C compiler')
        with tempfile.TemporaryDirectory() as d:
            exe = Path(d) / 'test'
            build = subprocess.run([cc, '-m32', '-std=gnu99', '-w', str(OFFDISC / 'test_song_preview.c'), '-o', str(exe)],
                                   capture_output=True, text=True)
            if build.returncode:
                self.skipTest('no 32-bit host compiler: %s' % build.stderr[:200])
            run = subprocess.run([str(exe)], capture_output=True, text=True)
            self.assertEqual(run.returncode, 0, run.stdout)


if __name__ == '__main__':
    unittest.main()
