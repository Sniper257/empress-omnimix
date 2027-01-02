"""CUSTOMIZE as SIRIUS PS2 has it: the container, the launcher's lists and the runtime count on the same things."""
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

import lincle_customize as L
import lincle_sounds
import older_frames
import resort_customize as R
import resort_items
import resort_sounds
import sirius_customize as C
import sirius_items as I

OFFDISC = Path(__file__).resolve().parents[1] / 'offdisc'
read = lambda *p: OFFDISC.joinpath(*p).read_text(encoding='utf-8')
number = lambda text, name: int(re.search(r'#define %s (\d+)u?\b' % name, text)[1])


class Customize(unittest.TestCase):
    def test_the_launcher_and_the_runtime_count_on_the_same_choices(self):
        launcher, header = read('launcher', 'main.c'), read('custom_art.h')
        self.assertEqual(header, read('launcher', 'custom_art.h'))
        self.assertEqual((number(launcher, 'CUSTOMIZE'), number(launcher, 'ADDED'), number(launcher, 'ADDED_ANIMATION')), (C.SCREEN, *C.FIRST))
        self.assertEqual([number(header, name) for name in ('SIRIUS_ART_ID', 'TURNTABLE_KIND', 'SIRIUS_COVER_ID')], [I.PACK, I.TURN_KIND, I.COVER_PACK])
        self.assertEqual([number(header, name) for name in ('RESORT_ART_ID', 'RESORT_COVER_ID')], [resort_items.PACK, resort_items.COVER_PACK])
        self.assertEqual([number(header, name) for name in ('LINCLE_ART_ID', 'LINCLE_COVER_ID')], [L.PACK, L.COVER_PACK])
        self.assertEqual((L.COVER_PACK + len(L.COVERS), L.PACK + 3), (resort_items.COVER_PACK, resort_items.PACK))          # none has another's
        in_place = re.search(r'COVERS_IN_PLACE \{(.+?)\}', header)[1].split(',')
        for name, sirius, own in (('FRAMES', len(C.FRAMES), lambda o: len(o.frames)), ('EXPLOSIONS', 1, lambda o: len(o.explosions)), ('TURNTABLES', 1, lambda o: len(o.turntables)),
                                  ('COVERS', len(I.COVERS), lambda o: len(o.covers) - len(in_place)), ('MUSICS', 0, lambda o: o.musics)):
            self.assertEqual([int(n) for n in re.search(r'OWN_%s\(game\) OWN\(game,(\d+)u,(\d+)u,(\d+)u\)' % name, header).groups()], [sirius, own(R.RESORT), own(L.OFFER)])
        self.assertEqual((R.RESORT.musics, L.OFFER.musics), (resort_sounds.CHOICES, lincle_sounds.GAME.choices))
        self.assertEqual(L.COVERS[-len(in_place):], R.COVERS[-len(in_place):])

    def test_the_files_of_the_music_are_the_launchers(self):
        launcher = read('launcher', 'main.c')
        listed = [f.strip() for f in re.sub(r'/\*.*?\*/', '', re.search(r'LOOK_FILES\[\] = \{(.+?)\};', launcher, re.S)[1]).split(',')][number(launcher, 'LOOK_MUSICS'):]
        self.assertEqual({int(f) for f in listed}, {f for n in range(1, resort_sounds.CHOICES + 1) for f in resort_sounds.choice_files(n)} | {0})       # 0: a song's own bank

    def test_the_pictures_of_resort_anthem_follow_one_another_in_the_launchers_order(self):
        source = read('launcher', 'main.c')
        code = source[source.index('#define CUSTOMIZE_RANDOM'):source.index('/* The rows of CUSTOMIZE beside')]
        test = """#include <stdio.h>
#include <string.h>
typedef unsigned u32;typedef unsigned char u8;
#define GAME_SIRIUS 1
#define GAME_RESORT 2
#define GAME_LINCLE 3
#include "custom_art.h"
#define CUSTOMIZE 453
#define HANDLE(n) (CUSTOMIZE << 16 | (n))
#define ADDED 630
#define ADDED_ANIMATION 122
#define LOOK_MUSICS 5
#define select_musics() 0
static struct { struct { u32 musics; } *event; } *sdb;
static int home=1,home_game;
static u32 memory[0x280000 / 4],heap[4096],*next=heap;
#define W(at) (&memory[(at) / 4])
static u32 *tab_alloc(u32 n){u32 *p=next;next+=n/4;return p;}
static int menu_there(int n){return 1;}static int look_sound(int n){return 1;}static int voice_fixed(void){return 0;}static int narrator_rows(void){return 0;}
static int apply_word(u32 at,u32 was,u32 now,const char *what){if((at&0xf00000)==0x100000)memory[at/4]=now;return 0;}
%s
static void show(u32 *t,int n){for(int i=0;i<n;i++)printf("%%d ",(int)(t[i]&0xffff));puts("");}
int main(void){
 static const u32 at[]={0x264ec0,0x264ee0,0x264f00,0x264fa0,0x265040,0x265070,0x2650a0,0x2650d0};
 for(home_game=1;home_game<4;home_game++){
  for(int k=0;k<8;k++)for(int i=0;i<40;i++)memory[at[k]/4+i]=1000+i;
  next=heap;home_lists();u32 *t=heap;
  int n[]={OWN_FRAME_RANDOM(home_game)+1,OWN_FRAME_RANDOM(home_game)+1,OWN_COVER_RANDOM(home_game)+1,OWN_COVER_RANDOM(home_game)+1,OWN_TURNTABLE_RANDOM(home_game)+1,OWN_TURNTABLE_RANDOM(home_game)+1,OWN_EXPLOSION_RANDOM(home_game)+2,OWN_EXPLOSION_RANDOM(home_game)+2};
  for(int k=0;k<8;k++){show(t,n[k]);t+=n[k];}
  printf("%%d\\n",(int)(t-next));
  show(W(0x265100)+1,10);
 }
 return 0;
}
""" % code
        with tempfile.TemporaryDirectory() as t:
            Path(t, 'lists.c').write_text(test, encoding='utf-8')
            subprocess.run(['gcc', '-m32', '-std=gnu11', '-w', '-I', OFFDISC, Path(t, 'lists.c'), '-o', Path(t, 'lists')], check=True)
            rows = [[int(n) for n in line.split()] for line in subprocess.run([Path(t, 'lists')], check=True, capture_output=True, text=True).stdout.splitlines()]
        sirius, resort, lincle = rows[:10], rows[10:20], rows[20:]
        self.assertEqual((len(sirius[0]), sirius[0][7:9], sirius[2][36], sirius[4][9], sirius[6][9]), (10, [1000, 1006], C.FIRST[0] + 2, C.FIRST[1] + 1, C.FIRST[1]))
        self.assertEqual((sirius[8], sirius[9]), ([0], list(range(1013, 1023))))         # its names of music are the game's
        for rows, offer in (resort, R.RESORT), (lincle, L.OFFER):
            sprites, animations = offer.sprites, offer.animations
            group = lambda name, n, at=0: list(range(sprites[name] + at, sprites[name] + at + n))
            covers, bursts, discs = len(offer.covers) - 4, len(offer.explosions), len(offer.turntables)
            self.assertEqual(rows[0], [*group('frames', len(offer.frames)), 1000, sprites['frames']])
            self.assertEqual(rows[1], [*group('frame_icons', len(offer.frames)), 1000, 1007])
            for row, name in (rows[2], 'covers'), (rows[3], 'cover_icons'):
                self.assertEqual((row[36:], [row[n] for n in (14, 25, 34, 35)], row[13]), ([*group(name, covers), 1036], group(name, 4, covers), 1013))
            self.assertEqual((rows[5][9:9 + discs], rows[7][9:9 + bursts]), (group('disc_icons', discs), group('explosion_icons', bursts)))
            self.assertEqual(rows[4][9:], [*range(animations['turntables'], animations['turntables'] + discs), 1009])
            self.assertEqual(rows[6][9:], [*range(animations['explosions'], animations['explosions'] + bursts), 1009, 1010])
            self.assertEqual((rows[8], rows[9][:offer.musics + 1]), ([0], [*group('music', offer.musics), 158]))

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
#define GAME_RESORT 2
#define GAME_LINCLE 3
static struct {u32 home_game;} skin={1};
static struct {const struct custom_art_pack *custom_bomb[2];u8 native[2];} ca;
static u32 next,asked,own=1;static s32 item_won(s32 explosion){return explosion&&own;}static u32 ca_random(u32 n){asked=n;return next;}
#define LOOP_PAD()
static s32 shut=-1;static s32 shop_open(s32 category,s32 n){assert(category==3);if(n!=shut)return 1;next=7;return 0;}
%s
int main(void){
 static struct custom_art_pack pack;ca.custom_bomb[0]=ca.custom_bomb[1]=&pack;
 for(u32 lane=0;lane<8;lane++)assert(ca_custom_burst(1,lane)==&pack);          /* chosen for all hits: every lane's */
 for(next=0;next<9;next++)assert(ca_burst(1,7)==(s32)next&&asked==10&&!ca_custom_burst(1,7)&&ca_custom_burst(1,6)&&ca_custom_burst(0,7));
 next=9;assert(ca_burst(1,7)==0&&ca_custom_burst(1,7)==&pack);
 own=0;next=8;assert(ca_burst(1,7)==8&&asked==9);                                     /* not won yet */
 own=1;skin.home_game=GAME_LINCLE;next=9;assert(ca_burst(1,7)==0);next=9;shut=11;assert(ca_burst(1,7)==7);next=3;shut=3;assert(ca_burst(1,7)==7);       /* Lincle's own is the eleventh; what was not bought does not come */
 return 0;
}
""" % code
        with tempfile.TemporaryDirectory() as t:
            Path(t, 'burst.c').write_text(test, encoding='utf-8')
            subprocess.run(['gcc', '-m32', '-std=gnu11', '-w', '-I', OFFDISC, Path(t, 'burst.c'), '-o', Path(t, 'burst')], check=True)
            subprocess.run([Path(t, 'burst')], check=True)


if __name__ == '__main__':
    unittest.main()
