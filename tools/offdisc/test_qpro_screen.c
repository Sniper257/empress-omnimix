/* qpro_screen.c on the PC: with shop.c: prices, conditions, what is bought and kept, and the way through the screen */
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
#define QPRO_SCREEN_TEST
#define I32(p) (*(s32 *)(p))
static u32 table[4];
#undef SKIN_ENTRIES
#define SKIN_ENTRIES 0
#define skin_word(a) ((void)(a),table)
#define memcpy_ memcpy
static u8 room[1 << 15];
#define malloc_(n) room
#define free_(p) ((void)(p))
static u32 pools_stale;
enum { DELLAR_CONTAINER = 21, PARTY_LEFT = 1, PARTY_RIGHT = 2, PARTY_OK = 4, PARTY_BACK = 8, PARTY_SKIP = 16, BOSSES = 9, BOSS_FIRST = 3, DELLAR_WORD = 10 };
enum { TREASURE_DERA, TREASURE_EXPERIENCE, TREASURE_RANK, TREASURES };
struct kept { u32 experience, dera, pieces[9], feathers, beaten; u16 jewels; u8 combo, treasure[TREASURES]; };
#define kd_kept ((struct kept *)(sdb.event->kingdom->state + 4))
#define kingdom_there() (sdb.event && sdb.event->kingdom)
#define dellar_purse (kd_kept->dera)
#define kingdom_beaten(boss) ((kd_kept->beaten >> (boss) & (1u | 1u << BOSSES | 1u << 2 * BOSSES)) != 0)
static u32 played;
#define song_played(k) (played >> (k) & 1)
static s32 all, heard, saved, ended, pressed, effect, drawn, words[400];
#define event_all() all
#define party_sound(n) (heard = (n))
#define party_input() pressed
#define qpro_effect() effect
#define qpro_changed() (saved++)
#define qpro_queue_idle() 1
#define SCENE_METHODS 36
#define SCENE_FRAME 17
#define SCENE_DRAW 18
#define SCENE_NOTHING 7
#define POPUP_CLEARS 2
#define popup_black() ((void)0)
#define popup_free() ((void)0)
#define popup_ask(c) ((void)(c))
#define popup_loaded() 1
#define qpro_customize_closes(s) ((void)0)
#define qpro_customize_helps(text, shown) (helped = (shown))
#define qpro_customize_frame(s, a, b) ((void)0)
#define qpro_customize_begins(s) (ended = 1, wheel[0] = wheel[12] = wheel[13] = 0)
#define ch_state(s) wheel
enum { CH_FIRST = 6, CH_ROWS = 2, CH_QPRO = CH_ROWS, CH_SCREEN = 453 << 16 };
static s32 helped;
static s32 wheel[40];
static const short popup_screen[4] = { 0, 0, 640, 480 };
#define BADGE_DRAW_AT(s, x, y, a, b, c, d, o, q, m, r, l) (drawn++, words[(s) & 0xffff & 255]++)
#define sprite_size(s, to) ((to)[2] = 40)
#define animation_draw(...) ((void)0)
#define dellar_sprite(...) 0
#define dellar_number(...) 0
static s32 dellar_digits(u32 v) { s32 n = 1; while (v > 9) { v /= 10; n++; } return n; }
#define QPRO_TEST
static u32 entries[2][0x8a]; static unsigned long long list[1 << 14], *packet = list;
#define QPRO_LOADED 2
#define qpro_entry(n) entries[n]
#define qpro_packet packet
#define QPRO_3D 27
#define qpro_pread(lba, off, n, to) ((s32)(n))
#define qpro_style() 0
static const s32 *dellar_with(const s32 *own) { return own; }
#include "qpro.c"
#include "shop.c"
static void qpro_enqueue_(void);
#define qpro_enqueue(worker, job, to) qpro_enqueue_()
void qpro_screen_hook(void) {}
#include "qpro_screen.c"
static void qpro_enqueue_(void) { u32 q[3] = { (u32)qpro_worker, (u32)&qpro_fetch, (u32)room }; assert(qpro_worker(q)); q[0] = 1; assert(!qpro_worker(q)); }

