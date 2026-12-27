/* The title screen's demo plays one of EMPRESS's own songs. With none of them in the game its list would be empty, and it
 * would play song -1: the list is then of added songs, picked anew each time and bound like a folder's. */
#define DEMO_SONGS 12

void title_demo(u8 *scene)
{
    s32 *songs = (s32 *)(scene + 0x3c), *count = (s32 *)(scene + 0x1cc), i, n = 0, row;
    u16 keys[DEMO_SONGS];
    ((void (*)(u8 *))0x1a2c10)(scene);
    if (*count || !sdb.n_new || !ensure_saves()) return;
    row = wheel_random(sdb.n_new);
    for (i = 0; i < (s32)sdb.n_new && n < DEMO_SONGS; i++) {        /* it plays the HYPER charts, for SP or DP */
        row = (row + 1) % (s32)sdb.n_new;
        const u16 *chart = sdb.chart_index + (FIRST + row) * 10;
        if (chart[1] != NOSLOT && chart[6] != NOSLOT && !(n && wheel_random(4))) keys[n++] = SONG_KEY + row;
        LOOP_PAD();
    }
    if (!n || !bind_keys(keys, n)) return;
    for (i = 0; i < n; i++) { songs[i] = (signed char)key_alias(keys[i]); LOOP_PAD(); }
    *count = n;
}
