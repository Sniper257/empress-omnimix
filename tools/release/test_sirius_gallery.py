"""SIRIUS PS2's gallery: its pictures (sirius_gallery.py) and its rules (offdisc/gallery.c)."""
import re
import struct
import subprocess
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace as Record
from unittest import mock

try:
    from PIL import Image
    import native_anim as N
    import sirius_gallery as G
except ImportError:
    G = None
import fast_lzss
from bga_codec import lzss_encode
import text_native

OFFDISC = Path(__file__).resolve().parents[1] / 'offdisc'
define = lambda name: int(re.search(r'#define %s (\w+)' % name, ''.join((OFFDISC / f).read_text(encoding='utf-8') for f in ('songdb.h', 'gallery.c')))[1], 0)


class Rules(unittest.TestCase):
    def test_rules(self):
        with tempfile.TemporaryDirectory() as t:
            exe = Path(t) / 'gallery'
            subprocess.run(['gcc', '-m32', '-std=gnu11', '-w', '-I', OFFDISC, OFFDISC / 'test_gallery.c', '-o', exe], check=True)
            subprocess.run([exe], check=True)

    def test_the_compiled_decoder_is_the_plain_one(self):
        for data in (b'a', b'abcabcabcabcabc', bytes(range(256)) * 20, b'\0' * 5000):
            packed = lzss_encode(data)
            self.assertEqual(fast_lzss.lzss(packed, len(data)), data)
            self.assertEqual(text_native.lzss(packed, len(data)), data)
        for wrong in (b'', b'\xff', b'\0\1'):
            self.assertRaises(ValueError, fast_lzss.lzss, wrong, 9)


