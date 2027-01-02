"""The covers of ACCURACY MODE (arcade_covers.c) against the arcades' rule, frame by frame."""
import ctypes, pathlib, random, subprocess, tempfile, unittest

OFFDISC = pathlib.Path(__file__).parents[1] / 'offdisc'
SUD, HID, LIFT = 1, 2, 4
SIRIUS, RESORT, LINCLE = 1, 2, 3
STUB = r'''
#include <stdint.h>
#include <string.h>
typedef uint32_t u32; typedef int32_t s32; typedef uint8_t u8; typedef uint16_t u16;
#define LOOP_PAD()
#define FS_ARGS int a
#define FS_PASS a
#define ARCADE_COVERS_TEST
#include "menu_settings.h"
enum {GAME_SIRIUS=1,GAME_RESORT,GAME_LINCLE};
static struct {u32 home_game;} skin;
static struct mm_control menu_control={1,MM_OPTIONS_INITIALIZER,""};
static struct {u32 live,mask,start_bpm,need_start;} fhs={1,1,150,0};
u32 form_sud[2],form_hid[2],start_[2],select_[2],hold[2],double_,players=1,stage=5,tempo_=150,steps[2]={800000,800000},fixed,quit,saved[1+8*14],normal;
int turned[2]; s32 remod[2]; short cover[2]; u8 shown[2],own[2],pulse[2];
#define AC_FORM_SUD(s) form_sud[s]
#define AC_FORM_HID(s) form_hid[s]
#define AC_SAVE() (saved+1)
#define accurate() (!normal)
#define fs_dp() double_
#define fs_phase() stage
#define fh_active_mask() (double_?3:players)
#define fh_fixed() fixed
#define fh_bpm() ((s32)tempo_)
#define fh_bpm_for(s) tempo_
#define fh_step(s) steps[s]
#define fh_start(s) start_[s]
#define fh_select(s) select_[s]
#define fh_byte(a) own[(a)&1]
#define fh_store(p,v) (*(p)=(v))
#define fh_mul(a,b) ((unsigned long long)(a)*(b))
#define fh_div(a,b) ((u32)((a)/(b)))
#define FH_COVER(s) cover[s]
#define FH_VISIBLE(s) shown[s]
#define FH_HOLD(s) hold[s]
#define FH_PULSE(s) pulse[s]
#define FH_TAP_FRAMES 12
#define QUIT_AT_ONCE quit
#define LIFT_REMOD(s) remod[s]
#define RM_ACTIVE(bit) 1
#define HID_TURN(s) 0
#define usb_input_turned(s,n) (*(n)=turned[s],1)
#define cover_pace(s,way,held) (way)
#define ac_choose(s) (form_sud[s]=2)
unsigned long long covers_end_body(int a){return a;}
#define HID_NUMBER(text,colour,x,y) ((void)(text))
#define fs_word(a) ((a)*0u)
'''
DRIVE = r'''
void begin(u32 game,u32 sud,u32 hid){skin.home_game=game;form_sud[0]=form_sud[1]=sud;form_hid[0]=form_hid[1]=hid;ac_start();}
void frame(void){ac_update();}
s32 height(u32 kind){return kind==1?ac.sud[0]:kind==2?ac.hid[0]:ac.lift[0];}
u32 out(void){return ac.out[0];}
u32 green(u32 all){u32 k=ac_kinds(0);return ac_green(0,ac_lines(0,all?k:k&AC_LIFT));}
struct mm_options *kept(void){return &menu_control.options;}
void forms(u32 accurate_mode){normal=!accurate_mode;skin.home_game=1;ac_forms();normal=0;}
int text(char *to){return mm_emit(&menu_control.options,to,4096);}
int parse(const char *from){mm_defaults(&menu_control.options);return mm_parse(&menu_control.options,from,strlen(from));}
'''


