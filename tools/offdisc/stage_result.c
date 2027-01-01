/* The stage result of the later arcades' PS2 games, where it differs from EMPRESS's. Included by songdb.c. */
#ifndef RESULT_TEST
#define RESULT_STATE (*(u8 **)0x2ad310)                 /* gp - 0x78e0; for each player: */
#endif
#define RESULT_LEFT(p) I32(RESULT_STATE + 0xc + (p) * 4)        /* of the score, to be counted */
#define RESULT_STEP(p) I32(RESULT_STATE + 0x54 + (p) * 4)       /* in a frame */
#define RESULT_CLEAR 0x2000a                            /* container 2: CLEAR, and after EMPRESS's (resort_screens.py, result): */
#define RESULT_COMBO 0x20027                            /* FULL COMBO with CLEAR */
#define RESULT_COUNTS 80                                /* frames */
#ifndef RESULT_TEST
#define result_count(scene, player) ((void (*)(u8 *, s32))0x1837c0)(scene, player)
#define result_part(a, clip, c, d, e, f, g) ((u32 (*)(u32, u32, u32, u32, u32, u32, u32))0x1310f0)(a, clip, c, d, e, f, g)
#endif

/* total * sin(90 degrees * frame / RESULT_COUNTS); x in eighths of a degree */
static s32 result_sine(s32 total, s32 frame)
{
    u32 x = frame * 720 / RESULT_COUNTS, a = x * (1440 - x);
    return total * (s32)(a * 4096 / (2592000 - a)) / 1024;
}
/* 0x17cce8, 0x17cd30: a frame of the count, which slows down in Lincle's arcade (0x1005fe50) */
void stage_count(u8 *scene, s32 player)
{
    static s32 total[2], frame[2], left[2];
    if (skin.home_game == GAME_LINCLE && RESULT_LEFT(player) > 0) {
        if (RESULT_LEFT(player) != left[player]) { total[player] = RESULT_LEFT(player); frame[player] = 0; }
        frame[player]++;
        RESULT_STEP(player) = result_sine(total[player], frame[player]) - (total[player] - RESULT_LEFT(player));
        if (frame[player] >= RESULT_COUNTS) RESULT_STEP(player) = RESULT_LEFT(player);
    }
    result_count(scene, player);
    left[player] = RESULT_LEFT(player);
}

static s32 result_combo(void)
{
    s32 style = qpro_style();
    return style < 4 ? event_combo(ev_result(style == 1)) : event_combo(ev_result(0)) || event_combo(ev_result(1));
}
/* 0x182b14: a stage was cleared; with a FULL COMBO of either player the arcades say so instead (Resort Anthem's 0x1005c4e0, Lincle's 0x1005e7c0) */
u32 stage_word(u32 a, u32 clip, u32 c, u32 d, u32 e, u32 f, u32 g)
{
    return result_part(a, skin.home_game >= GAME_RESORT && clip == RESULT_CLEAR && result_combo() ? RESULT_COMBO : clip, c, d, e, f, g);
}
