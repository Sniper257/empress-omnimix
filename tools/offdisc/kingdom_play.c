/* LINCLE KINGDOM during a song: the player's Qpro fights the song's enemy on a piece of the place's ground, below the movie. Places
 * and rules are the arcade's program's (10064cc0, 10064c10, 10064ad0). A boss's song has the Qpro alone here: the arcade's boss moves
 * with the judgements, in pictures too large to stay in memory beside a song. Everything is loaded before the song, and a screen
 * without room for it goes on without it. Included by songdb.c. */
#define FIGHT_GOODS 21                  /* PGREATs and GREATs for a blow; in a boss's song PGREATs */
#define FIGHT_FALLS 30                  /* who has lost flies up so long, then down */
#define FIGHT_LAYER 1                   /* behind the frame, before the movie */
enum { ENEMY_STANDS, ENEMY_ATTACKS, ENEMY_HURT };
enum { FIGHT_ON, FIGHT_WON, FIGHT_LOST };
static const struct fight_places { short zoom, qpro[2], enemy[2], ground[2], boss[2]; } fight_places[2] = {       /* SINGLE, DOUBLE */
    { 100, { 320, 290 }, { 176, 276 }, { 223, 335 }, { 320, 290 } },
    { 70, { 80, 310 }, { -25, 295 }, { 10, 345 }, { 60, 280 } } };
/* by the play screen's layout: 0, 1 SINGLE as on the arcade, 2, 3 its wide lane of 1P and 2P, 4, 5 DOUBLE at the left and in the middle:
 * as far aside as the lanes leave room */
static const short fight_aside[6] = { 0, 0, 182, -181, 424, 0 };
#define fight_scene() (*(u8 **)0x2ad5e8)
static struct { s32 on, alone, enemy, motion, tick, goods, seen[5], end, flown, dx, dy; } fight;

/* the game's loader takes the containers of a song's screens */
static __attribute__((noinline)) void fight_load(void)
{
    s32 i;
    for (i = 0; i < (s32)(sizeof fight / 4); i++) { ((s32 *)&fight)[i] = 0; LOOP_PAD(); }
    if (!kingdom_on() || party_on() || (u32)EV_STAGE >= KINGDOM_STAGES) return;
    fight.enemy = kd.song[EV_STAGE].enemy;
    fight.alone = fight.enemy >= ENEMY_BOSS;
    if (!fight.alone) {
        lair_file(KINGDOM_FILE_FIELD);
        if (!ca_custom_queue(LAIR_CONTAINER)) return;
    }
    fight.on = 1;
    if (qpro_file(1)) ca_custom_queue(QPRO_CONTAINER);
}

static void fight_strikes(s32 motion) { fight.motion = motion; fight.tick = 0; qpro_play(0, motion == ENEMY_HURT ? QPRO_ATTACK : QPRO_DAMAGE); }
static void fight_judged(s32 side)
{
    s32 i, now, new[5];
    for (i = 0; i < 5; i++) { now = play_judged(side, i); new[i] = now > fight.seen[i] ? now - fight.seen[i] : 0; fight.seen[i] = now; LOOP_PAD(); }
    if (fight.end) return;
    fight.goods += new[0] + (fight.alone ? 0 : new[1]);
    if (new[3] || new[4]) fight_strikes(ENEMY_ATTACKS);
    else if (fight.goods >= FIGHT_GOODS) { fight.goods = 0; fight_strikes(ENEMY_HURT); }
    if (play_phase() <= 5 && !(play_end() > 0 && play_time() >= play_end())) return;
    fight.end = (play_hard(side) ? play_gauge(side) > 0 : play_gauge(side) >= 80) ? FIGHT_WON : FIGHT_LOST;
    fight_strikes(fight.end == FIGHT_WON ? ENEMY_HURT : ENEMY_ATTACKS);
}
/* once a frame of the play screen, from the callback of the BPM's first digit, which each of its frames has */
static void fight_frame(const s32 *node)
{
    static const u8 length[] = { 60, 30, 10 };
    s32 side = play_side(), layout = I32(fight_scene());
    const struct fight_places *at = &fight_places[layout > 3];
    s32 layer = node[15] + FIGHT_LAYER, dx, qx, qy, ex, ey, held = play_drawn;
    if (!fight.on || (u32)layout > 5 || (layout > 3 && !fight_scene()[5])) return;           /* DOUBLE's wide lanes leave none */
    fight_judged(side);
    dx = fight_aside[layout];
    if (fight.alone) { qx = at->boss[0]; qy = at->boss[1]; } else { qx = at->qpro[0]; qy = at->qpro[1]; }
    ex = at->enemy[0]; ey = at->enemy[1];
    if (fight.end && fight.flown < (fight.end == FIGHT_WON ? 180 : 60)) {
        fight.dy += (fight.flown++ - FIGHT_FALLS) / 10;
        fight.dx += fight.end == FIGHT_WON ? -1 : 1;
    }
    if (fight.end == FIGHT_WON) { ex += fight.dx; ey += fight.dy; }
    else {                                                      /* not yet moved while it goes on */
        qx += fight.dx; qy += fight.dy;
        if (fight.end && qpro_moves[0].tick > 8) qpro_moves[0].tick = 8;       /* and stays so */
    }
    qpro_draw(0, dx + qx, qy, fight.alone ? 100 : at->zoom, 0, QPRO_PLAIN, layer);
    if (!fight.alone && play_loaded(LAIR_CONTAINER)) {
        lair_draw(1 + 3 * lair_enemy(fight.enemy) + fight.motion, dx + ex, ey, at->zoom, fight.tick, layer);
        lair_draw(0, dx + at->ground[0], at->ground[1], at->zoom, 0, layer);
        if (++fight.tick >= length[fight.motion]) {
            if (fight.end == FIGHT_WON) fight.tick = length[fight.motion] - 2;
            else fight.motion = fight.tick = 0;
        }
    }
    play_drawn = held;
}
