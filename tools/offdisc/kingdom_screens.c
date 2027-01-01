/* LINCLE KINGDOM's own screens (kingdom.c has its rules, release/lincle_kingdom.py the art): scenes of party_screens.c in STANDARD's
 * flow. Places, times and sounds are the arcade's program's; its clock is left out. Included by party_screens.c. */
#define kingdom_file(n) (sdb.event->kingdom->file[n])
enum { KINGDOM_FILE_BOSSES, KINGDOM_FILE_MAP, KINGDOM_FILE_RESULT = 3, KINGDOM_FILE_LAIR = 5, KINGDOM_FILE_FIELD = 19 };
/* its music, of party.music, and its banks, of party.effects: STEP UP has the others */
enum { KINGDOM_MUSIC_MAP = 1, KINGDOM_MUSIC_RESULT = 4, KINGDOM_MUSIC_BOSSES };
enum { KINGDOM_BANK_CHOICE = 1, KINGDOM_BANK_RESULT };
enum { KINGDOM_CHART = 0x20001, KINGDOM_BOSS_CHOSEN, KINGDOM_CHOSEN = 0x1000a, KINGDOM_MOVES = 0x10009 };

static s32 kingdom_place;               /* where the last game went */
static struct {
    s32 phase, since, at, was, chart, chart_was, wanted, n, boss[BOSSES];       /* wanted: the chart chosen last, which a boss need not have */
    s32 turned, changed, lit, began, from;              /* since when the ring turns, the crest changes, the light round it comes; the ring's angle then, a tenth of a degree */
    s32 spark[60][4];                                   /* x, height, zoom, how long; one more in every frame */
} kingdom;

/* 1000 times the sine of an angle in tenths of a degree: within .2 % */
static s32 kingdom_sine(s32 a)
{
    s32 half, sign = 1, p;
    a %= 3600; if (a < 0) a += 3600;
    if (a >= 1800) { a -= 1800; sign = -1; }
    half = a * (1800 - a) / 100;
    p = 40500 - half;
    return sign * ((4000 * half + p / 2) / p);
}
/* of a length, to the nearest pixel */
static s32 kingdom_part(s32 length, s32 a) { s32 v = length * kingdom_sine(a); return (v + (v < 0 ? -500 : 500)) / 1000; }
/* how far a movement of so many frames has come, of 1000: the arcade's, by a sine */
static s32 kingdom_eased(s32 t, s32 frames) { return t <= 0 ? 0 : t >= frames ? 1000 : kingdom_sine(900 * t / frames); }

/* BOSS SELECT: the bosses that have an open chart stand in a ring, the chosen one above */
enum { BOSS_GROUND, BOSS_CREST, BOSS_CHANGE, BOSS_CHARTS, BOSS_SPHERE, BOSS_MINI = BOSS_SPHERE + 3, BOSS_LIGHT, BOSS_DECIDED = BOSS_LIGHT + 3 };
enum { BOSS_NAMES, BOSS_CRESTS = 27, BOSS_MINIS = 54, BOSS_CHART = 81, BOSS_LEVELS = 84, BOSS_COVER = 120, BOSS_BEATEN, BOSS_FRAME, BOSS_BACK, BOSS_SPARK };
enum { FILL_BOSS_NAME, FILL_CREST, FILL_CHART, FILL_BOSS_NAME_WAS, FILL_CREST_WAS, FILL_CHART_WAS, FILL_COVER, FILL_BEATEN = 9, FILL_OF_CHART = 12 };
#define BOSS_ROUND 120                  /* the clips go round from there */
#define BOSS_TURNS 12
#define BOSS_CHANGES 30
#define BOSS_ENDS 100

