/* Where a player dresses the Qpro in Lincle's PS2 game and buys with DELLAR: the row QPRO SHOP in CUSTOMIZE (custom_choices.c). The arcade
 * has no such screen, its players did both on its web site. CUSTOMIZE makes room as a results scene does for popup.c and begins anew
 * on that row when this is over. What there is, its prices and what has to be done before: shop.c. Included by songdb.c. */
#define QPRO_SCREEN 20                  /* the container, the third of EMPRESS's announcements (release/lincle_qpro_screen.py) */
#define QPRO_CELLS 20                   /* of a page: five in a row */
enum { QS_KIND = QPRO_PLACES, QS_DIGIT = QS_KIND + SHOP_KINDS, QS_STEPUP = QS_DIGIT + 10, QS_MONTH, QS_GOAL = QS_MONTH + 12, QS_BOSS, QS_PRICE, QS_YOURS, QS_WORN, QS_PLAYER, QS_SONG,
       QS_MISSING, QS_BUYS, QS_BEAT, QS_PLAY, QS_LEVEL = QS_PLAY + QPRO_STARS, QS_TREASURE, QS_DOES = QS_TREASURE + TREASURES, QS_ICON = QS_DOES + SHOP_TREASURES, QS_SLOT = QS_ICON + SHOP_TREASURES, QS_CHOSEN };
