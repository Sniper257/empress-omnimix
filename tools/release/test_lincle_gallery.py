"""The gallery of Lincle's PS2 game: as many pictures as it has places, the enemies that offdisc/gallery.c asks for."""
import re
import unittest
from pathlib import Path

import lincle_gallery as G
import lincle_kingdom as K

OFFDISC = Path(__file__).resolve().parents[1] / 'offdisc'


class Gallery(unittest.TestCase):
    def test_the_runtime_has_the_same_places(self):
        source, header = ((OFFDISC / name).read_text(encoding='utf-8') for name in ('gallery.c', 'songdb.h'))
        number = lambda name: int(re.search(r'#define %s (\d+)' % name, header)[1])
        self.assertEqual([int(n) for n in re.search(r'GALLERY_ENEMIES \{(.+?)\}', source)[1].split(',')], G.SHOWN)
        files = 2 + len(G.SECRETS) + len(K.BEHIND) + len(G.SHOWN)
        self.assertEqual((files, files + len(G.RESULTS)), (number('LINCLE_FILES'), number('GALLERY_PLACES')))

    def test_every_enemy_waits_where_it_is_shown(self):
        for place, some in G.ENEMIES:
            self.assertLess(max(some), K.WAITING[place][1])
        self.assertEqual(len(set(G.SHOWN)), len(G.SHOWN))


if __name__ == '__main__':
    unittest.main()
