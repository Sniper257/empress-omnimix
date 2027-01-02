/* LINCLE KINGDOM of Lincle's PS2 game, by the arcade's rules (its program of 2012-09-03, CBossGameData and CBossPlayGameData).
 * STANDARD with one player begins on a map. Every song of the game meets an enemy of the place that was chosen there; a cleared
 * one beats it, for experience, DERA and at times a jewel. Three songs and the EXTRA STAGE that have something in common, each
 * boss's place its own, give a piece of that boss, and the pieces open its charts. The bosses wait in the seventh place, in the
 * place of the EXTRA STAGE's song select. Included by event.c.
 * What the arcade had from its network is not here: other players' helpers. The levels of the three treasures are bought (shop.c).
 * Ours: a beaten boss's chart is open in every folder (the arcade sold that for DERA on its site). */
enum { BOSS_VERSION, BOSS_GENRE, BOSS_ARTIST, BOSS_FIRST, BOSS_LENGTH, BOSS_NOTES, BOSS_LETTERS, BOSS_SECOND, BOSS_LAST, BOSSES };     /* what its four songs have in common; the three that are opened by others */
#define PLACE_BOSSES 6                  /* of the map's; the tower after it needs PASELI */
#define KINGDOM_LEVELS 99
#define KINGDOM_JEWELS 12
#define KINGDOM_EXPERIENCE 2500000
#define KINGDOM_DERA 999999
#define KINGDOM_COMBO 99
enum { TREASURE_DERA, TREASURE_EXPERIENCE, TREASURE_RANK, TREASURES };
#define KINGDOM_BONUS(level) (500 + 200 * ((level) - 1))
/* what a player keeps */
struct kingdom_kept {
    u32 experience, dera, pieces[BOSSES], feathers, beaten;     /* a bit a chart: boss + 9 * chart; a feather can be lost */
    u16 jewels;
    u8 combo, treasure[TREASURES];
    u8 enemy[8];                        /* those that were beaten, a bit each: the gallery's */
};
#define kd_kept ((struct kingdom_kept *)(sdb.event->kingdom->state + 4))
/* and what a game brings */
static struct {
    s32 on, map, place, boss, stage;    /* the map as it was at the beginning; whose pieces the place has */
    struct kingdom_stage { u16 key; u8 chart, enemy, met, won; u32 notes; } song[KINGDOM_STAGES];
    s32 experience, dera, piece, jewel[KINGDOM_STAGES];
} kd;

/* The arcade's numbers, for all that is asked of the player */
static const struct {
    u8 pieces[3];                       /* that open NORMAL, HYPER, ANOTHER */
    u8 rank[3];                         /* a feather's DJ LEVEL, 0 = AAA */
    u8 gauge;                           /* and the gauge option: 3 EX-HARD, 1 HARD, 0 any; on the second map the first one's bosses ask for none */
    u8 place[2][3];                     /* the levels that open the last three places of each map */
    u8 song[2][5];                      /* and those that bring songs: bits 16 to 20 and 9 to 13 of ev_kept[4] */
} kingdom_rule = { { 5, 10, 15 }, { 2, 1, 0 }, 3, { { 6, 14, 20 }, { 37, 40, 46 } }, { { 2, 8, 16, 25, 31 }, { 4, 10, 18, 28, 34 } } };