static s32 bosses_fill(const s32 *node)
{
    static const short screen[4] = { 0, 0, 640, 480 };
    s32 what = node[0] - STORY_NODE, boss = kingdom.boss[kingdom.at], was = kingdom.boss[kingdom.was], chart = kingdom.chart, sprite = -1;
    switch (what) {
    case FILL_BOSS_NAME: sprite = BOSS_NAMES + boss * 3 + chart; break;
    case FILL_CREST: sprite = BOSS_CRESTS + boss * 3 + chart; break;
    case FILL_CHART: sprite = BOSS_CHART + chart; break;
    case FILL_BOSS_NAME_WAS: sprite = BOSS_NAMES + was * 3 + kingdom.chart_was; break;
    case FILL_CREST_WAS: sprite = BOSS_CRESTS + was * 3 + kingdom.chart_was; break;
    case FILL_CHART_WAS: sprite = BOSS_CHART + kingdom.chart_was; break;
    default:
        if (what < FILL_BEATEN) { if (!(kingdom_charts(boss) >> (what - FILL_COVER) & 1)) sprite = BOSS_COVER; }
        else if (what < FILL_OF_CHART) { if (kingdom_feather(boss, what - FILL_BEATEN)) sprite = BOSS_BEATEN; }
        else {
            s32 d = what - FILL_OF_CHART, level = event_level(sdb.event->song[boss], d);
            if (level > 0 && level <= 12) sprite = BOSS_LEVELS + d * 12 + level - 1;
        }
    }
    if (sprite >= 0) BADGE_DRAW_AT(PARTY_SPRITE(sprite), node[2], node[3], node[4], node[5], node[6], node[7], node[8], node[9], 2, screen, node[15]);
    return 0;
}
/* the chart that a boss has open, from this one on: the next, round and round */
static s32 bosses_chart(s32 boss, s32 chart)
{
    s32 i;
    for (i = 0; i < 3 && !(kingdom_charts(boss) >> chart & 1); i++) { chart = (chart + 1) % 3; LOOP_PAD(); }
    return chart;
}
static s32 bosses_angle(s32 t) { s32 to = kingdom.at * 3600 / kingdom.n; return kingdom.from + (to - kingdom.from) * kingdom_eased(t - kingdom.turned, BOSS_TURNS) / 1000; }
static void bosses_middle(u32 sprite, s32 w, s32 h, s32 x, s32 y, s32 zoom, s32 own, s32 under, s32 layer) { party_sized(sprite, x - w * zoom / 200, y - h * zoom / 200, zoom, own, under, layer); }
static void bosses_sparks(s32 t)
{
    static const u16 of[3][5] = { { 50, 350, 260, 20, 1 }, { 75, 400, 280, 25, 1 }, { 80, 450, 300, 30, 2 } };        /* how wide, high, large, long, and how many a frame */
    s32 i, n, x;
    for (n = 0; n < of[kingdom.chart][4]; n++) {
        s32 *s = kingdom.spark[(t * 2 + n) % 60];
        x = kingdom_random(of[kingdom.chart][0] * 2) - of[kingdom.chart][0];
        s[0] = x + 320; s[1] = kingdom_random(of[kingdom.chart][1] - (x < 0 ? -x : x)); s[2] = kingdom_random(of[kingdom.chart][2]) + 100; s[3] = t;
        LOOP_PAD();
    }
    for (i = 0; i < 60; i++) {
        const s32 *s = kingdom.spark[i];
        n = t - s[3];
        if (s[2] && n < 30) bosses_middle(BOSS_SPARK + kingdom.chart, 25 * 3, 45 * 3, s[0], 320 - s[1] * n / 30, s[2] / 3, 100 - n * 100 / 30, 100, 12);
        LOOP_PAD();
    }
}
static s32 bosses_step(struct party_scene *s, u32 input)
{
    s32 t = s->tick, turn = (input & PARTY_RIGHT ? 1 : 0) - (input & PARTY_LEFT ? 1 : 0), i, at, boss;
    if (!kingdom.n) return 1;
    if (kingdom.phase || t < BOSS_ROUND) input = turn = 0;
    if (turn) {
        kingdom.from = bosses_angle(t);
        kingdom.was = kingdom.at; kingdom.chart_was = kingdom.chart;
        at = kingdom.at + turn;
        if (at < 0) { at = kingdom.n - 1; kingdom.from += 3600; }
        else if (at == kingdom.n) { at = 0; kingdom.from -= 3600; }
        kingdom.at = at;
        kingdom.chart = bosses_chart(kingdom.boss[at], kingdom.wanted);
        kingdom.turned = kingdom.changed = kingdom.lit = kingdom.began = t;
        party_sound(KINGDOM_MOVES);
    } else if (input & PARTY_CHART) {
        kingdom.was = kingdom.at; kingdom.chart_was = kingdom.chart;
        kingdom.wanted = kingdom.chart = bosses_chart(kingdom.boss[kingdom.at], (kingdom.chart + 1) % 3);
        kingdom.changed = kingdom.lit = t;
        party_sound(KINGDOM_CHART);
    } else if (input & (PARTY_OK | PARTY_SKIP)) {
        kingdom.phase = 1; kingdom.since = t;
        party_quiet(); party_sound(KINGDOM_BOSS_CHOSEN);
    }
    boss = kingdom.boss[kingdom.at];
    story_draw(BOSS_GROUND, 0, 0, t, 0, 100, 14);
    story_draw(BOSS_LIGHT + kingdom.chart, 0, 0, t - kingdom.lit, 0, 100, 13);
    bosses_sparks(t);
    i = party_fade(t, 0, 20);
    bosses_middle(BOSS_BACK, 325, 421, 320, 240, 100, i, 100 - i, 11);
    for (i = 0; i < kingdom.n; i++) {
        s32 a = i * 3600 / kingdom.n - bosses_angle(t), of = kingdom.boss[i];
        bosses_middle(BOSS_MINIS + of * 3 + bosses_chart(of, kingdom.wanted), 78, 94, 320 - kingdom_part(150, a), 240 - kingdom_part(200, a + 900), 100, 100, 0, 10);
        LOOP_PAD();
    }
    at = t - kingdom.changed;
    if (kingdom.changed && at < BOSS_CHANGES) story_draw(BOSS_CHANGE, 0, 0, at, 0x10, 100, 10);
    else story_draw(BOSS_CREST, 0, 0, kingdom.changed ? BOSS_ROUND + at - BOSS_CHANGES : t, 0, 100, 10);
    if (kingdom.began && t - kingdom.began < BOSS_CHANGES) story_draw(BOSS_MINI, 0, 0, t - kingdom.began, 0x10, 100, 9);
    qpro_draw(0, 530, 160, 100, 0, QPRO_PLAIN, 9);
    bosses_middle(BOSS_FRAME, 97, 124, 320, 40, 100, 100, 0, 8);
    for (i = 0; i < 3; i++) { if (kingdom_charts(boss) >> i & 1) story_draw(BOSS_SPHERE + i, 0, 0, kingdom.began ? t - kingdom.began + 50 : t, 0, 100, 7); LOOP_PAD(); }
    story_draw(BOSS_CHARTS, 0, 0, kingdom.began ? t - kingdom.began + 100 : t, 0, 100, 6);
    if (!kingdom.phase) return 0;
    story_draw(BOSS_DECIDED, 0, 0, t - kingdom.since, 0x10, 100, 3);
    return t - kingdom.since >= BOSS_ENDS;
}
/* what was chosen there */
static s32 bosses_chosen(s32 *chart) { *chart = kingdom.chart; return kingdom.boss[kingdom.at]; }

