/* PARTY MODE's own screens (party.c has its rules, release/sirius_party.py the art): the choice of an event, the story before
 * and after it, and what it brought. They are scenes like the game's: an object made on the game's heap, whose table of functions
 * is that of its plainest scene with three of ours in it. Each has one container, in place of that of the gallery's first
 * picture, which the gallery loads anew itself. Included by songdb.c. */
#define PARTY_CONTAINER GALLERY_FIRST
#define PARTY_SPRITE(n) (PARTY_CONTAINER << 16 | (n))
enum { PARTY_FILE_MENU, PARTY_FILE_RESULT, PARTY_FILE_BEFORE, PARTY_FILE_AFTER = PARTY_FILE_BEFORE + PARTY_EVENTS };
enum { PARTY_CLOSED = 10, PARTY_GLOW, PARTY_CURSOR, PARTY_BARS = 10, PARTY_SMALL = 14 };    /* sprites after the ten digits, of the choice and of the result (small: ten more digits) */
enum { PARTY_RANK = PARTY_EVENTS, PARTY_WON = PARTY_RANK + 8 };                             /* the result's animations after each event's */
#define PARTY_TURN 8                    /* frames of the cursor from one event to the next */
#define PARTY_CURSOR_IN 50              /* the frame at which it comes */
#define PARTY_GLOWS 30                  /* frames from one glow of it to the next */
#define PARTY_ZEROS 50                  /* % of a number's zeros in front */
#define PARTY_COUNT 160                 /* and in which the result counts */
#define PARTY_PAUSE 60                  /* between the two */
#define PARTY_OVER (PARTY_READY + PARTY_COUNT * 2 + PARTY_PAUSE)
#define PARTY_READY 60                  /* the screens have come in; from here they go round */
#define PARTY_TEXT 90                   /* a step's text is all there */
#define PARTY_SILENCE 60                /* a step without one goes on */
enum { PARTY_LEFT = 1, PARTY_RIGHT = 2, PARTY_OK = 4, PARTY_BACK = 8, PARTY_SKIP = 16, PARTY_CHART = 32 /* VEFX: another difficulty */ };
struct party_scene {
    u8 game[0x44];                      /* +0x2c what it does: 0 loading, 1 loaded, 2 coming, 3 there, 4 going, 5 gone; +0x34 frames of that */
    s32 screen, tick, at, was, moved;   /* at: the event, or the story's step */
};
enum { KINGDOM_MAP = 16, KINGDOM_BOSSES, KINGDOM_RESULT };      /* more of `screen`: kingdom_screens.c's */
#define kingdom_screen(s) ((s)->screen >= KINGDOM_MAP)
#ifndef PARTY_TEST
#define party_starts ((s32 (*)(s32))0x13ad80)
#define party_says_ok ((s32 (*)(s32))0x13ae10)
#define party_goes_back ((s32 (*)(s32))0x13add0)
#define party_new ((struct party_scene *(*)(u32))0x1003f0)
#define party_base ((void (*)(void *))0x151740)
#define party_load ((void (*)(void *, const s32 *, s32))0x155b80)
#define party_come ((void (*)(void *))0x155960)
#define party_go ((void (*)(void *))0x1558f0)
#define party_end ((void (*)(void *, s32))0x151200)            /* back to the flow, with an answer */
#define party_run ((void (*)(void *, u32, u32))0x1559e0)
#define party_sound ((void (*)(u32))0x140260)
#define PARTY_PLAIN ((const u32 *)0x2aa980)
#define PARTY_NOTHING 0x155b20
#define party_quiet() ((void (*)(void))0x13dcf0)()
#define party_hush(id) ((void (*)(u32, u32))0x1401c0)(id, 6)   /* a sound that goes round, faded out */
#endif
#define PARTY_WITH_MUSIC 10
#define PARTY_WITH_NONE 0x2e
/* the arcade's sounds 31, 24 and 58 in its scenes (release/sirius_sounds.py): the event that is chosen, OK, a page; on its
 * result 23, 25 and 59: numbers that count, how well it went, the event was won. 22 goes round behind the result's music */
