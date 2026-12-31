/* OPTIONS' test play without EMPRESS's songs (title_demo.c). */
#include <assert.h>
#include <stdio.h>
#define TITLE_DEMO_TEST
#define LOOP_PAD() ((void)0)
#define FIRST 104
#define NOSLOT 0xffffu
#define SONG_KEY 0x4000
typedef int s32;typedef unsigned u32;typedef unsigned short u16;typedef unsigned char u8;
static struct { u32 n_new, demo_n; u16 *chart_index, *demo; u16 slot_of[256]; } sdb;
static s32 there, saves = 1, locked = -1, song, diff, bound;
static s32 wheel_random(s32 n) { return n ? 0 : 0; }
static s32 event_locked(s32 row) { return row == locked; }
static int ensure_saves(void) { return saves; }
static s32 bind_keys(const u16 *key, s32 n) { (void)n; bound = *key; return 1; }
static s32 key_alias(u16 key) { return 200 + key - SONG_KEY; }
s32 vd_there(u32 lba) { assert(lba == 5); return there; }
#define test_song_chart 0
#define game_file_lba(file) ((file) + 5u)
#define test_play_song(id) (song = (id))
#define test_play_diff(d) (diff = (d))
#include "title_demo.c"
static void play(void) { song = diff = bound = -99; test_song(); test_diff(); }
int main(void)
{
    static u16 chart[(FIRST + 3) * 10];
    for (u32 i = 0; i < sizeof chart / sizeof *chart; i++) chart[i] = NOSLOT;
    for (s32 row = 0; row < 3; row++) chart[(FIRST + row) * 10] = 1;
    sdb.chart_index = chart; sdb.n_new = 3;
    there = 1; play(); assert(song == 28 && diff == 3 && bound == -99);           /* a folder has it still */
    there = 0; play(); assert(song == (signed char)200 && diff == 0);             /* no BEGINNER chart: NORMAL */
    chart[(FIRST + 1) * 10 + 3] = chart[(FIRST + 2) * 10 + 3] = 7;
    play(); assert(song == (signed char)201 && diff == 3);
    locked = 1; play(); assert(song == (signed char)202 && bound == SONG_KEY + 2);
    saves = 0; play(); assert(song == 28 && diff == 3);
    puts("test play: ok");
    return 0;
}
