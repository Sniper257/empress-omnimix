import unittest

try:
    from PIL import Image
    import sirius_timing as T
except ImportError:
    T = None


@unittest.skipIf(T is None, 'Pillow or numpy is not installed')
class Timing(unittest.TestCase):
    def test_a_word_stands_at_its_player_s_end_of_the_plate(self):
        own = Image.new('RGBA', (157, 23), (70, 70, 70, 255))
        shape = Image.new('L', (40, T.SIZE), 255)
        for second in False, True:
            out = T.plate(own, shape, second).convert('RGB')
            self.assertEqual(out.size, (T.WIDTH, 23))
            lit = [x for x in range(T.WIDTH) if out.getpixel((x, T.TOP + 4)) == (255, 255, 255)]
            self.assertEqual((lit[0], len(lit)), (T.WIDTH - T.EDGE - 40 if second else T.EDGE, 40))

    def test_a_word_is_as_long_as_its_letters_and_their_gaps(self):
        shapes = {c: Image.new('L', (11, T.SIZE), 255) for c in 'FAST'}
        self.assertEqual(T.word('FAST', shapes).size, (4 * 11 + 3 * (T.GAP - 1), T.SIZE))


if __name__ == '__main__':
    unittest.main()