#define PARTY_MOVES 0x10009
#define PARTY_DECIDES 0x10004
#define PARTY_PAGE 0x10016
#define PARTY_TICKS 0x10003
#define PARTY_RANKED 0x10005
#define PARTY_BEHIND 0x10002
#define PARTY_WINS 0x10017

static void party_draw(u32 animation, s32 tick, u32 over, s32 layer)
{
    s32 params[16];
    u32 i;
    for (i = 0; i < 16; i++) { params[i] = 0; LOOP_PAD(); }
    params[4] = params[5] = params[6] = 100; params[13] = layer;
    ANIMATION_DRAW(PARTY_CONTAINER, animation, tick, over, params);
}
static void party_sized(u32 sprite, s32 x, s32 y, s32 zoom, s32 own, s32 under, s32 layer)
{
    static const short screen[4] = { 0, 0, 640, 480 };
    BADGE_DRAW_AT(PARTY_SPRITE(sprite), x, y, zoom, zoom, 0, 0, own, under, 2, screen, layer);
}
#define party_sprite(sprite, x, y, own, under, layer) party_sized(sprite, x, y, 100, own, under, layer)
/* the arcade's digits, 17 apart, the last one ending at x; before the value's first the zeros are at dim % */
static void party_number(u32 value, s32 digits, u32 font, s32 x, s32 y, s32 own, s32 dim, s32 layer)
{
    s32 shown = own;
    while (digits--) {
        x -= 17;
        if (shown) party_sprite(font + value % 10, x, y, shown, 100 - shown, layer);
        value /= 10;
        if (!value) shown = own * dim / 100;
        LOOP_PAD();
    }
}
/* a screen's frame: once through its coming, then round and round */
static s32 party_frame(s32 tick, s32 length) { return tick < length ? tick : PARTY_READY + (tick - PARTY_READY) % (length - PARTY_READY); }
static s32 party_fade(s32 tick, s32 from, s32 frames) { return tick <= from ? 0 : tick >= from + frames ? 100 : (tick - from) * 100 / frames; }

/* what was pressed since the last frame, on either side: the game's own answers, which know every kind of controller */
static u32 party_input(void)
{
    static u32 held;
    u32 side, now = 0, pressed;
    for (side = 0; side < 2; side++) {
        now |= (party_starts(side) ? PARTY_SKIP : 0) | (pad_ccw(side) ? PARTY_LEFT : 0) | (pad_cw(side) ? PARTY_RIGHT : 0) |
               (party_says_ok(side) ? PARTY_OK : 0) | (party_goes_back(side) ? PARTY_BACK : 0) | (pad_select(side) ? PARTY_CHART : 0);
        LOOP_PAD();
    }
    pressed = now & ~held; held = now;
    return pressed;
}

static u32 party_left(s32 event, u32 fans) { return fans < party_needs(event) ? party_needs(event) - fans : 0; }

