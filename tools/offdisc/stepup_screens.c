/* STEP UP's own screens (stepup.c has its rules, release/lincle_stepup.py the art), scenes of party_screens.c: the choice of a
 * level before the road, and how far three songs have led. The road is one long picture that goes by under the player's figure.
 * Places, times and sounds are the arcade's program's. The arcade's list has a folder for every month so far; ours is one list,
 * so an older month is chosen here, after the level. Included by party_screens.c. */
enum { WAY_PLACE, WAY_PLACE_WAS, WAY_MONTH, WAY_MONTH_WAS, WAY_LEVEL, WAY_LEVEL_WAS, WAY_TEXT, WAY_TEXT_WAS, WAY_SMALL, WAY_PASS = WAY_SMALL + STEPUP_LEVELS, WAY_GAUGE = WAY_PASS + 3 };  /* callbacks, from STORY_NODE on */
/* sprites; animations */
enum { ROAD_PLACE, ROAD_MONTH = ROAD_PLACE + STEPUP_GOAL + 1, ROAD_LEVEL = ROAD_MONTH + STEPUP_MONTHS, ROAD_TEXT = ROAD_LEVEL + STEPUP_LEVELS,
       ROAD_SMALL = ROAD_TEXT + STEPUP_LEVELS, ROAD_PLAYER = ROAD_SMALL + STEPUP_LEVELS, ROAD_MARK, ROAD_LINE, ROAD_PASS };
enum { ROAD_GROUND, ROAD_SEASON, ROAD_PATH = ROAD_SEASON + 5, ROAD_FRAME = ROAD_PATH + 10, ROAD_NAMES, ROAD_NAMES_SAME, ROAD_NAMES_NEW, ROAD_PASSES, ROAD_OWN,
       ROAD_BAND = ROAD_OWN, ROAD_LIGHT, ROAD_BAND_TURNS, ROAD_LIGHT_TURNS, ROAD_BAND_GOES, ROAD_LIGHT_GOES, ROAD_INTRO,    /* the choice's */
       ROAD_NEXT = ROAD_OWN, ROAD_GOAL, ROAD_PRIZE };                       /* the result's */
#define ROAD_READY 30                   /* frames: a phase takes no button before */
#define ROAD_DECIDES 46
#define ROAD_FIRST 90                   /* the first step begins after a level was chosen */
#define ROAD_WALKS 90
#define ROAD_BROWSES 24                 /* ours: to another month */
#define ROAD_RESULT 140
#define ROAD_WAITS 300
#define ROAD_REACH 160                  /* how far a picture of the road may stand out of its piece of 640 */
#define ROAD_FALLS 15                   /* pictures of the season at the goal */
#define ROAD_MOVES 0x10009
#define ROAD_CHOSEN 0x1000a
#define ROAD_PASSED 0x20001
#define ROAD_ARRIVES 0x20002
#define ROAD_AT_GOAL 0x20003
enum { PHASE_INTRO, PHASE_LEVEL, PHASE_DECIDED, PHASE_FIRST, PHASE_MONTH, PHASE_RESULT, PHASE_PASSED, PHASE_WALK, PHASE_GOAL, PHASE_PRIZE, PHASE_END, PHASE_GONE };

#ifndef PARTY_TEST
#define ANIMATION_OF (*(u32 *)0x2ad034)  /* the container of the animation being drawn */
#endif
static struct {
    s32 phase, since;                   /* the scene's */
    s32 level, level_was, turned;       /* turned: since when, -1 = never */
    s32 month, place, place_was, walked, length;        /* walked: since when the road goes by, -1 = it stands */
    s32 passes, passes_was, prize;      /* prize: parts for the Qpro were won */
    short fall[ROAD_FALLS][3];          /* at the goal: x, y, frames */
} way;

