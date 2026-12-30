"""The mark of a beta Builder: its file (builder_core.py), its release (pack_release.py) and its lines (launcher/beta.h)."""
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
static struct { u32 *beta; } sdb_, *sdb = &sdb_;
static u32 taken;
static void *tab_alloc(u32 n) { taken = n; return calloc(n, 1); }
static char text[64];
static int fsize(const char *path) { return strcmp(path, "skins/beta.txt") ? -1 : (int)strlen(text); }
static char *slurp(const char *path, int *len) { *len = strlen(text); return strdup(text); }
#include "beta.h"
int main(int n, char **v)
{
    if (n > 1) strcpy(text, v[1]);
    if (beta_build()) return 1;
    if (sdb->beta) fwrite(sdb->beta, 1, taken, stdout);
    return 0;
}
'''


def corner(v):
    return ((v & 0xffff) + 8) / 16 - 0x6c0, ((v >> 16) + 8) / 16 - 0x710


class Beta(unittest.TestCase):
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

    def test_two_lines_at_the_foot_of_the_screen(self):
        data = self.packet('Sniper 257, who has a very long name\n')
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
        (black, edges), (red, dots) = passes
        self.assertEqual((black, red), (0x80000000, 0x801010ff))
        self.assertEqual([(a - 1, b - 1, c + 1, d + 1) for a, b, c, d in dots], edges)
        self.assertTrue(all(a < c and b < d for a, b, c, d in dots))
        self.assertGreaterEqual(min(r[0] for r in dots), 80)
        self.assertLessEqual(max(r[2] for r in dots), 560)
        self.assertEqual((min(r[1] for r in dots), max(r[3] for r in dots) < 460), (424, True))       # under PRESS START BUTTON, on the screen

    def test_only_a_beta_builder_asks_for_the_name_and_leaves_it(self):
        v = dict(megamix=str(self.d), beta_name=' Zoë 1 ')
        mark = self.d / B.BETA_MARK
        B.beta_mark(v)
        self.assertFalse(mark.exists())
        with mock.patch.object(B, 'is_beta', lambda: True):
            B.beta_mark(v)
            self.assertEqual(mark.read_text(), 'ZO 1\n')
        B.beta_mark(v)
        self.assertEqual(mark.read_text(), '')

    def test_the_beta_release_and_who_takes_it(self):
        plain, beta = self.d / 'omnimix.zip', self.d / 'omnimix-beta.zip'
        with zipfile.ZipFile(plain, 'w') as z:
            z.writestr('a.py', b'1')
            z.writestr(B.RELEASE_LIST, json.dumps({'a.py': hashlib.sha256(b'1').hexdigest()}))
        pack_release.pack_beta(plain, beta)
        tools = self.d / 'tools'
        tools.mkdir()
        B.apply_release(beta, tools)
        self.assertEqual({p.name for p in tools.iterdir()}, {'a.py', B.BETA, B.RELEASE_LIST})
        with mock.patch.object(B, 'release_problem', lambda p: None):
            self.assertEqual(B.newer_release([self.d], self.d), plain)
            with mock.patch.object(B, 'HERE', tools):
                self.assertTrue(B.is_beta())
                self.assertEqual(B.newer_release([self.d], self.d), beta)
        B.apply_release(plain, tools)
        self.assertFalse((tools / B.BETA).exists())


if __name__ == '__main__':
    unittest.main()
