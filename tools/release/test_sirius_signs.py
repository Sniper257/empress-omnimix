import unittest
from importlib.util import find_spec


@unittest.skipUnless(find_spec('PIL') and find_spec('numpy'), 'Pillow and NumPy needed')
class Signs(unittest.TestCase):
    def test_upright_letters_apart_from_each_other(self):
        import numpy as np
        import sirius_signs as G
        for word, letters in (('OK', 2), ('EXIT', 4)):
            image = G.sign(word)
            light = np.asarray(image.convert('L')).astype(int).max(0) > 200
            self.assertEqual(int((np.diff(np.r_[0, light, 0]) == 1).sum()), letters)
            self.assertLessEqual(image.height, 19)                               # song select's place

    def test_a_frame_flashes_as_its_arcade_part_by_part(self):
        import older_frames as F
        way = F.SIRIUS_WAY
        parts = F.cuts(400, ((0, 0, 25, 322),), (), ((0, 322, 240, 77),), ((0, 240), (240, 400)), way)
        self.assertEqual([how['light'] for _, how in parts], [way.flash[k] for k in ('border', 'upper', 'lower', 'middle')])


if __name__ == '__main__':
    unittest.main()