/* The window of the player, on the map and on the result. Its clip's callbacks: the treasures, the place's name, the jewels, the
 * bar of experience, the sign that a button is awaited; then those of the pieces' window. */
enum { FILL_TREASURE, FILL_PLACE = 3, FILL_JEWELS, FILL_EXPERIENCE, FILL_WAITS, FILL_OPEN, FILL_PIECES = 10 };
enum { WINDOW_DIGIT, WINDOW_TREASURE = 10, WINDOW_COMBO = 28, WINDOW_JEWEL = 38, WINDOW_BAR = 50, WINDOW_WAITS, WINDOW_OPEN, WINDOW_PIECE = 58, WINDOW_NAME = 61 };
static struct { s32 experience, dera, combo, jewels, level, boss, place, waits, fewer, lit[KINGDOM_JEWELS]; } kingdom_shown;      /* what it says; a piece that is not told yet; the frames for which a new jewel is lit */

static void window_put(const s32 *node, u32 sprite, s32 dx, const short *part, s32 own, s32 under)
{
    BADGE_DRAW_AT(PARTY_SPRITE(sprite), node[2] + dx, node[3], node[4], node[5], node[6], node[7], own, under, 2, part, node[15]);
}
static s32 window_fill(const s32 *node)
{
    short part[4] = { 0, 0, 640, 480 };
    s32 what = node[0] - STORY_NODE, own = node[8], under = node[9], pieces = kingdom_shown.boss < 0 ? 0 : kingdom_pieces(kingdom_shown.boss) - kingdom_shown.fewer, i, n;
    if (what < FILL_PLACE) window_put(node, WINDOW_TREASURE + what * 6 + kd_kept->treasure[what], 0, part, own, under);
    else if (what == FILL_PLACE) window_put(node, WINDOW_NAME + kingdom_shown.place, 0, part, own, under);
    else if (what == FILL_JEWELS) for (i = 0; i < KINGDOM_JEWELS; i++) {
        if (kingdom_shown.jewels >> i & 1) {
            window_put(node, WINDOW_JEWEL + i, 14 * i, part, own, under);
            if (kingdom_shown.lit[i]) window_put(node, WINDOW_JEWEL + i, 14 * i, part, own * kingdom_shown.lit[i] / 60, 100);
        }
        LOOP_PAD();
    } else if (what == FILL_EXPERIENCE) {
        u32 from = kingdom_from(kingdom_shown.level), to = kingdom_from(kingdom_shown.level + 1);
        part[2] = 160 + (kingdom_shown.level >= KINGDOM_LEVELS ? 60 : (s32)((kingdom_shown.experience - from) * 60 / (to - from)));
        if (part[2] > 160) window_put(node, WINDOW_BAR, 0, part, own, under);
    } else if (what == FILL_WAITS) { if (kingdom_shown.waits) window_put(node, WINDOW_WAITS, 0, part, own, under); }
    else if (what < FILL_PIECES) { n = what - FILL_OPEN; window_put(node, WINDOW_OPEN + n + (pieces >= 5 * n + 5 ? 3 : 0), 0, part, own, under); }
    else for (n = what - FILL_PIECES, i = 0; i < 5; i++) { if (pieces > 5 * n + i) window_put(node, WINDOW_PIECE + n, 5 * i, part, own, under); LOOP_PAD(); }
    return 0;
}
/* the last one of six digits ends at x */
static void window_number(u32 value, s32 x, s32 y, s32 own) { do { x -= 10; party_sprite(WINDOW_DIGIT + value % 10, x, y, own, 100 - own, 8); LOOP_PAD(); } while (value /= 10); }
static void window_draw(s32 clip, s32 t)
{
    static const short face[4] = { 62, 359, 62 + 52, 359 + 69 };
    s32 own = party_fade(t, 100, 10), luck = kingdom_shown.combo > 98 ? 20 : 10 + kingdom_shown.combo / 10;
    story_draw(clip, 0, 0, t, 0, 100, 9);
    if (!own) return;
    window_number(kingdom_shown.level, 220, 358, own);
    window_number(kingdom_shown.dera, 220, 376, own);
    party_sprite(WINDOW_COMBO + luck / 10, 31, 401, own, 100 - own, 8);
    party_sprite(WINDOW_COMBO + luck % 10, 47, 401, own, 100 - own, 8);
    if (own == 100) qpro_draw_in(face, 0, 39, 349, 100, 0, QPRO_PLAIN, 8);
}
static void window_of_player(void)
{
    const struct kingdom_kept *kept = kd_kept;
    kingdom_shown.experience = kept->experience; kingdom_shown.dera = kept->dera; kingdom_shown.combo = kept->combo; kingdom_shown.jewels = kept->jewels;
    kingdom_shown.level = kingdom_level_of(kept->experience);
}

