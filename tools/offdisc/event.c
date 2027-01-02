/* SIRIUS's events for STANDARD of SIRIUS PS2. PARALLEL ROTATION, with rules as short as EMPRESS's home version made its own
 * event's: three stages of songs from one older style, hard enough together, open its folder on the EXTRA STAGE; a song cleared there
 * gives its key; the keys of a folder's three songs, and an A or better on the last one, open its secret one; clearing a secret
 * one when all five were cleared leads to the ONE MORE EXTRA STAGE. Without a folder, the first event's extra song, on a chart as hard as the
 * three stages were (the arcade's levels, its program of 2009-12-21); extra_rules says what on it leads to the ONE MORE EXTRA STAGE with its
 * second song on the same chart, until that one is won. Included by songdb.c. */
enum { EV_RED, EV_HAPPY, EV_DISTORTED, EV_GOLD, EV_TROOPERS, EV_OPENING, EV_MORE };             /* event.folder: a style's; the first event's; ONE MORE */
enum { EV_LAST = 20, EV_FIRST, EV_BONUS, EV_PREVIEW };                                                      /* event.song after the folders' four each */
#define EV_LEVELS 21                    /* of the three stages together, DP's one higher each */
#define EV_KIND (*(s32 *)0x794710)      /* of the stage to come: 1 extra, 3 extra with a folder of its own, 10 one more with a song given */
#define EV_EXTRA (*(u8 *)0x794714)      /* there is one */
#define EV_GOES_ON (*(u8 *)0x79471c)
#define EV_STAGE (*(s32 *)0x2ad264)     /* 2 final, 3 extra, 4 one more */
#define EV_SONG (*(s32 *)0x2ad258)
#define EV_CHART (*(s32 *)0x2ad260)
#ifndef EVENT_TEST
#define ev_game_stage(scene) ((void (*)(u8 *))0x173520)(scene)
#define ev_standard() (((s32 (*)(u8 *))0x1d8520)(((u8 *(*)(void))0x168600)()) == 1)
#define ev_difficulty(d) ((void (*)(u8 *, s32))0x1d85b0)(((u8 *(*)(void))0x168600)(), d)        /* that song select begins with */
#define ev_second() (((s32 (*)(u8 *))0x1959a0)(((u8 *(*)(void))0x1686f0)()) == 1)               /* 2P plays alone */
#define ev_result(player) ((const s32 *)(((u8 *(*)(u8 *, s32))0x1e1f70)(((u8 *(*)(void))0x168680)(), player)))
#define ev_options(side) (((u8 *(*)(u8 *, s32))0x198b30)(((u8 *(*)(void))0x1686d0)(), ((s32 (*)(u8 *))0x1959a0)(((u8 *(*)(void))0x1686f0)())) + (side) * 0x38)
#define ev_easy(side) (((s32 (*)(u8 *, s32))0x1d8090)(ev_options(0), side))      /* 1 EASY, 2 ASSIST EASY (through ReMOD) */
#define ev_hard_kind(side) (((s32 (*)(u8 *, s32))0x1d8050)(ev_options(0), side))      /* 1 HARD, 2 HAZARD, 3 EX-HARD (through ReMOD) */
#define ev_hard(player) hard_option(player)
#define ev_gauge(player) ((s32 (*)(s32))0x204cf0)(player)                                       /* %, of the song just played */
#endif
/* of a result: notes, failed, PGREAT .. POOR */
#define EV_NOTES 2
#define EV_FAILED 22
#define EV_JUDGED 7
#define ev_kept ((u32 *)(sdb.event->state + 4))                 /* [0..3] keys SP, DP; [4] songs won; [5] ev_plays, from bit 8 the rewards popup.c has shown, then the two items that were announced; [6] customize_render.c's; [7] home version songs, then those popup.c has shown, then the prizes it has (prizes.c); [8] ranks had, bit 0 AAA .. 2 A, from bit 3 the folders whose secret song is open, from bit 8 the songs it has shown; [9] party.c's */

static s32 event_of(s32 k)
{
    s32 i;
    for (i = 0; i < EVENT_SONGS; i++) { if (sdb.event->song[i] == SONG_KEY + k) return i; LOOP_PAD(); }
    return -1;
}
/* The home version songs: each is won by something of its own that fits it, in the way of EMPRESS's (launcher/courses.h has them in this order) */
enum { HOME_PARTY, HOME_FAST, HOME_RANDOM, HOME_EARLY, HOME_RIPPLES, HOME_MORE, HOME_TEMPO, HOME_SIRIUS, HOME_COURSES, HOME_DROP, HOME_COMBO };
#define HOME_ALL ((1u << HOME_SONGS) - 1)
#define EVENT_ALL ((1u << EVENT_SONGS) - 1)
#define ev_home ev_kept[7]
#define ev_ranks ev_kept[8]
#define ev_plays ev_kept[5]             /* clears with RANDOM (Resort Anthem: MIRROR; 3 bits), then STANDARD was cleared, then the code SNIPER */
#define PLAYS_TURNED(n) ((n) & 7)
#define PLAYS_STANDARD (1u << 3)
#define PLAYS_ALL (1u << 4)
/* nothing is locked: the launcher's setting, or the code that opens the frames, the gallery and PARTY MODE's events with the songs */
static s32 event_all(void) { return sdb.event->open || ev_plays & PLAYS_ALL; }
/* the code TEST: until the game is started anew, one is enough of all that is counted, and any way of playing */
static u32 ev_test;
#define ev_need(n) (ev_test ? 1 : (n))
static s32 party_song(s32 k), party_song_won(void), party_first(void);      /* party.c */
static void lincle_code(u32 done);      /* lincle_event.c */
static s32 home_locked(s32 k)
{
    s32 i;
    for (i = 0; i < HOME_SONGS; i++) { if (sdb.event->home[i] == SONG_KEY + k) return !(ev_home >> i & 1); LOOP_PAD(); }
    return 0;
}
s32 qpro_locked(s32 k);                 /* qpro_screen.c */
void qpro_song_won(s32 won);
static s32 event_waits(void);
static s32 event_locked(s32 k)
{
    s32 i = sdb.event && !event_all() ? event_of(k) : -1;
    if (i >= 0) return !(ev_kept[4] >> i & 1) && k != event_waits();
    return sdb.event && !event_all() && (home_locked(k) || qpro_locked(k) || (party_song(k) && !party_song_won()));
}
static s32 song_played(s32 k)
{
    s32 i;
    for (i = 0; i < 10; i++) { if (slot_save(k, i / 5 * 2, i % 5)[0xf] >> 5) return 1; LOOP_PAD(); }
    return 0;
}
/* one that had to be won, was, and has not been played since */
s32 song_new(s32 k)
{
    s32 i;
    if (!sdb.event || event_all() || event_locked(k)) return 0;
    if (song_played(k)) return 0;
    if (event_of(k) >= 0 || party_song(k)) return 1;
    for (i = 0; i < HOME_SONGS; i++) { if (sdb.event->home[i] == SONG_KEY + k) return 1; LOOP_PAD(); }
    return 0;
}
static u32 *event_key(s32 i, s32 d, u32 *bit)
{
    s32 n = i * 3 + d;
    *bit = 1u << (n & 31);
    return ev_kept + (course_side() ? 2 : 0) + (n >> 5);
}
#define event_won(i) (ev_kept[4] >> (i) & 1)
#define SECRET(f) (1u << (3 + (f)))      /* in ev_ranks */
static s32 event_has(s32 i, s32 d)
{
    u32 bit, *keys = event_key(i, d, &bit);
    return (*keys & bit) != 0;
}
/* PARALLEL ROTATION's folder stands in the ordinary song select, which asks before it opens; behind its gate song select begins
 * anew with nothing else in it. */
