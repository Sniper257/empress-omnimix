import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import judge_skins as J  # noqa: E402


class Layout(unittest.TestCase):
    def images(self, word, digit):
        from PIL import Image

        def solid(w, h, l, r):
            img = Image.new('RGBA', (w, h))
            img.paste((255, 255, 255, 255), (l, 0, r, h))
            return img
        return [solid(*word) for _ in range(7)] + [solid(*digit) for _ in range(40)]

    def test_group_centred(self):
        imgs = self.images((86, 35, 3, 83), (26, 35, 6, 20))
        step, place = J.layout(imgs)
        self.assertEqual(step, 19)
        self.assertEqual(len(place), 12)
        for n in range(1, 5):
            left = place[n - 1] + 3
            right = place[8 + n - 1] + (n - 1) * step + 20
            self.assertLessEqual(abs((left + right) / 2 - J.CENTRE), 1)
            gap = place[8 + n - 1] + 6 - (place[n - 1] + 83)
            self.assertAlmostEqual(gap, J.GAP[n] * J.ROWS / J.ARCADE_ROWS, delta=1)

    def test_trim_keeps_art(self):
        from PIL import Image
        img = Image.new('RGBA', (10, 39))
        img.paste((255, 255, 255, 255), (0, 1, 10, 30))
        out = J.trim_rows(img)
        self.assertEqual(out.height, 35)
        self.assertEqual(J.art(out)[3] - J.art(out)[1], 29)


if __name__ == '__main__':
    unittest.main()