#define QPRO_DARK 0x801c1814u           /* something has to be done for it first */
#define QPRO_FOR_SALE 0x80505050u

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
    s32 part, items = qs.kind == SHOP_ITEMS, worn = items ? 0 : qpro_wears(qs.player, qs.kind);
    for (part = qs.count = qs.at = 0; part < shop_count(qs.kind); part++) {
        if (items || qpro_made(qs.kind, part)) { if (part == worn) qs.at = qs.count; qs.part[qs.count++] = part; }
        LOOP_PAD();
    }
}
static s32 qs_shown(s32 kind, s32 part) { return shop_has(kind, part) || shop_price(kind, part); }
/* what the figure has on: the part under the cursor, too, if it is the player's or for sale */
static s32 qs_wants(s32 kind) { return qs.inside && kind == qs.kind && qs_shown(kind, qs.part[qs.at]) ? qs.part[qs.at] : qpro_wears(qs.player, kind); }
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
    if (qs.kind != SHOP_ITEMS) qp_kept->wears[qs.player][qs.kind] = part;
    qs.news = qpro_outfit(qs.player);
    qpro_play(0, QPRO_ATTACK); qpro_changed();
    party_sound(qs.news || qs.buys ? 0x10017 : 0x1000a);
    qs.buys = 0;
}
static void qs_choose(void)
{
    s32 part = qs.part[qs.at], of;
    if (shop_has(qs.kind, part)) { if (qs.kind != SHOP_ITEMS) qs_wear(part); }
    else if (shop_lacks(qs.kind, part, &of) != LACKS_NOTHING) { qpro_play(0, QPRO_DAMAGE); party_sound(0x1000f); }
    else if (!qs.buys) { qs.buys = 1; party_sound(0x10009); }
    else { shop_buy(qs.kind, part); qs_wear(part); }
}
static void qs_input(u32 input, s32 effect)
{
    s32 turn = (input & PARTY_RIGHT ? 1 : 0) - (input & PARTY_LEFT ? 1 : 0);
    if (turn) {
        s32 *at = qs.inside ? &qs.at : &qs.kind, n = qs.inside ? qs.count : SHOP_KINDS - !kingdom_there();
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
/* a word and the number behind it */
static void qs_line(u32 word, s32 value, s32 y, s32 own) { qs_word(word, 240, y, own); qs_number(value, 240 + qs_wide(word) + 10, y, own); }
/* a place of the list, its picture and, by its light, whether it is the player's, for sale or to be won */
static void qs_cell(const u32 *entry, s32 i, s32 cell)
{
    s32 part = qs.part[i], items = qs.kind == SHOP_ITEMS, x = 236 + cell % 5 * 76, y = 98 + cell / 5 * 64, at[6], of, lacks = shop_lacks(qs.kind, part, &of);
    u32 sprite = items ? QS_ICON + part : qpro_place(qs.kind, part);
    const u16 *rect = (const u16 *)(unsigned long)(entry[0x85] + sprite * 8);
    BADGE_DRAW_AT(QPRO_SCREEN << 16 | (qs.inside && i == qs.at ? QS_CHOSEN : QS_SLOT), x, y, 100, 100, 0, 0, 100, 0, 2, popup_screen, 11);
    at[0] = at[4] = (x + 5) * 16; at[1] = at[3] = (y + 4) * 16; at[2] = at[0] + rect[2] * 16; at[5] = at[1] + rect[3] * 16;
    qpro_quad(entry, QPRO_SCREEN << 16 | sprite, at, popup_screen, shop_has(qs.kind, part) ? QPRO_PLAIN : lacks == LACKS_NOTHING || lacks == LACKS_DELLAR ? QPRO_FOR_SALE : QPRO_DARK, 10);
}
/* what the chosen one is, costs, and lacks */
static void qs_tell(s32 blink)
{
    enum { NAME = 296, DOES = 322, PRICE = 366, LACKS = 396 };
    s32 part = qs.part[qs.at], items = qs.kind == SHOP_ITEMS, of = 0, lacks = shop_lacks(qs.kind, part, &of);
    if (items) {
        qs_line(QS_TREASURE + shop_treasures[part].treasure, shop_treasures[part].level, NAME, 100);
        qs_word(QS_DOES + part, 240, DOES, 100);
    } else qs_number(qs.at + 1, 560, PRICE, 60);
    if (qs.news) qs_word(QS_SONG, 240, LACKS, blink);
    if (shop_has(qs.kind, part)) { qs_word(!items && part == qpro_wears(qs.player, qs.kind) ? QS_WORN : QS_YOURS, 240, PRICE, 100); return; }
    if (lacks == LACKS_STEPUP) { qs_word(QS_STEPUP, 240, PRICE, 100); qs_word(QS_MONTH + of, 240 + qs_wide(QS_STEPUP) + 12, PRICE, 100); return; }
    if (lacks == LACKS_BOSS) { qs_line(QS_BOSS, of + 1, PRICE, 100); return; }
    qs_line(QS_PRICE, shop_price(qs.kind, part), PRICE, lacks == LACKS_NOTHING ? 100 : 40);
    if (lacks == LACKS_NOTHING) { if (qs.buys) qs_word(QS_BUYS, 240, LACKS, blink); }
    else if (lacks == LACKS_SONG) qs_word(QS_PLAY + of, 240, LACKS, 100);
    else if (lacks == LACKS_KNIGHT) qs_line(QS_BEAT, of + 1, LACKS, 100);
    else qs_line(lacks == LACKS_LEVEL ? QS_LEVEL : QS_MISSING, of, LACKS, 100);
}
static void qs_draw(void)
{
    s32 t = qs.tick, first = qs.at / QPRO_CELLS * QPRO_CELLS, i, x, blink = t % 40 < 24 ? 100 : 40;
    const u32 *entry = container_loaded(QPRO_SCREEN);
    animation_draw(QPRO_SCREEN, 0, t, 0, 0, 0, 100, 100, 100, 14);
    if (t < 18 || !entry) return;
    x = 34; qs_word(QS_PLAYER, x, 74, 100); qs_number(qs.player + 1, x + qs_wide(QS_PLAYER) + 8, 74, 100);
    qpro_draw(0, 20, 128, 220, 0, QPRO_PLAIN, 10);
    if (kingdom_there()) dellar_number(dellar_purse, dellar_sprite(DELLAR_WORD, 48, 423, 100, 9), 424, 100, 9);
    for (i = 0; i < SHOP_KINDS - !kingdom_there(); i++) { qs_word(QS_KIND + i, 236 + i * 64 + (54 - qs_wide(QS_KIND + i)) / 2, 72, i == qs.kind ? qs.inside ? 100 : blink : 40); LOOP_PAD(); }
    for (i = first; i < first + QPRO_CELLS && i < qs.count; i++) { qs_cell(entry, i, qs.kind == SHOP_ITEMS ? shop_treasures[i].treasure * 5 + shop_treasures[i].level - 1 : i - first); LOOP_PAD(); }
    qs_tell(blink);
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
