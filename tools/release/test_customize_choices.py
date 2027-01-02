"""OMNIMIX's CUSTOMIZE: pairs of lane covers, the numbers that its pictures, the runtime and the launcher share, what is written to launcher.cfg."""
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

import choice_art as A

try:
    import numpy as np
    from PIL import Image
    import cover_pairs as P
except ImportError:
    P = None

OFFDISC = Path(__file__).resolve().parent.parent / 'offdisc'


def read(*name):
    return (OFFDISC / Path(*name)).read_text(encoding='utf-8')


def cut(source, first, after):
    at = source.index(first)
    return source[at:source.index(after, at)]


def run(code):
    with tempfile.TemporaryDirectory() as t:
        Path(t, 't.c').write_text(code, encoding='utf-8')
        subprocess.run(['gcc', '-m32', '-std=gnu11', '-w', '-I', OFFDISC, Path(t, 't.c'), '-o', Path(t, 't')], check=True)
        return subprocess.run([Path(t, 't')], check=True, capture_output=True, text=True).stdout


@unittest.skipIf(P is None, 'Pillow or numpy is not installed')
class CoverPairs(unittest.TestCase):
    @staticmethod
    def picture(seed, size=(147, 321)):
        rng = np.random.default_rng(seed)
        small = Image.fromarray(rng.integers(0, 256, (16, 8, 3), np.uint8)).resize(size, Image.BICUBIC)
        return Image.blend(small, Image.fromarray(rng.integers(0, 256, (40, 20, 3), np.uint8)).resize(size, Image.BICUBIC), .5)

    def test_a_picture_is_found_cut_elsewhere_and_larger(self):
        old = [self.picture(n) for n in range(4)]
        find = P.Finder(old)
        new = old[2].resize((250, 480), Image.LANCZOS).crop((8, 12, 244, 470))
        at, likeness = find.best(new)
        self.assertEqual(at, 2)
        self.assertGreater(likeness, 2 * P.SAME)
        self.assertLess(find.best(self.picture(9))[1], P.SAME)

    def test_an_old_picture_is_one_of_the_new_ones_only(self):
        self.assertEqual(P.chosen({1: (5, .3), 2: (5, .9), 3: (6, P.SAME), 4: (7, P.SAME - .01)}), {2: 5, 3: 6})


class Numbers(unittest.TestCase):
    def test_the_pictures_and_the_runtime_agree(self):
        header, code = read('custom_art.h'), read('choice_list.c')
        number = lambda name: int(re.search(r'#define %s (\d+)' % name, header)[1])
        self.assertEqual([number(n) for n in ('CHOICE_PAGE_KIND', 'CHOICE_VIEW_KIND', 'CHOICE_STEP', 'CHOICE_LENGTHS', 'CHOICE_LOOKS')], [A.PAGES, A.VIEWS, A.STEP, A.LENGTHS, A.LOOKS])
        own = {k: int(v) for k, v in re.findall(r'(CL_\w+) = (\d+)[,} ]', code)}
        self.assertEqual((own['CL_ICONS'], own['CL_OWN_COVERS'], own['CL_OWN_BURSTS'], own['CL_LENGTHS']), (A.CELLS, A.OWN[A.COVER], A.OWN[A.BURST], len(A.BEAM_KINDS)))
        for name in 'songdb.h', 'custom_art.h':
            self.assertEqual(read(name), read('launcher', name))

    def test_the_launcher_patches_the_calls_that_the_runtime_names(self):
        names = re.search(r"syms\['ch_' \+ n\] for n in \(([^)]+)\)", read('build_vdisc.py'))[1]
        launcher = cut(read('launcher', 'main.c'), 'static int customize_rows(int less)\n', ';')
        self.assertEqual([n.replace('_hook', '').upper() for n in re.findall(r"'(\w+)'", names)], re.search(r'enum \{ ([\w, ]+) \}', launcher)[1].split(', '))

    def test_the_lengths_are_the_nearest_of_three_everywhere(self):
        game = cut(read('customize_render.c'), 'static const u8 cs_beam_percents', 'static u32 cs_beam_length(')
        launcher = re.search(r'beam_len = (beam_len >= [^;]+);', read('launcher', 'main.c'))[1].replace('beam_len', 't')
        rows = run('#include <stdio.h>\ntypedef unsigned u32;typedef int s32;typedef unsigned char u8;\n%s\nint main(void){for(int t=1;t<=20;t++){u32 k=cs_beam_nearest(t);printf("%%u %%u %%u %%u\\n",k,cs_beam_percents[k],cs_beam_tenths[k],%s);}return 0;}' % (game, launcher))
        rows = [[int(n) for n in r.split()] for r in rows.splitlines()]
        self.assertEqual([r[0] for r in rows], [2] * 5 + [1] * 3 + [0] * 12)
        self.assertTrue(all(r[2] == r[3] for r in rows))
        self.assertEqual({r[0]: r[1] for r in rows}, {0: 100, 1: 80, 2: 33})


