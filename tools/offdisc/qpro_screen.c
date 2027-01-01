/* Where a player dresses the Qpro in Lincle's PS2 game: the row QPRO in CUSTOMIZE (custom_choices.c). The arcade has no such screen, its
 * players did that on its web site. CUSTOMIZE makes room as a results scene does for popup.c and begins anew on that row when this is over.
 * Which part is won how: STEP UP's are the arcade's own (its program 10110750); a boss of LINCLE KINGDOM leaves its looks, and all others
 * are bought with DELLAR (dellar.c), as the program does not say how the arcade gave them. Included by songdb.c. */
#define QPRO_SCREEN 20                  /* the container, the third of EMPRESS's announcements (release/lincle_qpro_screen.py) */
enum { WAY_FIRST, WAY_STEPUP, WAY_BOSS, WAY_SHOP };
#define QPRO_CELLS 20                   /* of a page: five in a row */
enum { QS_KIND = QPRO_PLACES, QS_DIGIT = QS_KIND + QPRO_KINDS, QS_STEPUP = QS_DIGIT + 10, QS_MONTH, QS_GOAL = QS_MONTH + 12, QS_BOSS, QS_PRICE, QS_YOURS, QS_WORN, QS_PLAYER, QS_SONG, QS_SLOT, QS_CHOSEN };
#define QPRO_DARK 0x801c1814u           /* a part that is to be won */
#define QPRO_FOR_SALE 0x80505050u

static const u8 qpro_bosses[][3] = {    /* kind, part, boss by the program's order */
    { QPRO_HEAD, 21, 0 }, { QPRO_HEAD, 22, 2 }, { QPRO_HEAD, 26, 4 }, { QPRO_HEAD, 27, 5 }, { QPRO_HEAD, 28, 8 },
    { QPRO_HAIR, 23, 1 }, { QPRO_HAIR, 24, 0 }, { QPRO_HAIR, 25, 3 }, { QPRO_HAIR, 32, 4 }, { QPRO_HAIR, 33, 4 }, { QPRO_HAIR, 34, 6 }, { QPRO_HAIR, 35, 6 }, { QPRO_HAIR, 36, 7 },
    { QPRO_HAIR, 37, 8 }, { QPRO_HAIR, 38, 8 },
    { QPRO_FACE, 10, 1 }, { QPRO_FACE, 11, 0 }, { QPRO_FACE, 18, 4 }, { QPRO_FACE, 19, 6 }, { QPRO_FACE, 20, 8 },
    { QPRO_HAND, 25, 1 }, { QPRO_HAND, 26, 0 }, { QPRO_HAND, 27, 2 }, { QPRO_HAND, 28, 3 }, { QPRO_HAND, 34, 5 }, { QPRO_HAND, 35, 6 }, { QPRO_HAND, 36, 7 }, { QPRO_HAND, 37, 8 }, { QPRO_HAND, 38, 8 },
    { QPRO_BODY, 23, 1 }, { QPRO_BODY, 24, 0 }, { QPRO_BODY, 25, 2 }, { QPRO_BODY, 26, 3 }, { QPRO_BODY, 33, 4 }, { QPRO_BODY, 34, 5 }, { QPRO_BODY, 35, 6 }, { QPRO_BODY, 36, 7 },
    { QPRO_BODY, 37, 8 }, { QPRO_BODY, 38, 8 }
};
/* how a part is won; of: STEP UP's month from January on, 12 = the goal; the boss; the price */
static s32 qpro_way(s32 kind, s32 part, s32 *of)
{
    u32 i;
    if (!part) return WAY_FIRST;
    if (kind == QPRO_FACE ? part == 1 : part < 13 + (kind != QPRO_HEAD)) { *of = kind == QPRO_FACE ? 12 : part - (kind != QPRO_HEAD); return WAY_STEPUP; }
    for (i = 0; i < sizeof qpro_bosses / sizeof *qpro_bosses; i++) {
        if (qpro_bosses[i][0] == kind && qpro_bosses[i][1] == part) { *of = qpro_bosses[i][2]; return WAY_BOSS; }
        LOOP_PAD();
    }
    *of = dellar_part[kind];
    return WAY_SHOP;
}
static s32 qpro_has(s32 kind, s32 part)
{
    u32 place = qpro_place(kind, part);
    s32 of, way = qpro_way(kind, part, &of);
    return way == WAY_FIRST || event_all() || QPRO_BIT(qp_kept->won, place) || (way == WAY_BOSS && kingdom_there() && kd_kept->beaten >> of & (1u | 1u << BOSSES | 1u << 2 * BOSSES));
}

