import json
import random
import shutil
import struct
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import charge_notes as C
import explosion_packs as X
import holds_format as H
import text_native as T
from bga_codec import lzss_encode
from test_explosion_packs import frames

TOOLS = Path(__file__).resolve().parents[1]
REPLACE = r'''
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "cont.h"
static void edit(u8 *meta, int len) { (void)len; meta[0] = 7; }
int main(int n, char **v)
{
    static u8 pal[0x400], px[6] = { 1, 2, 1, 2, 1, 2 };
    char err[96]; int len, out; u8 *data = malloc(1 << 22), *o; FILE *f = fopen(v[1], "rb");
    spr_t s = { .w = 3, .h = 2, .px = px, .pal = pal, .replace = 2 };
    len = fread(data, 1, 1 << 22, f); fclose(f);
    pal[4] = 200; pal[7] = 0x80; pal[8] = 100; pal[11] = 0x80;
    if (n < 3 || !(o = cont_replace(data, len, 9, &s, 1, edit, &out, err, sizeof err))) return 1;
    f = fopen(v[2], "wb"); fwrite(o, 1, out, f); fclose(f); free(o); free(data);
    printf("%d\n", s.handle & 0xffff);
    return 0;
}
'''

PAINT = r'''
#include <stdio.h>
#include <stdlib.h>
#include "cont.h"
int main(int n, char **v)
{
    static u8 pal[0x400], px[1 << 16];
    char err[96]; int len, out, i, w = atoi(v[3]), h = atoi(v[4]); u8 *data = malloc(1 << 22), *o; FILE *f = fopen(v[1], "rb");
    spr_t s = { .w = w, .h = h, .px = px, .pal = pal, .replace = 2 };
    len = fread(data, 1, 1 << 22, f); fclose(f);
    for (i = 0; i < w * h; i++) px[i] = 1 + i % 2;
    pal[4] = 255; pal[5] = 21; pal[6] = 255; pal[7] = 0x80; pal[8] = 1; pal[9] = 2; pal[10] = 3; pal[11] = 0x80;
    if (n < 5 || !(o = cont_paint(data, len, &s, 1, &out, err, sizeof err))) return 1;
    f = fopen(v[2], "wb"); fwrite(o, 1, out, f); fclose(f); free(o); free(data);
    return 0;
}
'''

ADD = r'''
#include <stdio.h>
#include <stdlib.h>
#include "cont.h"
int main(int n, char **v)
{
    static u8 pal[0x400], px[1 << 16];
    char err[96]; int len, out, i, k; u8 *data = malloc(1 << 22), *o; FILE *f = fopen(v[1], "rb");
    len = fread(data, 1, 1 << 22, f); fclose(f);
    pal[4] = 200; pal[7] = 0x80;
    for (i = 0; i < 1 << 16; i++) px[i] = 1;
    for (k = 0; k < 2 && n > 2; k++) {
        spr_t s[4] = { { .w = 0 } };
        for (i = 0; i < 4; i++) { s[i].w = 30; s[i].h = 20; s[i].px = px; s[i].pal = pal; }
        if (!(o = cont_add(data, len, 9, s, 4, &out, err, sizeof err))) return 1;
        free(data); data = o; len = out;
    }
    f = fopen(v[2], "wb"); fwrite(data, 1, len, f); fclose(f); free(data);
    return 0;
}
'''

PACK = r'''
#include "cont.c"
int main(int n, char **v)
{
    static u8 in[1 << 20], out[9 << 17]; FILE *f = fopen(v[n - 1], "rb");
    int len = fread(in, 1, sizeof in, f);
    fclose(f); fwrite(out, 1, lzss_pack(in, len, out), stdout);
    return 0;
}
'''


