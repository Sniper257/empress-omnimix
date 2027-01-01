/* Host test of style_sort.c: the row's place, its light and what is kept. */
#include <assert.h>
#include <string.h>
typedef unsigned u32; typedef int s32; typedef unsigned char u8;
#define I32(p) (*(s32 *)(p))
#define LOOP_PAD()
#define STYLE_SORT_TEST
static struct { u32 style_sort; } sdb;
static u8 save[0x60], scene[0x780], state[0x40], *const sort_save = save, *const sort_state = state;
static s32 shown, lit, order[3], sounds, few, native;
static void sort_rows_native(u8 *s)
{
    static const u8 ids[] = { 43, 44, 45, 46, 47, 48, 49, 50, 51 };
    s32 i, n = 0;
    assert(I32(save + 0x50) < 5 && save[0x48] < 5);
    for (i = 0; i < 9; i++) if (!few || i < 3 || i > 5) { s[0x718 + n] = ids[i]; s[0x744 + n++] = ids[i] - 44u == save[0x48] ? 3 : 0; }
    I32(s + 0x714) = n; I32(s + 0x48) = save[0x48];
}
static void sort_chosen_native(u8 *s, s32 at) { native++; for (s32 i = 1; i < 6; i++) if (s[0x718 + i] - 44u < 5) s[0x744 + i] = 0; s[0x744 + at] = 3; save[0x48] = s[0x718 + at] - 44; }
#define sort_there_native(save, id, mode, stage) ((id) < 47)
#define sort_rows_show(ids, n) (shown = (n))
#define sort_lights_show(l, n) (lit = (n))
#define sort_context(s, k, mode) (order[k] = (mode))
#define sort_sound() (sounds++)
#include "style_sort.c"
static u32 lights(void) { u32 m = 0; for (s32 i = 0; i < I32(scene + 0x714); i++) m |= (u32)(scene[0x744 + i] == 3) << i; return m; }
int main(void)
{
    sort_rows(scene); assert(I32(scene + 0x714) == 9 && lights() == 2 && !shown);
    sdb.style_sort = 1; sort_rows(scene);
    assert(shown == 10 && lit == 10 && scene[0x718 + 3] == STYLE_ROW && scene[0x718 + 2] == 45 && scene[0x718 + 4] == 46 && lights() == 2);
    sort_chosen(scene, 3); assert(lights() == 8 && save[0x48] == 5 && order[0] == 5 && order[2] == 5 && sounds == 1 && !native && I32(state + 0x1c) == STYLE_ROW);
    sort_rows(scene); assert(lights() == 8 && I32(scene + 0x48) == 5 && save[0x48] == 5);
    sort_chosen(scene, 6); assert(native == 1 && lights() == 64 && save[0x48] == 4);
    sort_chosen(scene, 3); assert(lights() == 8);
    few = 1; sort_rows(scene); assert(shown == 7 && lights() == 8 && scene[0x718 + 3] == STYLE_ROW && scene[0x718 + 4] == 49);
    sort_chosen(scene, 1); assert(lights() == 2);
    assert(!sort_there(save, 47, 1, 3) && sort_there(save, 46, 1, 0)); save[0x48] = 5; assert(sort_there(save, 47, 1, 3));
    sdb.style_sort = 0; assert(!sort_there(save, 47, 1, 3)); few = 0; sort_rows(scene); assert(lights() == 2 && !save[0x48]);
    return 0;
}
