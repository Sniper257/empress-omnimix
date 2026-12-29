/* PARTY MODE of SIRIUS PS2, by the arcade's rules (its program of 2009-12-21, CLifeGameData and CLifeModeFlow). Six events in
 * order, three songs each from the event's own list. A song brings fans, a failed one too; they add up for good, and an event
 * is won when they reach its number. The story is told before an event and after it is won. Events 3 and 6 go on from there
 * with one more song, the first time. Included by event.c. */
#define PARTY_MOST 192000
static u32 party_needs(s32 event)
{
    static const u32 needs[PARTY_EVENTS] = { 1200, 6000, 26000, 46000, 95000, PARTY_MOST };
    return needs[event] / (ev_test ? 100 : 1);
}
enum { PARTY_SELECT, PARTY_BEFORE, PARTY_LIST, PARTY_PLAY, PARTY_STAGE, PARTY_RESULT, PARTY_AFTER, PARTY_EXTRA, PARTY_END };
#define ev_party ev_kept[9]             /* fans; from bit 18 the events won, from bit 24 those played; then its song */
#define party_fans() (ev_party & 0x3ffff)
#define party_won(event) (ev_party >> (18 + (event)) & 1)
#define party_played(event) (ev_party >> (24 + (event)) & 1)
#define PARTY_OPENED (1u << 30)         /* its song, by a code */
#define PARTY_TOLD (1u << 31)           /* popup.c has shown it */
#define party_extra(event) ((event) == 2 ? 0 : (event) == PARTY_EVENTS - 1 ? 1 : -1)    /* its one more song */

/* The last event's extra song: once that is won it is in all folders, as on the arcade */
static s32 party_song(s32 k) { return party_there() && sdb.event->party.extra[1].key == SONG_KEY + k; }
static s32 party_song_won(void) { return party_won(PARTY_EVENTS - 1) || ev_party & PARTY_OPENED; }

/* the last event that can be chosen: the one after the highest that was won */
static s32 party_open(void)
{
    s32 i = PARTY_EVENTS - 1;
    while (i && !party_won(i - 1)) { i--; LOOP_PAD(); }
    return i;
}

/* the chart of slot k in the event's list, -1 = it is not there; its extra song is too, once the event was won */
static s32 party_chart(s32 k)
{
    const struct party *p = &sdb.event->party;
    s32 i, extra = party_extra(p->event);
    for (i = 0; i < p->stage && i < PARTY_STAGES; i++) { if (p->played[i] == SONG_KEY + k) return -1; LOOP_PAD(); }         /* once is enough */
    for (i = 0; i < PARTY_SONGS; i++) { if (p->song[p->event][i].key == SONG_KEY + k) return p->song[p->event][i].chart; LOOP_PAD(); }
    return extra >= 0 && party_won(p->event) && p->extra[extra].key == SONG_KEY + k ? p->extra[extra].chart : -1;
}

/* the fans of a song; the clear lamp adds to them, except one with ASSIST or EASY */
static u32 party_song_fans(const s32 *result, s32 second)
{
    const s32 *o = (const s32 *)ev_options(second);             /* +0x1c 1 EASY, 2 ASSIST EASY, +0x20 5KEYS */
    s32 assist = o[7] == 2 || o[8] || legacy_used, tenths = 10;
    if (!result[EV_FAILED] && !assist) tenths = event_combo(result) ? 13 : ev_hard(second) ? 12 : o[7] ? 10 : 11;
    return (u32)(2 * result[EV_JUDGED] + result[EV_JUDGED + 1] + result[EV_JUDGED + 2]) * tenths / 10 / (party_won(sdb.event->party.event) ? 10 : 1);
}

static void party_start(s32 event, s32 story)
{
    struct party *p = &sdb.event->party;
    p->event = event; p->stage = 0; p->won = 0;
    p->story = story || !party_played(event);
    p->fans[0] = p->fans[1] = p->fans[2] = p->most = 0;
}

/* a song was played; the extra one brings nothing */
static void party_stage(const s32 *result, s32 second)
{
    struct party *p = &sdb.event->party;
    if (p->stage >= PARTY_STAGES) return;
    p->fans[p->stage] = party_song_fans(result, second);
    p->most += 2 * result[EV_NOTES] / (party_won(p->event) ? 10 : 1);
}

/* The event's end: what it brought is kept. */
static void party_finish(void)
{
    struct party *p = &sdb.event->party;
    u32 fans = party_fans() + p->fans[0] + p->fans[1] + p->fans[2];
    p->before = party_fans();
    if (fans > PARTY_MOST) fans = PARTY_MOST;
    p->won = !party_won(p->event) && fans >= party_needs(p->event);
    ev_party = (ev_party & ~0x3ffffu) | fans | 1u << (24 + p->event) | (u32)p->won << (18 + p->event);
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
    case PARTY_RESULT: return p->won || (party_won(p->event) && p->story) ? PARTY_AFTER : PARTY_END;
    case PARTY_AFTER: return p->won && extra >= 0 && p->extra[extra].key != NOSLOT ? PARTY_EXTRA : PARTY_END;
    case PARTY_EXTRA: return PARTY_STAGE;
    }
    return PARTY_END;
}
