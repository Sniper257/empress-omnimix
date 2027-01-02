import re
import struct
import tempfile
import unittest
from unittest import mock
from pathlib import Path

try:
    from PIL import Image
    import numpy as np
    import explosion_packs as X
    import native_anim as N
    import lincle_menus as L
    import resort_menus as R
    import sirius_menus as M
    import text_native as T
    from test_explosion_packs import frames
except ImportError:
    M = None

TOOLS = Path(__file__).resolve().parents[1]


@unittest.skipIf(M is None, 'Pillow or numpy is not installed')
class Setup(unittest.TestCase):
    def test_a_warnings_orange_turns_blue_and_the_rest_stays(self):
        import sirius_setup
        colours = np.array([(255, 80, 0, 255), (128, 40, 0, 255), (255, 255, 255, 255), (0, 0, 0, 255), (90, 90, 90, 40)], np.uint8)
        out = sirius_setup.note(colours)
        self.assertEqual(out[0].tolist(), [*sirius_setup.NOTE, 255])
        self.assertTrue(out[1, 2] > out[1, 1] > out[1, 0])
        self.assertEqual(out[2:].tolist(), colours[2:].tolist())

    def test_the_arcades_folders_are_read_and_watched(self):
        import sirius_customize
        import sirius_screens
        import sirius_setup
        self.assertTrue({sirius_setup.FOLDER, sirius_setup.FRAME, *sirius_customize.FOLDERS} <= {*sirius_screens.FOLDERS, M.PLAY})
        self.assertIn("'sirius_setup.py'", (TOOLS / 'release' / 'pack_release.py').read_text(encoding='utf-8'))


@unittest.skipIf(M is None, 'Pillow or numpy is not installed')
class NativeAnimations(unittest.TestCase):
    def data_of(self):
        return X.container([[(X.trimmed(frames()[:4], (20, 20)), (20, 20), 1)]])

    def setUp(self):
        self.data = self.data_of()

    def test_a_container_comes_back_the_same(self):
        before, after = N.Native(self.data), N.Native(N.Native(self.data).packed())
        self.assertEqual(len(before.sprites), len(after.sprites))
        for n in range(len(before.sprites)):
            self.assertEqual(before.image(n).tobytes(), after.image(n).tobytes())
        place = {id(s): n for s in (before.sprites, after.sprites) for n, s in enumerate(s)}
        told = lambda c: [(a.length, a.middle, [(r.kind, place[id(r.what)], r.blend, r.start, r.end, r.pivot, r.keys) for r in a.records])
                          for a in c.animations]
        self.assertEqual(told(before), told(after))

    def test_a_picture_painted_in_its_place(self):
        native = N.Native(self.data)
        size, others = native.image(0).size, [native.image(n).tobytes() for n in range(1, len(native.sprites))]
        plain = Image.new('RGBA', size, (250, 10, 20, 255))
        again = N.Native(N.repainted(self.data, lambda colours: colours, {0: plain}, ()))
        self.assertEqual(again.image(0).tobytes(), plain.tobytes())
        self.assertEqual([again.image(n).tobytes() for n in range(1, len(again.sprites))], others)
        with self.assertRaises(ValueError):
            N.repainted(self.data, None, {0: Image.new('RGBA', (1, 1))}, ())

    def test_a_new_picture_and_a_new_sprite(self):
        native = N.Native(self.data)
        others = [native.image(n).tobytes() for n in range(1, len(native.sprites))]
        native.sprites[0].image = Image.new('RGBA', (30, 9), (250, 10, 20, 255))
        added = N.Sprite(Image.new('RGBA', (5, 6), (1, 200, 3, 255)))
        count = len(native.sprites)
        native.animations[0].records.append(M.still(added, 100, 50, alpha=((0, 100),)))
        again = N.Native(native.packed())
        self.assertEqual(again.image(0).tobytes(), Image.new('RGBA', (30, 9), (250, 10, 20, 255)).tobytes())
        self.assertEqual([again.image(n).tobytes() for n in range(1, count)], others)
        shown = again.animations[0].records[-1]
        self.assertEqual((shown.keys[0], shown.keys[2], again.image(shown.what).getpixel((2, 2))),
                         ([(0, 100, 50, 0)], [(0, 100)], (1, 200, 3, 255)))
        for w, h in T.Container(native.packed()).sizes:                         # the game uploads whole pages only
            self.assertEqual((w % 128, h % 64), (0, 0))

    def test_a_sheet_that_lost_its_pictures_gets_smaller(self):
        native = N.Native(self.data)
        big = [N.Sprite(Image.effect_noise((300, 200), 90).convert('RGBA')), N.Sprite(Image.new('RGBA', (40, 30), (9, 200, 30, 255)))]
        for n, s in enumerate(big):
            native.animations[0].records.append(M.still(s, 10 * n, 0))
        whole = N.Native(native.packed())
        sheet = whole.sprites[-2].sheet
        self.assertEqual((whole.shrunk(sheet), whole.sprites[-1].sheet), (None, sheet))    # nothing to win yet
        kept = [whole.image(s).tobytes() for s in whole.sprites]
        gone = whole.sprites[-2]
        gone.image, gone.sheet = Image.new('RGBA', (4, 4), (1, 2, 3, 255)), None
        small = N.Native(whole.packed())
        self.assertEqual([small.image(s).tobytes() for s in small.sprites[:-2] + small.sprites[-1:]], kept[:-2] + kept[-1:])
        self.assertLess(sum(w * h for w, h in small.file.sizes), sum(w * h for w, h in whole.file.sizes) - N.WORTH)
        for w, h in small.file.sizes:
            self.assertEqual((w % 128, h % 64), (0, 0))

    def test_a_lent_sheet_keeps_its_number(self):
        raw = N.Native(self.data).file.chunk(1)
        native = N.Native(self.data)
        native.lent = 0,
        native.animations[0].records.append(M.still(N.Sprite(Image.new('RGBA', (5, 6), (1, 200, 3, 255))), 100, 50))
        self.assertEqual(T.Container(native.packed()).chunk(1), raw)
        for s in native.sprites:
            s.image = native.image(s)
        colours = T.Container(native.packed())                          # all its pictures gone: only the colours stay
        self.assertEqual((colours.sizes[0], colours.chunk(1)[:1024]), (N.LEAST, raw[:1024]))

    def test_many_colours_become_the_nearest_of_256(self):
        rng = np.random.default_rng(1)
        pixels = rng.integers(0, 256, (4000, 4), np.uint8)
        pixels[:100, 3] = 0
        colours, index = N.quantized(pixels)
        self.assertEqual(colours.shape, (256, 4))
        self.assertTrue((colours[index[:100], 3] == 0).all())


