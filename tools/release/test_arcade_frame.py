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
        first = [F.hud(Image.new('RGBA', F.LANE[2:], (20, 20, 20, 255)))[n] for n in F.HUD]
        panel = Image.new('RGBA', (40, 30), (190, 255, 60, 255))
        panel.paste((0, 0, 0, 0), (0, 0, 10, 10))
        return first, panel, F.container([first, [panel]], [(3, F.CALLBACK, 0, 0), (0, len(F.HUD), 5, 322)])

    def test_the_game_reads_back_every_picture(self):
        first, panel, data = self.container()
        c = T.Container(data)
        self.assertEqual(len(c.rects), len(F.HUD) + 1)
        for n, p in enumerate(first + [panel]):
            w, h, px = c.sprite(n)
            self.assertEqual((w, h), p.size, n)
            self.assertEqual([v[3] > 0 for v in px], [v > 127 for v in p.getchannel('A').tobytes()], n)
        self.assertEqual(c.sprite(len(F.HUD))[2][-1][:3], (190, 255, 60))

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
        self.assertEqual([n.strip()[3:].lower() for n in names.split(',') if n.strip()], list(F.HUD[:8]))
        self.assertEqual(F.HUD.index('percent0'), 8)
        widths = re.search(r'widths\[\]=\{([\d,]+)\}', source).group(1)
        self.assertEqual([int(v) for v in widths.split(',')], [F.word(n, c).width for n, c in F.LEVELS])
        self.assertIn('if(node[0]==%d)return arcade_hud(node);' % F.CALLBACK,
                      (OFFDISC / 'floating_hispeed.c').read_text(encoding='utf-8'))

    def test_the_drawing(self):
        cc = shutil.which('gcc') or shutil.which('cc')
        if not cc:
            self.skipTest('no C compiler')
        with tempfile.TemporaryDirectory() as d:
            exe = Path(d) / 'test'
            subprocess.run([cc, '-std=gnu99', str(OFFDISC / 'test_arcade_frame.c'), '-o', str(exe)], check=True)
            run = lambda *a: [l.split() for l in subprocess.run([str(exe), *a], capture_output=True, text=True, check=True).stdout.splitlines()]
            window = lambda *a: next((l[1:5], l[5:]) for l in run(*a) if l[0] == 'M')
            self.assertEqual(window('l', '0', '0', '1'), (['168', '0', '480', '480'], ['11', '12']))
            self.assertEqual(window('f', '0', '0', '1'), (['137', '44', '366', '366'], ['21', '22']))
            self.assertEqual(int(window('f', '1', '0', '1')[0][0]) + 366, 470)          # up to the score graph
            self.assertEqual(window('f', '0', '0', '2')[1], ['1', '2'])                  # 2P or both: the game's own frame
            self.assertEqual(window('f', '0', '0', '3')[1], ['1', '2'])
            lines = run('f', '0', '0', '1')
            self.assertEqual(lines[-1], ['E', '0', '1', '2'])                            # another frame: the game's file is back
            self.assertEqual(lines[-2], ['L', '137', '44', '117', '88', '0'])
            sizes = {F.HUD.index(n): p.size for n, p in F.hud(Image.new('RGBA', F.LANE[2:])).items()}
            boxes = ((133, 384, 163, 396), (57, 425, 105, 437), (119, 424, 162, 436), (268, 430, 374, 445), (17, 399, 167, 409),
                     (455, 17, 513, 45), (15, 23, 20, 308))
            for l in (l for l in lines if l[0] in 'DP'):
                s, x, y, u, w, h = map(int, l[1:])
                w, h = (w, h) if l[0] == 'P' else sizes[s]
                self.assertTrue(any(a <= x and b <= y and x + w <= c and y + h <= e for a, b, c, e in boxes), l)


if __name__ == '__main__':
    unittest.main()
