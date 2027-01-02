/* STORY's own screens (story.c has its rules, release/resort_story.py the art), scenes of party_screens.c: the choice of a level
 * and a stage, the puzzle, and the stories, which are scripts of the arcade's commands. Places, times and sounds are its
 * program's. What its clips leave to the program are callbacks here (story_fill). Included by party_screens.c. */
#define STORY_NODE 200                  /* the first of these callbacks */
enum { FILL_LEVEL, FILL_LEVEL_TEXT, FILL_CHAPTER, FILL_STAGE, FILL_BAR, FILL_CLEARED, FILL_ASKED, FILL_ALL_CLEARED, FILL_ALL, FILL_TOLD, FILL_TOLD_LIT,
       FILL_BALL, FILL_REMARK = 30, FILL_PANEL = 40, FILL_NAME = 70 };
/* sprites of the choice */
enum { STORY_DIGIT, STORY_LEVEL = 10, STORY_LEVEL_TEXT = 15, STORY_CHAPTER = 20, STORY_STAGE = 23, STORY_BALL = 29, STORY_BALL_CLOSED = 47, STORY_BAR, STORY_TOLD };
/* its animations */
#define STORY_CLIPS 96
enum { STORY_IN, STORY_PANELS_WAIT, STORY_CHANGE, STORY_FRAME_IN, STORY_FRAME_WAIT, STORY_UP, STORY_DOWN, STORY_RING, STORY_DECIDED, STORY_STAGES_OF, STORY_PLATES = STORY_STAGES_OF + STORY_CHAPTERS };
#define STORY_LETTERS 452
#define STORY_CHOICE 120                /* frames: the choice begins, */
#define STORY_SLIDE 90                  /* a chosen level moves off to the left, 30 a frame */
#define STORY_ROUND 60                  /* from where on the text of a level goes round */
#define STORY_DECIDE_LENGTH 120
#define STORY_GROWS 8                   /* the bar */
#define STORY_BAR_WIDTH 250
/* sprites and animations of the puzzle, and its times */
enum { PUZZLE_LEVEL, PUZZLE_CHAPTER = 5, PUZZLE_STAGE = 8, PUZZLE_REMARK = 14, PUZZLE_COVER = 22, PUZZLE_PICTURE };
enum { PUZZLE_IN, PUZZLE_TURN, PUZZLE_OPEN, PUZZLE_DONE = PUZZLE_OPEN + STORY_PANELS };
#define PUZZLE_LIGHTS 5                 /* frames from one panel to the next */
#define PUZZLE_WAITS 300
#define PUZZLE_TURNS 41
#define PUZZLE_SLOW 30                  /* it slows down for that long and up to twice as much more, twice */
/* its sounds in the banks (release/resort_sounds.py): 2080 a move, 1760 a level, 1600 a stage; the puzzle's own bank has 4000 and 1611 */
#define STORY_MOVES 0x10009
#define STORY_LEVEL_CHOSEN 0x1000a
#define STORY_DECIDES 3
#define STORY_BACK 0x10008
#define PUZZLE_LIGHT 0x10007
#define PUZZLE_STOPS 0x1000a
#define PUZZLE_OPENS 0x20001
#define PUZZLE_WON 0x20002
#define STORY_PAGE 0x10016
#ifndef PARTY_TEST
#define story_callback ((void (*)(u32, void (*)(void), s32))0x1354a0)
#define story_narrator (*(u32 *)0x2acc24)        /* the third file of the second bank */
#define story_bank_there (*(u32 *)0x2ad104)     /* 1 = it is in memory */
#define story_bank_busy() ((u32 (*)(void))0x13f420)()
#define story_bank_load() ((void (*)(u32, u32))0x13e3a0)(0, 0)          /* does nothing while it is busy */
#define story_stream ((void (*)(u32))0x13de70)
#define story_silence() ((void (*)(s32))0x1439a0)(0)
#define story_random(n) ((s32)ca_random(n))
#define story_effect(side) pad_select(side)
#define story_name(node) ((void (*)(const s32 *))0x1e15f0)(node)       /* the player's, in letters of container STORY_LETTERS */
#define story_style() ((s32 (*)(s32))0x1959a0)(((s32 (*)(void))0x1686f0)())        /* 0 and 1 SINGLE on either side, 2 and 3 DOUBLE, then two players */
/* what resort_story.py put behind the container's table of animations */
static const u16 *container_words(u32 number)
{
    u32 i;
    for (i = 0; i < (u32)N_CONTS; i++) {
        const u32 *c = (const u32 *)(CONTS + i * 0x228);
        if (c[0x210 / 4] == number && c[0]) return (const u16 *)(c[0x218 / 4] + 4 * c[2]);
        LOOP_PAD();
    }
    return 0;
}
extern void story_fill_hook(void);
#define story_words() container_words(PARTY_CONTAINER)
#endif
/* The game's second bank is three of its files behind each other, this one, the select music's and the narrator's, which together
 * end before the stream at 0x4a9000 */