static s32 party_choose(struct party_scene *s, u32 input)
{
    s32 i, open = party_open(), t = s->tick, slid = t - s->moved < PARTY_TURN ? t - s->moved : PARTY_TURN;
    s32 cursor = s->was * 48 + (s->at - s->was) * 48 * slid / PARTY_TURN, own = party_fade(t, 58, 2);
    if (t >= PARTY_READY) {
        i = s->at + (input & PARTY_RIGHT ? 1 : 0) - (input & PARTY_LEFT ? 1 : 0);
        if (i >= 0 && i <= open && i != s->at) { s->was = s->at; s->at = i; s->moved = t; party_sound(PARTY_MOVES); }
    }
    party_draw(0, party_frame(t, 180), 0, 14);
    party_draw(1 + s->at, party_frame(t, 180), 0, 12);
    if (t < PARTY_CURSOR_IN) return 0;
    if (own) {
        party_number(party_left(s->at, party_fans()), 6, 0, 440, 175, own, PARTY_ZEROS, 10);
        party_number(party_fans(), 7, 0, 440, 227, own, PARTY_ZEROS, 10);
    }
    for (i = open + 1; t >= PARTY_CURSOR_IN + 5 && i < PARTY_EVENTS; i++) { party_sprite(PARTY_CLOSED, 309 + i * 48, 286, 100, 0, 10); LOOP_PAD(); }
    if (t < PARTY_READY) cursor += t < PARTY_READY - 2 ? 421 - (t - PARTY_CURSOR_IN) * 429 / 8 : (t - PARTY_READY) * 4;       /* from the right, a little too far, and back */
    i = (party_frame(t, 180) + PARTY_GLOWS * 2 - 80) % PARTY_GLOWS;
    i = i < 10 ? i : i < 20 ? 20 - i : 0;
    if (i) party_sprite(PARTY_GLOW, cursor + 274, 250, 5 * i, 100, 10);
    party_sprite(PARTY_GLOW, cursor + 274, 250, 100, 100, 10);
    party_sprite(PARTY_CURSOR, cursor + 306, 275, 100, 0, 9);
    if (t < PARTY_READY || !(input & (PARTY_OK | PARTY_SKIP | PARTY_BACK))) return 0;
    if (input & PARTY_BACK) sdb.event->party.event = -1;
    else party_start(s->at, (input & PARTY_SKIP) != 0);                                      /* START: with the story once more */
    party_quiet();
    party_sound(PARTY_DECIDES);
    return 1;
}

/* steps without a word, by their story: 0 to 5 before an event, 6 to 11 after it */
static s32 party_silent(s32 story, s32 step)
{
    static const u8 silent[][2] = { { 5, 14 }, { 7, 0 }, { 9, 8 }, { 9, 37 }, { 10, 29 }, { 11, 0 }, { 11, 11 }, { 11, 23 }, { 11, 34 } };
    u32 i;
    for (i = 0; i < sizeof silent / sizeof *silent; i++) { if (silent[i][0] == story && silent[i][1] == step) return 1; LOOP_PAD(); }
    return 0;
}
static s32 party_tell(struct party_scene *s, u32 input, s32 after)
{
    static const u8 steps[2][PARTY_EVENTS] = { { 13, 30, 39, 47, 38, 41 }, { 35, 27, 35, 46, 36, 41 } };
    s32 count = steps[after][sdb.event->party.event], t = s->tick - s->moved, silent = party_silent(sdb.event->party.event + after * PARTY_EVENTS, s->at);
    if (silent) input = (input & PARTY_SKIP) | (t >= PARTY_SILENCE ? PARTY_OK : 0);
    if (input & PARTY_OK) {
        if (t < PARTY_TEXT && !silent) { s->moved = s->tick - PARTY_TEXT; t = PARTY_TEXT; }             /* the whole text at once, then the next */
        else if (s->at < count - 1) { s->at++; s->moved = s->tick; t = 0; party_sound(PARTY_PAGE); }
        else input |= PARTY_SKIP;
    }
    if (input & PARTY_SKIP) { party_quiet(); party_sound(PARTY_DECIDES); }
    party_draw(s->at, t, 0, 12);
    if (t >= PARTY_TEXT && !silent) party_draw(count, t, 1, 10);
    return (input & PARTY_SKIP) != 0;
}

/* how well an event went, of the most that its songs could bring: 0 = AAA */
static s32 party_rank(void)
{
    const struct party *p = &sdb.event->party;
    u32 brought = p->fans[0] + p->fans[1] + p->fans[2], most = 2 * party_part(p->notes);
    s32 rank = most ? 8 - (s32)(brought * 9 / most) : 7;
    return rank < 0 ? 0 : rank > 7 ? 7 : rank;
}

/* The arcade's result: the songs' fans and their sum count up, how well it went comes with a sound, and after a second the
 * sum goes over into the player's; a button ends what is counting. at: how many of its two sounds were there */