def build(path):
    (path / 't.c').write_text(STUB + '#include "arcade_covers.c"\n' + DRIVE)
    subprocess.run(['gcc', '-shared', '-fPIC', '-O1', '-I', str(OFFDISC), '-o', str(path / 't.so'), str(path / 't.c')], check=True)
    return ctypes.CDLL(str(path / 't.so'))


class Ours:
    def __init__(self, c):
        self.c = c

    def set(self, name, *values):
        var = (ctypes.c_uint32 * len(values)).in_dll(self.c, name)
        var[:] = [v & 0xffffffff for v in values]

    def begin(self, game, kinds):
        for name in ('start_', 'select_', 'hold'):
            self.set(name, 0, 0)
        self.c.begin(game, 2 if kinds & SUD else 0, 2 if kinds & HID else 3 if kinds & LIFT else 0)

    def frame(self, start, turn):
        self.set('start_', start)
        self.set('hold', start)
        self.set('turned', turn)
        self.c.frame()

    def see(self):
        kinds = (SUD if ctypes.c_uint32.in_dll(self.c, 'form_sud').value == 2 else 0) | {0: 0, 2: HID, 3: LIFT}[ctypes.c_uint32.in_dll(self.c, 'form_hid').value]
        return kinds, self.c.out() if kinds != LIFT else 1, *(self.c.height(k) for k in (SUD, HID, LIFT) if kinds & k)

    def green(self, whole=True):
        return self.c.green(whole)


class Arcade:
    """SIRIUS 0x41e370, 0x41e480 and 0x41e560 in the arcade's own numbers, which are one more than ours"""
    def __init__(self):
        self.kept = {SUD: 0, HID: 0, LIFT: 0}

    def begin(self, game, kinds):
        self.game, self.kinds, self.state, self.since, self.held, self.shade, self.turned = game, kinds, 1, 0, True, 0, 0      # START may be held from before
        for kind in self.kept:
            if not kinds & kind and not (kind == LIFT and game == LINCLE) or not self.kept[kind]:
                self.kept[kind] = 41
        if kinds & SUD and kinds & HID:
            self.kept[SUD] = self.kept[HID] = min(self.kept[SUD], self.kept[HID] if game == SIRIUS else 161, 161)

    def frame(self, start, turn):
        v = self.kept
        if start and not self.held:
            self.since += 15
            if self.since > 15 and (self.game != SIRIUS or self.since < 28):
                self.since, self.state = 0, -self.state
                if self.kinds & SUD and self.kinds & LIFT:
                    if self.state < 0:
                        self.seen = 321 - v[LIFT] - v[SUD]
                    elif self.seen >= 0 or self.game == SIRIUS:
                        v[SUD] = max(321 - v[LIFT] - self.seen, 0)
                if not self.kinds & (SUD | HID):
                    self.kinds, self.state = self.kinds | SUD, 1
        self.since = max(self.since - 1, 0)
        self.turned = self.turned + turn if self.shade else 0
        self.shade = min(self.shade + 2, 15) if start else max(self.shade - 2, 0)
        if start:
            turn, self.turned = self.turned, 0
            if self.kinds & SUD and self.state > 0:
                v[SUD] -= turn
            elif self.kinds & LIFT:
                v[LIFT] += turn
            if self.kinds & HID and (self.state > 0 or self.game == SIRIUS):
                v[HID] += -turn if self.kinds & SUD else turn
        self.held = bool(start)
        v[SUD], v[HID], v[LIFT] = (min(max(v[k], least), most) for k, least, most in ((SUD, 17, 321), (HID, 17, 321), (LIFT, 1, 305)))
        if self.kinds & SUD and self.kinds & HID:
            v[SUD], v[HID] = min(v[SUD], 161), min(v[HID], 161)
        elif self.kinds & SUD and self.kinds & LIFT:
            if self.state > 0 or self.game == SIRIUS:       # the others leave it alone while it is away
                v[SUD] = min(v[SUD], 322 - v[LIFT])

    def see(self):
        return self.kinds, int(self.state > 0 or self.kinds == LIFT), *(self.kept[k] - 1 for k in (SUD, HID, LIFT) if self.kinds & k)


