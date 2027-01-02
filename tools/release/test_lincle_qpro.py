"""Lincle's Qpros: their sheets and corners (lincle_qpro.py), dressing and drawing (offdisc/qpro.c)."""
import json
import re
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lincle_qpro as Q  # noqa: E402
import lincle_qpro_own as W  # noqa: E402
import lincle_qpro_screen as S  # noqa: E402
import lincle_shop as G  # noqa: E402
from builder_text import TEXT  # noqa: E402
import native_anim as N  # noqa: E402
import resort_timing  # noqa: E402
import sirius_timing  # noqa: E402
from fast_lzss import lzss  # noqa: E402

OFFDISC = Path(__file__).resolve().parents[1] / 'offdisc'
CODE = (OFFDISC / 'qpro.c').read_text(encoding='utf-8')
numbers = lambda name: [eval(n) for n in re.search(re.escape(name) + r'.*?= \{([^}]*)\}', CODE).group(1).split(',')]


def chunks(data):
    at, sheets = struct.unpack_from('<2H', data)
    out = []
    for whole, packed in struct.iter_unpack('<2I', data[at - 8 * (sheets + 1):at]):
        out.append(lzss(data[at:at + packed], whole))
        at += packed
    return out


class LincleQpro(unittest.TestCase):
    def test_the_runtime(self):
        for name in 'test_qpro', 'test_dellar', 'test_qpro_screen', 'test_stage_result', 'test_result_leave':
            with self.subTest(name), tempfile.TemporaryDirectory() as t:
                exe = Path(t) / name
                subprocess.run(['gcc', '-m32', '-std=gnu11', '-w', '-I', OFFDISC, OFFDISC / (name + '.c'), '-o', exe], check=True)
                subprocess.run([exe], check=True, stdout=subprocess.DEVNULL)

    def test_the_runtime_knows_the_plates_of_fast_and_slow_by_their_size(self):
        text = (OFFDISC / 'stage_result.c').read_text(encoding='utf-8')
        wide = [int(n) for n in re.search(r'wide = look_is\(GAME_SIRIUS\) \? (\d+) : (\d+)', text).groups()]
        self.assertEqual(wide, [sirius_timing.WIDTH, resort_timing.WIDTH])

    def test_both_sides_have_the_same_numbers(self):
        self.assertEqual(numbers('qpro_count[QPRO_KINDS]'), [len(Q.PARTS[k]) for k in Q.KINDS])
        self.assertEqual(numbers('qpro_bytes[QPRO_KINDS]'), [Q.BYTES[k] for k in Q.KINDS])
        shown = re.search(r'shown\[QPRO_PICTURES\] = \{([^}]*)\}', CODE).group(1).replace('QPRO_FACES', '3')
        self.assertEqual([Q.SPRITES[int(n)] for n in shown.split(',')], list(Q.ORDER))
        self.assertEqual(sum(len(p) for p in Q.PARTS.values()), 223)
        self.assertTrue(all(len(p) == len(set(p)) for p in Q.PARTS.values()))

    def test_the_shop_says_what_the_kingdom_does(self):
        shop, kingdom, screen = ((OFFDISC / name).read_text(encoding='utf-8') for name in ('shop.c', 'kingdom.c', 'qpro_screen.c'))
        sold = re.findall(r'\{ TREASURE_(\w+), (\d), (\d+) \}', shop)
        self.assertEqual(len(sold), len(S.DOES))
        self.assertEqual(len(sold), len(S.ICONS))
        tenths = [int(n) for n in re.search(r'tenths\[\] = \{([^}]*)\}', kingdom).group(1).split(',')]
        for (treasure, level, _), does, icon in zip(sold, S.DOES, S.ICONS):
            self.assertEqual(int(icon[-2:]), int(level))
            self.assertTrue(icon.startswith({'DERA': 'i_nec', 'EXPERIENCE': 'i_ring', 'RANK': 'i_trz'}[treasure]))
            if treasure != 'RANK':
                self.assertTrue(does.endswith(' X%g' % (tenths[int(level)] / 10)))
        # the sprites after the parts, in qpro_screen.c's order
        names = dict(QPRO_PLACES=223, SHOP_KINDS=14, QPRO_STARS=3, TREASURES=3, SHOP_TREASURES=11, NARRATOR_SONGS=2, BOSSES=9)
        at = 0
        for item in re.search(r'enum \{ (QS_KIND.*?) \}', screen, re.S).group(1).split(','):
            name, _, value = item.strip().partition(' = ')
            names[name] = at = eval(value, {}, names) if value else at + 1
        words = [*S.WORDS, *S.ICONS, *S.ICONS, 'slot', 'chosen', *S.OR, *range(9), *range(9), 'left', 'right', '-1', 'goods']
        for name, word in ('QS_DIGIT', '0'), ('QS_MONTH', 'STEP UP - JANUARY'), ('QS_PRICE', 'PRICE'), ('QS_WORN', 'EQUIPPED'), ('QS_MISSING', 'NOT ENOUGH DELLAR'), ('QS_BUYS', 'BUY THIS ITEM?'), ('QS_BEAT', 'DEFEAT'), ('QS_LEVEL', 'REQUIRES LEVEL'), ('QS_TREASURE', 'NECKLACE'), ('QS_ICON', 'i_nec01'), ('QS_CHOSEN', 'chosen'), ('QS_OR_COMBO', S.OR[1]), ('QS_LEFT', 'left'), ('QS_LESS', '-1'), ('QS_GOODS', 'goods'):
            self.assertEqual(words[names[name] - names['QS_KIND']], word)
        self.assertEqual(len(words), names['QS_GOODS'] - names['QS_KIND'] + 1)

    def test_the_large_pictures_are_the_shops(self):
        header, screen, art = ((OFFDISC / name).read_text(encoding='utf-8') for name in ('songdb.h', 'qpro_screen.c', 'custom_art.h'))
        self.assertEqual(G.VIEW, tuple(map(int, re.search(r'QS_VIEW_BYTES \(1024 \+ (\d+) \* (\d+)\)', screen).groups())))
        offer = G.lincle_customize.OFFER
        # frames, covers, turntables, explosions, music, voices, notes, FULL COMBOs: as many as shop.c has
        counts = len(offer.frames) + 1, 36 + len(offer.covers) - len(G.IN_PLACE), 9 + len(offer.turntables), 9 + len(offer.explosions), 1 + offer.musics, 3, G.note_choices.KINDS, len(G.note_choices.COMBOS)
        self.assertEqual(sum(counts), int(re.search(r'SHOP_PLACES (\d+)', header).group(1)))
        self.assertEqual(G.IN_PLACE, tuple(map(int, re.search(r'COVERS_IN_PLACE \{([^}]*)\}', art).group(1).split(','))))
        self.assertEqual(len(G.view(Image.new('RGBA', (54, 33), (1, 2, 3, 255)))), 1024 + G.VIEW[0] * G.VIEW[1])

    def test_a_treasure_without_its_mark(self):
        ring = Image.new('RGBA', (20, 24))
        ring.paste((9, 8, 7, 255), (12, 1, 14, 8))
        ring.paste((0, 255, 255, 255), S.MARK)
        self.assertEqual([S.unmarked(ring, False).getpixel((x, 4)) for x in (5, 6, 7, 1)], [(0, 0, 0, 0), (9, 8, 7, 255), (9, 8, 7, 255), (0, 0, 0, 0)])
        chain = S.unmarked(ring, True)
        self.assertEqual(chain.getpixel((2, 2))[3], 0)

    def test_pictures_lie_beside_each_other(self):
        for size, pictures in Q.SHEETS.values():
            self.assertFalse(size[0] % 128 or size[1] % 16)
            used = np.zeros(size[::-1], int)
            for x, y, w, h in pictures.values():
                self.assertTrue(x + w <= size[0] and y + h <= size[1])
                used[max(0, y - 1):y + h, max(0, x - 1):x + w] += 1         # with a point between them
            self.assertLessEqual(used.max(), 2)
            self.assertFalse(any(used[y:y + h, x:x + w].max() > 1 and used[y:y + h - 1, x:x + w - 1].max() > 1 for x, y, w, h in pictures.values()))

    def test_a_part_keeps_its_pictures(self):
        red, blue = Image.new('RGBA', (50, 100), (255, 0, 0, 255)), Image.new('RGBA', (50, 100), (0, 0, 255, 128))
        raw = Q.sheet('hand', {'hand_r': red, 'hand_l': blue})
        self.assertEqual(len(raw), Q.BYTES['hand'])
        (w, h), places = Q.SHEETS['hand']
        index = np.frombuffer(raw, np.uint8)[1024:][N.X.layout(w, h)].reshape(h, w)
        seen = N.palette_of(raw)[index]
        self.assertEqual(tuple(seen[50, 20]), (255, 0, 0, 255))
        self.assertEqual(tuple(seen[50, 60, :3]), (0, 0, 255))
        self.assertEqual(seen[50, 50, 3], 0)

    def test_swimwear_is_never_read(self):
        for kind, names in Q.LEFT_OUT.items():
            for name in names:
                self.assertIn(name, Q.PARTS[kind])
                self.assertIsNone(Q.there(kind, name, lambda n: self.fail('read ' + n)))

    def test_a_larger_picture_grows_from_its_corner(self):
        corner = (10., 20.), (90., 20.), (10., 100.), (90., 100.)
        frame = [SimpleNamespace(name='qp_' + n, corners=corner) for n in Q.ORDER]
        actions = SimpleNamespace(bytecode=SimpleNamespace(actions=[1]))
        clip = SimpleNamespace(tags=[actions], frames=[SimpleNamespace(start_tag_offset=0)] * Q.FRAMES)
        file = SimpleNamespace(r=SimpleNamespace(swfs={Q.MOTION: clip}, textures={'qp_' + n: Image.new('L', (80, 80)) for n in Q.ORDER}))
        with mock.patch('afp_native.Clips', lambda f: SimpleNamespace(traced=lambda c: [frame] * Q.FRAMES)):
            made = Q.corners(file)
        self.assertEqual(made[0][Q.ORDER.index('head')], (160, 320, 1440, 320, 160, 320 + 83 * 16))
        self.assertFalse(actions.bytecode.actions)

    def test_the_container(self):
        motion = [[(f, p, 1, 2, 3, -4) for p in range(12)] for f in range(Q.FRAMES)]
        meta, *sheets = chunks(Q.container(2, motion))
        zero, count, animations, sprites, rects, more = struct.unpack_from('<4H2I', meta)
        self.assertEqual((zero, count, animations, sprites), (0, 10, 0, 2 * len(Q.SPRITES)))
        self.assertEqual([len(s) for s in sheets], [Q.BYTES[k] for k in Q.KINDS] * 2)
        self.assertEqual(struct.unpack_from('<4H', meta, rects + 8 * (len(Q.SPRITES) + 1)), (0, 6 * 1024, 80, 120))
        self.assertEqual(struct.unpack_from('<6h', meta, more + 12 * (12 * 99 + 11)), motion[99][11])