static s32 party_tally(struct party_scene *s, u32 input)
{
    const struct party *p = &sdb.event->party;
    s32 brought = p->fans[0] + p->fans[1] + p->fans[2], now, bars;
    s32 i, t = s->tick, first, second, rank, over;
    if (input && t >= PARTY_READY) {
        if (t < PARTY_READY + PARTY_COUNT) { s->tick = t = PARTY_READY + PARTY_COUNT; input = 0; }
        else if (t >= PARTY_READY + PARTY_COUNT + PARTY_PAUSE && t < PARTY_OVER) { s->tick = t = PARTY_OVER; input = 0; }
    }
    first = t < PARTY_READY ? 0 : t - PARTY_READY < PARTY_COUNT ? t - PARTY_READY : PARTY_COUNT;
    rank = t - PARTY_READY - PARTY_COUNT;
    second = rank < PARTY_PAUSE ? 0 : rank - PARTY_PAUSE < PARTY_COUNT ? rank - PARTY_PAUSE : PARTY_COUNT;
    over = t - PARTY_OVER;
    if (brought && s->tick & 1 && ((first && first < PARTY_COUNT) || (second && second < PARTY_COUNT))) party_sound(PARTY_TICKS);
    if (rank >= 0 && !s->at) { s->at = 1; party_sound(PARTY_RANKED); }
    if (over >= 0 && s->at == 1) { s->at = 2; if (p->won) party_sound(PARTY_WINS); }
    now = p->before + brought * second / PARTY_COUNT;
    if (now > PARTY_MOST) now = PARTY_MOST;
    party_draw(p->event, party_frame(t, 300), 0, 14);
    i = party_fade(t, 54, 6);
    if (i) {
        for (rank = 0; rank < PARTY_STAGES; rank++) { party_number(p->fans[rank] * first / PARTY_COUNT, 5, PARTY_SMALL, 582, 138 + 30 * rank, i, 0, 10); LOOP_PAD(); }
        party_number(second ? brought - brought * second / PARTY_COUNT : brought * first / PARTY_COUNT, 6, 0, 574, 229, i, 0, 10);
        party_number(now, 8, 0, 574, 276, i, 0, 10);
        party_number(party_left(p->event, now), 8, 0, 574, 322, i, 0, 10);
        bars = (p->before + brought) * 24 / party_needs(p->event);
        if (bars > 24) bars = 24;
        bars = bars * second / PARTY_COUNT;
        for (rank = 0; rank < bars; rank++) { party_sprite(PARTY_BARS + rank / 6, 93 + 19 * rank, 369, i, 100 - i, 10); LOOP_PAD(); }
    }
    rank = t - PARTY_READY - PARTY_COUNT;
    if (rank >= 0) party_draw(PARTY_RANK + party_rank(), rank < 266 ? rank : 30, 0, 9);
    if (p->won && over >= 0) party_draw(PARTY_WON, party_frame(over, 300), 0, 6);
    return input && over >= (p->won ? PARTY_READY : 0);
}

/* the arcade's music for a screen goes the way of the menus'; STEP UP's choice has song select's */
static void party_load_with(struct party_scene *s, const s32 *list, u32 music)
{
    const u32 *own = stepup_on() && !music ? SOUND_FILES[LIST_FILE] : sdb.event->party.music[music];
    u32 *file = SOUND_FILES[MENU_FILE], was[3], i;
    if (!own[1]) { party_load(s, list, PARTY_WITH_NONE); return; }
    for (i = 0; i < 3; i++) { was[i] = file[i]; file[i] = own[i]; LOOP_PAD(); }
    party_load(s, list, PARTY_WITH_MUSIC);
    for (i = 0; i < 3; i++) { file[i] = was[i]; LOOP_PAD(); }
}

#include "story_screens.c"
#include "stepup_screens.c"
#include "kingdom_screens.c"
#include "extra_decide.c"