u32 event_inside;                       /* through the gate */
static struct { s32 song, row, on, titled; } event_cursor;      /* there: which of the folder's four it is at, -1 none yet; the last way was on */
#define event_cursor_new() (event_cursor.song = -1, event_cursor.row = event_cursor.titled = 0)
u32 event_asks = 0x2a;                  /* songdb.S: the folder that asks first, ~0 none; EMPRESS PLACE's number */
/* whether the key of a song there was won */
static s32 event_key_won(s32 k, s32 d) { s32 i = event_inside ? event_of(k) : -1; return i >= 0 && event_has(i, d); }
static s32 event_on(void) { return rotation_on() && sdb.event->folder >= 0 && EV_STAGE >= 3 && ev_standard(); }

/* What the extra stages ask of the player, for each game (GAME_*); of the first event: three stages with this DJ LEVEL, their levels added
 * for its NORMAL, HYPER and ANOTHER chart; for one more song the chart, DJ LEVEL and gauge on the first. DJ LEVEL: 0 AAA, 1 AA .. */
static const struct extra_rule {
    u8 rank, levels[3];
    u8 more_chart, more_rank, more_gauge;   /* chart and those below it do not do; the gauge: 3 EX-HARD, 1 HARD of any kind, 0 any */
    u8 more_written;                    /* with the notes as they are written */
    u8 more_alone;                      /* that song is then played with HARD and no other option */
    u8 earned;                          /* the EXTRA STAGE itself has the arcade's condition, not every cleared third stage */
    u8 again;                           /* the first event comes back when its songs are won, too */
    u8 hardest;                         /* that song select begins with its hardest chart that is open, not with what was selected */
    u8 last;                            /* the first event asks the arcade's condition of the third stage, too */
} extra_rules[] = {
    { 1, { 10, 10, 10 }, 0, 1, 0, 0, 0, 0, 0, 0, 0 },
    { 1, { 15, 25, 31 }, 2, 0, 1, 1, 1, 0, 0, 1, 1 },
    { 1, { 15, 25, 31 }, 2, 0, 3, 1, 0, 1, 1, 1, 1 },
};
#define extra_asks (&extra_rules[skin.home_game ? skin.home_game - 1 : 0])
/* The first event is for three stages with a DJ LEVEL and without what event_fair refuses; the sum of their levels says how hard a chart it has */
static s32 opening_levels, folder_levels;                       /* -1: not this time */
static s32 all_ranked;                  /* every stage so far with that DJ LEVEL */
static s32 event_opening(void) { const u8 *levels = extra_asks->levels; return ev_test || opening_levels >= levels[2] ? 2 : opening_levels >= levels[1] ? 1 : opening_levels >= levels[0] ? 0 : -1; }

/* the first event comes back until its song is won, and the one that can follow it */
static s32 first_open(void) { return extra_asks->again || !(ev_kept[4] >> EV_FIRST & 1) || (sdb.event->song[EV_BONUS] != NOSLOT && !(ev_kept[4] >> EV_BONUS & 1)); }

/* the slot of the first event's song, which stands among all others on the EXTRA STAGE, in its style's folder, where the cursor waits
 * (arcade 0x45ad10); -1 none; and which of a slot's charts are there */
static s32 event_waits(void) { return event_on() && sdb.event->folder == EV_OPENING ? sdb.event->song[EV_FIRST] - SONG_KEY : -1; }
static u32 event_opened(s32 k, u32 charts) { return k >= 0 && k == event_waits() && !(ev_kept[4] >> EV_FIRST & 1) ? charts & ((2u << event_opening()) - 1) : charts; }

/* whether chart d of slot k is the EXTRA STAGE's: in its folder, or the first event's */
static s32 event_lists(s32 k, s32 d)
{
    s32 i, f, first;
    if (!event_on() || d > 2 || (i = event_of(k)) < 0) return 0;
    f = sdb.event->folder;
    if (f > EV_TROOPERS) return f == EV_OPENING && i == EV_FIRST && event_opened(k, 7) >> d & 1;
    first = f * 4;
    return i >= first && i < first + 3 || (i == first + 3 && (event_won(i) || ev_ranks & SECRET(f)));
}
/* the chart of slot k that folder shows for a difficulty: the highest it lists at or under it, or its lowest; -1 none */
static s32 event_chart(s32 k, u32 charts, s32 d)
{
    s32 i, best = -1;
    for (i = 0; i < 3; i++) { if (charts >> i & 1 && event_lists(k, i) && (best < 0 || i <= d)) best = i; LOOP_PAD(); }
    return best;
}