/* The map: where the game goes. A player without experience is told first what this is about. */
enum { MAP_GROUND, MAP_TITLE, MAP_WINDOW, MAP_PIECES, MAP_CURSOR, MAP_CHOSEN, MAP_ABOUT, MAP_ABOUT_GOES, MAP_NOBODY };
enum { MAP_OFF = WINDOW_NAME + 7, MAP_ON = MAP_OFF + 7, MAP_WORDS = MAP_ON + 7 };
enum { MAP_COMES, MAP_TELLS, MAP_CHOICE, MAP_GOES };
#define MAP_READY 90
#define MAP_TOLD 61                     /* until then no button ends it */
#define MAP_ENDS 60
static void map_look(s32 t)
{
    kingdom_shown.place = kingdom.at; kingdom_shown.boss = kingdom_boss_of(kingdom.at);
    if (kingdom_shown.boss >= 0 && !kingdom_pieces(kingdom_shown.boss)) kingdom_shown.boss = -1;
    kingdom.turned = t;
}
static s32 map_step(struct party_scene *s, u32 input)
{
    const short *at = (const short *)story_words();
    s32 t = s->tick, turn = (input & PARTY_RIGHT ? 1 : 0) - (input & PARTY_LEFT ? 1 : 0), own = party_fade(t, 90, 15), i, k;
    if (!at) return 1;
    switch (kingdom.phase) {
    case MAP_COMES:
        if (t < MAP_READY) break;
        kingdom.phase = kd_kept->experience ? MAP_CHOICE : MAP_TELLS; kingdom.since = t;
        if (kingdom.phase == MAP_CHOICE) map_look(t);
        break;
    case MAP_TELLS:
        if (t - kingdom.since < MAP_TOLD || !(input & (PARTY_OK | PARTY_SKIP))) break;
        party_sound(KINGDOM_CHOSEN);
        kingdom.phase = MAP_CHOICE; kingdom.since = t;
        map_look(t);
        break;
    case MAP_CHOICE:
        if (turn) {
            do { kingdom.at = (kingdom.at + turn + PLACE_BOSSES + 1) % (PLACE_BOSSES + 1); LOOP_PAD(); } while (!kingdom_place_open(kingdom.at));
            party_sound(KINGDOM_MOVES);
            map_look(t);
        } else if (input & (PARTY_OK | PARTY_SKIP | PARTY_BACK)) {
            if (!(input & PARTY_BACK)) { kingdom_begin(kingdom.at); kingdom_place = kingdom.at; }
            kingdom.phase = MAP_GOES; kingdom.since = t;
            party_quiet(); party_sound(kd.on ? KINGDOM_CHOSEN : PARTY_DECIDES);
        }
        break;
    }
    story_draw(MAP_GROUND, 0, 0, t, 0, 100, 14);
    story_draw(MAP_TITLE, 0, 0, t, 0, 100, 4);
    for (i = 0; own && i <= PLACE_BOSSES; i++) {
        s32 boss = kingdom_boss_of(i);
        if (kingdom_place_open(i)) party_sprite((kingdom.phase >= MAP_CHOICE && i == kingdom.at ? MAP_ON : MAP_OFF) + i, at[2 * i], at[2 * i + 1], own, 100 - own, 13);
        for (k = 0; boss >= 0 && kingdom_place_open(i) && kingdom_pieces(boss) && k < 3; k++) {
            party_sprite(WINDOW_OPEN + k + (kingdom_charts(boss) >> k & 1 ? 3 : 0), at[14 + 2 * i] - 40 + 27 * k, at[15 + 2 * i] + 55 - 12, own, 100 - own, 12);
            LOOP_PAD();
        }
        LOOP_PAD();
    }
    window_draw(MAP_WINDOW, t);
    qpro_goes_on(0);
    story_draw(MAP_NOBODY, 228, 378, t, 0, 100, 7);
    story_draw(MAP_NOBODY, 289, 378, t, 0, 100, 7);
    k = t - kingdom.since;
    if (kingdom.phase == MAP_TELLS) story_draw(MAP_ABOUT, 0, 0, k, 0, 100, 3);
    if (kingdom.phase < MAP_CHOICE) return 0;
    if (kingdom.phase == MAP_CHOICE && !kd_kept->experience && k < 29) story_draw(MAP_ABOUT_GOES, 0, 0, k, 0x10, 100, 3);
    i = t - kingdom.turned;
    if (kingdom_shown.boss >= 0) story_draw(MAP_PIECES, 0, 0, i, 0, 100, 6);
    story_draw(MAP_CURSOR, at[14 + 2 * kingdom.at] - 89, at[15 + 2 * kingdom.at] - 100, i, 0, 100, 11);
    for (k = 0; k < 2; k++) { party_sprite(MAP_WORDS + 2 * kingdom.at + k, 358, 398 + 20 * k, 100, 0, 5); LOOP_PAD(); }
    if (kingdom.phase != MAP_GOES) return 0;
    if (kd.on) story_draw(MAP_CHOSEN, at[14 + 2 * kingdom.at] - 320, at[15 + 2 * kingdom.at] - 240, t - kingdom.since, 0x10, 100, 10);
    return !kd.on || t - kingdom.since >= MAP_ENDS;
}

