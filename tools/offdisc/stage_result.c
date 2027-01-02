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
#define BEHIND_TABLE skin_word(0x25c7b0)                /* {container, sprite} of each picture */
#define result_native(scene) ((s32 (*)(u8 *))0x183c60)(scene)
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
    if (look_is(GAME_LINCLE) && RESULT_LEFT(player) > 0) {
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
/* 0x183a44: which picture stands behind a result, -1 none. That of the stage which reached the ONE MORE EXTRA STAGE has the arcade's own, in
 * the place of the gallery's first container: BEHIND and the five after it come in with the animations that fade in (sirius_screens.py, RESULT) */
#define BEHIND 0x1a
s32 result_picture(u8 *scene)
{
    static u32 own[2];
    s32 n = result_native(scene), more = rotation_on() && ev_standard() && !party_on() && EV_STAGE == 3 && EV_KIND == 10, next = more ? sdb.event->next : -1;
    const u32 *file = next < 0 || next == EV_PREVIEW ? 0 : sdb.event->behind[next != EV_BONUS];
    u32 *shown = BEHIND_TABLE + BEHIND * 2, *entry = skin_word(SKIN_ENTRIES + GALLERY_FIRST * 16);
    if (!own[1]) { own[0] = shown[0]; own[1] = shown[1]; }
    shown[0] = own[0]; shown[1] = own[1];
    if (!file || !file[1]) return n;
    entry[1] = file[0]; entry[2] = file[1];
    shown[0] = GALLERY_FIRST; shown[1] = GALLERY_FIRST << 16;
    return BEHIND;
}
/* 0x182b14: a stage was cleared; with a FULL COMBO of either player the arcades say so instead (Resort Anthem's 0x1005c4e0, Lincle's 0x1005e7c0) */
u32 stage_word(u32 a, u32 clip, u32 c, u32 d, u32 e, u32 f, u32 g)
{
    return result_part(a, look_later() && clip == RESULT_CLEAR && result_combo() ? RESULT_COMBO : clip, c, d, e, f, g);
}
