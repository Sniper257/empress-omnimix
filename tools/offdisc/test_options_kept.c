#include <assert.h>
#include <string.h>
typedef unsigned u32; typedef int s32; typedef unsigned char u8;
#define OPTIONS_KEPT_TEST
#define LOOP_PAD()
static u32 game[112], *options_of_player = game, calls;
static void flow_kind(u8 *save, s32 kind) { assert(save == (u8 *)8 && kind == 2); calls++; }
static u8 *flow_styles(void) { return (u8 *)12; }
static void flow_end(u8 *flow) { assert(flow == (u8 *)4); calls += 0x100; }
enum { RM_RRAN = 8, RM_EXHARD = 16, RM_ASSIST = 32 };
static struct { u32 home_game, remod; } skin = { 1, 0 };
#define RM_ACTIVE(bit) ((skin.remod & (bit)) != 0)
#include "options_kept.c"
static void accuracy(void)
{
    static u32 o[28];
    u8 *second = (u8 *)(o + 14) + KEPT_REMOD, *ours = (u8 *)(o + 14) + KEPT_OURS;
    const u32 all = RM_RRAN | RM_EXHARD | RM_ASSIST;
    o[14 + KEPT_RANDOM] = 5; o[14 + KEPT_HARD] = 1; *second = 0xfe;             /* R-RANDOM, EX-HARD as ReMOD has it, and all that its page sets */
    skin.remod = all; options_block(o); assert(o[14 + KEPT_RANDOM] == 5 && *second == 0xfe);
    skin.remod = 0; assert(options_block(o) == o && o[14 + KEPT_RANDOM] == 1 && o[14 + KEPT_HARD] == 1 && *second == 0xfe && *ours == 1);
    skin.remod = all; options_block(o); assert(o[14 + KEPT_RANDOM] == 5 && *second == 0xfe && !*ours);      /* and back */
    skin.remod = 0; options_block(o); o[14 + KEPT_RANDOM] = 3; o[14 + KEPT_HARD] = 0; options_block(o); assert(*second == 0xfc && !*ours);      /* others were chosen */
    o[14 + KEPT_RANDOM] = 1; skin.remod = all; options_block(o); assert(o[14 + KEPT_RANDOM] == 1);
    o[KEPT_EASY] = 2; o[KEPT_HARD] = 3; skin.remod = RM_EXHARD; options_block(o);               /* LINCLE PS2 keeps EX-HARD */
    assert(o[KEPT_EASY] == 1 && o[KEPT_HARD] == 3 && ((u8 *)o)[KEPT_REMOD] == 1);
    skin.home_game = 0; o[KEPT_RANDOM] = 5; skin.remod = 0; options_block(o); assert(o[KEPT_RANDOM] == 5);
}
int main(void)
{
    for (u32 i = 0; i < 112; i++) game[i] = i * 7;
    options_back((u8 *)4); assert(game[111] == 777);                /* nothing was kept: nothing changes */
    options_keep((u8 *)8, 2); memset(game, 0, sizeof game); options_back((u8 *)4);
    for (u32 i = 0; i < 112; i++) assert(game[i] == i * 7);
    game[3] = 1; options_back((u8 *)4); assert(game[3] == 1 && calls == 0x301);
    assert(options_keep_all() == (u8 *)12); game[5] = 9; options_back((u8 *)4); assert(game[5] == 35);
    accuracy();
    return 0;
}
