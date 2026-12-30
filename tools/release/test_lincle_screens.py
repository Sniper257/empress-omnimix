"""Lincle's names for resort_screens.py's makers; its art is not here."""
import unittest

import lincle_screens as L
import resort_screens as R


class LincleScreens(unittest.TestCase):
    def test_results_take_a_clip_of_this_arcade_for_each_of_resort_anthems(self):
        self.assertEqual(len(L.RESULTS), len(R.RESULT))
        self.assertEqual({n for n in L.RESULTS if n not in R.RESULT}, {'result_expertbg', 'result_expertbg_1p', 'result_expertbg_2p'})

    def test_only_pictures_that_its_program_asks_for(self):
        self.assertEqual([L.WHOLE[n][0] for n in sorted(L.WHOLE)], ['result_gaugelevel%d' % n for n in range(1, 7)])
        self.assertTrue(set(L.WHOLE) <= set(L.BUILD))


if __name__ == '__main__':
    unittest.main()
