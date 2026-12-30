/* qpro.c on the PC: what a scene loads, how a figure is dressed, and the packets for its four corners */
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned int u32;
typedef int s32;
#include "songdb.h"
static sdb_t sdb;
#define LOOP_PAD()
#define QPRO_TEST
static u32 table[4];
#undef SKIN_ENTRIES
#define SKIN_ENTRIES 0
#define skin_word(a) ((void)(a),table)
static u32 entries[2][0x8a];
static s32 loaded, reads, layer3d = 27;
static u8 heap[1 << 18] __attribute__((aligned(16)));
static unsigned long long list[8192], *packet = list;
#define QPRO_LOADED loaded
#define qpro_entry(n) entries[n]
#define qpro_packet packet
#define QPRO_3D layer3d
static s32 qpro_pread(u32 lba, u32 off, u32 n, void *to) { assert(lba == 77); (void)to; reads = reads * 31 + off + n; return n; }
static u32 drawn[256]; static s32 draws;
static void draw(u32 sprite, s32 layer) { drawn[draws++] = sprite; (void)layer; packet[0] = 0x20000008; packet[4] = 0x38d9a0; packet += 20; }
static s32 played_by;
#define qpro_style() played_by
#define BADGE_DRAW_AT(s, x, y, a, b, c, d, o, q, m, r, l) draw(s, l)
static const s32 *list_with(const s32 *list, s32 container, const u32 *file) { static s32 out[4]; out[0] = list[0]; out[1] = list[1]; out[2] = container; out[3] = -1; table[1] = file[0]; table[2] = file[1]; return out; }
#include "qpro.c"

int main(void)
{
    static struct event event;
    static struct qpro qpro;
    static const s32 own[] = { 303, 302, -1 };
    u8 part[5] = { 3, 7, 1, 2, 4 };
    const s32 *with;
    s32 i;
    assert(qpro_with(own, 1) == own);
    sdb.event = &event; event.qpro = &qpro; qpro.parts = 77;
    assert(qpro_with(own, 1) == own);                           /* no pictures */
    qpro.file[0][0] = 5; qpro.file[0][1] = 6; qpro.file[1][0] = 7; qpro.file[1][1] = 8;
    with = qpro_with(own, 2);
    assert(with[0] == 303 && with[2] == QPRO_CONTAINER && with[3] == -1 && table[1] == 7 && table[2] == 8);
    memset(qpro.there, 0xff, sizeof qpro.there);
    assert(qpro_place(QPRO_BODY, 51) == QPRO_PLACES - 1 && sizeof(struct qpro_kept) == 42);
    for (i = 0; i < 5; i++) qp_kept->wears[0][i] = part[i];
    assert(qpro_wears(0, QPRO_BODY) == 4);
    assert(qpro_win(QPRO_HAIR, 3) && !qpro_win(QPRO_HAIR, 3) && QPRO_BIT(qp_kept->won, 36 + 3));
    qpro.there[qpro_place(QPRO_BODY, 4) >> 3] = 0;
    assert(!qpro_win(QPRO_BODY, 4));
    assert(!qpro_wears(0, QPRO_BODY));                          /* it is not there any more */
    qpro.there[qpro_place(QPRO_BODY, 4) >> 3] = 0xff;
    qp_kept->wears[0][QPRO_HAIR] = 200; assert(!qpro_wears(0, QPRO_HAIR));
    loaded = 1; entries[0][0x84] = QPRO_CONTAINER; assert(!qpro_loaded());
    qpro_draw(0, 0, 0, 100, 0, QPRO_PLAIN, 10); assert(!draws);
#if UINTPTR_MAX == 0xffffffffu
    entries[0][0] = (u32)(uintptr_t)heap; entries[0][1] = 5; entries[0][0x85] = (u32)(uintptr_t)(heap + 256); entries[0][0x86] = (u32)(uintptr_t)(heap + 1024);
    ((u16 *)(heap + 256))[1 * 4] = 3; ((u16 *)(heap + 256))[1 * 4 + 1] = 1024 + 9; ((u16 *)(heap + 256))[1 * 4 + 2] = 80; ((u16 *)(heap + 256))[1 * 4 + 3] = 40;
    for (i = 0; i < 100 * 12; i++) { short *c = (short *)(heap + 1024) + 6 * i; c[0] = 160; c[1] = 320; c[2] = 1120; c[3] = 336; c[4] = 150; c[5] = 900; }
    qpro_filled(entries[0]); assert(reads);
    qpro_play(0, QPRO_DAMAGE);
    qpro_draw(1, 10, 20, 100, 0, QPRO_PLAIN, 10); assert(!draws);                /* the container has one */
    qpro_draw(0, 10, 20, 100, 0, QPRO_PLAIN, 10);
    assert(draws == 12 && drawn[0] == (QPRO_CONTAINER << 16 | 7) && drawn[11] == (QPRO_CONTAINER << 16 | 1) && drawn[4] == (QPRO_CONTAINER << 16 | 5));      /* its face of pain */
    assert(packet == list + 12 * 32);
    {
        const unsigned long long *q = list + 11 * 32;
        assert((q[0] & 0xffffffff) == (0x20000000 | 15) && (q[2] & 0x7fff) == 14 && q[4] == 0x38d9a0 && q[11] == 1);
        assert((q[8] & 0x7ff) == 10 && (q[8] >> 16 & 0x7ff) == 99 && (q[8] >> 32 & 0x7ff) == 20 && (q[8] >> 48) == 139);
        assert((q[14] & 0xffff) == 0x6c00 - 8 + 160 + 160 && (q[14] >> 16 & 0xffff) == 0x7100 - 8 + 320 + 320 && q[14] >> 32 == 0x13880);
        assert(q[12] == (3u << 4 | 9u << 20) && q[20] == (83u << 4 | 49u << 20));
        assert((q[22] & 0xffff) == 0x6c00 - 8 + 160 + 1120 + 150 - 160);        /* the fourth from the three */
    }
    for (i = 1; i < 10; i++) qpro_draw(0, -50, 420, 100, 1, QPRO_PLAIN, 30);
    assert(!qpro_moves[0].motion && !qpro_moves[0].tick);                        /* back to standing */
    assert((packet[-32 + 8] & 0x7ff) == 0 && (packet[-32 + 8] >> 48) == 479 && packet[-32 + 14] >> 32 == 0);
    assert((packet[-32 + 14] & 0xffff) == 0x6c00 - 8 - 800 + 1440 - 160);        /* mirrored in its box */
    draws = 0; qpro_draw(0, 640, 0, 100, 0, QPRO_PLAIN, 10); assert(!draws);
#endif
    puts("ok");
    return 0;
}