static s32 event_experts(void)
{
    s32 n = 0, i, j;
    if (!sdb.courses || !sdb.courses->ready) return 0;
    for (i = 0; i < 16 * 3; i++) {                              /* a course's judgements by difficulty; none: not played */
        const short *judged = (const short *)(sdb.courses->results[1] + 0x4ec4 + (course_side() ? 480 : 0) + i * 10);
        for (j = 0; j < 5; j++) { if (judged[j]) { n++; break; } LOOP_PAD(); }
        LOOP_PAD();
    }
    return n;
}
static void home_won(u32 won)
{
    if (won & ~ev_home) pools_stale = (1u << NPOOL) - 1;
    ev_home |= won;
}
#include "resort_event.c"
/* What the saved scores say, SP and DP together: JET WORLD for fast songs, Clione for the oldest, Space Dog for SIRIUS's, 少年リップルズ
 * for all three charts of a song, 雪上断火 for HARD where the tempo changes, Ignited Night for full combos; ♥LOVE² シュガ→♥ for
 * PARTY MODE's first event, or a cleared STANDARD where there is none */
static void home_check(void)
{
    s32 k, d, mode, fast = 0, early = 0, own = 0, ripples = 0, tempo = 0, combo = 0;
    u32 won = 0;
    if (!sdb.event) return;
    if (skin.home_game == GAME_RESORT) { resort_check(); return; }
    if (skin.home_game == GAME_LINCLE) return;
    for (k = 0; k < (s32)sdb.n_new; k++) {
        const short *bpm = (const short *)(slot_summary(k) + SUM_BPM);
        s32 of = sdb.event->version[k], best = 0, all = 0;
        for (mode = 0; mode < 3; mode += 2) {
            s32 three = 1;
            for (d = 0; d < 3; d++) {
                const u8 *r = slot_save(k, mode, d);
                s32 lamp = r[15] >> 5, rank = r[11] >> 4;
                LOOP_PAD();
                three &= lamp >= 3;
                if (lamp > best) best = lamp;
                if (lamp && rank < 3) ev_ranks |= 1u << rank;
            }
            all |= three;
        }
        if (best < 3) continue;
        fast += bpm[0] >= 170 || bpm[1] >= 170;
        early += of && of <= 4;
        own += of == 17;
        ripples += all;
        tempo += best >= 5 && bpm[0] > 0 && bpm[1] > 0 && bpm[0] != bpm[1];     /* a steady one has -1 as its second */
        combo += best >= 6;
    }
    if (party_first()) won |= 1u << HOME_PARTY;
    if (fast >= ev_need(5)) won |= 1u << HOME_FAST;
    if (PLAYS_TURNED(ev_plays) >= (u32)ev_need(5)) won |= 1u << HOME_RANDOM;
    if (early >= ev_need(4)) won |= 1u << HOME_EARLY;
    if (ripples >= ev_need(3)) won |= 1u << HOME_RIPPLES;
    if (tempo >= ev_need(3)) won |= 1u << HOME_TEMPO;
    if (own >= ev_need(17)) won |= 1u << HOME_SIRIUS;
    if (combo >= ev_need(3)) won |= 1u << HOME_COMBO;
    home_won(won);
}
/* Codes (mod_menu.c), a letter at a time: SIRIUS (Resort Anthem: RESORT) opens the home version songs and PARTY MODE's, ROTATION (TRAVEL)
 * the event's, SNIPER (ANTHEM) everything; TEST makes everything easy to win, RELOCK takes back all that was won, but not the scores, AUTO
 * (DEMO in the later two, whose songs give no U) has every song played (auto_play.c), and no more when it comes again. Lincle's: LINCLE for
 * STEP UP, KINGDOM, QPRO for everything. Which one this letter ended, 0 none, CODE_OFF for AUTO's end. */
#define CODES 6
#define CODE_OFF (CODES + 1)
static u32 event_code(u32 letter)
{
    static const char words[3][CODES][9] = { { "SIRIUS", "ROTATION", "TEST", "RELOCK", "SNIPER", "AUTO" }, { "RESORT", "TRAVEL", "TEST", "RELOCK", "ANTHEM", "DEMO" },
                                                { "LINCLE", "KINGDOM", "TEST", "RELOCK", "QPRO", "DEMO" } };
    const char (*word)[9] = words[skin.home_game ? skin.home_game - 1 : 0];
    static u32 at[CODES];
    u32 i, done = 0;
    if (!rotation_on()) return 0;
    if (letter >= 'a' && letter <= 'z') letter -= 32;
    for (i = 0; i < CODES; i++) {
        at[i] = letter == (u8)word[i][at[i]] ? at[i] + 1 : letter == (u8)word[i][0];
        LOOP_PAD();
        if (word[i][at[i]]) continue;
        at[i] = 0; done = i + 1;
    }
    if (done == 1) { ev_home |= HOME_ALL | HOME_ALL << HOME_SONGS; ev_kept[9] |= 3u << 30; }          /* and nothing more about them; PARTY MODE's song too */
    if (done == 2) { ev_kept[4] |= EVENT_ALL; ev_ranks |= EVENT_ALL << 8; }
    if (done == 3) ev_test = 1;
    if (done == 4) {
        u32 scene = ev_kept[6];                                 /* CUSTOMIZE's */
        for (i = 0; i < 10; i++) { ev_kept[i] = 0; LOOP_PAD(); }
        ev_kept[6] = scene;
    }
    if (done == 5) ev_plays |= PLAYS_ALL;
    if (done && skin.home_game == GAME_LINCLE) lincle_code(done);
    if (done == 6) { auto_code = !auto_code; return auto_code ? done : CODE_OFF; }
    if (done) pools_stale = (1u << NPOOL) - 1;
    return done;
}

static s32 event_folder(void)
{
    s32 i, f, version = 0;
    if (skin.home_game != GAME_SIRIUS) return -1;
    for (i = 0; i < 3; i++) {
        s32 key = sdb.event->stage[i], of = key >= SONG_KEY && key != NOSLOT ? sdb.event->version[key - SONG_KEY] : 0;
        if (i && of != version) return -1;
        version = of;
        LOOP_PAD();
    }
    f = version - 11;
    return f >= EV_RED && f <= EV_TROOPERS && sdb.event->song[f * 4] != NOSLOT && (ev_test || folder_levels >= EV_LEVELS) ? f : -1;
}