#define STORY_BANK 2
#define STORY_BANK_SMALL 3

static struct {
    s32 phase;
    s32 text, moved, chosen, decided, bar, from;        /* the choice's: since when it shows a level's text, a level or stage, its stages, the end; its bar's length, and before */
    s32 event, open, needs, cleared, there, told, to;            /* the stage it shows and how far the player is there, counted when it changes; the bar's length for that */
    s32 left, since, slow, light, closed, turned[STORY_PANELS], opened[STORY_PANELS];       /* the puzzle's: panels to turn over; closed ones in the light's order */
    u32 owned;
    u8 order[STORY_PANELS];
    const u16 *words;                                   /* a story's */
    s32 step, began, done, over, fade, fade_frames, fade_from, clip[STORY_CLIPS];                 /* clip: since when, -1 = it is off */
} story;

static void story_draw(u32 animation, s32 x, s32 y, s32 tick, u32 after, s32 own, s32 layer)
{
    s32 params[16];
    u32 i;
    if (tick < 0) return;
    for (i = 0; i < 16; i++) { params[i] = 0; LOOP_PAD(); }
    params[0] = x; params[1] = y; params[4] = params[5] = 100; params[6] = own; params[7] = 100 - own; params[13] = layer;
    ANIMATION_DRAW(PARTY_CONTAINER, animation, tick, after, params);
}
/* a file of ours in place of one of the game's, for what reads the table at once */
static void story_file(u32 at, const u32 *file, u32 *was)
{
    u32 i;
    for (i = 0; i < 3; i++) { if (was) was[i] = SOUND_FILES[at][i]; SOUND_FILES[at][i] = file[i]; LOOP_PAD(); }
}
static void story_music(s32 n)
{
    u32 was[3];
    if (!sdb.event->party.music[n][1]) { story_silence(); return; }
    story_file(MENU_FILE, sdb.event->party.music[n], was);
    story_stream(MENU_FILE);
    story_file(MENU_FILE, was, 0);
}
/* before a scene of ours asks for its files, and when it ends (n < 0): its own effects in place of the second bank's first file,
 * and a small one in place of the narrator's, who says nothing there */
static u32 story_bank_due;
static void story_bank_step(void)
{
    if (!story_bank_due || story_bank_busy()) return;
    story_bank_due = 0;
    story_bank_load();
}
static void story_effects(s32 n)
{
    static u32 own[3], narrator;
    const u32 *file = n < 0 ? 0 : sdb.event->party.effects[n];
    if (file && !file[1]) file = 0;
    if (file && !narrator) { narrator = story_narrator; story_file(STORY_BANK, file, own); }
    else if (narrator) story_file(STORY_BANK, file ? file : own, 0);
    else return;
    story_narrator = file ? STORY_BANK_SMALL : narrator;
    if (!file) narrator = 0;
    story_bank_there = 0;
    story_bank_due = 1;
    story_bank_step();
}

