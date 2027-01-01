"""The sea and the island behind Resort Anthem's mode select: a made-up one, converted and drawn by the compiled club.c."""
import importlib.util
import re
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np

TOOLS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOLS / 'release'))
import resort_globe as R  # noqa: E402
import sirius_club as C  # noqa: E402

VIEWS = 2 * R.SPAN * C.RATE                             # to a loop
HARNESS = r'''
#include <stdio.h>
#include <math.h>
#define CLUB_TEST
static unsigned char memory[1<<20] __attribute__((aligned(64)));
static unsigned int slot[4];
#define club_model() memory
#define club_unpacked() 1
#define club_layer() 0
#define club_order(layer) slot
#define club_address(p) ((u32)((u8 *)(p)-memory))
#define club_int(f) ((int)(f))
static int club_sign(float f) {return f<0?-1:f>0;}
#define LOOP_PAD()
#include "club.c"
int main(int n, char **a)
{
    FILE *f=fopen(a[1],"rb");
    fread(memory,1,sizeof memory,f);
    const club_t *c=(const club_t *)(memory+CLUB_HEAD);
    for (u32 t=0;t<c->frames*2;t++) {
        if (!club_draw())return 1;
        u32 *list=(u32 *)(memory+slot[0]),words=(list[0]&0xffff)*2+2,at=2;
        u64 *q=(u64 *)list;
        if (words*8>c->room)return 2;
        while (at<words) {                              /* tick, registers, values */
            u32 regs=(u32)q[at+1],each=q[at]>>60,count=(q[at]&0x7fff)*(regs==0xe?2:each);
            printf("%u %x",t,regs);
            for (u32 i=0;i<count;i++)printf(" %llx",q[at+2+i]);
            puts("");
            at+=2+count+(count&1);
        }
        if (at!=words)return 3;
    }
}
'''


def mesh(layer, corners, faces, normal, uv, pictures, place=(0, 0, 0)):
    """A part as the arcade's files have it. pictures: one a face, with its own light."""
    rows = lambda values, end=';;': ',\n'.join(';'.join('%f' % v for v in row) + ';' for row in values) + end
    listed = '%d;\n' % len(faces) + ',\n'.join('3;%d,%d,%d;' % f for f in faces) + ';'
    made = ''.join('Material {\n 1.0;1.0;1.0;1.0;;\n 51.2;\n 0.0;0.0;0.0;;\n %f;%f;%f;;\n TextureFilename {\n  "%s.bmp";\n }\n}\n' % (own, own, own, name) for name, own in pictures)
    return '''
 Frame Frame1_%s {
  FrameTransformMatrix {
   1.0;;
  }
  Mesh Mesh_x {
   %d;
%s
%s
   MeshNormals {
    %d;
%s
%s
   }
   MeshTextureCoords {
    %d;
%s
   }
   MeshMaterialList {
    %d;
    %d;
    %s;
    %s
   }
  }
 }
''' % (layer, len(corners), rows(corners), listed, len(corners), rows([normal] * len(corners)), listed, len(corners), rows(uv), len(faces), len(faces),
       ',\n'.join(map(str, range(len(faces)))), made)


def animation(name, turned, place):
    keys = lambda kind, size, rows: 'AnimationKey {\n %d;\n %d;\n' % (kind, len(rows)) + ',\n'.join(
        ' %d;%d;%s;;' % (n, size, ','.join('%f' % v for v in row)) for n, row in enumerate(rows)) + ';\n}\n'
    return '\nAnimation Animation0 {\n { Frame1_%s }\n' % name + keys(0, 4, turned) + keys(1, 3, [(1, 1, 1)] * len(turned)) + keys(2, 3, [place] * len(turned)) + '}\n'


def files():
    """An island of two triangles, one of them drawn in part, a sea of one picture and a cloud; the camera
    looks down on them from 2 above."""
    angle = np.pi * np.arange(VIEWS + 1) / VIEWS
    turned = np.column_stack([np.cos(angle), 0 * angle, -np.sin(angle), 0 * angle])
    half = .5 ** .5
    flat = [(-1, 0, -1), (1, 0, -1), (1, 0, 1), (-1, 0, 1)]
    square = [(0, 1), (1, 1), (1, 0), (0, 0)]
    two = [(0, 3, 2), (0, 2, 1)]
    level = lambda y, k=1: [(x * k, y, z * k) for x, _, z in flat]
    text = lambda parts, moves: ''.join(parts) + '\nAnimationSet x {\n' + ''.join(moves)
    return {
        'island': text([mesh('Layer1', level(.1, .3), two, (half, half, 0), square, [('rock', 0), ('island_tex01', 0)])],
                       [animation('Layer1', turned, (0, -.01, 0)), animation('camera_mode', [(half, -half, 0, 0)] * (VIEWS + 1), (0, 2, 0))]),
        'sea': text([mesh('Layer1', level(0, 9), two, (0, 1, 0), [(9 * u, 9 * v) for u, v in square], [('island_sea2', .3)] * 2)], [animation('Layer1', turned, (0, 0, 0))]),
        'cloud': text([mesh('Layer1', level(0, .5), two, (0, 1, 0), square, [('cloud2', 0)] * 2)], [animation('Layer1', turned, (0, .3, 0))]),
    }


