/* PARTY MODE's play screen, and STORY's (release/sirius_party_play.py and resort_story_play.py have the art): the arcade's frame, its gauge of twenty lights, and the
 * stage round the movie with the character who reacts to the judgements. The narrow lane is always chosen, as in the arcade.
 * Everything is loaded before the song; a frame only draws animations of the game's. Included by songdb.c. */
#define PLAY_FRAME 67                   /* containers: the narrow lane's frame; the stage, in place of the gallery's first picture */
#define PLAY_STAGE PARTY_CONTAINER
#define PLAY_LIGHTS 20
#define PLAY_LIGHT (PLAY_FRAME << 16 | 16)      /* a light's 44 pictures in blue, then in red; each is shown for four frames */
#define PLAY_STEPS 44
enum { REACT_FAILED = 5, REACT_CLEAR, REACT_FULL_COMBO, REACT_WAIT };          /* 0 to 4: the judgements, PGREAT first */
#ifndef PARTY_PLAY_TEST
#define play_side() (((u32 (*)(void))0x202eb0)() == 2)
#define play_random(n) ((s32)ca_random(n))
#define play_gauge(side) (((s32 (*)(s32))0x204cf0)(side))
#define play_hard(side) hard_option(side)
#define play_gauge_of(side) ((s32 *)(0x7a3420 + (side) * 0x40))         /* +8 its kind (0 NORMAL, 1 EASY, 2 HARD), +0x14 what a judgement does */
#define gauge_rate(gauge, k, notes) ((void (*)(s32 *, s32, long long))0x22fa20)(gauge, k, notes)
#define play_judged(side, n) (((s32 (*)(s32, s32))0x204e20)(side, n))
#define play_full_combo(side) (I32(*(u8 **)0x2ad5e8 + 0x240) >> (side) & 1)
#define play_phase() (*(s32 *)0x2ad534)                 /* 5: the song is going on */
#define play_end() (((s32 (*)(void))0x1ebd90)())
#define play_time() (*(s32 *)0x2ad470)
#define play_drawn (*(u32 *)0x2ad034)   /* the container of the animation being drawn */
#define play_graph (*(s32 *)0x2ad648)
#define play_movie ((short *)0x2ad5f0)                   /* its place: x, y, w, h */
#define movie_once ((void (*)(const short *, s32, s32, const short *))0x131cd0)
#define movie_twice(place, own, dx, dy, cut) ((void (*)(const short *, s32, s32, s32, s32))0x131cb0)(place, own, dx, dy, cut)
static s32 play_loaded(u32 id)
{
    u32 i;
    for (i = 0; i < (u32)N_CONTS; i++) { if (*(u32 *)(CONTS + i * 0x228 + 0x210) == id) return *(u32 *)(CONTS + i * 0x228) != 0; LOOP_PAD(); }
    return 0;
}
#endif
/* The arcade's gauge in PARTY MODE: what NORMAL's gains 1.3 times and loses 0.7 times, with EASY and HARD too; those only say how
 * it begins and ends. It is not made easier for charts of over 350 notes, as NORMAL's is. After the game has set it up. */
#define PLAY_EVEN 350
void party_gauge(s32 notes0, s32 notes1)
{
    s32 side, k;
    if (story_on()) return;                                     /* there it is NORMAL's own */
    for (side = 0; side < 2; side++) {
        s32 *gauge = play_gauge_of(side), kind = gauge[2], notes = side ? notes1 : notes0;
        if (!notes || (u32)kind > 2) continue;
        if (notes > PLAY_EVEN) notes += 2 * (notes - PLAY_EVEN);        /* the game takes a third of what is over */
        gauge[2] = 0;
        for (k = 0; k < 5; k++) { gauge_rate(gauge, k, notes); gauge[5 + k] = gauge[5 + k] * (k < 3 ? 13 : 7) / 10; LOOP_PAD(); }
        gauge[2] = kind;
    }
}

enum { PLAY_ONCE, PLAY_ROUND, PLAY_HOLD = 0x10 };               /* how an animation goes on after its end */
static struct { s32 on, side, who, reaction, at, tick, seen[5]; } party_play;

s32 party_play_on(void) { return party_play.on; }

/* The arcade shows the song's movie on two screens (its kind 3 of movie places); the third: both of them. */
static const short play_screens[3][4] = { { 178, 50, 141, 188 }, { 320, 50, 141, 188 }, { 178, 50, 283, 188 } };
static const short story_pane[2][4] = { { 319, 0, 314, 416 }, { 7, 0, 314, 416 } };        /* STORY: at its size, in the middle of what its frame leaves free */
/* 0x1f9f78, the game draws a frame of the movie: that once with four places for it, two and two the same here */
void party_movie(const short *place, s32 own, s32 cut, const short *shown)
{
    if (party_play.on && !story_on()) movie_twice(play_screens[0], own, play_screens[1][0] - play_screens[0][0], 0, cut);
    else movie_once(place, own, cut, shown);
}
/* what lies over a song's movie: drawn on the first screen, and the game copies that to the second */
void party_layers(s32 *view)
{
    s32 i;
    if (story_on()) { af_place(view, story_pane[party_play.side], story_pane[party_play.side]); return; }
    af_place(view, play_screens[0], play_screens[0]);
    for (i = 0; i < 4; i++) { ((short *)(view + 6))[i] = play_screens[1][i]; LOOP_PAD(); }
}