#define kingdom_there() (sdb.event && sdb.event->kingdom)
#define kingdom_on() (kd.on)
#define kingdom_bosses() (kd.on && kd.place == PLACE_BOSSES)       /* this game goes to them */
#define FEATHER(boss, chart) (1u << ((boss) + BOSSES * (chart)))
static s32 kingdom_feather(s32 boss, s32 chart) { return (kd_kept->feathers & FEATHER(boss, chart)) != 0; }
static s32 kingdom_pieces(s32 boss) { return story_ones(kd_kept->pieces[boss]); }
/* 0 the first map, 1 the second, once the first one's last boss is beaten */
static s32 kingdom_beaten(s32 boss) { return ((kd_kept->feathers | kd_kept->beaten) & (FEATHER(boss, 0) | FEATHER(boss, 1) | FEATHER(boss, 2))) != 0; }
static s32 kingdom_map(void) { return kingdom_beaten(BOSS_FIRST); }
/* the boss whose pieces a place has, -1 = none */
static s32 kingdom_boss_of(s32 place)
{
    static const signed char boss[2][PLACE_BOSSES + 1] = { { -1, -1, -1, BOSS_VERSION, BOSS_GENRE, BOSS_ARTIST, -1 },
                                                         { BOSS_VERSION, BOSS_GENRE, BOSS_ARTIST, BOSS_LENGTH, BOSS_NOTES, BOSS_LETTERS, -1 } };
    return boss[kingdom_map()][place];
}
static s32 kingdom_chart_open(s32 boss, s32 chart)
{
    if (boss == BOSS_LAST) return kingdom_feather(BOSS_LAST, chart);
    if (boss == BOSS_FIRST || boss == BOSS_SECOND) return kingdom_feather(boss - 1, chart) && kingdom_feather(boss - 2, chart) && kingdom_feather(boss - 3, chart);
    return kingdom_pieces(boss) >= ev_need(kingdom_rule.pieces[chart]);
}
static u32 kingdom_charts(s32 boss)
{
    u32 charts = 0;
    s32 d;
    if (sdb.event->song[boss] == NOSLOT) return 0;
    for (d = 0; d < 3; d++) { if (kingdom_chart_open(boss, d)) charts |= 1u << d; LOOP_PAD(); }
    return charts;
}

/* experience that the levels take */
static u32 kingdom_from(s32 level)
{
    static const u8 thousands[] = { 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 12, 14, 16, 18, 20, 22, 24, 26, 28, 30, 34, 38, 42, 46, 50, 54, 58, 62, 66, 70, 80, 90, 100, 110, 120, 130, 140, 150, 160, 170, 190, 210, 230, 250 };       /* halves */
    if (level > KINGDOM_LEVELS) return ~0u;
    if (level <= 45) return thousands[level - 1] * 500;
    if (level <= 51) return 125000 + (level - 45) * 10000;
    if (level == 52) return 200000;
    if (level <= 82) return 200000 + (level - 52) * 20000;
    return 800000 + (level - 82) * 100000;
}
static s32 kingdom_level_of(u32 experience)
{
    s32 level = 1;
    while (level < KINGDOM_LEVELS && experience >= kingdom_from(level + 1)) { level++; LOOP_PAD(); }
    return level;
}
#define kingdom_level() kingdom_level_of(kd_kept->experience)
static s32 kingdom_place_open(s32 place)
{
    s32 boss;
    if (place < 3) return 1;
    if (place < PLACE_BOSSES) return kingdom_level() >= kingdom_rule.place[kingdom_map()][place - 3];
    for (boss = 0; place == PLACE_BOSSES && boss < BOSSES; boss++) { if (kingdom_charts(boss) & 1) return 1; LOOP_PAD(); }
    return 0;
}

