/* Song wheel previews (tools/release/previews.py; the launcher gives each row its clip, sdb.preview), as in the arcade:
 * once a song with a clip has stayed highlighted for SP_SETTLE frames its preview plays once, then the select music
 * comes back. Moving off a preview cuts to silence (file SP_FILE's own, silent, entry) while the cursor steps: the next song's preview takes over when it
 * settles, the select music when it settles on a song without one or moves on SP_DRIFT frames or more after leaving. A folder
 * closing or a menu opening over the wheel brings the select music back at once. Coming into the song select (back from a result) the highlighted
 * song's preview starts on its first frame, through the entry animation (scene +0x2c not yet 3); the game's select
 * music start (0x15cb48, the file of the BGM option) gives way to it while the song select is updating (within
 * SP_LIVE of its last frame) and not on its way out. Once the wheel has been up, SP_VISIT without song select frames
 * starts a new visit (loading stalls while coming in do not); the EE clock wraps every 14.5 s, so now and then a visit
 * is taken for the last one going on and the preview waits for the wheel. The clip plays through file SP_FILE of the game's table, pointed at it for the start (which copies the
 * sectors) and then put back. Picks and exits are the game's: they fade or stop the stream. */
#define SP_FILE 54                      /* a silent dummy stream nothing loads by number */
#define SP_SETTLE 30
#define SP_DRIFT 30
#define SP_CLOCK 294912000u
#define SP_LIVE (SP_CLOCK / 60 * 3)
#define SP_VISIT (SP_CLOCK / 2)
#define SP_BUSY (~0u - 1)               /* the song select, not browsing */
#ifndef SONG_PREVIEW_TEST
#define SP_TABLE ((u32 *)0x23c2f0)
#define sp_start(file) (((void (*)(u32))0x13de70)(file))
static u32 sp_clock(void) { u32 n; __asm__ volatile("mfc0 %0,$9" : "=r"(n)); return n; }
#endif
static struct {
    u32 row, frames, previewing, heard, arriving, browsed, early, left;   /* left: frames since moving off a preview */
    u32 music, seen, live, visited, wheel;  /* visited: the wheel came up this visit; wheel: it is up now */
} sp = { ~0u, 0, 0, 0, 1, 0, 0, 0, 44 };

#if defined(INPUT_LOG) && !defined(SONG_PREVIEW_TEST)
/* debug runtime: the preview's steps since the last RESULT ('SPV1' in the next input log, input_probe.c), each
 * code << 24 | frame, then a << 16 | b */
volatile u32 sp_trace[128];
static u32 sp_traced, sp_frame, sp_last;
static void sp_note(u32 code, u32 a, u32 b)
{
    if (sp_traced >= 63) return;
    sp_trace[2 + sp_traced * 2] = code << 24 | (sp_frame & 0xffffff);
    sp_trace[3 + sp_traced * 2] = a << 16 | (b & 0xffff);
    sp_trace[1] = ++sp_traced;
}
void sp_trace_reset(void) { sp_traced = sp_trace[1] = 0; sp_last = ~0u; }
static u32 sp_focus(void);
/* each frame: the cursor's id, the row it names, the scene state and the preview's flags, when they change */
static __attribute__((noinline)) void sp_watch(u8 *scene)
{
    static u8 none[0x30];
    u32 id = 0xff, at = 0xfff, state = (u32)I32((scene ? scene : none) + 0x2c) & 0xf, key;
    sp_frame++;
    if (MS_STATE) { id = (u32)I32(MS_STATE + 0x24) & 0xff; at = sp_focus() & 0xfff; }
    key = id << 24 | at << 12 | state << 8 | sp.visited << 3 | sp.early << 2 | sp.previewing << 1 | (MS_STATE != 0);
    if (key != sp_last) { sp_last = key; sp_note(7, key >> 16, key); }
}
#else
#define sp_note(code, a, b) ((void)0)
#define sp_watch(scene) ((void)0)
#endif

/* the highlighted row when it has a clip, else ~0u */
static u32 sp_focus(void)
{
    s32 row = song_catalog_row(I32(MS_STATE + 0x24));
    return row >= 0 && (u32)row < FIRST + sdb.n_new && sdb.preview_version == PREVIEW_VERSION && sdb.preview &&
           sdb.preview[row * 2] ? (u32)row : ~0u;
}

static void sp_music(void)
{
    sp_start(sp.music);
    sp_note(2, sp.music, 0);
    sp.previewing = sp.left = 0;
}