s32 party_scene_begin(struct party_scene *s)
{
    static const u8 stories[PARTY_EVENTS] = { 0, 1, 0, 2, 3, 4 };
    const s32 list[3] = { PARTY_CONTAINER, story_on() && s->screen == PARTY_SELECT ? STORY_LETTERS : -1, -1 };
    const struct party *p = &sdb.event->party;
    if (kingdom_screen(s)) { kingdom_scene_begin(s); return 1; }
    if (s->screen == PARTY_DECIDE) { decide_scene_begin(s); return 1; }
    s32 file = s->screen == PARTY_SELECT ? PARTY_FILE_MENU : s->screen == PARTY_RESULT ? PARTY_FILE_RESULT : (s->screen == PARTY_BEFORE ? PARTY_FILE_BEFORE : PARTY_FILE_AFTER) + p->event;
    u32 *entry = skin_word(SKIN_ENTRIES + PARTY_CONTAINER * 16);
    if (story_on()) file = stepup_on() ? stepup_scene_begin(s) : story_scene_begin(s);
    entry[1] = p->file[file][0]; entry[2] = p->file[file][1];
    if (story_on()) {
        if (s->screen == PARTY_SELECT || s->screen == PARTY_RESULT) party_load_with(s, stepup_on() ? qpro_with(list, 1) : list, s->screen == PARTY_SELECT ? 0 : PARTY_RESULT_MUSIC);
        else party_load(s, list, PARTY_WITH_NONE);              /* its script says when there is music */
        return 1;
    }
    s->at = s->was = s->screen == PARTY_SELECT ? party_open() : 0;
    s->tick = 0; s->moved = -PARTY_TURN * (s->screen == PARTY_SELECT);
    party_load_with(s, list, s->screen == PARTY_SELECT ? 0 : s->screen == PARTY_RESULT ? PARTY_RESULT_MUSIC : 1 + stories[p->event]);
    return 1;
}

void party_scene_run(struct party_scene *s, u32 a, u32 b)
{
    s32 phase = I32(s->game + 0x2c), done;
    if (phase == 1) {
        party_input(); party_come(s);
        if (kingdom_screen(s) || s->screen == PARTY_DECIDE || stepup_on()) stepup_scene_there(s);
        else if (story_on()) story_scene_there(s);
        else if (s->screen == PARTY_RESULT) party_sound(PARTY_BEHIND);
    }
    else if (phase >= 2 && phase <= 4) {
        u32 input = party_input();
        if (phase != 3) input = 0;
        if (!kingdom_screen(s)) input &= ~PARTY_CHART;
        done = kingdom_screen(s) ? kingdom_scene_step(s, input) : s->screen == PARTY_DECIDE ? decide_scene_step(s) : stepup_on() ? stepup_scene_step(s, input) : story_on() ? story_scene_step(s, input) : s->screen == PARTY_SELECT ? party_choose(s, input) : s->screen == PARTY_RESULT ? party_tally(s, input) : party_tell(s, input, s->screen == PARTY_AFTER);
        s->tick++;
        if (done && s->screen == PARTY_RESULT) { party_quiet(); if (!story_on()) party_hush(PARTY_BEHIND); }
        if (done && phase == 3) party_go(s);
    } else if (phase == 5) {
        if (story_on() || kingdom_screen(s)) story_effects(-1);
        party_end(s, s->screen == PARTY_SELECT && sdb.event->party.event < 0 ? 0x7fffffff : 0);
    }
    party_run(s, a, b);
}

#ifndef PARTY_TEST
extern void party_begin_hook(void), party_run_hook(void);
struct party_scene *party_scene(s32 screen)
{
    static u32 table[40];
    struct party_scene *s = party_new(sizeof *s);
    u32 i;
    if (!s) return 0;
    party_base(s);
    for (i = 0; i < 40; i++) { table[i] = PARTY_PLAIN[i]; LOOP_PAD(); }
    table[15] = (u32)(unsigned long)party_begin_hook; table[17] = (u32)(unsigned long)party_run_hook;
    table[18] = PARTY_NOTHING;                                  /* it has no drawing of its own there */
    *(u32 *)s->game = (u32)(unsigned long)table;
    for (i = 0x2c; i < 0x44; i += 4) { I32(s->game + i) = 0; LOOP_PAD(); }
    s->screen = screen;
    return s;
}
#endif
