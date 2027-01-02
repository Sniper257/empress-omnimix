#!/usr/bin/env python3
"""NOTES and FULL COMBO in CUSTOMIZE: letters, notes, and that the launcher and the runtime count as the maker does."""
import re
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
OFFDISC = HERE.parent / 'offdisc'
sys.path.insert(0, str(HERE))
import note_choices as C  # noqa: E402


class Choices(unittest.TestCase):
    def test_counts_are_the_runtimes(self):
        for header in 'songdb.h', 'launcher/songdb.h':
            numbers = dict(re.findall(r'#define (LINCLE_COMBOS|NOTE_KINDS) (\d+)', (OFFDISC / header).read_text(encoding='utf-8')))
            self.assertEqual((int(numbers['LINCLE_COMBOS']), int(numbers['NOTE_KINDS'])), (len(C.COMBOS) - 1, C.KINDS))
        runtime = (OFFDISC / 'custom_choices.c').read_text(encoding='utf-8')
        self.assertIn('2 * ch_count[row] + 3u', runtime)        # a category's icons and as many small names, its name, two sentences

    def test_the_launcher_names_the_runtimes_calls_in_their_order(self):
        order = re.search(r"'ch_' \+ n\] for n in \((.+?)\)", (OFFDISC / 'build_vdisc.py').read_text(encoding='utf-8'))[1]
        names = re.search(r'enum \{ (ICON, .+?) \};', (OFFDISC / 'launcher' / 'main.c').read_text(encoding='utf-8'))[1]
        self.assertEqual([n.strip(" '").removesuffix('_hook').upper() for n in order.split(',')], names.split(', '))

    def test_notes_keep_their_ends(self):
        from PIL import Image
        short = Image.frombytes('L', (6, 1), bytes((9, 8, 1, 1, 7, 6))).resize((6, 6)).convert('RGBA')
        self.assertEqual([C.longer(short, 10).getpixel((x, 3))[0] for x in range(10)], [9, 8, 1, 1, 1, 1, 1, 1, 7, 6])

    def test_words_are_set_from_the_games_letters(self):
        from PIL import Image
        native = SimpleNamespace(image=lambda n: Image.new('RGBA', (140, 14), (n - 600, 0, 0, 255)), sprites={n: SimpleNamespace(size=(140, 14)) for n in range(600, 630)})
        self.assertEqual([C.word(native, 'NOTES', small).size[0] for small in (False, True)], [70, 9 + 9 + 8 + 8 + 9 + 4])
        self.assertEqual(C.word(native, 'FULL COMBO', False).size[0], 9 * 14 + 6)
        self.assertEqual(C.word(native, 'DELLAR SHOP', False).size[0], 10 * 14 + 6)
        self.assertEqual(C.word(native, 'FULL COMBO 10', True).size[0], 100)            # the next label begins after 102

    def test_digits_are_strokes_of_the_small_letters(self):
        from PIL import Image
        stroke = Image.new('RGBA', (2, 10))
        stroke.paste((128, 128, 128, 255), (0, 2, 2, 10))       # Resort Anthem's stand lower
        shown = {n: C.digit(stroke, C.BARS[n]).getchannel('A').point(lambda v: v // 255).tobytes() for n in C.BARS}
        self.assertEqual(len(set(shown.values())), 10)
        self.assertEqual(len(shown['1']), 20)
        rows = [shown['4'][6 * y:6 * y + 6] for y in range(10)]
        self.assertEqual(rows, [bytes(6)] * 2 + [b'\1\1\0\0\1\1'] * 3 + [b'\1' * 6] * 2 + [b'\0\0\0\0\1\1'] * 3)
        self.assertEqual(shown['0'][12:18], b'\0\1\1\1\1\0')

    def test_without_the_folder_there_is_no_choice(self):
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder) / 'skins/menus/sirius' / C.FOLDER
            out.mkdir(parents=True)
            (out / C.NUMBERS).write_text('1 2 3 4 old')
            self.assertFalse(C.build(None, folder, 'sirius', 'SIRIUS'))
            self.assertEqual(list(out.iterdir()), [])


if __name__ == '__main__':
    unittest.main()
