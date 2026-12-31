import importlib.util
import re
import struct
import subprocess
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

import numpy as np

TOOLS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOLS / 'release'))
import sirius_club as C  # noqa: E402

HARNESS = r'''
#include <stdio.h>
#include <string.h>
#include <math.h>
#define CLUB_TEST
static unsigned char memory[1<<20] __attribute__((aligned(64)));
static unsigned int slot[4]={0x1234};
#define club_model() memory
static int unpacked;
#define club_unpacked() unpacked
#define club_layer() 0
#define club_order(layer) slot
#define club_address(p) ((u32)((u8 *)(p)-memory))
#define club_int(f) ((int)lrintf(f))
static int club_sign(float f) {return f<0?-1:f>0;}
#define LOOP_PAD()
#include "club.c"
int main(int n, char **a)
{
    FILE *f=fopen(a[1],"rb");
    if (!club_draw())puts("none");
    fread(memory,1,sizeof memory,f);
    if (club_draw() || slot[0]!=0x1234)return 2;        /* the space is known before the model is all there */
    unpacked=1;
    for (int i=0;i<5;i++) {
        slot[0]=0x1234;
        if (!club_draw())return 1;
        u32 *list=(u32 *)(memory+slot[0]);
        u64 *q=(u64 *)list;
        u32 words=(list[0]&0xffff)*2+2,at=0;
        while (at<words && q[at+1]!=0x55dd1)at+=2;
        u32 count=q[at]&0x7fff;
        printf("%d %x %x %d %d",i,list[0]>>16,list[1],count,at+2+(count*5+1)/2*2==words);
        for (u32 t=0;t<count;t++)for (u32 k=1;k<5;k++)printf(" %x,%llu,%llu,%llu",(u32)q[at+2+t*5],q[at+2+t*5+k]&0xffff,q[at+2+t*5+k]>>16&0xffff,q[at+2+t*5+k]>>32);
        puts("");
    }
}
'''


def scene():
    """Before a camera at the origin that turns away after two sets' time: a wall, a thing behind it, and a floor that runs under
    the camera."""
    corners = np.array([[(-20, -20, 5), (0, 30, 5), (20, -20, 5)], [(-1, -1, 9), (0, 1, 9), (1, -1, 9)], [(-3, -1, 4), (3, -1, 4), (0, -1, -4)]], float)
    turn = np.array([(1, 0, 0, 0)] * 11 + [(0, 0, 1, 0)] * 11, float)
    return types.SimpleNamespace(corners=corners, normals=np.tile((0, 0, -1.), (3, 3, 1)), uv=np.zeros((3, 3, 2)), material=np.arange(3), turned=turn[:1].repeat(22, 0),
                                 names=['wall', 'flash', 'floor'], pictures=[0, 0, 0], camera=(turn, np.zeros((22, 3))))


