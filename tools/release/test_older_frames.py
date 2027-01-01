import struct
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import arcade_import
import builder_core
import older_frames as O
from bga_codec import lzss_encode

try:
    import numpy  # noqa: F401
    from PIL import Image
    import arcade_frame as F
    import older_frames as S
    import text_native as T
except ImportError:
    S = None

PANEL, SHUTTER, LANE = (200, 30, 40, 255), (120, 120, 120, 255), (9, 9, 9, 255)


def arcade(folder):
    """A gmframe folder: a panel over the lower part, a shutter over a display, a hi-speed box, lanes and every callback."""
    sheet = Image.new('RGBA', (656, 500))
    rects = [(0, 0, 640, 158), (0, 160, 40, 20), (50, 160, 20, 10), (0, 200, 144, 300)]
    for (x, y, w, h), colour in zip(rects, (PANEL, SHUTTER, (255, 255, 255, 255), LANE)):
        sheet.paste(colour, (x, y, x + w, y + h))
    b, g, r, a = (sheet.getchannel(c) for c in 'BGRA')
    raw = b'GC\0\0' + struct.pack('>I2H2H', sheet.width * sheet.height * 4 + 24, 0, 0, *sheet.size) + b'\0\0\0 ' + bytes(4)
    raw += Image.merge('RGBA', (b, g, r, a)).tobytes()
    (folder / '0.gcz').write_bytes(struct.pack('<I', len(raw)) + lzss_encode(raw, 8))

    places = {theirs: (20 + 7 * n, 330 + 4 * n) for n, (theirs, _) in enumerate(S.CALLBACKS)}
    places[111], places[211] = (212, 417), (465, 417)
    places.update({n: (20 + n % 100, 400) for n in S.DOUBLE_CALLBACKS if n not in places and n != 401})
    shown = [(3, n, *at, None) for n, at in places.items()]
    shown += [(0, 2, 211, 416, None), (0, 2, 464, 416, None), (0, 1, 180, 350, None), (0, 0, 0, 322, [(0, 0x6400), (30, 0x64)]),
              (0, 3, 25, 0, None), (0, 3, 471, 0, None)]
    keys, records = bytearray(), bytearray()
    start = 0x1b8 + 8 * len(rects)
    for kind, number, x, y, alpha in shown:
        at = start + len(keys)
        keys += struct.pack('<12h', 0, x - 5, y, 0, 40, x, y, 0, -1, 0, 0, 0)
        fade = start + len(keys) if alpha else 0
        for key in alpha or ():
            keys += struct.pack('<2H', *key)
        keys += struct.pack('<2h', -1, 0) if alpha else b''
        records += struct.pack('<6HI2h4I', kind, number, 2, 0, 0, 60, 0, 0, 0, at, 0, fade, 0)
    end = b'\xff\xff\xff\xff' + bytes(32)
    data = bytearray(0x1b8)
    struct.pack_into('<I', data, 16, start + len(keys))
    data += b''.join(struct.pack('<4H', *r) for r in rects) + keys + end + records + end
    for name, number in (('PANEL', 0), ('GG_SHILED1', 1), ('BOX', 2), ('LANE_L', 3), ('DOUBLE', 1), ('SINGLE', 1)):
        data += name.encode() + struct.pack('<BH', 0, number)
    (folder / 'system.idx').write_bytes(struct.pack('<I', len(data)) + data + bytes(3))


def opening(meta):
    """The records of a container's first animation, their key lists read."""
    def keys(at, size):
        found = []
        while at and struct.unpack_from('<h', meta, at)[0] != -1:
            found.append(struct.unpack_from('<%dh' % size, meta, at)[:3])
            at += 2 * size
        return found

    at, records = struct.unpack_from('<I', meta, struct.unpack_from('<4H2I', meta)[5])[0], []
    while struct.unpack_from('<H', meta, at)[0] != 0xffff:
        kind, number, blend, _, start, _, _, px, py, path, zoom, alpha, turn = struct.unpack_from('<6HI2h4I', meta, at)
        records.append(dict(kind=kind, number=number, blend=blend, start=start, pivot=(px, py), path=keys(path, 4),
                            zoom=keys(zoom, 4), alpha=keys(alpha, 2), turn=keys(turn, 2)))
        at += 36
    return records