@unittest.skipIf(M is None, 'Pillow or numpy is not installed')
class SiriusMenus(unittest.TestCase):
    def test_anothers_numbers_keep_their_pink(self):
        import sirius_rest
        for container, first in ((296, 236), (457, 167), (304, 246)):
            self.assertLessEqual({*range(first, first + 10)}, {*sirius_rest.ART[container].own}, container)

    def test_one_player_has_one_plate_at_the_left(self):
        """EMPRESS dims the plate of the side nobody is on and names a 2P-side player at the right; the arcade does neither."""
        import types
        import native_anim as N
        import sirius_menus as M
        S = [types.SimpleNamespace(image=n) for n in range(46)]
        at = lambda kind, what, x: N.Record(kind, what, 0, 0, 60, (0, 0), [[(12, x, 515, 0)], [], [], []])
        left, right = (lambda s: at(N.SPRITE, S[s], 129)), (lambda s: at(N.SPRITE, S[s], 510))
        name1, name2 = at(N.CALLBACK, 29, 171), at(N.CALLBACK, 30, 472)
        A = {18: [name1, right(41), left(44)], 19: [name1, name2, left(44), right(45)], 20: [name2, left(40), right(45)],
             21: [name2, name1, right(43), left(42)]}
        A = {n: types.SimpleNamespace(records=r) for n, r in A.items()}
        M.one_plate(A.values(), S, range(40, 46), 40, 43, (44, 45))
        number = {id(x): n for n, x in enumerate(S)}
        shown = {n: [(r.what if r.kind == N.CALLBACK else number[id(r.what)], r.keys[0][0][1]) for r in a.records] for n, a in A.items()}
        self.assertEqual(shown, {18: [(29, 171), (44, 129)], 19: [(29, 171), (30, 472), (44, 129), (45, 510)],
                                 20: [(30, 171), (40, 129)], 21: [(29, 171), (42, 129)]})

    def test_only_the_pinks_change(self):
        colours = np.array([(255, 0, 200, 9), (200, 200, 200, 8), (0, 200, 0, 7), (255, 190, 0, 6)], np.uint8)
        out = M.blue(colours)
        self.assertGreater(int(out[0, 2]), int(out[0, 0]) + 100)
        self.assertEqual((out[1:].tolist(), out[0, 3]), (colours[1:].tolist(), 9))

    def test_our_lettering_fits_its_box(self):
        self.assertEqual(set('LEGGENDARIA'), set(M.LETTERS))
        self.assertLessEqual(M.lettering('LEGGENDARIA', (255,) * 3, M.GLOW).width, M.BOX)

    def test_another_arcade_or_a_broken_file_makes_nothing(self):
        said = []
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            source = d / 'sys' / 'mselect'
            source.mkdir(parents=True)
            (d / 'sys' / 'gmframe0').mkdir()
            (d / 'sys' / 'gmframe0' / '0.gcz').write_bytes(b'')
            self.assertFalse(M.build(d, d, said.append))
            (source / 'system.idx').write_bytes(bytes(64))
            self.assertFalse(M.build(d, d, said.append))
            (source / 'system.idx').write_bytes(bytes(64) + b'\0DE_17\0' + bytes(64))
            with mock.patch.object(M, 'own_containers', lambda _, numbers: dict.fromkeys(numbers, b'')):
                self.assertTrue(M.build(d, d, said.append))
            self.assertTrue(said.pop().startswith('sirius menus: skipped'))
            self.assertTrue(said and all(re.match(r'\[\d+/\d+\] ', line) for line in said), said)
            self.assertFalse((d / M.OUT).exists())

    def test_own_containers_are_found_through_the_games_table(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            (d / 'EMPRESS').mkdir()
            exe, lines = bytearray(0x140000), []
            for i, n in enumerate(M.CONTAINERS):
                struct.pack_into('<4I', exe, M.ENTRIES - 0x100000 + 0x80 + n * 16, n, 10 * i, 1, 0)
                lines.append('E %d 1 2 c%d' % (M.DATA1 + 10 * i, n))
                (d / ('c%d' % n)).write_bytes(b'%02d' % i)
            (d / 'EMPRESS' / 'SLPM_552.21').write_bytes(exe)
            (d / 'EMPRESS' / 'base.txt').write_text('\n'.join(lines))
            self.assertEqual(M.own_containers(d), {0: b'00', 302: b'01', 303: b'02', 461: b'03'})

    def test_the_runtime_and_the_launcher_agree(self):
        c = (TOOLS / 'offdisc' / 'select_badges.c').read_text(encoding='utf-8')
        number = lambda name: int(re.search(r'#define %s \(?(?:LOOK_SPRITE\+)?(\d+)' % name, c)[1])
        self.assertEqual((number('LOOK_LEVELS'), number('LOOK_DECIDE'), number('LOOK_PITCH')), (M.FIRST_NEW, M.DECIDE, M.PITCH))
        self.assertEqual(number('LOOK_PANEL'), M.PANEL_DRAW)
        self.assertEqual([M.DECIDED[n] for n in (1, 2, 3)], [number('LOOK_TEXT') + n for n in range(3)])
        self.assertLessEqual(M.FIRST + 3 * M.PITCH + M.BOX + 9, M.RIGHT)
        plates = [int(n) for n in re.search(r'plate\[7\]=\{([\d,]+)', c)[1].split(',')]
        self.assertEqual([M.PLATES.get(n, 'LEGGENDARIA') for n in plates], ['NORMAL', 'HYPER', 'ANOTHER', 'LEGGENDARIA', 'VERY_EASY', 'EASY', 'HARD'])
        launcher = (TOOLS / 'offdisc' / 'launcher' / 'main.c').read_text(encoding='utf-8')
        folders = re.findall(r'"(\w*)"', re.search(r'LOOK_DIR\[\] = \{(.+?)\}', launcher)[1])
        self.assertEqual(['skins/menus/' + f for f in folders[1:4]], [M.OUT, R.OUT, L.OUT])
        for file in '%d%s.if', '%d.snd':
            self.assertIn('"skins/menus/%s/' + file + '"', launcher)
        self.assertIn('"skins/menus/%%s/%s"' % (M.PS2 % 303), launcher)
        self.assertEqual(M.PS2, '%dps2.if')
        self.assertIn('{ "%s", "%s" }' % (M.ACCURATE_RESULT, M.ACCURATE_PARTY), launcher)
        self.assertIn('"skins/menus/%s/303%s%d.if"', launcher)
        self.assertIn('#define EVENT_BAR %d ' % M.EVENT_BAR, launcher)
        self.assertIn('#define EVENT_FRAMES %d ' % (len(M.EVENT_VERSIONS) + 1), (TOOLS / 'offdisc' / 'songdb.h').read_text())
        self.assertLess(max(M.screens.NUMBERS), int(re.search(r'#define CONTAINERS (\d+)', launcher)[1]))
        files = re.search(r'LOOK_FILES\[\] = \{(.+?)/\*', launcher)[1].strip(' ,').replace('JINGLE_FILE', '2').replace('MUSIC_FILE', '44')
        self.assertEqual({int(n) for n in files.split(',')}, set(M.sounds.FILES))
        build = [launcher.index(step) for step in ('if (catalog_finish())', '\n    menu_parts();', 'if (course_build()', '\n    catalog_free();',
                                                    'if (sound_files())', 'if (home_lists() || badges_build() || accurate_files() || gallery_places() || event_sounds() || party_files() || modes_build() || rivals_build() || kingdom_files() || qpro_files() || (home && customize_rows(0)) || popup_files() || behind_files() || save_icon() || films() || title_marks())')]
        self.assertEqual(build, sorted(build), 'the list of what the look has is read before its sounds and art, and the courses find their songs in the catalog')
        self.assertIn('#define FREE_MODEL %d\n' % M.sirius_club.CONTAINER, c)
        S = M.screens
        modes = re.search(r'enum \{ (MODE_STANDARD.*?), MODES,', (TOOLS / 'offdisc' / 'songdb.h').read_text(encoding='utf-8'), re.S)[1].split(',')
        self.assertEqual([len(modes), *(number(n) for n in ('MODE_PARTY_TEXT', 'MODE_BAND', 'MODE_BOXES', 'MODE_NAMES'))], [len(S.MODES), S.MODE_SPRITES, S.MODE_ANIMATIONS, S.MODE_ANIMATIONS + 1, S.MODE_ANIMATIONS + 4])
        self.assertEqual((sorted(S.WHEEL[:-1]), S.WHEEL[-1]), (sorted(S.MODES), 'PARTY'))
        self.assertEqual([S.SIZES[n][1] // 2 for n in S.SIZES], [int(n) for n in re.search(r'half\[3\]=\{([\d,]+)', c)[1].split(',')])


@unittest.skipIf(M is None, 'Pillow or numpy is not installed')
class SiriusScreens(unittest.TestCase):
    def test_a_container_in_other_colours_keeps_its_pictures(self):
        data = NativeAnimations.data_of(self)
        negative = lambda colours: 255 - colours
        old, new = T.Container(data), T.Container(N.tinted(data, negative))
        self.assertEqual(old.meta, new.meta)
        for n in range(1, len(old.chunks)):
            self.assertEqual(old.chunk(n)[1024:], new.chunk(n)[1024:])
            self.assertEqual(N.palette_of(new.chunk(n))[:, :3].tolist(), (255 - N.palette_of(old.chunk(n)))[:, :3].tolist())
        self.assertEqual(N.tinted(data, lambda colours: colours), data)

    def test_the_fast_packer_makes_the_same_bytes(self):
        import bga_codec
        rng = np.random.default_rng(2)
        for data in b'', b'a', b'ab', bytes(9000), rng.integers(0, 3, 20000, np.uint8).tobytes(), rng.integers(0, 256, 3000, np.uint8).tobytes():
            for limit in 8, 48:
                self.assertEqual(bga_codec.lzss_encode(data, limit), bga_codec.lzss_plain(data, limit))
            self.assertEqual(T.lzss(bga_codec.lzss_encode(data, 48), len(data)) if data else b'', data)

    def test_every_mode_and_heading_has_letters(self):
        letters = M.screens.L.LETTERS
        for word in [w for w in M.screens.MODES if w != 'DANI'] + list(M.screens.HEADINGS.values()):
            self.assertLessEqual(set(word), set(letters))
            self.assertEqual(M.screens.L.mask(word, 17, 1).height, 17)
        rest = M.screens.rest
        for word in [m.heading for m in rest.MENUS.values()] + [w for a in rest.ART.values() for d in (a.button, a.name, a.heading) for w in dict(d).values() if isinstance(w, str)]:
            self.assertLessEqual(set(word), set(letters), word)
        self.assertEqual(len(M.screens.MODES), len(M.screens.MODE_NAMES))
        self.assertEqual(len(M.screens.MODES), len(M.screens.MODE_LABELS))

    def test_rose_and_orange_turn_blue_and_bright_red_stays(self):
        colours = np.array([(120, 20, 24, 255), (255, 0, 0, 255), (90, 90, 90, 255)], np.uint8)
        out = M.screens.rosy(colours)
        self.assertGreater(int(out[0, 2]), int(out[0, 0]))
        self.assertEqual(out[1:].tolist(), colours[1:].tolist())

    def test_what_is_chosen_is_yellow_with_black_lettering(self):
        lit, red, photo, white = M.screens.yellow(np.array(
            [(255, 82, 0, 255), (255, 71, 71, 255), (255, 178, 184, 255), (250, 250, 250, 255)], np.uint8)).tolist()
        self.assertEqual((lit[:3], red[:3]), ([*M.screens.YELLOW],) * 2)
        self.assertEqual((photo, white), ([255, 178, 184, 255], [250, 250, 250, 255]))
        names = M.screens.lettered(np.array([(213, 113, 0, 255), (255, 194, 86, 255), (128, 128, 128, 255)], np.uint8)).tolist()
        self.assertEqual(names, [[16, 10, 0, 255], [255, 241, 86, 255], [128, 128, 128, 255]])

    def test_a_heading_fits_its_place_on_the_frame(self):
        for word in 'RIVAL', 'ORIGINAL COURSE SETTING':
            image = M.screens.L.heading(word)
            self.assertLessEqual(image.width, 262)
            self.assertEqual(image.getpixel((0, 0))[3], 0)

    def test_flourishes_are_wiped_with_the_column_beside_them(self):
        from PIL import Image
        image = Image.new('RGBA', (20, 4), (0, 0, 90, 255))
        image.paste((255, 255, 255, 255), (10, 0, 14, 4))
        self.assertEqual(M.screens.rest.wiped(image, 2, [(8, 0, 20, 4)], M).getcolors(), [(80, (0, 0, 90, 255))])

    def test_red_pictures_stay_red_where_rose_turns_blue(self):
        ring, rose = Image.new('RGBA', (20, 20), (90, 0, 0, 255)), Image.new('RGBA', (20, 20), (120, 20, 24, 255))
        ring.paste((230, 0, 0, 255), (0, 0, 20, 6))
        sprites = [N.Sprite(None, 0, (0, 0), (20, 20)), N.Sprite(None, 0, (0, 20), (20, 20))]
        native = mock.Mock(sprites=sprites, image=lambda s: ring if s is sprites[0] else rose, palettes={}, file=mock.Mock(sizes=[(128, 64)]))
        M.screens.without_rose(native, M.blue)
        self.assertEqual((sprites[0].image.getpixel((9, 9)), sprites[1].image), ((90, 0, 0, 255), None))
        self.assertGreater(native.palettes[0](np.asarray(rose)[0])[0, 2], 100)

    def test_the_progress_bars_light_loses_its_dots(self):
        import sirius_play
        light = Image.new('RGBA', (5, 5), (154, 33, 0, 255))
        light.putpixel((1, 2), (105, 106, 34, 255))
        light.putpixel((4, 4), (26, 26, 26, 255))
        out = sirius_play.undotted(light)
        self.assertEqual((out.getpixel((1, 2)), out.getpixel((4, 4)), out.getpixel((0, 0))), ((154, 33, 0, 255), (26, 5, 0, 255), (154, 33, 0, 255)))

    def test_letters_have_none_of_the_dark_edge_of_the_arcades(self):
        image = Image.new('RGBA', (4, 7), (0, 9, 75, 255))
        image.paste((200, 240, 255, 255), (0, 2, 4, 5))
        self.assertEqual(M.screens.L.gradient(image), [(200, 240, 255)] * 3)

    def test_a_box_is_see_through_between_its_lines_and_empty_outside_its_corners(self):
        box = Image.new('RGBA', (8, 6), (0, 0, 0, 255))
        box.paste((0, 200, 255, 255), (1, 0, 7, 1))
        out = M.screens.glass(box, 150)
        self.assertEqual([out.getpixel(at)[3] for at in ((0, 0), (3, 0), (0, 3), (3, 3))], [0, 255, 150, 150])

    def test_a_boxs_shape_goes_and_the_box_covers_what_is_under_it(self):
        box, shape = N.Sprite(Image.new('RGBA', (8, 8))), N.Sprite(Image.new('RGBA', (8, 8)))
        record = lambda what, blend, value: N.Record(N.SPRITE, what, blend, 0, 9, (0, 0), [[], [], [(0, value)], []])
        native = mock.Mock(sprites=[box, shape], animations=[N.Animation([record(shape, M.SUBTRACT, 25756), record(box, M.NORMAL, 25700)])])
        M.see_through(native, [0], [1])
        self.assertEqual([(r.what, r.keys[2]) for r in native.animations[0].records], [(box, [(0, 100)])])

    def test_every_result_has_the_arcades_picture(self):
        P = M.sirius_pictures
        self.assertEqual(sorted(P.CLASS), list(range(31, 67)))
        self.assertEqual({n: P.CLASS[n] for n in (31, 37, 38, 39, 48, 50, 54, 55, 65)}, {
            31: 'SP1KYU', 37: 'SP7KYU', 38: 'SPSYODAN', 39: 'SP2DAN', 48: 'SP11DAN', 50: 'DP1KYU', 54: 'DP5KYU', 55: 'DPSYODAN', 65: 'DP11DAN'})
        self.assertFalse(set(P.CHARACTERS) & {9, *range(18, 23)})
        self.assertEqual(set(P.LEVEL_PICTURES.values()) | {'RE_10'}, set(P.RESULTS.values()))

    def test_a_picture_is_found_by_its_number_not_its_place(self):
        with tempfile.TemporaryDirectory() as d:
            header = struct.pack('<6I', 0, 0x20000, 24, 0, 0, 0)
            rects = struct.pack('<8H', 0, 0, 640, 480, 0, 481, 640, 480)
            Path(d, 'system.idx').write_bytes(header[:8] + struct.pack('<I', 20) + header[12:] + rects + b'SP5KYU\0\1\0SP6KYU\0\0\0')
            sheet = Image.new('RGBA', (640, 961), (255, 0, 0, 255))
            sheet.paste((0, 0, 255, 255), (0, 481, 640, 961))
            Path(d, '0.gcz').write_bytes(b'')
            with mock.patch.object(M, 'sheet', return_value=sheet):
                found = M.sirius_pictures.pictures(Path(d), M)
        self.assertEqual({n: i.getpixel((9, 9))[:3] for n, i in found.items()}, {'SP5KYU': (0, 0, 255), 'SP6KYU': (255, 0, 0)})

    def test_a_screen_without_its_art_is_only_recoloured(self):
        data, said = NativeAnimations.data_of(self), []
        def arcades(name):
            raise FileNotFoundError(name)
        out = M.screens.made(dict.fromkeys(M.screens.NUMBERS, data), arcades, M, said.append)
        self.assertEqual(set(out), {*M.screens.NUMBERS} - {M.screens.rest.sirius_customize.SCREEN})
        self.assertEqual(len(said), len(M.screens.BUILD) + len(M.screens.rest.ART))


@unittest.skipIf(M is None, 'Pillow or numpy is not installed')
class Courses(unittest.TestCase):
    def test_the_names_and_empty_rows_the_launcher_and_the_runtime_count_on(self):
        import sirius_rest as rest
        names = rest.ART[457].course
        for kind in ('CO_%02d', 'IN_IR%02dX'):
            self.assertEqual(sorted(which for picture, which in names.values() if picture == kind), list(range(1, 11)))
        self.assertEqual(len(rest.ART[451].course), 10)
        read = lambda *path: TOOLS.joinpath('offdisc', *path).read_text(encoding='utf-8')
        self.assertIn('#define NO_ROW %d ' % rest.MENUS[457].gone_animations[0], read('launcher', 'courses.h'))
        self.assertIn('#define DAN_NO_ROW (455u << 16 | %d)' % rest.MENUS[455].gone_animations[0], read('courses.c'))
        self.assertIn('expert', M.screens.FOLDERS)


@unittest.skipIf(M is None, 'Pillow or numpy is not installed')
class KeyWindow(unittest.TestCase):
    def test_the_runtime_counts_the_same_rows_and_pictures(self):
        import sirius_options as O
        c = TOOLS.joinpath('offdisc', 'option_keys.c').read_text(encoding='utf-8')
        first = [0]
        for _, options in O.GROUPS:
            first.append(first[-1] + len(options))
        self.assertEqual([int(n) for n in re.search(r'OK_FIRST\[.*?=\{(.*?)\}', c)[1].split(',')], first)
        number = lambda name: int(re.search(r'#define %s (\d+)' % name, c)[1])
        self.assertEqual((number('OK_ROWS'), number('OK_HEADING'), number('OK_PITCH'), number('OK_LIGHT')), (O.ROWS, O.HEAD, O.ROW, O.LIGHT))
        self.assertIn('#define OK_ROW (0x1290000u+%d)' % (M.screens.REMOD_BOX + 1), c)
        self.assertIn('#define OK_TRAINING_LIFT (0x1260000u+%d)' % O.TRAINING, c)
        names = [name for _, options in O.GROUPS for name, *_ in options]
        self.assertEqual(names[first[1] + number('OK_HARD')], 'HARD')
        self.assertEqual([n % O.ROWS for n in O.hard()], [names.index('HARD')] * 2)
        self.assertIn('#define OK_HAZARD (0x1290000u+%d) ' % M.screens.HARD, c)
        for names in O.LONG, O.SHORT:
            self.assertLessEqual({n for _, options in O.GROUPS for n, place, small in options if small is None}, set(names))


@unittest.skipIf(M is None, 'Pillow or numpy is not installed')
class Boxes(unittest.TestCase):
    def test_the_runtime_draws_on_them_where_their_pictures_leave_room(self):
        import sirius_boxes as B
        offdisc = lambda name: TOOLS.joinpath('offdisc', name).read_text(encoding='utf-8')
        c, keys = offdisc('timing_box.c'), offdisc('option_keys.c')
        self.assertIn('#define TB_BOX_WIDE %d\n' % B.WIDTH, c)
        self.assertIn('#define TB_BOX (ARCADE_WINDOW?OK_BOXES:0x1290000u+%d)' % (M.screens.REMOD_BOX + 1), c)
        self.assertIn('BADGE_DRAW_AT(TB_BOX+2,x+%d,y+%d,' % B.PHOTO[:2], c)
        (x, y), (_, lower) = B.TWO
        self.assertIn('x+%d,y+%d+%d*(s32)s,%d,%d,' % (x, y, lower - y, *(round(100 * s) for s in B.SMALL)), c)
        self.assertIn('x+%d,y+%d,100,100,0,0,100,0,2,clip,layer-1);' % (B.PLATE[0], B.PLATE[1] - 1), c)
        self.assertIn('#define OK_BOXES (OK_RED+3) ', keys)
        self.assertIn('#define OK_BUTTONS (OK_BOXES+3) ', keys)

    def test_both_buttons_are_dark_and_only_what_was_red_changes(self):
        import sirius_boxes as B
        left, top, right, bottom = B.PHOTO
        def box(lit):
            image = Image.new('RGBA', (B.WIDTH, 85), (0, 0, 0, 255))
            image.paste((180, 190, 180, 255), B.PHOTO)
            for n, y in enumerate((36, 55)):
                image.paste((255, 90, 90, 255) if n == lit else (120, 120, 120, 255), (30, y, 42, y + 8))
            return image
        out = B.both_dark(box(0), box(1))
        seen = {out.getpixel((x, y)) for x in range(left, right) for y in range(top, bottom)}
        self.assertEqual(seen, {(180, 190, 180, 255), (120, 120, 120, 255)})
        self.assertEqual(B.dark(box(0).crop(B.PHOTO)).getpixel((15, 10)), (90, 90, 90, 255))

    def test_words_are_in_the_middle_of_the_bar(self):
        import sirius_boxes as B
        out = B.headed(Image.new('RGBA', (B.WIDTH, 85), (90, 90, 90, 255)), Image.new('L', (41, 12), 255))
        white = [x for x in range(B.WIDTH) if out.getpixel((x, 8)) == (255, 255, 255, 255)]
        self.assertEqual((white[0], white[-1]), (68, 108))
        self.assertEqual(out.getpixel((67, 8)), B.NAVY)


@unittest.skipIf(M is None, 'Pillow or numpy is not installed')
class Headings(unittest.TestCase):
    def test_a_printed_heading_is_whole_and_clear_of_the_buttons(self):
        import sirius_rest as rest
        for word in rest.ART[193].printed.values():
            name, (letters, shape) = rest.L.heading(word), rest.printed(word)
            left, top = (h - p for h, p in zip(rest.HEADING_AT, rest.PRINTED_AT))
            self.assertEqual(letters.size, shape.size)
            self.assertEqual(letters.size, (left + name.width, top - name.height // 2 + name.height))
            self.assertLess(rest.HEADING_AT[0] + name.width, 357)       # OK and EXIT's box


@unittest.skipIf(M is None, 'Pillow or numpy is not installed')
class Evened(unittest.TestCase):
    def test_what_the_launcher_adds_has_one_number_in_all_song_selects(self):
        def file(count):
            native = N.Native(NativeAnimations.data_of(None))
            native.animations = []
            native.sprites = [N.Sprite(Image.new('RGBA', (20, 10), (n * 9, 80, 120, 255))) for n in range(count)]
            return native.packed()
        files = {'a': file(3), 'b': file(7)}
        out = {name: N.Native(data) for name, data in M.evened(files).items()}
        self.assertEqual([len(n.sprites) for n in out.values()], [7, 7])
        for name, data in files.items():
            was = N.Native(data)
            for n in range(len(was.sprites)):
                self.assertEqual(out[name].image(n).tobytes(), was.image(n).tobytes())


class KeyConfig(unittest.TestCase):
    def test_its_lanes_are_where_the_game_puts_the_buttons(self):
        """The arcade's keys are 28 and 24 wide: the buttons stood beside them (user, 31 Dec 2026)."""
        import sirius_home as H
        from PIL import Image
        frame = Image.new('RGB', (270, 220), 'black')
        for x in H.LANES_FROM[:-1]:
            frame.paste('white', (x, 0, x + 1, 220))
        frame.paste('red', (19, 208, 60, 220))
        made = H.nine_lanes(frame)
        lit = lambda y: [x for x in range(270) if min(made.getpixel((x, y))) > 90]
        turntable = H.LANES_TO[0] - H.LANE
        self.assertEqual(made.size, frame.size)
        self.assertEqual(lit(60), [turntable, *H.LANES_TO[:-1]])
        self.assertEqual(lit(180), list(H.LANES_TO[:-1]))
        self.assertEqual({b - a for a, b in zip((turntable, *H.LANES_TO), H.LANES_TO[:-1])}, {H.LANE})
        self.assertEqual(made.getpixel((30, 215)), (255, 0, 0))


class MovieAspect(unittest.TestCase):
    def test_16_9_shows_more_of_the_movie_than_4_3(self):
        """Both were the same picture, so the setting changed nothing (user, 31 Dec 2026)."""
        import sirius_traces as T
        from PIL import Image
        page = Image.new('RGBA', (640, 480), 'black')
        page.paste('white', (220, 0, 420, 480))
        native = mock.Mock(sprites={n: mock.Mock(size=(240, 240)) for n in (T.TITLE, T.WIDE_TITLE)})
        native.image.side_effect = StopIteration                # the pictures after them are not looked at here
        logo = Image.new('RGBA', (460, 10))
        with mock.patch.object(T.sirius_setup, 'backdrop', lambda *_: page), self.assertRaises(StopIteration):
            T.options(native, {T.sirius_setup.FOLDER: None, 'gameover': mock.Mock(image=lambda _: logo)}, None)
        wide = {n: sum(native.sprites[n].image.getpixel((x, 20))[0] > 127 for x in range(240)) for n in (T.TITLE, T.WIDE_TITLE)}
        self.assertEqual(wide[T.TITLE], 100)
        self.assertAlmostEqual(wide[T.WIDE_TITLE] / wide[T.TITLE], 191 / 240, delta=.02)       # as in EMPRESS's two pictures


if __name__ == '__main__':
    unittest.main()
