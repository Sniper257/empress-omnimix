/* The SIRIUS arcade's credits in EMPRESS's staff roll (tools/release/sirius_ending.py): the scene stays the
 * game's, with its loading and way out; what it shows is the arcade's three animations over the star globe, and their
 * background behind it. */
#define CREDITS_FIRST 4                 /* of container 1 */
#define CREDITS_LENGTH (skin.home_game == GAME_RESORT ? 6707 : skin.home_game == GAME_LINCLE ? 2570 : 5400)     /* Resort Anthem's: its music's 111.89 s; Lincle's: lincle_credits.py */
#define CREDITS_SKIP 60                 /* from when on a button ends them */
#define CREDITS_PATIENCE 300            /* frames for the music to load */
#ifndef CREDITS_TEST
#define credits_tick(scene) ((*(s32 *const *)(unsigned long)((scene)+0x17b4))[2])
#define credits_native(scene) ((s32 (*)(u8 *))0x186460)(scene)
#define credits_ready() ((s32 (*)(void))0x13dd80)()
#define credits_play() ((void (*)(void))0x13dd70)()          /* too early, it loads again and never plays */
#define credits_button() ((s32 (*)(void))0x1303d0)()
#endif
#define credits_on() (sdb.event && sdb.event->credits)

/* 0x186174: whether they are over */
s32 credits_step(u8 *scene)
{
    static const u8 layer[4] = { 20, 12, 5, FREE_LAYER + 2 };
    static s32 waited;
    s32 params[16], i, t;
    if (!credits_on()) return credits_native(scene);
    t = credits_tick(scene);
    if (t == 1) {                                               /* they begin with their music */
        if (!credits_ready() && waited++ < CREDITS_PATIENCE) { credits_tick(scene) = 0; return 0; }
        if (credits_ready()) credits_play();
        waited = 0;
    }
    if (t >= CREDITS_LENGTH || (t > CREDITS_SKIP && credits_button())) return 1;
    for (i = 0; i < 16; i++) { params[i] = 0; LOOP_PAD(); }
    params[4] = params[5] = params[6] = 100;
    for (i = 0; i < 4; i++) { params[13] = layer[i]; ANIMATION_DRAW(1, CREDITS_FIRST + i, t, 0, params); LOOP_PAD(); }
    return 0;
}

/* 0x1860f8 and 0x186258, EMPRESS's space behind it: how it begins, and every frame */
void credits_sky_begin(s32 stars) { if (!credits_on()) ((void (*)(s32))0x14af10)(stars); }
void credits_sky(s32 light) { if (credits_on()) { if (skin.home_game < GAME_RESORT) club_shown(FREE_LAYER); } else ((void (*)(s32))0x14ae40)(light); }
