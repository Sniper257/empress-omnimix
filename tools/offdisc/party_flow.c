/* PARTY MODE's way through the game (party.c has the rules, party_screens.c the screens of its own). It is a place in mode
 * select's wheel (select_badges.c, mode_party) and goes on as STANDARD's flow: that plays any chart and its results ask what
 * was played. In here the flow has other scenes to go to. Song select is BEGINNER's, one list without folders, in which every
 * row has a chart of its own. Included by songdb.c. */
enum { FLOW_TOTAL = 0xf, FLOW_STAGE = 0x12, FLOW_PLAY = 0x20, FLOW_PARTY = 0x40, FLOW_LEAVE = 0x7fffffff };     /* scenes; the first of ours */
#define FLOW_PHASE 0x2c                 /* 2: a scene has ended */
#define FLOW_SCENE 0x30
#define FLOW_SCENES 53                  /* the game's */
#define FLOW_OURS 8
#define PARTY_CHART_KIND 6              /* a play that keeps the records of BEGINNER charts */
#define DIFFICULTY_ROW ((s32 *)0x25d550)        /* song select's difficulties in mode 0, by scene +0x54 */
#ifndef PARTY_FLOW_TEST
extern s32 party_standard_body(u8 *flow, u32 arg);
#define flow_standard party_standard_body
#define flow_mode(mode) ((void (*)(u8 *, s32))0x1d8600)(((u8 *(*)(void))0x168600)(), mode)
#define flow_difficulty(d) ((void (*)(u8 *, s32))0x1d85b0)(((u8 *(*)(void))0x168600)(), d)            /* that song select begins with */
#define flow_side() ((s32 (*)(u8 *))0x1959a0)(((u8 *(*)(void))0x1686f0)())
#define flow_play_as(side) ((void (*)(u8 *, s32))0x1959b0)(((u8 *(*)(void))0x1686f0)(), side)
#define flow_own ((s32 (*)(u8 *, s32))0x172be0)        /* the scene after this one by itself; it counts the stages */
#define flow_song (*(s32 *)0x2ad38c)    /* that BEGINNER's song select has chosen */
#define flow_extra (*(u8 *)0x2ad27c)    /* the total result goes on to the ONE MORE EXTRA STAGE */
#define play_kind() ((s32 (*)(void))0x1f5830)()
#define number_put ((void (*)(void *, s32, s32, s32))0x210c10)
#define decide_there() (skin.home_game == GAME_RESORT && sdb.event && sdb.event->party.decide[1])
#endif
#define FLOW_RESULT 2                   /* the container of a song's result */
#define FLOW_COUNTS 120                 /* the frame of a result at which its last number begins to count, and how long it does */
#define FLOW_COUNT 160
static struct { s32 on, screen, side, shown; } party_way;
s32 party_on(void) { return party_way.on; }

/* what song select shows of the fans: that the event still needs, that the player has */
u32 party_shown(u32 had) { return had ? party_fans() : party_left(sdb.event->party.event, party_fans()); }

/* cleared of what the stage asks, that; cleared of its whole list, that */
s32 story_counts(s32 n)
{
    s32 event = sdb.event->party.event, value;
    if (!story_on() || stepup_on()) return -1;
    if (n & 1) return n == 1 ? story_needs(event) : story_songs(event, 0);
    value = story_songs(event, 2);
    return n || value < story_needs(event) ? value : story_needs(event);
}

static void party_difficulties(s32 on)
{
    DIFFICULTY_ROW[1] = on ? 0 : 6; DIFFICULTY_ROW[2] = on ? 1 : 6;
    if (story_on()) DIFFICULTY_ROW[3] = on ? 2 : 6;
}
/* the difficulty of the chosen row; 3 = BEGINNER, or none */
s32 party_row_chart(void)
{
    s32 at = MS_STATE && I32(MS_STATE + 0x3c) == 3 && window.active ? I32(MS_STATE + 8) : -1;
    return (u32)at < (u32)window.view ? window.diffs[at] : 3;
}
/* before song select's update: every row's difficulty is its own, and none of them but the first while a list is opened */
static void party_select_step(u8 *scene)
{
    s32 at = party_row_chart();
    if (MS_STATE) I32(MS_STATE + 0x34) = EV_STAGE;              /* what the screen after the choice says */
    I32(scene + 0x54) = at == 3 ? 0 : at + 1;
}

