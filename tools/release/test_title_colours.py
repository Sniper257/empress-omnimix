import hashlib
import json
import struct
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import megamix
import title_colours as C
from bga_codec import lzss_encode
from text_native import Container, offset, swizzle

W, H, CLEAR = 128, 64, 154


def palette():
    """EMPRESS-like: greys, a pink ramp, a few cyans; entry 154 clear."""
    pal = []
    for i in range(256):
        if i < 110:
            v = i * 255 // 109
            pal.append((v, v, v, 128))
        elif i < 220:
            t = (i - 110) / 109
            pal.append((round(255 * t), round(120 * t), round(200 * t), 128))
        else:
            t = (i - 219) / 36
            pal.append((round(100 * t), round(230 * t), round(230 * t), 128))
    pal[CLEAR] = (0, 0, 0, 0)
    return pal


def shade(x, y):
    return 120 + (x + y) % 100 if y < 24 and x < 64 else (x * 2 + y) % 256      # the title: pink, dark to bright


def container():
    pal = palette()
    raw = bytearray(1024 + W * H)
    for i, p in enumerate(pal):
        raw[swizzle(i) * 4:swizzle(i) * 4 + 4] = bytes(p)
    for y in range(H):
        for x in range(W):
            raw[1024 + offset(x, y, W)] = CLEAR if y < 8 else shade(x, y) if shade(x, y) != CLEAR else 0
    meta = bytearray(40)
    struct.pack_into('<4H2I', meta, 0, 0, 1, 0, 1, 24, 0)
    struct.pack_into('<2H', meta, 16, W, H)
    struct.pack_into('<4H', meta, 24, 0, 8, 64, 16)
    chunks = [bytes(meta), bytes(raw)]
    packed = [lzss_encode(c, 48) for c in chunks]
    head = struct.pack('<HH', 4 + 8 * 2, 1) + b''.join(struct.pack('<II', len(r), len(p)) for r, p in zip(chunks, packed))
    data = head + b''.join(packed)
    return data + bytes(-len(data) % 2048 + 2048)


def title(w=40, h=19):
    """A greyed wheel title: grey text rows 4..14 with a black outline, clear around."""
    px = []
    for y in range(h):
        for x in range(w):
            if 4 <= y <= 14 and 2 <= x < w - 2:
                px.append(109 if x % 3 else 60)
            elif 3 <= y <= 15 and 1 <= x < w - 1:
                px.append(0)
            else:
                px.append(CLEAR)
    return b'SPR1' + struct.pack('<HHHBB', w, h, 0, CLEAR, 0) + bytes(px)


def sha(data):
    return hashlib.sha256(data).hexdigest()