@unittest.skipIf(G is None, 'Pillow or numpy is not installed')
class Pictures(unittest.TestCase):
    def test_the_places_are_those_the_runtime_counts_on(self):
        self.assertEqual(len(G.SCENES) + 8, define('GALLERY_FILES'))
        self.assertEqual(3 + 8 + len(G.RANKS) + len(G.SCENES), define('GALLERY_PLACES'))
        self.assertEqual((G.RANKS[0], G.RANKS[18]), (define('GALLERY_SP_RANKS'), define('GALLERY_DP_DANS')))
        characters = [G.sirius_pictures.CHARACTERS.index(define('GALLERY_CHARACTERS') + n) for n in range(3)]
        self.assertEqual(characters, [0, 1, 2])
        first = re.search(r'i < GALLERY_OWN \? %d \+ i : (\d+) \+' % G.SMALL, (OFFDISC / 'launcher' / 'main.c').read_text(encoding='utf-8'))
        self.assertEqual((int(first[1]), G.MORE), (G.LAST, define('GALLERY_PLACES') - define('GALLERY_OWN')))
        self.assertEqual(G.OWN, 7)                      # place 48, as the Builder says

    def test_the_later_arcades_pictures_for_a_stage_more_are_those_the_launcher_takes(self):
        import lincle_gallery
        launcher = (OFFDISC / 'launcher' / 'main.c').read_text(encoding='utf-8')
        places = [int(n) for n in re.search(r'lincle\[BEHIND_FILES\] = \{ ([\d, ]+) \}', launcher)[1].split(',')]
        first = (OFFDISC / 'gallery.c').read_text(encoding='utf-8')
        self.assertIn('LINCLE_TITLE = 6, LINCLE_RINGS, LINCLE_BOSS, LINCLE_GUARDIAN, LINCLE_SHADE, LINCLE_DIAVOLO', first)
        self.assertEqual([lincle_gallery.SECRETS[n - 2][0] for n in places], ['result_boss_onemore_basic', 'result_boss_onemore', 'result_boss_extra', 'result_boss'])
        songs = re.search(r'event_songs\[\]\[EVENT_SONGS\] = \{.+?\},\s*\{(.+?)\}', (OFFDISC / 'launcher' / 'courses.h').read_text(encoding='utf-8'), re.S)[1].split(',')
        resort = [int(n) for n in re.search(r'resort\[BEHIND_FILES\] = \{ ([\d, ]+) \}', launcher)[1].split(',')]
        self.assertEqual([int(songs[n]) for n in resort if n], [18032, 18051])

    def test_what_stands_behind_a_result_that_reached_a_stage_more(self):
        import sirius_screens
        self.assertEqual(sirius_screens.RESULT[17:20], ['RESULT_EXPERTBG', 'RESULT_EXPERTBG_1P', 'RESULT_EXPERTBG_2P'])      # 0x25c8fc, for 0x1a to 0x1f
        self.assertEqual([name for _, name in G.sirius_pictures.BEHIND], ['ONEMORE', 'ONEMORE2', 'EXTRA'])
        self.assertLessEqual({folder for folder, _ in G.sirius_pictures.BEHIND}, {*G.sirius_pictures.FOLDERS})
        self.assertIn('look_file("%s", i)' % G.sirius_pictures.BEHIND_FILE, (OFFDISC / 'launcher' / 'main.c').read_text(encoding='utf-8'))

    def test_ten_columns_stand_on_the_screen(self):
        sprites, animations = [object() for _ in range(105)], [N.Animation([], 80) for _ in range(18)]
        record = lambda kind, what, x, y: N.Record(kind, what, 0, 0, 80, (0, 0), [[(0, x, y, 0)], [], [(4, 100)], []])
        cell = lambda n: (20 + n // 5 * 60, 82 + n % 5 * 48)
        for n in G.LISTS:
            animations[n].records = [record(N.SPRITE, sprites[G.CELLS[0]], *cell(k)) for k in G.EMPRESS] + [record(N.CALLBACK, k, *cell(k)) for k in G.EMPRESS]
        for screen, list_ in ((G.COMING, 9), (G.STANDING, 12)):
            animations[screen].records = [record(N.ANIMATION, animations[list_], 381 - 320, 0), record(N.SPRITE, sprites[G.MARK], 500, 151)]
        G.wider(sprites, animations)
        for screen, list_ in ((G.COMING, 9), (G.STANDING, 12)):
            left = next(r for r in animations[screen].records if r.what is animations[list_]).keys[0][0][1]
            places = {r.what: r.keys[0][0][1:3] for r in animations[list_].records if r.kind == N.CALLBACK}
            self.assertEqual([places[define('GALLERY_FURTHER') + k] for k in range(G.MORE)], [cell(40 + k) for k in range(G.MORE)])
            self.assertEqual(sum(r.kind == N.SPRITE for r in animations[list_].records), define('GALLERY_PLACES'))
            self.assertTrue(0 <= left + cell(0)[0] and left + cell(49)[0] + G.THUMB[0] <= 640)
        self.assertRaises(ValueError, G.wider, sprites, animations)

    def test_a_scene_is_its_last_moment_without_text(self):
        image = lambda colour, size: Image.new('RGBA', size, colour)
        sprites = {'LIFE_DECIDE_BG': image('blue', (640, 480)), 'CHARA_A_KIHON': image('red', (10, 10)), 'CHARA_B_KIHON': image('lime', (10, 10)), 'TEXT': image('white', (640, 480)), 'CHARA_NAME_A': image('white', (640, 480))}
        sprites['CHARA_A_KIHON'].putpixel((0, 0), (255, 255, 0, 255))
        def record(name, x, y, end=30, zoom=100, pivot=(5, 5)):
            return Record(name=name, end=end, keys=[[(0, 0, 0, 0), (9, x, y, 0)], [(0, zoom, 100, 0)]], pivot=pivot)
        records = [record('TEXT', 0, 0, pivot=(0, 0)), record('CHARA_NAME_A', 0, 0, pivot=(0, 0)), record('CHARA_B_KIHON', 300, 100, end=10), record('CHARA_A_KIHON', 100, 100, zoom=-100), record('LIFE_DECIDE_BG', 320, 240, pivot=(320, 240))]
        arcade = Record(animations={'TEXT_003': Record(records=records, length=30)}, named=lambda r: r.name, image=lambda n: sprites[n].copy())
        out = G.scene(arcade, 3)
        self.assertEqual([out.getpixel(at)[:3] for at in ((0, 0), (300, 100), (96, 96), (104, 95))], [(0, 0, 255), (0, 0, 255), (255, 0, 0), (255, 255, 0)])

    def test_the_players_own_picture_is_whole_and_in_the_middle(self):
        with tempfile.TemporaryDirectory() as t:
            path = Path(t) / 'own.png'
            Image.new('RGB', (100, 200), 'red').save(path)
            out = G.own(path)
        self.assertEqual((out.size, [out.getpixel(at)[:3] for at in ((0, 240), (320, 0), (320, 479))]), ((640, 480), [(0, 0, 0), (255, 0, 0), (255, 0, 0)]))

    def test_a_sheet_gets_other_pictures_and_more(self):
        red, green, blue = (Image.new('RGBA', (16, 16), c) for c in ('red', 'lime', 'blue'))
        sheet = N.sheet((64, 32), [(0, 0), (16, 0)], [red, red])
        meta = struct.pack('<4H2I', 0, 1, 0, 2, 32, 48).ljust(16, b'\0') + struct.pack('<2H', 64, 32).ljust(16, b'\0') + struct.pack('<8H', 0, 0, 16, 16, 16, 0, 16, 16)
        parts = [N.encoded_chunk(meta), N.encoded_chunk(sheet)]
        data = struct.pack('<2H', 20, 1) + struct.pack('<4I', len(meta), len(parts[0]), len(sheet), len(parts[1])) + b''.join(parts)
        out = N.extended(data, 0, {0: green, 1: None}, [((32, 0), blue)])
        held = N.T.Container(out)
        size, rects = struct.unpack_from('<HI', held.meta, 6)
        self.assertEqual((size, struct.unpack_from('<4H', held.meta, rects + 16)), (3, (32, 0, 16, 16)))
        import numpy as np
        raw = np.frombuffer(held.chunk(1), np.uint8)
        pixels = N.palette_of(raw)[raw[1024:][N.X.layout(64, 32)].reshape(32, 64)]
        self.assertEqual([tuple(pixels[4, x]) for x in (4, 40)], [(0, 255, 0, 255), (0, 0, 255, 255)])
        self.assertEqual(pixels[4, 20][3], 0)
        self.assertRaises(ValueError, N.extended, data, 0, {}, [((8, 0), blue)])
        self.assertRaises(ValueError, N.extended, data, 0, {}, [((32, 0), blue)], 99)


if __name__ == '__main__':
    unittest.main()
