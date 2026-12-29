/* PARTY MODE's own screens (party.c has its rules, release/sirius_party.py the art): the choice of an event, the story before
 * and after it, and what it brought. They are scenes like the game's: an object made on the game's heap, whose table of functions
 * is that of its plainest scene with three of ours in it. Each has one container, in place of that of the gallery's first
 * picture, which the gallery loads anew itself. Included by songdb.c. */
#define PARTY_CONTAINER GALLERY_FIRST
#define PARTY_SPRITE(n) (PARTY_CONTAINER << 16 | (n))
enum { PARTY_FILE_MENU, PARTY_FILE_RESULT, PARTY_FILE_BEFORE, PARTY_FILE_AFTER = PARTY_FILE_BEFORE + PARTY_EVENTS };
enum { PARTY_CLOSED = 10, PARTY_GLOW, PARTY_CURSOR, PARTY_BARS = 10 };                      /* sprites after the ten digits, of the choice and of the result */
enum { PARTY_RANK = PARTY_EVENTS, PARTY_WON = PARTY_RANK + 8 };                             /* the result's animations after each event's */
#define PARTY_TURN 8                    /* frames of the cursor from one event to the next */
#define PARTY_COUNT 160                 /* and in which the result counts */
#define PARTY_READY 60                  /* the screens have come in; from here they go round */
#define PARTY_TEXT 90                   /* a step's text is all there */
#define PARTY_SILENCE 60                /* a step without one goes on */
#define PARTY_START 0x800
enum { PARTY_LEFT = 1, PARTY_RIGHT = 2, PARTY_OK = 4, PARTY_BACK = 8, PARTY_SKIP = 16 };
struct party_scene {
    u8 game[0x44];                      /* +0x2c what it does: 0 loading, 1 loaded, 2 coming, 3 there, 4 going, 5 gone; +0x34 frames of that */
    s32 screen, tick, at, was, moved;   /* at: the event, or the story's step */
};
#ifndef PARTY_TEST
#define party_input_raw(side) menu_raw(side)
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
#endif
#define PARTY_MOVES 0x10001
#define PARTY_DECIDES 0x1000d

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
/* the arcade's digits, 17 apart at their size, the last one ending at x */
static void party_number(u32 value, s32 x, s32 y, s32 zoom, s32 own, s32 layer)
{
    do { x -= (17 * zoom + 50) / 100; party_sized(value % 10, x, y, zoom, own, 100 - own, layer); value /= 10; LOOP_PAD(); } while (value);
}
/* a screen's frame: once through its coming, then round and round */
static s32 party_frame(s32 tick, s32 length) { return tick < length ? tick : PARTY_READY + (tick - PARTY_READY) % (length - PARTY_READY); }
static s32 party_fade(s32 tick, s32 from, s32 frames) { return tick <= from ? 0 : tick >= from + frames ? 100 : (tick - from) * 100 / frames; }

static u32 party_input(void)
{
    static u32 held;
    u32 side, now = 0, pressed;
    for (side = 0; side < 2; side++) {
        u32 scheme = menu_scheme(side), keys = fs_keys(side), raw = party_input_raw(side);
        if (raw & PARTY_START) now |= PARTY_SKIP;
        if (pad_ccw(side)) now |= PARTY_LEFT;
        if (pad_cw(side)) now |= PARTY_RIGHT;
        if (scheme == 1 || scheme == 3 || scheme == 4) {
            u32 to = menu_navigation(side);
            now |= (to & (MENU_LEFT | MENU_UP) ? PARTY_LEFT : 0) | (to & (MENU_RIGHT | MENU_DOWN) ? PARTY_RIGHT : 0) | (to & MENU_OK ? PARTY_OK : 0) | (to & MENU_BACK ? PARTY_BACK : 0);
        } else now |= (keys & 0x55 ? PARTY_OK : 0) | (keys & 0x2a ? PARTY_BACK : 0);           /* white keys, black keys */
        LOOP_PAD();
    }
    pressed = now & ~held; held = now;
    return pressed;
}

static u32 party_left(s32 event, u32 fans) { return fans < party_needs(event) ? party_needs(event) - fans : 0; }

static s32 party_choose(struct party_scene *s, u32 input)
{
    s32 i, open = party_open(), t = s->tick, slid = t - s->moved < PARTY_TURN ? t - s->moved : PARTY_TURN;
    s32 cursor = 358 + s->was * 48 + (s->at - s->was) * 48 * slid / PARTY_TURN, own = party_fade(t, 58, 2);
    if (t >= PARTY_READY) {
        i = s->at + (input & PARTY_RIGHT ? 1 : 0) - (input & PARTY_LEFT ? 1 : 0);
        if (i >= 0 && i <= open && i != s->at) { s->was = s->at; s->at = i; s->moved = t; party_sound(PARTY_MOVES); }
    }
    party_draw(0, party_frame(t, 180), 0, 14);
    party_draw(1 + s->at, party_frame(t, 180), 0, 12);
    if (!own) return 0;
    party_number(party_left(s->at, party_fans()), 440, 175, 100, own, 10);
    party_number(party_fans(), 440, 227, 100, own, 10);
    for (i = open + 1; i < PARTY_EVENTS; i++) { party_sprite(PARTY_CLOSED, 333 + i * 48, 286, own, 100 - own, 10); LOOP_PAD(); }
    i = t % 60 < 30 ? t % 60 : 60 - t % 60;
    party_sprite(PARTY_GLOW, cursor - 60, 250, own * (40 + i) / 100, 100, 10);
    party_sprite(PARTY_CURSOR, cursor - 28, 275, own, 100 - own, 9);
    if (t < PARTY_READY || !(input & (PARTY_OK | PARTY_SKIP | PARTY_BACK))) return 0;
    if (input & PARTY_BACK) sdb.event->party.event = -1;
    else party_start(s->at, (input & PARTY_SKIP) != 0);                                      /* START: with the story once more */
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
        else if (s->at < count - 1) { s->at++; s->moved = s->tick; t = 0; party_sound(PARTY_MOVES); }
        else input |= PARTY_SKIP;
    }
    party_draw(s->at, t, 0, 12);
    if (t >= PARTY_TEXT && !silent) party_draw(count, t, 1, 10);
    return (input & PARTY_SKIP) != 0;
}