@unittest.skipUnless(importlib.util.find_spec('numba'), 'needs numba')
class SiriusClub(unittest.TestCase):
    def model(self, name=C.CLUB):
        with tempfile.TemporaryDirectory() as d, mock.patch.object(C, 'unpacked', lambda _: b''), \
                mock.patch.object(C, 'Scene', lambda *_: scene()), \
                mock.patch.object(C, 'picture', lambda _: np.full((256, 256, 3), 200, np.uint8)):
            folder = Path(d) / Path(name).name
            folder.mkdir()
            (folder / 'a.xz').touch()
            (folder / 'a.inz').touch()
            return C.model(folder)

    def test_only_what_can_be_seen_is_kept(self):
        made = self.model()
        self.assertEqual(made[C.HEAD:C.HEAD + 4], C.MAGIC)
        self.assertEqual(struct.unpack_from('<4I', made, C.HEAD + 4), (32, 2, 10, C.SPAN))

    def test_the_island_is_cut_finer(self):
        with mock.patch.object(C, 'ISLAND_NEAR', 1):
            made = self.model(C.ISLAND)
        points, triangles, frames, span = struct.unpack_from('<4I', made, C.HEAD + 4)
        self.assertEqual((frames, span), (21, C.ISLAND_SPAN))
        self.assertGreater(triangles, 2)
        self.assertAlmostEqual(struct.unpack_from('<f', made, C.HEAD + 56)[0], 1)

    def drawn(self, model):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            (d / 'model').write_bytes(model)
            (d / 't.c').write_text(HARNESS)
            subprocess.run(['cc', '-std=gnu11', '-O1', '-fsanitize=undefined', '-w', '-I', TOOLS / 'offdisc', d / 't.c', '-o', d / 't', '-lm'], check=True)
            return subprocess.run([d / 't', d / 'model'], capture_output=True, text=True, check=True).stdout.splitlines()

    def test_the_runtime_draws_it(self):
        lines = self.drawn(self.model())
        self.assertEqual(lines[0], 'none')              # EMPRESS's own model: left to the game
        for line in lines[1:6]:
            _, tag, after, count, whole, *points = line.split()
            self.assertEqual((tag, after, whole), ('2000', '1234', '1'))
            self.assertGreaterEqual(int(count), 2)       # the wall, and the floor cut at the camera
            for p in points:
                x, y, z = map(int, p.split(',')[1:])
                self.assertTrue(0x53ef <= x <= 0xac11 and 0x58ef <= y <= 0xa711 and 1 <= z <= C.DEPTH + 1 + C.LIFT, p)

    def test_nothing_is_drawn_beside_the_screen(self):
        # in front of the camera, far to its left, and a wall much larger than the view
        corners = np.array([[(-1, -1, 9), (0, 1, 9), (1, -1, 9)], [(-31, -1, 9), (-30, 1, 9), (-29, -1, 9)], [(-900, -900, 10), (0, 900, 10), (900, -900, 10)]], float)
        still = np.tile([(1., 0, 0, 0)], (3, 1))
        points, triangles = C.together(np.column_stack([np.zeros(9), corners.reshape(-1, 3)]))
        made = C.written(C.MAGIC, points, triangles[:, [0, 1, 2, 2]], np.full((1, 4), 128), np.zeros(3, int), np.ones((1, 3), bool),
                         C.views(still[:2], np.zeros((2, 3)), still[:2]).tobytes(), 2, 5, C.NEAR, C.ANY_DEPTH, 1, 1)
        line = self.drawn(made)[1].split()
        x = np.array([[int(v) for v in p.split(',')[1:3]] for p in line[5:]]).reshape(-1, 4, 2)
        self.assertGreaterEqual(len(x), 2)
        self.assertTrue((x >= (0x6bef, 0x70ef)).all() and (x <= (0x9411, 0x8f11)).all())
        area = sum(np.abs(np.linalg.det(np.stack([x[:, k + 1] - x[:, k], x[:, k + 2] - x[:, k]], 1))).sum() for k in (0, 1)) / 512
        self.assertAlmostEqual(area / (642 * 482), 1, delta=.02)       # the wall fills the screen, no more

    def test_two_triangles_of_a_colour_are_a_strip(self):
        # a square's halves, one more on its side in another colour, and one that is only seen when the square is not
        triangles = np.array([(0, 1, 2), (2, 1, 3), (3, 1, 4), (2, 0, 5)])
        shown = np.array([[1, 1, 1, 0], [0, 0, 0, 1]], bool)
        quads, colour, seen = C.paired(triangles, np.array([7, 7, 8, 7]), shown)
        self.assertEqual((quads.tolist(), colour.tolist()), ([[0, 1, 2, 3], [3, 1, 4, 4], [2, 0, 5, 5]], [7, 8, 7]))
        self.assertEqual(seen.tolist(), [[True, True, False], [False, False, True]])

    def test_a_parts_points_begin_at_a_32nd(self):
        still = np.tile([(1., 0, 0, 0)], (17, 1))
        corners = np.array([[(-1, -1, 9 + k), (0, 1, 9 + k), (1, -1, 9 + k)] for k in (0, 2, 1)], float) * [[[1]], [[.5]], [[.8]]]
        made = C.packed(corners, np.full((3, 3), 90, np.uint8), np.zeros(3, bool), (C.views(still, np.zeros((17, 3)), still), [still, still]),
                        8, C.NEAR, np.array([1, 0, 1]), 16, small=-1)
        at = struct.unpack_from('<I', made, C.HEAD + 84)[0]
        self.assertEqual(struct.unpack_from('<3I', made, at), (0, 1, 2))
        self.assertEqual(struct.unpack_from('<I', made, C.HEAD + 4)[0], 64)

    def test_parts_turn_on_their_own_at_their_full_size(self):
        # two triangles in front of the camera: one stands, the other turns by 12 degrees a view
        corner = np.array([(-1, -1, 9), (0, 1, 9), (1, -1, 9)], float)
        n = np.arange(33)
        half = np.radians(6 * n)
        still, fast = np.tile([(1., 0, 0, 0)], (33, 1)), np.column_stack([np.cos(half), 0 * n, .6 * np.sin(half), .8 * np.sin(half)])
        way = C.views(still, np.zeros((33, 3)), still)
        made = C.packed(np.array([corner, corner]), np.full((2, 3), 90, np.uint8), np.zeros(2, bool), (way, (still, fast)), 8, C.NEAR, np.arange(2), 16, C.DEPTH_ONLY)
        self.assertEqual(made[C.HEAD:C.HEAD + 4], C.TURNING)
        self.assertEqual(struct.unpack_from('<3I', made, C.HEAD + 64), (C.DEPTH_ONLY, 2, 16))
        points = [[tuple(int(v) for v in p.split(',')[1:3]) for p in line.split()[5:]] for line in self.drawn(made)[1:]]
        exact = C.turned(way, C.turning((still, fast), way[::16])[1])
        for tick, p in enumerate(points):                          # a picture for two frames; right to a pixel (16)
            p = {tuple(sorted(p[:3])), tuple(sorted(p[4:7]))}
            for m in exact[tick // 2]:
                x, y, w = m[:, :3] @ corner.T + m[:, 3:]
                there = sorted(zip(x / w, y / w))
                self.assertTrue(any(np.allclose(t, there, atol=16) for t in p), (tick, p, there))

    def test_rotations_keep_as_few_views_as_they_need(self):
        n = np.arange(601)
        even, jump = np.radians(3 * n), np.radians(np.where(n > 300, 150, 0))
        keys = [np.column_stack([np.cos(a / 2), 0 * n, np.sin(a / 2), 0 * n]) for a in (even, jump)]
        way = C.views(np.tile([(1., 0, 0, 0)], (601, 1)), np.zeros((601, 3)), np.array([(1., 0, 0, 0)]))
        kept, turns = C.turning(keys, way[::8])
        self.assertEqual(C.turned(way, turns).shape, (601, 2, 3, 4))
        self.assertEqual([struct.unpack_from('<I', kept, 4 + 8 * k)[0] for k in range(2)], [8, 1])
        self.assertEqual(len(kept), 16 + 76 * 48 + (76 + 601) * 8)

    def test_a_disc_is_cut_along_its_edge(self):
        corners, uv = np.array([(0, 0, 0), (2, 0, 0), (0, 2, 0)], float), np.array([(0, 0), (1, 0), (0, 1)], float)
        square = np.array([(32, 32), (64, 32), (64, 64), (32, 64)], float)
        self.assertAlmostEqual(sum(C.area(np.array(p)) for p in C.cut(corners, uv, square)), .0625)

    def test_the_container_keeps_the_games_sheets_and_has_its_room(self):
        native = struct.pack('<4H', 8 + 8 * 5, 2, 2, 7) + struct.pack('<10I', 4, 4, 9, 5, 9, 6, 600, 3, 500, 2) + b'meta11111222222XXXYY'
        out = C.container(native, bytes(1000))
        self.assertEqual(struct.unpack_from('<4H', out), (40, 2, 1, 7))
        self.assertEqual(struct.unpack_from('<6I', out, 8), (4, 4, 9, 5, 9, 6))
        self.assertEqual(out[40:55], b'meta11111222222')
        self.assertEqual(C.lzss(out[55:], 1000), bytes(1000))
        with self.assertRaises(ValueError):
            C.container(native, bytes(1101))

    def test_the_runtime_agrees(self):
        c = (TOOLS / 'offdisc' / 'club.c').read_text(encoding='utf-8')
        number = lambda name: int(re.search(r'#define %s (\w+)' % name, c)[1].rstrip('u'), 0)
        self.assertEqual((number('CLUB_HEAD'), number('LIFTED'), number('LIFT')), (C.HEAD, C.LIFTED, C.LIFT))
        self.assertEqual((1 << number('PART_BITS'), number('PARTS')), (C.PART, C.LIFTED // C.PART))
        self.assertEqual(struct.pack('<I', number('CLUB_MAGIC')), C.MAGIC)


if __name__ == '__main__':
    unittest.main()