/* 0x173370, STANDARD begins; from mode select's PARTY MODE it is ours. Playing alone, on the side that was played last. */
s32 party_flow_begin(u8 *flow, u32 arg)
{
    s32 done;
    if (sdb.event) party_way.on = mode_party && party_there();
    done = flow_standard(flow, arg);
    if (!party_on()) return done;
    flow_mode(0);
    party_way.side = flow_side();
    flow_play_as(party_way.side == 1);
    EV_STAGE = 0;
    party_difficulties(1);
    if (stepup_on()) options_away(STEPUP_OFF, 0);
    return done;
}

/* and a song's result shows its fans, not the total score */
static void party_result_art(s32 on)
{
    static u32 own[2];
    static s32 other;
    u32 *entry = skin_word(SKIN_ENTRIES + FLOW_RESULT * 16), *party = sdb.event->party.result, i;
    if (on == other || !party[1]) return;
    for (i = 0; i < 2; i++) { if (on) own[i] = entry[1 + i]; entry[1 + i] = on ? party[i] : own[i]; LOOP_PAD(); }
    other = on;
}
/* 0x17e73c: the total score of a song's result, or its fans, which count up last */
void party_total(void *number, s32 value, s32 x, s32 y)
{
    const struct party *p = &sdb.event->party;
    s32 at;
    if (party_on() && p->result[1]) {
        at = party_way.shown++ - FLOW_COUNTS;
        value = p->fans[p->stage] * (at < 0 ? 0 : at < FLOW_COUNT ? at : FLOW_COUNT) / FLOW_COUNT;
    }
    number_put(number, value, x, y);
}

#include "kingdom_flow.c"
static s32 party_scene_of(s32 screen)
{
    party_result_art(screen == PARTY_STAGE);
    if (story_on() && !stepup_on()) options_away(screen == PARTY_PLAY || screen == PARTY_STAGE || screen == PARTY_EXTRA ? STORY_OFF : 0, 0);
    party_way.shown = 0;
    party_way.screen = screen;
    if (screen == PARTY_LIST) flow_difficulty(3);               /* with another it puts rows of its own before the songs */
    return screen == PARTY_LIST ? FLOW_LIST : screen == PARTY_STAGE ? FLOW_STAGE : screen == PARTY_PLAY || screen == PARTY_EXTRA ? FLOW_PLAY : FLOW_PARTY + screen;
}
/* 0x173320: its first scene */
s32 party_flow_first(void) { return party_on() ? party_scene_of(PARTY_SELECT) : kingdom_first(); }

