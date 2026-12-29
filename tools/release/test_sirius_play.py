import types
import unittest
from pathlib import Path

try:
    from PIL import Image
    import native_anim as N
    import sirius_play as P
except ImportError:
    P = None


@unittest.skipIf(P is None, 'Pillow or numpy is not installed')
class Letters(unittest.TestCase):
    def made(self, framed):
        colours = {}

        class Arcade:
            def image(self, name):
                size = {'ST_2ND': (37, 14), 'ST_EXTRA': (61, 14), 'ST_1ST': (31, 14)}.get(name, (15, 13))
                return Image.new('RGBA', size, colours.setdefault(name, (len(colours) + 1, 200, 9, 255)))
        arcade = Arcade()
        arcade.sprites = {'EF_OFF': N.Sprite(Image.new('RGBA', (104, 12), (170, 170, 170, 255)))}
        native = types.SimpleNamespace(sprites=[N.Sprite(None, 0, (0, 0), (104, 12)) for _ in range(P.SPRITES)])
        native.image = lambda n: Image.new('RGBA', (104, 12), (60, 230, 255, 255))
        native.packed = lambda: native
        return P.container(native, arcade, framed), colours

    def test_the_numbers_and_words_are_the_arcades_and_the_judgements_stay(self):
        for framed in (False, True):
            native, colours = self.made(framed)
            shown = {n for n, s in enumerate(native.sprites) if s.image}
            self.assertFalse(shown & {*range(47)})
            self.assertTrue({*range(47, 91)} <= shown)
            black = native.sprites[P.BLACK].image                               # ANOTHER's word, dark in a red edge: the size the launcher paints over
            self.assertEqual(black.size, native.sprites[67].image.size)
            self.assertLessEqual({c for _, c in black.getcolors()}, {P.EDGE + (255,), P.EDGE + (0,), P.DARK + (255,)})
            self.assertEqual(native.sprites[50].image.getpixel((0, 0)), colours['SCO3'])
            self.assertEqual(native.sprites[P.VERSION].image.size, (55, 14))
            self.assertEqual({*range(91, 98), *range(118, 129)} <= shown, framed)       # light on a dark box, plates over words
            self.assertEqual(len(native.sprites), P.SPRITES + framed)

    def test_a_made_container_has_room_for_the_sheets_that_the_launcher_adds(self):
        for sheets in range(1, 28):
            native = types.SimpleNamespace(sprites=[])
            meta = N.Native.meta(native, [(128, 64)] * sheets, [], [])
            rects = int.from_bytes(meta[8:12], 'little')
            self.assertGreaterEqual((rects - 16) // 4 - sheets, N.SPARE, sheets)

    def test_another_container_is_refused(self):
        with self.assertRaises(ValueError):
            P.container(types.SimpleNamespace(sprites=[]), None, True)

    def test_the_launcher_knows_the_added_sprite(self):
        text = (Path(__file__).resolve().parents[1] / 'offdisc' / 'launcher' / 'main.c').read_text(encoding='utf-8')
        self.assertIn('#define PLAY_NO_EFFECT %d\n' % P.SPRITES, text)
        self.assertIn('#define PLAY_CONT %d\n' % P.CONTAINER, text)


if __name__ == '__main__':
    unittest.main()
