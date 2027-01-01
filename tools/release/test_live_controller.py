import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

OFFDISC = Path(__file__).resolve().parents[1] / 'offdisc'


class LiveController(unittest.TestCase):
    def test_every_button_leaves_the_message(self):
        cc = shutil.which('gcc') or shutil.which('cc')
        if not cc:
            self.skipTest('no C compiler')
        with tempfile.TemporaryDirectory() as d:
            exe = Path(d) / 'test'
            subprocess.run([cc, '-std=gnu99', '-w', '-fno-pie', '-no-pie', str(OFFDISC / 'test_live_controller.c'), '-o', str(exe)], check=True)
            subprocess.run([str(exe)], check=True)


if __name__ == '__main__':
    unittest.main()
