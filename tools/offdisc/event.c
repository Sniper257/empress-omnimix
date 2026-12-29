/* SIRIUS's events for STANDARD of SIRIUS PS2, by the arcade's rules (its program of 2009-12-21). PARALLEL ROTATION: three
 * stages of songs from one older style, and what that style asks for, open its folder on the EXTRA STAGE; a song played well
 * there gives its key; the keys of a folder's three songs open its secret one; the five secret ones' keys open the ONE MORE
 * EXTRA STAGE, and are used up by it. Without a folder, the first event's extra song until it is won. Where the arcade looks
 * at the arcades visited and at every older style, this counts days and older songs. Included by songdb.c. */
enum { EV_RED, EV_HAPPY, EV_DISTORTED, EV_GOLD, EV_TROOPERS, EV_OPENING, EV_MORE };             /* event.folder: a style's; the first event's; ONE MORE */
enum { EV_LAST = 20, EV_FIRST, EV_BONUS };                                                      /* event.song after the folders' four each */
#define EV_PLAYS 60
#define EV_POINTS 1000
#define EV_DAYS 10
#define EV_EXPERTS 15
#define EV_OLDER 50
#define EV_KIND (*(s32 *)0x794710)      /* of the stage to come: 1 extra, 3 extra with a folder of its own, 10 one more with a song given */
#define EV_GOES_ON (*(u8 *)0x79471c)
#define EV_STAGE (*(s32 *)0x2ad264)     /* 2 final, 3 extra, 4 one more */
#define EV_SONG (*(s32 *)0x2ad258)
#define EV_CHART (*(s32 *)0x2ad260)
#ifndef EVENT_TEST
#define ev_game_stage(scene) ((void (*)(u8 *))0x173520)(scene)
#define ev_standard() (((s32 (*)(u8 *))0x1d8520)(((u8 *(*)(void))0x168600)()) == 1)
#define ev_second() (((s32 (*)(u8 *))0x1959a0)(((u8 *(*)(void))0x1686f0)()) == 1)               /* 2P plays alone */
#define ev_result(player) ((const s32 *)(((u8 *(*)(u8 *, s32))0x1e1f70)(((u8 *(*)(void))0x168680)(), player)))
#define ev_today(out) ((s32 (*)(s32 *))0x1d79a0)(out)                                           /* year, month, day; 0 = read */
#define ev_options(side) (((u8 *(*)(u8 *, s32))0x198b30)(((u8 *(*)(void))0x1686d0)(), ((s32 (*)(u8 *))0x1959a0)(((u8 *(*)(void))0x1686f0)())) + (side) * 0x38)
#define ev_hard(player) hard_option(player)
#define ev_easy(player) easy_option(player)
#define ev_gauge(player) ((s32 (*)(s32))0x204cf0)(player)                                       /* %, of the song just played */
#endif
/* of a result: notes, failed, PGREAT .. POOR */
#define EV_NOTES 2
#define EV_FAILED 22
#define EV_JUDGED 7
#define ev_kept ((u32 *)(sdb.event->state + 4))                 /* [0..3] keys SP, DP; [4] songs won; [5] days << 24 | the last one; [6] customize_render.c's; [7] home version songs, from bit 12 those popup.c has shown; [8] ranks had, bit 0 AAA .. 2 A, from bit 8 the songs it has shown; [9] party.c's */