class OwnPictures(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name) / 'own'

    def test_templates_are_nothing_until_something_is_drawn(self):
        self.assertEqual(sorted(W.write_templates(self.folder)), sorted(W.FILES))
        self.assertEqual(W.write_templates(self.folder), [])            # never over what is there
        own = W.Own(self.folder)
        self.assertFalse(own.parts)
        self.assertEqual([found[:2] for found in own.found], [(name, 'blank') for name in W.FILES])

    def painted(self, name, times=1, but=()):
        image = W.template(name)
        for piece, (x, y, w, h) in W.FILES[name][2].items():
            if piece not in but:
                image.paste((200, 30, 30, 255), (x + 4, y + 4, x + w - 4, y + h - 4))
        self.folder.mkdir(exist_ok=True)
        image.resize((image.width * times, image.height * times), 0).save(self.folder / name)

    def test_a_drawing_takes_the_place(self):
        self.painted('july-hair.png', 4)
        self.painted('boss-body.png', but=('body_b',))
        own = W.Own(self.folder)
        self.assertEqual(set(own.parts), {('hair', 'bikini1'), ('body', 'shikiyoku')})
        hair = own('hair', 'bikini1')
        self.assertEqual(hair['hair_b'].size, (80, 120))
        self.assertEqual(hair['hair_b'].getpixel((40, 90)), (200, 30, 30, 255))
        self.assertEqual(hair['hair_b'].getpixel((0, 50))[3], 0)        # the frame is gone
        self.assertNotIn('body_b', own('body', 'shikiyoku'))
        self.assertEqual(len(Q.sheet('body', own('body', 'shikiyoku'))), Q.BYTES['body'])

    def pieces(self, name, sizes=None):
        folder = self.folder / name[:-4]
        folder.mkdir(parents=True)
        for piece, (_, _, w, h) in W.FILES[name][2].items():
            size = (sizes or {}).get(piece, (w, h))
            if size:
                Image.new('RGBA', size, (20, 160, 40, 255)).save(folder / ('qp_%s.png' % piece))

    def test_a_folder_with_a_picture_for_each_piece(self):
        self.painted('july-hand.png')
        self.pieces('july-hand.png', {'hand_l': (50, 100)})             # four of the arcade's are as wide
        self.pieces('july-head.png', {'head': (160, 180)})              # two of its as high, here twice the size
        self.pieces('boss-body.png', {'body_b': None})
        own = W.Own(self.folder)
        self.assertEqual([W.said(*found) for found in own.found], [
            "july-head/: used for July's head", "july-hand/: used for July's hands", "boss-body/: used for the second boss's clothes"])
        self.assertEqual(own('hand', 'bikini1')['hand_l'].size, (46, 100))
        self.assertEqual(own('hand', 'bikini1')['hand_l'].getpixel((20, 50)), (20, 160, 40, 255))     # not the sheet's
        self.assertEqual(own('head', 'bikini1')['head'].size, (80, 83))
        for kind, name in own.parts:
            self.assertEqual(len(Q.sheet(kind, own(kind, name))), Q.BYTES[kind])
        self.assertEqual(len(W.sources(self.folder)), 9)                # a change of any of them makes the menus anew

    def test_a_folder_that_does_not_fit_is_said(self):
        self.pieces('july-head.png', {'head': (120, 120)})
        self.pieces('july-body.png', {'arm_l': None})
        (self.folder / 'july-hair').mkdir()
        Image.new('RGBA', (80, 80)).save(self.folder / 'july-hair' / 'front.png')
        (self.folder / 'july-hand').mkdir()                             # empty: as if it were not there
        own = W.Own(self.folder)
        self.assertFalse(own.parts)
        self.assertEqual([W.said(*found) for found in own.found], [
            'july-head/qp_head.png: is 120x120, it must be 80x80 or 2 to 8 times that. Not used',
            'july-hair/: has no picture with a name the game knows: qp_hair_b.png, qp_hair_f.png. Not used',
            'july-body/: nothing is drawn for: left arm. Not used'])

    def test_what_does_not_fit_is_said(self):
        self.folder.mkdir()
        Image.new('RGBA', (150, 120)).save(self.folder / 'july-hair.png')
        self.painted('july-body.png', but=('arm_l',))
        (self.folder / 'july-head.png').write_text('no picture')
        own = W.Own(self.folder)
        self.assertFalse(own.parts)
        self.assertEqual([W.said(*found) for found in own.found], [
            'july-head.png: is not a picture that can be read. Not used', 'july-hair.png: is 150x120, it must be 160x120 or 2 to 8 times that. Not used',
            'july-body.png: nothing is drawn for: left arm. Not used'])

    def test_the_builder_has_words_for_all_of_it(self):
        states = ('used', {}), ('size', {'size': '1x1', 'need': '2x2'}), ('unreadable', {}), ('empty', {'pieces': [0, 10]}), ('blank', {}), ('absent', {}), ('names', {'need': 'x'})
        for text in TEXT.values():
            self.assertEqual((len(text['q_files'].split('|')), len(text['q_pieces'].split('|'))), (len(W.FILES), len(W.PIECES)))
            for name in W.FILES:
                for state, values in states:
                    self.assertIn(name, W.said(name, state, values, text))

    def test_the_builder_asks_by_a_command(self):
        answer = lambda *more: json.loads(subprocess.run([sys.executable, '-B', W.__file__, self.folder, *more], check=True, capture_output=True, text=True).stdout)
        self.assertEqual(answer('--write'), {'written': list(W.FILES), 'found': [[name, 'blank', {}] for name in W.FILES], 'figures': []})
        self.assertEqual(answer()['written'], [])

    def test_every_file_is_for_a_part_that_is_left_out(self):
        self.assertEqual({(k, n) for k, n, *_ in W.FILES.values()}, {(k, n) for k, names in Q.LEFT_OUT.items() for n in names})


if __name__ == '__main__':
    unittest.main()