@unittest.skipIf(S is None, 'Pillow or numpy is not installed')
class OlderFrames(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.d = Path(d.name)
        source = self.d / 'SIRIUSAC' / 'JDJ' / 'data' / 'graph_data' / 'sys' / 'gmframe1'
        source.mkdir(parents=True)
        arcade(source)
        (source.parent / 'gmframe0').mkdir()
        (source.parent / 'gmframe0' / '0.gcz').write_bytes(b'broken')

    def test_the_folder_is_found_from_any_level(self):
        for at in ('SIRIUSAC', 'SIRIUSAC/JDJ', 'SIRIUSAC/JDJ/data', 'SIRIUSAC/JDJ/data/graph_data/sys'):
            self.assertEqual(arcade_import.older_graphics(self.d / at).name, 'sys', at)
        self.assertIsNone(arcade_import.older_graphics(self.d / 'SIRIUSAC' / 'JDJ' / 'data' / 'graph_data' / 'sys' / 'gmframe1'))

    def test_a_frame_takes_the_place_of_the_narrow_one(self):
        said = []
        self.assertTrue(S.build(self.d / 'SIRIUSAC', self.d / 'MEGAMIX', said.append))
        self.assertIn('iidx_red: made', said)                                   # a broken or missing one is left out
        self.assertTrue(any(line.startswith('sirius: skipped') for line in said))
        self.assertEqual([p.name for p in (self.d / 'MEGAMIX' / S.OUT).iterdir()], ['iidx_red'])
        c = T.Container((self.d / 'MEGAMIX' / S.OUT / 'iidx_red' / 'frame.if').read_bytes())
        self.assertLessEqual(sum(w * h + 1024 for w, h in c.sizes), 640 * 704 + 2048)       # the original's sheets
        size = lambda n: c.sprite(n)[:2]
        self.assertEqual(size(3), S.LANE[2:])
        self.assertEqual([size(n) for n in range(12, 16)], [S.KEYS[2:]] * 4)
        for w, h in c.sizes:                                                    # the game uploads whole pages only
            self.assertEqual((w % 128, h % 64), (0, 0))
        records = opening(c.meta)
        still = {r['number']: r for r in records if r['kind'] == 0 and not r['blend']}

        def pixel(x, y):
            for number, r in still.items():
                w, h, pixels = c.sprite(number)
                left, top = (at - pivot for at, pivot in zip(r['path'][-1][1:], r['pivot']))
                if left <= x < left + w and top <= y < top + h:
                    return pixels[(y - top) * w + x - left]
        self.assertEqual(pixel(190, 355), (200, 30, 40, 128))                   # the shutter is open
        self.assertEqual(pixel(215, 420), (*F.DARK, 128))                       # the white box is dark for light digits
        self.assertEqual(pixel(470, 420), (*F.DARK, 128))
        self.assertEqual(sorted(r['number'] for r in records if r['kind'] == 3), [*range(22), 24, 25, 30, 31])
        sizes = {number: c.sprite(number)[:2] for number in still}
        for number, r in still.items():                                         # everything comes from off the screen, later from behind another or by growing
            _, x, y = r['path'][0]
            w, h = sizes[number]
            self.assertTrue(r['zoom'] or r['turn'] or r['start'] or x + w <= 0 or x >= 640 or y + h <= 0 or y >= 480, number)
            self.assertLessEqual(max(r['path'][-1][0], r['start']), S.EMBLEM)   # there before the turntable's emblem is
        S.build(self.d / 'SIRIUSAC', self.d / 'MEGAMIX', said.append)
        self.assertIn('iidx_red: unchanged', said)

    def test_the_words_for_no_effect_stand_in_their_display(self):
        parts = self.d / 'SIRIUSAC' / 'JDJ' / 'data' / 'graph_data' / 'sys' / 'gameparts'
        parts.mkdir()
        raw = b'GC\0\0' + struct.pack('>I2H2H', 120 * 40 * 4 + 24, 0, 0, 120, 40) + b'\0\0\0 ' + bytes(4) + b'\7\10\11\377' * (120 * 40)
        (parts / '1.gcz').write_bytes(struct.pack('<I', len(raw)) + lzss_encode(raw, 8))
        data = struct.pack('<2I', 0, 8) + struct.pack('<4H', 0, 0, 1, 1) + struct.pack('<4H', 3, 1026, 104, 12)
        (parts / 'system.idx').write_bytes(bytes(4) + data + b'\0EF_EQ\0\0\0\0EF_OFF\0\1\0')
        words = S.effect_off(parts.parent)
        self.assertEqual((words.size, words.getpixel((0, 0))), ((104, 12), (9, 8, 7, 255)))
        img = S.worded(Image.new('RGBA', (640, 480)), words, (320, 430, 52, 6))
        self.assertEqual(img.getbbox(), (268, 424, 372, 436))
        said = []
        S.build(self.d / 'SIRIUSAC', self.d / 'MEGAMIX', said.append)
        self.assertIn('iidx_red: made', said)

    def test_the_arcades_letters_come_with_its_frame(self):
        said = []
        with mock.patch.object(S, 'lettering', return_value=b'letters'), mock.patch.object(S, 'readable', side_effect=AssertionError):
            for _ in range(2):
                S.build(self.d / 'SIRIUSAC', self.d / 'MEGAMIX', said.append)
        self.assertEqual((self.d / 'MEGAMIX' / S.OUT / 'iidx_red' / S.LETTERS).read_bytes(), b'letters')
        self.assertIn('iidx_red: unchanged', said)
        S.build(self.d / 'SIRIUSAC', self.d / 'MEGAMIX', said.append)            # without them: EMPRESS's, on dark displays
        self.assertFalse((self.d / 'MEGAMIX' / S.OUT / 'iidx_red' / S.LETTERS).exists())

    def test_a_frame_for_the_wide_lane_of_either_side(self):
        S.build(self.d / 'SIRIUSAC', self.d / 'MEGAMIX', lambda line: None)
        for side, name in enumerate(('wide', 'wide_2p')):
            c = T.Container((self.d / 'MEGAMIX' / S.OUT / 'iidx_red' / (name + '.if')).read_bytes())
            self.assertLessEqual(sum(w * h + 1024 for w, h in c.sizes), 640 * 448 + 1024)       # the original's sheet
            self.assertEqual(c.sprite(2)[:2], S.WIDE_LANE[2:])
            for w, h in c.sizes:
                self.assertEqual((w % 128, h % 64), (0, 0))
            calls, still = ({r['number']: tuple(at - pivot * (kind == 0) for at, pivot in zip(r['path'][-1][1:], r['pivot']))
                             for r in opening(c.meta) if r['kind'] == kind} for kind in (3, 0))
            self.assertEqual(sorted(calls), list(range(14)))
            self.assertEqual(still[2], (366 if side else 41, 0))                    # where the game's notes are
            self.assertEqual(calls[5], (465 - 16, 417) if side else (212 + 16, 417))        # the lower plates' halves are nearer to the middle

    def test_the_wide_frames_outside_edge_is_the_narrow_ones(self):
        """The border, the keys' plate, the gauge's and the lower ones: each as far from the next as there, all of them 16 px further in."""
        img = Image.new('RGBA', S.F.SIZE, S.BLACK + (255,))
        for left, top, bottom in (5, 0, 322), (8, 322, 367), (2, 367, 405), (10, 405, 460):
            img.paste(PANEL, (left, top, 640 - left, bottom))
        for name in ('iidx_red', 'gold'):
            wide = S.widened(img, name)
            for y in (100, 300, 330, 360, 370, 400, 410, 450):
                edge = [next(x for x in range(60) if im.getpixel((x, y)) == PANEL) for im in (img, wide)]
                self.assertEqual(edge[1], edge[0] + S.INSET, y)
            for y in (100, 410, 450):
                edge = [next(x for x in range(60) if im.getpixel((639 - x, y)) == PANEL) for im in (img, wide)]
                self.assertEqual(edge[1], edge[0] + S.INSET, y)

    def test_sirius_opens_as_in_its_arcade(self):
        there = {t: (x, y) for t, x, y in S.way((-238, 0), S.SIRIUS_WAY.lower, S.SIRIUS_WAY.sunk[0])}
        self.assertEqual([there[t] for t in (12, 17, 20, 23, 31, 35)], [(-238, -5), (-36, -5), (-16, -5), (0, -5), (0, -5), (0, 0)])
        self.assertEqual({n: S.EMPRESS.shown.keys() for n in S.OPENINGS}, {n: o.shown.keys() for n, o in S.OPENINGS.items()})
        self.assertEqual(S.way((-240, 0), S.LATER)[0], (10, -240, 0))

    def test_a_style_opens_as_in_its_arcade(self):
        """Every part ends where it belongs, upright; either side the other way round; the whole frame is there once."""
        import numpy as np
        for name, come in S.MOVES.items():
            seam = S.SEAMS.get(name, S.SEAM)[0] - 1
            halves = [S.side_parts(come, seam, 25, 54, 171, 240, right) for right in (False, True)]
            for (_, (box, how)), (_, (there, back)) in zip(*halves):
                self.assertEqual((there, back), (S.other(box), S.opposite(box, how)), name)
            layouts = [S.single_parts(come, seam, (169, 469), *halves[0], *halves[1]), *(S.double_parts(come, how, seam) for how in S.DOUBLES.values())]
            for parts in layouts:
                covered = np.zeros((480, 640), int)
                for (x, y, w, h), how in parts:
                    self.assertEqual(how['path'][-1][1:] if 'path' in how else (0, 0), (0, 0), name)
                    self.assertEqual(how['turn'][-1][1] if 'turn' in how else 0, 0, name)
                    covered[y:y + h, x:x + w] += 1
                self.assertTrue((covered[seam:] == 1).all(), name)
                self.assertLessEqual(np.delete(covered, S.LANE[3], 0).max(), 1, name)      # the row where the lanes end is in both
            self.assertLess(max(how.get('flash', 0) + 2 for parts in layouts for _, how in parts), S.F.LENGTH)

    def test_nothing_shows_between_the_lanes_and_the_keys(self):
        """The game's lanes end at row 320, the keys began at 322: the movie flickered in the row between."""
        for upper in [((0, 322, 402, 73),), *(S.DOUBLES[n].upper(395) for n in S.DOUBLES)]:
            for (x, y, w, h), raised in zip(upper, (box for box, how in S.cuts(395, (), (), upper, (), S.EMPRESS))):
                self.assertEqual(raised, (x, S.LANE[3], w, h + 1))

    def test_the_wide_lanes_edge_ends_with_the_keys(self):
        self.assertEqual(S.KEY_COLUMNS[171], S.LANE_COLUMNS[169] + 2)

    def test_a_frame_for_each_layout_of_double_play(self):
        S.build(self.d / 'SIRIUSAC', self.d / 'MEGAMIX', lambda line: None)
        for name, most in (('double', 640 * 768), ('double_left', 640 * 832), ('double_wide', 640 * 1024 + 512 * 64)):  # the originals' sheets
            how = S.DOUBLES[name]
            c = T.Container((self.d / 'MEGAMIX' / S.OUT / 'iidx_red' / (name + '.if')).read_bytes())
            self.assertLessEqual(sum(w * h for w, h in c.sizes), most, name)
            for w, h in c.sizes:
                self.assertEqual((w % 128, h % 64), (0, 0))
            records = opening(c.meta)
            calls = {r['number']: r for r in records if r['kind'] == 3}
            self.assertEqual(sorted(calls), sorted((*range(14), 16, 17, *how.calls)), name)
            self.assertEqual(c.sprite(how.lane)[:2], (how.width, 321))
            self.assertEqual({c.sprite(how.keys[2] + n)[:2] for n in range(4)}, {(how.keys[1], S.KEYS[3])})
            self.assertEqual([calls[n]['path'][-1][1] for n in how.calls], list(how.lanes))
            for r in records:                                   # everything comes from off the screen or later from behind another, in time
                if r['kind'] == 0 and not r['blend']:
                    _, x, y = r['path'][0]
                    w, h = c.rects[r['number']][2:]
                    self.assertTrue(r['start'] or x + w <= 0 or x >= 640 or y + h <= 0 or y >= 480, (name, r['number']))
                    self.assertLessEqual(max(r['path'][-1][0], r['start']), S.EMBLEM)

    def test_the_movie_shows_in_the_windows_of_double_play_alone(self):
        whole = S.double(Image.new('RGBA', F.SIZE))
        clear = lambda img, x, y: not img.getpixel((x, y))[3]
        self.assertTrue(all(clear(whole, x, y) for x0, y0, x1, y1 in S.PANES for x, y in ((x0, y0), (x1 - 1, y1 - 1))))
        self.assertFalse(any(clear(whole, x, y) for x, y in ((0, 0), (320, 100), (200, 390), (75, 213))))
        for name in (*S.SIRIUS, *S.RESORT, *S.LINCLE):
            left, wide = S.double_left(whole, name), S.double_wide(whole, name)
            self.assertTrue(all(clear(left, x, y) for x in (378, 500, 620) for y in (30, 213, 390)), name)
            self.assertFalse(any(clear(left, x, y) for x in (0, 3, 100, 370, 630) for y in (30, 213, 390)), name)
            self.assertEqual(wide.getchannel('A').getextrema()[0], 255, name)

    def test_nothing_is_left_open_over_the_lower_plates(self):
        whole, plates, gauge = (Image.new('RGBA', F.SIZE) for _ in range(3))
        name, seam = 'gold', S.SEAMS.get('gold', S.SEAM)[0]
        plates.paste((0, 0, 200, 255), (0, seam + 6, 640, 480))
        gauge.paste((200, 0, 0, 255), (270, seam, 370, seam + 20))
        whole.paste((0, 90, 0, 255), (0, 0, 640, seam))
        whole.alpha_composite(gauge)
        whole.alpha_composite(plates)
        whole = S.double(whole)
        left, wide = S.double_left(whole, name, (plates, gauge)), S.double_wide(whole, name, (plates, gauge))
        self.assertEqual([left.getpixel((x, seam + 3)) for x in (8, 100, 380)], [(0, 90, 0, 255)] * 3)
        self.assertEqual(wide.getpixel((60, seam + 3)), (0, 90, 0, 255))
        self.assertEqual(left.getpixel((150, seam + 1)), (200, 0, 0, 255))     # the foot goes with the gauge
        self.assertEqual(left.getpixel((150, S.FEET_ENDS[name] + 4)), (0, 0, 200, 255))

    def test_the_displays_of_double_play_keep_to_their_places(self):
        for name in (*S.RESORT, *S.LINCLE):
            calls = S.moved(S.RESORT_DOUBLE, name, S.DOUBLE_MOVED)
            self.assertEqual(sorted(calls), sorted(S.DOUBLE), name)
            for digits, step in (((10, 11, 12), 15), ((7, 8), 9), ((8, 9), 13)):
                for a, b in zip(digits, digits[1:]):
                    self.assertEqual((calls[b][0] - calls[a][0], calls[b][1]), (step, calls[a][1]), name)

    def test_the_gauge_plate_is_drawn_out_without_gaps(self):
        img = Image.new('RGBA', F.SIZE)
        img.paste((40, 60, 80, 255), (0, 322, 640, 480))
        for name in (*S.SIRIUS, *S.RESORT, *S.LINCLE):
            wide = S.widened(img, name)
            seam = S.SEAMS.get(name, S.SEAM)[0]
            for y in (S.PLATE + 2, S.BOX, seam - 2):
                self.assertTrue(all(wide.getpixel((x, y))[3] for x in range(S.INSET, 401)), (name, y))
            self.assertTrue(all(wide.getpixel((x, 340))[3] for x in range(16, 344)), name)

    def test_the_gap_over_the_bpm_display_is_filled(self):
        img = Image.new('RGBA', F.SIZE)
        img.paste((40, 60, 80, 255), (0, 322, 640, 480))
        img.paste((0, 0, 0, 0), (238, 380, 402, 417))
        wide = S.widened(img, 'iidx_red')
        self.assertTrue(all(wide.getpixel((x, y))[3] for x in range(*S.GAP) for y in range(S.SEAM[0], 420)))

    def test_the_far_border_has_no_slot_for_a_progress_bar(self):
        img = Image.new('RGBA', F.SIZE)
        img.paste((40, 60, 80, 255), (615, 0, 640, 480))
        img.paste((40, 60, 80, 255), (0, 400, 640, 480))
        img.paste((255, 0, 0, 255), (618, 0, 622, 480))
        wide = S.widened(img, 'iidx_red')
        for y in (0, 200, 340):
            self.assertEqual({wide.getpixel((x, y)) for x in range(603, 624)}, {(40, 60, 80, 255)}, y)

    def test_the_far_border_goes_on_down_to_the_plates(self):
        img = Image.new('RGBA', F.SIZE)
        img.paste((40, 60, 80, 255), (615, 0, 640, 480))
        img.paste((40, 60, 80, 255), (0, 322, 640, 480))
        img.paste((255, 0, 0, 255), (615, 295, 640, 322))                       # the joint to 2P's plates
        for name in S.SIRIUS:
            wide = S.widened(img, name)
            self.assertEqual({wide.getpixel((610, y)) for y in range(S.SEAMS.get(name, S.SEAM)[0] - 1)}, {(40, 60, 80, 255)}, name)

    def test_the_marker_is_as_wide_as_a_bar_and_over_the_fortieth(self):
        img = Image.new('RGBA', F.SIZE, (190, 200, 200, 255))
        img.paste((60, 6, 6, 255), (180, 381, 240, 395))
        img.paste((0, 60, 50, 255), (10, 381, 180, 395))
        img.paste((203, 0, 0, 255), (179, 375, 182, 378))
        wide = S.widened(img, 'sirius')
        self.assertEqual([x for x in range(270, 380) if wide.getpixel((x, 376))[0] == 203], [*range(308, 313)])
        self.assertEqual([wide.getpixel((x, 385))[0] for x in (306, 307)], [0, 60])

    def test_two_players_percent_sign_stays_beside_a_turned_turntable(self):
        img = Image.new('RGBA', F.SIZE)
        img.paste((40, 60, 80, 255), (0, 322, 640, 480))
        img.paste((255, 0, 0, 255), (457, 352, 467, 370))
        self.assertEqual(S.keys(img)[3].getpixel((5, 35)), (255, 0, 0, 255))

    def test_a_turned_turntable_leaves_nothing_behind(self):
        img = Image.new('RGBA', F.SIZE, (40, 60, 80, 255))
        for middle in (35, 605):
            img.paste((255, 0, 0, 255), (middle - 17, 330, middle + 17, 364))
        for picture, gone in ((S.keys(img)[1], range(0, 40)), (S.keys(img)[3], range(130, 171))):
            self.assertFalse(any(picture.getpixel((x, 20)) == (255, 0, 0, 255) for x in gone))

    def test_score_and_max_combo_do_not_touch(self):
        visible = range(2, 15)                              # the rows of the game's 17 high digits that are lit
        for name in (*S.RESORT, *S.LINCLE):
            calls = S.moved(S.RESORT_CALLS, name)
            for combo, score in ((10, 11), (4, 5)):
                self.assertGreaterEqual(calls[combo][1] - calls[score][1], len(visible) + 2, name)

    def test_the_later_arcades_have_a_place_for_every_display(self):
        self.assertEqual(sorted(S.RESORT_CALLS), sorted(ours for _, ours in S.CALLBACKS))
        (self.d / 'JDZ' / 'contents' / 'data' / 'graph_data' / 'sys').mkdir(parents=True)
        sys = self.d / 'JDZ' / 'contents' / 'data' / 'graph_data' / 'sys'
        (sys / 'gmframe0.bin').write_bytes(b'broken')
        self.assertEqual(arcade_import.older_graphics(self.d / 'JDZ'), sys)
        self.assertEqual([n for n, _, _ in S.frames(sys)], list(S.RESORT))
        lincle = self.d / 'KDZ' / 'contents' / 'data' / 'graphic'
        lincle.mkdir(parents=True)
        (lincle / 'gmframe0.bin').write_bytes(b'broken')
        self.assertEqual(arcade_import.older_graphics(self.d / 'KDZ'), lincle)
        self.assertEqual([n for n, _, _ in S.frames(lincle)], list(S.LINCLE))
        said = []
        S.build(self.d / 'JDZ', self.d / 'MEGAMIX', said.append)
        self.assertEqual(len([line for line in said if 'skipped' in line]), len(S.RESORT))

    def test_the_launcher_knows_every_frame(self):
        text = (Path(__file__).resolve().parents[1] / 'offdisc' / 'launcher' / 'main.c').read_text(encoding='utf-8')
        listed = text[text.index('FRAME_DIR[] = {'):text.index('FRAME_NAME[]')]
        for name in (*S.SIRIUS, *S.RESORT, *S.LINCLE):
            self.assertIn('"%s"' % name, listed)

    def test_the_builder_passes_the_folder_on(self):
        v = dict(megamix=str(self.d), iso='', contents=str(self.d), work='', remod='', copy_to='', names={}, older='X; "Y Z" ;')
        o = dict(movies=True, skins=True, previews=True, revived='console', songs='all', extras=['skins'])
        rows = [builder_core.Row(s, 'run') for s in ('import', 'extras')]
        for line in builder_core.commands(rows, v, o).values():
            at = line.index('--older')
            self.assertEqual(line[at:at + 4], ['--older', 'X', '--older', 'Y Z'])
        self.assertIn('w_older', [r.text for r in builder_core.warnings(v, {'extras'})])
        v['older'] = str(self.d / 'SIRIUSAC')
        self.assertNotIn('w_older', [r.text for r in builder_core.warnings(v, {'extras'})])


class Moves(unittest.TestCase):
    def test_a_move_without_a_zoom_means_whole_size(self):
        from types import SimpleNamespace
        import arcade_layers  # noqa: F401 - it finds the bemani package
        from bemani.format.afp import AP2DefineSpriteTag, AP2PlaceObjectTag
        from bemani.format.afp.types import Matrix

        def tag(update, **which):
            place = AP2PlaceObjectTag.__new__(AP2PlaceObjectTag)
            place.update, place.transform = update, Matrix.identity()
            for name in ('scale', 'rotate', 'translate_xy', 'translate_z', '3d_grid'):
                setattr(place.transform, '_Matrix__%s_set' % name, which.get(name, False))
            return place
        big = Matrix.affine(a=3., b=.5, c=.5, d=3., tx=1., ty=2.)
        moved, faded, first = tag(True, translate_xy=True), tag(True), tag(False, translate_xy=True)
        clip = AP2DefineSpriteTag.__new__(AP2DefineSpriteTag)
        clip.tags = [moved, faded, first]
        self.assertEqual(big.update(moved.transform, False).xscale > 3, True)
        O.whole_moves([SimpleNamespace(), clip])
        self.assertEqual(big.update(moved.transform, False).as_dict(), {'a': 1., 'b': 0., 'c': 0., 'd': 1., 'tx': 0., 'ty': 0.})
        self.assertFalse(faded.transform._Matrix__scale_set or first.transform._Matrix__scale_set)


if __name__ == '__main__':
    unittest.main()
