/* What Lincle's PS2 game sells for DELLAR: the Qpros' parts, the three treasures of LINCLE KINGDOM and CUSTOMIZE's choices, at the
 * prices and on the conditions of the arcade's web site (the state of summer 2012). Its program knows nothing of them. Here they stand by the parts'
 * numbers; the screen is qpro_screen.c's. Included by songdb.c. */
enum { SHOP_ITEMS = QPRO_KINDS, SHOP_GOODS, SHOP_CATEGORIES = 8, SHOP_KINDS = SHOP_GOODS + SHOP_CATEGORIES, SHOP_TREASURES = 11 };      /* the kinds after the Qpros': the treasures, CUSTOMIZE's categories */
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
/* CUSTOMIZE's: frames, lane covers, turntables, explosions, song select's music, voices, notes, FULL COMBOs; the first one of each is free */
enum { GOODS_FRAME, GOODS_COVER, GOODS_DISC, GOODS_BURST, GOODS_MUSIC, GOODS_VOICE, GOODS_NOTES, GOODS_COMBO };
static const u8 shop_goods[SHOP_CATEGORIES] = { OWN_FRAME_RANDOM(GAME_LINCLE), OWN_COVER_RANDOM(GAME_LINCLE), OWN_TURNTABLE_RANDOM(GAME_LINCLE), OWN_EXPLOSION_RANDOM(GAME_LINCLE),
                                                OWN_MUSICS(GAME_LINCLE) + 1, NARRATOR_SONGS + 1, NOTE_KINDS, LINCLE_COMBOS + 1 };
static const struct { u8 category, upto; u32 price; } shop_runs[] = {
    { GOODS_FRAME, 1, 333333 }, { GOODS_FRAME, 2, 666666 }, { GOODS_FRAME, 3, 100000 },                 /* the third is EMPRESS's own, which the arcade did not sell: ours */
    { GOODS_COVER, 41, 2000 }, { GOODS_COVER, 49, 10000 },
    { GOODS_DISC, 3, 2000 }, { GOODS_DISC, 8, 4000 }, { GOODS_DISC, 10, 8000 }, { GOODS_DISC, 11, 16000 },
    { GOODS_BURST, 3, 2000 }, { GOODS_BURST, 8, 4000 }, { GOODS_BURST, 10, 8000 }, { GOODS_BURST, 11, 16000 },
    { GOODS_MUSIC, 5, 300000 }, { GOODS_VOICE, 2, 500000 },
    { GOODS_NOTES, 1, 100000 }, { GOODS_NOTES, 2, 200000 }, { GOODS_NOTES, 11, 50000 },
    { GOODS_COMBO, 2, 200000 }, { GOODS_COMBO, 8, 100000 }, { GOODS_COMBO, 9, 300000 }
};
#ifndef SHOP_TEST
#define shop_choices(category) (*(s32 *)(0x268bb0 + 4 * (category)))        /* how many the game offers, RANDOM with them */
#endif
/* whether a category is for sale: where its choices are the arcade's */
static s32 shop_sells(s32 category)
{
    return qpro_there() && kingdom_there() && sdb.event->qpro->views && shop_choices(category) == shop_goods[category] + 1 + (category == GOODS_BURST);
}
static u32 shop_place(s32 category, s32 n) { while (category--) { n += shop_goods[category]; LOOP_PAD(); } return n; }
/* the frames and narrators that can be won, too (prizes.c), -1 = not this one */
static s32 shop_prize(s32 category, s32 n) { return category == GOODS_FRAME ? NARRATOR_SONGS + n - 1 : category == GOODS_VOICE ? n - 1 : -1; }
static s32 shop_open(s32 category, s32 n)
{
    s32 won;
    u32 place;
    if (skin.home_game != GAME_LINCLE || n < 1 || category >= SHOP_CATEGORIES || n >= shop_goods[category]) return 1;
    won = shop_prize(category, n);
    if (!shop_sells(category)) return won < 0 || prize_open(won);
    place = shop_place(category, n);
    return !qp_kept->shop || event_all() || QPRO_BIT(qp_kept->goods, place) || (won >= 0 && prize(won) == 2);
}
/* 0x1d7aa0 where RANDOM picks song select's music (of 6) or a voice (of 3): one that the player has, for the music not the last one again */
u32 shop_random(u32 n)
{
    static u32 last;
    u32 category = n == shop_goods[GOODS_VOICE] ? GOODS_VOICE : GOODS_MUSIC, v = ca_random(n), k;
    if (skin.home_game != GAME_LINCLE || n != shop_goods[category]) return v;
    for (k = 0; k < n && (!shop_open(category, v) || (category == GOODS_MUSIC && v == last)); k++) { v = (v + 1) % n; LOOP_PAD(); }
    while (!shop_open(category, v)) { v = (v + 1) % n; LOOP_PAD(); }
    if (category == GOODS_MUSIC) last = v;
    return v;
}
/* the game's second try for the music */
u32 shop_random_again(u32 n) { return skin.home_game == GAME_LINCLE && shop_sells(GOODS_MUSIC) ? 0 : ca_random(n); }

