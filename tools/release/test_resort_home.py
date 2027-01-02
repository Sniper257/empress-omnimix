"""The home version's screens in Resort Anthem's look: colours, lettering, lights, and the pictures and packs that go with them."""
import re
import tempfile
import unittest
from pathlib import Path
from unittest import mock

try:
    import numpy as np
    from PIL import Image
    import resort_gallery as G
    import sirius_gallery
    import resort_home as H
    import resort_items as I
    import resort_messages as W
    import resort_screens as R
except ImportError:
    H = None

OFFDISC = Path(__file__).resolve().parents[1] / 'offdisc'


@unittest.skipIf(H is None, 'Pillow or numpy is not installed')
class Home(unittest.TestCase):
    def test_no_purple_or_pink_of_empresss_is_left(self):
        import colorsys
        colours = [(*(round(255 * c) for c in colorsys.hsv_to_rgb(h / 360, s, v)), 255) for h in range(270, 345, 5) for s in (.5, .8, 1) for v in (.4, .7, 1)]
        for r, g, b, a in H.own_colours(np.array(colours, np.uint8)).tolist():
            h, s, _ = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
            self.assertTrue(s < .1 or h * 360 < 60, (r, g, b))
            self.assertEqual(a, 255)
        plain = np.array([(0, 0, 0, 0), (255, 255, 255, 255), (128, 128, 128, 90), (255, 160, 0, 255)], np.uint8)
        self.assertEqual(H.own_colours(plain.copy())[[0, 1, 3]].tolist(), plain[[0, 1, 3]].tolist())

    def test_the_rings_greys_stay_as_she_has_them(self):
        greys = np.array([(v, v, v + 1 + v // 24, 255) for v in range(16, 200)], np.uint8)     # as dark blue as her letters' edges
        self.assertTrue((H.own_colours(greys.copy()) != greys).any())
        native = mock.Mock(palettes={0: H.own_colours}, sprites=[mock.Mock(image=None) for _ in range(300)])
        native.image = lambda n: Image.fromarray(native.palettes.get(0, lambda c: c)(greys.copy())[None])
        H.kept_hers(native, *H.STATISTICS_RING)
        for n in H.STATISTICS_RING:
            self.assertEqual(np.asarray(native.sprites[n].image)[0].tolist(), greys.tolist())
        self.assertIsNone(native.sprites[7].image)
        self.assertEqual(list(native.palettes), [0])

    def test_black_words_have_no_edge(self):
        word = Image.new('RGBA', (20, 9))
        word.paste((0, 0, 0, 255), (2, 1, 18, 8))
        word.paste((255, 255, 255, 255), (4, 3, 16, 6))
        out = H.inked(word)
        self.assertEqual([out.getpixel(p) for p in ((10, 4), (2, 1), (0, 0))], [(0, 0, 0, 255), (0, 0, 0, 0), (0, 0, 0, 0)])

    def test_a_light_goes_round_its_box_and_fades_before_the_pictures_edge(self):
        inside = 20, 16, 180, 60
        out = H.light((200, 76), inside).convert('L')
        self.assertEqual(out.getpixel((100, 38)), 0)
        self.assertGreater(min(out.getpixel((100, inside[1] - 3)), out.getpixel((100, inside[3] + 1)), out.getpixel((inside[0] - 3, 38)), out.getpixel((inside[2] + 1, 38))), 90)
        self.assertLess(max(max(out.crop(b).getextrema()) for b in ((0, 0, 200, 1), (0, 75, 200, 76), (0, 0, 1, 76), (199, 0, 200, 76))), 24)

    def test_the_builder_has_its_modules_and_every_screen_once(self):
        pack = Path(H.__file__).with_name('pack_release.py').read_text(encoding='utf-8')
        for name in 'home', 'customize', 'gallery', 'messages', 'items':
            self.assertEqual(pack.count("'resort_%s.py'" % name), 1)
        others = {W.MESSAGES, *W.WINDOWS, G.CONTAINER, W.sirius_warning.CONTAINER}
        self.assertFalse(others & set(H.BUILD))
        source = (OFFDISC / 'launcher' / 'main.c').read_text(encoding='utf-8')
        self.assertLess(max({*H.BUILD, *others}), int(re.search(r'#define CONTAINERS (\d+)', source)[1]))

    def test_the_messages_name_this_game_and_keep_their_small_lettering(self):
        import lincle_screens
        import resort_screens
        import sirius_traces
        for arts, name in (resort_screens.Arts, 'RESORT ANTHEM'), (lincle_screens.Arts, 'LINCLE'):
            self.assertIn(name, arts.named)
            for c in set(arts.named) - set(sirius_traces.CUT):
                self.assertTrue(c == ' ' or sirius_traces.letter(c).getbbox(), c)
        words = Image.new('L', (200, 300))
        words.paste(255, (20, 20, 21, 100))                     # a thin letter of the heading
        words.paste(255, (20, 200, 120, 220))
        words.putpixel((180, 210), 255)
        out = W.whole(words)
        self.assertEqual([out.getpixel(p) for p in ((20, 60), (60, 210), (180, 210))], [255, 255, 0])

    def test_the_makers_logos_are_the_arcades_flatter_for_a_wide_television(self):
        class Native:
            sprites = [mock.Mock() for _ in range(5)]
            packed = staticmethod(lambda: b'')

        def image(name):
            out = Image.new('RGBA', (640, 480), (255, 255, 255, 255))
            out.paste((150, 0, 20, 255), (100, 200, 540, 280))
            return out
        W.logos(Native, lambda file: mock.Mock(image=image))
        for n in (0, 2):
            plain, wide = (Native.sprites[n + k].image.convert('L').point(lambda v: 255 * (v < 200)).getbbox() for k in (0, 1))
            self.assertEqual((plain, wide), ((100, 200, 540, 280), (100, 210, 540, 270)))
        self.assertNotIsInstance(Native.sprites[4].image, Image.Image)              # the page between them


@unittest.skipIf(H is None, 'Pillow or numpy is not installed')
class Gallery(unittest.TestCase):
    def test_it_has_fifty_pictures_in_the_runtimes_order(self):
        shades = {}

        class Art:
            def __init__(self, file):
                self.file = file

            def image(self, name):
                shade = shades.setdefault((self.file, name), len(shades) + 1)
                return Image.new('RGBA', (1000 if (self.file, name) == G.SUNSET else 640, 240 if self.file.startswith('st_') else 480), (shade, shade, shade, 255))
        with mock.patch.object(H, 'title_picture', lambda arts: Image.new('RGBA', (640, 480), (200, 0, 0, 255))):
            files, places = G.pictures(Art)
        c = (OFFDISC / 'songdb.h').read_text(encoding='utf-8')
        number = lambda name: int(re.search(r'#define %s (\d+)' % name, c)[1])
        self.assertEqual((len(files), len(places)), (number('GALLERY_FILES'), number('GALLERY_PLACES')))
        self.assertEqual({image.size for image in files + places}, {(640, 480)})
        shade = lambda image: image.convert('RGB').getpixel((320, 240))[0]
        self.assertEqual([shade(places[n]) for n in range(3)], [shades[name] for name in G.RESULTS])
        self.assertEqual((shade(places[3]), shade(places[4]), shade(places[10])), (200, shades[G.SUNSET], shades[G.BOSS]))
        self.assertEqual([shade(p) for p in places[40:]], [shades[name] for name in G.STORY])
        self.assertEqual([shade(p) for p in files], [shade(p) for p in places[3:11] + places[40:]])

    def test_ten_columns_stand_inside_the_window(self):
        columns = (len(sirius_gallery.EMPRESS) + sirius_gallery.MORE) // 5
        last = G.LIST_AT[0] + ((columns - 1) * sirius_gallery.COLUMN + sirius_gallery.THUMB[0]) * G.SMALLER // 100
        self.assertTrue(G.WINDOW[0] + 12 < G.LIST_AT[0] and last < G.WINDOW[2] - 12, last)

    def test_the_results_are_the_containers_that_the_runtime_opens(self):
        c = (OFFDISC / 'gallery.c').read_text(encoding='utf-8')
        opened = [int(n) for n in re.search(r'resort\[GALLERY_TITLE\] = \{([^}]+)\}', c)[1].split(',')]
        self.assertEqual([R.WHOLE[n] for n in opened], list(G.RESULTS))


@unittest.skipIf(H is None, 'Pillow or numpy is not installed')
class Items(unittest.TestCase):
    def test_the_packs_stand_beside_those_of_others(self):
        import sirius_items
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / sirius_items.X.CATALOG
            path.parent.mkdir(parents=True)
            path.write_text('MMCA1\n1 62 1 0 0 %ssirius_1_62-0.bin SIRIUS\n' % sirius_items.X.COMPILED, encoding='utf-8')
            for data in b'one', b'two':
                sirius_items.catalogued(d, I.MARK, [(1, I.PACK, 'RESORT ANTHEM 1', (data, 1, (0, 0)))])
            lines = path.read_text(encoding='utf-8').splitlines()
            self.assertEqual((len(lines), len(list((Path(d) / sirius_items.X.COMPILED).glob(I.MARK + '*')))), (3, 1))
            self.assertTrue(any('sirius_' in l for l in lines))

    def test_the_words_of_free_stand_in_the_middle_of_their_boxes(self):
        from types import SimpleNamespace as Some
        import native_anim as N
        sprites = [Some(size=(79, 17)) for _ in range(114)]
        made = lambda kind, what, pivot, x, y: N.Record(kind, what, 2, 0, 180, pivot, [[(0, x, y, 0)], [], [], []])
        word, light, side = made(N.SPRITE, sprites[88], (40, 8), 55, 24), made(N.CALLBACK, 38, (51, 26), 51, 26), made(N.CALLBACK, 24, (14, 8), 28, 13)
        H.free_words(Some(sprites=sprites, animations=[Some(records=[word, light]), Some(records=[side, made(N.CALLBACK, 26, (60, 14), 60, 14)])]))
        self.assertEqual(word.keys[0], [(0, 52, 25, 0)])                # 12 to 91 of 103, 17 to 34 of 52
        self.assertEqual(side.keys[0], [(0, 24, 13, 0)])


if __name__ == '__main__':
    unittest.main()
