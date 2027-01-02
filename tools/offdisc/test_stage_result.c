/* stage_result.c on the PC: how the score counts, and which word a stage gets */
#include <assert.h>
#include <string.h>
typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned int u32;
typedef int s32;
#include "songdb.h"
#include "looks.h"
static struct { u32 menu_look; } skin = { GAME_LINCLE };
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
#include "stage_result.c"

int main(void)
{
    s32 shown[2], p, f, last, before, total = 187650;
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