/* RUSH! PRINCESS GLASS OVER-KNEE! opens for good once a player wears the arcade's outfit for it, with any face */
s32 qpro_locked(s32 k) { return qpro_there() && sdb.event->qpro->song == SONG_KEY + k && !qp_kept->song; }
void qpro_song_won(s32 won) { if (qpro_there()) qp_kept->song = won; }
static s32 qpro_outfit(s32 player)
{
    const u8 *wears = qp_kept->wears[player];
    if (sdb.event->qpro->song == NOSLOT || qp_kept->song || wears[QPRO_HEAD] != 1 || wears[QPRO_HAIR] != 8 || wears[QPRO_HAND] != 13 || wears[QPRO_BODY] != 3) return 0;
    qp_kept->song = 1;
    pools_stale = (1u << NPOOL) - 1;
    return 1;
}

#ifndef QPRO_SCREEN_TEST
#define qpro_customize_closes(scene) ((void (*)(u8 *))0x155b40)(scene)
#define qpro_customize_frame(scene, a, b) ((void (*)(u8 *, u32, u32))0x1559e0)(scene, a, b)
#define qpro_customize_helps(text, shown) spr_set((u32 *)(unsigned long)(text), shown, 0x10)
#define qpro_customize_begins(scene) ((void (*)(u8 *))0x15d850)(scene)
#define qpro_effect() (((s32 (*)(s32))0x13ad30)(0) || ((s32 (*)(s32))0x13ad30)(1))
#define qpro_queue_idle() (!*(volatile u32 *)0x78af08)
#define qpro_enqueue(worker, job, to) ((void (*)(u32, void *, void *, void *))0x14cf90)(0, to, (void *)(worker), job)
#define qpro_changed() ((void (*)(u8 *, s32))0x1959f0)(((u8 *(*)(void))0x1686f0)(), 1)          /* the profile is to be saved */
#endif
#define QPRO_LARGEST (1024 + 128 * 208)
enum { FETCH_NONE, FETCH_ASKED, FETCH_READ };
static struct { volatile u32 state; s32 kind, part; u8 *to; } qpro_fetch;
/* on the loader's thread, for asset_queue: whether the request was ours */
int qpro_worker(u32 *q)
{
    if (q[0] != (u32)(unsigned long)qpro_worker || q[1] != (u32)(unsigned long)&qpro_fetch) return 0;
    if (qpro_fetch.state == FETCH_ASKED) { qpro_read(qpro_fetch.kind, qpro_fetch.part, qpro_fetch.to); __asm__ volatile("" ::: "memory"); qpro_fetch.state = FETCH_READ; }
    return 1;
}

static struct {
    s32 on, tick, leaving, held;
    s32 player, kind, inside, at, count, buys, news;            /* inside: among the parts, not the kinds; buys: OK was pressed once */
    u8 part[64], shown[QPRO_KINDS];                             /* the kind's parts that are there; what the sheets hold */
    u32 method[SCENE_METHODS], table;                           /* CUSTOMIZE's with this screen in it, its own */
} qs;