/* a result: 0 = AAA */
static s32 event_rank(const s32 *result)
{
    s32 notes = result[EV_NOTES], n = notes ? 8 - (result[EV_JUDGED] * 2 + result[EV_JUDGED + 1]) * 9 / (2 * notes) : 7;
    return n < 0 ? 0 : n > 7 ? 7 : n;
}
static s32 event_combo(const s32 *result)
{
    return result[EV_JUDGED] + result[EV_JUDGED + 1] + result[EV_JUDGED + 2] == result[EV_NOTES] && !result[EV_JUDGED + 3] && !result[EV_JUDGED + 4];
}
/* with the player's own hands; strict: SIRIUS refuses EASY too, the others RANDOM and MIRROR */
static s32 event_fair(s32 second, s32 strict)
{
    s32 side, last = course_side() ? 1 : second;
    if (legacy_used) return 0;
    for (side = course_side() ? 0 : second; side <= last; side++) {
        const s32 *o = (const s32 *)ev_options(side);           /* +4 RANDOM, +8 MIRROR, +0x1c AUTO SCRATCH, +0x20 5KEYS */
        if (ev_easy(side) > (!strict || skin.home_game >= GAME_RESORT) || o[7] || o[8] || (strict && skin.home_game >= GAME_RESORT && (o[1] || o[2]))) return 0;
        LOOP_PAD();
    }
    return 1;
}
/* .. for an event's folder and its songs */
static s32 event_counts(s32 second) { return event_fair(second, skin.home_game == GAME_SIRIUS); }
/* The words of a side's options (option_keys.c): those in `off` are 0 and HARD is as given, until this is called with 0: then as they were */
enum { OPTION_HARD = 6, OPTION_WORDS = 10 };
#define STORY_OFF 0x3e0                 /* EASY, HARD, AUTO SCRATCH, 5KEYS, LEGACY */
#define STEPUP_OFF 0x380               /* the last three of them */
#define MORE_OFF (STORY_OFF | 6)        /* and RANDOM, MIRROR */
static void options_away(u32 off, s32 hard)
{
    static s32 own[2][OPTION_WORDS];
    static u32 away;
    s32 side, i;
    if (off == away) return;
    for (side = 0; side < 2; side++) for (i = 0; i < OPTION_WORDS; i++) {
        s32 *option = (s32 *)ev_options(side) + i;
        if (away >> i & 1) *option = own[side][i];
        if (off >> i & 1) { own[side][i] = *option; *option = i == OPTION_HARD && hard; }
        LOOP_PAD();
    }
    away = off;
}
#include "party.c"
#ifndef EVENT_TEST
#define kingdom_random(n) ((s32)ca_random(n))
static u32 ca_random(u32 n);
#endif
#include "kingdom.c"
#include "lincle_event.c"
#include "prizes.c"

static s32 event_level(s32 key, s32 d) { return key >= SONG_KEY && key != NOSLOT ? slot_summary(key - SONG_KEY)[SUM_LEVELS + (course_side() ? 5 : 0) + d] : 0; }
/* the arcade's condition for an EXTRA STAGE; the game itself gives one for any cleared final stage */
static s32 event_extra(s32 level, const s32 *result, s32 second)
{
    level += course_side() != 0;
    return ev_test || level >= 8 || (level >= 7 && ev_gauge(second) >= 100) || (level >= 5 && event_combo(result)) || result[EV_JUDGED] + result[EV_JUDGED + 1] == result[EV_NOTES];
}

/* whether the first event's second song follows its first */
static s32 event_more(s32 d, const s32 *result, s32 second)
{
    const struct extra_rule *rule = extra_asks;
    return sdb.event->song[EV_BONUS] != NOSLOT && (ev_test || (d >= rule->more_chart && event_rank(result) <= rule->more_rank && (!rule->more_written || event_fair(second, 1)) &&
           (!rule->more_gauge || (rule->more_gauge == 1 ? ev_hard(second) : lincle_gauge(second) == rule->more_gauge))));
}

static s32 event_next(s32 key, s32 d, const s32 *result, s32 second)
{
    struct event *e = sdb.event;
    s32 k = key - SONG_KEY, i = key >= SONG_KEY && key != NOSLOT ? event_of(k) : -1, n;
    u32 bit, *keys;
    if (i < 0 || d > 2 || !event_lists(k, d)) return -1;
    if (!ev_test && !event_counts(second)) return -1;
    if (i == EV_FIRST) {
        ev_kept[4] |= 1u << i;
        return event_more(d, result, second) ? EV_BONUS : -1;           /* on the chart just played */
    }
    keys = event_key(i, d, &bit); *keys |= bit;
    ev_kept[4] |= 1u << i;
    if (i % 4 != 3) {
        n = i & ~3;
        if (ev_test || (event_won(n) && event_won(n + 1) && event_won(n + 2) && event_rank(result) <= 2)) ev_ranks |= SECRET(i / 4);
        return -1;
    }
    for (n = 0; n < 5 && !ev_test; n++) { if (!event_won(n * 4 + 3)) return -1; LOOP_PAD(); }
    return e->song[EV_LAST] == NOSLOT ? -1 : EV_LAST;
}

/* in ev_plays of Lincle's: which of its six results was seen, by what was left of the gauge (the arcade's 1005cb60) */
#define GAUGES_SEEN 8
static void gallery_gauge(s32 left)
{
    s32 n = 0;
    while (n < 5 && left <= (n ? 100 - 20 * n : 99)) { n++; LOOP_PAD(); }
    ev_plays |= 1u << (GAUGES_SEEN + n);
}
/* A song was played, in any mode (popup.c), course: in EXPERT or CLASS MODE: concon for clears with RANDOM, 雫 for a single BAD or POOR on a
 * chart of level 7 or more; resort_event.c has Resort Anthem's */