static u8 scene[256] __attribute__((aligned(8)));
static void frames(s32 n, s32 key) { while (n--) { packet = list; pressed = key; qpro_screen(scene); key = 0; } }
int main(void)
{
    static struct event event; static struct qpro qpro; static struct kingdom king; static u8 heap[1 << 18];
    s32 kind, part, of, lacks[8] = { 0 }, sold = 0;
    sdb.event = &event; event.qpro = &qpro; event.kingdom = &king; qpro.song = SONG_KEY + 5;
    qpro.star[0] = SONG_KEY + 1; qpro.star[1] = SONG_KEY + 2; qpro.star[2] = NOSLOT;
    memset(qpro.there, 0xff, sizeof qpro.there);
    for (kind = 0; kind < QPRO_KINDS; kind++) for (part = 1; part < 58; part++) {
        if (part >= qpro_count[kind]) { assert(!shop_parts[kind][part]); continue; }
        lacks[shop_lacks(kind, part, &of)]++; sold += shop_price(kind, part) > 0;
    }
    assert(lacks[LACKS_STEPUP] == 52 && lacks[LACKS_BOSS] == 1 && lacks[LACKS_SONG] == 4 && lacks[LACKS_KNIGHT] == 3 && sold == QPRO_PLACES - 5 - 53 && lacks[LACKS_DELLAR] == sold - 7);
    assert(shop_lacks(QPRO_HEAD, 1, &of) == LACKS_STEPUP && of == 1 && shop_lacks(QPRO_HAIR, 1, &of) == LACKS_STEPUP && !of);      /* February's horns, January's snowman, who has no head */
    assert(shop_lacks(QPRO_BODY, 13, &of) == LACKS_STEPUP && of == 12 && shop_lacks(QPRO_HEAD, 12, &of) == LACKS_STEPUP && of == 12 && shop_lacks(QPRO_FACE, 1, &of) == LACKS_STEPUP && of == 12);
    assert(shop_price(QPRO_HEAD, 30) == 38000 && shop_price(QPRO_HAIR, 40) == 12500 && shop_price(QPRO_FACE, 21) == 51000 && shop_price(QPRO_HAND, 43) == 8000 && shop_price(QPRO_BODY, 41) == 42000);       /* the last of each kind */
    /* what has to be done first */
    dellar_purse = 999999;
    assert(shop_lacks(QPRO_BODY, 20, &of) == LACKS_SONG && of == 0); played = 1u << 1; assert(shop_lacks(QPRO_BODY, 20, &of) == LACKS_SONG && of == 1);
    played |= 1u << 2; assert(shop_lacks(QPRO_BODY, 20, &of) == LACKS_NOTHING);        /* the third is not installed */
    assert(shop_lacks(QPRO_HAND, 18, &of) == LACKS_KNIGHT && of == BOSS_FIRST); kd_kept->beaten = 1u << (BOSSES + 3); assert(shop_lacks(QPRO_HAND, 18, &of) == LACKS_NOTHING);
    /* the left out picture comes with its boss; the others did in older saves, which keep them */
    assert(shop_lacks(QPRO_BODY, 23, &of) == LACKS_BOSS && of == 1 && !shop_has(QPRO_BODY, 23)); kd_kept->beaten = 1u << 1 | 1u << 9; assert(shop_has(QPRO_BODY, 23));
    assert(!shop_has(QPRO_HEAD, 21)); shop_opens(); assert(shop_has(QPRO_HEAD, 21) && shop_has(QPRO_HAIR, 23) && !shop_has(QPRO_HEAD, 22) && qp_kept->shop);
    kd_kept->beaten = (1u << 27) - 1; shop_opens(); assert(!shop_has(QPRO_HEAD, 22)); kd_kept->beaten = 0; assert(shop_has(QPRO_HEAD, 21));       /* once; a boss beaten today leaves nothing */
    memset(qp_kept->won, 0, sizeof qp_kept->won);
    /* the treasures, one level after the other */
    for (part = 0; part < SHOP_TREASURES; part++) {
        const s32 level = shop_treasures[part].level;
        if (part < SHOP_TREASURES - 1 && shop_treasures[part + 1].level > level) assert(shop_lacks(SHOP_ITEMS, part + 1, &of) == LACKS_LEVEL && of == level);
        dellar_purse = shop_price(SHOP_ITEMS, part) - 1; assert(shop_lacks(SHOP_ITEMS, part, &of) == LACKS_DELLAR && of == 1); dellar_purse++;
        assert(!shop_has(SHOP_ITEMS, part) && shop_lacks(SHOP_ITEMS, part, &of) == LACKS_NOTHING);
        shop_buy(SHOP_ITEMS, part); assert(!dellar_purse && shop_has(SHOP_ITEMS, part) && kd_kept->treasure[shop_treasures[part].treasure] == level);
    }
    assert(kd_kept->treasure[TREASURE_DERA] == 3 && kd_kept->treasure[TREASURE_EXPERIENCE] == 3 && kd_kept->treasure[TREASURE_RANK] == 5); memset(kd_kept->treasure, 0, TREASURES);
    all = 1; assert(shop_has(QPRO_HEAD, 21) && !shop_has(SHOP_ITEMS, 0)); all = 0;
    /* the song of the outfit */
    assert(qpro_locked(5) && !qpro_locked(4));
    { u8 *w = qp_kept->wears[1]; w[0] = 1; w[1] = 8; w[2] = 4; w[3] = 13; w[4] = 2; assert(!qpro_outfit(1)); w[4] = 3; assert(qpro_outfit(1) && !qpro_locked(5) && pools_stale && !qpro_outfit(1)); memset(w, 0, 5); }
    /* through the screen */
    entries[0][0] = entries[1][0] = (u32)heap; entries[0][0x84] = QPRO_CONTAINER; entries[1][0x84] = QPRO_SCREEN; entries[0][0x85] = entries[1][0x85] = entries[0][0x86] = (u32)heap;
    for (kind = 0; kind < QPRO_KINDS; kind++) entries[0][6 + 4 * kind] = (u32)heap + 32768;
    entries[0][1] = 5;
    static u32 methods[SCENE_METHODS];
    *(u32 *)scene = (u32)methods; I32(scene + 0x2c) = 3; wheel[0] = 2; wheel[12] = 7; wheel[13] = 4; wheel[20] = 9;
    qpro_customize(scene, 0, 0); assert(!qs.on); wheel[12] = 8; qpro_customize(scene, 0, 0); assert(qs.on && *(u32 *)scene != (u32)methods && qs.count == 36 && !qs.at);
    frames(24, 0); assert(qs.on == 2 && drawn);
    frames(1, PARTY_RIGHT); assert(qs.kind == QPRO_HAIR && qs.count == 51 && heard == 0x10009);
    frames(1, PARTY_LEFT); frames(1, PARTY_OK); assert(qs.inside);
    frames(1, PARTY_RIGHT); frames(1, PARTY_OK); assert(qp_kept->wears[0][QPRO_HEAD] != 1 && qpro_moves[0].motion == QPRO_DAMAGE);       /* February's: not to be had */
    for (part = 0; part < 12; part++) frames(1, PARTY_RIGHT);
    frames(3, 0); assert(qs.at == 13 && qs.shown[QPRO_HEAD] == 13);              /* the shop's can be tried on */
    dellar_purse = 17999; frames(2, PARTY_OK); assert(!qs.buys && dellar_purse == 17999 && heard == 0x1000f);
    dellar_purse = 18100; frames(1, PARTY_OK); assert(qs.buys && dellar_purse == 18100); frames(1, PARTY_OK);
    assert(dellar_purse == 100 && shop_has(QPRO_HEAD, 13) && qp_kept->wears[0][QPRO_HEAD] == 13 && saved == 1 && heard == 0x10017 && qpro_moves[0].motion == QPRO_ATTACK);
    frames(1, PARTY_OK); assert(dellar_purse == 100);                            /* once */
    frames(1, PARTY_LEFT); frames(1, PARTY_OK); assert(qp_kept->wears[0][QPRO_HEAD] == 13);
    frames(1, PARTY_SKIP); assert(qs.player == 1 && !qs.at); frames(8, 0); assert(!qs.shown[QPRO_HEAD]);
    /* the kingdom's things beside them: the figure stays as it is */
    frames(1, PARTY_BACK); frames(1, PARTY_LEFT); assert(qs.kind == SHOP_ITEMS && qs.count == SHOP_TREASURES); frames(1, PARTY_OK);
    dellar_purse = 10000; frames(2, PARTY_OK); frames(1, PARTY_OK); frames(4, 0);
    assert(!dellar_purse && kd_kept->treasure[TREASURE_DERA] == 1 && saved == 3 && !memcmp(qp_kept->wears[1], "\0\0\0\0", 5) && !qs.shown[QPRO_HEAD]);
    frames(1, PARTY_RIGHT); assert(qs.at == 1); frames(2, PARTY_OK); assert(!qs.buys && kd_kept->treasure[TREASURE_DERA] == 1);
    frames(1, PARTY_BACK); assert(!qs.inside && !ended); frames(4, PARTY_BACK); frames(3, 0); assert(ended && !qs.on && *(u32 *)scene == (u32)methods && !I32(scene + 0x2c) && wheel[12] == 8 && wheel[13] == 4 && wheel[20] == 9);
    event.choice_text = 131; I32(scene + 0x2c) = 1; qpro_customize(scene, 0, 0); assert(helped == (CH_SCREEN | 135) && !qs.on);
    puts("ok");
    return 0;
}
