import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

OFFDISC = Path(__file__).resolve().parents[1] / 'offdisc'


class SelectArtwork(unittest.TestCase):
    def test_no_title_is_waited_for_where_there_is_room(self):
        cc = shutil.which('gcc') or shutil.which('cc')
        if not cc:
            self.skipTest('no C compiler')
        with tempfile.TemporaryDirectory() as d:
            exe = Path(d) / 'test'
            subprocess.run([cc, '-std=gnu99', '-w', '-fno-pie', '-no-pie', str(OFFDISC / 'test_select_artwork.c'), '-o', str(exe)], check=True)
            for free in (1812, 1300, 186):
                subprocess.run([str(exe), str(free)], check=True)

    def test_packed_titles_come_back(self):
        cc = shutil.which('gcc') or shutil.which('cc')
        if not cc:
            self.skipTest('no C compiler')
        with tempfile.TemporaryDirectory() as d:
            exe = Path(d) / 'test'
            subprocess.run([cc, '-std=gnu99', '-w', '-I', str(OFFDISC), '-I', str(OFFDISC / 'launcher'), str(OFFDISC / 'test_wheel_bank.c'), '-o', str(exe)], check=True)
            subprocess.run([str(exe)], check=True, cwd=d)


if __name__ == '__main__':
    unittest.main()
