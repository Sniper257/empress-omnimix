import re
import unittest
from pathlib import Path


class ModeWheel(unittest.TestCase):
    def test_names_stand_in_the_middle_of_their_boxes(self):
        """The arcade's own places (MODE_WAIT's callbacks) are up to 8 px off; the user wants the middle (28 and 29 December)."""
        code = (Path(__file__).resolve().parents[1] / 'offdisc/select_badges.c').read_text(encoding='utf-8')
        table = re.search(r'place\[9\]\[3\]=\{(.*?)\};', code)[1]
        places = [tuple(map(int, p.split(','))) for p in re.findall(r'\{([^{}]+)\}', table)]
        names, boxes = ((88, 22), (158, 38)), ((119, 32), (159, 48))
        for at, box in (2, (397, 92)), (3, (422, 142)), (5, (422, 306)), (6, (397, 372)):       # MODE_WAIT's boxes
            x, y, size = places[at]
            for name, start, whole, corner in zip(names[size], (x, y), boxes[size], box):
                self.assertLessEqual(abs(start + name / 2 - corner - whole / 2), 1, places[at])


if __name__ == '__main__':
    unittest.main()