static void qs_list(void)
{
    s32 part, worn = qpro_wears(qs.player, qs.kind);
    for (part = qs.count = qs.at = 0; part < qpro_count[qs.kind]; part++) {
        if (qpro_made(qs.kind, part)) { if (part == worn) qs.at = qs.count; qs.part[qs.count++] = part; }
        LOOP_PAD();
    }
}
/* what the figure has on: the part under the cursor, too, if it is to be had */
static s32 qs_wants(s32 kind)
{
    s32 of, part = qs.part[qs.at];
    return qs.inside && kind == qs.kind && (qpro_has(kind, part) || qpro_way(kind, part, &of) == WAY_SHOP) ? part : qpro_wears(qs.player, kind);
}
/* one part after the other comes to the figure, read by the loader */
static void qs_dress(void)
{
    u32 *entry = qpro_loaded();
    s32 kind;
    if (!entry || !qpro_fetch.to || !qpro_queue_idle()) return;
    if (qpro_fetch.state == FETCH_READ) {
        memcpy_((void *)(unsigned long)entry[6 + 4 * qpro_fetch.kind], qpro_fetch.to, qpro_bytes[qpro_fetch.kind]);
        qs.shown[qpro_fetch.kind] = qpro_fetch.part; qpro_fetch.state = FETCH_NONE;
    }
    for (kind = 0; kind < QPRO_KINDS && qpro_fetch.state == FETCH_NONE; kind++) {
        if (qs.shown[kind] != qs_wants(kind)) {
            qpro_fetch.kind = kind; qpro_fetch.part = qs_wants(kind); qpro_fetch.state = FETCH_ASKED;
            qpro_enqueue(qpro_worker, &qpro_fetch, qpro_fetch.to);
        }
        LOOP_PAD();
    }
}
static void qs_wear(s32 part)
{
    qp_kept->wears[qs.player][qs.kind] = part; qs.buys = 0;
    qpro_play(0, QPRO_ATTACK); qpro_changed();
    qs.news = qpro_outfit(qs.player);
    party_sound(qs.news ? 0x10017 : 0x1000a);
}
static void qs_choose(void)
{
    s32 part = qs.part[qs.at], of, way = qpro_way(qs.kind, part, &of);
    if (qpro_has(qs.kind, part)) qs_wear(part);
    else if (way == WAY_SHOP && kingdom_there() && (s32)dellar_purse >= of) {
        if (!qs.buys) { qs.buys = 1; party_sound(0x10009); return; }
        dellar_purse -= of; qpro_win(qs.kind, part); qs_wear(part);
    } else { qpro_play(0, QPRO_DAMAGE); qs.buys = 0; }
}
static void qs_input(u32 input, s32 effect)
{
    s32 turn = (input & PARTY_RIGHT ? 1 : 0) - (input & PARTY_LEFT ? 1 : 0);
    if (turn) {
        s32 *at = qs.inside ? &qs.at : &qs.kind, n = qs.inside ? qs.count : QPRO_KINDS;
        *at = (*at + turn + n) % n; qs.buys = qs.news = 0;
        if (!qs.inside) qs_list();
        party_sound(0x10009);
    } else if (input & PARTY_OK) {
        if (qs.inside) qs_choose();
        else { qs.inside = 1; party_sound(0x1000a); }
    } else if (input & PARTY_BACK) {
        qs.buys = 0; party_sound(0x10004);
        if (!qs.inside) qs.leaving = 1;
        else { qs.inside = 0; qs_list(); }
    } else if (input & PARTY_SKIP || effect) { qs.player ^= 1; qs.buys = 0; qs_list(); party_sound(0x10009); }
}

