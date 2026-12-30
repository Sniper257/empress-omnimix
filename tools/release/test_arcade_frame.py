import re
import shutil
import struct
import subprocess
import tempfile
import unittest
from pathlib import Path

import text_native as T

try:
    import numpy  # noqa: F401
    from PIL import Image
    import arcade_frame as F
except ImportError:
    F = None

OFFDISC = Path(__file__).resolve().parents[1] / 'offdisc'


@unittest.skipIf(F is None, 'Pillow or numpy is not installed')
class ArcadeFrame(unittest.TestCase):
    def container(self):
        first = [F.hud(F.FULL, Image.new('RGBA', F.FULL.lane[2:], (20, 20, 20, 255)))[n] for n in F.HUD]
        panel = Image.new('RGBA', (40, 30), (190, 255, 60, 255))
        panel.paste((0, 0, 0, 0), (0, 0, 10, 10))
        return first, panel, F.container([first, [panel]], [(3, F.CALLBACK, 0, 0), (0, len(F.HUD), 5, 322)])

    def test_a_sheet_has_no_two_pictures_on_one_place(self):
        import random
        choose = random.Random(5)
        for _ in range(20):
            sizes = tuple((choose.randrange(1, 90), choose.randrange(1, 60)) for _ in range(40))
            w, h, at = F.packed(sizes)
            boxes = [(x, y, x + a, y + b) for (x, y), (a, b) in zip(at, sizes)]
            self.assertTrue(all(b[2] <= w and b[3] <= h for b in boxes))
            for n, a in enumerate(boxes):
                self.assertFalse(any(a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3] for b in boxes[:n]))

    def test_colours_are_told_apart_as_by_numpy(self):
        import numpy as np
        import native_anim
        pixels = np.random.default_rng(3).integers(0, 4, (5000, 4)).astype(np.uint8) * 85
        want = np.unique(pixels, axis=0, return_inverse=True, return_counts=True)
        got = native_anim.distinct_colours(pixels, return_inverse=True, return_counts=True)
        for a, b in zip(want, got):
            np.testing.assert_array_equal(a.reshape(b.shape), b)

    def test_an_animation_that_is_there_twice_has_lines_of_its_own_each_time(self):
        """The game turns the places in them into addresses, once for every number that has them."""
        import native_anim as N
        native = N.Native(self.container()[2])
        native.animations = native.animations[:1] * 3
        meta = T.Container(native.packed()).meta
        count, table = struct.unpack_from('<H', meta, 4)[0], struct.unpack_from('<I', meta, 12)[0]
        starts = struct.unpack_from('<%dI' % count, meta, table)
        size = 36 * len(native.animations[0].records)
        self.assertEqual((count, len(set(starts))), (3, 3))
        self.assertEqual({meta[at:at + size] for at in starts}, {meta[starts[0]:starts[0] + size]})

    def test_the_game_reads_back_every_picture(self):
        first, panel, data = self.container()
        c = T.Container(data)
        self.assertEqual(len(c.rects), len(F.HUD) + 1)
        for n, p in enumerate(first + [panel]):
            w, h, px = c.sprite(n)
            self.assertEqual((w, h), p.size, n)
            self.assertEqual([v[3] > 0 for v in px], [v > 127 for v in p.getchannel('A').tobytes()], n)
        self.assertEqual(c.sprite(len(F.HUD))[2][-1][:3], (190, 255, 60))

    def test_a_sheet_keeps_its_pictures_apart(self):
        sizes = [(41, 321), (329, 158), (17, 321), (161, 42), (352, 70), (102, 88), (50, 322), (50, 88), (1, 1), (1, 1)]
        w, h, at = F.packed(tuple(sizes))
        used = set()
        for (x, y), (pw, ph) in zip(at, sizes):
            self.assertTrue(x + pw <= w <= 640 and y + ph <= h <= 1024)
            pixels = {(i, j) for i in range(x, x + pw) for j in range(y, y + ph)}
            self.assertFalse(used & pixels)
            used |= pixels
        self.assertGreater(len(used), .6 * w * h)
        self.assertEqual((w % F.PAGE[0], h % F.PAGE[1]), (0, 0))

    def test_its_animations(self):
        meta = T.Container(self.container()[2]).meta
        table = struct.unpack_from('<4H2I', meta)[5]
        starts = struct.unpack_from('<7I', meta, table)
        self.assertEqual(struct.unpack_from('<2H', meta, starts[0]), (3, F.CALLBACK))
        keys = struct.unpack_from('<I', meta, starts[0] + 36 + 20)[0]
        self.assertEqual(struct.unpack_from('<Hhh', meta, keys), (0, 5, 322))
        for at in (starts[0] + 72,) + starts[1:]:
            self.assertEqual(struct.unpack_from('<2H', meta, at), (0xffff, 0xffff))

    def test_the_runtime_names_the_same_sprites(self):
        source = (OFFDISC / 'arcade_frame.c').read_text(encoding='utf-8')
        names = re.search(r'enum \{ (AF_LIT.*?)AF_PERCENT', source, re.S).group(1)
        self.assertEqual([n.strip()[3:].lower() for n in names.split(',') if n.strip()], list(F.HUD[:F.HUD.index('percent0')]))
        widths = re.search(r'widths\[\]=\{([\d,]+)\}', source).group(1)
        self.assertEqual([int(v) for v in widths.split(',')], [F.word(n, c).width for n, c in F.LEVELS])
        self.assertIn('if(node[0]==%d)return arcade_hud(node);' % F.CALLBACK,
                      (OFFDISC / 'floating_hispeed.c').read_text(encoding='utf-8'))
        lanes = re.search(r'lane_spr:.*?\.byte ([\d, ]+)', (OFFDISC / 'songdb.S').read_text(encoding='utf-8'), re.S).group(1).split(', ')
        self.assertEqual([int(lanes[0]), int(lanes[2])], [F.HUD.index('lane'), F.HUD.index('lane_wide')])

    def test_the_drawing(self):
        cc = shutil.which('gcc') or shutil.which('cc')
        if not cc:
            self.skipTest('no C compiler')
        with tempfile.TemporaryDirectory() as d:
            exe = Path(d) / 'test'
            subprocess.run([cc, '-std=gnu99', str(OFFDISC / 'test_arcade_frame.c'), '-o', str(exe)], check=True)
            run = lambda *a: [l.split() for l in subprocess.run([str(exe), *a], capture_output=True, text=True, check=True).stdout.splitlines()]
            line = lambda name, *a: next(l[1:] for l in run(*a) if l[0] == name)
            native = ['0', '1', '2', '3', '4']
            for layout, on, files in (('0', '2', ['21', '22', '3', '4']), ('2', '1', ['1', '2', '11', '12'])):
                self.assertEqual(line('S', layout, '0', '0', '1'), [on, *files, '640', '480'])
                for players in '23':                                        # 2P or both: the game's own frame
                    self.assertEqual(line('S', layout, '0', '0', players)[:5], native)
            self.assertEqual(line('S', '4', '0', '0', '1')[:5], native)
            self.assertEqual(line('E', '0', '0', '0', '1'), native + ['640', '422'])   # another frame: as the game had it
            self.assertEqual(line('E', '2', '0', '0', '1'), native + ['602', '422'])
            self.assertEqual(int(line('M', '0', '1', '0', '1')[0]) + 366, 470)         # up to the score graph
            for layout in '02':
                for graph in '01':
                    self.layers(line('M', layout, graph, '0', '1'), line('V', layout, graph, '0', '1'))
            boxes = {F.FULL: ((133, 384, 163, 396), (57, 425, 105, 437), (119, 424, 162, 436), (268, 430, 374, 445),
                              (17, 399, 167, 409), (455, 17, 513, 45), (15, 23, 20, 308)),
                     F.WIDE: ((214, 384, 271, 396), (93, 425, 171, 437), (193, 424, 261, 436), (385, 430, 546, 445),
                              (29, 399, 270, 409), (27, 23, 34, 308))}
            for layout, version in (('0', F.FULL), ('2', F.WIDE)):
                sizes = {F.HUD.index(n): p.size for n, p in F.hud(version, Image.new('RGBA', version.lane[2:])).items()}
                drawn = [l for l in run(layout, '0', '0', '1') if l[0] in 'DP']
                self.assertGreater(len(drawn), 20)
                self.assertFalse([l for l in drawn if int(l[1]) >= len(F.HUD)])
                for l in drawn:
                    s, x, y, u, w, h, layer = map(int, l[1:])
                    self.assertEqual(layer, 28)
                    w, h = (w, h) if l[0] == 'P' else sizes[s]
                    self.assertTrue(any(a <= x and b <= y and x + w <= c and y + h <= e for a, b, c, e in boxes[version]), l)
            drawn = [l for l in run('2', '1', '0', '1') if l[0] == 'D' and int(l[1]) >= len(F.HUD)]
            self.assertEqual([(*map(int, l[1:4]), int(l[-1])) for l in drawn],
                             [(len(F.HUD) + n, *part[:2], 29) for n, part in enumerate(F.BACKDROP)])          # behind the frame

            tempos = lambda *a: [tuple(map(int, l[1:])) for l in run('T', *a)]
            self.assertEqual((tempos('0', '150', '-1'), tempos('0', '150', '150'), tempos('3', '95', '190')), ([], [], []))
            low, high = tempos('0', '190', '95')[:4], tempos('0', '190', '95')[4:]
            self.assertEqual(low, [(144, 266, 452, 100, 28), (139, 279, 458, 100, 28), (143, 272, 458, 100, 28), (134, 265, 458, 30, 28)])
            self.assertEqual(high, [(145, 354, 452, 100, 28), (134, 368, 458, 100, 28), (143, 361, 458, 100, 28), (135, 354, 458, 100, 28)])
            self.assertEqual([[l[0] for l in tempos(frame, '95', '190')[::4]] for frame in '12'], [[146, 147]] * 2)

            gauge = lambda *a: [tuple(map(int, l[1:])) for l in run('G', *a)]
            self.assertEqual(gauge('109', '29', '22'), [(130, 23, 381, 99, 28, 100), (130, 23, 381, 100, 28)])     # lit: its light over it
            self.assertEqual(gauge('109', '29', '45')[0][3], 0)                        # and gone every 45 frames
            self.assertEqual((gauge('109', '30', '22'), gauge('109', '50', '22')), ([(130, 23, 381, 20, 28)],) * 2)
            self.assertEqual((gauge('109', '39', '0'), gauge('146', '39', '0')), ([(131, 23, 381, 100, 28)], [(133, 23, 381, 100, 28)]))

    def layers(self, movie, view):
        """A layer made for all of the standard movie (162, 0, 314 x 416) covers the moved one, by 3 pixels at most."""
        x, y, w, h = map(int, movie)
        at, zoom, pane = [int(v) for v in view[:2]], [float(v) / 100 for v in view[2:4]], [int(v) for v in view[4:]]
        for start, size, first, last, a, z in ((x, w, 162, 476, at[0], zoom[0]), (y, h, 0, 416, at[1], zoom[1])):
            self.assertLessEqual(-3, a + first * z - start)
            self.assertLessEqual(a + first * z - start, 1)
            self.assertLessEqual(-1, a + last * z - start - size)
            self.assertLessEqual(a + last * z - start - size, 4)
        self.assertGreaterEqual(pane[0], max(x, 0))
        self.assertGreaterEqual(pane[1], max(y, 0))
        self.assertLessEqual(pane[0] + pane[2], min(x + w, 640))
        self.assertLessEqual(pane[1] + pane[3], min(y + h, 480))


if __name__ == '__main__':
    unittest.main()
