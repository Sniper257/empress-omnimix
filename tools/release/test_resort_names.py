import re
import struct
import unittest
from pathlib import Path
from unittest import mock

try:
    import numpy as np
    from PIL import Image
    import resort_names as N
    import sirius_names
    import text_native
except ImportError:
    N = None

LAUNCHER = Path(__file__).resolve().parents[1] / 'offdisc' / 'launcher' / 'main.c'


def word(count):
    """`count` letters, light bodies whose dark edges touch."""
    image = Image.new('RGBA', (4 + 10 * count, 14))
    for n in range(count):
        image.paste((0, 0, 40, 255), (2 + 10 * n, 1, 12 + 10 * n, 13))
    for n in range(count):
        image.paste((255, 255, 255 - n, 255), (4 + 10 * n, 3, 10 + 10 * n, 11))
    return image


@unittest.skipIf(N is None, 'Pillow or numpy is not installed')
class Names(unittest.TestCase):
    def test_every_style_and_old_version_have_both(self):
        words = {picture: of for kind in N.KINDS for sources in N.SET[kind] for picture, of, _ in sources}

        class Art:
            def image(self, name):
                return word(len(words.get(name, 'ABC')))
        art = Art()
        with mock.patch.object(N, 'sort_by_style', lambda originals, arts: (word(3), word(5))):
            made = N.made(lambda name: art, {})
        orders = [made.pop(name) for name in N.arcade_style.SORT_FILES]
        self.assertEqual([struct.unpack_from('<3H', o, 4) for o in orders], [(34, 14, N.OWN), (54, 14, N.OWN)])
        self.assertEqual(set(made), {sirius_names.FILE % (style, kind) for style in (*N.STYLES, N.OLD) for kind in N.KINDS})
        colours = {}
        for name, data in made.items():
            w, h, sheet, clear, _ = struct.unpack_from('<3H2B', data, 4)
            self.assertEqual((sheet, len(data)), (N.OWN, 12 + w * h + 1024))
            self.assertEqual(np.frombuffer(data[-1024:], np.uint8).reshape(256, 4)[text_native.swizzle(clear)][3], 0)
            self.assertEqual(data[12], clear)                       # a picture's corner
            colours.setdefault(name.rsplit('_', 1)[1], set()).add(data[-1024:])
        self.assertEqual([len(c) for c in colours.values()], [1, 1])       # one set of colours: one sheet for the launcher

    def test_a_letter_comes_without_its_neighbours(self):
        self.assertEqual({i.size for i in N.letters(word(3), 'ABC', 2).values()}, {(10, 14)})
        with self.assertRaises(ValueError):
            N.letters(word(3), 'AB', 2)

    def test_the_launcher_has_room_for_the_names_of_all_song_selects(self):
        source = LAUNCHER.read_text(encoding='utf-8')
        room = int(re.search(r'static int badges_build\(void\)\n\{.*?path\[(\d+)\]', source, re.S)[1])
        self.assertGreater(room, len('skins/menus/resort_anthem/303party17.if'))


if __name__ == '__main__':
    unittest.main()
