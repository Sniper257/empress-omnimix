"""PARALLEL ROTATION's 3D scene: the gems' ways through the compiled club.c, and what the model holds."""
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

TOOLS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOLS / 'release'))
import sirius_club as C  # noqa: E402
import sirius_rotation as R  # noqa: E402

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
static void show(const char *what)
{
    printf("%s %.3f",what,rotation.up);
    for (int i=0;i<GEMS;i++)printf(" %.3f %.3f %.3f",rotation.place[i].x,rotation.place[i].y,rotation.place[i].z);
    puts("");
}
static void go(u32 way,int frames,const char *what)
{
    if (way)rotation_go(way);
    while (frames--)club_draw();
    show(what);
}
int main(int n,char **a)
{
    fread(memory,1,sizeof memory,fopen(a[1],"rb"));
    go(WAIT,2,"wait");go(NEXT,8,"half");go(0,12,"next");go(BACK,20,"back");go(COME,2,"come");go(0,60,"there");go(UP,20,"up");go(DOWN,20,"down");
    u64 *q=(u64 *)(memory+slot[0]);u32 words=((u32)q[0]&0xffff)*2+2,at=2,count[2]={0,0},light=0;
    while (at<words) {
        u32 k=q[at]&0x7fff;
        if (q[at+1]==0x55dd1) {count[light]+=k;at+=2+(5*k+1)/2*2;}
        else {for (u32 i=0;i<k;i++)if (q[at+3+2*i]==0x42 && q[at+2+2*i]==0x48)light=1;at+=2+2*k;}
    }
    printf("list %u %u %d\n",count[0],count[1],at==words);
}
'''


def small():
    """A field of one triangle, and the gems, as model() puts them together."""
    grey = np.full((256, 256, 3), 128, np.uint8)
    turn = np.tile((1., 0, 0, 0), (81, 1))
    old = R.field, C.picture, C.unpacked
    R.field = lambda text, pictures: (np.array([[(1, -.5, -1), (2, -.5, -1), (1, .5, -1)]], float), np.full((1, 3), 200.), np.zeros(1, int), [turn])
    C.picture, C.unpacked = lambda path: grey, lambda path: b''
    try:
        return R.model(Path('.'))
    finally:
        R.field, C.picture, C.unpacked = old


class Rotation(unittest.TestCase):
    def test_the_gems_go_where_the_arcades_do(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            (d / 'h.c').write_text(HARNESS, encoding='utf-8')
            (d / 'm').write_bytes(small())
            subprocess.run(['gcc', '-O1', '-w', '-I', TOOLS / 'offdisc', d / 'h.c', '-o', d / 'h', '-lm'], check=True)
            lines = {line.split()[0]: line.split()[1:] for line in subprocess.run([d / 'h', d / 'm'], check=True, capture_output=True, text=True).stdout.splitlines()}
        ring = lambda turned: [v for k in range(3) for a in [2 * np.pi * (k / 3 + turned)] for v in (.09 + .71 * np.cos(a), .05, -.49 + .71 * np.sin(a))]
        at = lambda what: np.array(lines[what], float)
        np.testing.assert_allclose(at('wait'), [0, *ring(0), .09, 1.53, -.49], atol=.002)
        self.assertTrue(.1 < np.hypot(*(at('half')[[1, 3]] - ring(0)[:3:2])) < 1.2)
        for what in 'next', 'back':                         # a third of the way round: the same picture
            np.testing.assert_allclose(at(what)[1:10], ring(0), atol=.002)
        self.assertGreater(at('come')[11], .7)
        np.testing.assert_allclose(at('there')[10:], (.09, .53, -.49), atol=.005)
        self.assertEqual((at('up')[0], at('down')[0]), (R.TILTS, 0))
        self.assertEqual(lines['list'][1:], ['1', '1'])     # the field's triangle, added to what is there
        self.assertGreater(int(lines['list'][0]), 4 * 20)

    def test_a_gem_is_a_regular_body_with_an_edge_at_the_top(self):
        points, faces = R.body()
        np.testing.assert_allclose(np.linalg.norm(points, axis=1), 1)
        self.assertEqual((len(points), len(faces)), (12, 20))
        self.assertEqual((points[:, 1] > points[:, 1].max() - 1e-9).sum(), 2)
        self.assertAlmostEqual(points[:, 1].max(), R.HIGHEST, 4)
        self.assertTrue(all(np.dot(np.cross(b - a, c - a), a) > 0 for a, b, c in points[faces]))

    def test_the_camera_sees_the_gems_where_a_picture_of_the_arcade_has_them(self):
        way = R.cameras()[-1]
        for angle, at in (0, (379, 179)), (2, (578, 235)):
            a = 2 * np.pi * angle / 3
            x, y, w = way @ (R.MIDDLE[0] + R.AROUND * np.cos(a), R.MIDDLE[1], R.MIDDLE[2] + R.AROUND * np.sin(a), 1)
            np.testing.assert_allclose((x / w / 16 - C.ORIGIN[0], y / w / 16 - C.ORIGIN[1]), at, atol=4)

    def test_the_runtime_agrees(self):
        c = (TOOLS / 'offdisc' / 'club.c').read_text(encoding='utf-8')
        self.assertIn('#define CLUB_ROTATION 0x%xu' % struct.unpack('<I', R.MAGIC), c)
        self.assertIn('#define TILTS %d ' % R.TILTS, c)
        self.assertIn('enum { GEMS = %d, RED = %d,' % (R.GEMS, R.GEMS - 1), c)


if __name__ == '__main__':
    unittest.main()
