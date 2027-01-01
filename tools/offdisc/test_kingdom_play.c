/* Host test of kingdom_play.c: what is loaded before a song, who strikes when, where the two stand, and how it ends. */
#include <assert.h>
#include <string.h>
#include <sys/mman.h>
typedef unsigned u32;typedef int s32;typedef unsigned char u8;typedef unsigned short u16;
#define LOOP_PAD()
#define I32(p) (*(s32 *)(p))
enum { KINGDOM_STAGES = 5, KINGDOM_FILE_FIELD = 19, LAIR_CONTAINER = 232, QPRO_CONTAINER = 19, ENEMY_BOSS = 54, QPRO_PLAIN = 0, QPRO_ATTACK = 1, QPRO_DAMAGE = 2 };
static struct { s32 on; struct { u8 enemy; } song[KINGDOM_STAGES]; } kd;
static struct { s32 tick; } qpro_moves[1];
static s32 stage, party, room = 1, queued[2], queues, file, side, judged[5], phase = 5, end, heard, hard, gauge, loaded = 1, figure;
#define EV_STAGE stage
#define kingdom_on() kd.on
#define party_on() party
#define lair_file(n) (file = (n))
#define qpro_file(n) 1
#define ca_custom_queue(n) (room ? queued[queues++ & 1] = (n) : 0)
#define lair_enemy(enemy) ((enemy) % 3)
#define qpro_play(player, motion) (figure = (motion))
#define play_side() side
#define play_judged(side, i) judged[i]
#define play_phase() phase
#define play_end() end
#define play_time() heard
#define play_hard(side) hard
#define play_gauge(side) gauge
#define play_loaded(n) loaded
static u32 play_drawn = 77;
static struct { s32 n, x, y, zoom, tick, layer; } drawn[3];
static s32 draws;
static void put(s32 n, s32 x, s32 y, s32 zoom, s32 tick, s32 layer) { assert(draws < 3); drawn[draws].n = n; drawn[draws].x = x; drawn[draws].y = y; drawn[draws].zoom = zoom; drawn[draws].tick = tick; drawn[draws++].layer = layer; play_drawn = n; }
#define lair_draw(n, x, y, zoom, tick, layer) put(n, x, y, zoom, tick, layer)
#define qpro_draw(player, x, y, zoom, mirror, color, layer) put(-1, x, y, zoom, qpro_moves[0].tick, layer)
#include "kingdom_play.c"

static s32 scene[2], node[16];
static void frame(void) { draws = 0; fight_frame(node); assert(play_drawn == 77); }
static void frames(s32 n) { while (n--) frame(); }
static void begin(s32 layout, s32 enemy)
{
    memset(judged, 0, sizeof judged); phase = 5; end = heard = hard = gauge = queues = file = 0; figure = -1;
    scene[0] = layout; kd.on = 1; kd.song[stage].enemy = enemy; qpro_moves[0].tick = 20;
    fight_load();
}
static void stands(s32 i, s32 n, s32 x, s32 y) { assert(draws > i && drawn[i].n == n && drawn[i].x == x && drawn[i].y == y && drawn[i].layer == 20 + FIGHT_LAYER); }

