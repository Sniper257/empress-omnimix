/* Host test of event.c's screens: PARALLEL ROTATION's gate, its list behind it and the screen's clearing, which the game stops on
 * its way to EMPRESS PLACE. What it calls of the game stands at the game's addresses. */
#define EVENT_SCREENS
#define I32(at) (*(s32 *)(unsigned long)(at))
#define MS_STATE I32(0x2ad328)
static const unsigned char MIXED_DIFFS[] = { 0, 1, 2, 4 };
#define song_catalog_row(song) (song)
#define main rules
#include "test_event.c"
#undef main
#define PAGE(at) (void *)(unsigned long)((at) & ~0xfffu)
static u8 scene[0x1000], state[0x1000], wheel[0x1000], folders[0x1000];
static s32 kept, answer, opened, loads, rows[2], way;
static const void *stepup_with_road(const void *list) { return list; }
static const void *qpro_beside(const void *list) { return list; }
void rotation_go(u32 n) { way = n; }
static s32 answered(u8 *shown) { (void)shown; return answer; }
static void keep(s32 on) { kept = on; }
static s32 back_standard(void) { return 1; }
static s32 back(void) { return 2; }
static void load(u8 *s, const void *list, s32 option) { (void)s; (void)list; (void)option; loads++; }
static void wheel_to(u8 *w, s32 to, s32 turned) { assert(w == wheel && to > 0 && to < I32(scene + 0xd8)); rows[turned > 0]++; }
static void bar(s32 to, s32 of) { assert(to < of); }
/* the folder's own row, then its songs by title: the third, the first, the second, with the secret one before the last */
static const u8 order[] = { 2, 0, 1 }, secret[] = { 2, 0, 3, 1 };
static s32 with_secret;
static s32 row_song(s32 row) { return !row ? 125 : FIRST + 12 + (with_secret ? secret : order)[row - 1]; }
void event_open(u8 *s) { opened++; I32(s + 0xd8) = 4 + with_secret; I32(MS_STATE + 8) = 0; I32(MS_STATE + 0x3c) = 7; }