static void way_phase(const struct party_scene *s, s32 phase) { way.phase = phase; way.since = s->tick; }
/* sine of 0 .. 90 degrees, of 1000 */
static s32 way_sine(s32 degrees) { s32 n = degrees * (180 - degrees); return 4000 * n / (40500 - n); }
/* how far the road has gone by, of 1000 */
static s32 way_gone(const struct party_scene *s)
{
    s32 at = way.walked < 0 ? way.length : s->tick - way.walked;
    return at >= way.length ? 1000 : way_sine(at * 90 / way.length);
}
static s32 way_between(s32 was, s32 now, s32 gone) { return was + (now - was) * gone / 1000; }
static void way_walk(const struct party_scene *s, s32 place, s32 length)
{
    s32 i;
    way.place_was = way.place; way.place = place; way.walked = s->tick; way.length = length;
    for (i = 0; place == STEPUP_GOAL && i < ROAD_FALLS; i++) {
        way.fall[i][0] = story_random(60) - 30; way.fall[i][1] = story_random(60) - 30; way.fall[i][2] = story_random(240);
        LOOP_PAD();
    }
}
static s32 way_season(s32 place)
{
    static const u8 season[STEPUP_MONTHS] = { 0, 1, 1, 2, 2, 3, 3, 3, 4, 4, 4, 0 };
    return season[stepup_month(place)];
}

/* a clip's place for something of the program's, as story_fill */
static s32 stepup_fill(const s32 *node)
{
    static const u8 what_of[] = { ROAD_PLACE, ROAD_PLACE, ROAD_MONTH, ROAD_MONTH, ROAD_LEVEL, ROAD_LEVEL, ROAD_TEXT, ROAD_TEXT };
    short part[4] = { 0, 0, 640, 480 };
    s32 what = node[0] - STORY_NODE, sprite = -1, own = node[8], gone = way_gone(story_scene), i;
    if (what < WAY_SMALL) {
        const s32 value[] = { way.place, way.place_was, stepup_month(way.place), stepup_month(way.place_was), way.level, way.level_was, way.level, way.level_was };
        sprite = what_of[what] + value[what];
    } else if (what < WAY_PASS) { if (what - WAY_SMALL != way.level) sprite = ROAD_SMALL + what - WAY_SMALL; }
    else if (what < WAY_GAUGE) {                                /* those before go in the first half of the way, those that stay come in the other */
        i = gone * 2 - 1000;
        if (what - WAY_PASS < (i < 0 ? way.passes_was : way.passes)) sprite = ROAD_PASS;
        own = own * (i < 0 ? -i : i) / 1000;
    } else { sprite = ROAD_LINE; part[0] = 607 - way_between(way.place_was, way.place, gone) * 539 / 55; }
    if (sprite >= 0) BADGE_DRAW_AT(PARTY_SPRITE(sprite), node[2], node[3], node[4], node[5], node[6], node[7], own, own < node[8] ? 100 - own : node[9], 2, part, node[15]);
    return 0;
}

