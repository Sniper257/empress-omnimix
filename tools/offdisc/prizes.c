/* What CUSTOMIZE of Resort Anthem's and Lincle's PS2 games has locked at first. Two of their narrators: each with a FULL COMBO on a song of
 * its own, NORMAL or more, SINGLE or DOUBLE, as EMPRESS opens hers. The frames but the first: in Resort Anthem by clearing a song of the JAPAN
 * TOUR, of the WORLD TOUR, ANTHEM LANDING or Beach Side Bunny; in Lincle by the kingdom's Beridzebeth, then by the last boss of its second map. What
 * cannot be won here, as its song is not installed, is open. In Lincle the shop sells them, too (shop.c). Included by event.c; popup.c shows what was won. */
enum { PRIZES = NARRATOR_SONGS + OWN_FRAMES(GAME_RESORT) - 1 };
static s32 prize_lamp(s32 key, s32 need)
{
    s32 d;
    if (key < SONG_KEY || key == NOSLOT) return 0;
    for (d = 0; d < 10; d++) { if (d % 5 != 3 && slot_save(key - SONG_KEY, d / 5 * 2, d % 5)[15] >> 5 >= need) return 1; LOOP_PAD(); }
    return 0;
}
/* 0 it is not to be won, 1 not yet, 2 it was */
static s32 prize(s32 i)
{
    static const u8 songs[][2] = { { 0, 5 }, { 5, 13 }, { EV_FIRST, EV_PREVIEW } };
    s32 k, state = 0;
    if (skin.home_game < GAME_RESORT || !sdb.event) return 0;
    if (i < NARRATOR_SONGS) return sdb.event->narrator[i] == NOSLOT ? 0 : 1 + prize_lamp(sdb.event->narrator[i], ev_need(6));
    i -= NARRATOR_SONGS;
    if (skin.home_game == GAME_LINCLE) {
        k = i ? BOSS_SECOND : BOSS_FIRST;
        return i > 1 || !kingdom_there() || sdb.event->song[k] == NOSLOT ? 0 : 1 + kingdom_beaten(k);
    }
    for (k = songs[i][0]; k < songs[i][1]; k++) {
        if (sdb.event->song[k] != NOSLOT) state = 1;
        if (prize_lamp(sdb.event->song[k], 3)) return 2;
        LOOP_PAD();
    }
    return state;
}
static s32 prize_open(s32 i) { return !sdb.event || event_all() || prize(i) != 1; }
/* the narrators in CUSTOMIZE: the default one, the two, then RANDOM with both */
static s32 narrator_won(s32 n) { return n <= 0 || (n <= NARRATOR_SONGS ? prize_open(n - 1) : prize_open(0) && prize_open(1)); }
