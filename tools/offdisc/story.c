/* STORY of Resort Anthem's PS2 game, by the arcade's rules (its program of 2011-07-12, CLifeGameData). It goes PARTY MODE's way
 * (party.c, party_flow.c); its "event" is one of 90 stages: level * 18 + stage, six stages a chapter. A game is three songs of
 * the stage's list, a lost one costs nothing, and a song stays cleared for good. So many different ones complete a stage, over
 * as many games as it takes, and open the next. The last stages of chapters 2 and 3 are followed by one more song, the first
 * time. The songs cleared in a chapter turn over its puzzle of 25 panels. Included by party.c. */
#define STORY_LEVELS 5
#define STORY_CHAPTERS 3
#define STORY_STAGES 18                 /* a level's */
#define STORY_LIST 202                  /* songs in a level's lists */
#define STORY_PANELS 25
#define STORY_CLEAR 80
static const u8 story_begins[STORY_STAGES + 1] = { 0, 5, 11, 17, 25, 33, 43, 53, 65, 77, 89, 103, 118, 128, 140, 152, 167, 182, 202 };
static const u8 story_asks[STORY_STAGES] = { 2, 3, 3, 4, 5, 7, 5, 6, 6, 7, 9, 10, 5, 6, 7, 8, 10, 12 };
#define story_on() (sdb.event->party.story_mode)      /* or STEP UP (stepup.c), whose lists and marks are the same */
#define story_level(event) ((event) / STORY_STAGES)
#define story_stage(event) ((event) % STORY_STAGES)
#define story_length(event) (stepup_on() ? STORY_SONGS : story_begins[story_stage(event) + 1] - story_begins[story_stage(event)])

#include "stepup.c"

/* What is kept, in struct event's story: two bits for each song of each list, 1 it was played, 2 it was cleared; then each
 * puzzle's panels; then the level that was chosen last. */
#define story_kept (sdb.event->story + 4)
#define STORY_MARKS (STORY_LEVELS * STORY_LIST * 2)
#define story_last (story_kept[STORY_BYTES - 1])
static u32 story_bits(u32 at, u32 n)
{
    u32 v = 0, i;
    for (i = 0; i < n; i++) { v |= (u32)(story_kept[(at + i) >> 3] >> ((at + i) & 7) & 1) << i; LOOP_PAD(); }
    return v;
}
static void story_put(u32 at, u32 n, u32 v)
{
    u32 i;
    for (i = 0; i < n; i++) {
        u8 *to = &story_kept[(at + i) >> 3], bit = 1 << ((at + i) & 7);
        *to = v >> i & 1 ? *to | bit : *to & ~bit;
        LOOP_PAD();
    }
}
#define story_place(event, i) (2u * ((stepup_on() ? (event) * STORY_SONGS : story_level(event) * STORY_LIST + story_begins[story_stage(event)]) + (i)))
#define story_puzzle(level, chapter) (STORY_MARKS + ((level) * STORY_CHAPTERS + (chapter)) * STORY_PANELS)

/* songs of a stage: 0 that are installed, 1 of these played, 2 cleared */
static s32 story_songs(s32 event, s32 what)
{
    const struct party_song *song = sdb.event->party.song + event * sdb.event->party.songs;
    s32 i, n = 0;
    for (i = 0; i < story_length(event); i++) {
        if (song[i].key != NOSLOT && (!what || story_bits(story_place(event, i), 2) >= (u32)what)) n++;
        LOOP_PAD();
    }
    return n;
}
/* that it takes: the arcade's number, or all that are there */
static s32 story_needs(s32 event)
{
    s32 there = story_songs(event, 0), asked = ev_test ? 1 : story_asks[story_stage(event)];
    return asked < there ? asked : there;
}
static s32 story_complete(s32 event) { return story_songs(event, 2) >= story_needs(event); }
static s32 story_told(s32 event) { return story_songs(event, 1) > 0; }
/* the newest stage of a level that can be chosen: every one before it is complete */
static s32 story_open(s32 level)
{
    s32 i = 0;
    while (i < STORY_STAGES - 1 && (ev_plays & PLAYS_ALL || story_complete(level * STORY_STAGES + i))) { i++; LOOP_PAD(); }
    return i;
}
/* installed or cleared songs of some stages */
static s32 story_sum(s32 event, s32 stages, s32 what)
{
    s32 n = 0;
    while (stages--) { n += story_songs(event + stages, what); LOOP_PAD(); }
    return n;
}
static s32 story_ones(u32 v) { s32 n = 0; for (; v; v &= v - 1) { n++; LOOP_PAD(); } return n; }
/* panels that the songs cleared in a chapter bring beyond those turned over */
static s32 story_new_panels(s32 level, s32 chapter)
{
    s32 first = level * STORY_STAGES + chapter * 6, there = story_sum(first, 6, 0);
    s32 n = there ? STORY_PANELS * story_sum(first, 6, 2) / there - story_ones(story_bits(story_puzzle(level, chapter), STORY_PANELS)) : 0;
    return n > 0 ? n : 0;
}

