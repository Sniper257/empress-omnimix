import re
import unittest
from pathlib import Path


class ModeWheel(unittest.TestCase):
    def test_names_stand_in_the_middle_of_their_boxes(self):
        """The arcade's place for each name is its middle, or that of its big one; the chosen one's has the lamp's instead."""
        code = (Path(__file__).resolve().parents[1] / 'offdisc/select_badges.c').read_text(encoding='utf-8')
        table = re.search(r'place\[9\]\[3\]=\{(.*?)\};', code)[1]
        places = [tuple(map(int, p.split(','))) for p in re.findall(r'\{([^{}]+)\}', table)]
        self.assertEqual(places, [(240, -54, 0), (330, 26, 0), (415, 98, 0), (430, 149, 1), (352, 223, 2), (430, 313, 1), (415, 379, 0), (330, 438, 0), (235, 488, 0)])


if __name__ == '__main__':
    unittest.main()
