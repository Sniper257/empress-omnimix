/* What was won, after the results: a picture of the whole screen for a song or a play frame (tools/release/sirius_popups.py), one
 * after the other, as EMPRESS announces her secret songs. A results scene that ends goes on for them with another frame function
 * and draws no more: what it had loaded is freed first, as the gallery does, since there is no room for both. Then it ends.
 * The pictures take the place of the first of EMPRESS's announcements, which SIRIUS PS2 never shows. Included by songdb.c. */
#define POPUP_CONTAINER 18
#define POPUP_ROOM 0x60000              /* bytes in one piece for a picture and to spare */
#define POPUP_FADE 16
#define POPUP_READ 30                   /* until then no button ends it */
#define POPUP_STAYS 180                 /* Lincle's window goes by itself then (its arcade's 1006c840) */
#define POPUP_LAYER 4
#define POPUP_CLEARS 2                  /* frames until what the last ones drew is not needed any more */
#define SCENE_METHODS 36
#define SCENE_FRAME 17                  /* of them */
#define SCENE_DRAW 18
#define popup_told_home (ev_home >> HOME_SONGS & HOME_ALL)
#define popup_told_event (ev_ranks >> 8 & EVENT_ALL)
#define POPUP_REWARD (POPUPS - REWARDS)
#define POPUP_TOLD 8                    /* in ev_plays */
#define POPUP_PRIZE (HOME_SONGS + EVENT_SONGS)      /* prizes.c: in the other arcades' games in place of SIRIUS's frames; */
#define PRIZE_TOLD (2 * HOME_SONGS)     /* in ev_home */
#ifndef POPUP_TEST
#define popup_loaded() ((s32 (*)(void))0x12ffa0)()
#define popup_ask(container) ((void (*)(s32))0x136190)(container)
#define popup_course(scene) ((u32)I32(*(u8 *const *)(unsigned long)((scene) + 0x28) + 4) - 0x2e < 2)       /* the flow it is in: EXPERT's and CLASS MODE's */
#define popup_button() (((s32 (*)(void))0x130130)() || ((s32 (*)(void))0x1300d0)())
#define popup_sound() ((void (*)(u32))0x140260)(skin.home_game >= GAME_RESORT ? 0x10017 : 0x10004)     /* its arcade's for a song won (resort_sounds.py, lincle_sounds.py); a record's window */
#define popup_end(scene) ((void (*)(u8 *))0x1558f0)(scene)
#define popup_free() (((void (*)(void))0x131600)(), ((void (*)(void))0x1315b0)(), ((void (*)(void))0x1357e0)())     /* animations, lists, containers */
#define popup_black() ((void (*)(s32, s32, s32, s32, s32, s32, s32, s32))0x12fec0)(0, 0, 640, 480, 100, 100, 0, POPUP_LAYER + 1)
#define popup_draw(sprite, level) BADGE_DRAW_AT(sprite, 0, 0, 100, 100, 0, 0, level, 100 - (level), 2, popup_screen, POPUP_LAYER)
static const short popup_screen[4] = { 0, 0, 640, 480 };
static u32 popup_room(void) { u32 all, largest = 0; asset_heap_sample(&all, &largest); return largest; }
extern void popup_frame_hook(void);
#define SCENE_NOTHING 0x155b20
#endif
static struct { s32 on, tick, leaving, frame; u32 method[SCENE_METHODS], own; } popup = { .frame = -1 };

