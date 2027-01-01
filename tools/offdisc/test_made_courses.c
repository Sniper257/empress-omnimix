/* courses.c: the player's own courses, from the editor to the profile's bytes and back into EXPERT. 32-bit host build. */
#include <stdio.h>
#include <string.h>
#include <sys/mman.h>
typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned int u32;
typedef int s32;
#include "songdb.h"
#define I32(p) (*(s32 *)(p))
#define LOOP_PAD() ((void)0)
#define SONGS 40
#define ED_ENTRIES 0x110
#define ED_ENTRY 0x34

static sdb_t sdb;
static skin_t skin;
static struct courses courses;
static u8 editor[0x268], object[0x13c], results[2][COURSE_BYTES(1)];
#define ED_STATE editor
static u32 locked = NOSLOT, aliases[SONGS], chosen = 11;
static s32 event_locked(s32 k) { return (u32)k == locked; }
static s32 course_fit(s32 k) { return k != 3; }
static s32 first_song(void) { return SONG_KEY + (locked == 0); }
static s32 ensure_saves(void) { return 1; }
#define animation_draw(...) ((void)0)
static void window_reset(void) {}
static s32 bind_keys(u16 *keys, s32 n)                          /* other ids each time, as when the screens take turns */
{
    static u32 from;
    s32 i;
    from ^= 64;
    for (i = 0; i < SONGS; i++) aliases[i] = 104 + from + i;
    return n == COURSE_EXPERT + COURSE_MADE;
}
static s32 key_alias(s32 key) { return aliases[key - SONG_KEY]; }
static s32 alias_key(s32 id)
{
    s32 i;
    for (i = 0; i < SONGS; i++) if (aliases[i] == (u32)(id & 255)) return SONG_KEY + i;
    return -1;
}
#include "courses.c"

static u8 *game_object(void) { return object; }
static void game_new(u8 *to)
{
    s32 m, i;
    memset(to, 0, sizeof object);
    for (m = 0; m < 6; m++) {
        sprintf((char *)to + 4 + m * 52, "USER %d  ", m + 1);
        for (i = 0; i < 5; i++) to[4 + m * 52 + 16 + i * 8] = to[4 + m * 52 + 17 + i * 8] = 1;
    }
}
static s32 game_side(void) { return 0; }
static s32 game_chosen(void) { return chosen; }
static void game_choose(s32 n) { chosen = n; }
static void game_nothing(void) {}
static void *game_fill(void *to, s32 v, u32 n) { return memset(to, v, n); }
static void put(u32 at, void *f) { *(u8 *)at = 0xe9; *(s32 *)(at + 1) = (s32)((u32)f - at - 5); }

#define CHECK(x) do { if (!(x)) { printf("line %d: %s\n", __LINE__, #x); return 1; } } while (0)
static const u8 *entry(s32 m, s32 i) { return object + 4 + m * 52 + 12 + i * 8; }
int main(void)
{
    u16 number[SONGS];
    u8 kept[COURSE_BYTES(3)];
    s32 i;
    if (mmap((void *)0x100000, 0x200000, PROT_READ | PROT_WRITE | PROT_EXEC, MAP_PRIVATE | MAP_ANONYMOUS | MAP_FIXED, -1, 0) != (void *)0x100000) return 1;
    put(0x168670, game_object); put(0x1e4720, game_new); put(0x1d9de0, game_side); put(0x1763a0, game_chosen); put(0x1763b0, game_choose);
    put(0x14a2f0, game_nothing); put(0x12af00, game_fill); put(0x196fd0, game_nothing); put(0x1694e0, game_nothing);
    CHECK(sizeof(struct made_course) == 23 && 6 * sizeof(struct made_course) <= COURSE_CELLS(3) * COURSE_CELL);
    sdb.n_new = SONGS; sdb.courses = &courses;
    for (i = 0; i < SONGS; i++) number[i] = i ? 16000 + i : 33060;
    for (i = 0; i < COURSE_DAN + COURSE_EXPERT; i++) courses.song[i] = SONG_KEY;
    for (i = 0; i < 6; i++) courses.made_row[i] = 500 + i;
    courses.number = number; courses.results[0] = results[0]; courses.results[1] = results[1];

    course_open(1, 0, 0);                                       /* a new profile: the first song, HYPER */
    CHECK(chosen == 11 && !memcmp(object + 4 + 52, "USER 2  ", 9));
    for (i = 0; i < 5; i++) CHECK((I32(entry(1, i)) & 255) == key_alias(SONG_KEY) && entry(1, i)[4] == 1 && entry(1, i)[5] == 1);

    I32(editor + EDIT_COURSE) = 11; memcpy(editor + EDIT_NAME, "MIX\0\0\0\0", 8);
    for (i = 0; i < 5; i++) {
        u8 *e = editor + ED_ENTRIES + i * ED_ENTRY;
        I32(e) = (signed char)key_alias(SONG_KEY + i * 9); I32(e + 8) = i % 3; I32(e + 0x14) = 2 - i % 3;
    }
    course_edited();
    memcpy(kept, courses.made, sizeof kept);
    course_open(1, 0, 0);
    CHECK(!memcmp(object + 4 + 52, "MIX     ", 9) && !memcmp(object + 4, "USER 1  ", 9) && EXPERT_ROWS[11 * 4] == 501);
    for (i = 0; i < 5; i++) CHECK((I32(entry(1, i)) & 255) == key_alias(SONG_KEY + i * 9) && entry(1, i)[4] == i % 3 && entry(1, i)[5] == 2 - i % 3);

    locked = 9; course_open(1, 0, 0);                           /* one of its songs is not there: no row, and its bytes stay */
    CHECK(chosen == 12 && EXPERT_ROWS[11 * 4] == EXPERT_NO_ROW && !memcmp(kept, courses.made, sizeof kept));
    {
        s32 state[0x100] = { 0 };
        state[0x38 / 4] = 11; state[0x3c / 4] = 10; course_moved(1, (u8 *)state);
        CHECK(state[0x38 / 4] == 12 && state[0xf4 / 4] == 0x45);
    }
    locked = NOSLOT; course_open(1, 0, 0);
    CHECK(EXPERT_ROWS[11 * 4] == 501);

    course_results(); course_open(1, 0, 0);                     /* another profile */
    CHECK(!memcmp(object + 4 + 52, "USER 2  ", 9));
    courses.number = 0; courses.own = 1; course_edited();       /* EMPRESS's songs: the game's own way */
    CHECK(course_there(1, 11));
    return 0;
}