/* The result: the enemies of the game's songs come, are beaten or escape, then what that brought, one thing after the other; a button
 * goes on. The program has given all of it already (kingdom_finish); here it is told, from the player as he was before. */
enum { GAME_TITLE, GAME_WINDOW, GAME_PIECES, GAME_FIGHT, GAME_COMBO, GAME_CREST, GAME_CREST_BEATEN, GAME_CREST_GONE, GAME_SEAL, GAME_LEVEL, GAME_PIECE,
       GAME_COMPLETE, GAME_NOBODY, GAME_JEWEL, GAME_JEWEL_GOES = GAME_JEWEL + KINGDOM_JEWELS };
enum { GAME_CRESTS = WINDOW_NAME + 7, GAME_COMBO_DIGIT = GAME_CRESTS + BOSSES, GAME_DIGIT = GAME_COMBO_DIGIT + 10, GAME_BEFORE = GAME_DIGIT + 10 };
enum { SAYS_COME, SAYS_BEATEN, SAYS_GONE, SAYS_JEWEL, SAYS_COMPLETE, SAYS_BONUS, SAYS_DERA, SAYS_EXPERIENCE, SAYS_LEVEL, SAYS_PIECE, SAYS_SEAL, SAYINGS };
enum { GAME_AFTER = GAME_BEFORE + SAYINGS, GAME_BRINGS = GAME_AFTER + SAYINGS };
enum { STEP_COME, STEP_ENEMIES, STEP_FIGHT, STEP_JEWELS, STEP_COMPLETE, STEP_COUNT, STEP_LEVEL, STEP_PIECE, STEP_SEAL, STEP_OUT };
enum { FILL_BOSS = 13, FILL_COMBO };
enum { GAME_NEXT = 0x20001, GAME_FIGHTS, GAME_BEATS, GAME_BEATS_BOSS = GAME_BEATS + 3, GAME_JEWELS, GAME_JEWEL_GOT, GAME_ALL_JEWELS, GAME_LEVEL_UP, GAME_PIECE_GOT,
       GAME_SEAL_BROKEN };
#define GAME_COUNTS 0x10003             /* 1360 */
#define GAME_WAITS 300                  /* a step goes on by itself */
#define LAIR_CONTAINER (PARTY_CONTAINER + 1)
static const short outcome_spot[KINGDOM_STAGES][2] = { { 162, 299 }, { 212, 248 }, { 71, 247 }, { 121, 196 }, { 263, 198 } };
static struct { s32 step, since, jewels, all, by, counted, over, song; u32 experience, dera; } outcome;     /* by: how much a frame counts; song: whose crest is drawn */

static void lair_draw(u32 animation, s32 x, s32 y, s32 zoom, s32 tick, s32 layer)
{
    s32 params[16];
    u32 i;
    for (i = 0; i < 16; i++) { params[i] = 0; LOOP_PAD(); }
    params[0] = x; params[1] = y; params[4] = params[5] = zoom; params[6] = 100; params[13] = layer;
    ANIMATION_DRAW(LAIR_CONTAINER, animation, tick, 0, params);
}
/* the file of the place that was chosen, for the result or for a song: its ground, its enemies */
static void lair_file(s32 first)
{
    u32 *entry = skin_word(SKIN_ENTRIES + LAIR_CONTAINER * 16);
    const u32 *own = kingdom_file(first + kd.map * (PLACE_BOSSES + 1) + kd.place);
    entry[1] = own[0]; entry[2] = own[1];
}
/* an enemy of the place: which of its own it is */
static s32 lair_enemy(s32 enemy)
{
    s32 i;
    for (i = 0; i < 4; i++) { if (kingdom_waits[kd.map][kd.place][i].enemy == enemy) return i; LOOP_PAD(); }
    return 0;
}
/* motion: 0 it stands, 1 it attacks, 2 it is hurt */
static void enemy_draw(s32 enemy, s32 motion, s32 x, s32 y, s32 t, s32 layer)
{
    static const u8 length[] = { 60, 30, 10 };
    const short *middle = (const short *)container_words(LAIR_CONTAINER);
    s32 n = lair_enemy(enemy);
    if (middle) lair_draw(1 + 3 * n + motion, x - middle[2 * n], y - middle[2 * n + 1], 100, t % length[motion], layer);
}

