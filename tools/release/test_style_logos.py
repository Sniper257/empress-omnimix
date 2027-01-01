import re
import shutil
import struct
import subprocess
import tempfile
import unittest
from pathlib import Path

from PIL import Image

import explosion_packs as X
import sirius_menus
import style_logos as L
import text_native as T
from test_explosion_packs import frames

LAUNCHER = Path(__file__).resolve().parents[1] / 'offdisc/launcher'
MAIN = r'''
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "cont.h"
#define FIRST 104
#define NFOLD 45
#define NOFOLD 0xff
#define MENU_SIRIUS 1
#define GAME_SIRIUS 1
#define HOME_SONGS 3
#define SONG_KEY 256
#define NOSLOT 0xffff
typedef struct { const char *source; u32 sid; } catalog_source_t;
static catalog_source_t catalog[] = { { "arcade", 11040 }, { "arcade", 1004 }, { "arcade", 1000 }, { "arcade", 2000 }, { "id", 5000 }, { "arcade", 99000 }, { "arcade", 18023 } };
static int catalog_rows[FIRST + 7], n_styles = 4, menu_look, home_game;
static struct { char dir[48]; u8 fold; } styles[] = { { "sirius", 1 }, { "old_version", 2 }, { "zinrai", NOFOLD }, { "ac_red", 3 } };
static struct event { u16 home[HOME_SONGS]; } event = { { SONG_KEY + 2, NOSLOT, SONG_KEY + 4 } };
static struct { u32 n_new, logo, won_row; struct event *event; u8 *logo_of, *style_of, emp_fold[FIRST], slot_fold[7]; } sdb_, *sdb = &sdb_;
static void *tab_alloc(u32 n) { return calloc(n, 1); }
static void logf_(const char *f, ...) { va_list a; va_start(a, f); vprintf(f, a); va_end(a); }
static char *slurp(const char *path, int *len)
{
    FILE *f = fopen(path, "rb"); char *b = malloc(1 << 22);
    if (!f) { free(b); return 0; }
    *len = fread(b, 1, 1 << 22, f); fclose(f);
    return b;
}
static int fsize(const char *path) { int n = 0; char *b = slurp(path, &n); free(b); return n; }
static const char *look_file(const char *name, int n) { (void)n; static char path[64]; snprintf(path, sizeof path, "skins/menus/sirius/%s", name); return path; }
#include "logos.h"
int main(int n, char **v)
{
    int len; FILE *f; u8 *out;
    sdb->n_new = 7; memset(catalog_rows, 0xff, sizeof catalog_rows);
    memset(sdb->emp_fold, NOFOLD, FIRST); sdb->emp_fold[1] = 1;
    for (int i = 0; i < 6; i++) { catalog_rows[FIRST + i] = i; sdb->slot_fold[i] = 2; }
    sdb->slot_fold[6] = 1; sdb->slot_fold[5] = 3;
    menu_look = 2;
    if (logos_find() || sdb->logo_of) return 1;
    menu_look = 0;
    if (logos_find()) return 1;
    sdb->event = &event;
    if (n > 3) { home_game = 1; catalog_rows[FIRST + 6] = 6; if (logos_find() || sdb->style_of[FIRST + 2] != LOGO_INFINITAS) return 1; }
    out = logos_added((u8 *)slurp(v[1], &len), &len);
    f = fopen(v[2], "wb"); fwrite(out, 1, len, f); fclose(f);
    printf("%u %u", sdb->logo, sdb->won_row);
    for (int i = 0; i < FIRST + 7; i++) if (i < 2 || i >= FIRST) printf(" %d", sdb->logo_of[i]);
    return 0;
}
'''