class SelectBadges(unittest.TestCase):
    def compiled(self, d, args):
        cc = shutil.which('gcc') or shutil.which('cc')
        if not cc:
            self.skipTest('no C compiler')
        exe = Path(d) / 'test'
        subprocess.run([cc, '-std=gnu99', '-Wall', '-Wextra', *map(str, args), '-o', str(exe)], check=True)
        return str(exe)

    def test_panel_and_wheel(self):
        with tempfile.TemporaryDirectory() as d:
            subprocess.run([self.compiled(d, ['-Wno-int-to-pointer-cast', TOOLS / 'offdisc/test_select_badges.c'])], check=True)

    def test_roulette(self):
        with tempfile.TemporaryDirectory() as d:
            subprocess.run([self.compiled(d, ['-Wno-address', TOOLS / 'offdisc/test_roulette.c'])], check=True)

    def test_option_keys(self):
        with tempfile.TemporaryDirectory() as d:
            subprocess.run([self.compiled(d, ['-Wno-int-to-pointer-cast', TOOLS / 'offdisc/test_option_keys.c'])], check=True)

    def test_a_replaced_sprite_is_the_new_art_and_the_others_stay(self):
        fs = frames()[:4]
        data = X.container([[(X.trimmed(fs, (20, 20)), (20, 20), 1)]])
        launcher = TOOLS / 'offdisc/launcher'
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            (d / 'in').write_bytes(data)
            (d / 'main.c').write_text(REPLACE)
            exe = self.compiled(d, ['-I', launcher, d / 'main.c', launcher / 'cont.c'])
            added = int(subprocess.run([exe, str(d / 'in'), str(d / 'out')], check=True, capture_output=True).stdout)
            before, after = T.Container(data), T.Container((d / 'out').read_bytes())
        self.assertEqual((added, len(after.rects), after.sizes[-1]), (len(before.rects), len(before.rects) + 1, (256, 64)))
        self.assertEqual(after.rects[1], after.rects[added])
        self.assertEqual([p[0] for p in after.sprite(1)[2]], [200, 100] * 3)
        self.assertEqual((after.sprite(0), after.meta[0]), (before.sprite(0), 7))

    def test_a_painted_sprite_takes_no_more_memory(self):
        fs = frames()[:4]
        data = X.container([[(X.trimmed(fs, (20, 20)), (20, 20), 1)]])
        before = T.Container(data)
        w, h = before.rects[1][2:]
        launcher = TOOLS / 'offdisc/launcher'
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            (d / 'in').write_bytes(data)
            (d / 'main.c').write_text(PAINT)
            exe = self.compiled(d, ['-I', launcher, d / 'main.c', launcher / 'cont.c'])
            subprocess.run([exe, str(d / 'in'), str(d / 'out'), str(w), str(h)], check=True)
            after = T.Container((d / 'out').read_bytes())
            wrong = subprocess.run([exe, str(d / 'in'), str(d / 'no'), str(w + 1), str(h)]).returncode
        self.assertEqual((after.meta, after.sizes, wrong), (before.meta, before.sizes, 1))
        self.assertEqual({tuple(p) for p in after.sprite(1)[2]}, {(255, 21, 255, 0x80), (1, 2, 3, 0x80)})
        for n in (0, 2, 3):
            for p, q in zip(before.sprite(n)[2], after.sprite(n)[2]):
                self.assertLess(max(abs(a - b) for a, b in zip(p, q)), 16)

    def test_what_changes_is_packed_on_the_pc_and_unpacks_to_the_same(self):
        data = X.container([[(X.trimmed(frames()[:4], (20, 20)), (20, 20), 1)]])
        w, h = T.Container(data).rects[1][2:]
        launcher = TOOLS / 'offdisc/launcher'
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            (d / 'in').write_bytes(data)
            (d / 'main.c').write_text(PACK)
            exe = self.compiled(d, ['-DCONT_PACK', '-I', launcher, d / 'main.c'])
            noise = random.Random(7)
            for raw in (b'', b'a', b'ab', bytes(9000), bytes(noise.randrange(256) for _ in range(5000)), bytes(noise.randrange(3) for _ in range(20000)),
                        b'some of it again ' * 900, bytes(range(256)) * 40 + bytes(4200) + bytes(range(256)) * 3):
                (d / 'raw').write_bytes(raw)
                packed = subprocess.run([exe, str(d / 'raw')], check=True, capture_output=True).stdout
                self.assertEqual(T.lzss(packed, len(raw)) if raw else b'', raw)
                self.assertLessEqual(len(packed), len(lzss_encode(raw, 48)) * 1.02)
            out = {}
            for name, more in (ADD, ()), (PAINT, (str(w), str(h))):
                for pack in (), ('-DCONT_PACK',):
                    (d / 'main.c').write_text(name)
                    exe = self.compiled(d, [*pack, '-I', launcher, d / 'main.c', launcher / 'cont.c'])
                    subprocess.run([exe, str(d / 'in'), str(d / 'out'), *more], check=True)
                    out[pack] = (d / 'out').read_bytes()
                plain, packed = (T.Container(x) for x in out.values())
                self.assertEqual([plain.chunk(n) for n in range(len(plain.sizes) + 1)], [packed.chunk(n) for n in range(len(plain.sizes) + 1)])
                self.assertLess(len(packed.data), len(plain.data))

    def test_added_sheets_are_no_larger_than_their_sprites_need(self):
        data = X.container([[(X.trimmed(frames()[:4], (20, 20)), (20, 20), 1)]])
        launcher = TOOLS / 'offdisc/launcher'
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            (d / 'in').write_bytes(data)
            (d / 'main.c').write_text(ADD)
            exe = self.compiled(d, ['-I', launcher, d / 'main.c', launcher / 'cont.c'])
            subprocess.run([exe, str(d / 'in'), str(d / 'out')], check=True)
            before, after = T.Container(data), T.Container((d / 'out').read_bytes())
        n = len(before.rects)
        self.assertEqual(after.sizes, before.sizes + [(128, 64)] * 2)
        self.assertEqual((after.rects[:n], len(after.rects)), (before.rects, n + 8))
        for i in range(n, n + 8):
            self.assertEqual({tuple(p) for p in after.sprite(i)[2]}, {(200, 0, 0, 0x80)})