static s32 shop_count(s32 kind)
{
    if (kind == SHOP_ITEMS) return kingdom_there() ? SHOP_TREASURES : 0;
    return kind < SHOP_ITEMS ? qpro_count[kind] : shop_sells(kind - SHOP_GOODS) ? shop_goods[kind - SHOP_GOODS] : 0;
}
static s32 shop_price(s32 kind, s32 part)
{
    const s32 category = kind - SHOP_GOODS;
    u32 i;
    if (kind == SHOP_ITEMS) return shop_treasures[part].price;
    if (kind < SHOP_ITEMS) return (shop_parts[kind][part] & SHOP_PRICE) * 100;
    for (i = 0; part && i < sizeof shop_runs / sizeof *shop_runs; i++) { if (shop_runs[i].category == category && part <= shop_runs[i].upto) return shop_runs[i].price; LOOP_PAD(); }
    return 0;
}
static s32 shop_has(s32 kind, s32 part)
{
    u32 place;
    if (kind == SHOP_ITEMS) return kd_kept->treasure[shop_treasures[part].treasure] >= shop_treasures[part].level;
    if (kind >= SHOP_GOODS) return shop_open(kind - SHOP_GOODS, part);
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
    } else if (kind < SHOP_ITEMS) {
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
static void shop_put(s32 category, s32 n) { u32 place = shop_place(category, n); qp_kept->goods[place >> 3] |= 1 << (place & 7); }
/* of what nothing lacks */
static void shop_buy(s32 kind, s32 part)
{
    dellar_purse -= shop_price(kind, part);
    if (kind == SHOP_ITEMS) kd_kept->treasure[shop_treasures[part].treasure] = shop_treasures[part].level;
    else if (kind >= SHOP_GOODS) shop_put(kind - SHOP_GOODS, part);
    else qpro_win(kind, part);
}
/* Once for a save: what came with a boss before there was a shop stays the player's, and so does what was chosen in CUSTOMIZE, all of
 * which was free. On MODE SELECT, so before another boss is beaten */
static void shop_opens(void)
{
    s32 kind, part;
    if (!qpro_there() || !kingdom_there() || qp_kept->shop) return;
    for (kind = 0; kind < QPRO_KINDS; kind++) for (part = 1; part < qpro_count[kind]; part++) {
        s32 boss = SHOP_BEFORE(shop_parts[kind][part]) - 1;
        if (boss >= 0 && boss < BOSSES && kingdom_beaten(boss)) qpro_win(kind, part);
        LOOP_PAD();
    }
    for (kind = 0; kind < SHOP_CATEGORIES; kind++) {
        part = kind < CH_FIRST ? cs_native_asset(kind) : ch_kept(kind - CH_FIRST);
        if (part > 0 && part < shop_goods[kind] && shop_sells(kind)) shop_put(kind, part);
        LOOP_PAD();
    }
    qp_kept->shop = 1;
}
