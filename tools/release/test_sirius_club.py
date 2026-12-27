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
        while (at<words && q[at+1]!=0x5551)at+=2;
        u32 count=q[at]&0x7fff;
        printf("%d %x %x %d %d",i,list[0]>>16,list[1],count,at+2+count*4==words);
        for (u32 t=0;t<count;t++)for (u32 k=1;k<4;k++)printf(" %x,%llu,%llu,%llu",(u32)q[at+2+t*4],q[at+2+t*4+k]&0xffff,q[at+2+t*4+k]>>16&0xffff,q[at+2+t*4+k]>>32);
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
        self.assertEqual(struct.unpack_from('<4I', made, C.HEAD + 4), (6, 2, 21, C.SPAN))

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
                self.assertTrue(15999 <= x <= 49001 and 15999 <= y <= 49001 and 1 <= z <= C.DEPTH + 1 + C.LIFT, p)

    def test_parts_turn_on_their_own_between_their_stored_views(self):
        # one triangle a part, the upper one moves to the side
        corner = np.array([(-1, -1, 9), (0, 1, 9), (1, -1, 9)], float)
        matrices = np.stack([np.stack([C.views(np.array([(1, 0, 0, 0)], float), np.array([(x, 0, 0)], float), np.array([(1, 0, 0, 0)], float))[0]
                                       for x in (0, n / 8)]) for n in range(33)])
        made = C.packed(np.array([corner, corner + (0, 3, 0)]), np.full((2, 3), 90, np.uint8), np.zeros(2, bool), matrices, 8, C.NEAR, np.arange(2), 16, C.DEPTH_ONLY)
        self.assertEqual(struct.unpack_from('<3I', made, C.HEAD + 64), (C.DEPTH_ONLY, 2, 16))
        lines = self.drawn(made)
        points = [line.split()[5:] for line in lines[1:]]
        x = lambda line, n: int(line[n].split(',')[1])
        self.assertEqual({x(p, 0) for p in points}, {x(points[0], 0)})
        steps = {x(q, 3) - x(p, 3) for p, q in zip(points[::2], points[2::2])}
        self.assertTrue(0 not in steps and max(steps) - min(steps) <= 1, steps)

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
        self.assertEqual(C.T.lzss(out[55:], 1000), bytes(1000))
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
