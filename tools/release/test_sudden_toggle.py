"""SUD+ put away and back: the arcade's rule for LIFT and floating hi-speed (lift.c, toggle_after)."""
import ctypes, pathlib, subprocess, tempfile, unittest

OFFDISC = pathlib.Path(__file__).parents[1] / 'offdisc'
STUB = r'''
#include <stdint.h>
#include <string.h>
typedef uint32_t u32; typedef int32_t s32; typedef uint8_t u8;
#define LOOP_PAD()
#define REMOD_FLOATS(s) floating
#define REMOD_LIFTS(s) lifting
#define REMOD_GREEN(s) green[s]
#define REMOD_SEEN(s) seen[s]
#define REMOD_SPEED(s) speed[s]
#define LIFT_REMOD(s) raised[s]
#define FH_COVER(s) cover_[s]
#define FH_VISIBLE(s) shown_[s]
#define fh_sudden(s) 1
#define fh_profile(s) (s)
#define remod_seen(s) (shown_[s]<<31|(u32)raised[s]<<16|(u32)cover_[s])
#define remod_green(s) (green[s]=from(speed[s],s))
#define remod_speed(s) (speed[s]=from(green[s],s))
u32 floating,lifting,bpm=150,green[2],seen[2],speed[2]; s32 raised[2],cover_[2]; u8 shown_[2];
static struct {struct {u32 lift_span[4];} options;} menu_control={{{321,321,321,321}}};
static struct {u32 live,mask;} fhs={1,1};
static void fh_store(u32 *p,u32 v){*p=v;}
static u32 from(u32 v,u32 s){return (u32)((320-raised[s]-(shown_[s]?cover_[s]:0))*1e7/bpm/v+.5);}
'''
DRIVE = r'''
void start(u32 f,u32 l,u32 g){floating=f;lifting=l;bpm=150;raised[0]=l?60:0;cover_[0]=100;shown_[0]=1;green[0]=g;remod_speed(0);}
void twice(void){toggle_before();shown_[0]^=1;toggle_after();}
void next_song(s32 lift){raised[0]=lift;toggle_forget();}
void move(s32 d){toggle_before();raised[0]+=d;if(floating)remod_green(0);toggle_after();}
'''


class SuddenToggle(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        text = (OFFDISC / 'lift.c').read_text()
        rule = text[text.index('#define LIFT_SPAN_NONE'):text.index('/* The way in: what')] + text[text.index('#define LIFT_ROOM'):text.index('extern unsigned long long lift_hidden_body')]
        cls.dir = tempfile.TemporaryDirectory()
        path = pathlib.Path(cls.dir.name)
        (path / 't.c').write_text(STUB + rule + DRIVE)
        subprocess.run(['gcc', '-shared', '-fPIC', '-O1', '-o', str(path / 't.so'), str(path / 't.c')], check=True)
        cls.c = ctypes.CDLL(str(path / 't.so'))

    @classmethod
    def tearDownClass(cls):
        cls.dir.cleanup()

    def value(self, name, kind=ctypes.c_uint32):
        return (kind * 2).in_dll(self.c, name)[0]

    def test_cover_follows_lift_and_green_number_returns(self):
        for floats in (0, 1):
            self.c.start(floats, 1, 300)
            speed, green = self.value('speed'), self.value('green')
            for step, cover in ((35, 65), (-50, 115)):
                self.c.twice()
                self.c.move(step)
                self.assertEqual(self.value('speed'), speed)
                self.c.twice()
                self.assertEqual(self.value('cover_', ctypes.c_int32), cover)
                self.assertEqual((self.value('speed'), self.value('green')), (speed, green))

    def test_no_room_keeps_the_cover(self):
        self.c.start(0, 1, 300)
        self.c.twice()
        self.c.move(110)
        self.c.twice()
        self.assertEqual(self.value('cover_', ctypes.c_int32), 100)

    def test_the_next_song_has_the_height_it_was_put_away_at(self):
        for forget, cover in ((False, 160), (True, 100)):
            self.c.start(0, 1, 300)
            self.c.twice()
            self.c.next_song(0) if forget else self.c.move(-60)
            self.c.twice()
            self.assertEqual(self.value('cover_', ctypes.c_int32), cover)

    def test_the_two_covers_leave_room_for_the_notes(self):
        self.c.start(0, 1, 300)
        (ctypes.c_int32 * 2).in_dll(self.c, 'cover_')[0] = 260
        self.c.twice()
        self.c.move(-60)
        self.c.twice()
        self.assertEqual(self.value('cover_', ctypes.c_int32), 304)

    def test_tempo_change_is_fitted_when_put_away_with_lift_and_when_back_without(self):
        for lifts in (0, 1):
            self.c.start(1, lifts, 300)
            speed = self.value('speed')
            ctypes.c_uint32.in_dll(self.c, 'bpm').value = 300
            self.c.twice()
            self.assertAlmostEqual(self.value('speed'), speed / 2 if lifts else speed, delta=1)
            self.c.twice()
            self.assertAlmostEqual(self.value('speed'), speed / 2, delta=1)
            self.assertAlmostEqual(self.value('green'), 300, delta=2)


if __name__ == '__main__':
    unittest.main()