static struct party_scene *story_scene;
static s32 stepup_fill(const s32 *node), kingdom_scene_fill(const s32 *node);
/* the stage that the clips are about, of a level the newest open one, and how far the player is there */
static void story_look(const struct party_scene *s)
{
    s32 level = !story.phase, event = level ? s->at * STORY_STAGES + story_open(s->at) : s->at, first, all;
    story.event = event;
    story.open = story_open(story_level(event));
    story.needs = story_needs(event); story.cleared = story_songs(event, 2); story.there = story_songs(event, 0); story.told = story_told(event);
    first = event - story_stage(event);
    all = level ? story_sum(first, STORY_STAGES, 0) : story.there;
    story.to = all ? STORY_BAR_WIDTH * (level ? story_sum(first, STORY_STAGES, 2) : story.cleared) / all : 0;
}
/* a clip's place for something of the program's: node [2] x, y, zooms, its middle, opacity, that of what is under it; [15] layer */
s32 story_fill(const s32 *node)
{
    struct party_scene *s = story_scene;
    static const short screen[4] = { 0, 0, 640, 480 };
    short part[4] = { 0, 0, 640, 480 };
    s32 what = node[0] - STORY_NODE, sprite = -1, value = -1, event, i, x = node[2] - node[6], y = node[3] - node[7];
    if (!s) return 0;
    if (kingdom_screen(s)) return kingdom_scene_fill(node);
    if (stepup_on()) return stepup_fill(node);
    if (s->screen == PARTY_RESULT) {
        event = sdb.event->party.event;
        if (what >= FILL_PANEL) { if (!(story.owned >> (what - FILL_PANEL) & 1)) sprite = PUZZLE_COVER; }
        else if (what == FILL_REMARK) sprite = PUZZLE_REMARK + story_rank();
        else if (what == FILL_LEVEL) sprite = PUZZLE_LEVEL + story_level(event);
        else if (what == FILL_CHAPTER) sprite = PUZZLE_CHAPTER + story_stage(event) / 6;
        else if (what == FILL_STAGE) sprite = PUZZLE_STAGE + story_stage(event) % 6;
    } else {
        event = story.event;
        if (what >= FILL_NAME) { story_name(node); return 0; }
        if (what >= FILL_BALL) sprite = what - FILL_BALL <= story.open ? STORY_BALL + what - FILL_BALL : STORY_BALL_CLOSED;
        else switch (what) {
        case FILL_LEVEL: sprite = STORY_LEVEL + story_level(event); break;
        case FILL_LEVEL_TEXT: sprite = STORY_LEVEL_TEXT + story_level(event); break;
        case FILL_CHAPTER: sprite = STORY_CHAPTER + story_stage(event) / 6; break;
        case FILL_STAGE: sprite = STORY_STAGE + story_stage(event) % 6; break;
        case FILL_BAR: sprite = STORY_BAR; part[2] = x + story.bar; break;
        case FILL_CLEARED: value = story.cleared < story.needs ? story.cleared : story.needs; break;
        case FILL_ASKED: value = story.needs; break;
        case FILL_ALL_CLEARED: value = story.cleared; break;
        case FILL_ALL: value = story.there; break;
        case FILL_TOLD: case FILL_TOLD_LIT: if (story.told) sprite = STORY_TOLD + what - FILL_TOLD; break;
        }
    }
    if (value >= 0) {
        for (i = 0; i < 2; i++, value /= 10) {
            if (!i || value) BADGE_DRAW_AT(PARTY_SPRITE(STORY_DIGIT + value % 10), x + 12 - 12 * i, y, 100, 100, 0, 0, node[8], node[9], 2, screen, node[15]);
            LOOP_PAD();
        }
    } else if (sprite >= 0 && part[2] > 0) BADGE_DRAW_AT(PARTY_SPRITE(sprite), node[2], node[3], node[4], node[5], node[6], node[7], node[8], node[9], 2, part, node[15]);
    return 0;
}