#define qs_word(word, x, y, own) BADGE_DRAW_AT(QPRO_SCREEN << 16 | (word), x, y, 100, 100, 0, 0, own, 100 - (own), 2, popup_screen, 9)
static s32 qs_wide(u32 word) { short size[4]; sprite_size(QPRO_SCREEN << 16 | word, size); return size[2]; }
static s32 qs_number(u32 value, s32 x, s32 y, s32 own)
{
    s32 n = dellar_digits(value), i;
    for (i = n - 1; i >= 0; i--) { qs_word(QS_DIGIT + value % 10, x + i * 14, y, own); value /= 10; LOOP_PAD(); }
    return x + n * 14;
}
static void qs_draw(void)
{
    s32 t = qs.tick, first = qs.at / QPRO_CELLS * QPRO_CELLS, i, x, y, of = 0, part = qs.part[qs.at], way = qpro_way(qs.kind, part, &of), blink = t % 40 < 24 ? 100 : 40;
    u32 *entry = container_loaded(QPRO_SCREEN);
    animation_draw(QPRO_SCREEN, 0, t, 0, 0, 0, 100, 100, 100, 14);
    if (t < 18 || !entry) return;
    x = 34; qs_word(QS_PLAYER, x, 74, 100); qs_number(qs.player + 1, x + qs_wide(QS_PLAYER) + 8, 74, 100);
    qpro_draw(0, 20, 128, 220, 0, QPRO_PLAIN, 10);
    if (kingdom_there()) dellar_number(dellar_purse, dellar_sprite(DELLAR_WORD, 48, 423, 100, 9), 424, 100, 9);
    for (i = 0; i < QPRO_KINDS; i++) { x = 236 + i * 76; qs_word(QS_KIND + i, x + (66 - qs_wide(QS_KIND + i)) / 2, 72, i == qs.kind ? qs.inside ? 100 : blink : 40); LOOP_PAD(); }
    for (i = first; i < first + QPRO_CELLS && i < qs.count; i++) {
        u32 place = qpro_place(qs.kind, qs.part[i]);
        const u16 *rect = (const u16 *)(unsigned long)(entry[0x85] + place * 8);
        s32 like, chosen = qs.inside && i == qs.at, at[6], mine = qpro_has(qs.kind, qs.part[i]);
        x = 236 + (i - first) % 5 * 76; y = 98 + (i - first) / 5 * 64;
        BADGE_DRAW_AT(QPRO_SCREEN << 16 | (chosen ? QS_CHOSEN : QS_SLOT), x, y, 100, 100, 0, 0, 100, 0, 2, popup_screen, 11);
        at[0] = at[4] = (x + 5) * 16; at[1] = at[3] = (y + 4) * 16; at[2] = at[0] + rect[2] * 16; at[5] = at[1] + rect[3] * 16;
        like = mine ? QPRO_PLAIN : qpro_way(qs.kind, qs.part[i], &(s32){ 0 }) == WAY_SHOP ? QPRO_FOR_SALE : QPRO_DARK;
        qpro_quad(entry, QPRO_SCREEN << 16 | place, at, popup_screen, like, 10);
        LOOP_PAD();
    }
    x = 240; y = 366;
    if (part == qpro_wears(qs.player, qs.kind)) qs_word(QS_WORN, x, y, 100);
    else if (qpro_has(qs.kind, part)) qs_word(QS_YOURS, x, y, 100);
    else if (way == WAY_SHOP) { qs_word(QS_PRICE, x, y, qs.buys ? blink : 100); qs_number(of, x + qs_wide(QS_PRICE) + 12, y, qs.buys ? blink : (s32)dellar_purse >= of ? 100 : 40); }
    else if (way == WAY_BOSS) { qs_word(QS_BOSS, x, y, 100); qs_number(of + 1, x + qs_wide(QS_BOSS) + 8, y, 100); }
    else { qs_word(QS_STEPUP, x, y, 100); qs_word(QS_MONTH + of, x + qs_wide(QS_STEPUP) + 12, y, 100); }
    qs_number(qs.at + 1, 560, y, 60);
    if (qs.news) qs_word(QS_SONG, x, y + 30, blink);
}

