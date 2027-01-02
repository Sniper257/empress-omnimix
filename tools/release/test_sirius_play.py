import struct
import types
import unittest
from pathlib import Path
from unittest import mock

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


@unittest.skipIf(P is None, 'Pillow or numpy is not installed')
class FullCombo(unittest.TestCase):
    def test_entries_without_a_picture_do_not_end_an_animation(self):
        entry = lambda kind, what: struct.pack('<6HI2h4I', kind, what, 0, 0, 0, 60, 0, 0, 0, 0, 0, 0, 0)
        data = entry(N.SPRITE, 0) + entry(N.SPRITE, 0xffff) + entry(N.SPRITE, 1) + struct.pack('<2H', 0xffff, 0) + struct.pack('<4H2h', 0, 0, 0, 90, 320, 240) + bytes(16)
        made = N.records(data, None, ['a', 'b'])(0)
        self.assertEqual([r.what for r in made.records], ['a', 'b'])

    def test_it_has_the_arcades_pictures_in_empress_places(self):
        for number, (count, _, failed, _) in P.NOTES.items():
            native = types.SimpleNamespace(sprites=[N.Sprite(None, 0, (0, 0), (8, 8)) for _ in range(count)], animations=[N.Animation() for _ in range(failed + 1)])
            native.used, native.packed = (lambda: None), (lambda: native)
            native.image = lambda n: Image.new('RGBA', (8, 8))
            shown = [*P.SPLASH[number], P.LINE_GLOW[number]]
            native.animations[0].records = [types.SimpleNamespace(what=native.sprites[n]) for n in shown]
            asked = []
            arcade = types.SimpleNamespace(image=lambda n: asked.append(n) or Image.new('RGBA', (16, 16)), animations={'MISS': N.Animation()}, sprites={})
            tools = types.SimpleNamespace(halved=lambda *_: None, centred=lambda image, size: image, screens=types.SimpleNamespace(trimmed=lambda *_: None))
            with mock.patch.object(P, 'sign', lambda _: None), mock.patch.object(P, 'undotted', lambda image: image):
                P.signs(number, native, arcade, tools)
            self.assertEqual(asked, [*P.SPLASH[number].values()])
            self.assertEqual([native.sprites.index(r.what) for r in native.animations[0].records], shown[:-1])
            self.assertTrue(all(native.sprites[n].image.size == (8, 8) for n in P.SPLASH[number]))

    def test_the_plate_and_digits_go_into_free_room(self):
        plate = Image.new('RGBA', P.PLATE_SIZE)
        plate.putdata([(y // 4, y // 4, y // 4, 255) for y in range(321) for _ in range(144)])
        digit = Image.new('RGBA', P.DIGIT, (255, 255, 255, 255))
        picture = lambda name: plate if name == 'LIFT' else digit
        for number in P.PLATE:
            wanted = P.PLATE[number] + P.DIGITS[number]
            native = N.Native.__new__(N.Native)
            art = Image.effect_noise((200, 300), 90).convert('RGBA')
            native.sprites = [N.Sprite(Image.new('RGBA', (1, 1))) for _ in range(max(wanted) + 1)] + [N.Sprite(art)]
            native.animations, native.more, native.lent, native.palettes, native.tuck = [], b'', (), {}, None
            size = [(512, 512)]
            with mock.patch.object(N, 'sheets_for', lambda new, **_: [(size[0], [(k % 250, 400 + 2 * (k // 250)) for k in range(len(new) - 1)] + [(0, 0)], new)]):
                plain = native.packed()
                P.covered(number, native, picture, 'LIFT', ('W%d', 'G%d'))
                made = native.packed()
            before, after = N.Native(plain), N.Native(made)
            self.assertEqual(before.file.sizes, after.file.sizes)
            self.assertEqual([after.sprites[n].size for n in wanted], [P.PLATE_PART] * 6 + [(60, 8)] * 2)
            self.assertLessEqual(abs(after.image(P.PLATE[number][3]).getpixel((40, 20))[0] - (3 * 51 + 20) // 4), 4)
            self.assertEqual(after.image(P.DIGITS[number][0]).getpixel((3, 3)), (255, 255, 255, 255))
            old, new = before.image(len(before.sprites) - 1), after.image(len(after.sprites) - 1)
            self.assertLess(sum(abs(a - b) for a, b in zip(old.convert('L').tobytes(), new.convert('L').tobytes())) / (200 * 300), 3)

    def test_without_room_the_container_stays_as_it_is(self):
        with mock.patch.object(N, 'rooms', lambda taken, size: []):
            self.test_it_has_the_arcades_pictures_in_empress_places()

    def test_the_game_knows_the_numbers(self):
        text = (Path(__file__).resolve().parents[1] / 'offdisc' / 'arcade_covers.c').read_text(encoding='utf-8')
        self.assertIn('{{%s},{%s}}' % tuple(','.join(map(str, P.PLATE[n] + P.DIGITS[n])) for n in (146, 109)), text)


if __name__ == '__main__':
    unittest.main()
