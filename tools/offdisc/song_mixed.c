/* Folders that show every song (launcher.cfg `allsongs`, on unless 0), as the newer arcade versions do: a song without
 * the selected difficulty shows its next lower chart, or its lowest one above. LEVEL, NO PLAY and BEGINNER stay as they
 * are. The game keeps one difficulty (scene +0x54, an index), writes the highlighted row's into it with every step and
 * plays it, so the selected one is kept here and only the difficulty button changes it. */
static struct { s32 pick, row; } mixed;     /* the selected difficulty; the row's the game last had */
static const u8 MIXED_DIFFS[4] = { 0, 1, 2, 4 };

static s32 mixed_index(s32 d) { return d == 4 ? 3 : d; }

/* the difficulty a song with these charts shows; d itself if it has none */
static s32 chart_for(u32 charts, s32 d)
{
    s32 i, at = mixed_index(d);
    if (!sdb.all_charts || d == 3 || (u32)d > 4 || (d == 4 && skin.sirius_ps2)) return d;    /* the black ANOTHER's page has only its songs */
    for (i = at; i >= 0; i--) { if (charts >> MIXED_DIFFS[i] & 1) return MIXED_DIFFS[i]; LOOP_PAD(); }
    for (i = at + 1; i < 4; i++) { if (charts >> MIXED_DIFFS[i] & 1) return MIXED_DIFFS[i]; LOOP_PAD(); }
    return d;
}

/* the difficulty a folder is asked for: the game asks with the row's */
static s32 mixed_pick(s32 d) { return sdb.all_charts && d == mixed.row ? mixed.pick : d; }

/* the EMPRESS songs of a per-difficulty folder: bit d = chart listed */
static u8 game_charts[FIRST];
static void game_charts_read(u8 *ctx, s32 vf)
{
    s32 i, s, d;
    for (s = 0; s < FIRST; s++) { game_charts[s] = 0; LOOP_PAD(); }
    for (d = 0; d < (vf < VF_LEVEL ? 1 : 5); d++) {
        u8 *l = vf < VF_LEVEL ? ctx : game_list(ctx, vf, d);
        for (i = 0; d != 3 && i < I32(l + 4); i++) {
            s = l[0x1f8 + i];
            if (s < FIRST && l[9 + i] < 5 && (vf >= VF_LEVEL || sdb.emp_fold[s] == vf)) game_charts[s] |= 1 << l[9 + i];
            LOOP_PAD();
        }
        LOOP_PAD();
    }
}
static s32 game_chart(s32 s, s32 d)         /* the one shown, -1 = the song is not in the folder */
{
    s32 e = chart_for(game_charts[s], d);
    return game_charts[s] >> e & 1 ? e : -1;
}
static s32 game_songs(u8 *ctx, s32 vf, s32 d)
{
    s32 s, n = 0;
    game_charts_read(ctx, vf);
    for (s = 0; s < FIRST; s++) { n += game_chart(s, d) >= 0; LOOP_PAD(); }
    return n;
}
