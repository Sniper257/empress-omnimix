import re
import tempfile
import unittest
from pathlib import Path
from unittest import mock

try:
    from PIL import Image
    import resort_letters
    import resort_menus as R
    import sirius_menus as M
except ImportError:
    R = None

TOOLS = Path(__file__).resolve().parents[1]


@unittest.skipIf(R is None, 'Pillow or numpy is not installed')
class ResortMenus(unittest.TestCase):
    def test_story_has_the_arcades_files_as_the_other_screens(self):
        asked = []
        with tempfile.TemporaryDirectory() as d, mock.patch.object(R, 'resort_story') as story, mock.patch.object(R, 'resort_story_play') as play, mock.patch.object(R, 'N'):
            sys = Path(d) / 'graph_data' / 'sys'
            sys.mkdir(parents=True)
            (sys / 'st_c1.bin').write_bytes(b'')
            story.made.side_effect = lambda mould, arts, *_: asked.append(arts) or {}
            play.made.return_value = {}
            originals = mock.MagicMock()
            self.assertEqual(R.story(originals, Path(d), None, None, print), {})
            self.assertIsInstance(asked[0], R.screens.Arts)
            self.assertEqual([name for name in ('st_c1', 'st_c2') if asked[0].there(name)], ['st_c1'])

    def test_another_arcade_or_a_broken_file_makes_nothing(self):
        said = []
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            self.assertFalse(R.build(d, d, said.append))
            with mock.patch('arcade_import.older_graphics', lambda _: d), mock.patch.object(M, 'own_containers', lambda _, numbers: dict.fromkeys(numbers, b'')):
                self.assertFalse(R.build(d, d, said.append))
                for f in R.FILES:
                    (d / f).write_bytes(bytes(64))
                self.assertTrue(R.build(d, d, said.append))
            self.assertTrue(len(said) == 1 and said[0].startswith('resort anthem menus: skipped'), said)
            self.assertFalse((d / R.OUT).exists())

    def test_the_scroll_marker_is_on_the_drawn_track(self):
        """songdb.S's multiplication against the circle."""
        s = (TOOLS / 'offdisc' / 'songdb.S').read_text(encoding='utf-8')
        body = s[s.index('scroll_marker_hook:\n'):]
        middle, factor, left = (int(re.search(p, body)[1]) for p in (r'11 - (\d+)', r'li \$3, (\d{3})', r'\$2, (\d+) - 8'))
        for y in range(middle - 180, middle + 181):
            square = (y - middle) ** 2
            off = (square + (square * factor >> 16) ** 2) * factor >> 16
            self.assertLess(abs(off - (313 - (313 ** 2 - square) ** .5)), 2, y)
        self.assertEqual(left, 602)


    def test_a_folders_bar_is_the_arcades_with_empresss_lettering(self):
        own, bar = Image.new('RGBA', (282, 28), (0, 90, 200, 255)), Image.new('RGBA', (284, 34), (200, 0, 0, 255))
        own.paste((255, 255, 255, 255), (16, 8, 250, 20))       # as long as they get
        bar.paste((9, 9, 9, 255), (0, 0, 5, 34))                # its left end
        bar.paste((0, 255, 0, 255), (20, 8, 240, 20))           # the arcade's own words
        out = R.folder_bar(own, bar)
        self.assertEqual([out.getpixel(p)[:3] for p in ((2, 14), (14, 14), (30, 14), (249, 9), (30, 2), (270, 14))],
                         [(9, 9, 9), (200, 0, 0), (255,) * 3, (255,) * 3, (200, 0, 0), (200, 0, 0)])

    def test_every_folder_of_the_game_gets_a_bar(self):
        self.assertEqual(sorted(R.FOLDERS), list(range(22, 55)))
        self.assertEqual(set(R.LAMPS) | {6, 7, 11, 12, 17, 18}, set(range(1, 20)))      # those are LEGGENDARIA's (badges.h)

    def test_a_text_of_hers_is_white_with_a_black_edge(self):
        own = Image.new('RGBA', (100, 51))
        for y in resort_letters.LINES:
            own.paste((40, 0, 60, 255), (8, y + 2, 32, y + 22))
            own.paste((255, 195, 240, 255), (10, y + 4, 30, y + 20))
        made = resort_letters.plain(own)
        self.assertEqual([made.getpixel((17, 10 + n * resort_letters.PITCH)) for n in (0, 1)], [(255, 255, 255, 255)] * 2)
        r, g, b, a = made.split()
        self.assertEqual((r.tobytes(), g.tobytes()), (g.tobytes(), b.tobytes()))
        self.assertTrue(any(light < 60 and full > 200 for light, full in zip(r.tobytes(), a.tobytes())))


if __name__ == '__main__':
    unittest.main()
