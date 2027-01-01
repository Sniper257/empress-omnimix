/* The gallery of the SIRIUS menus: the arcade's pictures in EMPRESS's screen (release/sirius_gallery.py), 50 for her 40, each won by
 * what it shows. A place is a callback of the screen's animation, 0 to 39 (a column downwards after the other) and 80 to 89; 40 to 44 there
 * are the numbers under them, which the launcher moves behind the new places in the game's code. Resort Anthem's has the same places
 * (release/resort_gallery.py), Lincle's an order of its own (release/lincle_gallery.py). Included by songdb.c. */
#define GALLERY_FURTHER 80                      /* the callbacks of the ten new places */
#define GALLERY_NODE 24                         /* words of a callback's that count */
enum { GALLERY_RESULTS, GALLERY_TITLE = 3, GALLERY_STAFF, GALLERY_STYLES, GALLERY_EXTRA = 10, GALLERY_SP, GALLERY_DP = 29, GALLERY_PARTY = GALLERY_OWN };
#ifndef GALLERY_TEST
#define GALLERY_SCREEN (*(u8 **)0x2ad320)       /* +4: the chosen place */
#define GALLERY_VIEW (*(u8 **)0x2ad324)         /* +0xc: the opened picture's handle */
#define gallery_native(node) ((s32 (*)(s32 *))0x187fe0)(node)
#define gallery_won(state, place) ((s32 (*)(u8 *, s32))0x195e00)(state, place)
#define gallery_unseen(state, place) ((s32 (*)(u8 *, s32))0x195d00)(state, place)
#define gallery_ask(container) ((void (*)(s32))0x136190)(container)
#endif
#define gallery_ours() (sdb.event && sdb.event->gallery[0][1])

/* Resort Anthem's: its fourth is the sunset, the next five are views, one for each course of EXPERT that was played, the last ten
 * places of STORY, one for each chapter that was finished in any level */
static s32 gallery_resort(s32 place)
{
    s32 n = 0, i;
    if (place < GALLERY_PARTY) return event_experts() > place - GALLERY_STYLES;
    if (!sdb.event->party.file[0][1]) return 1;
    for (i = 0; i < STORY_LEVELS * STORY_CHAPTERS; i++) { n += story_complete((i + 1) * (STORY_STAGES / STORY_CHAPTERS) - 1) != 0; LOOP_PAD(); }
    return n > place - GALLERY_PARTY;
}

/* Lincle's: its results, the title, mode select's rings, the kingdom's three secret songs and the EXTRA STAGE's two, the kingdom's places once
 * they can be gone to, and enemies that were beaten */
enum { LINCLE_TITLE = 6, LINCLE_RINGS, LINCLE_BOSS, LINCLE_GUARDIAN, LINCLE_SHADE, LINCLE_DIAVOLO, LINCLE_PLACES, LINCLE_ENEMIES = LINCLE_PLACES + 2 * (PLACE_BOSSES + 1),
       LINCLE_RESULTS = 10 };                   /* the container of the first result */
#define GALLERY_ENEMIES { 0, 1, 3, 4, 6, 7, 9, 10, 12, 14, 15, 16, 22, 24, 25, 26, 28, 30, 32, 33, 35, 38, 39, 41 }
static s32 gallery_lincle(s32 place)
{
    static const u8 enemy[GALLERY_PLACES - LINCLE_ENEMIES] = GALLERY_ENEMIES;
    s32 map = (place - LINCLE_PLACES) / (PLACE_BOSSES + 1), at = (place - LINCLE_PLACES) % (PLACE_BOSSES + 1);
    if (place < LINCLE_TITLE) return ev_plays >> (GAUGES_SEEN + place) & 1;
    if (place == LINCLE_TITLE) return 1;
    if (place == LINCLE_RINGS) return !!(ev_plays & PLAYS_STANDARD);
    if (place == LINCLE_SHADE || place == LINCLE_DIAVOLO) { place = place == LINCLE_SHADE ? EV_FIRST : EV_BONUS; return sdb.event->song[place] == NOSLOT || ev_kept[4] >> place & 1; }
    if (!kingdom_there()) return 1;
    if (place == LINCLE_BOSS) return kd_kept->feathers || kd_kept->beaten;
    if (place == LINCLE_GUARDIAN) return kingdom_beaten(BOSS_SECOND);
    if (place >= LINCLE_ENEMIES) return kd_kept->enemy[enemy[place - LINCLE_ENEMIES] >> 3] >> (enemy[place - LINCLE_ENEMIES] & 7) & 1;
    return kd_kept->experience && (kingdom_map() > map || (kingdom_map() == map && kingdom_place_open(at)));
}

