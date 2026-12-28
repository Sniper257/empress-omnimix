import re
import unittest
from pathlib import Path


class ModeWheel(unittest.TestCase):
    def test_names_stand_in_the_middle_of_their_boxes(self):
        """The arcade's boxes: their left, top, width and height; the chosen one's name has the lamp's place instead."""
        boxes = [(222, -63, 119, 32), (322, 17, 119, 32), (397, 92, 119, 32), (422, 142, 159, 48), None,
                 (422, 306, 159, 48), (397, 372, 119, 32), (337, 437, 119, 32), (237, 517, 119, 32)]
        names = {0: (88, 22), 1: (158, 38)}
        code = (Path(__file__).resolve().parents[1] / 'offdisc/select_badges.c').read_text(encoding='utf-8')
        table = re.search(r'place\[9\]\[3\]=\{(.*?)\};', code)[1]
        places = [tuple(map(int, p.split(','))) for p in re.findall(r'\{([^{}]+)\}', table)]
        self.assertEqual(len(places), len(boxes))
        for box, (x, y, size) in zip(boxes, places):
            if box:
                w, h = names[size]
                self.assertAlmostEqual(x + w / 2, box[0] + box[2] / 2, delta=1)
                self.assertAlmostEqual(y + h / 2, box[1] + box[3] / 2, delta=1)


if __name__ == '__main__':
    unittest.main()