def play(seed, arcade, ours, frames=400, songs=4):
    """The same songs on both; the frame where they differ"""
    random_ = random.Random(seed)
    game = random_.choice((SIRIUS, RESORT, LINCLE)) if type(arcade) is Arcade else SIRIUS
    for song in range(songs):
        kinds = random_.choice((0, SUD, HID, SUD | HID, LIFT, LIFT | SUD))
        arcade.begin(game, kinds)
        ours.begin(game, kinds)
        start = way = 0
        for n in range(frames):
            if random_.random() < random_.choice((.03, .2)):
                start ^= 1
            if random_.random() < .05:
                way = random_.choice((-9, -3, -1, 0, 1, 3, 9))
            arcade.frame(start, way)
            ours.frame(start, way)
            if arcade.see() != ours.see():
                return 'seed %d song %d frame %d: %s, ours %s' % (seed, song, n, arcade.see(), ours.see())


class ArcadeCovers(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.c = build(pathlib.Path(self.dir.name))
        self.ours = Ours(self.c)
        self.addCleanup(self.dir.cleanup)

    def start(self, game, kinds):
        self.ours.begin(game, kinds)
        self.ours.frame(0, 0)

    def turn(self, lines):
        self.ours.frame(1, 0)
        self.ours.frame(1, lines)
        self.ours.frame(0, 0)
        for _ in range(20):
            self.ours.frame(0, 0)

    def twice(self, frames=6):
        self.ours.frame(1, 0)
        for _ in range(frames - 1):
            self.ours.frame(0, 0)
        self.ours.frame(1, 0)
        for _ in range(20):
            self.ours.frame(0, 0)

    def test_the_arcades_rule(self):
        for seed in range(60):
            arcade, ours = Arcade(), Ours(self.c)
            arcade.begin(SIRIUS, 0), ours.begin(SIRIUS, 0)
            self.assertIsNone(play(seed, arcade, ours))

    def test_sudden_plus_called_over_a_high_lift_keeps_its_first_height(self):
        self.start(SIRIUS, LIFT)
        self.turn(400)
        self.turn(-400)
        self.twice()
        self.assertEqual(self.ours.see(), (SUD | LIFT, 1, 40, 0))

    def test_limits(self):
        for kinds, most in ((SUD, (320,)), (HID, (16,)), (SUD | HID, (160, 160)), (LIFT, (0,)), (SUD | LIFT, (280, 40))):
            self.start(SIRIUS, 0)
            self.start(SIRIUS, kinds)
            self.turn(-400)
            self.assertEqual(self.ours.see()[2:], most)
        for kinds, least in ((SUD, (16,)), (HID, (320,)), (LIFT, (304,))):
            self.start(SIRIUS, 0)
            self.start(SIRIUS, kinds)
            self.turn(400)
            self.assertEqual(self.ours.see()[2:], least)

    def test_start_twice_within_the_arcades_time(self):
        for game, first in (SIRIUS, 3), (RESORT, 2), (LINCLE, 2):
            works = []
            for frames in range(2, 20):
                self.start(game, SUD)
                self.twice(frames)
                if not self.ours.see()[1]:
                    works.append(frames)
            self.assertEqual(works, list(range(first, 15)))

    def test_put_away_at_the_end_is_out_again_in_the_next_song(self):
        self.start(SIRIUS, SUD)
        self.turn(-60)
        self.twice()
        self.assertEqual(self.ours.see(), (SUD, 0, 100))
        self.start(SIRIUS, SUD)
        self.assertEqual(self.ours.see(), (SUD, 1, 100))

    def test_double_play_has_one_cover(self):
        self.ours.set('double_', 1)
        self.start(SIRIUS, SUD)
        for side in (0, 1):
            self.ours.set('hold', *(int(s == 1 - side) for s in (0, 1)))
            self.ours.set('start_', *(int(s == 1 - side) for s in (0, 1)))
            self.ours.set('turned', 0, 0)
            self.c.frame()
            self.ours.set('turned', *(-10 * int(s == side) for s in (0, 1)))
            self.c.frame()
            self.ours.set('start_', 0, 0), self.ours.set('hold', 0, 0)
            for _ in range(20):
                self.c.frame()
        self.assertEqual(list((ctypes.c_short * 2).in_dll(self.c, 'cover')), [60, 60])

    def test_green_number(self):
        self.start(SIRIUS, SUD)
        self.turn(-60)
        lines_a_frame = 150 * 301 * 2 * 4 / 65536
        self.assertEqual(self.ours.green(), -(-10 * 220 // lines_a_frame))

    def test_hi_speed_moves_sudden_plus_in_lincle_alone(self):
        for game in (SIRIUS, RESORT, LINCLE):
            self.ours.set('steps', 800000, 800000), self.ours.set('tempo_', 150)
            self.start(SIRIUS, 0)
            self.start(game, SUD)
            self.turn(-60)
            green = self.ours.green()
            self.press_select()
            self.ours.set('steps', 900000, 900000)
            self.ours.frame(1, 0)
            if game != LINCLE:
                self.assertEqual(self.ours.see()[2], 100)
                continue
            self.assertEqual(self.ours.see()[2], 320 - 220 * 9 // 8)
            self.assertAlmostEqual(self.ours.green(), green, delta=5)
            self.ours.set('tempo_', 200)
            self.ours.frame(1, 0)
            self.ours.set('steps', 800000, 800000)
            self.ours.frame(1, 0)
            self.assertEqual(self.ours.see()[2], 320 - 220 * 9 // 8)
            self.ours.frame(0, 0), self.press_select()
            self.assertEqual(self.kept('ac_follow'), 1)

    def press_select(self):
        self.ours.frame(1, 0)
        self.ours.set('select_', 1)
        self.ours.frame(1, 0)
        self.ours.set('select_', 0)
        self.ours.frame(1, 0)
        self.ours.frame(0, 0)

    def kept(self, name):
        text = ctypes.create_string_buffer(4096)
        self.assertGreater(self.c.text(text), 0)
        return dict((k, int(v)) for k, v in (l.split() for l in text.value.decode().splitlines())).get(name.replace('_', '') + '1', 0)

    def test_what_is_kept_is_apart_from_normal_mode(self):
        before = 'settings 1\nfhsc1 123\nfhsv1 1\nlifth1 77\nliftspan1 99\nhidh1 55\n'
        self.assertEqual(self.c.parse(before.encode()), 0)
        for kinds in (SUD, SUD | HID, LIFT | SUD, LIFT, 0):
            self.start(LINCLE, kinds)
            self.turn(-30)
            self.twice()
            self.turn(20)
        text = ctypes.create_string_buffer(4096)
        self.c.text(text)
        for line in before.splitlines():
            self.assertIn(line, text.value.decode().splitlines())
        self.assertEqual(self.c.parse(text.value), 0)

    def test_the_forms_of_the_two_modes_change_places(self):
        save = (ctypes.c_uint32 * 113).in_dll(self.c, 'saved')
        normal = [random.Random(1).randrange(4) for _ in range(112)]
        save[1:] = [v if k % 14 in (3, 4) else 7 * k for k, v in enumerate(normal)]
        was = list(save)
        self.c.forms(1)
        self.assertEqual([save[1 + k * 14 + n] for k in range(8) for n in (3, 4)], [0] * 16)
        save[1 + 3], save[1 + 4] = 3, 2
        self.c.forms(1)
        self.assertEqual((save[1 + 3], save[1 + 4]), (3, 2))
        self.c.forms(0)
        self.assertEqual(list(save), was)
        self.c.forms(1)
        self.assertEqual((save[1 + 3], save[1 + 4]), (3, 2))


if __name__ == '__main__':
    unittest.main()