static void popup_tell(s32 i)
{
    popup.frame = -1;
    if (i >= POPUP_REWARD) ev_plays |= 1u << (POPUP_TOLD + i - POPUP_REWARD);
    else if (i == POPUP_REWARD - 1) ev_party |= PARTY_TOLD;
    else if (i < HOME_SONGS) ev_home |= 1u << (HOME_SONGS + i);
    else if (skin.home_game >= GAME_RESORT && i >= POPUP_PRIZE) ev_home |= 1u << (PRIZE_TOLD + i - POPUP_PRIZE);
    else if ((i -= HOME_SONGS) < EVENT_SONGS) {
        if (skin.home_game == GAME_SIRIUS && i < EV_LAST && !(popup_told_event >> (i & ~3) & 15)) popup.frame = i / 4;
        ev_ranks |= 1u << (8 + i);
    }
}
/* the next that was not shown yet; -1: none. A style's frame follows the first song of its folder. */
static s32 popup_next(void)
{
    u32 home = ev_home & HOME_ALL & ~popup_told_home, songs = ev_kept[4] & EVENT_ALL & ~popup_told_event;
    s32 i;
    if (popup.frame >= 0) return HOME_SONGS + EVENT_SONGS + popup.frame;
    for (i = 0; i < HOME_SONGS + EVENT_SONGS; i++) {
        if (i < HOME_SONGS ? home >> i & 1 : songs >> (i - HOME_SONGS) & 1) return i;
        LOOP_PAD();
    }
    for (i = 0; i < PRIZES; i++) { if (!(ev_home >> (PRIZE_TOLD + i) & 1) && prize(i) == 2) return POPUP_PRIZE + i; LOOP_PAD(); }
    if (party_there() && party_song_won() && !(ev_party & PARTY_TOLD)) return POPUP_REWARD - 1;
    for (i = 0; i < REWARDS; i++) {
        if (sdb.event->reward[i] != NOSLOT && !(ev_plays >> (POPUP_TOLD + i) & 1) && (i < REWARD_COVERS || sdb.event->musics) && reward_won(i)) return POPUP_REWARD + i;
        LOOP_PAD();
    }
    return -1;
}
/* .. whose picture is there */
static s32 popup_there(void)
{
    s32 on;
    while ((on = popup_next()) >= 0 && !sdb.event->popup[on][1]) { popup_tell(on); LOOP_PAD(); }
    return on;
}

/* 0x1558f0, a scene ends: whether it has to wait. In STANDARD all waits for the game's own results, which come after the last song, so that
 * nothing comes between an EXTRA STAGE and ONE MORE */
s32 popup_hold(u8 *scene)
{
    struct event *e = sdb.event;
    u32 kind = *(u32 *)scene, i;
    if (!e || !e->rotation || event_all() || (kind != RESULT_SCENE && kind != TOTAL_SCENE && kind != CLASS_SCENE)) return 0;
    if (kind == RESULT_SCENE) home_play(popup_course(scene));
    home_check();
    if (kind == RESULT_SCENE && ev_standard() && !party_on()) return 0;
    if ((popup.on = popup_there()) < 0) return 0;
    for (i = 0; i < SCENE_METHODS; i++) { popup.method[i] = ((const u32 *)(unsigned long)kind)[i]; LOOP_PAD(); }
    popup.own = popup.method[SCENE_FRAME];
    popup.method[SCENE_FRAME] = (u32)(unsigned long)popup_frame_hook;
    popup.method[SCENE_DRAW] = SCENE_NOTHING;
    popup.tick = -POPUP_CLEARS; popup.leaving = 0;
    *(u32 *)scene = (u32)(unsigned long)popup.method;
    return 1;
}

/* the scene's frames from then on, its own again for the way out */
void popup_frame(u8 *scene)
{
    s32 level;
    popup_black();
    if (popup.tick < 0) {
        if (++popup.tick) return;
        popup_free();
        if (popup_room() >= POPUP_ROOM) {
            u32 *entry = skin_word(SKIN_ENTRIES + POPUP_CONTAINER * 16);
            entry[1] = sdb.event->popup[popup.on][0]; entry[2] = sdb.event->popup[popup.on][1];
            popup_ask(POPUP_CONTAINER);
            popup_tell(popup.on);
            return;
        }
    } else {
        if (!popup_loaded()) return;
        if (!popup.tick++) popup_sound();
        if (!popup.leaving && popup.tick > POPUP_READ && (popup_button() || (skin.home_game == GAME_LINCLE && popup.tick >= POPUP_STAYS))) popup.leaving = POPUP_FADE;
        level = popup.leaving ? popup.leaving * 100 / POPUP_FADE : popup.tick < POPUP_FADE ? popup.tick * 100 / POPUP_FADE : 100;
        popup_draw(POPUP_CONTAINER << 16, level);
        if (!popup.leaving || --popup.leaving) return;
        popup.tick = -POPUP_CLEARS;
        if ((popup.on = popup_there()) >= 0) return;
    }
    popup.method[SCENE_FRAME] = popup.own;
    popup_end(scene);
}