class TitleColours(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.original = container()
        for name, value in (('CONTAINER_SHA', sha(self.original)), ('CONTAINER_BYTES', len(self.original))):
            p = mock.patch.object(C, name, value)
            p.start()
            self.addCleanup(p.stop)
        (self.root / 'a/40').mkdir(parents=True)
        (self.root / C.CONTAINER).write_bytes(self.original)
        self.sprites = {}
        for style in ('distorted', 'sirius', 'custom'):
            song = self.root / 'songs' / style / 'song_1'
            song.mkdir(parents=True)
            (song / 'song.txt').write_text('name X\nS 12a b8 t12a_b8.spr\nS 12b b0 t12b_b0.spr\n', encoding='utf-8')
            (song / 't12a_b8.spr').write_bytes(title())
            self.sprites[style] = 'songs/%s/song_1/t12a_b8.spr' % style
        self.addCleanup(self.tmp.cleanup)
        self.addCleanup(C.load, self.root / 'none')

    def colours(self, name):
        pal = Container((self.root / C.CONTAINER).read_bytes()).palette(0)
        data = (self.root / name).read_bytes()
        w, h, _, clear, _ = struct.unpack_from('<HHHBB', data, 4)
        return [[pal[i][:3] for i in data[12 + y * w:12 + (y + 1) * w] if i != clear] for y in range(h)]

    def test_styles_take_their_gradient_and_others_keep_their_greys(self):
        self.assertEqual(C.recolour(self.root, progress=lambda *a: None), 3)
        top, bottom, *_ = C.shades(C.COLOURS['distorted'])
        rows = self.colours(self.sprites['distorted'])
        self.assertIn(top, rows[4])
        self.assertIn(bottom, rows[14])
        self.assertIn((0, 0, 0), rows[3])                                    # the outline stays black
        self.assertNotEqual(self.colours(self.sprites['sirius'])[9], rows[9])
        for row in self.colours(self.sprites['custom'])[4:15]:              # no colour of its own: grey stays grey
            self.assertTrue(all(max(c) - min(c) <= 12 for c in row), row)

    def empress_song_filed_under(self, style, song=5, sprite=0):
        """EMPRESS's song N in songs/<style>/id_N, its record's wheel handle naming the container's sprite."""
        exe = bytearray(C.EXE_TABLE + (song + 1) * C.SONG_RECORD)
        struct.pack_into('<I', exe, C.EXE_TABLE + song * C.SONG_RECORD + 0xb8, C.WHEEL << 16 | sprite)
        (self.root / 'EMPRESS').mkdir(exist_ok=True)
        (self.root / C.EXE).write_bytes(bytes(exe))
        folder = self.root / 'songs' / style / ('id_%d' % song)
        folder.mkdir(parents=True)
        (folder / 'song.txt').write_text('name X\nid %d\nE 1 1 1 a/00/00\n' % song, encoding='utf-8')

    def sprite_colours(self):
        c = Container((self.root / C.CONTAINER).read_bytes())
        pal, raw, (w, _) = c.palette(0), c.chunk(1), c.sizes[0]
        x0, y0, sw, sh = c.rects[0]
        return {pal[raw[1024 + offset(x0 + x, y0 + y, w)]][:3] for y in range(sh) for x in range(sw)}

    def test_new_colours_never_replace_a_containers_original(self):
        """The large titles' container was given new colours over the old ones, and the coloured one was kept as its original."""
        large, palettes = 'a/21/41', []
        (self.root / 'a/21').mkdir()
        (self.root / large).write_bytes(self.original)

        class Large:
            stops, sprite = {}, None

            def __init__(self, data, colours):
                self.data = data[:-1] + bytes([data[-1] ^ len(palettes) + 1])
                palettes.append(self.data)
        with mock.patch.multiple(C, LARGE_SHA=sha(self.original), LARGE_BYTES=len(self.original), BLUE_WHEEL=0, BLUE_LARGE=0, Large=Large, blue=lambda root: True):
            for colour in ('#102030', '#405060'):
                (self.root / '.megamix').mkdir(exist_ok=True)
                with mock.patch.object(C, 'DRAWN', colour):
                    C.load(self.root)
                    with mock.patch.object(C, 'restore', lambda *a: 0):
                        C.recolour(self.root, progress=lambda *a: None)
                self.assertEqual((self.root / large).read_bytes(), palettes[-1])
                self.assertEqual(C.original(self.root, large), self.original)
            (self.root / C.KEPT / large).write_bytes(palettes[0])                # as the earlier build left it
            self.assertIsNone(C.original(self.root, large))
            C.keep_originals(self.root, lambda name: self.original)
            self.assertEqual(C.original(self.root, large), self.original)

    def test_empress_songs_filed_under_a_style_take_its_gradient_in_the_container(self):
        C.recolour(self.root, progress=lambda *a: None)                    # coloured before this was known
        plain = self.sprite_colours()
        self.empress_song_filed_under('gold')
        self.assertIn('gold', C.detected(self.root))
        C.recolour(self.root, progress=lambda *a: None)
        gold = set(C.shades(C.COLOURS['gold']))
        self.assertTrue(gold & self.sprite_colours())
        self.assertFalse(gold & plain)
        native = self.root / 'songs' / 'empress' / 'id_6'                   # in EMPRESS's own folder: as it was
        native.mkdir(parents=True)
        (native / 'song.txt').write_text('id 6\n', encoding='utf-8')
        exe = bytearray((self.root / C.EXE).read_bytes()) + bytes(C.SONG_RECORD)
        struct.pack_into('<I', exe, C.EXE_TABLE + 6 * C.SONG_RECORD + 0xb8, C.WHEEL << 16 | 1)
        (self.root / C.EXE).write_bytes(bytes(exe))
        self.assertEqual(C.native_titles(self.root), {0: 'gold', 1: 'empress'})
        self.assertNotIn('empress', C.detected(self.root))
        C.load(self.root / 'none')
        files = {C.CONTAINER: {'bytes': len(self.original), 'sha256': sha(self.original)}}
        self.assertEqual(megamix.check_files(self.root, files), [])
        before = (self.root / C.CONTAINER).read_bytes()
        self.assertEqual(C.recolour(self.root, progress=lambda *a: None), 0)
        self.assertEqual((self.root / C.CONTAINER).read_bytes(), before)

    def test_native_titles_stay_close_and_the_slot_keeps_its_size(self):
        C.recolour(self.root, progress=lambda *a: None)
        after = (self.root / C.CONTAINER).read_bytes()
        self.assertEqual(len(after), len(self.original))
        old, new = Container(self.original), Container(after)
        po, pn = old.palette(0), new.palette(0)
        err = [max(abs(po[a][k] - pn[b][k]) for k in range(3))
               for a, b in zip(old.chunk(1)[1024:], new.chunk(1)[1024:]) if po[a][3]]
        self.assertLessEqual(sorted(err)[len(err) * 99 // 100], 16)
        self.assertEqual([p[3] for p in pn].count(0), 1)
        self.assertEqual(new.meta, old.meta)

    def files(self):
        return {p: p.read_bytes() for p in self.root.rglob('*') if p.is_file() and p != self.root / C.SEEN}

    def test_a_second_run_changes_nothing_and_restored_originals_are_coloured_again(self):
        C.recolour(self.root, progress=lambda *a: None)
        before = self.files()
        self.assertEqual(C.recolour(self.root, progress=lambda *a: None), 0)
        self.assertEqual(before, self.files())
        (self.root / C.CONTAINER).write_bytes(self.original)                # an update restores the originals
        (self.root / self.sprites['sirius']).write_bytes(title())
        self.assertEqual(C.recolour(self.root, progress=lambda *a: None), 1)
        self.assertEqual(before, self.files())

    def test_nothing_changed_reads_no_song(self):
        quiet = lambda *a: None
        C.recolour(self.root, progress=quiet)
        with mock.patch.object(C, 'wheel_sprites', side_effect=AssertionError('read the songs')):
            self.assertEqual(C.recolour(self.root, progress=quiet), 0)
        (self.root / self.sprites['sirius']).write_bytes(title())          # a title put back: looked at again
        self.assertEqual(C.recolour(self.root, progress=quiet), 1)

    def test_pinned_checks_accept_the_coloured_files(self):
        files = {C.CONTAINER: {'bytes': len(self.original), 'sha256': sha(self.original)}}
        files.update({n: {'bytes': len(title()), 'sha256': sha(title())} for n in self.sprites.values()})
        C.recolour(self.root, progress=lambda *a: None)
        C.load(self.root / 'none')
        self.assertEqual(megamix.check_files(self.root, files), [])          # loads the record itself
        record = json.loads((self.root / C.RECORD).read_text(encoding='utf-8'))
        self.assertEqual(record[C.CONTAINER][0], sha(self.original))
        self.assertEqual(C.original(self.root), self.original)              # kept for arcade_text / deferred text
        (self.root / self.sprites['distorted']).write_bytes(b'SPR1' + bytes(8))
        self.assertEqual(len(megamix.check_files(self.root, files)), 1)

    def test_the_option_puts_the_grey_titles_back_and_brings_the_colours_again(self):
        start = {p: p.read_bytes() for p in self.root.rglob('*') if p.is_file()}
        C.recolour(self.root, progress=lambda *a: None)
        coloured = {p: p.read_bytes() for p in self.root.rglob('*') if p.is_file() and '.megamix' not in p.parts}
        C.enable(self.root, False)
        self.assertEqual(C.recolour(self.root, progress=lambda *a: None), 3)
        off = {p: p.read_bytes() for p in self.root.rglob('*') if p.is_file() and '.megamix' not in p.parts}
        self.assertFalse(off.pop(self.root / C.CONTAINER) == start.pop(self.root / C.CONTAINER))
        self.assertEqual(start, off)                                            # the songs' files as they came
        self.assertTrue(all(max(c) - min(c) <= 12 for c in self.sprite_colours()))   # EMPRESS's pink ones grey too
        self.assertEqual(list(json.loads((self.root / C.RECORD).read_text(encoding='utf-8'))), [C.CONTAINER])
        self.assertEqual(megamix.check_files(self.root, {C.CONTAINER: {'bytes': len(self.original), 'sha256': sha(self.original)}}), [])
        self.assertEqual(C.original(self.root), self.original)
        with mock.patch.object(C, 'grey_container', side_effect=AssertionError('drawn again')):
            self.assertEqual(C.recolour(self.root, progress=lambda *a: None), 0)
        C.enable(self.root, True)
        self.assertEqual(C.recolour(self.root, progress=lambda *a: None), 3)
        self.assertEqual(coloured, {p: p.read_bytes() for p in self.root.rglob('*') if p.is_file() and '.megamix' not in p.parts})

    def test_titles_coloured_without_kept_originals_are_reported_not_guessed(self):
        C.recolour(self.root, progress=lambda *a: None)
        (self.root / C.KEPT / self.sprites['sirius']).unlink()
        C.enable(self.root, False)
        said = []
        C.recolour(self.root, progress=said.append)
        self.assertNotEqual((self.root / self.sprites['sirius']).read_bytes(), title())
        self.assertTrue(any('stay coloured' in line for line in said), said)
        self.assertNotEqual(C.original(self.root), (self.root / C.CONTAINER).read_bytes())   # it still needs the colours
        self.assertEqual((self.root / self.sprites['distorted']).read_bytes(), title())

    def test_chosen_colours_redraw_the_titles_from_their_originals(self):
        C.recolour(self.root, progress=lambda *a: None)
        self.assertEqual(C.colours(self.root)['distorted'], C.COLOURS['distorted'])
        C.choose(self.root, dict(C.colours(self.root), distorted=0x123456))
        self.assertEqual(json.loads((self.root / C.CHOSEN).read_text(encoding='utf-8')), {'distorted': '#123456'})
        C.recolour(self.root, progress=lambda *a: None)
        top, bottom, *_ = C.shades(0x123456)
        rows = self.colours(self.sprites['distorted'])
        self.assertIn(top, rows[4])
        self.assertIn(bottom, rows[14])
        self.assertEqual(C.recolour(self.root, progress=lambda *a: None), 0)
        C.choose(self.root, dict(C.COLOURS))
        self.assertFalse((self.root / C.CHOSEN).exists())
        C.recolour(self.root, progress=lambda *a: None)
        self.assertIn(C.shades(C.COLOURS['distorted'])[0], self.colours(self.sprites['distorted'])[4])

    def test_sirius_as_a_ps2_game(self):
        """SIRIUS's titles in a title of EMPRESS's own colours, also the large ones; the older songs' grey."""
        quiet = lambda *a: None
        folder = self.root / 'songs' / 'old_version' / 'song_1'
        folder.mkdir(parents=True)
        (folder / 'wheel.spr').write_bytes(title())
        (folder / 'song.txt').write_text('S 12a b8 wheel.spr\n')
        self.assertFalse(C.blue(self.root))
        (folder.parent / 'index.txt').write_text('song_1\n')
        self.assertTrue(C.blue(self.root))
        song = self.root / Path(self.sprites['sirius']).parent
        (song / 'large.spr').write_bytes(title())
        (song / 'song.txt').write_text((song / 'song.txt').read_text() + '\nS 12b b0 large.spr\n')
        with mock.patch.multiple(C, BLUE_WHEEL=0, BLUE_LARGE=0, LARGE=C.CONTAINER, LARGE_SHA=C.CONTAINER_SHA):
            C.recolour(self.root, progress=quiet)
            self.assertEqual(C.recolour(self.root, progress=quiet), 0)
            with mock.patch.object(C, 'DRAWN', 'another'):              # a newer Builder draws the blue in another way
                self.assertGreater(C.recolour(self.root, progress=quiet), 0)
            self.assertGreater(C.recolour(self.root, progress=quiet), 0)
        self.assertTrue(any(max(c) - min(c) > 12 for c in self.colours(self.sprites['sirius'])[10]))
        self.assertNotEqual((song / 'large.spr').read_bytes(), title())
        for row in self.colours('songs/old_version/song_1/wheel.spr')[4:15]:
            self.assertTrue(all(max(c) - min(c) <= 12 for c in row), row)
        every = C.colours(self.root)
        C.choose(self.root, every)                                  # OLD VERSION ticked in the editor, then not
        self.assertEqual(C.read_grey(self.root), set())
        C.choose(self.root, every, ['old_version'])
        self.assertEqual(C.read_grey(self.root), {'old_version'})
        C.enable(self.root, False)
        C.recolour(self.root, progress=quiet)
        self.assertEqual((song / 'large.spr').read_bytes(), title())

    def test_the_next_versions_songs_have_its_colour(self):
        song = self.root / Path(self.sprites['sirius']).parent
        (song / 'song.txt').write_text((song / 'song.txt').read_text() + '\narcade 18023\n')
        self.assertIn((self.sprites['sirius'], 'resort_anthem'), C.wheel_sprites(self.root))
        self.assertIn('resort_anthem', C.detected(self.root))
        rows = C.toned([(221, 254, 255), (70, 116, 197)], 0x2fe0c0)
        self.assertTrue(rows[1][1] > rows[1][2] > rows[1][0] and min(rows[0]) > 200, rows)      # teal, from nearly white
        with mock.patch.object(C, 'BLUE_LARGE', 0):
            large = C.Large(self.original, {'resort_anthem': 0x2fe0c0})
        given = sorted(set(range(256)) - set(large.table))
        self.assertEqual((len(large.data), len(given)), (len(self.original), C.LARGE_SHADES))
        self.assertTrue(all(large.palette[i][1] >= large.palette[i][2] >= large.palette[i][0] for i in given))
        self.assertFalse(any(large.near['sirius']((90, 200, 170)) == i for i in given))        # a blue title takes none of them

    def test_resort_anthem_as_a_ps2_game(self):
        """Its own songs in the arcade's three colours, whatever other styles are there when they are drawn; the older ones' grey."""
        quiet = lambda *a: None
        names = 'resort_anthem/teal', 'resort_anthem/red', 'resort_anthem/gold', 'old_version/old'
        for name in names:
            folder = self.root / 'songs' / name
            folder.mkdir(parents=True)
            (folder / 'wheel.spr').write_bytes(title())
            (folder / 'song.txt').write_text('S 12a b8 wheel.spr\n')
            (folder.parent / 'index.txt').write_text('x\n')
        (self.root / C.OTHER_SONGS).parent.mkdir(exist_ok=True)
        (self.root / C.OTHER_SONGS).write_text('{"resort_anthem/red": "red", "resort_anthem/gold": "gold"}')
        C.recolour(self.root, progress=quiet)
        teal, red, gold, old = (self.colours('songs/%s/wheel.spr' % n)[10] for n in names)
        self.assertTrue(any(c[2] > c[0] + 60 and c[1] > c[0] + 60 for c in teal), teal)
        self.assertTrue(any(c[0] > c[1] + 60 and c[0] > c[2] + 60 for c in red), red)
        self.assertTrue(any(c[0] > c[2] + 60 and c[1] > c[2] + 60 for c in gold), gold)
        self.assertTrue(all(max(c) - min(c) <= 12 for c in old), old)
        C.choose(self.root, {**C.colours(self.root), 'resort_anthem': 0x3050ff})            # the editor's goes before
        self.assertEqual(C.resort(self.root), {})

    def test_no_look_has_the_titles_container(self):
        """Their colours change after a look is made, so it must not bring this container with others."""
        import lincle_home
        import resort_home
        import sirius_screens
        for looks in resort_home.BUILD, lincle_home.BUILD, sirius_screens.NUMBERS:
            self.assertNotIn(C.WHEEL, looks)

    def test_the_blue_ends_at_the_line_the_letters_stand_on(self):
        palette = [(0, 0, 0, 0), (255, 255, 255, 128)] + [(v, v, v, 128) for v in range(2, 256)]
        w, stops = 10, [(200,) * 3, (40,) * 3, (120,) * 3]
        px = bytes([1] * w * 9 + ([1] + [0] * (w - 1)) * 3)                 # nine rows, then the tail of a p
        out = C.redraw(px, w, 12, 0, palette, stops, lambda c: int(c[0]), even=True)
        self.assertEqual([out[y * w] for y in range(12)], [200, 160, 120, 80, 40, 60, 80, 100, 120, 120, 120, 120])

    def test_only_the_ticked_styles_are_coloured(self):
        quiet = lambda *a: None
        self.empress_song_filed_under('gold')
        C.recolour(self.root, progress=quiet)
        everyone = C.colours(self.root)
        C.choose(self.root, dict(everyone, distorted=0x123456), ['distorted', 'gold'])
        self.assertEqual(C.read_grey(self.root), {'distorted', 'gold'})
        self.assertEqual(C.colours(self.root)['distorted'], 0x123456)           # its colour is kept for later
        C.recolour(self.root, progress=quiet)
        for row in self.colours(self.sprites['distorted'])[4:15]:
            self.assertTrue(all(max(c) - min(c) <= 12 for c in row), row)
        self.assertFalse(set(C.shades(C.COLOURS['gold'])) & self.sprite_colours())
        self.assertIn(C.shades(C.COLOURS['sirius'])[0], self.colours(self.sprites['sirius'])[4])
        self.assertEqual(C.recolour(self.root, progress=quiet), 0)
        C.choose(self.root, {'sirius': C.COLOURS['sirius']}, ['sirius'])        # the others' choices stay
        self.assertEqual(C.read_grey(self.root), {'distorted', 'gold', 'sirius'})
        C.recolour(self.root, progress=quiet)                                   # none at all
        for row in self.colours(self.sprites['sirius'])[4:15]:
            self.assertTrue(all(max(c) - min(c) <= 12 for c in row), row)
        C.choose(self.root, everyone)
        self.assertFalse((self.root / C.CHOSEN).exists())
        C.recolour(self.root, progress=quiet)
        self.assertIn(C.shades(C.COLOURS['distorted'])[0], self.colours(self.sprites['distorted'])[4])

    def test_empress_left_grey_greys_its_own_titles(self):
        quiet = lambda *a: None
        self.empress_song_filed_under('empress')
        C.recolour(self.root, progress=quiet)
        self.assertTrue(any(max(c) - min(c) > 60 for c in self.sprite_colours()))
        C.choose(self.root, {'empress': C.COLOURS['empress']}, ['empress'])
        C.recolour(self.root, progress=quiet)
        self.assertTrue(all(max(c) - min(c) <= 24 for c in self.sprite_colours()))
        self.assertIn(C.shades(C.COLOURS['sirius'])[0], self.colours(self.sprites['sirius'])[4])

    def test_an_unknown_container_is_left_alone(self):
        (self.root / C.CONTAINER).write_bytes(bytes(len(self.original)))
        self.assertEqual(C.recolour(self.root, progress=lambda *a: None), 0)
        self.assertEqual((self.root / self.sprites['distorted']).read_bytes(), title())

    def test_only_detected_styles_get_colours_and_custom_is_no_style(self):
        self.assertEqual(C.detected(self.root), ['distorted', 'sirius'])
        self.assertEqual(sorted(C.colours(self.root)), ['distorted', 'sirius'])
        self.assertNotIn('zinrai', C.colours(self.root))

    def test_a_new_style_gets_a_colour_of_its_own_and_a_line(self):
        song = self.root / 'songs' / 'iidx_35' / 'song_1'
        song.mkdir(parents=True)
        (song / 'song.txt').write_text('S 12a b8 t12a_b8.spr\n', encoding='utf-8')
        (song / 't12a_b8.spr').write_bytes(title())
        self.assertEqual(C.detected(self.root), ['distorted', 'sirius', 'iidx_35'])
        new = C.colours(self.root)['iidx_35']
        self.assertNotIn(new, C.COLOURS.values())
        self.assertEqual(C.colours(self.root)['iidx_35'], new)                         # the same every time
        C.recolour(self.root, progress=lambda *a: None)
        self.assertIn(C.shades(new)[0], self.colours('songs/iidx_35/song_1/t12a_b8.spr')[4])
        C.choose(self.root, dict(C.colours(self.root), iidx_35=0x00ff00))
        self.assertEqual(C.colours(self.root)['iidx_35'], 0x00ff00)

    def test_choices_for_styles_not_shown_are_kept(self):
        C.choose(self.root, {'zinrai': 0x111111})
        C.choose(self.root, dict(C.colours(self.root), distorted=0x222222))
        self.assertEqual(C.read_chosen(self.root), {'zinrai': 0x111111, 'distorted': 0x222222})

    def test_many_styles_still_fit_with_three_shades(self):
        many = {'iidx_%d' % n: 0x101010 * (n % 15 + 1) for n in range(60)}
        plan = C.Plan(self.original, many)
        self.assertEqual(plan.n, 3)
        self.assertEqual(len(set(i for e in plan.style.values() for i in e)), 180)
        with self.assertRaises(ValueError):
            C.Plan(self.original, {'iidx_%d' % n: 1 for n in range(70)})

    def test_every_arcade_and_disc_style_has_a_colour(self):
        import arcade_batch
        styles = {s for s, _, _ in arcade_batch.BUILT_IN_STYLES.values()}
        discs = {'1st_style', 'substream', '2nd_style', '3rd_style', '4th_style', '5th_style', '6th_style', '7th_style',
                 '8th_style', '9th_style', '10th_style', 'red', 'happy_sky', 'distorted', 'gold', 'dj_troopers', 'empress',
                 'beatmania_usa'}
        self.assertEqual(set(C.COLOURS), styles | discs | {'old_version'})
        self.assertEqual(len(set(C.COLOURS.values())), len(C.COLOURS))
        self.assertLessEqual(len(C.COLOURS) * C.SHADES, 160)


if __name__ == '__main__':
    unittest.main()