static void home_play(s32 course)
{
    s32 second, key, turned, way = skin.home_game == GAME_RESORT ? 2 : 1;                   /* the options' words: 1 RANDOM, 2 MIRROR */
    const s32 *result;
    if (!sdb.event || !play_fresh) return;
    play_fresh = 0;
    second = ev_second(); result = ev_result(second);
    if (result[EV_FAILED] || !event_fair(second, 0)) return;
    turned = ((const s32 *)ev_options(course_side() ? 0 : second))[way] || (course_side() && ((const s32 *)ev_options(1))[way]);
    if (turned && PLAYS_TURNED(ev_plays) < 5) ev_plays++;
    if (skin.home_game == GAME_RESORT) { resort_play(second, course); return; }
    if (skin.home_game == GAME_LINCLE) { gallery_gauge(ev_gauge(second)); return; }
    key = alias_key(EV_SONG);
    if (result[EV_JUDGED + 3] + result[EV_JUDGED + 4] == 1 && event_level(key < 0 ? NOSLOT : key, EV_CHART) >= ev_need(7)) home_won(1u << HOME_DROP);
}
/* A stage of STANDARD: 100sec. Kitchen Battle!! for a game with a NORMAL, a HYPER and an ANOTHER chart cleared */
static void home_stage(s32 stage, s32 d, s32 cleared)
{
    static u32 charts;
    if (!stage) charts = 0;
    if (cleared && d < 3) charts |= 1u << d;
    if (stage == 2 && cleared) ev_plays |= PLAYS_STANDARD;
    if (skin.home_game == GAME_RESORT) { resort_stage(stage, cleared); return; }
    if (skin.home_game == GAME_LINCLE) return;
    if (charts == 7 || (ev_test && charts)) home_won(1u << HOME_COURSES);
    home_check();
}

/* The next version's two songs, as EMPRESS's home version had SIRIUS's: one is there from the start; the other comes as the ONE MORE EXTRA
 * STAGE, and is won with that, after AA on the first as the EXTRA STAGE of a game with AA all through, once the home version songs are won */
static s32 preview_next(s32 key, const s32 *result, s32 second)
{
    struct event *e = sdb.event;
    s32 i;
    if (e->song[EV_PREVIEW] == NOSLOT || key != e->preview || event_won(EV_PREVIEW)) return -1;
    for (i = 0; i < HOME_SONGS && !ev_test; i++) { if (e->home[i] != NOSLOT && !(ev_home >> i & 1)) return -1; LOOP_PAD(); }
    if (!ev_test && (!all_ranked || event_rank(result) > 1 || !event_fair(second, 0))) return -1;
    ev_kept[4] |= 1u << EV_PREVIEW;
    return EV_PREVIEW;
}

/* 0x172c54, a stage of STANDARD was played: the game says what comes next, then this */
void event_stage(u8 *scene)
{
    struct event *e = sdb.event;
    s32 at = EV_STAGE, d = EV_CHART, key = alias_key(EV_SONG), second, cleared, level;
    const s32 *result;
    ev_game_stage(scene);
    if (!e) return;
    second = ev_second(); result = ev_result(second); cleared = !result[EV_FAILED];
    if (key < 0) key = NOSLOT;
    level = event_level(key, d);
    home_stage(at, d, cleared && event_fair(second, 0));
    if (at < 3) {
        s32 fair = cleared && event_fair(second, 0), ranked = fair && event_rank(result) <= extra_asks->rank;
        e->stage[at] = key;
        if (!at) { opening_levels = folder_levels = 0; all_ranked = 1; }
        all_ranked &= ranked;
        folder_levels = folder_levels >= 0 && fair && event_counts(second) ? folder_levels + level + (course_side() != 0) : -1;
        opening_levels = opening_levels >= 0 && ranked && event_fair(second, 1) ? opening_levels + level + (course_side() != 0) : -1;
    }
    event_inside = 0;
    if (!rotation_on()) return;
    if (skin.home_game == GAME_LINCLE) lincle_plays(at, key, d, result, second);
    if (at == 2) {
        e->folder = -1;
        if (!EV_KIND) return;
        if (extra_asks->earned && !event_extra(level, result, second)) { EV_KIND = 0; EV_EXTRA = 0; return; }
        if (kingdom_bosses()) { EV_KIND = 1; pools_stale = (1u << NPOOL) - 1; return; }
        e->folder = event_folder();
        if (e->folder < 0 && (!extra_asks->last || event_extra(level, result, second))) {
            if (event_opening() >= 0 && e->song[EV_FIRST] != NOSLOT && first_open()) e->folder = EV_OPENING;
        }
        EV_KIND = e->folder < 0 || e->folder == EV_OPENING ? 1 : 3;
        if (e->folder == EV_OPENING && extra_asks->hardest) ev_difficulty(event_opening());
    } else if (at == 3) {
        e->next = kingdom_bosses() ? lincle_boss(at, key, d, result, second) : !cleared ? -1 : e->folder < 0 ? preview_next(key, result, second) : event_next(key, d, result, second);
        e->folder = e->next < 0 ? -1 : EV_MORE;
        EV_KIND = e->next < 0 ? 0 : 10;
        EV_GOES_ON = e->next >= 0;
        if (e->next == EV_BONUS && extra_asks->more_alone) options_away(MORE_OFF, 1);
        if (e->next >= 0 && skin.home_game == GAME_SIRIUS) home_won(1u << HOME_MORE);                                            /* 3y3s was one itself */
    } else if (at == 4) {
        if (kingdom_bosses()) lincle_boss(at, key, d, result, second);
        else if (cleared && e->folder == EV_MORE && (ev_test || event_counts(second))) ev_kept[4] |= 1u << e->next;
        e->folder = -1;
        options_away(0, 0);
    }
    pools_stale = (1u << NPOOL) - 1;
}

/* the number the game gets for an added song, or `other` */
static s32 event_alias(s32 key, s32 other)
{
    u16 keys[1];
    keys[0] = key;
    return ensure_saves() && bind_keys(keys, 1) ? (signed char)key_alias(key) : other;
}
/* 0x173248: the song of the ONE MORE EXTRA STAGE; the game has one of EMPRESS's there */
s32 event_song(void)
{
    s32 key = sdb.event && sdb.event->next >= 0 ? sdb.event->song[sdb.event->next] : 0x61;
    return key < SONG_KEY ? key : event_alias(key, 0x61);
}