/* how well an event went, of the most that its songs could bring: 0 = AAA */
static s32 party_rank(void)
{
    const struct party *p = &sdb.event->party;
    u32 brought = p->fans[0] + p->fans[1] + p->fans[2], most = p->most;
    s32 rank = most ? 8 - (s32)(brought * 9 / most) : 7;
    return rank < 0 ? 0 : rank > 7 ? 7 : rank;
}

static s32 party_tally(struct party_scene *s, u32 input)
{
    const struct party *p = &sdb.event->party;
    s32 i, t = s->tick, own = party_fade(t, 54, 6), done;
    u32 brought = p->fans[0] + p->fans[1] + p->fans[2], in, now, bars;
    if (input && t < PARTY_READY + PARTY_COUNT * 2) { s->tick = t = PARTY_READY + PARTY_COUNT * 2; input = 0; }        /* all of it at once */
    in = t < PARTY_READY ? 0 : t < PARTY_READY + PARTY_COUNT ? brought * (t - PARTY_READY) / PARTY_COUNT : brought;     /* the songs' together */
    done = t - PARTY_READY - PARTY_COUNT;
    now = p->before + (done <= 0 ? 0 : done < PARTY_COUNT ? brought * done / PARTY_COUNT : brought);                    /* then into the player's */
    if (now > PARTY_MOST) now = PARTY_MOST;
    party_draw(p->event, party_frame(t, 300), 0, 14);
    if (own) {
        for (i = 0; i < PARTY_STAGES; i++) { party_number(p->fans[i], 580, 133 + 30 * i, 80, own, 10); LOOP_PAD(); }
        party_number(in, 574, 229, 100, own, 10);
        party_number(now, 574, 276, 100, own, 10);
        party_number(party_left(p->event, now), 574, 322, 100, own, 10);
        bars = now >= party_needs(p->event) ? 24 : now * 24 / party_needs(p->event);
        for (i = 0; i < (s32)bars; i++) { party_sprite(PARTY_BARS + i / 6, 93 + 19 * i, 369, own, 100 - own, 10); LOOP_PAD(); }
    }
    if (t >= PARTY_READY + PARTY_COUNT) party_draw(PARTY_RANK + party_rank(), t - PARTY_READY - PARTY_COUNT < 266 ? t - PARTY_READY - PARTY_COUNT : 30, 0, 9);
    if (p->won && done >= PARTY_COUNT) party_draw(PARTY_WON, party_frame(done - PARTY_COUNT, 300), 0, 6);
    return input && done >= PARTY_COUNT + (p->won ? PARTY_READY : 0);
}

s32 party_scene_begin(struct party_scene *s)
{
    const s32 list[2] = { PARTY_CONTAINER, -1 };
    const struct party *p = &sdb.event->party;
    s32 file = s->screen == PARTY_SELECT ? PARTY_FILE_MENU : s->screen == PARTY_RESULT ? PARTY_FILE_RESULT : (s->screen == PARTY_BEFORE ? PARTY_FILE_BEFORE : PARTY_FILE_AFTER) + p->event;
    u32 *entry = skin_word(SKIN_ENTRIES + PARTY_CONTAINER * 16);
    entry[1] = p->file[file][0]; entry[2] = p->file[file][1];
    s->at = s->was = s->screen == PARTY_SELECT ? party_open() : 0;
    s->tick = 0; s->moved = -PARTY_TURN * (s->screen == PARTY_SELECT);
    party_load(s, list, 0x2e);
    return 1;
}

void party_scene_run(struct party_scene *s, u32 a, u32 b)
{
    s32 phase = I32(s->game + 0x2c), done;
    if (phase == 1) { party_input(); party_come(s); }
    else if (phase >= 2 && phase <= 4) {
        u32 input = party_input();
        if (phase != 3) input = 0;
        done = s->screen == PARTY_SELECT ? party_choose(s, input) : s->screen == PARTY_RESULT ? party_tally(s, input) : party_tell(s, input, s->screen == PARTY_AFTER);
        s->tick++;
        if (done) party_go(s);
    } else if (phase == 5) party_end(s, s->screen == PARTY_SELECT && sdb.event->party.event < 0 ? 0x7fffffff : 0);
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