/* to the row that it was opened from, with what was chosen and is not kept yet */
static void qs_back(u8 *scene)
{
    enum { CHOSEN = CH_FIRST + CH_ROWS };
    s32 *state = ch_state(scene), chosen[CHOSEN], i;
    for (i = 0; i < CHOSEN; i++) { chosen[i] = state[13 + i]; LOOP_PAD(); }
    qs.on = 0; *(u32 *)scene = qs.table;
    qpro_customize_closes(scene);
    for (i = 0x2c; i < 0x3c; i += 4) { I32(scene + i) = 0; LOOP_PAD(); }         /* its phase, the next one, their frames */
    qpro_customize_begins(scene);
    for (i = 0; i < CHOSEN; i++) { state[13 + i] = chosen[i]; LOOP_PAD(); }
    state[12] = CH_FIRST + CH_QPRO;
}

/* CUSTOMIZE's frames from then on */
extern void qpro_screen_hook(void);
void qpro_screen(u8 *scene)
{
    static const s32 none[] = { -1 };
    const s32 *more;
    s32 kind;
    if (qs.on != 2) {                                           /* what was drawn last is not needed any more */
        popup_black();
        if (++qs.tick < POPUP_CLEARS) return;
        if (qs.leaving) { qs_back(scene); return; }
        popup_free();
        { u32 *entry = skin_word(SKIN_ENTRIES + QPRO_SCREEN * 16); entry[1] = sdb.event->qpro->screen[0]; entry[2] = sdb.event->qpro->screen[1]; }
        popup_ask(QPRO_SCREEN);
        for (more = dellar_with(qpro_with(none, 1)); *more != -1; more++) { popup_ask(*more); LOOP_PAD(); }
        qpro_fetch.to = malloc_(QPRO_LARGEST);
        qs.on = 2; qs.tick = 0;
    } else {
        u32 input = party_input(), effect = qpro_effect();
        s32 pressed = effect && !qs.held;
        qs.held = effect;
        if (!popup_loaded()) { popup_black(); return; }
        if (!qs.tick) for (kind = 0; kind < QPRO_KINDS; kind++) { qs.shown[kind] = qpro_wears(qs.player, kind); LOOP_PAD(); }
        if (qs.tick > 18 && !qs.leaving) qs_input(input, pressed);
        qs_dress();
        qs_draw();
        qs.tick++;
        if (!qs.leaving || qpro_fetch.state != FETCH_NONE || !qpro_queue_idle()) return;
        free_(qpro_fetch.to); qpro_fetch.to = 0;
        qs.on = 3; qs.tick = 0;
    }
}
/* 0x1559e0 in CUSTOMIZE's frame: OK on the row opens it; begun anew on that row, it comes with FRAME's help */
void qpro_customize(u8 *scene, u32 a, u32 b)
{
    const s32 *state = ch_state(scene);
    if (I32(scene + 0x2c) == 1 && state[12] == CH_FIRST + CH_QPRO) qpro_customize_helps(state[3], CH_SCREEN | (sdb.event->choice_text + 2 * CH_QPRO));
    if (I32(scene + 0x2c) == 3 && state[0] == 2 && state[12] == CH_FIRST + CH_QPRO) {
        qs.table = *(u32 *)scene;
        for (s32 i = 0; i < SCENE_METHODS; i++) { qs.method[i] = ((const u32 *)(unsigned long)qs.table)[i]; LOOP_PAD(); }
        qs.method[SCENE_FRAME] = (u32)(unsigned long)qpro_screen_hook; qs.method[SCENE_DRAW] = SCENE_NOTHING;
        qs.on = 1; qs.tick = qs.leaving = qs.held = qs.kind = qs.inside = qs.buys = qs.news = 0;
        qs.player = qpro_alone() > 0;
        qs_list();
        *(u32 *)scene = (u32)(unsigned long)qs.method;
    }
    qpro_customize_frame(scene, a, b);
}