/* 0x184080: EMPRESS says something about its own event before song select; not here */
/* The gauge options that the game keeps over ONE MORE's own: which one, where it keeps whether there is one */
s32 event_easy_kept(s32 side) { return ev_easy(side); }
s32 event_hard_kept(s32 side) { return ev_hard_kind(side); }
s32 event_message(void) { return rotation_on() ? 10 : EV_KIND; }

#define EFFECT_NONE (*skin_word(0x281b70))
#if !defined(EVENT_TEST) || defined(EVENT_SCREENS)
#define SONG_DECIDE (*skin_word(0x25d6a0))              /* the sound of a chosen song, with the first of the game's own musics */
#define GATE_FRAMES 0xb3
/* what the lists play from now on: a file as in the game's table, 0 = its own */
static void list_music(const u32 *music)
{
    static u32 own[3];
    u32 *file = SOUND_FILES[LIST_FILE], i;
    if (!own[1]) for (i = 0; i < 3; i++) { own[i] = file[i]; LOOP_PAD(); }
    if (!music || !music[1]) music = own;
    for (i = 0; i < 3; i++) { file[i] = music[i]; LOOP_PAD(); }
}
/* 0x17256c, 0x15f13c, 0x16e8bc: COURSE SELECT, the tutorials' and CLASS SELECT ask for theirs */
void list_load(u8 *scene, const void *list, s32 music)
{
    if (sdb.event) list_music(music == 6 ? sdb.event->music[EVENT_FRAMES] : 0);
    ((void (*)(u8 *, const void *, s32))0x155b80)(scene, list, music);
}

/* the 3D background that is loaded next: PARALLEL ROTATION's inside it */
static void event_scene(s32 inside)
{
    static u32 own[2];
    u32 *entry = skin_word(SKIN_ENTRIES + EVENT_SCENE * 16);
    const u32 *file = inside && sdb.event->scene[1] ? sdb.event->scene : own;
    if (!own[1]) { own[0] = entry[1]; own[1] = entry[2]; }
    entry[1] = file[0]; entry[2] = file[1];
}

/* 0x18b400, song select asks for its containers: the arcade's screens, music and sounds for the EXTRA STAGE */
static const void *stepup_with_road(const void *list);   /* stepup_screens.c */
static const void *qpro_beside(const void *list);        /* qpro_scenes.c */
void event_select(u8 *scene, const void *list, s32 option)
{
    static u32 own[2];
    struct event *e = sdb.event;
    const u32 *file = own, *music = 0;
    u32 *entry = skin_word(SKIN_ENTRIES + 303 * 16);
    s32 f = event_on() ? e->folder : -1;
    if (!party_on()) options_away(0, 0);
    home_check();
    list = qpro_beside(stepup_with_road(list));
    if (!own[1]) { own[0] = entry[1]; own[1] = entry[2]; }
    if (f < 0 || f > EV_TROOPERS) event_inside = 0;
    event_asks = !rotation_on() || ((u32)f <= EV_TROOPERS && !event_inside) ? 0x2a : ~0u;
    SONG_DECIDE = 3;
    if (e && party_on()) { file = e->party.select[stepup_on() ? 0 : e->party.event % STORY_TALES]; music = stepup_on() ? 0 : SOUND_FILES[MENU_FILE]; }
    else if ((u32)f <= EV_TROOPERS && !event_inside) file = e->gate[f];
    else if (f >= 0) {
        if (f > EV_TROOPERS) f = EVENT_FRAMES - 1;
        file = e->select[f]; music = e->music[f];
        if (e->decide[f]) SONG_DECIDE = e->decide[f];
    }
    if (music && music[1]) I32(scene + 0x74) = 0;               /* whatever CUSTOMIZE says */
    if (!file[1]) file = own;
    entry[1] = file[0]; entry[2] = file[1];
    if (e) list_music(music);
    event_scene(event_inside);
    ((void (*)(u8 *, const void *, s32))0x155b80)(scene, list, option);
}

/* 0x18ac84, after YES: the frame of what is shown then. EMPRESS leaves for its PLACE in the middle of that; the gate is shown to
 * its end, and song select comes again. */
s32 event_gate(u8 *shown, u8 *scene)
{
    s32 frame = ((s32 (*)(u8 *))0x130ec0)(shown);
    if (!rotation_on()) return frame;
    if (frame >= GATE_FRAMES && !event_inside) {
        event_inside = 1;
        event_cursor_new();
        I32(scene + 0x90) = FLOW_LIST;
        I32(scene + 0x2c) = I32(scene + 0x30) = 5;
    }
    return 0;
}
/* 0x189d5c, from the gate's 50th frame on: for EMPRESS PLACE, which begins with clearing them again, the screen and its depth are not
 * cleared between frames any more. Not before PARALLEL ROTATION: PLAY would show nothing behind its layer 27 over the old depth. */
void event_screen(s32 kept) { if (!rotation_on()) ((void (*)(s32))0x1365c0)(kept); }
/* 0x18c7f4, 0x18c804, among the songs of a folder: whether BACK closes it. The arcade's event has only songs. */
s32 event_back(void) { return event_inside ? 0 : ((s32 (*)(void))(I32(MS_STATE + 0x38) == 1 ? 0x1300d0 : 0x130450))(); }
/* what NOTE INFORMATION says of one: a REMIX, two of the home versions', the secret one; and whether it has charge notes */
static s32 event_note(s32 k, s32 line)
{
    s32 i = event_inside ? event_of(k) : -1, d, dp = course_side();
    if (i < 0 || i >= EV_LAST) return -1;
    if (!line) return i % 4 == 3 ? 3 : i % 4 != 0;
    d = I32(MS_STATE + 0x2c);
    return sdb.chart_notes && (u32)d < 3 && sdb.chart_notes[FIRST + k] >> 2 * ((dp ? 5 : 0) + MIXED_DIFFS[d]) & 3 ? 2 : -1;
}
static void event_row(u8 *scene, s32 to, s32 way)
{
    I32(MS_STATE + 8) = to;
    ((void (*)(u8 *, s32, s32))0x1dee50)((u8 *)(unsigned long)I32(0x2ad32c), to, way);
    ((void (*)(s32, s32))0x194970)(to, I32(scene + 0xd8));
}
/* after song select's update: the gems that stand for the songs go where the cursor does; the folder's own row, 0, is passed over
 * before it is seen */
