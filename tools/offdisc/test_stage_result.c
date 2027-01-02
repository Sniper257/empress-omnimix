/* stage_result.c on the PC: how the score counts, and which word a stage gets */
#include <assert.h>
#include <string.h>
typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned int u32;
typedef int s32;
#include "songdb.h"
#include "looks.h"
static struct { u32 menu_look, home_game; } skin = { GAME_LINCLE };
#define I32(p) (*(s32 *)(p))
#define RESULT_TEST
static u8 memory[0x100];
#define RESULT_STATE memory
static s32 results[2], chosen;
#define ev_result(p) (results + (p))
#define event_combo(r) (*(r))
#define qpro_style() chosen
#define LEFT(p) I32(memory + 0xc + 4 * (p))
#define STEP(p) I32(memory + 0x54 + 4 * (p))
/* the game's: a step, or the rest */
static void result_count(u8 *scene, s32 player) { s32 by = STEP(player) < LEFT(player) ? STEP(player) : LEFT(player); assert(!LEFT(player) || by >= 0); LEFT(player) -= by; I32(scene + 4 * player) += by; }
#define result_part(a, clip, c, d, e, f, g) (clip)
#define rotation_on() (skin.home_game != 0)
#define ev_standard() standard
#define party_on() party
enum { EV_RED, EV_OPENING = 5, EV_MORE, EV_LAST = 20, EV_BONUS = 22, EV_PREVIEW };
#define kingdom_bosses() bosses
static sdb_t sdb;
static struct event event;
static s32 standard = 1, party, EV_STAGE, EV_KIND, bosses, native = 5;
static u32 table[40][2], entries[GALLERY_FIRST + 1][4];
#define BEHIND_TABLE table[0]
#undef SKIN_ENTRIES
#define SKIN_ENTRIES 0
#define skin_word(at) (entries[0] + (at) / 4)
#define result_native(scene) native
#define LOOP_PAD()
static s32 plate_y(u32 side) { return skin.menu_look == GAME_SIRIUS ? 321 : skin.menu_look == GAME_LINCLE || !side ? 298 : 344; }
static u32 loaded[2][0x8a];
#define LOADED 2
#define LOADED_AT(n) loaded[n]
#include "stage_result.c"

/* the arcade's picture behind the stage that reached one more, and everything as it was behind the next */
static void behind(void)
{
    u32 *entry = entries[GALLERY_FIRST], game, stage, kind;
    sdb.event = &event;
    event.behind[0][0] = 100; event.behind[0][1] = 10; event.behind[1][0] = 200;
    table[BEHIND][0] = 15; table[BEHIND][1] = 15 << 16;
    for (game = 0; game < 2; game++) for (stage = 0; stage < 5; stage++) for (kind = 0; kind < 11; kind += 5) {
        s32 ours = game && stage == 3 && kind == 10;
        skin.home_game = game; EV_STAGE = stage; EV_KIND = kind; event.next = EV_BONUS; event.folder = ours ? EV_MORE : -1;
        assert(result_picture(0) == (ours ? BEHIND : 5) && table[BEHIND][0] == (ours ? GALLERY_FIRST : 15) && table[BEHIND][1] == table[BEHIND][0] << 16);
    }
    EV_STAGE = 3; EV_KIND = 10;
    assert(result_picture(0) == BEHIND && entry[1] == 100 && entry[2] == 10);
    standard = 0; assert(result_picture(0) == 5); standard = 1;
    party = 1; assert(result_picture(0) == 5); party = 0;
    event.next = EV_PREVIEW; assert(result_picture(0) == 5);
    event.next = EV_LAST; assert(result_picture(0) == 5 && table[BEHIND][0] == 15);         /* its picture is not there */
    event.behind[1][1] = 20; assert(result_picture(0) == BEHIND && entry[1] == 200 && entry[2] == 20);
    event.next = -1; native = -1; assert(result_picture(0) == -1 && table[BEHIND][0] == 15);
    /* the third stage: the first event was reached, or the bosses; not for a style's folder, an ordinary EXTRA STAGE or none */
    event.behind[2][0] = 300; event.behind[2][1] = 30; event.behind[3][0] = 400; event.behind[3][1] = 40;
    EV_STAGE = 2; EV_KIND = 1; event.next = EV_BONUS; event.folder = EV_OPENING; assert(result_picture(0) == BEHIND && entry[1] == 300);
    EV_KIND = 0; assert(result_picture(0) == -1);
    EV_KIND = 3; event.folder = EV_RED; assert(result_picture(0) == -1);
    EV_KIND = 1; event.folder = -1; assert(result_picture(0) == -1);
    bosses = 1; assert(result_picture(0) == BEHIND && entry[1] == 400);
    EV_STAGE = 3; EV_KIND = 0; assert(result_picture(0) == -1 && table[BEHIND][0] == 15); bosses = 0;
}

