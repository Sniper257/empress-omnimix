import unittest

try:
    from PIL import Image
    import sirius_rows as R
except ImportError:
    R = None


@unittest.skipIf(R is None, 'Pillow or numpy is not installed')
class Rows(unittest.TestCase):
    def strip(self):
        out = Image.new('RGBA', (40, 2))
        for x in range(40):
            out.putpixel((x, 0), (x, 0, 0, 255))
        return out

    def test_a_row_is_made_wider_and_narrower_between_its_ends(self):
        for width in 30, 40, 55:
            out = R.spread(self.strip(), width, 20)
            self.assertEqual(out.size, (width, 2))
            self.assertEqual([out.getpixel((x, 0))[0] for x in (0, 19, width - 1)], [0, 19, 39])

    def test_a_tube_loses_as_much_on_both_sides_of_its_light(self):
        image = Image.new('RGBA', (266, 58))
        image.putpixel((129, 0), (255, 0, 0, 255))
        self.assertEqual(R.narrowed(image, 250).getpixel((R.MIDDLE, 0))[0], 255)


if __name__ == '__main__':
    unittest.main()