/* The choice. Its bar is what was cleared of the level's songs, or of the stage's. */
static void story_move(struct party_scene *s, s32 at, u32 sound)
{
    if (at == s->at) return;
    s->at = at; story.moved = s->tick; story.from = story.bar;
    story_look(s);
    party_sound(sound);
}
static s32 story_choose(struct party_scene *s, u32 input)
{
    static const short ring[STORY_CHAPTERS][4] = { { 282, 0, 189, 0 }, { 292, 20, 169, 52 }, { 297, 15, 139, 50 } };       /* x, y and what a chapter adds; 47 a stage */
    static const u8 plates[8] = { 0, 2, 3, 3, 1, 1, 1, 1 };                  /* resort_screens.bars: 1P, both, 2P, DOUBLE */
    s32 t = s->tick, wait = t - STORY_CHOICE, turn = (input & PARTY_RIGHT ? 1 : 0) - (input & PARTY_LEFT ? 1 : 0);
    s32 level = story_level(story.event), open = story.open, stage, x, y;
    if (wait < 0 || story.phase == 1 || story.decided) input = 0;
    if (input & PARTY_BACK) {
        sdb.event->party.event = -1;
        party_quiet(); party_sound(STORY_BACK);
        return 1;
    }
    if (story.phase == 1 && t - story.chosen >= STORY_SLIDE) story.phase = 2;
    if (!story.phase && input & PARTY_OK) {
        story.phase = 1; story.chosen = t; story_last = level;
        s->at = -1;
        story_move(s, story.event, STORY_LEVEL_CHOSEN);
    } else if (!story.phase && input && level + turn >= 0 && level + turn < STORY_LEVELS && turn) {
        story_move(s, level + turn, STORY_MOVES);
        level = s->at; open = story.open; story.text = t;
    } else if (story.phase == 2 && input & PARTY_OK) {
        story.decided = t;
        party_start(s->at, story_effect(0) || story_effect(1));
        party_quiet(); party_sound(STORY_DECIDES);
    } else if (story.phase == 2 && input && turn) story_move(s, level * STORY_STAGES + (story_stage(s->at) + turn + open + 1) % (open + 1), STORY_MOVES);
    story.bar = t - story.moved < STORY_GROWS ? story.from + (story.to - story.from) * (t - story.moved) / STORY_GROWS : story.to;

    story_draw(STORY_PLATES + plates[story_style() & 7], 0, 0, t, 0, 100, 8);
    story_draw(STORY_IN, 0, 0, t, 0, 100, 14);
    if (story.phase < 2) {
        x = story.phase ? -30 * (t - story.chosen) : 0; y = 62 * level;
        if (wait >= 0) story_draw(STORY_CHANGE, x, 0, t - story.text, 0, 100, 13);
        story_draw(STORY_PANELS_WAIT, x, 0, t, 0, 100, 12);
        if (wait < 0) story_draw(STORY_FRAME_IN, 0, y, t, 0, 100, 11);
        else story_draw(STORY_FRAME_WAIT, x + 341, 79 + y, wait, 1, 100, 11);
        if (wait >= 0 && !story.phase && level) story_draw(STORY_UP, 0, 0, wait, 1, 100, 10);
        if (wait >= 0 && !story.phase && level < STORY_LEVELS - 1) story_draw(STORY_DOWN, 0, 0, wait, 1, 100, 10);
    }
    if (story.phase) {
        const short *place = ring[open / 6];
        stage = story_stage(s->at);
        story_draw(STORY_STAGES_OF + open / 6, 0, 0, t - story.chosen, 0, 100, 10);
        if (story.phase == 2) story_draw(STORY_RING, place[0] + 47 * (stage % 6) - place[1] * (stage / 6), place[2] + place[3] * (stage / 6), t - story.chosen - STORY_SLIDE, 1, 100, 9);
    }
    if (!story.decided) return 0;
    story_draw(STORY_DECIDED, 0, 0, t - story.decided, 0x10, 100, 7);
    return t - story.decided >= STORY_DECIDE_LENGTH;
}

/* The puzzle: a light runs over the panels that are still closed until a button or five seconds stop it, slows down, and the
 * panel at which it ends is turned over; so once for every panel that the songs have brought. */