/* before 0x172980, the flow's frame: where it goes when a scene has ended with an answer (0: by itself) */
s32 party_flow_next(u8 *flow, s32 answer)
{
    struct party *p = &sdb.event->party;
    s32 screen = party_way.screen, k;
    if (I32(flow + FLOW_PHASE) != 2) return answer;
    if (I32(flow + FLOW_SCENE) == FLOW_PARTY + PARTY_DECIDE) return FLOW_PLAY;
    if (!party_on()) {
        if (!answer && I32(flow + FLOW_SCENE) == FLOW_TOTAL && flow_extra && decide_there()) return FLOW_PARTY + PARTY_DECIDE;
        if (kingdom_on() || answer != FLOW_LEAVE || I32(flow + FLOW_SCENE) != FLOW_LIST || EV_STAGE <= 0) return kingdom_next(flow, answer);
        EV_STAGE--;                                             /* STANDARD left between two songs: the total of what was played */
        flow_extra = 0;
        return FLOW_TOTAL;
    }
    if (answer == FLOW_LEAVE && screen == PARTY_SELECT) {
        party_way.on = 0;
        if (stepup_on()) options_away(0, 0);
        party_difficulties(0);
        flow_play_as(party_way.side);
        return FLOW_LEAVE;
    }
    if (answer == FLOW_LEAVE && screen == PARTY_LIST) {
        if (!p->stage) return party_scene_of(PARTY_SELECT);
        party_finish();                                         /* what was played counts */
        return party_scene_of(PARTY_RESULT);
    }
    if (screen == PARTY_LIST) {
        k = alias_key(flow_song) - SONG_KEY;
        EV_SONG = flow_song; EV_CHART = k < 0 ? 0 : party_chart(k);
        if (EV_CHART < 0) return party_scene_of(PARTY_LIST);
        p->played[p->stage] = SONG_KEY + k;
    } else if (screen == PARTY_PLAY || screen == PARTY_EXTRA) {
        k = ev_second();
        party_stage(ev_result(k), k);
    }
    screen = party_next(screen);
    if (screen == PARTY_EXTRA) {
        const struct party_song *song = &p->extra[party_extra(p->event)];
        u16 key[1];
        key[0] = song->key;
        if (ensure_saves() && bind_keys(key, 1)) { EV_SONG = (signed char)key_alias(song->key); EV_CHART = song->chart; }
        else screen = PARTY_END;
    }
    if (screen == PARTY_END) screen = PARTY_SELECT;
    if (screen == PARTY_LIST || screen == PARTY_PLAY || screen == PARTY_EXTRA) EV_STAGE = p->stage;
    k = party_scene_of(screen);
    return screen == PARTY_EXTRA && decide_there() ? FLOW_PARTY + PARTY_DECIDE : k;
}

/* 0x1a1b40: what kind of play STANDARD's is */
s32 party_kind(void) { return party_on() && EV_CHART == 3 ? PARTY_CHART_KIND : 1; }

/* 0x151954, at boot: the game's scenes and ours */
extern void party_make0_hook(void), party_make1_hook(void), party_make5_hook(void), party_make6_hook(void), party_make9_hook(void), party_make16_hook(void), party_make17_hook(void), party_make18_hook(void);
const u32 *party_scenes(const u32 *game)
{
    static u32 table[(FLOW_SCENES + FLOW_OURS) * 3 + 1];
    static const u8 screen[FLOW_OURS] = { PARTY_SELECT, PARTY_BEFORE, PARTY_RESULT, PARTY_AFTER, PARTY_DECIDE, KINGDOM_MAP, KINGDOM_BOSSES, KINGDOM_RESULT };
    u32 i, *to = table + FLOW_SCENES * 3;
    if (game[FLOW_SCENES * 3] != FLOW_LEAVE) return game;
    for (i = 0; i < FLOW_SCENES * 3; i++) { table[i] = game[i]; LOOP_PAD(); }
    for (i = 0; i < FLOW_OURS; i++, to += 3) { to[0] = FLOW_PARTY + screen[i]; to[1] = 4; LOOP_PAD(); }
    to = table + FLOW_SCENES * 3 + 2;
    to[0] = (u32)(unsigned long)party_make0_hook; to[3] = (u32)(unsigned long)party_make1_hook;
    to[6] = (u32)(unsigned long)party_make5_hook; to[9] = (u32)(unsigned long)party_make6_hook;
    to[12] = (u32)(unsigned long)party_make9_hook;
    to[15] = (u32)(unsigned long)party_make16_hook; to[18] = (u32)(unsigned long)party_make17_hook; to[21] = (u32)(unsigned long)party_make18_hook;
    table[(FLOW_SCENES + FLOW_OURS) * 3] = FLOW_LEAVE;
    return table;
}

/* 0x2025ec, 0x202678 and 0x2029ec: what the sign and the frame of a song go by; a BEGINNER chart has a stage here too */
s32 party_sign(void) { return party_on() ? 1 : play_kind(); }
