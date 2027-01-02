/* dellar.c on the PC: what a song brings, the one purse, and where the numbers stand */
#include <assert.h>
#include <stdio.h>
#include <string.h>
typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned int u32;
typedef int s32;
#include "songdb.h"
static sdb_t sdb;
#define LOOP_PAD()
#define DELLAR_TEST
#define I32(p) (*(s32 *)(p))
static u32 table[4];
#undef SKIN_ENTRIES
#define SKIN_ENTRIES 0
#define skin_word(a) ((void)(a),table)
#define KINGDOM_DERA 999999
struct kept { u32 experience, dera; };
#define kd_kept ((struct kept *)(sdb.event->kingdom->state + 4))
#define qpro_there() (sdb.event && sdb.event->qpro)
enum { EV_FAILED = 22 };
static s32 results[2][23], fair = 1, play_fresh, kingdom, list_loaded, played_by, more;
#define ev_result(p) results[p]
#define event_fair(p, w) (fair)
#define event_rank(r) ((r)[0])
#define kingdom_on() kingdom
#define qpro_style() played_by
static struct { u32 sprite; s32 x, y; } drawn[64]; static s32 draws;
#define BADGE_DRAW_AT(s, x_, y_, a, b, c, d, o, q, m, r, l) (drawn[draws].sprite = (s) & 0xffff, drawn[draws].x = (x_), drawn[draws++].y = (y_))
static void dellar_load(void *scene, const s32 *list, s32 music) { (void)scene; (void)music; list_loaded = 0; while (list[list_loaded] != -1) list_loaded++; more = list[list_loaded - 1]; }
#define dellar_goes_on(scene, a, b) ((void)0)
/* a scene's list of containers with one of ours behind it, whose file is given */
static const s32 *list_with(const s32 *list, s32 container, const u32 *file)
{
    static s32 longer[32];
    u32 *entry = skin_word(SKIN_ENTRIES + container * 16);
    s32 i;
    entry[1] = file[0]; entry[2] = file[1];
    for (i = 0; i < 30 && list[i] != -1; i++) { longer[i] = list[i]; LOOP_PAD(); }
    longer[i] = container; longer[i + 1] = -1;
    return longer;
}
#include "dellar.c"
static void shop_opens(void) {}
static const void *qpro_beside(const void *list) { return list; }

int main(void)
{
    static struct event event; static struct qpro qpro; static struct kingdom king;
    static const s32 own[] = { 2, 304, -1 };
    u8 scene[64] = { 0 };
    s32 i;
    (void)&dellar_total_load;
    dellar_stage_load(0, own, 0); assert(list_loaded == 2);                      /* another game: nothing */
    sdb.event = &event; event.qpro = &qpro; event.kingdom = &king; qpro.dellar[0] = 9; qpro.dellar[1] = 1;
    play_fresh = 1;
    dellar_stage_load(0, own, 0); assert(list_loaded == 3 && more == DELLAR_CONTAINER && table[1] == 9 && dellar_purse == 500);     /* AAA */
    results[0][0] = 2; dellar_stage_load(0, own, 0); assert(dellar_purse == 800 && dellar.earned == 300 && dellar.game == 800);
    results[0][EV_FAILED] = 1; dellar_stage_load(0, own, 0); assert(dellar_purse == 800 && !dellar.earned);
    played_by = 1; dellar_stage_load(0, own, 0); assert(dellar_purse == 1300);       /* 2P alone */
    played_by = 4; dellar_stage_load(0, own, 0); assert(dellar.earned == 500); results[0][EV_FAILED] = 0;
    dellar_stage_load(0, own, 0); assert(dellar.earned == 800);                  /* both */
    fair = 0; dellar_stage_load(0, own, 0); assert(!dellar.earned); fair = 1;
    played_by = 0; assert(!dellar.told); kingdom = 1; dellar_stage_load(0, own, 0); assert(dellar.told);
    dellar_begin(); assert(!dellar.game && !dellar.told);
    dellar_purse = 999900; dellar_stage_load(0, own, 0); assert(dellar_purse == 999999 && dellar.earned == 99);
    /* the numbers: in the middle all the time, counting up to the purse */
    I32(scene + 0x2c) = 3; dellar_purse = 12345; dellar.earned = 300; dellar.tick = 0;
    *(u32 *)scene = RESULT_SCENE;
    for (i = 0; i <= DELLAR_FROM; i++) dellar_frame(scene, 0, 0);
    assert(!draws);
    dellar_frame(scene, 0, 0);
    assert(draws == 10 && drawn[0].sprite == DELLAR_WORD && drawn[1].sprite == 5 && drawn[5].sprite == 1 && drawn[6].sprite == DELLAR_PLUS);        /* 12045 +300 */
    i = drawn[0].x; assert(i + (DELLAR_WIDE + 50 + DELLAR_GAP + 40) / 2 == 320 && drawn[5].x == i + DELLAR_WIDE);
    for (i = 0; i < 90; i++) { draws = 0; dellar_frame(scene, 0, 0); }
    assert(drawn[1].sprite == 5 && drawn[3].sprite == 3);                         /* 12345 */
    *(u32 *)scene = TOTAL_SCENE; dellar.told = 1; draws = 0; dellar_frame(scene, 0, 0); assert(!draws);       /* the kingdom has said it */
    puts("ok");
    return 0;
}