enum { PUZZLE_NEXT, PUZZLE_RUNS, PUZZLE_SLOWS, PUZZLE_ENDS, PUZZLE_OVER };
static void puzzle_phase(s32 phase, s32 t)
{
    story.phase = phase; story.since = t;
    story.slow = PUZZLE_SLOW + story_random(PUZZLE_SLOW * 2);
}
static void puzzle_light(s32 t)
{
    story.turned[story.order[story.light]] = t;
    story.light = (story.light + 1) % story.closed;
    party_sound(PUZZLE_LIGHT);
}
static void puzzle_next(s32 t)
{
    /* the ways of the light over them, one is as likely as another */
    static const u8 ways[3][STORY_PANELS] = {
        { 0, 1, 2, 3, 4, 9, 14, 19, 24, 23, 22, 21, 20, 15, 10, 5, 6, 7, 8, 13, 18, 17, 16, 11, 12 },
        { 0, 1, 2, 3, 4, 9, 8, 7, 6, 5, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 24, 23, 22, 21, 20 },
        { 0, 5, 10, 15, 20, 21, 16, 11, 6, 1, 2, 7, 12, 17, 22, 23, 18, 13, 8, 3, 4, 9, 14, 19, 24 }
    };
    const u8 *way = ways[story_random(3)];
    s32 i;
    story.closed = story.light = 0;
    for (i = 0; i < STORY_PANELS; i++) { if (!(story.owned >> way[i] & 1)) story.order[story.closed++] = way[i]; LOOP_PAD(); }
    puzzle_phase(story.left > 0 && story.closed ? PUZZLE_RUNS : PUZZLE_OVER, t);
    if (!story.closed) party_sound(PUZZLE_WON);
}
static s32 story_puzzle_step(struct party_scene *s, u32 input)
{
    s32 t = s->tick, at = t - story.since, i, pitch;
    input &= PARTY_OK | PARTY_SKIP | PARTY_BACK;
    if (story.phase == PUZZLE_NEXT) { if (t > STORY_CHOICE) puzzle_next(t + 1); }
    else if (story.phase == PUZZLE_RUNS) {
        if (at % PUZZLE_LIGHTS == 0) puzzle_light(t);
        if (input || at > PUZZLE_WAITS || story.closed == 1) { party_sound(PUZZLE_STOPS); puzzle_phase(PUZZLE_SLOWS, t + 1); }
    } else if (story.phase == PUZZLE_SLOWS) {
        pitch = at - story.slow + 60;
        if (at >= story.slow) puzzle_phase(PUZZLE_ENDS, t + 1);
        else if (at % (pitch < PUZZLE_LIGHTS ? PUZZLE_LIGHTS : pitch) == 0) puzzle_light(t);
    } else if (story.phase == PUZZLE_ENDS) {
        i = story.order[(story.light + story.closed - 1) % story.closed];
        if (at < story.slow) { if (at % 60 == 0) puzzle_light(t); }
        else if (t - story.turned[i] >= PUZZLE_TURNS - 1) {
            const struct party *p = &sdb.event->party;
            story.owned |= 1u << i; story.opened[i] = t; story.turned[i] = -1; story.left--;
            story_put(story_puzzle(story_level(p->event), story_stage(p->event) / 6), STORY_PANELS, story.owned);
            party_sound(PUZZLE_OPENS);
            puzzle_next(t + 1);
        }
    }
    at = t - story.since;
    story_draw(PUZZLE_IN, 0, 0, t, 0, 100, 14);
    for (i = 0; i < STORY_PANELS; i++) {
        s32 turned = story.turned[i] < 0 ? -1 : t - story.turned[i], opened = story.opened[i] < 0 ? -1 : t - story.opened[i];
        if (turned >= 0 && turned < PUZZLE_TURNS) story_draw(PUZZLE_TURN, 347 + 52 * (i % 5), 80 + 69 * (i / 5), turned, 0, 100, 11);
        if (opened >= 0) story_draw(PUZZLE_OPEN + i, 0, 0, opened, 0, 100, 10);
        LOOP_PAD();
    }
    if (story.phase != PUZZLE_OVER || at < 0) return 0;
    if (!story.closed) story_draw(PUZZLE_DONE, 0, 0, at, 0, 100, 12);
    return input || at > PUZZLE_WAITS;
}

