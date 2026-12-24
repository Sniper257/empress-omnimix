import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

OFFDISC = Path(__file__).resolve().parents[1] / 'offdisc'


class RemodBpm(unittest.TestCase):
    def test_remods_hispeed_starts_from_the_charts_opening_bpm(self):
        cc = shutil.which('gcc') or shutil.which('cc')
        if not cc:
            self.skipTest('no C compiler')
        source = (OFFDISC / 'floating_hispeed.c').read_text(encoding='utf-8')
        start = source.index('static u32 fh_remod_ready(void)')
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / 'remod_ready.inc').write_text(source[start:source.index('\n}\n', start) + 3], encoding='utf-8')
            exe = Path(d) / 'test'
            subprocess.run([cc, '-std=c99', '-Wall', '-Werror', '-I', d, str(OFFDISC / 'test_remod_bpm.c'), '-o', str(exe)], check=True)
            subprocess.run([str(exe)], check=True)


if __name__ == '__main__':
    unittest.main()
