/* Host test for remod_heading.h: ReMOD's heading in SIRIUS's lettering (tools/release/test_launcher_c.py). */
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "cont.h"
static u32 memory[0x40000];
static u32 *W(u32 va) { return memory + va / 4; }
#include "remod_heading.h"

static u8 *pixel(int x, int y) { return (u8 *)W(RH_SHEET) + (y >> 7) * 0x8000 + swz8(x, y & 127, 256); }
static u8 *colour(int i) { return (u8 *)W(RH_COLOURS) + 4 * ((i & 0xe7) | (i & 8) << 1 | (i & 16) >> 1); }

int main(void)
{
    memset(colour(1), 90, 4);                                       /* the bar; the lettering, which other texts have too */
    memset(colour(2), 255, 4);
    *pixel(10, 200 - 120) = 2;
    assert(!remod_heading());                                       /* another version of ReMOD: nothing changes */
    *W(RH_PLACE) = RH_Y << 16 | RH_X; *W(RH_PLACE + 4) = RH_H << 16 | RH_W;
    for (int y = 0; y < RH_H; y++) for (int x = 0; x < RH_W; x++) *pixel(RH_X + x, RH_Y + y) = 1;
    for (int y = 4; y < 14; y++) *pixel(RH_X + 30, RH_Y + y) = *pixel(RH_X + 31, RH_Y + y) = 2;
    assert(remod_heading());
    u8 *letter = colour(*pixel(RH_X + 30, RH_Y + 8)), *edge = colour(*pixel(RH_X + 29, RH_Y + 8)), *far = colour(*pixel(RH_X + 10, RH_Y + 8));
    assert(letter[0] == 255 && letter[2] == 255 && letter[3] == 128);
    assert(edge[0] < 40 && edge[2] > 80 && edge[3] > 80 && !far[3]);
    assert(*pixel(10, 80) == 2 && colour(2)[1] == 255);             /* the other texts as they were */
    for (int i = 0; i < 0x4000; i++) *W(RH_SHEET + i * 4) = i * 4 % 256 * 0x01010101u + 0x03020100u;
    assert(!remod_heading());                                       /* no colours to spare */
    puts("remod heading: ok");
    return 0;
}