static void outcome_goes(s32 step, s32 t) { outcome.step = step; outcome.since = t + 1; kingdom_shown.waits = 0; party_sound(GAME_NEXT); }
static void outcome_say(s32 line, s32 value, s32 y)
{
    const u16 *w = story_words();
    s32 x = 358, n = 1000000;
    party_sprite(GAME_BEFORE + line, x, y, 100, 0, 3);
    x += w[1 + line];
    for (; value >= 0 && n; n /= 10) { if (value >= n || n == 1) { party_sprite(GAME_DIGIT + value / n % 10, x, y, 100, 0, 3); x += w[0]; } LOOP_PAD(); }
    party_sprite(GAME_AFTER + line, x, y, 100, 0, 3);
}
/* a song's enemy: a boss has its crest here */
static s32 outcome_boss(s32 i) { return kd.song[i].enemy >= ENEMY_BOSS ? kd.song[i].enemy - ENEMY_BOSS : -1; }
static void outcome_crest(s32 i, u32 clip, s32 dx, s32 t, u32 over) { outcome.song = i; story_draw(clip, outcome_spot[i][0] + dx - 320, outcome_spot[i][1] - 240, t, over, 100, 7); }

static void outcome_enemies(s32 at)
{
    s32 i;
    for (i = 0; i < KINGDOM_STAGES; i++) {
        const struct kingdom_stage *song = &kd.song[i];
        s32 t = at - 10 * i, x = outcome_spot[i][0], y = outcome_spot[i][1];
        if (!song->met) continue;
        if (outcome.step == STEP_ENEMIES) {
            if (t < 1) continue;
            if (outcome_boss(i) >= 0) outcome_crest(i, GAME_CREST, 0, t, 0);
            else enemy_draw(song->enemy, 0, x - 800 + 800 * kingdom_eased(t, 60) / 1000, y, t, 6);
        } else {
            t -= 30;
            if (outcome_boss(i) >= 0) {
                if (t < 1) outcome_crest(i, GAME_CREST, 0, 200 + t, 0);
                else if (t < (song->won ? 21 : 39)) outcome_crest(i, song->won ? GAME_CREST_BEATEN : GAME_CREST_GONE, 0, t, 0x10);
            } else if (t < 1) enemy_draw(song->enemy, 0, x, y, 100 + at, 6);
            else if (song->won && t < 60) enemy_draw(song->enemy, 2, 320 - 820 * kingdom_eased(t, 60) / 1000, y, t, 4);
            if (t == 1 && song->won) {
                kingdom_shown.combo += kingdom_shown.combo < KINGDOM_COMBO;
                party_sound(outcome_boss(i) >= 0 ? GAME_BEATS_BOSS : GAME_BEATS + kingdom_random(3));
            }
        }
        LOOP_PAD();
    }
}
static void outcome_jewels(s32 at)
{
    s32 i;
    for (i = 0; i < KINGDOM_STAGES; i++) {
        s32 jewel = kd.jewel[i], t = outcome.step == STEP_FIGHT ? at - 10 : at - 10 * i;
        LOOP_PAD();
        if (jewel < 0 || (outcome.step == STEP_FIGHT && t < 0)) continue;
        if (outcome.step == STEP_FIGHT || t < 1) story_draw(GAME_JEWEL + jewel, outcome_spot[i][0] - 100, outcome_spot[i][1] - 240, outcome.step == STEP_FIGHT ? t : outcome.jewels + at, 0, 100, 5);
        else if (t < 30) story_draw(GAME_JEWEL_GOES + jewel, outcome_spot[i][0] - 100, outcome_spot[i][1] - 240, t, 0x10, 100, 5);
        if (outcome.step == STEP_JEWELS && t == 1) { kingdom_shown.jewels |= 1 << jewel; kingdom_shown.lit[jewel] = 60; party_sound(GAME_JEWEL_GOT); }
    }
}
/* a number goes on by a frame's step; whether it is there */
static s32 outcome_count(u32 *value, u32 to)
{
    if (*value >= to) return 1;
    *value = *value + outcome.by < to ? *value + outcome.by : to;
    return *value >= to;
}
static s32 outcome_step(struct party_scene *s, u32 input)
{
    const struct kingdom_kept *kept = kd_kept;
    s32 t = s->tick, at = t - outcome.since, pressed = (input & (PARTY_OK | PARTY_SKIP | PARTY_BACK)) != 0, waits = at >= GAME_WAITS, i, done = 0;
    const u16 *w = story_words();
    if (!w) return 1;
    lair_draw(0, 0, 0, 100, t, 14);
    story_draw(GAME_TITLE, 0, 0, t, 0, 100, 5);
    window_draw(GAME_WINDOW, t);
    if (outcome.step != STEP_COME) qpro_draw(0, 1230 - 800 * (outcome.step == STEP_ENEMIES ? kingdom_eased(at, 60) : 1000) / 1000, 180, 100, 0, QPRO_PLAIN, 8);
    story_draw(GAME_NOBODY, 228, 378, t, 0, 100, 7);
    story_draw(GAME_NOBODY, 289, 378, t, 0, 100, 7);
    if (kingdom_shown.boss >= 0 && kingdom_pieces(kingdom_shown.boss)) story_draw(GAME_PIECES, 0, 0, t, 0, 100, 6);
    if (outcome.step == STEP_ENEMIES || outcome.step == STEP_FIGHT) outcome_enemies(at);
    if (outcome.step == STEP_FIGHT || outcome.step == STEP_JEWELS) outcome_jewels(at);
    for (i = 0; i < KINGDOM_JEWELS; i++) { if (kingdom_shown.lit[i]) kingdom_shown.lit[i]--; LOOP_PAD(); }
    switch (outcome.step) {
    case STEP_COME:
        if (at >= 60) outcome_goes(STEP_ENEMIES, t);
        break;
    case STEP_ENEMIES:
        if (at == 120) { kingdom_shown.waits = 1; party_sound(GAME_NEXT); }
        if (at >= 120) outcome_say(SAYS_COME, -1, 398);
        if ((at >= 120 && pressed) || waits) { outcome_goes(STEP_FIGHT, t); party_sound(GAME_FIGHTS); }
        break;
    case STEP_FIGHT:
        story_draw(GAME_FIGHT, 0, 0, at, 0x10, 100, 4);
        if (at >= 10 && at < 130) story_draw(GAME_COMBO, 0, 0, at - 10, 0x10, 100, 2);
        if (at == 120) { kingdom_shown.waits = 1; party_sound(outcome.jewels ? GAME_JEWELS : GAME_NEXT); }
        if (at >= 120) outcome_say(outcome.all ? SAYS_BEATEN : SAYS_GONE, -1, 398);
        if ((at >= 120 && pressed) || waits) { i = outcome.jewels; outcome.jewels = at - 10; outcome_goes(i ? STEP_JEWELS : STEP_COUNT, t); }
        break;
    case STEP_JEWELS:
        if (at == 60) { kingdom_shown.waits = 1; party_sound(GAME_NEXT); }
        if (at >= 60) outcome_say(SAYS_JEWEL, -1, 398);
        if ((at >= 60 && pressed) || waits) { outcome_goes(kingdom_complete ? STEP_COMPLETE : STEP_COUNT, t); if (kingdom_complete) party_sound(GAME_ALL_JEWELS); }
        break;
    case STEP_COMPLETE:
        story_draw(GAME_COMPLETE, 0, 0, at, 0x10, 100, 4);
        for (i = 0; i < KINGDOM_JEWELS; i++) { if (at == 1 + 10 * i) kingdom_shown.lit[i] = 60; if (at == 60 + 10 * i) kingdom_shown.jewels &= ~(1 << i); LOOP_PAD(); }
        if (at == 60 || at == 200) party_sound(GAME_NEXT);
        if (at >= 60) outcome_say(SAYS_COMPLETE, -1, 398);
        if (at >= 200) { kingdom_shown.waits = 1; outcome_say(SAYS_BONUS, -1, 418); }
        if ((at >= 200 && pressed) || waits) { kingdom_shown.jewels = kingdom_shown.combo = 0; outcome_goes(STEP_COUNT, t); }
        break;
    case STEP_COUNT:
        if (at == 30 || at == 60) party_sound(GAME_NEXT);
        if (pressed) outcome.by = 100;
        if (at >= 60 && !outcome.over) {
            if (t & 1 && kd.experience) party_sound(GAME_COUNTS);
            if (!outcome.counted) { if (outcome_count(&outcome.dera, kept->dera)) { outcome.counted = 1; outcome.by = 10; } }
            else {
                u32 next = kingdom_from(kingdom_shown.level + 1), to = kept->experience < next ? kept->experience : next;
                if (outcome_count(&outcome.experience, to)) {
                    if (to == next) { outcome_goes(STEP_LEVEL, t); party_sound(GAME_LEVEL_UP); }
                    else { outcome.over = at; kingdom_shown.waits = 1; }
                }
            }
            kingdom_shown.dera = outcome.dera; kingdom_shown.experience = outcome.experience;
        }
        if (at >= 30 && outcome.step == STEP_COUNT) outcome_say(SAYS_DERA, kd.dera, 398);
        if (at >= 60 && outcome.step == STEP_COUNT) outcome_say(SAYS_EXPERIENCE, kd.experience, 418);
        if (outcome.over && (pressed || at >= outcome.over + 120)) { outcome_goes(kd.piece >= 0 ? STEP_PIECE : STEP_OUT, t); }
        break;
    case STEP_LEVEL:
        story_draw(GAME_LEVEL, 0, 0, at, 0x10, 100, 4);
        if (at == 60) { kingdom_shown.level++; party_sound(GAME_NEXT); }
        if (at == 120) { kingdom_shown.waits = 1; party_sound(GAME_NEXT); }
        if (at >= 60) outcome_say(SAYS_LEVEL, kingdom_shown.level, 398);
        i = w[1 + SAYINGS + kingdom_shown.level];
        if (at >= 120 && i && (kingdom_shown.level < 35 || kingdom_map())) party_sprite(GAME_BRINGS + i - 1, 358, 418, 100, 0, 3);
        if ((at >= 120 && pressed) || waits) { outcome_goes(STEP_COUNT, t); outcome.since = t - 59; outcome.counted = 1; outcome.by = 10; }
        break;
    case STEP_PIECE:
        story_draw(GAME_PIECE, 0, 0, at, 0, 100, 4);
        if (at == 120) { kingdom_shown.waits = 1; kingdom_shown.fewer = 0; party_sound(GAME_PIECE_GOT); }
        if (at >= 120) outcome_say(SAYS_PIECE, -1, 398);
        if ((at >= 120 && pressed) || waits) { i = kingdom_pieces(kingdom_shown.boss); outcome_goes(i == 5 || i == 10 || i == 15 ? STEP_SEAL : STEP_OUT, t); if (outcome.step == STEP_SEAL) party_sound(GAME_SEAL_BROKEN); }
        break;
    case STEP_SEAL:
        story_draw(GAME_SEAL, 0, 0, at, 0x10, 100, 4);
        if (at == 60) { kingdom_shown.waits = 1; party_sound(GAME_NEXT); }
        if (at >= 60) outcome_say(SAYS_SEAL, -1, 398);
        if ((at >= 60 && pressed) || waits) outcome_goes(STEP_OUT, t);
        break;
    case STEP_OUT:
        done = 1;
        break;
    }
    return done;
}
static s32 outcome_fill(const s32 *node)
{
    static const short screen[4] = { 0, 0, 640, 480 };
    s32 what = node[0] - STORY_NODE, i = kingdom_shown.combo;
    if (what == FILL_BOSS) window_put(node, GAME_CRESTS + (outcome.step == STEP_SEAL ? kingdom_shown.boss : outcome_boss(outcome.song)), 0, screen, node[8], node[9]);
    else if (what == FILL_COMBO) {
        if (i >= 10) window_put(node, GAME_COMBO_DIGIT + i / 10, 0, screen, node[8], node[9]);
        window_put(node, GAME_COMBO_DIGIT + i % 10, 40, screen, node[8], node[9]);
    } else return window_fill(node);
    return 0;
}
static void outcome_begin(void)
{
    s32 i;
    for (i = 0; i < (s32)(sizeof outcome / 4); i++) { ((s32 *)&outcome)[i] = 0; LOOP_PAD(); }
    outcome.by = 10; outcome.all = 1;
    for (i = 0; i < KINGDOM_STAGES; i++) { if (kd.jewel[i] >= 0) outcome.jewels = 1; if (kd.song[i].met && !kd.song[i].won) outcome.all = 0; LOOP_PAD(); }
    outcome.experience = kingdom_before.experience; outcome.dera = kingdom_before.dera;
    kingdom_shown.experience = outcome.experience; kingdom_shown.dera = outcome.dera; kingdom_shown.combo = kingdom_before.combo; kingdom_shown.jewels = kingdom_before.jewels;
    kingdom_shown.level = kingdom_level_of(outcome.experience);
    kingdom_shown.place = kd.place; kingdom_shown.boss = kd.boss; kingdom_shown.fewer = kd.piece >= 0;
}

