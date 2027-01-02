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
#define LOADED (*(u32 *)0x2ad030)                           /* containers, each {its data, .., [0x84] its number} */
#define LOADED_AT(n) ((u32 *)(0x34aa80 + (n) * 0x228))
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
/* The result of a stage that reached one more has the arcade's own picture behind it: the EXTRA STAGE's for the ONE MORE EXTRA STAGE, the
 * third one's for the first event or for LINCLE KINGDOM's bosses (SIRIUS 0x45ec51, Resort Anthem 0x1005ac87, Lincle 0x1005ca90). For
 * PARALLEL ROTATION's folder the arcade has none. */
enum { BEHIND_MORE, BEHIND_MORE_OTHER, BEHIND_EXTRA, BEHIND_BOSSES };       /* of event.behind */
static s32 behind_which(void)
{
    s32 next = sdb.event->next;
    if (!ev_standard() || party_on()) return -1;
    if (EV_STAGE == 3 && EV_KIND == 10) return next < 0 || next == EV_PREVIEW ? -1 : next == EV_BONUS ? BEHIND_MORE : BEHIND_MORE_OTHER;
    if (EV_STAGE != 2 || !EV_KIND) return -1;
    return sdb.event->folder == EV_OPENING ? BEHIND_EXTRA : kingdom_bosses() ? BEHIND_BOSSES : -1;
}
/* 0x183a44: which picture stands behind a result, -1 none. Ours takes the place of the gallery's first container: BEHIND and the
 * five after it come in with the animations that fade in (sirius_screens.py, RESULT) */
#define BEHIND 0x1a
static s32 behind_shown = -1;
s32 result_picture(u8 *scene)
{
    static u32 own[2];
    s32 n = result_native(scene), which = rotation_on() ? behind_which() : -1;
    const u32 *file = which < 0 ? 0 : sdb.event->behind[which];
    u32 *shown = BEHIND_TABLE + BEHIND * 2, *entry = skin_word(SKIN_ENTRIES + GALLERY_FIRST * 16);
    if (!own[1]) { own[0] = shown[0]; own[1] = shown[1]; }
    shown[0] = own[0]; shown[1] = own[1]; behind_shown = -1;
    if (!file || !file[1]) return n;
    behind_shown = which;
    entry[1] = file[0]; entry[2] = file[1];
    shown[0] = GALLERY_FIRST; shown[1] = GALLERY_FIRST << 16;
    return BEHIND;
}
/* FAST and SLOW keep clear of the words in these pictures: how many rows lower each stands there. SIRIUS's words are left free between them, as is
 * Lincle's "Stage result" below its titles; the right player's in Resort Anthem go above them. Lincle's other two have theirs higher. */
static s32 plate_rows(u32 side, u32 slow)
{
    static const signed char rows[][2][2] = { { { -1, 1 }, { -1, 1 } }, { { 0, 0 }, { -2, -2 } }, { { 1, 2 }, { 1, 2 } } };       /* by game */
    if (behind_shown < 0 || (look_is(GAME_LINCLE) && (behind_shown == BEHIND_MORE_OTHER || behind_shown == BEHIND_BOSSES))) return 0;
    return rows[LOOK_NOW - GAME_SIRIUS][side][slow];
}
/* The plates are sprites of container 2's animations (sirius_timing.py, resort_timing.py), known by their size; it is loaded anew for each
 * result. SLOW first: FAST may come to where it was. */
#define PLATE_ROW 23
struct plate_part { u16 kind, what, blend, whole, start, end; u32 loop; short middle[2]; short (*place)[4]; u32 keys[3]; };
static void plates_aside(const u32 *loaded)
{
    const struct { u16 none, sheets, animations, sprites; u32 sprites_at, animations_at; } *data = (const void *)loaded[0];
    const u16 (*sprites)[4] = (const void *)(loaded[0] + data->sprites_at);
    struct plate_part *const *animations = (const void *)(loaded[0] + data->animations_at), *part;
    u32 wide = look_is(GAME_SIRIUS) ? 130 : 112, slow, side, n, k;
    for (slow = 2; slow--;) for (n = 0; n < data->animations; n++) for (part = animations[n]; part->kind != 0xffff; part++) {
        if (part->kind || !part->place || sprites[part->what][2] != wide || sprites[part->what][3] != PLATE_ROW) { LOOP_PAD(); continue; }
        side = part->place[0][1] > 320;
        if (part->place[0][2] - part->middle[1] != plate_y(side) + (s32)slow * PLATE_ROW) { LOOP_PAD(); continue; }
        for (k = 0; part->place[k][0] != -1; k++) { part->place[k][2] += plate_rows(side, slow) * PLATE_ROW; LOOP_PAD(); }
    }
}
/* 0x182b14: a stage was cleared; with a FULL COMBO of either player the arcades say so instead (Resort Anthem's 0x1005c4e0, Lincle's 0x1005e7c0) */
u32 stage_word(u32 a, u32 clip, u32 c, u32 d, u32 e, u32 f, u32 g)
{
    u32 n;
    for (n = 0; behind_shown >= 0 && n < LOADED; n++) {
        if (LOADED_AT(n)[0x84] == 2 && LOADED_AT(n)[0]) { plates_aside(LOADED_AT(n)); break; }
        LOOP_PAD();
    }
    return result_part(a, look_later() && clip == RESULT_CLEAR && result_combo() ? RESULT_COMBO : clip, c, d, e, f, g);
}