/* A story. Its words: 1 + the layers' first animations (people, frame, window, names), then the script: a mark, how many steps,
 * where each begins; a step: the frame in which it is finished, what it is, its speaker's animation, its commands. */
enum { TALE_PEOPLE, TALE_FRAME, TALE_WINDOW, TALE_LAST, TALE_HEAD };
enum { STEP_DONE, STEP_FLAGS, STEP_SPEAKER, STEP_BODY };
enum { STEP_NEXT = 1, STEP_HELD = 2, STEP_END = 4 };
enum { TALE_PLAY = 1, TALE_STOP, TALE_TEXT, TALE_EFFECT, TALE_MUSIC, TALE_QUIET, TALE_FADE };
#define TALE_MARK 0x5453
#define TALE_BLANK 0x3ff
#define TALE_NOBODY 0xffff
#define TALE_WAITS 180                  /* frames after a finished step, and after its beginning, in which the next one comes by itself */
#define TALE_LONGEST 360
#define TALE_LINE 51                    /* frames from one line to the next, which is uncovered 10 pixels a frame */
#define TALE_STEPS() (story.words[TALE_HEAD + 1])
#define tale_step(n) (story.words + TALE_HEAD + story.words[TALE_HEAD + 2 + (n)])

static void tale_begin(s32 step, s32 t)
{
    const u16 *w = tale_step(step) + STEP_BODY;
    story.step = step; story.began = t; story.done = tale_step(step)[STEP_DONE];
    while (*w) {
        switch (*w) {
        case TALE_PLAY: if (w[1] < STORY_CLIPS && story.clip[w[1]] < 0) story.clip[w[1]] = t; w += 2; break;
        case TALE_STOP: if (w[1] < STORY_CLIPS) story.clip[w[1]] = -1; w += 2; break;
        case TALE_TEXT: w += 3 + w[2]; break;
        case TALE_EFFECT: party_sound(0x20000 | w[1]); w += 2; break;
        case TALE_MUSIC: story_music(w[1]); w += 2; break;
        case TALE_QUIET: story_silence(); w++; break;
        case TALE_FADE: story.fade = w[1]; story.fade_frames = w[2]; story.fade_from = t; w += 3; break;
        default: return;
        }
        LOOP_PAD();
    }
}
static void tale_line(const u16 *letter, u32 n, s32 y, s32 shown)
{
    short part[4] = { 91, 0, 0, 480 };
    s32 x = 93;
    part[2] = 93 + 10 * shown;
    for (; n-- && x < part[2]; letter++) {
        if ((*letter & TALE_BLANK) != TALE_BLANK) BADGE_DRAW_AT(PARTY_SPRITE(*letter & TALE_BLANK), x - 2, y - 2, 100, 100, 0, 0, 100, 0, 2, part, 9);
        x += *letter >> 10;
        LOOP_PAD();
    }
}
static s32 story_tell(struct party_scene *s, u32 input)
{
    const u16 *step, *w;
    s32 t = s->tick, at, flags, i, own, last;
    if (!story.words) return 1;
    if (!t) tale_begin(0, 0);                                   /* not as soon as it is loaded: the scene still ends the music of the one before */
    step = tale_step(story.step); flags = step[STEP_FLAGS]; at = t - story.began;
    input = story.over || flags & STEP_HELD ? 0 : input & (PARTY_OK | PARTY_SKIP);
    if (story.over) ;
    else if (input & PARTY_SKIP || (at >= story.done && flags & STEP_END)) { story.over = 1; party_quiet(); }
    else if (at >= story.done ? flags & STEP_NEXT || input || at > story.done + TALE_WAITS || at > TALE_LONGEST : at > TALE_LONGEST) {
        if (input) party_sound(STORY_PAGE);
        if (story.step + 1 < TALE_STEPS()) tale_begin(story.step + 1, t);
        else story.over = 1;
    } else if (input && at < story.done) {                      /* all of it at once */
        party_sound(STORY_PAGE);
        story.began = t - story.done; story.fade_from -= story.done;
    }
    step = tale_step(story.step); at = t - story.began;
    last = story.words[TALE_LAST];                              /* the sign to go on, black, white */
    for (i = 0; i < last && i < STORY_CLIPS; i++) {
        if (story.clip[i] >= 0) story_draw(i, 0, 0, t - story.clip[i], 0x10, 100, 14 - (i >= story.words[TALE_PEOPLE]) - (i >= story.words[TALE_FRAME]) - (i >= story.words[TALE_WINDOW]));
        LOOP_PAD();
    }
    if (step[STEP_SPEAKER] != TALE_NOBODY) story_draw(step[STEP_SPEAKER], 0, 0, at, 0x10, 100, 10);
    for (w = step + STEP_BODY, i = 0; *w;) {
        if (*w == TALE_TEXT) {
            s32 shown = at - TALE_LINE * w[1];
            if (shown > 0) tale_line(w + 3, w[2], 307 + 32 * w[1], shown > 50 ? 55 : shown);
            i = 1; w += 3 + w[2];
        } else w += *w == TALE_QUIET ? 1 : *w == TALE_FADE ? 3 : 2;
        LOOP_PAD();
    }
    if (i && at >= story.done) story_draw(last, 0, 0, at - story.done, 1, 100, 9);
    if (story.fade >= 0) {                                      /* 0 from black, 1 to black, 2 and 3 white */
        own = story.fade_frames ? (t - story.fade_from) * 100 / story.fade_frames : 100;
        own = own > 100 ? 100 : own;
        if (!(story.fade & 1)) own = 100 - own;
        if (own > 0) story_draw(last + 1 + (story.fade >> 1), 0, 0, 0, 1, own, 8);
    }
    return story.over;
}