static void event_turn(u8 *scene)
{
    extern void rotation_go(u32);       /* club.c: 1 without and 2 with the secret song's gem, 3 on, 4 back, 5 up to that one, 6 down */
    s32 now = I32(MS_STATE + 8), rows = I32(scene + 0xd8), row, i;
    if (!event_inside || !MS_STATE) return;
    if (rows < 2) { event_cursor_new(); return; }
    if (!now) {
        s32 back = event_cursor.row == 1;
        event_row(scene, back ? rows - 1 : 1, back ? -1 : 1);
        now = I32(MS_STATE + 8);
    }
    if (now != event_cursor.row) event_cursor.on = now == event_cursor.row + 1 || now < event_cursor.row - 1;     /* past the end to the first */
    event_cursor.row = now;
    if (!event_cursor.titled && I32(MS_STATE + 0x3c) == 3) { event_cursor.titled = 1; I32(MS_STATE + 0x624) = -2; }       /* the row that has its title: the game marked it while the folder opened and made none */
    row = song_catalog_row((s8)I32(MS_STATE + 0x28));
    i = row < FIRST ? -1 : event_of(row - FIRST);
    if (i < 0 || i >= EV_LAST) return;
    i %= 4;
    if (event_cursor.song < 0) rotation_go(rows > 4 ? 2 : 1);
    else if (i != event_cursor.song) rotation_go(i == 3 ? 5 : event_cursor.song == 3 ? 6 : event_cursor.on ? 3 : 4);
    event_cursor.song = i;
}
/* before song select's update: its only folder (ReMOD puts EX-HARD CLEAR's behind it) opens by itself, where it is
 * not open from the start for the song played last */
static void event_step(u8 *scene)
{
    extern void event_open(u8 *);       /* songdb.S */
    if (!event_inside || !MS_STATE) return;
    I32(I32(0x2ad32c) + 0xdf8) = 640 + 370;                     /* the lists' frames are beside the screen, as their rows are (row_x) */
    I32(I32(0x2ad330) + 0x74) = 640;
    if (I32(scene + 0x6b8) > 1) I32(scene + 0x6b8) = I32((u32)I32(0x2ad330) + 0x5c) = 1;
    if (I32(MS_STATE + 0x3c) == 1) event_open(scene);           /* among the folders */
}
#endif

/* The frame for a song: the style's for one chosen behind its gate (arcade 0x4673e9, 0x477651), the black one for the ONE MORE EXTRA STAGE, else what CUSTOMIZE says: 0 the
 * launcher's, the arcade's own; then SIRIUS's black one and the five styles' (sirius_customize.py), or Resort Anthem's other three or Lincle's
 * other two (resort_customize.py, lincle_customize.py); after them EMPRESS's own and with SIRIUS's its pop'n one, here EVENT_FRAMES + the game's number of them. */
static u32 cs_native_asset(u32 category), ca_random(u32 n);
static s32 shop_open(s32 category, s32 n);       /* shop.c: 1 but for what Lincle sells and the player has not */

/* whether one of its choices was won: a style's frame opens with a song of its folder, as the gallery's picture does */
static s32 frame_won(s32 n)
{
    if (skin.home_game == GAME_LINCLE) return shop_open(0, n);
    if (skin.home_game == GAME_RESORT) return n < 1 || n >= (s32)OWN_FRAMES(skin.home_game) || prize_open(NARRATOR_SONGS + n - 1);
    return !sdb.event || event_all() || n < 2 || n >= (s32)OWN_FRAMES(GAME_SIRIUS) || (ev_kept[4] >> (n - 2) * 4 & 15);
}

/* A lane cover opens when its song was cleared, by ASSIST too, an artist's select music when one of the artist's was played, as in
 * EMPRESS; not on a BEGINNER chart. The scores say so. */
static s32 reward_won(s32 i)
{
    s32 k, d;
    if (!sdb.event || event_all() || sdb.event->reward[i] == NOSLOT) return 1;
    k = sdb.event->reward[i] - SONG_KEY;
    for (d = 0; d < 10; d++) {
        if (d % 5 != 3 && slot_save(k, d / 5 * 2, d % 5)[0xf] >> 5 >= (i < REWARD_COVERS ? 2 : 1)) return 1;
        LOOP_PAD();
    }
    return 0;
}
static s32 cover_won(s32 n)
{
    n -= OWN_COVER;                                             /* the second is no song's */
    if (skin.home_game == GAME_LINCLE) return shop_open(1, n + OWN_COVER);
    return skin.home_game != GAME_SIRIUS || n < 0 || n == 1 || n >= (s32)OWN_COVERS(GAME_SIRIUS) || reward_won(n - (n > 1));
}
/* SIRIUS's turntable and explosion as EMPRESS opens her own: 300 DJ POINT, SINGLE and DOUBLE together; 1st dan on either side */
#define ITEM_POINTS 300
#define ITEM_CLASS 8
#define ITEM_TOLD(i) (1u << (8 + REWARDS + (i)))         /* in ev_plays, behind popup.c's */
#define ITEMS_TOLD (ITEM_TOLD(0) | ITEM_TOLD(1))
#ifndef EVENT_TEST
#define item_player ((u8 *(*)(void))0x168620)()
#define item_points(side) (((s32 (*)(u8 *, s32))0x1e1bb0)(item_player, side))
#define item_class(side) (((s32 (*)(u8 *, s32))0x1e1cb0)(item_player, side))
#endif
static s32 item_won(s32 explosion)
{
    if (!sdb.event || skin.home_game != GAME_SIRIUS || event_all()) return 1;
    return explosion ? item_class(0) >= ITEM_CLASS || item_class(1) >= ITEM_CLASS : item_points(0) + item_points(1) >= ITEM_POINTS;
}
/* RANDOM with all of them */
static s32 music_won(s32 n)
{
    s32 i;
    if (!sdb.event->musics) return 1;
    if (n < (s32)SIRIUS_MUSIC_RANDOM) return !n || n == SIRIUS_MUSIC_EMPRESS || reward_won(REWARD_COVERS + n - 1);
    for (i = REWARD_COVERS; i < REWARDS; i++) { if (!reward_won(i)) return 0; LOOP_PAD(); }
    return n == SIRIUS_MUSIC_RANDOM;
}