/* who walks: the player's Qpro, or the figure that the arcade has without one. x, y: its middle; again: this frame has shown it before */
static void way_player(s32 x, s32 y, s32 own, s32 again, s32 layer)
{
    s32 tick = qpro_moves[0].tick, motion = qpro_moves[0].motion;
    if (!qpro_loaded()) { party_sprite(ROAD_PLAYER, x - 34, y - 60, own, 100 - own, layer); return; }
    qpro_draw(0, x - QPRO_WIDTH / 2, y - QPRO_HEIGHT / 2, 100, 0, (QPRO_PLAIN & 0xffffff) | (u32)(own * 128 / 100) << 24, layer);
    if (again) { qpro_moves[0].tick = tick; qpro_moves[0].motion = motion; }
}
/* the road with the season that it has there, and who walks on it: from front to back. behind: the layer for all of it, 0 = a scene of ours */
#define way_layer(n) (behind ? behind : (n))
static void way_draw(const struct party_scene *s, s32 behind)
{
    const u16 *at = story_words();
    s32 t = s->tick, gone = way_gone(s), standing = way.walked < 0 || gone == 1000, own, rise, i;
    s32 season = way_season(standing ? way.place : way.place_was);
    if (!behind) story_draw(ROAD_FRAME, 0, 0, t, 0, 100, 8);
    if (!behind && t >= 120) party_sprite(ROAD_MARK, 607 - way_between(way.place_was, way.place, gone) * 539 / 55 - 5, 369, 100, 0, 7);
    if (way.walked < 0) story_draw(ROAD_NAMES, 0, 0, t, 0x10, 100, way_layer(9));
    else story_draw(stepup_month(way.place_was) == stepup_month(way.place) ? ROAD_NAMES_SAME : ROAD_NAMES_NEW, 0, 0, t - way.walked, 0x10, 100, 9);
    story_draw(ROAD_PASSES, 0, 0, t, 0x10, 100, way_layer(10));
    if (t >= 100) {
        own = t < 112 ? (t - 100) * 100 / 12 : 100;
        rise = t < 112 ? (t - 100) * 10 / 12 : t < 116 ? 10 - (t - 112) : t < 120 ? 6 + t - 116 : 10;
        way_player(320, 230 + rise, own, 0, way_layer(11));
    }
    for (i = 0; at && i < 10; i++) {                            /* its pieces that are near */
        s32 x = 320 - way_between(at[2 * way.place_was], at[2 * way.place], gone), y = 296 - way_between(at[2 * way.place_was + 1], at[2 * way.place + 1], gone);
        if (x + 640 * i < 640 + ROAD_REACH && x + 640 * (i + 1) > -ROAD_REACH) story_draw(ROAD_PATH + i, x + 640 * i - ROAD_REACH, y, 0, 1, 100, way_layer(12));
        LOOP_PAD();
    }
    story_draw(ROAD_SEASON + season, 0, 0, t, 1, 100, way_layer(13));
    for (i = 0; standing && way.place == STEPUP_GOAL && i < ROAD_FALLS; i++) { story_draw(ROAD_SEASON + season, way.fall[i][0], way.fall[i][1], t + way.fall[i][2], 1, 100, way_layer(13)); LOOP_PAD(); }
    story_draw(ROAD_GROUND, 0, 0, t, 0, 100, way_layer(14));
}

/* the scene ends; it is drawn on while it goes */
static s32 way_leave(struct party_scene *s, u32 sound)
{
    party_quiet();
    if (sound) party_sound(sound);
    way_phase(s, PHASE_GONE);
    return 1;
}
/* to a month, its first place or where the player is in it */
static void way_browse(struct party_scene *s, s32 month)
{
    s32 place = stepup_place(), own = month == stepup_month(place);
    way.month = month;
    way.passes_was = way.passes; way.passes = own ? stepup_count(way.level) : 0;
    way_walk(s, own ? place : stepup_first(month), ROAD_BROWSES);
}
static s32 stepup_choose(struct party_scene *s, u32 input)
{
    s32 t = s->tick, at = t - way.since, place = stepup_place(), turn = (input & PARTY_RIGHT ? 1 : 0) - (input & PARTY_LEFT ? 1 : 0), i, done = 0;
    if (at < ROAD_READY) input = turn = 0;
    if (input & PARTY_BACK && way.phase <= PHASE_LEVEL) { sdb.event->party.event = -1; done = way_leave(s, PARTY_DECIDES); }
    switch (way.phase) {
    case PHASE_INTRO:
        if (!(input & (PARTY_OK | PARTY_SKIP))) break;
        party_sound(ROAD_CHOSEN); way_phase(s, PHASE_LEVEL);
        break;
    case PHASE_LEVEL:
        i = way.level + turn;
        if (input & (PARTY_OK | PARTY_SKIP)) { party_sound(ROAD_CHOSEN); way_phase(s, PHASE_DECIDED); }
        else if (turn && i >= 0 && i < STEPUP_LEVELS) {
            party_sound(ROAD_MOVES);
            way.level_was = way.level; way.level = i; way.turned = t;
            way.passes = way.passes_was = stepup_count(i);
        }
        break;
    case PHASE_DECIDED:
        if (at < (place ? ROAD_DECIDES : ROAD_FIRST)) break;
        if (!place) { way_walk(s, 1, ROAD_WALKS); party_sound(ROAD_ARRIVES); way_phase(s, PHASE_FIRST); }
        else if (stepup_open(place)) way_phase(s, PHASE_MONTH);
        else { stepup_start(way.level, 0, place); done = way_leave(s, 0); }
        break;
    case PHASE_FIRST:
        if (at < ROAD_WALKS) break;
        stepup_start(way.level, 0, 1);
        done = way_leave(s, 0);
        break;
    case PHASE_MONTH:
        i = way.month + turn;
        if (input & PARTY_BACK) {
            party_sound(PARTY_DECIDES);
            if (way.place != place) way_browse(s, stepup_month(place));
            way.turned = -1; way_phase(s, PHASE_LEVEL);
        } else if (input & (PARTY_OK | PARTY_SKIP)) {
            stepup_start(way.level, way.month, place);
            done = way_leave(s, ROAD_CHOSEN);
        } else if (turn && i >= 0 && i <= stepup_open(place)) {
            party_sound(ROAD_MOVES);
            way_browse(s, i);
        }
        break;
    }
    way_draw(s, 0);
    at = t - way.since;
    if (way.phase == PHASE_INTRO) {
        story_draw(ROAD_INTRO, 0, 0, t, 0x10, 100, 5);
        i = t < 5 ? 0 : t < 10 ? (t - 5) * 20 : 100;
        way_player(434, 249 + 15 * i / 100, i, t >= 100, 4);
    } else if (way.phase == PHASE_LEVEL) {
        s32 turns = way.turned >= way.since;
        i = turns ? t - way.turned : at;
        story_draw(turns ? ROAD_LIGHT_TURNS : ROAD_LIGHT, (way.level - 2) * 80, 0, i, 0x10, 100, 5);
        story_draw(turns ? ROAD_BAND_TURNS : ROAD_BAND, 0, 0, i, 0x10, 100, 6);
    } else if (way.phase == PHASE_DECIDED && at < ROAD_DECIDES) {
        story_draw(ROAD_LIGHT_GOES, (way.level - 2) * 80, 0, at, 0x10, 100, 5);
        story_draw(ROAD_BAND_GOES, 0, 0, at, 0x10, 100, 6);
    }
    return done;
}

