import re
import tempfile
import unittest
from pathlib import Path
from unittest import mock

try:
    import resort_menus as R
    import sirius_menus as M
except ImportError:
    R = None

TOOLS = Path(__file__).resolve().parents[1]


@unittest.skipIf(R is None, 'Pillow or numpy is not installed')
class ResortMenus(unittest.TestCase):
    def test_another_arcade_or_a_broken_file_makes_nothing(self):
        said = []
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            self.assertFalse(R.build(d, d, said.append))
            with mock.patch.object(R, 'older_graphics', lambda _: d), mock.patch.object(M, 'own_containers', lambda _: dict.fromkeys(M.CONTAINERS, b'')):
                self.assertFalse(R.build(d, d, said.append))
                for f in R.FILES:
                    (d / f).write_bytes(bytes(64))
                self.assertTrue(R.build(d, d, said.append))
            self.assertTrue(len(said) == 1 and said[0].startswith('resort anthem menus: skipped'), said)
            self.assertFalse((d / R.OUT).exists())

    def test_the_scroll_marker_is_on_the_drawn_track(self):
        """songdb.S's multiplication against the circle."""
        s = (TOOLS / 'offdisc' / 'songdb.S').read_text(encoding='utf-8')
        body = s[s.index('scroll_marker_hook:\n'):]
        middle, factor, left = (int(re.search(p, body)[1]) for p in (r'11 - (\d+)', r'li \$3, (\d{3})', r'\$2, (\d+) - 8'))
        for y in range(middle - 180, middle + 181):
            square = (y - middle) ** 2
            off = (square + (square * factor >> 16) ** 2) * factor >> 16
            self.assertLess(abs(off - (313 - (313 ** 2 - square) ** .5)), 2, y)
        self.assertEqual(left, 602)


if __name__ == '__main__':
    unittest.main()