/* before one of these scenes asks for its container, with its number in party.file, and once it is there */
static s32 story_scene_begin(struct party_scene *s)
{
    const struct party *p = &sdb.event->party;
    s32 stage = p->event < 0 ? 0 : story_stage(p->event), i, tale = stage + (s->screen == PARTY_AFTER ? STORY_TALES : 0);
    for (i = 0; i < (s32)(sizeof story / 4); i++) { ((s32 *)&story)[i] = 0; LOOP_PAD(); }
    s->at = s->was = s->tick = s->moved = 0;
    story_scene = s;
    if (s->screen == PARTY_SELECT) {
        s->at = story_last < STORY_LEVELS ? story_last : 0;
        story.text = STORY_CHOICE - STORY_ROUND; story.moved = -STORY_GROWS;
        story_look(s);
        return 0;
    }
    story_effects(s->screen == PARTY_RESULT ? 0 : 1 + tale);
    if (s->screen == PARTY_RESULT) {
        story.owned = story_bits(story_puzzle(story_level(p->event), stage / 6), STORY_PANELS);
        story.left = story_new_panels(story_level(p->event), stage / 6);
        for (i = 0; i < STORY_PANELS; i++) { story.turned[i] = story.opened[i] = -1; LOOP_PAD(); }
        return 1 + story_level(p->event) * STORY_CHAPTERS + stage / 6;
    }
    return 1 + STORY_PUZZLES + tale;
}
static void story_scene_there(struct party_scene *s)
{
    s32 i;
    story_callback(PARTY_CONTAINER, story_fill_hook, 0);
    if (s->screen == PARTY_SELECT || s->screen == PARTY_RESULT) return;
    for (i = 0; i < STORY_CLIPS; i++) { story.clip[i] = -1; LOOP_PAD(); }
    story.fade = -1;
    story.words = story_words();
    if (story.words && story.words[TALE_HEAD] != TALE_MARK) story.words = 0;
}
static s32 story_scene_step(struct party_scene *s, u32 input)
{
    return s->screen == PARTY_SELECT ? story_choose(s, input) : s->screen == PARTY_RESULT ? story_puzzle_step(s, input) : story_tell(s, input);
}