static void sp_preview(u32 row)
{
    u32 *entry = SP_TABLE + SP_FILE * 3, native[3] = { entry[0], entry[1], entry[2] }, n = sdb.preview[row * 2 + 1] & 0xffff;
    entry[0] = sdb.preview[row * 2]; entry[1] = n; entry[2] = n * 2048;
    sp_start(SP_FILE);
    sp_note(1, row, MS_STATE ? I32(MS_STATE + 0x24) : 0xffff);
    entry[0] = native[0]; entry[1] = native[1]; entry[2] = native[2];
    sp.row = row;
    sp.previewing = sp.heard = 1;
    sp.frames = sp.left = 0;
}

/* replaces the game's select music start at 0x15cb48 */
void song_preview_music(u32 file)
{
    u32 row;
    sp.music = file;
<<<<<<< HEAD
    sp_note(4, file, sp.live << 3 | sp.visited << 2 | sp.early << 1 | sp.previewing);
    if (sp.live && sp_clock() - sp.seen < SP_LIVE && (!sp.visited || sp.wheel) && MS_STATE &&
        (row = sp.visited ? sp_focus() : sp_arrival_focus()) != ~0u) {
=======
    if (sp.live && !sp.visited && sp.early && sp.previewing) return;   /* coming in, its preview on: whatever stalls */
    if (sp.live && sp_clock() - sp.seen < SP_LIVE && (!sp.visited || sp.wheel) && MS_STATE && (row = sp_focus()) != ~0u) {
>>>>>>> parent of b981cac (Previews: back from a play, the cursor still on the song last browsed plays that song's preview, not the one an imported song's alias was bound to meanwhile)
        if (!sp.previewing || sp.row != row) sp_preview(row);
        sp.early = sp.arriving;
        return;
    }
    sp_start(file);
}

static void song_preview_update(u8 *scene, u32 modal)
{
    u32 now = sp_clock(), state, row;
    sp_watch(scene);
    if (!sp.live || sp.visited && now - sp.seen > SP_VISIT) {
        sp_note(5, 0, 0);
        sp.row = ~0u; sp.frames = sp.heard = sp.previewing = sp.browsed = sp.early = sp.visited = sp.left = 0; sp.arriving = 1;
    }
    sp.seen = now; sp.live = 1;
    sp.wheel = scene && MS_STATE && I32(scene + 0x2c) == 3;
    if (!sp.wheel) {
<<<<<<< HEAD
        if (sp.visited) {                                         /* on the way out: the game's */
            if (sp.previewing || sp.early) sp_note(6, sp.row, 0);
=======
        if (sp.visited || !MS_STATE) {                            /* on the way out: the game's */
>>>>>>> parent of f5b83bb (Previews: on the way back in, a frame without the song select state no longer drops the arrival preview (it started over once the state was there))
            sp.row = ~0u; sp.frames = sp.heard = sp.previewing = sp.early = sp.left = 0;
<<<<<<< HEAD
        } else if (sp.early) sp.frames++;
        else if ((row = sp_arrival_focus()) != ~0u) { sp_preview(row); sp.early = 1; }
=======
        } else if (!MS_STATE) return;                             /* still loading on the way in */
        else if (sp.early) sp.frames++;
        else if ((row = sp_focus()) != ~0u) { sp_preview(row); sp.early = 1; }
>>>>>>> parent of b981cac (Previews: back from a play, the cursor still on the song last browsed plays that song's preview, not the one an imported song's alias was bound to meanwhile)
        return;
    }
    sp.visited = 1;
    if (sp.arriving) {
        row = sp_focus();
        sp_note(8, row, sp.row << 4 | sp.early << 1 | sp.previewing);
        if (!(sp.early && sp.previewing && sp.row == row)) {
            if (row != ~0u) sp_preview(row);
            else sp.row = row;
        }
        sp.arriving = sp.browsed = sp.early = 0;
        return;
    }
    state = (u32)I32(MS_STATE + 0x3c);
    row = modal || ui_active || (state != 1 && state != 3) ? SP_BUSY : sp_focus();
    sp.browsed |= row != SP_BUSY;
    if (!sp.browsed) row = sp.row;                                /* still coming in: the arrival preview plays on */
    if (sp.left) sp.left++;
    if (row != sp.row || row == SP_BUSY) {
        if (sp.previewing && (row == SP_BUSY || sp.left > SP_DRIFT)) sp_music();
        else if (sp.previewing && !sp.left) { sp_start(SP_FILE); sp.left = 1; }
        sp.row = row; sp.frames = sp.heard = 0;
        return;
    }
    sp.frames++;
    if (sp.left) {
        if (sp.frames >= SP_SETTLE) row != ~0u ? sp_preview(row) : sp_music();
    } else if (sp.previewing) {
        if (sp.frames >= sdb.preview[row * 2 + 1] >> 16) sp_music();
    } else if (sp.frames >= SP_SETTLE && row != ~0u && !sp.heard) sp_preview(row);
}