/* 0x195e00 where the gallery asks whether a place's picture was won */
s32 gallery_open(u8 *state, s32 place)
{
    static const u8 scene[GALLERY_PLACES - GALLERY_OWN] = { 0, 1, 2, 2, 2, 3, 3, 3, 4, 5 };      /* the event that each of the last is from (sirius_gallery.py, SCENES) */
    s32 dp = place >= GALLERY_DP, style = place - GALLERY_STYLES;
    if (!gallery_ours()) return gallery_won(state, place);
    if (ev_plays & PLAYS_ALL) return place < GALLERY_PLACES;
    if (place >= GALLERY_PLACES) return 0;
    if (skin.home_game == GAME_LINCLE) return gallery_lincle(place);
    if (skin.home_game == GAME_RESORT && (place >= GALLERY_PARTY || (place >= GALLERY_STYLES && place < GALLERY_EXTRA))) return gallery_resort(place);
    if (place >= GALLERY_PARTY) return (!sdb.event->party.file[0][1] || party_won(scene[place - GALLERY_PARTY]));     /* open where there is no PARTY MODE */
    if (place >= GALLERY_SP && !sdb.courses && !sdb.event->rotation) return 1;                  /* nothing there to win them with */
    if (place >= GALLERY_SP) return sdb.courses && sdb.courses->ready && sdb.courses->results[0][COURSE_GRADE + dp] > (dp ? place - GALLERY_DP + 7 : place - GALLERY_SP);
    if (place == GALLERY_EXTRA) return sdb.event->song[EV_FIRST] == NOSLOT || ev_kept[4] >> EV_FIRST & 1;
    if (place >= GALLERY_STYLES) return sdb.event->song[style * 4] == NOSLOT || (ev_kept[4] >> style * 4 & 15);
    return place == GALLERY_TITLE || (place == GALLERY_STAFF ? !!(ev_plays & PLAYS_STANDARD) : ev_ranks >> (2 - place) & 1);
}

/* 0x195d00: whether it is new; the last ten have no mark for that in the game's save */
s32 gallery_new(u8 *state, s32 place) { return place < GALLERY_OWN && gallery_unseen(state, place); }

/* a callback of the list */
s32 gallery_place(s32 *node)
{
    s32 copy[GALLERY_NODE], i, place = node[0];
    if (!gallery_ours() || place < GALLERY_OWN) return gallery_native(node);
    for (i = 0; i < GALLERY_NODE; i++) { copy[i] = node[i]; LOOP_PAD(); }
    copy[0] = place + (place >= GALLERY_FURTHER ? GALLERY_OWN - GALLERY_FURTHER : GALLERY_PLACES - GALLERY_OWN);
    return gallery_native(copy);
}

/* 0x12fba0: the list's callbacks */
void gallery_list(void *list, void *place, s32 option)
{
    extern void gallery_place_hook(void);
    (void)place;
    ((void (*)(void *, void *, s32))0x12fba0)(list, (void *)gallery_place_hook, option);
}

/* 0x136190 for the picture to open. Those of results and ranks are in the results' containers; the others come in place of
 * the container of her first picture, which is the gallery's alone */
void gallery_load(s32 container)
{
    static const u8 resort[GALLERY_TITLE] = { 4, 8, 5 };        /* A, AA, AAA */
    s32 place = I32(GALLERY_SCREEN + 4), file = skin.home_game == GAME_LINCLE ? place - LINCLE_TITLE : place >= GALLERY_PARTY ? place - GALLERY_PARTY + GALLERY_SP - GALLERY_TITLE : place - GALLERY_TITLE;
    if (gallery_ours()) {
        if (skin.home_game == GAME_LINCLE ? place < LINCLE_TITLE : place < GALLERY_TITLE) container = skin.home_game == GAME_LINCLE ? LINCLE_RESULTS + place : skin.home_game == GAME_RESORT ? resort[place] : GALLERY_CHARACTERS + place;
        else if (skin.home_game != GAME_LINCLE && place >= GALLERY_SP && place < GALLERY_PARTY) container = place < GALLERY_DP ? GALLERY_SP_RANKS + place - GALLERY_SP : GALLERY_DP_DANS + place - GALLERY_DP;
        else {
            u32 *entry = skin_word(SKIN_ENTRIES + GALLERY_FIRST * 16);
            entry[1] = sdb.event->gallery[file][0]; entry[2] = sdb.event->gallery[file][1];
            container = GALLERY_FIRST;
        }
        I32(GALLERY_VIEW + 0xc) = container << 16;
    }
    gallery_ask(container);
}