/* The enemies: experience, DERA, a jewel (12: any) and how likely that is, of a hundred. The last nine are the bosses. */
struct kingdom_enemy { u16 experience, dera; u8 jewel, chance; };
enum { KINGDOM_ENEMIES = 63, ENEMY_BOSS = 54, ANY_JEWEL = KINGDOM_JEWELS };
static const struct kingdom_enemy kingdom_enemies[KINGDOM_ENEMIES] = {
    { 80, 80, 0, 10 }, { 100, 160, 1, 10 }, { 200, 240, 12, 50 }, { 10, 640, 2, 10 }, { 20, 800, 3, 10 }, { 30, 1600, 12, 50 }, { 50, 400, 4, 10 }, { 70, 560, 5, 10 },
    { 200, 1600, 12, 50 }, { 100, 160, 6, 10 }, { 120, 240, 7, 10 }, { 240, 320, 12, 50 }, { 20, 800, 8, 10 }, { 30, 960, 9, 10 }, { 40, 1920, 12, 50 }, { 60, 480, 10, 10 },
    { 80, 640, 11, 10 }, { 120, 960, 12, 50 }, { 70, 560, 12, 10 }, { 80, 640, 12, 10 }, { 100, 800, 12, 50 }, { 300, 2400, 12, 100 }, { 400, 100, 0, 10 }, { 500, 200, 1, 10 },
    { 800, 300, 12, 50 }, { 50, 800, 2, 10 }, { 100, 1000, 3, 10 }, { 150, 2000, 12, 50 }, { 250, 500, 4, 10 }, { 350, 700, 5, 10 }, { 600, 1200, 12, 50 }, { 500, 200, 6, 10 },
    { 600, 300, 7, 10 }, { 800, 400, 12, 50 }, { 1000, 800, 12, 100 }, { 100, 1000, 8, 10 }, { 150, 1200, 9, 10 }, { 200, 1600, 12, 50 }, { 400, 2200, 12, 100 }, { 300, 600, 10, 10 },
    { 400, 800, 11, 10 }, { 800, 1000, 12, 50 }, { 1000, 1400, 12, 100 }, { 350, 700, 12, 10 }, { 400, 800, 12, 10 }, { 500, 1000, 12, 50 }, { 1000, 2200, 12, 100 }, { 200, 600, 12, 50 },
    { 400, 800, 12, 50 }, { 800, 1400, 12, 50 }, { 1200, 1600, 12, 50 }, { 1400, 2400, 12, 50 }, { 1600, 3200, 12, 50 }, { 2400, 4800, 12, 50 }, { 240, 320, 12, 50 }, { 40, 1920, 12, 50 },
    { 120, 960, 12, 50 }, { 400, 1500, 12, 50 }, { 1000, 800, 12, 50 }, { 400, 2200, 12, 50 }, { 1000, 1400, 12, 50 }, { 1500, 2000, 12, 50 }, { 2000, 3000, 12, 50 }
};
/* who waits in a place, and up to which number of a hundred */
static const struct { u8 enemy, upto; } kingdom_waits[2][PLACE_BOSSES + 1][4] = {
    { { { 0, 50 }, { 1, 90 }, { 2, 100 }, { 0, 0 } },
      { { 3, 50 }, { 4, 90 }, { 5, 100 }, { 0, 0 } },
      { { 6, 50 }, { 7, 90 }, { 8, 100 }, { 0, 0 } },
      { { 9, 50 }, { 10, 90 }, { 11, 100 }, { 0, 0 } },
      { { 12, 50 }, { 13, 90 }, { 14, 100 }, { 0, 0 } },
      { { 15, 50 }, { 16, 90 }, { 17, 100 }, { 0, 0 } },
      { { 18, 50 }, { 19, 80 }, { 20, 95 }, { 21, 100 } } },
    { { { 22, 50 }, { 23, 90 }, { 24, 100 }, { 0, 0 } },
      { { 25, 50 }, { 26, 90 }, { 27, 100 }, { 0, 0 } },
      { { 28, 50 }, { 29, 90 }, { 30, 100 }, { 0, 0 } },
      { { 31, 50 }, { 32, 90 }, { 33, 98 }, { 34, 100 } },
      { { 35, 50 }, { 36, 90 }, { 37, 98 }, { 38, 100 } },
      { { 39, 50 }, { 40, 90 }, { 41, 98 }, { 42, 100 } },
      { { 43, 50 }, { 44, 90 }, { 45, 98 }, { 46, 100 } } }
};
static s32 kingdom_meet(s32 place)
{
    s32 roll = kingdom_random(100) + 1, i;
    for (i = 0; i < 4; i++) { if (roll <= kingdom_waits[kd.map][place][i].upto) return kingdom_waits[kd.map][place][i].enemy; LOOP_PAD(); }
    return 0;
}
/* how likely a jewel is, in tenths: from the enemies beaten one after the other */
static s32 kingdom_luck(void) { return kd_kept->combo > 98 ? 20 : 10 + kd_kept->combo / 10; }
static s32 kingdom_times(s32 value, s32 treasure)
{
    static const u8 tenths[] = { 10, 11, 15, 30, 50, 100 };
    s32 level = kd_kept->treasure[treasure];
    return value * tenths[level < 6 ? level : 5] / 10;
}
static s32 kingdom_jewel(s32 enemy)
{
    const struct kingdom_enemy *e = &kingdom_enemies[enemy];
    if ((kingdom_random(100) + 1) * 10 / kingdom_luck() > e->chance) return -1;
    return e->jewel == ANY_JEWEL ? kingdom_random(KINGDOM_JEWELS) : e->jewel;
}