class Saving(unittest.TestCase):
    def test_every_choice_is_written_random_too(self):
        code = cut(read('mod_menu.c'), 'static const char *const menu_skin_keys', '#endif')
        out = run('''#include <stdio.h>
typedef unsigned u32;typedef int s32;typedef unsigned char u8;
#define LOOP_PAD()
#include "menu_settings.h"
enum { RANDOM_NOTES = 1, RANDOM_JUDGE = 2, RANDOM_BEAM = 4 };
#define RANDOM_BEAMS 100u
#define CUSTOM_BOMB_BASE 32
static struct { int art[2][3]; } menu_customize;
struct one { char dir[8]; };
static struct skin_set { u32 note, judge; struct one n[3], j[3]; } set = { 0, 0, { { "" }, { "n1" }, { "n2" } }, { { "" }, { "j1" }, { "j2" } } };
static struct { struct skin_set *set; u32 cover_pack, beam_pack, random; } skin = { &set };
%s
static void show(void) { char b[256] = ""; int n = menu_skin_emit(b, 255); for (char *p = b; *p; p++) if (*p == 10) *p = ','; printf("%%d %%s\\n", n >= 0, b); }
int main(void) {
    show();
    set.note = 2; set.judge = 1; skin.cover_pack = 482; skin.beam_pack = 7; menu_customize.art[0][1] = 36; menu_customize.art[1][1] = 37; show();
    menu_customize.art[1][1] = 36; skin.random = 7; show();
    return 0;
}''' % code)
        self.assertEqual(out.splitlines(), ['1 ', '1 noteskin n2,judgeskin j1,coverpack 482,beampack 7,', '1 noteskin *,judgeskin *,coverpack 482,beampack 100,bombpack 4,'])
        launcher = read('launcher', 'main.c')
        for line in '"noteskin *"', '"judgeskin *"', 'beam_pack == (int)RANDOM_BEAMS':
            self.assertIn(line, launcher)


class Sliding(unittest.TestCase):
    def test_a_row_is_the_same_from_the_first_frame_of_a_slide_to_the_last(self):
        """The game's clips have rows 50 apart, the category at 203 before a slide and after it; six places ask, a seventh row is one of them twice."""
        code = cut(read('custom_choices.c'), 'static s32 ch_slid(', '\n}\n') + '\n}\n'
        out = run('''#include <stdio.h>
#include <stdint.h>
typedef int s32;typedef uint16_t u16;
static u16 rows;
%s
int main(void) {
    for (rows = 6; rows < 10; rows++) for (s32 was = 0; was < rows; was++) for (s32 way = -1; way < 2; way++) {
        s32 state[40] = { 0 };
        state[12] = (was - way + rows) %% rows; state[35] = way;
        printf("%%d %%d %%d", rows, was, way);
        for (s32 at = way == 1 ? -3 : -2; at <= (way == -1 ? 4 : 3); at++) {
            s32 place[4] = { 0, 0, 377, 203 + 50 * at + 7 * way * 5 }, asked = at == 4 ? -2 : at == -3 ? 3 : at;          /* the twin of the other end */
            printf(" %%d", ch_slid(state, (was + asked + 2 * rows) %% rows, place));
        }
        puts("");
    }
    return 0;
}''' % code.replace('*(const u16 *)0x15b83c', 'rows'))
        for line in out.splitlines():
            rows, was, way, *shown = map(int, line.split())
            first = was - (3 if way == 1 else 2)
            self.assertEqual(shown, [(first + k) % rows for k in range(6 + (way != 0))], line)


if __name__ == '__main__':
    unittest.main()