int main(void)
{
    s32 i;
    assert(mmap((void *)0x2ad000, 0x1000, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS | MAP_FIXED, -1, 0) == (void *)0x2ad000);
    fight_scene() = (u8 *)scene; node[15] = 20;
    /* only in the kingdom, and only with the place's pictures in memory */
    begin(0, 4); assert(fight.on && file == KINGDOM_FILE_FIELD && queues == 2 && queued[0] == LAIR_CONTAINER && queued[1] == QPRO_CONTAINER);
    kd.on = 0; fight_load(); assert(!fight.on); kd.on = 1; party = 1; fight_load(); assert(!fight.on); party = 0;
    stage = KINGDOM_STAGES; fight_load(); assert(!fight.on); stage = -1; fight_load(); assert(!fight.on); stage = 2;
    room = 0; begin(0, 4); assert(!fight.on); frame(); assert(!draws); room = 1;
    /* the arcade's places; the second enemy of the place */
    begin(0, 4); frame(); assert(draws == 3);
    stands(0, -1, 320, 290); stands(1, 1 + 3 + ENEMY_STANDS, 176, 276); stands(2, 0, 223, 335);
    /* 21 PGREATs and GREATs are a blow, GOODs are nothing, a BAD or a POOR is the enemy's */
    judged[0] = 12; judged[1] = 8; judged[2] = 50; frame(); assert(figure == -1 && !fight.motion);
    judged[1]++; frame(); assert(figure == QPRO_ATTACK && drawn[1].n == 1 + 3 + ENEMY_HURT); frames(9); assert(fight.motion == ENEMY_STANDS);
    for (i = 3; i < 5; i++) { figure = -1; judged[i]++; judged[0]++; frame(); assert(figure == QPRO_DAMAGE && fight.motion == ENEMY_ATTACKS); }
    frames(28); assert(fight.motion == ENEMY_ATTACKS); frame(); assert(fight.motion == ENEMY_STANDS);
    /* won: the enemy flies up and off, the Qpro stays; what is judged after it changes nothing */
    gauge = 80; phase = 6; frame(); assert(fight.end == FIGHT_WON && figure == QPRO_ATTACK); frames(20); assert(drawn[1].y < 276); figure = -1; judged[4] = 9; frames(200);
    stands(0, -1, 320, 290); assert(drawn[1].y > 480 && drawn[1].x < 176 && figure == -1 && fight.motion == ENEMY_HURT);
    /* lost: the Qpro does; by the gauge of 80, or an empty one of HARD; also at the song's end with the phase still on */
    begin(0, 3); gauge = 79; end = 100; heard = 99; frame(); assert(!fight.end); heard = 100; frame(); assert(fight.end == FIGHT_LOST && figure == QPRO_DAMAGE);
    frames(10); assert(drawn[0].y < 290 && qpro_moves[0].tick <= 8 && drawn[1].x == 176 && drawn[1].y == 276);
    begin(0, 3); hard = 1; gauge = 2; phase = 6; frame(); assert(fight.end == FIGHT_WON); begin(0, 3); hard = 1; phase = 6; frame(); assert(fight.end == FIGHT_LOST);
    /* wide lanes and DOUBLE: aside, all three alike; DOUBLE's wide lanes leave no room */
    for (i = 1; i < 6; i++) {
        begin(i, 3); ((u8 *)scene)[5] = 1; frame(); assert(draws == 3 && drawn[0].zoom == (i > 3 ? 70 : 100));
        if (i > 3) { stands(0, -1, 80 + fight_aside[i], 310); stands(1, 1, fight_aside[i] - 25, 295); stands(2, 0, 10 + fight_aside[i], 345); }
        else { stands(0, -1, 320 + fight_aside[i], 290); stands(1, 1, 176 + fight_aside[i], 276); stands(2, 0, 223 + fight_aside[i], 335); }
        ((u8 *)scene)[5] = 0; frame(); assert(draws == (i > 3 ? 0 : 3));
    }
    scene[0] = 6; frame(); assert(!draws);
    /* a boss: the Qpro alone, and only PGREATs count */
    begin(0, ENEMY_BOSS + 3); assert(fight.on && queues == 1 && queued[0] == QPRO_CONTAINER && !file); frame(); assert(draws == 1); stands(0, -1, 320, 290);
    judged[1] = 90; judged[0] = 20; frame(); assert(figure == -1); judged[0]++; frame(); assert(figure == QPRO_ATTACK);
    begin(5, ENEMY_BOSS); ((u8 *)scene)[5] = 1; frame(); stands(0, -1, 60, 280); assert(drawn[0].zoom == 100);
    /* its pictures have not come in: the Qpro alone */
    loaded = 0; begin(0, 3); frame(); assert(draws == 1);
    return 0;
}