/* An outfit for the Qpro, by the arcade's table (0x10110750): the n-th has head n, but for the first, hair, hand and clothes
 * n + 1; the goal's has a face too. Whether any of it is new */
static s32 stepup_dress(s32 n)
{
    s32 won = n && qpro_win(QPRO_HEAD, n);
    if (n == STEPUP_MONTHS) won |= qpro_win(QPRO_FACE, 1);
    won |= qpro_win(QPRO_HAIR, n + 1); won |= qpro_win(QPRO_HAND, n + 1); won |= qpro_win(QPRO_BODY, n + 1);
    return won;
}
/* the goal's, and for each month whose songs are all cleared in this level; the first outfit is January's */
static s32 stepup_prizes(s32 level)
{
    s32 month, won = stepup.place == STEPUP_GOAL && stepup_dress(STEPUP_MONTHS);
    for (month = 0; month < STEPUP_MONTHS; month++) {
        s32 there = story_songs(level * STEPUP_MONTHS + month, 0);
        if (there && story_songs(level * STEPUP_MONTHS + month, 2) == there) won |= stepup_dress((month + 3) % STEPUP_MONTHS);
        LOOP_PAD();
    }
    return won;
}
static void way_prize(struct party_scene *s)
{
    if (way.prize) party_sound(ROAD_PASSED);
    way_phase(s, way.prize ? PHASE_PRIZE : PHASE_END);
}

/* what the three songs have brought: the next place, the goal, parts for the Qpro */
static s32 stepup_result(struct party_scene *s, u32 input)
{
    s32 at = s->tick - way.since, over = at >= ROAD_WAITS || input & (PARTY_OK | PARTY_SKIP | PARTY_BACK), done = 0;
    switch (way.phase) {
    case PHASE_RESULT:
        if (at < ROAD_RESULT) break;
        if (stepup.place == stepup.from) way_prize(s);
        else { party_sound(ROAD_PASSED); way_phase(s, PHASE_PASSED); }
        break;
    case PHASE_PASSED:
        if (!over) break;
        way.passes = stepup.has;
        way_walk(s, stepup.place, ROAD_WALKS); party_sound(ROAD_ARRIVES); way_phase(s, PHASE_WALK);
        break;
    case PHASE_WALK:
        if (at < ROAD_WALKS) break;
        if (stepup.place < STEPUP_GOAL) way_prize(s);
        else { party_sound(ROAD_AT_GOAL); way_phase(s, PHASE_GOAL); }
        break;
    case PHASE_GOAL:
        if (over) way_prize(s);
        break;
    case PHASE_PRIZE:
        if (over) way_phase(s, PHASE_END);
        break;
    case PHASE_END:
        if (over) done = way_leave(s, 0);
        break;
    }
    way_draw(s, 0);
    at = s->tick - way.since;
    if (way.phase == PHASE_PASSED) story_draw(ROAD_NEXT, 0, 0, at, 0, 100, 5);
    if (way.phase == PHASE_GOAL) story_draw(ROAD_GOAL, 0, 0, at, 0, 100, 5);
    if (way.phase == PHASE_PRIZE) story_draw(ROAD_PRIZE, 0, 0, at, 0x10, 100, 5);
    return done;
}

