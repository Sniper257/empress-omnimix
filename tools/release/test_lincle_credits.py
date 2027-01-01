import re
import unittest
from pathlib import Path

try:
    from PIL import Image
    import lincle_credits as C
    import lincle_titles
    import sirius_thanks
except ImportError:
    C = None

OFFDISC = Path(__file__).resolve().parents[1] / 'offdisc'


@unittest.skipIf(C is None, 'Pillow or numpy is not installed')
class Credits(unittest.TestCase):
    def test_all_rows_roll_by_before_the_last_lines(self):
        titles, rows = lincle_titles.Titles(), []
        for title, names in sirius_thanks.THANKS:
            rows += [(34 * (len(rows) + n), titles.set(text, C.LETTER)) for n, text in enumerate((title.title(), *names)) if text]
        out = C.rolling(rows)
        self.assertEqual(len(out), len(rows))
        speeds = {round((r.keys[0][1][2] - r.keys[0][0][2]) / (r.keys[0][1][0] - r.keys[0][0][0]), 2) for r in out}
        self.assertLess(max(speeds) - min(speeds), .02)
        self.assertTrue(all(C.ROLLS[0] <= r.start < r.end <= C.LAST for r in out))

    def test_the_runtime_ends_them_after_the_clip(self):
        length = re.search(r'GAME_LINCLE \? (\d+)', (OFFDISC / 'credits.c').read_text(encoding='utf-8'))
        self.assertGreaterEqual(int(length[1]), C.LENGTH)
        self.assertLess(C.OUT, C.LENGTH)

    def test_nobody_of_the_arcade_is_named(self):
        self.assertEqual(C.COPYRIGHT, ('beatmania IIDX 19 Lincle', '(c) 2027 Konmai'))


if __name__ == '__main__':
    unittest.main()
