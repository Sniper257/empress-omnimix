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
static struct {u32 live,mask,start_bpm,need_start,units[2];} fhs={1,1,150,0};
u32 form_sud[2],form_hid[2],start_[2],hold[2],double_,players=1,stage=5,tempo_=150,steps[2]={800000,800000},fixed,saved[1+8*14],normal,links=3,song_=1,select_[2],page[2],game_type[2],regul;
s32 game_green[2];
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
#define fh_links(bit) (links>>(bit)&1u)
#define fh_step(s) steps[s]
#define fh_regul(s) regul
#define fh_select(s) select_[s]
#define fh_profile(s) (double_?2+(s):(s))
#define FH_TAP_FRAMES 12
#define QUIT_AT_ONCE 0
#define AC_LEAVES() 0
#define AC_GAME_TYPE(s) game_type[s]
#define AC_GAME_SET_TYPE(s,b) (game_type[s]=(b))
#define AC_GAME_GREEN(s) game_green[s]
#define AC_GAME_SET_GREEN(s,v) (game_green[s]=(v))
#define AC_PAGE_LIFT(s) remod[s]
#define AC_PAGE(s) page[s]
#define AC_PAGE_FLOATS(s,on) (page[s]=(page[s]&~4u)|((on)?4u:0u))
#define AC_SET_STEP(s,n) (steps[s]=fh_steps[n])
static const u32 fh_steps[11]={400000,600000,800000,900000,1000000,1100000,1200000,1300000,1400000,1500000,1600000};
static u32 fh_nearest(u32 units){u32 best=0,diff=~0u;for(u32 i=0;i<11;i++){u32 d=fh_steps[i]>units?fh_steps[i]-units:units-fh_steps[i];if(d<diff){diff=d;best=i;}}return best;}
static u32 fh_speed_clamp(u32 v){v=v<200000?200000:v>4000000?4000000:v;return v-v%100;}
static void fh_speed(u32 s,u32 v){fhs.units[s]=fh_speed_clamp(v);if(double_&&links&1)fhs.units[1-s]=fhs.units[s];}
#define fh_start(s) start_[s]
#define fh_byte(a) own[(a)&1]
#define fh_store(p,v) (*(p)=(v))
#define fh_mul(a,b) ((unsigned long long)(a)*(b))
#define fh_div(a,b) ((u32)((a)/(b)))
#define FH_COVER(s) cover[s]
#define FH_VISIBLE(s) shown[s]
#define FH_HOLD(s) hold[s]
#define FH_PULSE(s) pulse[s]
#define LIFT_REMOD(s) remod[s]
#define RM_ACTIVE(bit) 1
#define HID_TURN(s) 0
#define usb_input_turned(s,n) (*(n)=turned[s],1)
#define cover_pace(s,way,held) (way)
#define ac_choose(s) (form_sud[s]=2)
unsigned long long covers_end_body(int a){return a;}
#define HID_NUMBER(text,colour,x,y) ((void)(text))
#define fs_word(a) ((a)*0u)
static u32 kept_[256][15];
static void ac_song_key(u8 *key){memset(key,0,8);key[0]=(u8)song_;}
static u32 song_height(const u8 *song,u32 n){return song?kept_[*song][n]:0;}
static void song_height_keep(const u8 *song,u32 n,u32 h){if(song)kept_[*song][n]=h;}
'''
DRIVE = r'''
void begin(u32 game,u32 sud,u32 hid){skin.home_game=game;form_sud[0]=form_sud[1]=sud;form_hid[0]=form_hid[1]=hid;ac_start();}
void frame(void){ac_update();}
void end(void){ac_song_end();}
void type(u32 s,u32 b){ac_set_type(s,b);}
u32 is_b(u32 s){return ac_type_b(s);}
u32 *heights(void){return kept_[song_];}
s32 height(u32 kind){return kind==1?ac.sud[0]:kind==2?ac.hid[0]:ac.lift[0];}
u32 out(void){return ac.out[0];}
void mode(u32 accurate_mode){normal=!accurate_mode;}
u32 units(u32 s){return ac_units(s);}
u32 floats(void){return ac.floats[0];}
void key(u32 s,s32 n){fh_speed(s,(u32)((s32)fhs.units[s]+n*100000));}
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
        self.c.end()
        for name in ('start_', 'hold'):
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
    """SIRIUS 0x41e370, 0x41e480 and 0x41e560 in the arcade's own numbers, which are one more than ours; SUD+ and HID+ begin at the
    song's own heights, as EMPRESS's do"""
    def __init__(self):
        self.kept, self.song, self.kinds = {SUD: 0, HID: 0, LIFT: 0}, {}, 0

    def begin(self, game, kinds):
        self.song[self.kinds & (SUD | HID)] = self.kept[HID if self.kinds & (SUD | HID) == HID else SUD]
        self.game, self.kinds, self.state, self.since, self.held, self.shade, self.turned = game, kinds, 1, 0, True, 0, 0      # START may be held from before
        self.kept[SUD] = self.kept[HID] = self.song.get(kinds & (SUD | HID) or SUD, 41)
        if not self.kept[LIFT] or not kinds & LIFT and game != LINCLE:
            self.kept[LIFT] = 41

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
            ours.set('song_', 30 + seed)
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

    def test_omnimix_has_the_later_arcades_limits(self):
        self.c.mode(0)
        for kinds, most, least in ((SUD, (320,), (13,)), (HID, (13,), (320,)), (SUD | HID, (160, 160), (13, 13)), (LIFT, (0,), (265,)), (SUD | LIFT, (280, 40), (13, 40))):
            for lines, heights in (-400, most), (400, least):
                self.c.parse(b'settings 1\n')
                self.start(0, kinds)
                self.turn(lines)
                self.assertEqual(self.ours.see()[2:], heights)
        self.c.mode(1)

    def test_lift_turned_down_to_nothing_stays_there(self):
        self.c.mode(0)
        self.c.parse(b'settings 1\n')
        for turn, height in (0, 40), (-400, 0), (0, 0), (25, 25):
            self.start(LINCLE, LIFT)
            self.turn(turn)
            self.assertEqual(self.ours.see()[2:], (height,))
        self.c.mode(1)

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

    def both_turned(self):
        self.ours.set('double_', 1)
        self.start(SIRIUS, SUD)
        for side in (0, 1):
            self.ours.set('hold', 1, 1)                     # EMPRESS: either START holds both
            self.ours.set('start_', *(int(s == 1 - side) for s in (0, 1)))
            self.ours.set('turned', 0, 0)
            self.c.frame()
            self.ours.set('turned', *(-10 * (1 + side) * int(s == side) for s in (0, 1)))
            self.c.frame()
            self.ours.set('start_', 0, 0), self.ours.set('hold', 0, 0), self.ours.set('turned', 0, 0)
            for _ in range(20):
                self.c.frame()
        return list((ctypes.c_short * 2).in_dll(self.c, 'cover'))

    def test_double_play_follows_link(self):
        self.assertEqual(self.both_turned(), [70, 70])
        self.ours.set('links', 1)
        self.start(SIRIUS, 0)
        self.ours.set('song_', 2)
        self.assertEqual(self.both_turned(), [50, 60])

    def test_green_number(self):
        self.start(SIRIUS, SUD)
        self.turn(-60)
        lines_a_frame = 150 * 301 * 2 * 4 / 65536
        self.assertEqual(self.ours.green(), -(-10 * 220 // lines_a_frame))

    def test_type_b_keeps_the_green_number(self):
        for n, game in enumerate((SIRIUS, RESORT, LINCLE)):
            self.ours.set('steps', 800000, 800000), self.ours.set('tempo_', 150), self.ours.set('song_', 10 + n)
            self.c.type(0, 0)
            self.start(game, SUD)
            self.turn(-60)
            self.ours.set('steps', 900000, 900000)
            self.ours.frame(0, 0)
            self.assertEqual(self.ours.see()[2], 100)       # TYPE A stays
            self.c.type(0, 1)
            self.ours.frame(0, 0)
            self.turn(self.ours.see()[2] - 100)
            self.assertEqual(self.ours.see()[2], 100)
            green = self.ours.green()
            self.ours.set('steps', 800000, 800000)
            self.ours.frame(0, 0)
            self.assertEqual(self.ours.see()[2], 125)
            self.assertAlmostEqual(self.ours.green(), green, delta=5)
            self.ours.set('tempo_', 200)                    # goes on after a change of tempo, at the next hi-speed
            self.ours.frame(0, 0)
            self.assertEqual(self.ours.see()[2], 125)
            self.ours.set('steps', 600000, 600000)
            self.ours.frame(0, 0)
            self.assertAlmostEqual(self.ours.green(), green, delta=5)
            self.ours.set('steps', 800000, 800000), self.ours.set('tempo_', 150), self.ours.set('song_', 20 + n)
            self.start(game, SUD)                           # another song, the same green number
            self.assertEqual(self.ours.see()[2], 125)
            self.c.type(0, 0)
            self.ours.frame(0, 0)
            self.assertEqual(self.ours.see()[2], 40)        # A has the song's own height
            self.ours.set('song_', 10 + n)
            self.start(game, SUD)
            self.assertEqual(self.ours.see()[2], 100)
            self.assertEqual(self.kept('ac_follow'), 0)

    def test_type_b_with_lift(self):
        self.c.type(0, 1)
        self.start(SIRIUS, SUD | LIFT)
        self.turn(-20)
        sud, lift = self.ours.see()[2:]
        green = self.ours.green()
        self.ours.set('steps', 1600000, 1600000)
        self.ours.frame(0, 0)
        self.assertEqual(self.ours.see()[3], lift)
        self.ours.set('steps', 800000, 800000)
        self.ours.frame(0, 0)
        self.assertAlmostEqual(self.ours.see()[2], sud, delta=1)
        self.assertAlmostEqual(self.ours.green(), green, delta=5)

    def float_(self, kinds, game=SIRIUS, page=4):
        self.c.mode(0)
        self.ours.set('page', page, page)
        self.start(game, kinds)

    def tap(self, frames, up=3):
        for select, n in ((0, 2), (1, frames), (0, up)):
            self.ours.set('select_', select)
            for _ in range(n):
                self.ours.frame(1, 0)
        self.ours.frame(0, 0)

    def test_floating_hi_speed_keeps_the_green_number(self):
        for kinds in (SUD, SUD | HID, LIFT, LIFT | SUD):
            self.float_(kinds)
            green, speed = self.ours.green(), self.c.units(0)
            self.turn(-20)
            self.assertAlmostEqual(self.ours.green(), green, delta=1)
            self.assertNotEqual(self.c.units(0), speed)
            self.c.key(0, 1)                                # a hi-speed key: 0.25, until the next turn
            self.assertGreater(green - self.ours.green(), 3)
            self.turn(-1)
            self.assertAlmostEqual(self.ours.green(), green, delta=1)
            self.ours.set('tempo_', 300)
            self.ours.frame(0, 0)
            self.assertAlmostEqual(self.ours.green(), green / 2, delta=2)
            self.turn(1)
            self.assertAlmostEqual(self.ours.green(), green, delta=1)
            self.ours.set('tempo_', 150)

    def test_without_a_cover_the_turntable_sets_speed_and_green_number(self):
        self.float_(0)
        speed = self.c.units(0)
        self.turn(25)
        self.assertEqual(self.c.units(0) - speed, 25 * 4000)
        green = self.ours.green()
        self.twice()                                        # SUD+ comes, the green number stays
        self.assertEqual(self.ours.see()[:2], (SUD, 1))
        self.assertAlmostEqual(self.ours.green(), green, delta=1)

    def test_select_tapped_with_start_held_switches(self):
        for frames in range(1, 49):
            self.float_(SUD, page=0)
            self.tap(frames)
            self.assertEqual(self.c.floats(), int(frames <= 12), frames)
        self.float_(SUD, page=0)
        self.tap(5, up=2)                                   # a contact that bounces on the way out of the song
        self.assertEqual(self.c.floats(), 0)
        self.tap(5)
        self.assertEqual((self.c.floats(), (ctypes.c_uint32 * 2).in_dll(self.c, 'page')[0] & 4), (1, 4))
        self.tap(5)
        self.assertEqual((self.c.floats(), (ctypes.c_uint32 * 2).in_dll(self.c, 'page')[0] & 4), (0, 0))
        self.c.mode(1)
        self.start(LINCLE, SUD)
        self.tap(5)
        self.assertEqual(self.c.floats(), 0)

    def test_the_lock_holds_the_covers_and_gives_the_first_green_number_back(self):
        self.float_(SUD, page=4 | 16)
        before, green = self.ours.see(), self.ours.green()
        self.turn(-20)
        self.assertEqual(self.ours.see(), before)
        self.c.key(0, 4)
        self.twice()
        self.assertEqual(self.ours.see(), before)
        self.assertAlmostEqual(self.ours.green(), green, delta=1)

    def test_normal_mode_has_a_height_a_player_and_takes_remods_lift(self):
        self.ours.set('remod', 77, 0)
        self.float_(LIFT | SUD, page=0)
        self.assertEqual(self.ours.see()[3], 77)
        self.turn(-10)
        self.ours.set('song_', 99)
        self.start(SIRIUS, LIFT | SUD)
        self.assertEqual(self.ours.see()[2:], (50, 77))

    def test_each_song_has_its_heights(self):
        for song, turn in ((1, -30), (2, -70)):
            self.ours.set('song_', song)
            self.start(SIRIUS, SUD), self.turn(turn)
            self.start(SIRIUS, HID), self.turn(-turn)
            self.start(SIRIUS, SUD | HID), self.turn(turn // 2)
        for song, turn in ((1, 30), (2, 70), (3, 0)):
            self.ours.set('song_', song)
            for kinds, heights in ((SUD, (40 + turn,)), (HID, (40 + turn,)), (SUD | HID, (40 + turn // 2,) * 2)):
                self.start(SIRIUS, kinds)
                self.assertEqual(self.ours.see()[2:], heights)
        self.ours.set('players', 3)                         # two players, and DOUBLE, have their own
        self.ours.set('song_', 1)
        self.start(SIRIUS, SUD)
        self.assertEqual(self.ours.see()[2], 40)

    def kept(self, name):
        text = ctypes.create_string_buffer(4096)
        self.assertGreater(self.c.text(text), 0)
        return dict((k, int(v)) for k, v in (l.split() for l in text.value.decode().splitlines())).get(name.replace('_', '') + '1', 0)

    def test_what_is_kept_is_apart_from_normal_mode(self):
        before = 'settings 1\nfhsc1 123\nliftat1 77\nhidh1 55\n'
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


SAVE = r'''
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include "profile_format.h"
typedef uint32_t u32; typedef int32_t s32; typedef uint8_t u8;
#define LOOP_PAD()
#define PC_OPAQUE_BUDGET (512u*1024u)
#define malloc_ malloc
#define free_ free
#define ps_copy memcpy
typedef struct pc_domain {struct pc_domain *next;mp_section section;u8 *data;} pc_domain;
static pc_domain *pc_domains;
static void pc_zero(void *p,u32 n){memset(p,0,n);}
%s
%s
u32 rows(void){pc_domain *d=*pc_link(MP_SONGS);return d?(u32)d->section.count:0;}
u32 bytes(void){pc_domain *d=*pc_link(MP_SONGS);return d?(u32)d->section.bytes:0;}
u32 sorted(void){pc_domain *d=*pc_link(MP_SONGS);for(u32 i=1;i<d->section.count;i++)if(memcmp(d->data+(i-1)*26,d->data+i*26,8)>=0)return 0;return 1;}
'''


class SongHeights(unittest.TestCase):
    def test_the_save_keeps_them(self):
        source = (OFFDISC / 'save_compact.c').read_text()
        cut = lambda a, b: source[source.index(a):source.index(b)]
        text = SAVE % (cut('/* Where an optional section', 'static u8 *personal_find('), source[source.index("/* The heights of ACCURACY MODE's covers"):])
        with tempfile.TemporaryDirectory() as path:
            path = pathlib.Path(path)
            (path / 's.c').write_text(text)
            subprocess.run(['gcc', '-shared', '-fPIC', '-O1', '-Werror', '-I', str(OFFDISC), '-o', str(path / 's.so'), str(path / 's.c')], check=True)
            c = ctypes.CDLL(str(path / 's.so'))
        random_, kept = random.Random(5), {}
        songs = [bytes(random_.randrange(256) for _ in range(8)) for _ in range(300)]
        for _ in range(6000):
            song, n, height = random_.choice(songs), random_.randrange(15), random_.randint(16, 320)
            c.song_height_keep(song, n, height)
            kept[song, n] = height
        for song in songs:
            for n in range(15):
                self.assertEqual(c.song_height(song, n), kept.get((song, n), 0))
        self.assertEqual((c.song_height(bytes(8), 0), c.song_height(None, 0), c.song_height(songs[0], 15)), (0, 0, 0))
        self.assertEqual((c.rows(), c.bytes(), c.sorted()), (len({s for s, _ in kept}), 26 * len({s for s, _ in kept}), 1))


if __name__ == '__main__':
    unittest.main()