/* What the four songs of a game have in common for a boss: the number of a piece, -1 = nothing */
static s32 kingdom_common(s32 boss)
{
    const struct kingdom_song *of[4];
    s32 i, v[4];
    for (i = 0; i < 4; i++) {
        u32 key = kd.song[i].key;
        if (!kd.song[i].met || key < SONG_KEY || key == NOSLOT) return -1;
        of[i] = &sdb.event->kingdom->of[key - SONG_KEY];
        LOOP_PAD();
    }
    if (boss == BOSS_LETTERS) {
        for (i = 0; i < 4; i++) { if (of[i]->last != of[(i + 1) & 3]->first) return -1; LOOP_PAD(); }
        return of[0]->first >= 'a' && of[0]->first <= 'z' ? of[0]->first - 'a' : -1;
    }
    for (i = 0; i < 4; i++) {
        v[i] = boss == BOSS_VERSION ? of[i]->version : boss == BOSS_GENRE ? of[i]->genre - 1 : boss == BOSS_ARTIST ? of[i]->artist - 1 :
               boss == BOSS_LENGTH ? (of[i]->length < 32 ? of[i]->length : 32) : (s32)kd.song[i].notes / 100;
        if (v[i] != v[0]) return -1;
        LOOP_PAD();
    }
    return v[0];
}
static void kingdom_stage_begins(s32 stage, s32 boss)
{
    if (stage < KINGDOM_STAGES) kd.song[stage].enemy = boss >= 0 ? ENEMY_BOSS + boss : kingdom_meet(kd.place);
}
static void kingdom_begin(s32 place)
{
    s32 i;
    kd.on = 1; kd.map = kingdom_map(); kd.place = place; kd.boss = kingdom_boss_of(place); kd.stage = 0;
    for (i = 0; i < KINGDOM_STAGES; i++) { kd.song[i].key = NOSLOT; kd.song[i].met = kd.song[i].won = 0; LOOP_PAD(); }
}