/* as party_scene_begin and what it calls, for these */
static void kingdom_scene_begin(struct party_scene *s)
{
    static s32 list[3];
    u32 *entry = skin_word(SKIN_ENTRIES + PARTY_CONTAINER * 16);
    s32 i, file = KINGDOM_FILE_BOSSES, music = KINGDOM_MUSIC_BOSSES;
    list[0] = PARTY_CONTAINER; list[1] = list[2] = -1;
    for (i = 0; i < (s32)(sizeof kingdom / 4); i++) { ((s32 *)&kingdom)[i] = 0; LOOP_PAD(); }
    for (i = 0; i < (s32)(sizeof kingdom_shown / 4); i++) { ((s32 *)&kingdom_shown)[i] = 0; LOOP_PAD(); }
    s->tick = 0; story_scene = s;
    if (s->screen == KINGDOM_MAP) {
        file = KINGDOM_FILE_MAP + kingdom_map();
        music = KINGDOM_MUSIC_MAP + (kingdom_map() ? 2 : kingdom_place_open(PLACE_BOSSES));
        kingdom.at = kingdom_place_open(kingdom_place) ? kingdom_place : 0;
        kd.on = 0;
        window_of_player(); kingdom_shown.boss = -1; kingdom_shown.place = kingdom.at;
    } else if (s->screen == KINGDOM_RESULT) {
        file = KINGDOM_FILE_RESULT + kd.map; music = KINGDOM_MUSIC_RESULT;
        list[1] = LAIR_CONTAINER; lair_file(KINGDOM_FILE_LAIR);
        outcome_begin();
    } else {
        for (i = 0; i < BOSSES; i++) { if (kingdom_charts(i)) kingdom.boss[kingdom.n++] = i; LOOP_PAD(); }
        if (kingdom.n) kingdom.chart = kingdom.wanted = bosses_chart(kingdom.boss[0], 0);
    }
    story_effects(s->screen == KINGDOM_RESULT ? KINGDOM_BANK_RESULT : KINGDOM_BANK_CHOICE);
    entry[1] = kingdom_file(file)[0]; entry[2] = kingdom_file(file)[1];
    party_load_with(s, qpro_with(list, 1), music);
}
static s32 kingdom_scene_fill(const s32 *node) { return story_scene->screen == KINGDOM_BOSSES ? bosses_fill(node) : story_scene->screen == KINGDOM_RESULT ? outcome_fill(node) : window_fill(node); }
static s32 kingdom_scene_step(struct party_scene *s, u32 input) { return s->screen == KINGDOM_BOSSES ? bosses_step(s, input) : s->screen == KINGDOM_RESULT ? outcome_step(s, input) : map_step(s, input); }