static s32 event_of(s32 k)
{
    s32 i;
    for (i = 0; i < EVENT_SONGS; i++) { if (sdb.event->song[i] == SONG_KEY + k) return i; LOOP_PAD(); }
    return -1;
}
/* The home version songs: each has a condition of its own, in the way of EMPRESS's */
enum { HOME_STANDARD, HOME_EXPERT, HOME_TEN, HOME_THIRTY, HOME_OLDER, HOME_DAN, HOME_FIFTH, HOME_AA, HOME_COMBO, HOME_EVENT, HOME_AAA, HOME_LAST };
#define HOME_ALL ((1u << HOME_SONGS) - 1)
#define EVENT_ALL ((1u << EVENT_SONGS) - 1)
#define ev_home ev_kept[7]
#define ev_ranks ev_kept[8]
/* the code TEST: until the game is started anew, one is enough of all that is counted, and any way of playing */
static u32 ev_test;
#define ev_need(n) (ev_test ? 1 : (n))
static s32 party_song(s32 k), party_song_won(void);          /* party.c */
static s32 home_locked(s32 k)
{
    s32 i;
    for (i = 0; i < HOME_SONGS; i++) { if (sdb.event->home[i] == SONG_KEY + k) return !(ev_home >> i & 1); LOOP_PAD(); }
    return 0;
}
static s32 event_locked(s32 k)
{
    s32 i = sdb.event && !sdb.event->open ? event_of(k) : -1;
    if (i >= 0) return !(ev_kept[4] >> i & 1);
    return sdb.event && !sdb.event->open && (home_locked(k) || (party_song(k) && !party_song_won()));
}
/* one that had to be won, and was */
s32 song_won(s32 k)
{
    s32 i;
    if (!sdb.event || sdb.event->open || event_locked(k)) return 0;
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
static s32 event_has(s32 i, s32 d)
{
    u32 bit, *keys = event_key(i, d, &bit);
    return (*keys & bit) != 0;
}
/* PARALLEL ROTATION's folder stands in the ordinary song select, which asks before it opens; behind its gate song select begins
 * anew with nothing else in it. */
u32 event_inside;                       /* 1 through the gate, 2 its folder was opened, 3 at its first song */
u32 event_asks = 0x2a;                  /* songdb.S: the folder that asks first, ~0 none; EMPRESS PLACE's number */
/* whether the key of a song there was won */
static s32 event_key_won(s32 k, s32 d) { s32 i = event_inside ? event_of(k) : -1; return i >= 0 && event_has(i, d); }
static s32 event_on(void) { return rotation_on() && sdb.event->folder >= 0 && EV_STAGE >= 3 && ev_standard(); }

/* The first event is for three stages of AA with the notes as they are written; the sum of their levels says how hard a chart it has */
static s32 opening_levels;                                      /* -1: not this time */
static s32 event_opening(void) { return ev_test || opening_levels >= 31 ? 2 : opening_levels >= 25 ? 1 : opening_levels >= 15 ? 0 : -1; }

/* whether chart d of slot k is in the folder of the EXTRA STAGE */
static s32 event_lists(s32 k, s32 d)
{
    s32 i, f, first;
    if (!event_on() || d > 2 || (i = event_of(k)) < 0) return 0;
    f = sdb.event->folder;
    if (f > EV_TROOPERS) return f == EV_OPENING && i == EV_FIRST && d <= event_opening();
    first = f * 4;
    return i >= first && i < first + 3 ? 1 : i == first + 3 && (ev_test ? event_has(first, d) || event_has(first + 1, d) || event_has(first + 2, d) : event_has(first, d) && event_has(first + 1, d) && event_has(first + 2, d));
}

/* what the player has of a style's songs (0: all older ones): charts, or songs, played; DJ POINTS of everything */
static s32 event_played(s32 version, s32 songs)
{
    s32 k, d, n = 0, mode = course_side() ? 2 : 0;
    for (k = 0; k < (s32)sdb.n_new; k++) {
        s32 of = sdb.event->version[k], played = 0;
        if (version ? of != version : !of || of > 16) { LOOP_PAD(); continue; }
        for (d = 0; d < 3; d++) { played += slot_save(k, mode, d)[15] >> 5 != 0; LOOP_PAD(); }
        n += songs ? played != 0 : played;
    }
    return n;
}
static s32 event_points(void)                                   /* as song select shows them: of each song its best chart */
{
    s32 k, d, sum = 0, mode = course_side() ? 2 : 0;
    for (k = 0; k < (s32)sdb.n_new; k++) {
        s32 best = 0;
        for (d = 0; d < 3; d++) {
            s32 points = resource_points(slot_save(k, mode, d));
            if (points > best) best = points;
            LOOP_PAD();
        }
        sum += best;
    }
    return sum / 10000;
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
static void event_day(void)
{
    s32 t[3];
    u32 now, days = ev_kept[5] >> 24;
    if (ev_today(t)) return;
    now = (u32)(t[0] << 9 | t[1] << 5 | t[2]) & 0xffffff;
    if (now == (ev_kept[5] & 0xffffff)) return;
    ev_kept[5] = (days < 255 ? days + 1 : days) << 24 | now;
}

/* What a player has done by now, SP and DP together; the last song's condition is event_stage's */
static void home_check(void)
{
    s32 k, d, mode, own = 0, older = 0, aa = 0, grade = 0;
    u32 won = 0, had;
    if (!sdb.event) return;
    had = ev_home;
    for (k = 0; k < (s32)sdb.n_new; k++) {
        s32 of = sdb.event->version[k], cleared = 0;
        for (mode = 0; mode < 3; mode += 2) for (d = 0; d < 3; d++) {
            const u8 *r = slot_save(k, mode, d);
            s32 lamp = r[15] >> 5, rank = r[11] >> 4;
            LOOP_PAD();
            if (!lamp) continue;
            cleared |= lamp >= 3;
            aa += of == 17 && rank <= 1;
            if (rank < 3) ev_ranks |= 1u << rank;
            if (lamp >= 6) won |= 1u << HOME_COMBO;
            if (!rank && slot_summary(k)[SUM_LEVELS + (mode ? 5 : 0) + d] >= ev_need(10)) won |= 1u << HOME_AAA;
        }
        own += cleared && of == 17;
        older += cleared && of && of < 17;
    }
    if (sdb.courses && sdb.courses->ready) for (d = 0; d < 2; d++) if (sdb.courses->results[0][COURSE_GRADE + d] > grade) grade = sdb.courses->results[0][COURSE_GRADE + d];
    if (own >= ev_need(10)) won |= 1u << HOME_TEN;
    if (own >= ev_need(30)) won |= 1u << HOME_THIRTY;
    if (older >= ev_need(20)) won |= 1u << HOME_OLDER;
    if (grade >= ev_need(8)) won |= 1u << HOME_DAN;                      /* 1 to 7 are the kyu */
    if (grade >= ev_need(12)) won |= 1u << HOME_FIFTH;
    if (aa >= ev_need(10)) won |= 1u << HOME_AA;
    if (event_experts()) won |= 1u << HOME_EXPERT;
    if (ev_kept[4] & ((1u << EV_FIRST) - 1)) won |= 1u << HOME_EVENT;
    ev_home |= won;
    if (ev_home != had) pools_stale = (1u << NPOOL) - 1;
}
/* A stage of STANDARD: the first home version song is for a game that was cleared, the last for one with AA all through,
 * once the others are there. */
static void home_stage(s32 stage, s32 cleared, s32 aa)
{
    static s32 all;
    if (!stage) all = 1;
    all &= aa;
    if (stage != 2 || !cleared) return;
    ev_home |= 1u << HOME_STANDARD;
    home_check();
    if ((all || ev_test) && ((ev_home | 1u << HOME_LAST) & HOME_ALL) == HOME_ALL) ev_home |= 1u << HOME_LAST;
}

/* Codes (mod_menu.c), a letter at a time: EMPRESS opens the home version songs and PARTY MODE's, ROTATION the event's; TEST makes everything easy
 * to win, RELOCK takes back all that was won, but not the scores. Whether this one ended a code. */
static u32 event_code(u32 letter)
{
    static const char word[4][9] = { "EMPRESS", "ROTATION", "TEST", "RELOCK" };
    static u32 at[4];
    u32 i, done = 0;
    if (!rotation_on()) return 0;
    if (letter >= 'a' && letter <= 'z') letter -= 32;
    for (i = 0; i < 4; i++) {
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
    if (done) pools_stale = (1u << NPOOL) - 1;
    return done;
}

static s32 event_folder(void)
{
    s32 i, f, version = 0;
    for (i = 0; i < 3; i++) {
        s32 key = sdb.event->stage[i], of = key >= SONG_KEY && key != NOSLOT ? sdb.event->version[key - SONG_KEY] : 0;
        if (i && of != version) return -1;
        version = of;
        LOOP_PAD();
    }
    f = version - 11;
    if (f < EV_RED || f > EV_TROOPERS || sdb.event->song[f * 4] == NOSLOT) return -1;
    if (f == EV_RED) i = event_played(17, 0) >= ev_need(EV_PLAYS);
    else if (f == EV_HAPPY) i = event_points() >= ev_need(EV_POINTS);
    else if (f == EV_DISTORTED) i = (s32)(ev_kept[5] >> 24) >= ev_need(EV_DAYS);
    else if (f == EV_GOLD) i = event_experts() >= ev_need(EV_EXPERTS);
    else i = event_played(0, 1) >= ev_need(EV_OLDER);
    return i ? f : -1;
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
/* with the player's own hands; arranged: with the notes as they are written too */
static s32 event_fair(s32 second, s32 as_written)
{
    s32 side, last = course_side() ? 1 : second;
    if (legacy_used) return 0;
    for (side = course_side() ? 0 : second; side <= last; side++) {
        const s32 *o = (const s32 *)ev_options(side);           /* +4 RANDOM, +8 MIRROR, +0x1c ASSIST, +0x20 5KEYS */
        if (o[7] || o[8] || (as_written && (o[1] || o[2]))) return 0;
        LOOP_PAD();
    }
    return 1;
}
#include "party.c"

/* whether a song played on the EXTRA STAGE gives its key: harder charts ask for less */
static s32 event_earned(s32 k, s32 i, s32 d, const s32 *result, s32 second)
{
    s32 rank = 2 - d, hard = 1, combo = 0, written = 1, level;
    if (ev_test) return 1;
    if (i % 4 == 3) rank = d;                                   /* a secret song: AAA, AA, A */
    else {
        level = slot_summary(k)[SUM_LEVELS + (course_side() ? 5 : 0) + d];
        level += 2 * (2 - d) + (course_side() ? 1 : 0);
        rank = level >= 11 ? 2 : level >= 9 ? 1 : 0;
        hard = rank == 1; combo = rank == 0; written = rank < 2 || d != 2;
    }
    return event_rank(result) <= rank && (!hard || ev_hard(second)) && (!combo || event_combo(result)) && (!written || !ev_easy(second)) && event_fair(second, written);
}

static s32 event_level(s32 key, s32 d) { return key >= SONG_KEY && key != NOSLOT ? slot_summary(key - SONG_KEY)[SUM_LEVELS + (course_side() ? 5 : 0) + d] : 0; }
/* the arcade's condition for an EXTRA STAGE; the game itself gives one for any cleared final stage */
static s32 event_extra(s32 level, const s32 *result, s32 second)
{
    level += course_side() != 0;
    return ev_test || level >= 8 || (level >= 7 && ev_gauge(second) >= 100) || (level >= 5 && event_combo(result)) || result[EV_JUDGED] + result[EV_JUDGED + 1] == result[EV_NOTES];
}

static s32 event_next(s32 key, s32 d, const s32 *result, s32 second)
{
    struct event *e = sdb.event;
    s32 k = key - SONG_KEY, i = key >= SONG_KEY && key != NOSLOT ? event_of(k) : -1, n;
    u32 bit, *keys;
    if (i < 0 || d > 2 || !event_lists(k, d)) return -1;
    if (i == EV_FIRST) {
        ev_kept[4] |= 1u << i;
        return (ev_test || (d == 2 && !event_rank(result) && ev_hard(second) && event_fair(second, 1))) && e->song[EV_BONUS] != NOSLOT ? EV_BONUS : -1;
    }
    if (event_earned(k, i, d, result, second)) {
        keys = event_key(i, d, &bit); *keys |= bit;
        ev_kept[4] |= 1u << i;
    }
    if (ev_test && i % 4 != 3) return -1;
    for (n = 0; n < 5 && !ev_test; n++) { if (!event_has(n * 4 + 3, d)) return -1; LOOP_PAD(); }
    if (e->song[EV_LAST] == NOSLOT) return -1;
    for (n = 0; n < 5; n++) { keys = event_key(n * 4 + 3, d, &bit); *keys &= ~bit; LOOP_PAD(); }
    return EV_LAST;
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
    event_day();
    level = event_level(key, d);
    if (at < 3) {
        s32 aa = cleared && event_rank(result) <= 1;
        e->stage[at] = key; home_stage(at, cleared, aa);
        if (!at) opening_levels = 0;
        opening_levels = opening_levels >= 0 && aa && event_fair(second, 1) ? opening_levels + level + (course_side() != 0) : -1;
    }
    event_inside = 0;
    if (!rotation_on()) return;
    if (at == 2) {
        e->folder = -1;
        if (!EV_KIND) return;
        if (event_extra(level, result, second)) {
            e->folder = event_folder();
            if (e->folder < 0 && event_opening() >= 0 && e->song[EV_FIRST] != NOSLOT && !(ev_kept[4] >> EV_FIRST & 1)) e->folder = EV_OPENING;
        }
        EV_KIND = e->folder < 0 ? 1 : 3;
    } else if (at == 3) {
        e->next = e->folder < 0 || !cleared ? -1 : event_next(key, d, result, second);
        e->folder = e->next < 0 ? -1 : EV_MORE;
        EV_KIND = e->next < 0 ? 0 : 10;
        EV_GOES_ON = e->next >= 0;
    } else if (at == 4) {
        if (cleared && e->folder == EV_MORE) ev_kept[4] |= 1u << e->next;
        e->folder = -1;
    }
    pools_stale = (1u << NPOOL) - 1;
}

/* 0x173248: the song of the ONE MORE EXTRA STAGE; the game has one of EMPRESS's there */
s32 event_song(void)
{
    s32 key = sdb.event && sdb.event->next >= 0 ? sdb.event->song[sdb.event->next] : 0x61;
    u16 keys[1];
    if (key < SONG_KEY) return key;
    keys[0] = key;
    return ensure_saves() && bind_keys(keys, 1) ? (signed char)key_alias(key) : 0x61;
}

/* 0x184080: EMPRESS says something about its own event before song select; not here */
s32 event_message(void) { return rotation_on() ? 10 : EV_KIND; }

#define EFFECT_NONE (*skin_word(0x281b70))
#ifndef EVENT_TEST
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

/* 0x18b400, song select asks for its containers: the arcade's screens, music and sounds for the EXTRA STAGE */
void event_select(u8 *scene, const void *list, s32 option)
{
    static u32 own[2];
    struct event *e = sdb.event;
    const u32 *file = own, *music = 0;
    u32 *entry = skin_word(SKIN_ENTRIES + 303 * 16);
    s32 f = event_on() ? e->folder : -1;
    home_check();
    if (!own[1]) { own[0] = entry[1]; own[1] = entry[2]; }
    if (f < 0 || f > EV_TROOPERS) event_inside = 0;
    event_asks = !rotation_on() || ((u32)f <= EV_TROOPERS && !event_inside) ? 0x2a : ~0u;
    SONG_DECIDE = 3;
    if (e && party_on()) { file = e->party.select[e->party.event]; music = SOUND_FILES[MENU_FILE]; }
    else if ((u32)f <= EV_TROOPERS && !event_inside) file = e->gate[f];
    else if (f >= 0) {
        if (f > EV_TROOPERS) f = EVENT_FRAMES - 1;
        file = e->select[f]; music = e->music[f];
        if (e->decide[f]) { SONG_DECIDE = e->decide[f]; I32(scene + 0x74) = 0; }
    }
    if (!file[1]) file = own;
    entry[1] = file[0]; entry[2] = file[1];
    if (e) list_music(music);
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
        I32(scene + 0x90) = FLOW_LIST;
        I32(scene + 0x2c) = I32(scene + 0x30) = 5;
    }
    return 0;
}
/* before song select's update: its only folder (ReMOD puts EX-HARD CLEAR's behind it) opens by itself, and goes on to the first song */
static void event_step(u8 *scene)
{
    extern void event_open(u8 *);       /* songdb.S */
    if (!event_inside || !MS_STATE) return;
    if (I32(scene + 0x6b8) > 1) I32(scene + 0x6b8) = I32((u32)I32(0x2ad330) + 0x5c) = 1;
    if (event_inside == 1 && I32(MS_STATE + 0x3c) == 1) { event_inside = 2; event_open(scene); }
    else if (event_inside == 2 && I32(MS_STATE + 0x3c) == 3) {
        event_inside = 3;
        if (I32(MS_STATE + 8) || I32(scene + 0xd8) < 2) return;
        I32(MS_STATE + 8) = 1;
        ((void (*)(u8 *, s32, s32))0x1dee50)((u8 *)(unsigned long)I32(0x2ad32c), 1, 1);
        ((void (*)(s32, s32))0x194970)(1, I32(scene + 0xd8));
    }
}
#endif

/* The frame for a song: the style's whose folder it is, the black one for the ONE MORE EXTRA STAGE, else what CUSTOMIZE says
 * (sirius_customize.py): 0 the launcher's, SIRIUS's; 1 the black one; 2 to 6 the five styles'; 7 EMPRESS's own and 8 its pop'n one,
 * here EVENT_FRAMES + the game's number of them. */
static u32 cs_native_asset(u32 category), ca_random(u32 n);

/* whether one of its choices was won: a style's frame opens with a song of its folder, as the gallery's picture does */
static s32 frame_won(s32 n)
{
    return !sdb.event || sdb.event->open || n < 2 || n >= (s32)SIRIUS_FRAME_EMPRESS || (ev_kept[4] >> (n - 2) * 4 & 15);
}

static s32 event_frame_of(void)
{
    s32 f = event_on() ? EV_STAGE == 4 ? 5 : sdb.event->folder : -1;
    if (f >= 0 && f <= 5 && (f < 5 || sdb.event->next == EV_LAST) && sdb.event->frame[f][0][1]) return f;
    if (!sdb.event || !skin.sirius_ps2) return -1;
    f = cs_native_asset(0);
    if (f == SIRIUS_FRAME_RANDOM) do { f = ca_random(SIRIUS_FRAME_RANDOM); LOOP_PAD(); } while (!frame_won(f));
    if (!frame_won(f)) f = 0;
    if (f >= (s32)SIRIUS_FRAME_EMPRESS) return EVENT_FRAMES + (f > (s32)SIRIUS_FRAME_EMPRESS ? 6 : 0);
    return f == 1 ? 5 : f >= 2 && f < 7 ? f - 2 : -1;
}

#ifndef EVENT_TEST
/* 0x196a90: whether CUSTOMIZE offers a choice (kind 0: the frames) */
s32 customize_open(u8 *state, s32 kind, s32 n)
{
    if (skin.sirius_ps2) return kind || frame_won(n);
    ((void (*)(u8 *, s32, s32))0x196560)(state, kind, n);
    return state[4 + kind * 0x4d + n];
}
#endif

/* Before the game asks for the containers of a frame; put: the play object to put one in for, 0 to take it back. */
static void event_frame(u8 *put)
{
    static const u8 container[EVENT_FRAME_FILES + 1] = { 67, 69, 70, 68, 71, 72, 183 };
    static u32 own[EVENT_FRAME_FILES + 1][2], effect, pack, changed;
    s32 i, n, empress, f = put ? event_frame_of() : -1;
    u32 (*file)[2] = !put ? own : f < 0 ? 0 : f >= EVENT_FRAMES ? sdb.event->empress : sdb.event->frame[f];
    if (put ? !file || !file[0][1] : !changed) return;
    empress = f >= EVENT_FRAMES;
    n = put ? EVENT_FRAME_FILES + (empress && file[EVENT_FRAME_FILES][1]) : (s32)changed;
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