static s32 event_frame_of(void)
{
    s32 f = !event_on() ? -1 : EV_STAGE == 4 ? sdb.event->next == EV_LAST ? 5 : -1 : event_inside ? sdb.event->folder : -1;
    if (skin.home_game < GAME_RESORT && f >= 0 && f <= 5 && sdb.event->frame[f][0][1]) return f;
    if (!sdb.event || !skin.home_game) return -1;
    s32 own = OWN_FRAMES(skin.home_game), random = OWN_FRAME_RANDOM(skin.home_game);
    f = cs_native_asset(0);
    if (f == random) do { f = ca_random(random); LOOP_PAD(); } while (!frame_won(f));
    if (!frame_won(f)) f = 0;
    if (f >= own) return EVENT_FRAMES + (f > own ? 6 : 0);
    if (skin.home_game >= GAME_RESORT) return f - 1;
    return f == 1 ? 5 : f - 2 >= 0 ? f - 2 : -1;
}

#ifndef EVENT_TEST
/* 0x196a90: whether CUSTOMIZE offers a choice */
s32 customize_open(u8 *state, s32 kind, s32 n)
{
    if (skin.home_game >= GAME_RESORT && kind == 4 && n >= (s32)OWN_MUSICS(skin.home_game) + 2) return 0;       /* the arrow below the music is there for more */
    if (!skin.home_game) return 1;                      /* OMNIMIX: all from the start */
    if (skin.home_game == GAME_LINCLE) return shop_open(kind, n);
    if (skin.home_game == GAME_RESORT) return !kind ? frame_won(n) : kind != 5 || narrator_won(n);
    if (skin.home_game && sdb.event) return !kind ? frame_won(n) : kind == 1 ? cover_won(n) : kind == 2 ? n != OWN_TURNTABLE || item_won(0) : kind == 3 ? n != OWN_EXPLOSION || item_won(1) : kind != 4 || music_won(n);
    ((void (*)(u8 *, s32, s32))0x196560)(state, kind, n);
    return state[4 + kind * 0x4d + n];
}
/* The game says NEW of CUSTOMIZE on the menu, of the row and of the choice until that was seen: here only of SIRIUS's turntable
 * and explosion, as the others have pop-ups, and of nothing in the other arcades' games. 0x196a40: whether a choice is new */
#define customize_mark(state, kind, n) ((state)[0x2a + (kind) * 0x4d + (n)])
s32 customize_new(u8 *state, s32 kind, s32 n)
{
    if (!skin.home_game) return 0;                      /* OMNIMIX has everything from the start, and more than the game has room to remember */
    if (skin.home_game >= GAME_RESORT || (skin.home_game && sdb.event && !(kind == 2 && n == OWN_TURNTABLE) && !(kind == 3 && n == OWN_EXPLOSION))) return 0;
    ((void (*)(u8 *, s32, s32))0x196560)(state, kind, n);
    return customize_mark(state, kind, n);
}
/* 0x1968d0 as the menu begins, whether there is one: also when they open */
s32 customize_any_new(u8 *state)
{
    static const u8 own[2] = { OWN_TURNTABLE, OWN_EXPLOSION };
    s32 i, new = 0;
    if (!skin.home_game || skin.home_game >= GAME_RESORT) return 0;
    if (!sdb.event) return ((s32 (*)(u8 *))0x1968d0)(state);
    if (!event_all() && (ev_plays & ITEMS_TOLD) != ITEMS_TOLD) ((void (*)(u8 *))0x1e1a60)(item_player);        /* counts the DJ POINT anew */
    for (i = 0; i < 2; i++) {
        if (!event_all() && !(ev_plays & ITEM_TOLD(i)) && item_won(i)) { ev_plays |= ITEM_TOLD(i); customize_mark(state, 2 + i, own[i]) = 1; }
        new |= customize_mark(state, 2 + i, own[i]);
        LOOP_PAD();
    }
    return new;
}
/* 0x196cb0 for CUSTOMIZE and the select music: what was chosen, the first one for what is not there or not won any more */
s32 customize_chosen(u8 *state, s32 kind)
{
    s32 n = state[0x50 + kind * 0x4d];
    if (skin.home_game && !customize_open(state, kind, n)) ((void (*)(u8 *, s32, s32))0x196d00)(state, kind, n = 0);
    return n;
}
#endif

/* Before the game asks for the containers of a frame; put: the play object to put one in for, 0 to take it back. */
static void event_frame(u8 *put)
{
    static const u8 container[EMPRESS_FILES] = { 67, 69, 70, 68, 71, 72, 189, 190, 191, 183 };
    static u32 own[EMPRESS_FILES][2], effect, pack, changed;
    s32 i, n, empress, f = put ? event_frame_of() : -1;
    u32 (*file)[2] = !put ? own : f < 0 ? 0 : f >= EVENT_FRAMES ? sdb.event->empress : sdb.event->frame[f];
    if (put ? !file || !file[0][1] : !changed) return;
    empress = f >= EVENT_FRAMES;
    n = !put ? (s32)changed : empress ? EMPRESS_FILES - !file[EMPRESS_FILES - 1][1] : EVENT_FRAME_FILES;
    for (i = 0; i < n; i++) {
        u32 *entry = skin_word(SKIN_ENTRIES + container[i] * 16);
        if (put) { own[i][0] = entry[1]; own[i][1] = entry[2]; }
        entry[1] = file[i][0]; entry[2] = file[i][1];
        LOOP_PAD();
    }
    if (put) { pack = skin.frame_pack; effect = EFFECT_NONE; }
    if (empress) { put[9] = f - EVENT_FRAMES; put[4] = put[9] == 6; }
    skin.frame_pack = !put ? pack : empress ? 0 : EVENT_FRAME_PACK;
    EFFECT_NONE = empress ? ~0u : effect;      /* no EFFECTOR OFF there */
    changed = put ? n : 0;
}
