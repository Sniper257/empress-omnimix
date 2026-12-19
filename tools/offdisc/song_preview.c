/* Song wheel previews (tools/release/previews.py; the launcher gives each row its clip, sdb.preview). EMPRESS has
 * one music stream: moving the cursor stops it; once a row has stayed highlighted for SP_SETTLE frames, a song with
 * a clip plays it (file SP_FILE of the game's table pointed at the clip for the start, which copies the sectors,
 * then put back), anything else brings the select music (file 44) back. Picks and exits are the game's: they fade
 * or stop the stream themselves. */
#define SP_FILE 54                      /* a silent dummy stream nothing loads by number */
#define SP_MUSIC 44
#define SP_SETTLE 30
#ifndef SONG_PREVIEW_TEST
#define SP_TABLE ((u32 *)0x23c2f0)
#define sp_start(file) (((void (*)(u32))0x13de70)(file))
#define sp_stop() (((void (*)(void))0x13dcf0)())
#endif
static struct { u32 row, frames, playing, quiet; } sp = { ~0u, 0, 0, 0 };

static u32 sp_row(u8 *scene, u32 modal)
{
    u32 state = MS_STATE ? (u32)I32(MS_STATE + 0x3c) : ~0u;
    if (!scene || !MS_STATE || I32(scene + 0x2c) != 3 || modal || ui_active || (state != 1 && state != 3)) return ~0u - 1;
    s32 row = song_catalog_row(I32(MS_STATE + 0x24));
    return row >= 0 && (u32)row < FIRST + sdb.n_new && sdb.preview_version == PREVIEW_VERSION && sdb.preview &&
           sdb.preview[row * 2] ? (u32)row : ~0u;
}

static void song_preview_update(u8 *scene, u32 modal)
{
    u32 row = sp_row(scene, modal);
    if (row == ~0u - 1) { sp.row = ~0u; sp.frames = sp.playing = sp.quiet = 0; return; }
    if (row != sp.row) {
        if (sp.playing || sp.quiet) sp_stop();
        sp.quiet = sp.playing || sp.quiet;
        sp.row = row; sp.frames = 0; sp.playing = 0;
        return;
    }
    if (sp.playing || ++sp.frames < SP_SETTLE) return;
    if (row != ~0u) {
        u32 *entry = SP_TABLE + SP_FILE * 3, native[3] = { entry[0], entry[1], entry[2] };
        entry[0] = sdb.preview[row * 2]; entry[1] = sdb.preview[row * 2 + 1]; entry[2] = entry[1] * 2048;
        sp_start(SP_FILE);
        entry[0] = native[0]; entry[1] = native[1]; entry[2] = native[2];
        sp.playing = 1; sp.quiet = 0;
    } else if (sp.quiet) {
        sp_start(SP_MUSIC);
        sp.quiet = 0;
    }
}