/* 0x1fa5ac: the player's choice of the lane, 1 = narrow; STEP UP has the frame of every other mode */
s32 party_lane(const u8 *options) { return party_on() && !stepup_on() ? 1 : I32(options + 0x84); }

/* before the game asks for the containers of a frame: whether ours is put in; play 0: the game's own again */
static s32 party_frame_put(u8 *play)
{
    static u32 own[2], pack;
    struct party *p = &sdb.event->party;
    u32 *entry = skin_word(SKIN_ENTRIES + PLAY_FRAME * 16), i;
    if (!play) {
        if (party_play.on) { entry[1] = own[0]; entry[2] = own[1]; skin.frame_pack = pack; }
        return party_play.on = 0;
    }
    party_play.side = play_side();
    if (!party_on() || I32(play) || !p->frame[party_play.side][1]) return 0;
    own[0] = entry[1]; own[1] = entry[2]; pack = skin.frame_pack;
    entry[1] = p->frame[party_play.side][0]; entry[2] = p->frame[party_play.side][1];
    entry = skin_word(SKIN_ENTRIES + PLAY_STAGE * 16);
    party_play.who = story_on() ? play_random(2) : p->event;
    entry[1] = p->stage_file[party_play.who][0]; entry[2] = p->stage_file[party_play.who][1];
    skin.frame_pack = EVENT_FRAME_PACK;
    play_graph = 0;                                             /* the character is where it would be */
    for (i = 0; i < 4; i++) { play_movie[i] = (story_on() ? story_pane[party_play.side] : play_screens[2])[i]; LOOP_PAD(); }                 /* where the game's shade goes */
    party_play.on = 1; party_play.reaction = REACT_WAIT; party_play.at = party_play.tick = 0;
    for (i = 0; i < 5; i++) { party_play.seen[i] = 0; LOOP_PAD(); }
    return 1;
}

static void play_draw(u32 animation, s32 x, s32 y, s32 tick, u32 after, s32 own, s32 layer)
{
    s32 params[16];
    u32 i;
    for (i = 0; i < 16; i++) { params[i] = 0; LOOP_PAD(); }
    params[0] = x; params[1] = y; params[4] = params[5] = 100; params[6] = own; params[7] = 100 - own; params[13] = layer;
    ANIMATION_DRAW(PLAY_STAGE, animation, tick, after, params);
}

/* A reaction is shown to its end, and judgements in the meantime do not matter; then she or he waits for the next. */
static void play_react(s32 side)
{
    static const short lengths[2][REACT_FAILED] = { { 56, 56, 42, 44, 44 }, { 48, 48, 60, 50, 50 } };          /* Celica's, Shiro's */
    s32 i, now, judged = -1, end = play_end(), hard = play_hard(side), gauge = play_gauge(side);
    for (i = 4; i >= 0; i--) {
        now = play_judged(side, i);
        if (now > party_play.seen[i]) judged = i;
        party_play.seen[i] = now;
        LOOP_PAD();
    }
    if (party_play.reaction < REACT_FAILED && party_play.at >= lengths[story_on() ? party_play.who : sdb.event->party.event >= 3][party_play.reaction]) { party_play.reaction = REACT_WAIT; party_play.at = 0; }
    if (party_play.reaction != REACT_WAIT) return;
    if (play_phase() > 5 || (end > 0 && play_time() >= end)) judged = play_full_combo(side) ? REACT_FULL_COMBO : (hard ? gauge > 0 : gauge >= 80) ? REACT_CLEAR : REACT_FAILED;
    if (judged >= 0) { party_play.reaction = judged; party_play.at = 0; }
}

/* the frame's callbacks: 100 the gauge, over it; 101 the stage, the last that it draws and so behind all of it, but STORY's before its
 * window */
s32 party_play_hud(const s32 *node)
{
    static const short window[2][2][2] = { { { 474, 35 }, { 18, 35 } }, { { 174, 29 }, { 317, 29 } } };        /* the character's: PARTY MODE's, STORY's */
    const short *place = window[story_on()][party_play.side];
    u32 frame = play_drawn;                                     /* it goes on after us */
    s32 layer = node[15], side = party_play.side, lit = play_gauge(side) / 5, hard = play_hard(side), i, own;
    if (node[0] == 100) {
        for (i = 0; i < lit && i < PLAY_LIGHTS; i++) {
            E8_DRAW(PLAY_LIGHT + party_play.tick / 4 % PLAY_STEPS + (hard || i >= 15 ? PLAY_STEPS : 0), node[2] + (side ? -17 : 17) * i, node[3], 100, 100, 0, 0, 100, 0, 2, 0, layer);
            LOOP_PAD();
        }
        return 0;
    }
    play_graph = 0;
    play_react(side);
    own = party_play.tick < 15 ? party_play.tick * 100 / 15 : 100;
    party_play.tick++;
    if (play_loaded(PLAY_STAGE)) {                              /* without room for them the song goes on alone */
        if (!story_on()) play_draw(0, 0, 0, party_play.tick, PLAY_ROUND, own, layer);
        play_draw(1 + party_play.reaction, place[0], place[1], party_play.at, party_play.reaction == REACT_WAIT ? PLAY_ROUND : PLAY_HOLD, own, layer);
    }
    party_play.at++;
    play_drawn = frame;
    return 0;
}
