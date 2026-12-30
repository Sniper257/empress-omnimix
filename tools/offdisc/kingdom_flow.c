/* LINCLE KINGDOM in STANDARD (kingdom.c has the rules, kingdom_screens.c the screens): the map comes before the first song, BOSS
 * SELECT in the place of the EXTRA STAGE's song select, the kingdom's result before the game's total. For one player alone, as on
 * the arcade. Included by party_flow.c. */
enum { FLOW_TOTAL = 0xf };
static struct { s32 after; } kingdom_way;                      /* where the result goes on to */
static s32 kingdom_plays(void) { return kingdom_there() && kingdom_file(0)[1] && flow_side() != 2 && flow_side() != 3; }
static s32 kingdom_goes(s32 screen) { return FLOW_PARTY + screen; }

/* STANDARD's first scene */
static s32 kingdom_first(void)
{
    kd.on = 0;
    return kingdom_plays() ? kingdom_goes(KINGDOM_MAP) : FLOW_LIST;
}
/* before the flow's frame, when a scene has ended: where it goes; the game's own next scene is asked once */
static s32 kingdom_next(u8 *flow, s32 answer)
{
    s32 scene = I32(flow + FLOW_SCENE), boss, chart;
    if (scene == kingdom_goes(KINGDOM_MAP)) return kingdom_on() ? FLOW_LIST : FLOW_LEAVE;
    if (scene == kingdom_goes(KINGDOM_RESULT)) return kingdom_way.after;
    if (!kingdom_on()) return answer;
    if (scene == kingdom_goes(KINGDOM_BOSSES)) {
        u16 key[1];
        boss = bosses_chosen(&chart);
        key[0] = sdb.event->song[boss];
        if (!ensure_saves() || !bind_keys(key, 1)) return FLOW_LIST;
        EV_SONG = (signed char)key_alias(key[0]); EV_CHART = chart;
        answer = FLOW_PLAY;
    }
    if (!answer) answer = flow_own(flow, scene);
    if (answer == FLOW_LIST && EV_STAGE == 3 && kingdom_bosses()) return kingdom_goes(KINGDOM_BOSSES);
    if (answer == FLOW_PLAY) {
        s32 key = alias_key(EV_SONG);
        boss = key >= SONG_KEY && key != NOSLOT ? event_of(key - SONG_KEY) : -1;
        kingdom_stage_begins(EV_STAGE, EV_STAGE >= 3 && boss < BOSSES ? boss : -1);
    }
    if (answer != FLOW_TOTAL && answer != FLOW_LEAVE) return answer;
    if (!kd.stage) return kingdom_goes(KINGDOM_MAP);            /* back from the first list */
    kingdom_finish();
    kingdom_way.after = answer;
    return kingdom_goes(KINGDOM_RESULT);
}
