/* Song wheel previews (tools/release/previews.py; the launcher gives each row its clip, sdb.preview), as in the arcade:
 * once a song with a clip has stayed highlighted for SP_SETTLE frames its preview plays once, then the select music
 * (file 44) comes back. Moving off a preview, or a folder closing or a menu opening over the wheel, brings the select
 * music back at once, and it plays on through the scrolling. Coming into the song select (back from a result) the
 * highlighted song's preview starts on the first frame, and the game's own select music start (0x15cb48, after its
 * countdown) gives way to it. The clip plays through file SP_FILE of the game's table, pointed at it for the start
 * (which copies the sectors) and then put back. Picks and exits are the game's: they fade or stop the stream, and
 * the song select's closing frames (scene +0x2c not 3) end a preview here too. */
#define SP_FILE 54                      /* a silent dummy stream nothing loads by number */
#define SP_MUSIC 44
#define SP_SETTLE 30
#define SP_BUSY (~0u - 1)               /* the song select, not browsing */
#ifndef SONG_PREVIEW_TEST
#define SP_TABLE ((u32 *)0x23c2f0)
#define sp_start(file) (((void (*)(u32))0x13de70)(file))
#endif
static struct { u32 row, frames, previewing, heard, arriving, browsed; } sp = { ~0u, 0, 0, 0, 1, 0 };

/* the highlighted row when it has a clip, else ~0u */
static u32 sp_focus(void)
{
    s32 row = song_catalog_row(I32(MS_STATE + 0x24));
    return row >= 0 && (u32)row < FIRST + sdb.n_new && sdb.preview_version == PREVIEW_VERSION && sdb.preview &&
           sdb.preview[row * 2] ? (u32)row : ~0u;
}

static void sp_music(void)
{
    sp_start(SP_MUSIC);
    sp.previewing = 0;
}

static void sp_preview(u32 row)
{
    u32 *entry = SP_TABLE + SP_FILE * 3, native[3] = { entry[0], entry[1], entry[2] }, n = sdb.preview[row * 2 + 1] & 0xffff;
    entry[0] = sdb.preview[row * 2]; entry[1] = n; entry[2] = n * 2048;
    sp_start(SP_FILE);
    entry[0] = native[0]; entry[1] = native[1]; entry[2] = native[2];
    sp.previewing = sp.heard = 1;
    sp.frames = 0;
}

/* replaces the game's select music start at 0x15cb48: a preview already playing keeps the stream */
void song_preview_music(u32 file)
{
    if (file != SP_MUSIC || !sp.previewing) sp_start(file);
}

static void song_preview_update(u8 *scene, u32 modal)
{
    u32 state, row;
    if (!scene || !MS_STATE || I32(scene + 0x2c) != 3) {
        sp.row = ~0u; sp.frames = sp.heard = sp.previewing = sp.browsed = 0; sp.arriving = 1;
        return;
    }
    if (sp.arriving) {
        sp.arriving = 0;
        sp.row = row = sp_focus();
        if (row != ~0u) sp_preview(row);
        return;
    }
    state = (u32)I32(MS_STATE + 0x3c);
    row = modal || ui_active || (state != 1 && state != 3) ? SP_BUSY : sp_focus();
    sp.browsed |= row != SP_BUSY;
    if (!sp.browsed) row = sp.row;                                /* still coming in: the arrival preview plays on */
    if (row != sp.row || row == SP_BUSY) {
        if (sp.previewing) sp_music();
        sp.row = row; sp.frames = sp.heard = 0;
        return;
    }
    sp.frames++;
    if (sp.previewing) {
        if (sp.frames >= sdb.preview[row * 2 + 1] >> 16) sp_music();
    } else if (sp.frames >= SP_SETTLE && row != ~0u && !sp.heard) sp_preview(row);
}
