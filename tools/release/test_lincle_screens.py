"""Lincle's names for resort_screens.py's makers; its art is not here."""
import unittest

import numpy as np
from PIL import Image

import afp_native
import lincle_screens as L
import resort_screens as R


class LincleScreens(unittest.TestCase):
    def test_results_take_a_clip_of_this_arcade_for_each_of_resort_anthems(self):
        self.assertEqual(len(L.RESULTS), len(R.RESULT))
        self.assertEqual({n for n in L.RESULTS if n not in R.RESULT}, {'result_expertbg', 'result_expertbg_1p', 'result_expertbg_2p'})

    def test_only_pictures_that_its_program_asks_for(self):
        self.assertEqual([L.WHOLE[n][0] for n in sorted(L.WHOLE)], ['result_gaugelevel%d' % n for n in range(1, 7)])
        self.assertTrue(set(L.WHOLE) <= set(L.BUILD))

    def test_a_smooth_picture_fits_its_sheet_and_keeps_its_shades(self):
        across = np.linspace(0, 255, 320)
        rows = np.stack([np.stack([across, across * .6 + y / 3, 255 - across], -1) for y in range(200)]).astype(np.uint8)
        smooth = Image.fromarray(rows).convert('RGBA')
        out = afp_native.dithered(smooth)
        self.assertTrue(len(out.getcolors()) <= afp_native.DITHERED and out.getchannel('A').getextrema() == (255, 255))
        blocks = lambda i: np.asarray(i).astype(float)[:, :, :3].reshape(25, 8, 40, 8, 3).mean((1, 3))
        self.assertLess(abs(blocks(out) - blocks(smooth)).mean(), 2)


if __name__ == '__main__':
    unittest.main()
