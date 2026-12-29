/* The selected difficulty beside the row's in the song select scene (song_mixed.c). */
#ifndef SONG_MIXED_TEST
#define mixed_native_step ((s32 (*)(u8 *, s32))0x194d30)            /* the next difficulty into scene +0x54 */
#define mixed_unlocked ((s32 (*)(s32, s32))0x174660)
#endif

static s32 mixed_on(void)                   /* the scene picks among N/H/A(/X): MS_STATE +0x38, 0x25d550 */
{
    return sdb.all_charts && MS_STATE && (u32)(I32(MS_STATE + 0x38) - 1) < 2;
}

static void mixed_set(u8 *scene, s32 d)
{
    if (I32(scene + 0x54) != mixed_index(d)) I32(scene + 0x54) = mixed_index(d);
    mixed.row = d;
}
static s32 mixed_now(u8 *scene) { return MIXED_DIFFS[I32(scene + 0x54) & 3]; }
static s32 mixed_window(u8 *scene)
{
    return window.active && window.ctx == (u8 *)(unsigned long)(u32)I32(scene + 0xd4) && window.mixed;
}

/* before the song select's update: the game's difficulty is the row's in a list, the selected one in the folder menu */
void mixed_update(u8 *scene)
{
    s32 state, at, d;
    if (party_on()) { party_select_step(scene); return; }
    if (!mixed_on()) return;
    state = I32(MS_STATE + 0x3c); at = I32(MS_STATE + 8); d = mixed_now(scene);
    if (state == 1) {
        if (d != mixed.row) mixed.pick = d;
        mixed_set(scene, mixed.pick);
    } else if (state == 3) {
        if (!mixed_window(scene)) { mixed.row = d; return; }
        mixed.pick = window.diff;
        if ((u32)at < (u32)window.view) mixed_set(scene, window.initial && at < window.header ? window.diff : window.diffs[at]);
    }
}

/* the difficulty button (song: the row's, 99 and up on the special rows): from the chart shown to the song's next one,
 * which is then selected; a song with one chart keeps both. The game goes on to its sound and animation either way. */
s32 mixed_step(u8 *scene, s32 song)
{
    s32 i, n, e, at, key, d;
    if (!mixed_on()) return mixed_native_step(scene, song);
    n = I32(MS_STATE + 4); song &= 255;
    for (at = window.initial ? window.header : 0; mixed_window(scene) && at < window.view; at++) {
        if (window.songs[at] != song || song == 124 || song == 125 || (key = alias_key((s8)song)) < 0) { LOOP_PAD(); continue; }
        d = mixed_index(window.diffs[at]);
        u32 charts = window_charts(key);
        for (i = 1; i < n && i < 4; i++) {
            e = MIXED_DIFFS[(d + i) % n];
            if (charts >> e & 1 && (I32(MS_STATE + 0x38) != 1 || key >= SONG_KEY || mixed_unlocked(song, e))) {
                mixed.pick = window.diff = e;
                mixed_set(scene, e);
                break;
            }
            LOOP_PAD();
        }
        return 1;
    }
    if (I32(MS_STATE + 0x3c) != 3 || mixed_window(scene)) mixed_set(scene, mixed.pick);
    n = mixed_native_step(scene, (s8)song);
    if (skin.sirius_ps2 && mixed_now(scene) == 4 && mixed_window(scene) && !fold_total(window.ctx, window.id, 4))
        n = mixed_native_step(scene, (s8)song);             /* none in this folder: no page of it */
    mixed.pick = mixed.row = mixed_now(scene);
    if (mixed_window(scene)) window.diff = mixed.pick;
    return n;
}

/* a play starts: coming back, the song select is given its difficulty */
static void mixed_played(s32 song, s32 diff)
{
    if ((u32)diff < 5 && diff != 3 && !(song == 0x1c && play_preview_record)) mixed.row = diff;
}