/* a boss was played on a chart; fair: with the player's own hands */
static s32 kingdom_judge(s32 boss, s32 chart, s32 cleared, s32 fair, s32 rank, s32 gauge)
{
    s32 first = boss <= BOSS_FIRST, level = kd_kept->treasure[TREASURE_RANK];
    s32 needs = kingdom_rule.rank[chart];
    if (first) needs = level >= 2 ? 7 : needs + level;
    else if (level > 4) needs = 7;
    else if (boss == BOSS_LAST) needs += level > 3;
    else needs += level > 3 ? 2 : level > 2;
    if (ev_test) return cleared;
    return cleared && fair && rank <= needs && ((first && kingdom_map()) || gauge == kingdom_rule.gauge);
}
static void kingdom_boss(s32 boss, s32 chart, s32 won)
{
    struct kingdom_kept *kept = kd_kept;
    if (kingdom_feather(boss, chart)) return;                   /* it stays beaten */
    if (won) {
        kept->feathers |= FEATHER(boss, chart); kept->beaten |= FEATHER(boss, chart);
        event_wins(1u << boss);
        pools_stale = (1u << NPOOL) - 1;
    } else if (boss == BOSS_FIRST || boss >= BOSS_SECOND) {
        s32 lost;
        for (lost = boss == BOSS_FIRST ? 0 : BOSS_FIRST + 1; lost < boss; lost++) { kept->feathers &= ~FEATHER(lost, chart); LOOP_PAD(); }
    }
}
/* charts (bits) of slot k that no feather has opened yet */
static u32 kingdom_closed(s32 k)
{
    s32 i = kingdom_there() && !event_all() ? event_of(k) : -1;
    if (i < 0 || i >= BOSSES) return 0;
    return ~(kd_kept->beaten >> i & 1 | (kd_kept->beaten >> (BOSSES + i) & 1) << 1 | (kd_kept->beaten >> (2 * BOSSES + i) & 1) << 2) & 7;
}

/* the songs of the levels up to this one */
static void kingdom_prizes(s32 level)
{
    u32 won = 0;
    s32 i;
    for (i = 0; i < 5; i++) {
        if (level >= kingdom_rule.song[0][i]) won |= 1u << (16 + i);
        if (level >= kingdom_rule.song[1][i]) won |= 1u << (9 + i);
        LOOP_PAD();
    }
    event_wins(won);
}
/* The game is over: all it brought. The result (kingdom_screens.c) tells it from kd and from the player as he was before. */
static struct kingdom_kept kingdom_before;
static s32 kingdom_complete;            /* the twelve jewels are together */
static void kingdom_finish(void)
{
    struct kingdom_kept *kept = kd_kept;
    s32 i, boss = kd.boss, level = kingdom_level();
    kingdom_before = *kept;
    kd.experience = kd.dera = kingdom_complete = 0; kd.piece = -1;
    if (boss >= 0) {
        kd.piece = kingdom_common(boss);
        if (kd.piece >= 0) {
            if (kept->pieces[boss] >> kd.piece & 1) kd.piece = -1;
            else kept->pieces[boss] |= 1u << kd.piece;
        }
    }
    for (i = 0; i < KINGDOM_STAGES; i++) {
        kd.jewel[i] = -1;
        if (!kd.song[i].met || !kd.song[i].won) continue;
        kept->enemy[kd.song[i].enemy >> 3] |= 1 << (kd.song[i].enemy & 7);
        kd.experience += kingdom_times(kingdom_enemies[kd.song[i].enemy].experience, TREASURE_EXPERIENCE);
        kd.dera += kingdom_times(kingdom_enemies[kd.song[i].enemy].dera, TREASURE_DERA);
        kd.jewel[i] = kingdom_jewel(kd.song[i].enemy);
    }
    for (i = 0; i < KINGDOM_STAGES; i++) {
        if (kd.song[i].met && kd.song[i].won && kept->combo < KINGDOM_COMBO) kept->combo++;
        if (kd.jewel[i] >= 0) kept->jewels |= 1u << kd.jewel[i];
        LOOP_PAD();
    }
    if (kept->jewels == (1u << KINGDOM_JEWELS) - 1) {
        kingdom_complete = 1; kept->jewels = 0; kept->combo = 0;
        kd.experience += KINGDOM_BONUS(level); kd.dera += 3 * KINGDOM_BONUS(level);
    }
    kept->experience = kept->experience + kd.experience > KINGDOM_EXPERIENCE ? KINGDOM_EXPERIENCE : kept->experience + kd.experience;
    kept->dera = kept->dera + kd.dera > KINGDOM_DERA ? KINGDOM_DERA : kept->dera + kd.dera;
    kingdom_prizes(kingdom_level());
    kd.on = 0;
}
