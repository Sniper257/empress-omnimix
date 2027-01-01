#include <assert.h>
#include <string.h>
typedef unsigned u32; typedef int s32; typedef unsigned char u8;
#define OPTIONS_KEPT_TEST
#define LOOP_PAD()
static u32 game[112], *options_of_player = game, calls;
static void flow_kind(u8 *save, s32 kind) { assert(save == (u8 *)8 && kind == 2); calls++; }
static u8 *flow_styles(void) { return (u8 *)12; }
static void flow_end(u8 *flow) { assert(flow == (u8 *)4); calls += 0x100; }
#include "options_kept.c"
int main(void)
{
    for (u32 i = 0; i < 112; i++) game[i] = i * 7;
    options_back((u8 *)4); assert(game[111] == 777);                /* nothing was kept: nothing changes */
    options_keep((u8 *)8, 2); memset(game, 0, sizeof game); options_back((u8 *)4);
    for (u32 i = 0; i < 112; i++) assert(game[i] == i * 7);
    game[3] = 1; options_back((u8 *)4); assert(game[3] == 1 && calls == 0x301);
    assert(options_keep_all() == (u8 *)12); game[5] = 9; options_back((u8 *)4); assert(game[5] == 35);
    return 0;
}
