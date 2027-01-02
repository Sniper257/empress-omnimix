/* What Lincle's PS2 game sells for DELLAR: the Qpros' parts and the three treasures of LINCLE KINGDOM, at the prices and on the
 * conditions of the arcade's web site (the state of summer 2012). Its program knows nothing of them. Here they stand by the parts'
 * numbers; the screen is qpro_screen.c's. Included by songdb.c. */
enum { SHOP_ITEMS = QPRO_KINDS, SHOP_KINDS, SHOP_TREASURES = 11 };      /* the kind after the Qpros': the treasures */
enum { LACKS_NOTHING, LACKS_STEPUP, LACKS_BOSS, LACKS_SONG, LACKS_KNIGHT, LACKS_LEVEL, LACKS_DELLAR };

/* A part's price in hundreds of DELLAR, 0 = not for sale: STEP UP's, or a boss leaves it. With it what had to be done before: */
#define SHOP_PRICE 0x7ff
#define SHOP_BEFORE(word) ((word) >> 11)
#define B(n) (((n) + 1) << 11)          /* nothing, but earlier versions of this game gave it with boss n of LINCLE KINGDOM */
#define S (10 << 11)                    /* three songs were played */
#define K (11 << 11)                    /* the kingdom's fourth boss was beaten */
enum { BEFORE_SONGS = 10, BEFORE_KNIGHT };
static const u16 shop_parts[QPRO_KINDS][58] = {
    [QPRO_HEAD] = { [13] = 180, 200, 85, 38, 38, 38, 38, 38, 150|B(0), 150|B(2), 65, 85, [26] = 185|B(4), 120|B(5), 135|B(8), 50, 380, 95,
        [25] = 120, [32] = 120, 120, 120, 120 },                                                       /* the second line of each kind was not sold: ours */
    [QPRO_HAIR] = { [14] = 100, 850, 50, 78, 48, 930|K, 1000|S, 1000, 1000, 158|B(1), 75|B(0), 280|B(3), 160, 180, 280, 120, 108, [32] = 260|B(4), 518|B(4), 250|B(6), 236|B(6),
        198|B(7), 180|B(8), 450|B(8), 360, 125,
        [31] = 180, [41] = 180, 1000, 1000, 1000, 1000, 1000, 1000, 1000, 180, 180 },
    [QPRO_FACE] = { [2] = 480, 780, 800, 40, 480, 1000|S, 1480, 1480, 540|B(1), 380|B(0), 650, 760, 520, 480, 480, [18] = 780|B(4), 490|B(6), 720|B(8), 510,
        [17] = 520, [22] = 520, 520, 520, 520 },
    [QPRO_HAND] = { [14] = 98, 280, 280, 320, 920|K, 30|S, 30, 100, 80, 45, 50, 120|B(1), 1000|B(0), 220|B(2), 280|B(3), 148, 30, 126, 180, [34] = 210|B(5), 95|B(6), 206|B(7),
        120|B(8), 198|B(8), 100, 226, 180, 29, 80,
        [33] = 120, [44] = 120, 120, 120, 120, 120, 120, 120, 45, 50, 120, 120, 120, 120, 120 },
    [QPRO_BODY] = { [14] = 180, 280, 620, 180, 180, 960|K, 1000|S, 380, 380, B(1), 230|B(0), 200|B(2), 480|B(3), 280, 624, 220, 582, 360, [33] = 542|B(4), 458|B(5), 328|B(6),
        320|B(7), 280|B(8), 420|B(8), 360, 682, 420,
        [32] = 360, [42] = 360, 360, 360, 360, 380, 380, 360, 360, 360, 360 }
};
#undef B
#undef S
#undef K
/* by the levels of the program's table (kingdom_times, kingdom_judge); each is sold after the one before it */
static const struct { u8 treasure, level; u32 price; } shop_treasures[SHOP_TREASURES] = {
    { TREASURE_DERA, 1, 10000 }, { TREASURE_DERA, 2, 20000 }, { TREASURE_DERA, 3, 30000 },
    { TREASURE_EXPERIENCE, 1, 10000 }, { TREASURE_EXPERIENCE, 2, 20000 }, { TREASURE_EXPERIENCE, 3, 30000 },
    { TREASURE_RANK, 1, 10000 }, { TREASURE_RANK, 2, 200000 }, { TREASURE_RANK, 3, 300000 }, { TREASURE_RANK, 4, 400000 }, { TREASURE_RANK, 5, 777777 }
};
static s32 shop_count(s32 kind) { return kind == SHOP_ITEMS ? kingdom_there() ? SHOP_TREASURES : 0 : qpro_count[kind]; }
static s32 shop_price(s32 kind, s32 part) { return kind == SHOP_ITEMS ? (s32)shop_treasures[part].price : (shop_parts[kind][part] & SHOP_PRICE) * 100; }
static s32 shop_has(s32 kind, s32 part)
{
    u32 place;
    if (kind == SHOP_ITEMS) return kd_kept->treasure[shop_treasures[part].treasure] >= shop_treasures[part].level;
    place = qpro_place(kind, part);
    return !part || event_all() || QPRO_BIT(qp_kept->won, place) ||
           (!shop_price(kind, part) && shop_parts[kind][part] && kingdom_there() && kingdom_beaten(SHOP_BEFORE(shop_parts[kind][part]) - 1));
}
/* why a player cannot have it yet; of: STEP UP's month from January on, 12 = the goal; the boss; the first of the songs that was not
 * played; the level that comes first; so much DELLAR */
