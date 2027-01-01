"""The title screen's lines, the build's and a beta Builder's: their files (builder_core.py), the beta release (pack_release.py) and the drawing
(launcher/title_marks.h)."""
import hashlib, json, struct, subprocess, tempfile, unittest, zipfile
from pathlib import Path
from unittest import mock

import builder_core as B
import pack_release
from test_launcher_c import LAUNCHER, OFFDISC, _cc

HARNESS = r'''
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
typedef unsigned char u8; typedef unsigned u32;
static struct { u32 *title_marks; } sdb_, *sdb = &sdb_;
static int whole;
static int look_whole(void) { return whole; }
static u32 taken;
static void *tab_alloc(u32 n) { taken = n; return calloc(n, 1); }
static const char *text = "", *build = "";
static const char *file(const char *path) { return strcmp(path, "skins/beta.txt") ? strcmp(path, "skins/build.txt") ? "" : build : text; }
static int fsize(const char *path) { return strlen(file(path)); }
static char *slurp(const char *path, int *len) { *len = strlen(file(path)); return strdup(file(path)); }
#include "title_marks.h"
int main(int n, char **v)
{
    if (n > 1) text = v[1];
    if (n > 2) { build = v[2]; whole = atoi(v[3]); }
    if (title_marks()) return 1;
    if (sdb->title_marks) fwrite(sdb->title_marks, 1, taken, stdout);
    return 0;
}
'''


def corner(v):
    return ((v & 0xffff) + 8) / 16 - 0x6c0, ((v >> 16) + 8) / 16 - 0x710


class TitleMarks(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.d = Path(d.name)

    def packet(self, *text):
        cc = _cc()
        if not cc:
            self.skipTest('no 32-bit C compiler')
        (self.d / 't.c').write_text(HARNESS)
        subprocess.run([cc, '-m32', '-w', '-I', LAUNCHER, '-I', OFFDISC, self.d / 't.c', '-o', self.d / 't'], check=True)
        return subprocess.run([self.d / 't', *text], check=True, capture_output=True).stdout

    def test_no_mark_without_the_file(self):
        self.assertEqual(self.packet(), b'')

    def passes(self, *text):
        """[(colour, rectangles)] of what is drawn"""
        data = self.packet(*text)
        words = struct.unpack('<%dI' % (len(data) // 4), data)
        self.assertEqual((words[0], len(data)), (0x20000000 | len(data) // 16 - 1, 16 * (words[0] & 0xffff) + 16))
        at, passes = 4, []
        while at < len(words):
            self.assertEqual(words[at:at + 4], (0x8001, 0x10034000, 14, 0))
            count = words[at + 8] & 0x7fff
            self.assertEqual(words[at + 8:at + 12], (0x8000 | count, 0x24000000, 0x55, 0))
            rects = [corner(words[at + 12 + 4 * i]) + corner(words[at + 14 + 4 * i]) for i in range(count)]
            passes.append((words[at + 4], rects))
            at += 12 + 4 * count
        return passes

    def test_the_build_at_the_place_of_the_date_code(self):
        (black, edges), (white, dots) = self.passes('', 'BETA:5f691af:2026123100\n', '1')
        self.assertEqual((black, white), (0x80000000, 0x80ffffff))
        self.assertEqual((min(r[0] for r in dots), min(r[1] for r in dots), max(r[2] for r in dots), max(r[3] for r in dots)), (27, 18, 27 + 22 * 10 + 8, 28))
        self.assertEqual(self.packet('', 'BETA:5f691af:2026123100\n', '0'), b'')                  # EMPRESS's title screen stays as it is
        both = self.passes('A\n', 'BETA:5f691af:2026123100\n', '1')
        self.assertEqual(both[:2], [(black, edges), (white, dots)])
        self.assertEqual(len(both), 6)

    def test_two_lines_at_the_foot_of_the_screen(self):
        passes = self.passes('Sniper 257, who has a very long name\n')
        self.assertEqual([c for c, _ in passes], [0x80000000, 0x801010ff] * 2)
        edges, dots = passes[0][1] + passes[2][1], passes[1][1] + passes[3][1]
        self.assertEqual([(a - 1, b - 1, c + 1, d + 1) for a, b, c, d in dots], edges)
        self.assertTrue(all(a < c and b < d for a, b, c, d in dots))
        self.assertGreaterEqual(min(r[0] for r in dots), 80)
        self.assertLessEqual(max(r[2] for r in dots), 560)
        self.assertEqual((min(r[1] for r in dots), max(r[3] for r in dots) < 460), (424, True))       # under PRESS START BUTTON, on the screen

    def test_only_a_beta_builder_asks_for_the_name_and_leaves_it(self):
        v = dict(megamix=str(self.d), beta_name=' Zoë 1 ')
        mark = self.d / B.BETA_MARK
        B.title_marks(v)
        self.assertFalse(mark.exists())
        with mock.patch.object(B, 'is_beta', lambda: True):
            B.title_marks(v)
            self.assertEqual(mark.read_text(), 'ZO 1\n')
        B.title_marks(v)
        self.assertEqual(mark.read_text(), '')
        tools = self.d / 'tools'
        tools.mkdir()
        (tools / B.BUILD).write_text('BETA:5f691af:2026123100\n')
        with mock.patch.object(B, 'HERE', tools):
            B.title_marks(v)
        self.assertEqual((self.d / B.BUILD_MARK).read_text(), 'BETA:5f691af:2026123100\n')

    def test_the_beta_release_and_who_takes_it(self):
        plain, beta = self.d / 'omnimix.zip', self.d / 'omnimix-beta.zip'
        with zipfile.ZipFile(plain, 'w') as z:
            z.writestr('a.py', b'1')
            z.writestr(B.RELEASED, '5')
            z.writestr(B.RELEASE_LIST, json.dumps({n: hashlib.sha256(t).hexdigest() for n, t in (('a.py', b'1'), (B.RELEASED, b'5'))}))
        pack_release.pack_beta(plain, beta)
        tools = self.d / 'tools'
        tools.mkdir()
        B.apply_release(beta, tools)
        self.assertEqual({p.name for p in tools.iterdir()}, {'a.py', B.RELEASED, B.BETA, B.RELEASE_LIST})
        with mock.patch.object(B, 'release_problem', lambda p: None):
            self.assertEqual(B.newer_release([self.d], self.d), plain)
            with mock.patch.object(B, 'HERE', tools):
                self.assertTrue(B.is_beta())
                self.assertEqual(B.newer_release([self.d], self.d), beta)
        B.apply_release(plain, tools)
        self.assertFalse((tools / B.BETA).exists())


if __name__ == '__main__':
    unittest.main()
