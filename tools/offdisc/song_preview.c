/* Song wheel previews (tools/release/previews.py; the launcher gives each row its clip, sdb.preview), as in the arcade:
 * once a song with a clip has stayed highlighted for SP_SETTLE frames its preview plays once, then the select music
 * (file 44) comes back; moving off a preview cuts it, while the select music plays on through the scrolling. The clip
 * plays through file SP_FILE of the game's table, pointed at it for the start (which copies the sectors) and then put
 * back. Picks and exits are the game's: they fade or stop the stream themselves. */
#define SP_FILE 54                      /* a silent dummy stream nothing loads by number */
#define SP_MUSIC 44
#define SP_SETTLE 30
#ifndef SONG_PREVIEW_TEST
#define SP_TABLE ((u32 *)0x23c2f0)
#define sp_start(file) (((void (*)(u32))0x13de70)(file))
#define sp_stop() (((void (*)(void))0x13dcf0)())
#endif
enum { SP_MUSIC_ON, SP_PREVIEW, SP_SILENT };
static struct { u32 row, frames, sound, heard; } sp = { ~0u, 0, SP_MUSIC_ON, 0 };

static u32 sp_row(u8 *scene, u32 modal)
{
    u32 state = MS_STATE ? (u32)I32(MS_STATE + 0x3c) : ~0u;
    if (!scene || !MS_STATE || I32(scene + 0x2c) != 3 || modal || ui_active || (state != 1 && state != 3)) return ~0u - 1;
    s32 row = song_catalog_row(I32(MS_STATE + 0x24));
    return row >= 0 && (u32)row < FIRST + sdb.n_new && sdb.preview_version == PREVIEW_VERSION && sdb.preview &&
           sdb.preview[row * 2] ? (u32)row : ~0u;
}

static void sp_music(void)
{
    sp_start(SP_MUSIC);
    sp.sound = SP_MUSIC_ON;
}

static void song_preview_update(u8 *scene, u32 modal)
{
    u32 row = sp_row(scene, modal);
    if (row == ~0u - 1) { sp.row = ~0u; sp.frames = sp.heard = 0; sp.sound = SP_MUSIC_ON; return; }
    if (row != sp.row) {
        if (sp.sound == SP_PREVIEW) { sp_stop(); sp.sound = SP_SILENT; }
        sp.row = row; sp.frames = sp.heard = 0;
        return;
    }
    sp.frames++;
    if (sp.sound == SP_PREVIEW) {
        if (sp.frames >= sdb.preview[row * 2 + 1] >> 16) sp_music();
    } else if (sp.frames >= SP_SETTLE && row != ~0u && !sp.heard) {
        u32 *entry = SP_TABLE + SP_FILE * 3, native[3] = { entry[0], entry[1], entry[2] }, n = sdb.preview[row * 2 + 1] & 0xffff;
        entry[0] = sdb.preview[row * 2]; entry[1] = n; entry[2] = n * 2048;
        sp_start(SP_FILE);
        entry[0] = native[0]; entry[1] = native[1]; entry[2] = native[2];
        sp.sound = SP_PREVIEW; sp.heard = 1; sp.frames = 0;
    } else if (sp.frames >= SP_SETTLE && sp.sound == SP_SILENT) sp_music();
}