/* a song was played; clear: with 80 % at its end */
static void story_song(s32 key, s32 clear)
{
    const struct party *p = &sdb.event->party;
    const struct party_song *song = p->song + p->event * p->songs;
    s32 i;
    for (i = 0; i < story_length(p->event); i++) {
        u32 at = story_place(p->event, i), was = story_bits(at, 2), now = clear ? 2 : 1;
        if (song[i].key == key && now > was) story_put(at, 2, now);
        LOOP_PAD();
    }
}
/* what song select says of a row in STEP UP: 0 not played yet, 1 played, 2 cleared */
s32 stepup_mark(s32 song, s32 d)
{
    const struct party *p = &sdb.event->party;
    const struct party_song *own;
    s32 i;
    if (!sdb.event || !party_on() || !stepup_on()) return 0;
    own = p->song + p->event * p->songs;
    for (i = 0; i < story_length(p->event); i++) {
        if ((s8)key_alias(own[i].key) == (s8)song && own[i].chart == d) return story_bits(story_place(p->event, i), 2);
        LOOP_PAD();
    }
    return 0;
}
/* what the puzzle's remark goes by: how well the three songs went together */
static void story_score(const s32 *result)
{
    struct party *p = &sdb.event->party;
    p->fans[0] += 2 * result[EV_JUDGED] + result[EV_JUDGED + 1];
    p->notes += result[EV_NOTES];
}
static s32 story_rank(void)
{
    const struct party *p = &sdb.event->party;
    s32 n = p->notes ? 8 - (s32)(p->fans[0] * 9 / (2 * p->notes)) : 7;
    return n < 0 ? 0 : n > 7 ? 7 : n;
}
/* EASY, HARD, AUTO SCRATCH, 5KEYS and LEGACY are off in a song of STORY, and as they were after it; STEP UP begins without the last three */
#define STORY_OFF 5                     /* the first of these five words in a side's options */
static void story_plain(s32 on)
{
    static s32 own[2][5];
    static u8 off;
    s32 side, i, first = stepup_on() ? 2 : 0;
    if (off == on) return;
    off = on;
    for (side = 0; side < 2; side++) for (i = first; i < 5; i++) {
        s32 *option = (s32 *)ev_options(side) + STORY_OFF + i;
        if (on) { own[side][i] = *option; *option = 0; }
        else *option = own[side][i];
        LOOP_PAD();
    }
}
/* The charts (bits) of slot k that wait for STORY: those of its two extra songs, each opened by the end of the chapter that it follows, in a
 * level that has that chart there. In STORY itself they come without this. */
static u32 story_closed(s32 k)
{
    const struct party *p = sdb.event ? &sdb.event->party : 0;
    u32 closed = 0, i;
    if (!p || !p->story_mode || !party_there() || event_all()) return 0;
    for (i = 0; i < PARTY_EXTRAS; i++) { if (p->extra[i].key == SONG_KEY + k) closed |= 1u << p->extra[i].chart; LOOP_PAD(); }
    for (i = 0; closed && i < PARTY_EXTRAS; i++) {
        if (p->extra[i].key == SONG_KEY + k && story_complete(i / 2 * STORY_STAGES + (i & 1 ? STORY_STAGES - 1 : 11))) closed &= ~(1u << p->extra[i].chart);
        LOOP_PAD();
    }
    return closed;
}