class Logos(unittest.TestCase):
    def test_as_many_as_the_launcher_knows(self):
        table = re.search(r'LOGO_STYLES\[\] = \{(.+?)\}', (LAUNCHER / 'logos.h').read_text(), re.S)[1]
        styles = re.findall(r'"(\w+)"', table)
        import arcade_batch
        import folder_presentation
        self.assertEqual(styles, [*folder_presentation.STYLES, 'empress', *(s for s, _, _ in arcade_batch.BUILT_IN_STYLES.values())])
        self.assertEqual(len(L.NAMES), len(styles))
        self.assertIn('"%s"' % L.FILE, (LAUNCHER / 'logos.h').read_text())

    def test_found_under_the_names_of_windows_too(self):
        import io
        import ntpath
        import posixpath
        import sys
        import types
        from unittest import mock
        png = io.BytesIO()
        Image.new('RGBA', (40, 20), (255, 0, 0, 255)).save(png, 'png')
        for paths in ntpath, posixpath:
            name = paths.join('tex', 'ssm_17th.png')
            reader = types.SimpleNamespace(IFS=lambda data, decode_textures: types.SimpleNamespace(filenames=[name], read_file=lambda n: png.getvalue()))
            with tempfile.NamedTemporaryFile() as f, mock.patch.dict(sys.modules, {'bemani.format.ifs': reader}), mock.patch.object(L.os, 'path', paths):
                sizes = [i.size for i in L.pictures(f.name)]
            self.assertEqual(sizes[L.NAMES.index('17th')], (50, 25))
            self.assertEqual(sizes[0], (1, 1))

    def test_fitted_without_the_glow(self):
        image = Image.new('RGBA', (220, 110))
        image.paste((255, 0, 0, 40), (10, 10, 210, 100))
        image.paste((255, 0, 0, 255), (20, 20, 180, 60))
        self.assertEqual(L.fitted(image).size, (100, 25))

    def test_the_launcher_adds_them_and_knows_each_songs(self):
        cc = shutil.which('gcc') or shutil.which('cc')
        if not cc:
            self.skipTest('no C compiler')
        images = [Image.new('RGBA', (20 + n, 25), (n * 7, 255 - n * 7, 90, 255)) for n in range(len(L.NAMES) + 1)]
        data = X.container([[(X.trimmed(frames()[:4], (20, 20)), (20, 20), 1)]])
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            (d / 'skins/menus/sirius').mkdir(parents=True)
            (d / 'skins/menus/sirius' / sirius_menus.UNLOCKED).write_bytes(L.packed([sirius_menus.glowing((282, 28, [(84, 84, 84, 128)] * 282 * 28))]))
            (d / L.FILE).write_bytes(L.packed(images))
            (d / 'in').write_bytes(data)
            (d / 'main.c').write_text(MAIN)
            subprocess.run([cc, '-std=gnu99', '-Wall', '-Wextra', '-Wno-int-to-pointer-cast', '-I', LAUNCHER, d / 'main.c', LAUNCHER / 'cont.c', '-o', d / 'test'], check=True)
            said = subprocess.run([d / 'test', 'in', 'out'], check=True, capture_output=True, text=True, cwd=d).stdout.split()
            ps2 = subprocess.run([d / 'test', 'in', 'out2', 'ps2'], check=True, capture_output=True, text=True, cwd=d).stdout.split()
            (d / L.FILE).write_bytes(L.packed(images[:-1] + [L.own(None)]))
            bare = subprocess.run([d / 'test', 'in', 'out2', 'ps2'], check=True, capture_output=True, text=True, cwd=d).stdout.split()
            before, after = T.Container(data), T.Container((d / 'out').read_bytes())
        self.assertEqual(int(said[0]), 303 << 16 | len(before.rects) - 1)
        self.assertEqual(int(said[1]), int(said[0]) + len(images))
        self.assertEqual(after.rects[len(before.rects) + len(images)][2:], (282, 28))
        row = after.sprite(len(before.rects) + len(images))[2]
        self.assertTrue(row[282 + 100][3] > row[282 * 5 + 100][3] > row[282 * 13 + 100][3] == 0)
        self.assertTrue(all(abs(a - b) < 6 for a, b in zip(row[282 + 100], sirius_menus.ROW_LIGHT)))
        self.assertEqual(said[2:], ['17', '18', '12', '2', '1', '3', '0', '12', '18'])
        self.assertEqual(ps2[2:], ['17', '18', '12', '2', '36', '3', '36', '12', '19'])      # home version songs, Resort Anthem's
        self.assertEqual(bare[2:], ['17', '18', '12', '2', '1', '3', '0', '12', '19'])       # without a picture of INFINITAS's
        for n, image in enumerate(images):
            got = after.sprite(len(before.rects) + n)
            self.assertEqual(after.rects[len(before.rects) + n][2:], image.size)
            self.assertEqual(tuple(got[2][30][:3]), image.getpixel((0, 0))[:3])

    def test_the_file_reads_back(self):
        images = [Image.new('RGBA', (n + 1, 2), (n * 7, 50, 90, 255)) for n in range(len(L.NAMES) + 1)]
        found = L.read(L.packed(images))
        self.assertEqual([(found[name].size, found[name].getpixel((0, 0))) for name in (*L.NAMES, L.OWN)], [(i.size, i.getpixel((0, 0))) for i in images])
        self.assertRaises(ValueError, L.read, b'none')


if __name__ == '__main__':
    unittest.main()
