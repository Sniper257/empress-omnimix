/* The notes and the FULL COMBO of the arcade's that LINCLE PS2 lets the player choose (tools/release/lincle_play.py): the arcade has them
 * from a player's profile, here they are rows of the settings, one choice for both players. Included by songdb.c.
 * Every kind of notes is in the containers of the notes, after EMPRESS's sprites; a FULL COMBO is another file for each of the two. */
enum { LC_NOTES, LC_COMBO, LC_ROWS };
static const u8 lc_count[LC_ROWS] = { LINCLE_NOTES, LINCLE_COMBOS + 1 };
static const u16 lc_first[2] = { 617, 618 };            /* sprites of the first kind of notes after the usual, narrow and wide: four each */

static u32 lc_there(void)
{
    return skin.home_game == GAME_LINCLE && sdb.event && sdb.event->combo[0][0][1] && !(skin.set && skin.set->note);
}

/* kept beside customize_render.c's (cs_keep), 0 = the usual ones */
static u32 lc_kept(u32 row)
{
    u32 n = ev_kept[6] >> (21 + 4 * row) & 15;
    return n < lc_count[row] ? n : 0;
}

static void lc_keep(const u32 *choice)
{
    ev_kept[6] = (ev_kept[6] & 0x1fffff) | choice[LC_NOTES] << 21 | choice[LC_COMBO] << 25;
}

/* before the play scene asks for its containers */
static void lc_put(void)
{
    static u32 file[2][2], hand[2][4], known;
    if (!lc_there()) return;
    u32 notes = lc_kept(LC_NOTES), combo = lc_kept(LC_COMBO), w, i;
    for (w = 0; w < 2; w++) {
        u32 *entry = skin_word(SKIN_ENTRIES + skin_note_cont[w] * 16) + 1, *tab = skin_word(skin_note_tab[w]);
        if (!known) {
            file[w][0] = entry[0]; file[w][1] = entry[1];
            for (i = 0; i < 4; i++) { hand[w][i] = tab[i]; LOOP_PAD(); }
        }
        const u32 *from = combo && sdb.event->combo[combo - 1][w][1] ? sdb.event->combo[combo - 1][w] : file[w];
        entry[0] = from[0]; entry[1] = from[1];
        for (i = 0; i < 4; i++) { tab[i] = notes ? skin_note_cont[w] << 16 | (lc_first[w] + 4 * (notes - 1) + i) : hand[w][i]; LOOP_PAD(); }
    }
    known = 1;
}