@unittest.skipUnless(importlib.util.find_spec('numba'), 'needs numba')
class ResortGlobe(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        made, images = files(), {name: np.full((256, 256, 3), 200, np.uint8) for name in (*R.PLACES, 'rock', 'island_tex01')}
        images['island_tex01'][:, 100:] = R.KEY
        cls.images = images
        with mock.patch.object(C, 'unpacked', lambda path: made[path.stem].encode()), mock.patch.object(R, 'pictures', lambda _: images):
            cls.model = R.model(Path('x'))
            cls.sea = R.layers(Path('x'), 'sea')[0][0]

    def test_only_what_the_arcade_draws_is_kept(self):
        self.assertEqual(self.model[C.HEAD:C.HEAD + 4], R.MAGIC)
        count, triangles, frames, span = struct.unpack_from('<4I', self.model, C.HEAD + 4)
        self.assertEqual((frames, span), (VIEWS // C.RATE, R.SPAN))
        at, listed = struct.unpack_from('<2I', self.model, C.HEAD + 24)
        points = np.frombuffer(self.model, '<f4', 3 * count, at).reshape(-1, 3)        # filled up to 32
        numbers = np.frombuffer(self.model, '<u2', 5 * triangles, listed).reshape(-1, 5)[:, :3]
        np.testing.assert_allclose(points[numbers][..., 1], .09, atol=1e-6)
        area = sum(C.area(points[n]) for n in numbers)
        self.assertAlmostEqual(area, .18 * (1 + (100 / 256) ** 2), delta=.01)        # a whole one and the other's part

    def test_the_sea_goes_on_in_its_part_of_the_sheet(self):
        *corners, rest = R.added(self.sea, 1)
        part, light, sprite, _, clamp = struct.unpack('<4IQ', rest)
        self.assertEqual((part, sprite, light), (1, R.CONTAINER << 16, round(128 * (.3 + 3 ** -.5)) * 0x10101 | 0x80000000))
        self.assertEqual([clamp >> at & 1023 for at in (4, 14, 24, 34)], [127, 128, 127, 0])
        corners = np.array([struct.unpack('<5f', c) for c in corners])
        np.testing.assert_allclose(np.ptp(corners, 0), (18, 0, 18, 4.5, 4.5), atol=1e-5)

    def test_the_runtime_draws_it(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            (d / 'model').write_bytes(self.model)
            (d / 't.c').write_text(HARNESS)
            subprocess.run(['cc', '-std=gnu11', '-O1', '-fsanitize=undefined', '-w', '-I', TOOLS / 'offdisc', d / 't.c', '-o', d / 't', '-lm'], check=True)
            lines = subprocess.run([d / 't', d / 'model'], capture_output=True, text=True, check=True).stdout.splitlines()
        lists = [[] for _ in range(VIEWS)]
        for line in lines:
            tick, regs, *values = line.split()
            lists[int(tick)].append((regs, [int(v, 16) for v in values]))
        for tick, parts in enumerate(lists):
            (land,), fans = ([v for regs, v in parts if regs == kind] for kind in ('515151', '512'))
            self.assertTrue(land and len(land) % 6 == 0)
            self.assertEqual([len(v) // 3 for v in fans], [4, 4])        # the sea, cut to the space around the screen, and the cloud
            self.assertEqual([v[0] for regs, v in parts if regs == 'e' and v[1:] == [6]], [R.CONTAINER << 16, R.CONTAINER << 16 | 1])
            # its light is the arcade's: from one side, the island turning under it
            angle = 2 * np.pi * (tick // 2) * C.RATE / VIEWS
            light = 200 * max(0, np.array((np.cos(angle), 1, -np.sin(angle))) @ (1, 1, -1)) / 6 ** .5
            self.assertAlmostEqual(land[0] & 255, light, delta=2.5)
            for x in fans[1][2::3]:
                self.assertTrue(16000 <= x & 0xffff <= 49000 and 16000 <= x >> 16 & 0xffff <= 49000)

    def test_like_shades_are_one(self):
        rows = np.array([(0., 0), (0, .01), (1, 0), (1, .01), (5, 5)])
        which = R.grouped(rows, 3)
        self.assertEqual((which[0] == which[1], which[2] == which[3], len(set(which))), (True, True, 3))
        self.assertEqual(len(set(R.grouped(rows, 99))), 5)

    def test_the_sheets_hold_every_picture_once(self):
        for sheet in range(2):
            used = np.zeros((R.SHEET, R.SHEET), int)
            for where, (x, y), _, (w, h) in R.PLACES.values():
                if where == sheet:
                    self.assertTrue(x + w <= R.SHEET and y + h <= R.SHEET)
                    used[y:y + h, x:x + w] += 1
            self.assertEqual(used.max(), 1)
        with mock.patch.object(R, 'pictures', lambda _: self.images):
            first, second = R.sheets(None)
        native = struct.pack('<4H', 8 + 8 * 4, 2, 1, 7) + struct.pack('<8I', 4, 4, 66560, 5, 66560, 6, 600, 3) + b'meta11111222222XXX'
        out = C.container(native, bytes(600), (first, second))
        self.assertEqual(struct.unpack_from('<6I', out, 8), (4, 4, 66560, len(first), 66560, len(second)))
        self.assertEqual(out[40:44 + len(first) + len(second)], b'meta' + first + second)

    def test_the_runtime_agrees(self):
        c = (TOOLS / 'offdisc' / 'club.c').read_text(encoding='utf-8')
        self.assertEqual(struct.pack('<I', int(re.search(r'#define CLUB_TEXTURED (\w+)u', c)[1], 0)), R.MAGIC)


if __name__ == '__main__':
    unittest.main()
