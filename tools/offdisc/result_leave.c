/* The way out of a stage's and a class's result in the later arcades: 60 even frames to black, over everything (Resort Anthem's 0x1005d6d0 and
 * 0x1003e750, Lincle's 0x1005f960 and 0x10042d00), and the music until then. Behind a window of EMPRESS's it stops at the half. Included by songdb.c. */
#define LEAVE_FRAMES 60
#define CLASS_STATE(scene) (*(u8 *const *)(unsigned long)((scene) + 0x220))
#define CLASS_TICK(scene) I32(CLASS_STATE(scene) + 8)
#define CLASS_LEAVES 11                 /* its ticks in the last state, .. */
#define CLASS_LEFT 20                   /* of which this is the last one */
#ifndef LEAVE_TEST
#define leave_black(level, layer) ((void (*)(s32, s32, s32, s32, s32, s32, s32, s32))0x12fec0)(0, 0, 640, 480, level, 100, 0, layer)
#define leave_quiet(frames) ((s32 (*)(s32))0x13e240)(frames)
#define leave_music() ((s32 (*)(void))0x13f420)()
#endif
static s32 result_dark;                 /* frames of it */

static void leave_step(s32 most, s32 layer)
{
    if (result_dark < most && ++result_dark == LEAVE_FRAMES) leave_quiet(1);
    leave_black(result_dark * 100 / LEAVE_FRAMES, layer);
}
/* both results' calls of 0x12fec0 on the way out, without a window .. */
void result_leaves(s32 x, s32 y, s32 w, s32 h, s32 level, s32 over, s32 z, s32 layer)
{
    if (skin.home_game < GAME_RESORT) leave_black(level, layer); else leave_step(LEAVE_FRAMES, 0);
}
/* .. and with one */
void result_behind(s32 x, s32 y, s32 w, s32 h, s32 level, s32 over, s32 z, s32 layer)
{
    if (skin.home_game < GAME_RESORT) leave_black(level, layer); else leave_step(LEAVE_FRAMES / 2, layer);
}
/* 0x15e5dc, the class's last state, which its tick ends */
void class_leaves(u8 *scene)
{
    if (skin.home_game < GAME_RESORT) { leave_black(CLASS_TICK(scene) * 5, 0); return; }
    leave_step(LEAVE_FRAMES, 0);
    CLASS_TICK(scene) = result_dark < LEAVE_FRAMES ? CLASS_LEAVES : CLASS_LEFT;
    if (result_dark == LEAVE_FRAMES) result_dark = 0;
}
/* 0x13e240 as either one is left */
s32 result_quiet(s32 frames) { return skin.home_game < GAME_RESORT ? leave_quiet(frames) : 0; }
/* 0x17a800, the stage's last state: what it still waits for */
s32 result_waits(void)
{
    s32 waits = leave_music();
    if (skin.home_game < GAME_RESORT) return waits;
    if (result_dark < LEAVE_FRAMES) return 1;
    if (!waits) result_dark = 0;
    return waits;
}
