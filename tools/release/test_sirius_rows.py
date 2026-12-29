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

    def test_a_tube_in_another_width_keeps_its_ends_and_its_middle(self):
        image = Image.new('RGBA', (266, 58), (9, 9, 9, 255))
        for x in 3, 262:
            image.putpixel((x, 0), (200, 0, 0, 255))
        for x in 125, 126, 127:
            image.paste((255, 0, 0, 255), (x, 0, x + 1, 58))
        out = R.across(image, R.TUBE_WIDTH)
        self.assertEqual((out.getpixel((3, 0))[0], out.getpixel((R.TUBE_WIDTH - 4, 0))[0]), (200, 200))
        row = [out.getpixel((x, 30))[0] for x in range(R.TUBE_WIDTH)]
        self.assertLessEqual(abs(row.index(max(row)) - R.TUBE_MIDDLE), 1)

    def test_a_tubes_light_is_closed_and_around_its_middle(self):
        class Art:
            def image(self, name):
                out = Image.new('RGBA', (283, 74) if name == 'EX_ICON_SEL02' else (275, 58))
                out.paste((0, 0, 255, 255), (2, 10, out.width, 12))
                return out
        light = R.tube_light(Art(), (260, 74), R.TUBE_WIDTH)
        left, _, right, _ = light.getbbox()
        self.assertEqual((left + right) // 2, (260 - R.TUBE_WIDTH) // 2 + R.TUBE_MIDDLE)
        self.assertLess(right, 260)


if __name__ == '__main__':
    unittest.main()