def chart(*holds):
    return b'\0' * 16 + H.MAGIC + struct.pack('<HH', H.VERSION, len(holds)) + b''.join(H.RECORD.pack(*h, 0) for h in holds)


@mock.patch('chart_transform.crypt', lambda data, *_: data)
@mock.patch('chart_transform.decode_lz', lambda data: data)
class ChargeNotes(unittest.TestCase):
    def test_kinds(self):
        self.assertEqual(C.kind(b'\0' * 32), 0)
        self.assertEqual(C.kind(chart((0, 9, 3, H.CN), (5, 9, 7, H.BSS))), C.CN)
        self.assertEqual(C.kind(chart((0, 9, 7, H.HBSS))), C.HCN)
        self.assertEqual(C.kind(chart((0, 9, 7, H.BSS), (9, 12, 15, H.BSS))), C.CN)          # two turntables
        self.assertEqual(C.kind(chart((0, 9, 7, H.BSS), (3, 4, 1, H.CN), (9, 12, 7, H.BSS))), C.MSS)
        self.assertEqual(C.kind(chart((0, 9, 3, H.CN))[:-4]), 0)                             # cut short

    def test_songs_are_read_once_and_listed(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            for name, holds in (('a', b'S 6d 38 /holds/cn.spr\n'), ('b', b'')):
                folder = root / 'songs/x' / name
                folder.mkdir(parents=True)
                (folder / 'song.txt').write_bytes(b'F d0 4 n.bin\nF e4 4 l.bin\n' + holds)
                (folder / 'n.bin').write_bytes(chart((0, 9, 3, H.CN)))
                (folder / 'l.bin').write_bytes(chart((0, 9, 3, H.HCN)))
            self.assertEqual((C.apply(root, str), C.apply(root, str)), (1, 0))
            self.assertEqual((root / C.INDEX).read_text(), 'x/a %x\n' % (1 | 2 << 18))
            self.assertEqual(list(json.loads((root / C.RECORD).read_text())), ['x/a'])
            shutil.rmtree(root / 'songs/x/a')
            C.apply(root, str)
            self.assertEqual((root / C.INDEX).read_text(), '')


if __name__ == '__main__':
    unittest.main()