/* the plates of FAST and SLOW beside the words of an event's picture, and where else they stand */
static void plates(u32 look, s32 which, const s32 *want)
{
    static struct { u16 none, sheets, animations, sprites; u32 sprites_at, animations_at; u16 size[3][4]; struct plate_part *of[2]; } data;
    static struct plate_part parts[2][6];
    static short places[5][3][4];
    u32 middle = look == GAME_SIRIUS ? 0 : 11, n, k, side;
    skin.menu_look = look; behind_shown = which;
    memset(parts, 0, sizeof parts);
    data.animations = 2; data.sprites_at = (u32)data.size - (u32)&data; data.animations_at = (u32)data.of - (u32)&data;
    data.size[0][2] = look == GAME_SIRIUS ? 130 : 112; data.size[0][3] = data.size[1][3] = 23; data.size[1][2] = 157;
    for (n = 0; n < 5; n++) {                           /* FAST and SLOW of both sides, a judgement's own plate */
        struct plate_part *p = parts[0] + n;
        side = n / 2 % 2;
        p->what = n == 4; p->middle[1] = middle; p->place = places[n];
        for (k = 0; k < 2; k++) { places[n][k][0] = k; places[n][k][1] = side ? k ? 325 : 506 : k ? 186 : 4; places[n][k][2] = plate_y(side) + n % 2 * 23 + middle; }
        places[n][2][0] = -1;
    }
    parts[0][5].kind = 0xffff;
    memcpy(parts[1], parts[0], sizeof parts[0]);        /* another animation has the same places */
    for (k = 0; k < 2; k++) data.of[k] = parts[k];
    loaded[0][0x84] = 452; loaded[1][0x84] = 2; loaded[1][0] = (u32)&data;
    stage_word(0, RESULT_CLEAR, 0, 0, 0, 0, 0);
    for (n = 0; n < 5; n++) for (k = 0; k < 2; k++) {
        s32 rows = n < 4 ? want[n] : 0;
        side = n / 2 % 2;
        assert(places[n][k][2] == plate_y(side) + (s32)(n % 2) * 23 + (s32)middle + rows * 23);
        if (n < 4) assert(plate_rows(side, n % 2) == rows);     /* the numbers go with them */
    }
    behind_shown = -1;
}
static void clear_of_the_words(void)
{
    static const s32 none[4], sirius[4] = { -1, 1, -1, 1 }, resort[4] = { 0, 0, -2, -2 }, lincle[4] = { 1, 2, 1, 2 };
    u32 look;
    for (look = GAME_SIRIUS; look <= GAME_LINCLE; look++) plates(look, -1, none);
    plates(GAME_SIRIUS, BEHIND_MORE, sirius); plates(GAME_SIRIUS, BEHIND_MORE_OTHER, sirius); plates(GAME_SIRIUS, BEHIND_EXTRA, sirius);
    plates(GAME_RESORT, BEHIND_MORE, resort); plates(GAME_RESORT, BEHIND_EXTRA, resort);
    plates(GAME_LINCLE, BEHIND_MORE, lincle); plates(GAME_LINCLE, BEHIND_EXTRA, lincle);
    plates(GAME_LINCLE, BEHIND_MORE_OTHER, none); plates(GAME_LINCLE, BEHIND_BOSSES, none);
    skin.menu_look = GAME_LINCLE;
}

int main(void)
{
    s32 shown[2], p, f, last, before, total = 187650;
    behind();
    assert(behind_shown == -1);                         /* the next result has them where they were */
    clear_of_the_words();
    for (s32 again = 0; again < 2; again++) {
        memset(shown, 0, sizeof shown);
        LEFT(0) = total; LEFT(1) = 999;
        for (f = 1, last = total, before = 0; f <= RESULT_COUNTS; f++) {
            for (p = 0; p < 2; p++) stage_count((u8 *)shown, p);
            assert(shown[0] - before <= last + 400 && (f < RESULT_COUNTS) == (LEFT(0) > 0));        /* slower and slower, over with the last frame */
            last = shown[0] - before; before = shown[0];
            if (f == RESULT_COUNTS / 2) assert(shown[0] > total * 70 / 100 && shown[0] < total * 71 / 100);
        }
        assert(shown[0] == total && shown[1] == 999);
    }
    skin.menu_look = GAME_RESORT; LEFT(0) = 100; STEP(0) = 7; stage_count((u8 *)shown, 0); assert(LEFT(0) == 93);
    assert(stage_word(0, RESULT_CLEAR, 0, 0, 0, 0, 0) == RESULT_CLEAR);
    results[1] = 1; chosen = 0; assert(stage_word(0, RESULT_CLEAR, 0, 0, 0, 0, 0) == RESULT_CLEAR);
    chosen = 1; assert(stage_word(0, RESULT_CLEAR, 0, 0, 0, 0, 0) == RESULT_COMBO && stage_word(0, 0x2000b, 0, 0, 0, 0, 0) == 0x2000b);
    chosen = 4; assert(stage_word(0, RESULT_CLEAR, 0, 0, 0, 0, 0) == RESULT_COMBO);
    skin.menu_look = GAME_SIRIUS; assert(stage_word(0, RESULT_CLEAR, 0, 0, 0, 0, 0) == RESULT_CLEAR);
    return 0;
}
