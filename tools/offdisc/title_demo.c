/* The title screen's demo plays one of EMPRESS's own songs. SIRIUS as a PS2 game has the arcade's songs for it, one after the
 * other; and with none of EMPRESS's in the game its list would be empty, and it would play song -1: then added songs, picked
 * anew each time. They are bound like a folder's. Songs that are still to be won are left out: half of the arcade's list. */
#define DEMO_SONGS 16
#define DEMO_SONG (*(s32 *)0x2ad34c)    /* gp - 0x78a4: the one played */

static s32 demo_random(u16 *keys)
{
    s32 i, n = 0, row = wheel_random(sdb.n_new);
    for (i = 0; i < (s32)sdb.n_new && n < DEMO_SONGS; i++) {        /* it plays the HYPER charts, for SP or DP */
        row = (row + 1) % (s32)sdb.n_new;
        const u16 *chart = sdb.chart_index + (FIRST + row) * 10;
        if (chart[1] != NOSLOT && chart[6] != NOSLOT && !event_locked(row) && !(n && wheel_random(4))) keys[n++] = SONG_KEY + row;
        LOOP_PAD();
    }
    return n;
}

/* the arcade's, on from the one played last */
static s32 demo_arcade(u16 *keys)
{
    static s32 at;
    s32 i, n = sdb.demo_n, open = 0, last = DEMO_SONG >= 99 || DEMO_SONG < 0 ? sdb.slot_of[DEMO_SONG & 255] : NOSLOT;
    for (i = 0; i < n; i++) { if (last != NOSLOT && sdb.demo[i] == SONG_KEY + last) at = (i + 1) % n; LOOP_PAD(); }
    for (i = 0; i < n; i++) {
        u16 key = sdb.demo[(at + i) % n];
        if (!event_locked(key - SONG_KEY)) keys[open++] = key;
        LOOP_PAD();
    }
    return open;
}

/* opening: the title screen has just opened, and plays the first of them itself (0x1a2bc8) */
void title_demo(u8 *scene, u32 opening)
{
    s32 *songs = (s32 *)(scene + 0x3c), *count = (s32 *)(scene + 0x1cc), *next = (s32 *)(scene + 0x1d0), i, n;
    u16 keys[DEMO_SONGS];
    ((void (*)(u8 *))0x1a2c10)(scene);
    if ((*count && !sdb.demo_n) || !sdb.n_new || !ensure_saves()) return;
    n = demo_arcade(keys);
    if (!n) n = demo_random(keys);
    if (!n || !bind_keys(keys, n)) return;
    for (i = 0; i < n; i++) { songs[i] = (signed char)key_alias(keys[i]); LOOP_PAD(); }
    *count = n;
    if (sdb.demo_n && opening) *next = n > 1;
}

/* OPTIONS' test play for the timing (scene 0x25) is EMPRESS's song 28 on BEGINNER. A disc has none of EMPRESS's songs, and the game
 * waits for one that is not there for good: then it is an added one. */
#ifndef TITLE_DEMO_TEST
#define test_play_song(id) ((void (*)(s32))0x205e10)(id)
#define test_play_diff(diff) ((void (*)(s32))0x205df0)(diff)
#define test_song_chart (*(const u16 *)(0x278b70 + TEST_SONG * 0x134 + 0xe0))
#define game_file_lba(file) (((const u32 *)0x78aee4)[((file) >= 56) + ((file) >= 0x39e)] + ((const u32 *)0x23c2f0)[(file) * 3])
#endif
#define TEST_SONG 28
#define TEST_BEGINNER 3
extern s32 vd_there(u32 lba);
static s32 test_difficulty;

static s32 test_song_added(void)
{
    static const u8 want[2] = { TEST_BEGINNER, 0 };                 /* or NORMAL, should there be no BEGINNER chart */
    for (s32 k = 0; k < 2; k++)
        for (s32 row = 0; row < (s32)sdb.n_new; row++) {
            u16 key = SONG_KEY + row;
            LOOP_PAD();
            if (sdb.chart_index[(FIRST + row) * 10 + want[k]] == NOSLOT || event_locked(row)) continue;
            if (!bind_keys(&key, 1)) break;
            test_difficulty = want[k];
            return (signed char)key_alias(key);
        }
    return TEST_SONG;
}
/* the scene asks for its song first, then for the difficulty */
void test_song(void)
{
    test_difficulty = TEST_BEGINNER;
    test_play_song(vd_there(game_file_lba(test_song_chart)) || !sdb.n_new || !ensure_saves() ? TEST_SONG : test_song_added());
}
void test_diff(void) { test_play_diff(test_difficulty); }
