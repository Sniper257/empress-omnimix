/* What becomes of STANDARD in Lincle's PS2 game (event.c, kingdom.c), by the arcade's rules: the cursor at SHADE on the EXTRA STAGE after
 * three stages of AA, DIAVOLO after it, and LINCLE KINGDOM's bosses when their place was chosen. */
#define lincle_gauge(second) (ev_hard_kind(course_side() ? 0 : (second)))
static void lincle_plays(s32 at, s32 key, s32 d, const s32 *result, s32 second)
{
    struct kingdom_stage *song;
    if (!kingdom_on() || at < 0 || at >= KINGDOM_STAGES) return;
    song = &kd.song[at];
    song->key = key; song->chart = d; song->notes = result[EV_NOTES];
    song->met = 1; song->won = !result[EV_FAILED];
    kd.stage = at + 1;
}
/* the EXTRA STAGE or the one after it was a boss: its feather; what follows, -1 = nothing */
static s32 lincle_boss(s32 at, s32 key, s32 d, const s32 *result, s32 second)
{
    s32 boss = key >= SONG_KEY && key != NOSLOT ? event_of(key - SONG_KEY) : -1, cleared = !result[EV_FAILED];
    if (d > 2) return -1;
    if (boss >= 0 && boss < BOSSES) kingdom_boss(boss, d, kingdom_judge(boss, d, cleared, event_fair(second, 1), event_rank(result), lincle_gauge(second)));
    return at == 3 && cleared && kingdom_feather(BOSS_SECOND, d) && !kingdom_feather(BOSS_LAST, d) && sdb.event->song[BOSS_LAST] != NOSLOT ? BOSS_LAST : -1;
}
/* Codes (event_code): all months of STEP UP, with the Qpro's song; the kingdom's songs, its second map and its bosses' charts; and all of it taken
 * back, but for the DELLAR in the purse and what it bought */
static void lincle_code(u32 done)
{
    s32 i;
    if (done == 1) { story_put(STEPUP_PLACE, 6, STEPUP_GOAL); qpro_song_won(1); }
    if (done == 4) {
        for (i = STEPUP_PLACE; i < STEPUP_LAST; i++) { story_put(i, 1, 0); LOOP_PAD(); }
        qpro_song_won(0);
    }
    if (!kingdom_there()) return;
    if (done == 2) kd_kept->beaten = (1u << 3 * BOSSES) - 1;
    if (done == 4) {
        u8 *kept = (u8 *)kd_kept;
        struct kingdom_kept had = *kd_kept;
        for (i = 0; i < (s32)sizeof *kd_kept; i++) { kept[i] = 0; LOOP_PAD(); }
        kd_kept->dera = had.dera;
        for (i = 0; i < TREASURES; i++) { kd_kept->treasure[i] = had.treasure[i]; LOOP_PAD(); }
    }
}
