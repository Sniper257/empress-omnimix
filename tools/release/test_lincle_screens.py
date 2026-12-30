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

    def test_two_lines_of_a_text_part_where_nothing_is_written(self):
        text = Image.new('RGBA', (200, 48))
        text.paste((255,) * 4, (10, 4, 150, 22))
        text.paste((255,) * 4, (10, 26, 90, 44))
        self.assertEqual([i.size for i in L.lines(text)], [(140, 18), (80, 18)])
        both = L.centred(L.lines(text), L.TEXT_SIZE)
        self.assertEqual(both.getbbox()[0] + both.getbbox()[2], L.TEXT_SIZE[0] - 1)
        self.assertEqual(len(L.lines(text.crop((0, 0, 200, 24)))), 1)

    def test_every_mode_has_a_name_in_the_arcades_art_or_letters(self):
        self.assertLessEqual(set(L.MODE_ARCADE), set(L.S.WHEEL))
        self.assertLessEqual(set(' '.join(L.SAYS.get(w, w) for w in L.S.WHEEL if w not in L.MODE_ARCADE)), set('ABCDEFGILMNOPRSTUVYZ '))


if __name__ == '__main__':
    unittest.main()
