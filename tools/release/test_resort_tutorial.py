"""Resort Anthem's tutorial select."""
import unittest

from PIL import Image

import resort_screens
import resort_tutorial as T


class Tutorial(unittest.TestCase):
    def test_a_card_keeps_its_ends(self):
        card = Image.new('RGBA', (251, 81), (255, 255, 255, 255))
        card.paste((1, 2, 3, 255), (0, 12, 251, 24))
        card.paste((9, 9, 9, 255), (200, 60, 240, 78))
        low = T.lower(card, T.CARD[1])
        self.assertEqual(low.size, T.CARD)
        self.assertEqual([low.getpixel((210, y))[0] for y in (11, 12, 23, 24, 40, 41, 58, 59)], [255, 1, 1, 255, 255, 9, 9, 255])

    def test_it_is_built(self):
        self.assertIn(437, resort_screens.builders())
        self.assertIn('tutorial', resort_screens.FILES)


if __name__ == '__main__':
    unittest.main()