static s32 shop_lacks(s32 kind, s32 part, s32 *of)
{
    s32 price = shop_price(kind, part), i;
    if (kind == SHOP_ITEMS) {
        *of = shop_treasures[part].level - 1;
        if (kd_kept->treasure[shop_treasures[part].treasure] < *of) return LACKS_LEVEL;
    } else {
        s32 before = SHOP_BEFORE(shop_parts[kind][part]);
        if (!price && !before) { *of = kind == QPRO_FACE ? 12 : part - (kind != QPRO_HEAD); return LACKS_STEPUP; }
        if (!price) { *of = before - 1; return LACKS_BOSS; }
        for (i = 0; before == BEFORE_SONGS && i < QPRO_STARS; i++) {
            u32 key = sdb.event->qpro->star[i];
            if (key != NOSLOT && !song_played(key - SONG_KEY)) { *of = i; return LACKS_SONG; }
            LOOP_PAD();
        }
        if (before == BEFORE_KNIGHT && kingdom_there() && !kingdom_beaten(BOSS_FIRST)) { *of = BOSS_FIRST; return LACKS_KNIGHT; }
    }
    *of = price - (kingdom_there() ? (s32)dellar_purse : 0);
    return *of > 0 ? LACKS_DELLAR : LACKS_NOTHING;
}
/* of what nothing lacks */
static void shop_buy(s32 kind, s32 part)
{
    dellar_purse -= shop_price(kind, part);
    if (kind == SHOP_ITEMS) kd_kept->treasure[shop_treasures[part].treasure] = shop_treasures[part].level;
    else qpro_win(kind, part);
}
/* Once for a save: what came with a boss before there was a shop stays the player's. On MODE SELECT, so before another boss is beaten */
static void shop_opens(void)
{
    s32 kind, part;
    if (!qpro_there() || !kingdom_there() || qp_kept->shop) return;
    for (kind = 0; kind < QPRO_KINDS; kind++) for (part = 1; part < qpro_count[kind]; part++) {
        s32 boss = SHOP_BEFORE(shop_parts[kind][part]) - 1;
        if (boss >= 0 && boss < BOSSES && kingdom_beaten(boss)) qpro_win(kind, part);
        LOOP_PAD();
    }
    qp_kept->shop = 1;
}