static void stand_in(u32 at, void *function)
{
    mmap(PAGE(at), 0x2000, 7, MAP_PRIVATE | MAP_ANONYMOUS | MAP_FIXED_NOREPLACE, -1, 0);
    *(u8 *)(unsigned long)at = 0xe9;
    I32(at + 1) = (s32)((u32)(unsigned long)function - (at + 5));
}
/* a frame of song select: before its update, the update's own part, after it */
static void update(s32 turned)
{
    event_step(scene);
    I32(MS_STATE + 8) = (I32(MS_STATE + 8) + turned + I32(scene + 0xd8)) % (I32(scene + 0xd8) ? I32(scene + 0xd8) : 1);
    if (I32(MS_STATE + 0x3c) == 7) I32(MS_STATE + 0x3c) = 3;
    event_turn(scene);
    I32(MS_STATE + 0x28) = I32(scene + 0xd8) ? row_song(I32(MS_STATE + 8)) : -1;
    assert(I32(scene + 0xd8) < 2 || I32(MS_STATE + 8));
}
static s32 turned(s32 by) { way = 0; update(by); update(0); return way; }
/* the list comes in: closed, or open with the cursor on a row */
static void begin(s32 open, s32 row)
{
    memset(state, 0, sizeof state); memset(scene, 0, sizeof scene);
    MS_STATE = (s32)(unsigned long)state; I32(0x2ad32c) = (s32)(unsigned long)wheel; I32(0x2ad330) = (s32)(unsigned long)folders;
    I32(scene + 0x6b8) = 2; I32(scene + 0xd8) = open ? 4 + with_secret : 0; I32(MS_STATE + 8) = row;
    opened = 0;
}
static void through(void)
{
    event_inside = 0; I32(scene + 0x2c) = 3;
    event_select(scene, 0, 0); assert(event_asks == 0x2a && !event_inside);
    for (answer = 0; answer < GATE_FRAMES; answer++) { assert(!event_gate(0, scene) && !event_inside); if (answer >= 50) event_screen(1); }
    assert(!event_gate(0, scene) && event_inside && I32(scene + 0x90) == FLOW_LIST && I32(scene + 0x2c) == 5 && I32(scene + 0x30) == 5);
    loads = 0; event_select(scene, 0, 0);
    assert(loads == 1 && !kept && event_inside && event_asks == ~0u);           /* the screen is cleared all the time */
}
int rotation(void)
{
    s32 open, row, i;
    stand_in(0x130ec0, answered); stand_in(0x1365c0, keep); stand_in(0x155b80, load); stand_in(0x1300d0, back_standard); stand_in(0x130450, back); stand_in(0x1dee50, wheel_to); stand_in(0x194970, bar);
    assert(mmap((void *)0x25d000, 0x1000, 3, MAP_PRIVATE | MAP_ANONYMOUS | MAP_FIXED, -1, 0) == (void *)0x25d000);
    assert(mmap((void *)0x23c000, 0x1000, 3, MAP_PRIVATE | MAP_ANONYMOUS | MAP_FIXED, -1, 0) == (void *)0x23c000);
    sdb.event = &event; skin.home_game = GAME_SIRIUS; event.rotation = 1; event.folder = EV_GOLD; EV_STAGE = 3; standard = 1;
    for (i = 0; i < EVENT_SONGS; i++) event.song[i] = SONG_KEY + i;
    for (with_secret = 0; with_secret < 2; with_secret++) for (open = 0; open < 2; open++) for (row = 0; row < (open ? 4 + with_secret : 1); row++) {
        through(); begin(open, row);
        if (!open) { update(0); assert(!opened); I32(MS_STATE + 0x3c) = 1; }     /* it opens by itself */
        way = 0; update(0); update(0);
        assert(I32(wheel + 0xdf8) >= 640 && I32(folders + 0x74) >= 640);       /* no list is seen, nor its frame */
        assert(opened == !open && way == 1 + with_secret && I32(MS_STATE + 8) == (row ? row : 1));
        if (open) { I32(MS_STATE + 0x624) = 5; I32(MS_STATE + 0x3c) = 3; update(0); }
        assert(I32(MS_STATE + 0x624) == -2 && I32(scene + 0x6b8) == 1);         /* the song's title and NOTE INFORMATION come now */
        for (i = 0; i < 3; i++) { I32(MS_STATE + 0x38) = i; assert(!event_back()); }       /* and stays open */
        I32(MS_STATE + 0x624) = 5; update(0); assert(I32(MS_STATE + 0x624) == 5);        /* once */
        while (I32(MS_STATE + 8) != 1) turned(-1);
        if (!with_secret) {
            for (i = 0; i < 6; i++) { assert(turned(1) == 3); assert(I32(MS_STATE + 8) == (i + 1) % 3 + 1); }     /* round and round, over the folder's own row */
            for (i = 0; i < 6; i++) { assert(turned(-1) == 4); assert(I32(MS_STATE + 8) == 3 - i % 3); }
        } else {
            assert(turned(1) == 3 && turned(1) == 5 && turned(1) == 6 && turned(1) == 3);       /* up to the secret song and down */
            assert(turned(-1) == 4 && turned(-1) == 5 && turned(-1) == 6 && turned(-1) == 4);
        }
    }
    chosen = 0; event.frame[EV_GOLD][0][1] = event.frame[5][0][1] = 1;
    assert(event_frame_of() == EV_GOLD);                                                        /* behind the gate the style's frame, */
    event_inside = 0; assert(event_frame_of() == -1);                                           /* for a song of the ordinary song select the player's */
    EV_STAGE = 4; event.folder = EV_MORE;
    event.next = EV_LAST; assert(event_frame_of() == 5);                                        /* the black one where the event goes on, not the first event */
    event.next = EV_BONUS; assert(event_frame_of() == -1);
    EV_STAGE = 3;
    event.folder = EV_OPENING; event_select(scene, 0, 0); assert(!event_inside);                /* not where there is no such folder */
    for (i = 0; i < 3; i++) { I32(MS_STATE + 0x38) = i; assert(event_back() == (i == 1 ? 1 : 2)); }
    event.rotation = 0; answer = 60; assert(event_gate(0, scene) == 60);                        /* EMPRESS PLACE as it was */
    event_screen(1); assert(kept); event_screen(0); assert(!kept);
    return 0;
}
int main(void) { rules(); return rotation(); }
