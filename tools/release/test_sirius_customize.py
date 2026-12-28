"""CUSTOMIZE as SIRIUS PS2 has it: the container, the launcher's lists and the runtime count on the same things."""
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

import older_frames
import sirius_customize as C
import sirius_items as I

OFFDISC = Path(__file__).resolve().parents[1] / 'offdisc'
read = lambda *p: OFFDISC.joinpath(*p).read_text(encoding='utf-8')
number = lambda text, name: int(re.search(r'#define %s (\d+)u?\b' % name, text)[1])


class Customize(unittest.TestCase):
    def test_the_launcher_and_the_runtime_count_on_the_same_choices(self):
        launcher, header = read('launcher', 'main.c'), read('custom_art.h')
        self.assertEqual((number(launcher, 'CUSTOMIZE'), number(launcher, 'ADDED'), number(launcher, 'ADDED_ANIMATION')), (C.SCREEN, *C.FIRST))
        self.assertEqual((number(header, 'SIRIUS_ART_ID'), number(header, 'TURNTABLE_KIND'), number(header, 'SIRIUS_COVER_ID'),
                          number(header, 'SIRIUS_COVERS')), (I.PACK, I.TURN_KIND, I.COVER_PACK, len(I.COVERS)))
        self.assertEqual(number(header, 'SIRIUS_FRAME_EMPRESS'), len(C.FRAMES))

    def test_the_frames_are_in_the_order_of_the_runtime(self):
        self.assertEqual(set(C.FRAMES), set(older_frames.SIRIUS))
        dirs = re.findall(r'"(\w+)"', re.search(r'dir\[EVENT_FRAMES\] = \{([^}]+)\}', read('launcher', 'main.c'))[1])
        self.assertEqual(C.FRAMES, ('sirius', dirs[5], *dirs[:5]))

    def test_s_random_has_the_arcades_burst_too_for_each_lane_alone(self):
        source = read('customize_assets.c')
        code = source[source.index('static s32 ca_burst('):source.index("/* An owner's turntable (0)")]
        test = """#include <assert.h>
typedef unsigned u32;typedef int s32;typedef unsigned char u8;
#include "custom_art.h"
static struct {const struct custom_art_pack *custom_bomb[2];u8 native[2];} ca;
static u32 next,asked;static u32 ca_random(u32 n){asked=n;return next;}
%s
int main(void){
 static struct custom_art_pack pack;ca.custom_bomb[0]=ca.custom_bomb[1]=&pack;
 for(u32 lane=0;lane<8;lane++)assert(ca_custom_burst(1,lane)==&pack);          /* chosen for all hits: every lane's */
 for(next=0;next<9;next++)assert(ca_burst(1,7)==(s32)next&&asked==10&&!ca_custom_burst(1,7)&&ca_custom_burst(1,6)&&ca_custom_burst(0,7));
 next=9;assert(ca_burst(1,7)==0&&ca_custom_burst(1,7)==&pack);
 return 0;
}
""" % code
        with tempfile.TemporaryDirectory() as t:
            Path(t, 'burst.c').write_text(test, encoding='utf-8')
            subprocess.run(['gcc', '-m32', '-std=gnu11', '-w', '-I', OFFDISC, Path(t, 'burst.c'), '-o', Path(t, 'burst')], check=True)
            subprocess.run([Path(t, 'burst')], check=True)

    def test_a_plate_has_the_words_white_as_its_letters(self):
        from PIL import Image
        plate, word = Image.new('RGBA', (114, 25), (160, 160, 160, 255)), Image.new('RGBA', (80, 20))
        word.paste((0, 0, 0, 255), (10, 4, 60, 16))
        word.paste((255, 255, 255, 255), (12, 6, 20, 14))
        out = C.named(plate, word)
        self.assertEqual([out.getpixel((x, 12)) for x in (9, 12, 30)], [(160, 160, 160, 255), (0, 0, 0, 255), (160, 160, 160, 255)])


if __name__ == '__main__':
    unittest.main()
