import re
import tempfile
import unittest
from pathlib import Path
from unittest import mock

try:
    import lincle_menus as L
    import numpy as np
    import resort_menus as R
    import sirius_menus as M
except ImportError:
    L = None

TOOLS = Path(__file__).resolve().parents[1]


@unittest.skipIf(L is None, 'Pillow or numpy is not installed')
class LincleMenus(unittest.TestCase):
    def test_each_arcade_takes_only_its_own_folder(self):
        said = []
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            graphic = d / 'graphic'
            graphic.mkdir()
            for f in L.FILES:
                (graphic / f).write_bytes(bytes(64))
            with mock.patch('arcade_import.older_graphics', lambda _: graphic), mock.patch.object(L, 'older_graphics', lambda _: graphic), \
                    mock.patch.object(M, 'own_containers', lambda _, numbers: dict.fromkeys(numbers, b'')), mock.patch.object(L, 'rings', lambda film: b''):
                self.assertFalse(R.build(d, d, said.append))
                self.assertTrue(L.build(d, d, said.append))
            self.assertTrue(len(said) == 1 and said[0].startswith('lincle menus: skipped'), said)
            self.assertFalse((d / L.OUT).exists())

    def test_the_rings_are_closed_and_linked(self):
        corners, _ = L.ring()
        edges = {}
        for t in corners.round(6):
            for k in range(3):
                edge = tuple(t[k]), tuple(t[(k + 1) % 3])
                edges[edge] = edges.get(edge, 0) + 1
        self.assertTrue(all(edges.get(e[::-1]) == n == 1 for e, n in edges.items()))      # every edge has its neighbour
        self.assertLess(L.RING - L.WIDTH / 2, 2 * (L.RING - L.WIDTH))                      # one's band goes through the other's hole
        self.assertTrue(all(np.linalg.norm(L.PLACE) + 2 * L.RING < L.SKY_RADIUS * f for f in (.95,)))

    def test_the_ps2_games_rings_turn_before_a_ground_that_stands(self):
        got = {}
        with mock.patch.object(L.C, 'packed', lambda corners, colours, flat, motion, span, near, part: got.update(locals())):
            L.rings(film=True)
        ground = got['corners'][got['part'] == 1] - L.FILM_PLACE
        self.assertEqual(len(ground), 2 * L.BANDS)
        half = np.tan(np.radians(L.C.VIEW / 2)) * L.FAR
        self.assertTrue(np.allclose(ground[:, :, 2], L.FAR) and ground[:, :, 1].max() >= half and ground[:, :, 0].max() >= half * L.C.WIDTH / L.C.HEIGHT)
        turned, still = got['motion'][1]
        self.assertTrue(np.allclose(still, still[0]) and not np.allclose(turned, turned[0]))
        self.assertTrue(np.allclose(abs(turned[0]), abs(turned[-1])))                   # it goes round without a jump
        self.assertLess(np.linalg.norm(L.FILM_PLACE) + L.RING * 1.5, L.FAR)

    def test_the_runtimes_places_are_those_of_the_pictures(self):
        c = (TOOLS / 'offdisc' / 'select_badges.c').read_text(encoding='utf-8')
        box = [tuple(map(int, p)) for p in re.findall(r'\{(-?\d+),(-?\d+)\}', re.search(r'LOOK_BOX\[.*?=(.*?);', c)[1])][8:]
        middle = M.FIRST + M.BOX // 2, M.PANEL[1] + 31
        number, plate = box[2], box[3]
        self.assertEqual((middle[0] - number[0] + 23, middle[1] - number[1] + 13), L.AT)
        self.assertEqual((middle[0] - plate[0] + L.LIT_AT[0], middle[1] - plate[1] + L.LIT_AT[1]), L.AT)
        self.assertLessEqual(L.AT[0] + 3 * M.PITCH + L.LIT[0] - L.LIT_AT[0], M.RIGHT)


if __name__ == '__main__':
    unittest.main()