static s32 stepup_scene_begin(struct party_scene *s)
{
    s32 i, result = s->screen == PARTY_RESULT, place = result ? stepup.from : stepup_place();
    for (i = 0; i < (s32)(sizeof way / 4); i++) { ((s32 *)&way)[i] = 0; LOOP_PAD(); }
    s->tick = 0;
    story_scene = s;
    way.place = way.place_was = place; way.month = stepup_month(place);
    way.walked = way.turned = -1; way.length = 1;
    way.phase = result ? PHASE_RESULT : place ? PHASE_LEVEL : PHASE_INTRO;
    way.level = result ? stepup_level(sdb.event->party.event) : (s32)story_bits(STEPUP_LAST, 3);
    if (way.level >= STEPUP_LEVELS) way.level = 0;
    way.passes_was = way.passes = result ? stepup.had : stepup_count(way.level);
    if (result) way.prize = qpro_there() && stepup_prizes(way.level);
    story_effects(0);
    return result;
}
static void stepup_scene_there(struct party_scene *s) { (void)s; story_callback(PARTY_CONTAINER, story_fill_hook, 0); }
static s32 stepup_scene_step(struct party_scene *s, u32 input) { return s->screen == PARTY_SELECT ? stepup_choose(s, input) : stepup_result(s, input); }

/* Song select has the road behind it as the choice left it: its container comes with song select's. */
#define ROAD_BEHIND 2                   /* party.file's */
#define ROAD_SETTLED 240                /* frames: all of it has come */
static struct party_scene road_scene;
static const void *stepup_with_road(const void *list)
{
    static s32 longer[32];
    const s32 *own = list;
    const u32 *file = sdb.event ? sdb.event->party.file[ROAD_BEHIND] : 0;
    u32 *entry = skin_word(SKIN_ENTRIES + PARTY_CONTAINER * 16), i, level;
    if (!party_on() || !stepup_on() || !file[1]) return list;
    list = own = qpro_with(list, 1);
    entry[1] = file[0]; entry[2] = file[1];
    for (i = 0; i < 30 && own[i] != -1; i++) { longer[i] = own[i]; LOOP_PAD(); }
    longer[i] = PARTY_CONTAINER; longer[i + 1] = -1;
    level = stepup_level(sdb.event->party.event);
    for (i = 0; i < sizeof way / 4; i++) { ((s32 *)&way)[i] = 0; LOOP_PAD(); }
    way.level = level; way.length = 1; way.walked = way.turned = -1;
    way.month = sdb.event->party.event % STEPUP_MONTHS;
    way.place = way.place_was = way.month == stepup_month(stepup.place) ? stepup.place : stepup_first(way.month);
    way.passes = way.passes_was = way.place == stepup.place ? stepup_count(level) : 0;
    road_scene.screen = PARTY_LIST; road_scene.tick = 0;
    story_scene = &road_scene;
    return longer;
}
void stepup_behind(s32 layer)
{
    const u32 drawn = ANIMATION_OF;                             /* it goes on after us */
    if (!sdb.event || !party_on() || !stepup_on() || !story_words()) return;
    if (!road_scene.tick) { story_callback(PARTY_CONTAINER, story_fill_hook, 0); road_scene.tick = ROAD_SETTLED; }
    way_draw(&road_scene, layer);
    road_scene.tick++;
    ANIMATION_OF = drawn;
}
