/* PARTY MODE of SIRIUS PS2, by the arcade's rules (its program of 2009-12-21, CLifeGameData and CLifeModeFlow). Six events in
 * order, three songs each from the event's own list. A song brings fans, a failed one too; they add up for good, and an event
 * is won when they reach its number. The story is told before an event and after it is won. Events 3 and 6 go on from there
 * with one more song, the first time; its fans are the player's too, but not in the event's result. Included by event.c. */
#define PARTY_MOST 192000
static u32 party_needs(s32 event)
{
    static const u32 needs[PARTY_EVENTS] = { 1200, 6000, 26000, 46000, 95000, PARTY_MOST };
    return needs[event] / (ev_test ? 100 : 1);
}
enum { PARTY_SELECT, PARTY_BEFORE, PARTY_LIST, PARTY_PLAY, PARTY_STAGE, PARTY_RESULT, PARTY_AFTER, PARTY_EXTRA, PARTY_END, PARTY_DECIDE /* extra_decide.c */ };
#define ev_party ev_kept[9]             /* fans; from bit 18 the events won, from bit 24 those played; then its song */
#define party_fans() (ev_party & 0x3ffff)
#define party_won(event) (ev_party >> (18 + (event)) & 1)
#define party_played(event) (ev_party >> (24 + (event)) & 1)
#define PARTY_OPENED (1u << 30)         /* its song, by a code */
#define PARTY_TOLD (1u << 31)           /* popup.c has shown it */
/* its one more song; STORY's has a chart by the level */
static s32 party_extra(s32 event)
{
    s32 stage = event % STORY_TALES;
    if (sdb.event->party.story_mode == MODE_STEPUP) return -1;
    if (sdb.event->party.story_mode) return stage == 11 || stage == STORY_TALES - 1 ? event / STORY_TALES * 2 + (stage != 11) : -1;
    return event == 2 ? 0 : event == PARTY_EVENTS - 1 ? 1 : -1;
}

/* The last event's extra song: once that is won it is in all folders, as on the arcade */
static s32 party_song(s32 k) { return party_there() && !sdb.event->party.story_mode && sdb.event->party.extra[1].key == SONG_KEY + k; }
/* its first event, or a cleared STANDARD where it is not installed */
static s32 party_first(void) { return party_there() ? party_won(0) : !!(ev_plays & PLAYS_STANDARD); }
static s32 party_song_won(void) { return party_won(PARTY_EVENTS - 1) || ev_party & PARTY_OPENED; }

#include "story.c"

/* the last event that can be chosen: the one after the highest that was won */
static s32 party_open(void)
{
    s32 i = PARTY_EVENTS - 1;
    while (i && !party_won(i - 1) && !(ev_plays & PLAYS_ALL)) { i--; LOOP_PAD(); }
    return i;
}

/* the chart of slot k in the event's list, -1 = it is not there; its extra song is too, once the event was won */
static s32 party_chart(s32 k)
{
    const struct party *p = &sdb.event->party;
    const struct party_song *song = p->song + p->event * p->songs;
    s32 i, extra = party_extra(p->event);
    for (i = 0; !story_on() && i < p->stage && i < PARTY_STAGES; i++) { if (p->played[i] == SONG_KEY + k) return -1; LOOP_PAD(); }         /* once is enough */
    for (i = 0; i < (s32)p->songs; i++) { if (song[i].key == SONG_KEY + k) return song[i].chart; LOOP_PAD(); }
    return !story_on() && extra >= 0 && party_won(p->event) && p->extra[extra].key == SONG_KEY + k ? p->extra[extra].chart : -1;
}

/* what an event brings that was won before: a tenth */
static u32 party_part(u32 fans) { const struct party *p = &sdb.event->party; return party_won(p->event) && !p->won ? fans / 10 : fans; }

/* the fans of a song; the clear lamp adds to them, except one with ASSIST or EASY */
static u32 party_song_fans(const s32 *result, s32 second)
{
    const s32 *o = (const s32 *)ev_options(second);             /* +0x1c AUTO SCRATCH, +0x20 5KEYS */
    s32 easy = ev_easy(second), assist = easy == 2 || o[7] || o[8] || legacy_used, tenths = 10;
    if (!result[EV_FAILED] && !assist) tenths = event_combo(result) ? 13 : ev_hard(second) ? 12 : easy ? 10 : 11;
    return party_part((u32)(2 * result[EV_JUDGED] + result[EV_JUDGED + 1] + result[EV_JUDGED + 2]) * tenths / 10);
}

static void party_start(s32 event, s32 story)
{
    struct party *p = &sdb.event->party;
    p->event = event; p->stage = 0;
    p->fans[0] = p->fans[1] = p->fans[2] = p->fans[3] = p->notes = 0;
    if (stepup_on()) { p->won = p->story = 0; return; }
    p->won = story_on() && story_complete(event);               /* until its end: whether it was before */
    p->story = story || !(story_on() ? story_told(event) : party_played(event));
}

static void party_keep(u32 fans) { ev_party = (ev_party & ~0x3ffffu) | (fans > PARTY_MOST ? PARTY_MOST : fans); }

/* a song was played; the extra one, after the result, adds to the player's fans by itself */
static void party_stage(const s32 *result, s32 second)
{
    struct party *p = &sdb.event->party;
    if (story_on()) {
        if (p->stage < PARTY_STAGES) story_song(p->played[p->stage], !result[EV_FAILED]);
        if (stepup_on() && p->stage < PARTY_STAGES) stepup_song(!result[EV_FAILED]);
        story_score(result);
        return;
    }
    p->fans[p->stage] = party_song_fans(result, second);
    if (p->stage == PARTY_STAGES) party_keep(party_fans() + p->fans[p->stage]);
    else p->notes += result[EV_NOTES];
}

/* The event's end, after its last song or on leaving its list: what it brought is kept, and only the song for winning it can follow. */
static void party_finish(void)
{
    struct party *p = &sdb.event->party;
    p->stage = PARTY_STAGES;
    if (stepup_on()) { stepup_finish(); return; }
    if (story_on()) { p->won = !p->won && story_complete(p->event); if (p->won) pools_stale = (1u << NPOOL) - 1; return; }
    p->before = party_fans();
    party_keep(p->before + p->fans[0] + p->fans[1] + p->fans[2]);
    p->won = !party_won(p->event) && party_fans() >= party_needs(p->event);
    ev_party |= 1u << (24 + p->event) | (u32)p->won << (18 + p->event);
}

/* the screen after one that has ended */
static s32 party_next(s32 screen)
{
    struct party *p = &sdb.event->party;
    s32 extra = party_extra(p->event);
    switch (screen) {
    case PARTY_SELECT: return p->story ? PARTY_BEFORE : PARTY_LIST;
    case PARTY_BEFORE: return PARTY_LIST;
    case PARTY_LIST: return PARTY_PLAY;
    case PARTY_PLAY: return PARTY_STAGE;
    case PARTY_STAGE:
        if (++p->stage < PARTY_STAGES) return PARTY_LIST;
        if (p->stage > PARTY_STAGES) return PARTY_END;
        party_finish();
        return PARTY_RESULT;
    case PARTY_RESULT: return p->won || ((story_on() ? story_complete(p->event) : party_won(p->event)) && p->story) ? PARTY_AFTER : PARTY_END;
    case PARTY_AFTER: return p->won && extra >= 0 && p->extra[extra].key != NOSLOT ? PARTY_EXTRA : PARTY_END;
    case PARTY_EXTRA: return PARTY_STAGE;
    }
    return PARTY_END;
}
