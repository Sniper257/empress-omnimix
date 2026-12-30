/* STEP UP of Lincle's PS2 game, by the arcade's rules (its program of 2012-09-03, CLifeGameData and CLifeModeFlow). The road from
 * Nihonbashi to Sanjo Ohashi has 55 places; the way to the next one is a stage, four a month from April on, five from November.
 * In a month each of the five levels has its own twenty songs. A game is three of them, whatever becomes of them; three cleared
 * ones, over as many games as it takes and counted for each level by itself, lead one place on. It goes PARTY MODE's way; its
 * "event" is level * 12 + month. Songs of months that are over can still be cleared, but count for that month alone. Its songs
 * and marks are kept as STORY's (story.c). Included by story.c. */
#define STEPUP_LEVELS 5
#define STEPUP_MONTHS 12
#define STEPUP_GOAL 54
#define STEPUP_ASKS (ev_test ? 1u : 3u)
#define STEPUP_MARKS (STEPUP_LISTS * STORY_SONGS * 2)
enum { STEPUP_PLACE = STEPUP_MARKS, STEPUP_COUNT = STEPUP_PLACE + 6, STEPUP_LAST = STEPUP_COUNT + 3 * STEPUP_LEVELS, STEPUP_END = STEPUP_LAST + 3 };
#define stepup_on() (sdb.event->party.story_mode == MODE_STEPUP)
#define stepup_level(event) ((event) / STEPUP_MONTHS)
#define stepup_count(level) story_bits(STEPUP_COUNT + 3 * (level), 3)
static u32 story_bits(u32 at, u32 n);
static void party_start(s32 event, s32 story);
static void story_put(u32 at, u32 n, u32 v);

/* this game: where the player stands, and stood before it brought him on; the counts of its level then and now */
static struct { s32 place, from; u32 had, has; } stepup;

static s32 stepup_place(void) { s32 place = story_bits(STEPUP_PLACE, 6); return place < STEPUP_GOAL ? place : STEPUP_GOAL; }
/* of a place: that of the stage which led there */
static s32 stepup_month(s32 place)
{
    s32 stage = place > 1 ? place - 1 : 0;
    if (stage > 52) stage = 52;
    return stage < 28 ? stage / 4 : 7 + (stage - 28) / 5;
}
/* the first place of a month */
static s32 stepup_first(s32 month) { return 1 + (month < 7 ? month * 4 : 28 + (month - 7) * 5); }
static s32 stepup_open(s32 place) { return ev_plays & PLAYS_ALL ? STEPUP_MONTHS - 1 : stepup_month(place); }

static void stepup_start(s32 level, s32 month, s32 place)
{
    story_put(STEPUP_LAST, 3, level);
    party_start(level * STEPUP_MONTHS + month, 0);
    stepup.place = stepup.from = place;
}
static void stepup_song(s32 clear)
{
    s32 event = sdb.event->party.event, level = stepup_level(event);
    u32 n = stepup_count(level);
    if (clear && event % STEPUP_MONTHS == stepup_month(stepup.place) && n < 7) story_put(STEPUP_COUNT + 3 * level, 3, n + 1);
}
/* the game is over: three make a step, what is more goes on, a new month begins with none in any level */
static void stepup_finish(void)
{
    s32 level = stepup_level(sdb.event->party.event), i;
    stepup.from = stepup.place;
    stepup.had = stepup.has = stepup_count(level);
    if (stepup.has >= STEPUP_ASKS && stepup.place < STEPUP_GOAL) {
        stepup.place++;
        stepup.has -= STEPUP_ASKS;
        if (stepup_month(stepup.from) == stepup_month(stepup.place)) story_put(STEPUP_COUNT + 3 * level, 3, stepup.has);
        else for (stepup.has = i = 0; i < STEPUP_LEVELS; i++) { story_put(STEPUP_COUNT + 3 * i, 3, 0); LOOP_PAD(); }
    }
    story_put(STEPUP_PLACE, 6, stepup.place);
}
