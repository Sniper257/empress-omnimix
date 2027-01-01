"""Options given back after BEGINNER, TUTORIAL and TRAINING, and song select's order by style."""
import subprocess
import tempfile
import unittest
from pathlib import Path

import arcade_style
import folder_text

OFFDISC = Path(__file__).resolve().parents[1] / 'offdisc'


class Runtime(unittest.TestCase):
    def runs(self, name):
        with tempfile.TemporaryDirectory() as t:
            exe = Path(t) / name
            subprocess.run(['gcc', '-m32', '-std=gnu11', '-w', '-I', OFFDISC, OFFDISC / ('test_%s.c' % name), '-o', exe], check=True)
            subprocess.run([exe], check=True)

    def test_options_kept(self):
        self.runs('options_kept')

    def test_style_sort(self):
        self.runs('style_sort')

    def test_the_launcher_reads_what_the_builder_writes(self):
        launcher = (OFFDISC / 'launcher' / 'main.c').read_text(encoding='utf-8')
        for name in arcade_style.SORT_FILES:
            self.assertIn('"songs/%s"' % name, launcher)
        self.assertLessEqual(set(arcade_style.SORT_WORD), set(arcade_style.SORT_LETTERS) & set(folder_text.GLYPHS['caption']))


if __name__ == '__main__':
    unittest.main()
