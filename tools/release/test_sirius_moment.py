import unittest
from types import SimpleNamespace

import sirius_moment as M
from native_anim import ANIMATION, SPRITE, Animation, Record


class Moment(unittest.TestCase):
    def test_layers_at_a_frame(self):
        from PIL import Image
        images = {'BACK': Image.new('RGBA', (640, 480), (100, 0, 0, 255)), 'STAR': Image.new('RGBA', (10, 10), (0, 200, 0, 255)), 'WORD': Image.new('RGBA', (640, 480), (255,) * 4)}
        record = lambda kind, what, end, *keys: Record(kind, what, 2 if keys[2] else 0, 0, end, (0, 0), [*keys, []])
        star = Animation([record(SPRITE, 'STAR', 99, [(0, 0, 0, 0), (10, 100, 0, 0)], [], [])])
        whole = Animation([record(SPRITE, 'WORD', 99, [], [], []), record(ANIMATION, star, 99, [(0, 50, 50, 0)], [(0, 200, 200, 0)], [(0, 100 << 8), (10, 100 << 8 | 100)]),
                           record(SPRITE, 'WORD', 5, [], [], []), record(SPRITE, 'BACK', 99, [], [], [])])
        arcade = SimpleNamespace(animations={'WHOLE': whole, 'X_STAR': star}, named=lambda r: r.what, image=images.__getitem__)
        out = M.moment(arcade, 'WHOLE', 5, ('WORD',))
        self.assertEqual([out.getpixel(p) for p in ((149, 55), (152, 55), (168, 68), (172, 55))], [(100, 0, 0, 255), (100, 100, 0, 255), (100, 100, 0, 255), (100, 0, 0, 255)])
        self.assertEqual(M.moment(arcade, 'WHOLE', 5).getpixel((0, 0)), (255,) * 4)


if __name__ == '__main__':
    unittest.main()
