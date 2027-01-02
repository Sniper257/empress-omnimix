/* CUSTOMIZE in OMNIMIX: beside EMPRESS's own choices the imported lane covers, explosions, notes, judgements and keybeams, hundreds of them.
 * Their small pictures are pages of twenty (release/choice_art.py), containers that are read while the screen is open, by the game's own
 * loader and one at a time, and kept in the order of their last use; what is not there yet is left out. What is chosen is what CUSTOMIZE
 * PLAY SCENE and launcher.cfg have: struct pv_skins, struct cs_preferences. Included by songdb.c. */
enum { CL_FRAME, CL_COVER, CL_TURN, CL_BURST, CL_MUSIC, CL_NOTES, CL_JUDGE, CL_BEAMS, CL_ROWS };
enum { CL_ICONS = 20, CL_HELD = 12, CL_OWN_COVERS = 36, CL_OWN_BURSTS = 9, CL_LENGTHS = 3 };
enum { CL_OPENS = 0x1d, CL_TO_FIRST = 0x1b, CL_TO_SECOND, CL_CLOSES = 0x1f, CL_ALONE = 0x21, CL_PAGE, CL_COVER_DOWN = 0x15, CL_COVER_UP };   /* the list's animations in 453: with a page before or after it is the first or the second of two */
enum { CL_NAME, CL_LABEL = CL_NAME + 3, CL_LENGTH = CL_LABEL + 3, CL_LENGTH_LABEL };                                            /* the sprites of the rows' container, its animations are the help */
enum { CL_MOVE = 0x10010, CL_OK, CL_BACK = 0x1000f };
#define CL_ENTRY(n) ((u32 *)(unsigned long)(0x34aa80 + (n) * 0x228))
#define CL_ENTRIES (*(volatile u32 *)0x2ad030)
#define CL_IDLE() ((s32 (*)(void))0x14cf70)()
#define CL_PAGE_ID(row, page) ((row) * CHOICE_STEP + (page) + 1)
static struct {
    u8 *scene;
    u32 open, tick, font, rows;                     /* rows: the container of the rows' names */
    s32 count[CL_ROWS], was[CL_ROWS];               /* choices, RANDOM with them; what was chosen as the screen began */
    s32 length, length_was;
    s32 base[2], slot, top;                         /* the first choice of both pages that the list can show, the one it shows; the first line of the keybeams */
    u32 chance;                                     /* of an explosion for show */
    struct { u32 fid, entry, used; } held[CL_HELD];
    u32 want, urgent;                               /* the container that is asked for most */
    volatile u32 loading;                           /* 1 asked for, 2 read, 3 refused */
    u32 victim, staged[0x228 / 4];
} cl;

static int asset_preview_decode(u32 *q, u32 *staged);
void asset_release(void *base);
static u32 cl_packs(u32 kind) { const struct custom_art_catalog *c = skin.custom_art; return c && c->version == CUSTOM_ART_VERSION ? c->count[kind] : 0; }
static const struct custom_art_pack *cl_pack(u32 kind, u32 n)
{
    const struct custom_art_catalog *c = skin.custom_art;
    u32 k;
    if (n >= cl_packs(kind)) return 0;
    for (k = 0; k < kind; k++) { n += c->count[k]; LOOP_PAD(); }
    return c->packs + n;
}
static u32 cl_fid(u32 kind, u32 id) { const struct custom_art_pack *p = cs_pack(kind, id); return p ? p->fid : 0; }

/* ---- the containers */
/* on the loader's thread, for asset_queue: whether the request was ours */
int cl_worker(u32 *q)
{
    if (q[0] != 0x1359d0 || q[1] != (u32)(unsigned long)cl.staged || cl.loading != 1) return 0;
    { u32 read = asset_preview_decode(q, cl.staged) ? 2 : 3; __asm__ volatile("" ::: "memory"); cl.loading = read; }
    return 1;
}
/* whether it is there; if not, it is asked for: the lowest `urgent` first */
static u32 cl_there(u32 fid, u32 urgent)
{
    if (!fid) return 0;
    for (u32 i = 0; i < CL_HELD; i++) {
        if (cl.held[i].fid == fid) { cl.held[i].used = cl.tick; return CL_ENTRY(cl.held[i].entry)[0] != 0; }
        LOOP_PAD();
    }
    if (urgent < cl.urgent) { cl.urgent = urgent; cl.want = fid; }
    return 0;
}
/* between two frames */
static void cl_load(void)
{
    u32 i, *entry;
    if (cl.loading > 1 && CL_IDLE()) {
        entry = CL_ENTRY(cl.held[cl.victim].entry);
        if (cl.loading == 2) {
            if (entry[0]) asset_release((void *)(unsigned long)entry[0]);
            mm_copy(entry, cl.staged, sizeof cl.staged);
        }                                           /* one that cannot be read stays empty under its number, and is not asked for again */
        cl.staged[0] = 0;
        cl.loading = 0;
    }
    if (!cl.font && CL_IDLE()) for (i = 0; i < CL_ENTRIES; i++) { if (CL_ENTRY(i)[0x84] == 452 && CL_ENTRY(i)[0]) cl.font = 1; LOOP_PAD(); }
    if (cl.want && cl.open == 1 && !cl.loading && CL_IDLE()) {
        for (cl.victim = 0, i = 1; i < CL_HELD; i++) { if (cl.held[i].used < cl.held[cl.victim].used) cl.victim = i; LOOP_PAD(); }
        if (cl.held[cl.victim].used < cl.tick) {
            if (!cl.held[cl.victim].entry) {
                cl.held[cl.victim].entry = CL_ENTRIES;
                for (i = 0; i < 0x228 / 4; i++) { CL_ENTRY(CL_ENTRIES)[i] = 0; LOOP_PAD(); }
                CL_ENTRIES++;
            }
            entry = CL_ENTRY(cl.held[cl.victim].entry);
            if (entry[0]) { asset_release((void *)(unsigned long)entry[0]); entry[0] = 0; }
            entry[0x84] = 0xffff;
            cl.held[cl.victim].fid = cl.want; cl.held[cl.victim].used = cl.tick;
            for (i = 0; i < 0x228 / 4; i++) { cl.staged[i] = 0; LOOP_PAD(); }
            cl.staged[0x84] = cl.want;
            cl.loading = 1;
            ((void (*)(u32, u32, u32, u32))0x14d1c0)(cl.want, 0, 0x1359d0, (u32)(unsigned long)cl.staged);
        }
    }
    cl.want = 0; cl.urgent = ~0u;
    cl.tick++;
}

/* ---- what there is to choose from */
static s32 cl_random(s32 row) { return cl.count[row] - 1 - (row == CL_BURST); }         /* after it the explosions have PER HIT */
static const struct custom_art_pack *cl_chosen_pack(s32 row, s32 n)
{
    return row == CL_COVER ? pc_pack(n < CL_OWN_COVERS ? 0 : n + 1) : row == CL_BURST ? (n < CL_OWN_BURSTS || n >= cl_random(row) ? 0 : cl_pack(1, n - CL_OWN_BURSTS)) :
           row == CL_BEAMS ? pb_pack(n) : 0;
}
static const char *cl_name(s32 row, s32 n)
{
    const struct custom_art_pack *p = cl_chosen_pack(row, n);
    return p ? p->name : row == CL_COVER && n < CL_OWN_COVERS ? "EMPRESS" : row == CL_BURST && n < CL_OWN_BURSTS ? cs_bomb_name(n) : row == CL_NOTES && n < cl_random(row) ? skin.set->n[n].name : row == CL_JUDGE && n < cl_random(row) ? skin.set->j[n].name : row == CL_BEAMS && !n ? "EMPRESS" : "";
}
/* struct pv_skins numbers the covers with EMPRESS's RANDOM between hers and the others */
static s32 cl_cover_of(s32 v) { return v == (s32)PC_RANDOM ? cl_random(CL_COVER) : v > (s32)PC_RANDOM ? v - 1 : v; }
static s32 cl_cover_to(s32 n) { return n == cl_random(CL_COVER) ? (s32)PC_RANDOM : n >= CL_OWN_COVERS ? n + 1 : n; }
static s32 cl_burst_of(s32 v)
{
    if (v < CL_OWN_BURSTS) return v;
    if (v > 10) for (u32 i = 0; i < cl_packs(1); i++) { if (cl_pack(1, i)->id == (u32)v - CUSTOM_BOMB_BASE) return CL_OWN_BURSTS + i; LOOP_PAD(); }
    return cl_random(CL_BURST) + (v == 10);
}
static s32 cl_burst_to(s32 n) { const struct custom_art_pack *p = cl_chosen_pack(CL_BURST, n); return p ? (s32)(CUSTOM_BOMB_BASE + p->id) : n < CL_OWN_BURSTS ? n : 9 + n - cl_random(CL_BURST); }

static void cl_begin(u8 *scene)
{
    s32 *chosen = ch_state(scene) + 13;
    struct pv_skins now;
    s32 row;
    for (row = 0; row < CL_ROWS; row++) { cl.count[row] = ((const s32 *)0x268bb0)[row]; LOOP_PAD(); }
    cl.count[CL_COVER] = CL_OWN_COVERS + 1 + cl_packs(2); cl.count[CL_BURST] = CL_OWN_BURSTS + 2 + cl_packs(1);
    cl.count[CL_NOTES] = 1 + (skin.set ? skin.set->notes : 1); cl.count[CL_JUDGE] = 1 + (skin.set ? skin.set->judges : 1); cl.count[CL_BEAMS] = 1 + pb_count();
    for (row = 0; row < CL_ROWS; row++) { ((s32 *)0x268bb0)[row] = cl.count[row]; LOOP_PAD(); }         /* the game asks it, too */
    skins_now(&now, &customize);
    chosen[CL_FRAME] = customize.frame >= 0 ? customize.frame : (s32)cs_native_asset(0);
    chosen[CL_COVER] = cl_cover_of(now.cover);
    chosen[CL_TURN] = customize.art[0][0] >= 0 ? customize.art[0][0] : (s32)cs_native_asset(2);
    chosen[CL_BURST] = cl_burst_of(customize.art[0][1] >= 0 ? customize.art[0][1] : (s32)cs_native_asset(3));
    chosen[CL_NOTES] = now.note; chosen[CL_JUDGE] = now.judge; chosen[CL_BEAMS] = now.beam;
    cl.length = cl.length_was = cs_beam_length(0);
    for (row = 0; row < CL_ROWS; row++) { cl.was[row] = chosen[row]; LOOP_PAD(); }
    for (row = 0; row < CL_HELD; row++) { cl.held[row].fid = cl.held[row].entry = cl.held[row].used = 0; LOOP_PAD(); }
    cl.scene = scene; cl.open = 1; cl.tick = 1; cl.font = cl.slot = cl.top = cl.want = cl.loading = 0; cl.urgent = ~0u;
    cl.rows = cl_fid(CHOICE_PAGE_KIND, CHOICE_LOOKS + skin.menu_look);
    if (cl.rows) ((void (*)(u32))0x136190)(cl.rows);
    ((void (*)(u32))0x136190)(452);                 /* the font of the names */
}
/* what has changed, for both players; the rest stays what it was for each */
static void cl_end(u8 *scene)
{
    const s32 *chosen = ch_state(scene) + 13;
    struct pv_skins now;
    s32 row, n, changed = cl.length != cl.length_was, native = 0;
    cl.open = 0;
    skins_now(&now, &customize);
    for (row = 0; row < CL_ROWS; row++) {
        LOOP_PAD();
        if ((n = chosen[row]) == cl.was[row]) continue;
        changed = 1;
        if (row == CL_FRAME) customize.frame = n;
        else if (row == CL_COVER) { now.cover = n = cl_cover_to(n); if (n <= (s32)PC_RANDOM) customize.art[0][2] = customize.art[1][2] = n; }
        else if (row == CL_TURN) customize.art[0][0] = customize.art[1][0] = n;
        else if (row == CL_BURST) customize.art[0][1] = customize.art[1][1] = n = cl_burst_to(n);
        else if (row == CL_NOTES) now.note = n;
        else if (row == CL_JUDGE) now.judge = n;
        else if (row == CL_BEAMS) now.beam = n;
        if (row > CL_MUSIC || (row == CL_COVER && n > (s32)PC_RANDOM) || (row == CL_BURST && n > 10)) continue;
        ((void (*)(u8 *, s32, s32))0x196d00)(((u8 *(*)(void))0x1686c0)(), row, n);           /* in the profile as well, for her own */
        native = 1;
    }
    if (native) ((void (*)(u8 *, s32))0x1959f0)(((u8 *(*)(void))0x1686f0)(), 1);
    if (!changed) return;
    cs_beam_choose(0, cl.length); cs_beam_choose(1, cl.length);
    skins_use(&now);
    menu.draft = menu_control.options; menu_customize = customize; menu.skins = 1;
    if (!menu_save()) menu.skins = 0;
}

/* ---- its pictures */
static u32 cl_icon_page(s32 row) { return row == CL_COVER ? 0 : row == CL_BURST ? 1 : row - CL_NOTES + 2; }
static s32 cl_picture(s32 row, s32 n, u32 urgent)
{
    u32 fid;
    if (n < 0 || n >= cl.count[row]) return -1;
    if (row < CL_NOTES && (row != CL_COVER && row != CL_BURST)) return ((s32 (*)(u8 *, s32, s32))0x15baa0)(cl.scene, row, n);
    if (n >= cl_random(row)) return *(s32 *)(unsigned long)(n == cl_random(row) ? CH_RANDOM_ICON : 0x2650d0 + 10 * 4);
    if (n < (row == CL_COVER ? CL_OWN_COVERS : row == CL_BURST ? CL_OWN_BURSTS : 0)) return ((s32 (*)(u8 *, s32, s32))0x15baa0)(cl.scene, row, n);
    fid = cl_fid(CHOICE_PAGE_KIND, CL_PAGE_ID(cl_icon_page(row), n / CL_ICONS));
    return cl_there(fid, urgent) ? (s32)(fid << 16 | n % CL_ICONS) : -1;
}
static s32 cl_row_art(u32 n) { return cl.rows ? (s32)(cl.rows << 16 | n) : -1; }

/* for custom_choices.c: the icon of a choice, a row among the others, the name under an icon */
static s32 cl_icon(s32 row, s32 n) { return cl_picture(row, n, 1); }
static s32 cl_row(s32 row, s32 part)
{
    const s32 *state = ch_state(cl.scene);
    if (part == CH_ICON) return cl_picture(row, state[0] == 2 && state[12] == row && state[30] < cl.count[row] && row != CL_BEAMS ? state[30] : state[13 + row], 1);
    return part == CH_NAME ? cl_row_art(CL_NAME + row - CL_NOTES) : -1;
}
static s32 cl_label(s32 row, s32 n)
{
    static const u16 own[] = { 623, 618, 620, 619 };
    if (row == CL_BEAMS || n >= cl.count[row]) return -1;
    if (row < CL_NOTES && n == cl_random(row) + (row == CL_BURST)) return CH_SCREEN | (row == CL_BURST ? 621 : 622);
    if (n == cl_random(row)) return CH_RANDOM_NAME;
    return row < CL_NOTES ? CH_SCREEN | own[row] : cl_row_art(CL_LABEL + row - CL_NOTES);
}
enum { CL_NONE = 9999 };                                /* the keybeams' page draws its own */
/* a cell of the list (its callbacks 152 to 311, twenty for each of two pages) -> the choice in it */
static s32 cl_cell(s32 cell) { return ch_state(cl.scene)[12] == CL_BEAMS ? CL_NONE : cl.base[cell / CL_ICONS] + cell % CL_ICONS; }

/* ---- the lanes at the side */
enum { CL_LANES = 56, CL_HIT = 319, CL_LAYER = 10 };
static const u8 cl_lane[8] = { 57, 88, 106, 120, 138, 152, 170, 184 };
static void cl_clip(u32 handle, s32 tick, s32 x, s32 y, s32 wide, s32 high)
{
    static const short room[4] = { CL_LANES, 0, 144, CL_HIT + 2 };
    ((void (*)(u32, s32, s32, s32, s32, s32, s32, s32, s32, s32, s32, s32, const short *, s32, s32))0x12fae0)(handle, tick, x, y, wide, high, 0, 0, 100, 90, 0, 2, room, CL_LAYER, 0);
}
/* the cover of the lanes, for the scene's callback 30 */
static s32 cl_cover(void)
{
    static u32 last;
    const s32 *state = ch_state(cl.scene);
    s32 n = state[0] == 2 && state[12] == CL_COVER ? state[30] : state[13 + CL_COVER];
    const struct custom_art_pack *p = cl_chosen_pack(CL_COVER, n);
    u32 fid = p ? cl_fid(3, p->id) : 0;
    if (!p) return *(const s32 *)(unsigned long)(0x264f00 + 4 * (n < CL_OWN_COVERS ? n : 0));
    if (cl_there(fid, 0)) return last = fid << 16;
    return last && cl_there(last >> 16, ~0u) ? (s32)last : *(const s32 *)0x264f00;
}
static void cl_notes(s32 n)
{
    enum { TOP = 141, HIGH = 180, SPEED = 2 };
    static const u8 from[8] = { 120, 0, 72, 24, 96, 48, 168, 144 };
    static const short room[4] = { CL_LANES + 1, TOP, 144, HIGH };
    u32 fid, i;
    if (n >= cl_random(CL_NOTES)) n = 0;
    fid = cl_fid(CHOICE_VIEW_KIND, n + 1);
    if (!cl_there(fid, 0)) return;
    for (i = 0; i < 8; i++) { E8_DRAW(fid << 16 | (i ? ~i & 1 : 2), cl_lane[i], TOP + (from[i] + cl.tick * SPEED) % HIGH, 100, n ? skin.field[0].zoom_skin : skin.field[0].zoom, 0, 0, 100, 0, 2, (u32)room, CL_LAYER + 1); LOOP_PAD(); }
}
/* P-GREAT as it flashes, then GREAT, with a combo of one to four digits */
static void cl_judge(s32 n)
{
    static const short screen[4] = { 0, 0, 640, 480 };
    static const u16 combo[4] = { 7, 58, 371, 1234 };
    const judge_choice_t *choice;
    u32 phase = cl.tick / 90 % 8, colour = phase < 4 ? cl.tick / 4 % 3 : 3, fid, digits = phase % 4 + 1, value = combo[phase % 4], i;
    s32 x = CL_LANES + 72 - 97, high = customize.value[0][3], y = 218 - 10 * (high < 0 ? cs_native_judge() : high);
    if (!skin.set) return;
    if (n >= cl_random(CL_JUDGE)) n = 0;
    choice = &skin.set->j[n]; fid = cl_fid(CHOICE_VIEW_KIND, CHOICE_STEP + n + 1);
    if (!cl_there(fid, 0)) return;
    E8_DRAW(fid << 16 | colour, x + choice->place[digits - 1], y, 100, 100, 0, 0, 100, 0, 2, (u32)screen, CL_LAYER);
    for (i = digits; i--; value /= 10) { E8_DRAW(fid << 16 | (4 + 4 * (value % 10) + colour), x + choice->place[8 + digits - 1] + (s32)i * (choice->step ? (s32)(choice->step >> 8 * (digits - 1) & 255) : 16), y, 100, 100, 0, 0, 100, 0, 2, (u32)screen, CL_LAYER); LOOP_PAD(); }
}
static void cl_burst(s32 n)
{
    enum { EVERY = 60, KEY = 4 };
    const struct custom_art_pack *p = cl_chosen_pack(CL_BURST, n);
    if (!p || !cl_there(p->fid, 0)) return;
    if (cl.tick % EVERY < p->frames) cl_clip(p->fid << 16, cl.tick % EVERY, cl_lane[KEY] + 8, CL_HIT, 75, 100);
}
/* a hand that plays: each lane is held for a while */
static void cl_beams(s32 n)
{
    enum { EVERY = 64, HELD = 26, UP = 3, GONE = 20 };
    static const u8 own[3] = { 0x19, 0x1a, 0x18 }, narrow[3] = { 61, 65, 59 }, from[8] = { 0, 0, 32, 16, 48, 0, 32, 16 };
    const struct custom_art_pack *p = pb_pack(n >= cl_random(CL_BEAMS) ? 0 : n);
    s32 percent = cs_beam_percent(ch_state(cl.scene)[0] == 2 && ch_state(cl.scene)[12] == CL_BEAMS && ch_state(cl.scene)[30] >= cl.count[CL_BEAMS] ? CL_LENGTHS - 1 - (ch_state(cl.scene)[30] - cl.count[CL_BEAMS]) : cl.length);
    if (p && !cl_there(p->fid, 0)) return;
    for (u32 i = 0; i < 8; i++) {
        u32 kind = !i ? 0 : 2 - (i & 1), at = (cl.tick + from[i]) % EVERY, tick = at < UP ? at : at < HELD ? UP : at - HELD + UP;
        LOOP_PAD();
        if (tick >= GONE) continue;
        cl_clip(p ? p->fid << 16 | kind : 109u << 16 | own[kind], tick, cl_lane[i], CL_HIT + 2 - 256 * percent / 100, p ? narrow[kind] : 100, percent);
    }
}
/* after the game's own picture of the play screen */
static void cl_view(void)
{
    s32 *state = ch_state(cl.scene), row = state[12], n = state[0] == 2 ? state[30] : state[13 + row], burst = row == CL_BURST ? n : state[13 + CL_BURST];
    if (row == CL_NOTES) cl_notes(n);
    else if (row == CL_JUDGE) cl_judge(n);
    else if (row == CL_BEAMS) cl_beams(n < cl.count[row] ? n : state[13 + row]);
    else if (row == CL_BURST) cl_burst(n);
    if (cl_chosen_pack(CL_BURST, burst) || row >= CL_NOTES) state[32] = -1;            /* not the game's own explosion */
    else state[33] = *(const s32 *)(unsigned long)(0x2650a0 + 4 * (burst < CL_OWN_BURSTS ? burst : burst - cl_random(CL_BURST) + CL_OWN_BURSTS));
}

/* ---- a list */
#define cl_sprite(n) ((u32 *)(unsigned long)ch_state(cl.scene)[n])
enum { CL_WIDE_LIGHT = 92, CL_TALL_LIGHT = 180 };      /* round one of the lengths, % */
enum { CL_HELP = 3, CL_LIST = 8, CL_LANE_COVER = 10, CL_LIGHT };
#define cl_done(sprite) ((s32 (*)(u32 *))0x130dd0)(sprite)
#define cl_sound(n) ((void (*)(u32))0x140260)(n)
static s32 cl_help(s32 row, s32 choose) { return row < CL_NOTES ? ((const s32 *)0x2651d0)[2 * row + choose] : cl_row_art(2 * (row - CL_NOTES) + choose); }
static void cl_say(s32 row, s32 choose) { s32 text = cl_help(row, choose); if (text != -1) spr_set(cl_sprite(CL_HELP), text, 0x10); }
static void cl_light(s32 x, s32 y)
{
    s32 *state = ch_state(cl.scene);
    if (state[25] == x && state[27] == y) return;
    state[26] = state[25]; state[28] = state[27]; state[25] = x; state[27] = y; state[29] = 0;
}
static void cl_light_tall(s32 x, s32 y)
{
    enum { LIGHT = 0x24, TURN = 60 };
    static const short screen[4] = { 0, 0, 640, 480 };
    ((void (*)(u32, s32, s32, s32, s32, s32, s32, s32, s32, s32, s32, s32, const short *, s32, s32))0x12fae0)(CH_SCREEN | LIGHT, cl.tick % TURN, x, y, CL_WIDE_LIGHT, CL_TALL_LIGHT, 0, 0, 100, 100, 0, 2, screen, 5, 0);
}
/* as the game does it: a quarter of a sine in ten frames */
static void cl_light_moves(s32 tall)
{
    s32 *state = ch_state(cl.scene), t = state[29] < 10 ? state[29]++ : 10, way = 200 * t - 10 * t * t;          /* of 1000 */
    short x = state[26] + (state[25] - state[26]) * way / 1000, y = state[28] + (state[27] - state[28]) * way / 1000;
    ((short *)cl_sprite(CL_LIGHT))[4] = x; ((short *)cl_sprite(CL_LIGHT))[5] = y;
    if (!tall) { ((void (*)(u32 *, u32))0x130a70)(cl_sprite(CL_LIGHT), 5); return; }
    cl_light_tall(x, y);
}
static s32 cl_pressed(void)
{
    return ((s32 (*)(void))0x130550)() ? -1 : ((s32 (*)(void))0x1304d0)() ? 1 : 0;
}
/* a pad's left and right: a page */
static s32 cl_leaf(void)
{
    static u32 held;
    u32 now = 0, press;
    for (u32 s = 0; s < 2; s++) { if (MENU_PAD(s)) now |= menu_raw(s); LOOP_PAD(); }
    press = now & ~held; held = now;
    return press & 0x8000 ? -CL_ICONS : press & 0x2000 ? CL_ICONS : 0;
}
static void cl_text(const char *text, s32 x, s32 y, u32 step) { if (cl.font) fs_text_sized(text, 0, x, y, 100, step, 0, 2, 0, 7); }
/* above the list: what the cursor is on and where that is */
static void cl_title(s32 row, s32 n, s32 x, s32 y)
{
    char text[40];
    unsigned at = 0;
    const char *name = cl_name(row, n);
    text[0] = 0;
    mm_number(text, 39, &at, n + 1); mm_append(text, 39, &at, "/", 1); mm_number(text, 39, &at, cl.count[row]);
    cl_text(text, 632 - 8 * (s32)at, y, 8);
    for (at = 0; name[at] && at < 39; at++) { text[at] = name[at] >= 'a' && name[at] <= 'z' ? name[at] - 32 : name[at]; LOOP_PAD(); }
    text[at] = 0;
    cl_text(text, x, y, at > 24 ? 9 : 10);
}
static void cl_leave(void)
{
    s32 *state = ch_state(cl.scene);
    spr_set(cl_sprite(CL_LIST), CH_SCREEN | (CL_CLOSES + (cl.slot && state[12] != CL_BEAMS)), 0x10);
    if (state[12] == CL_COVER) spr_set(cl_sprite(CL_LANE_COVER), CH_SCREEN | CL_COVER_UP, 0x10);
    cl_say(state[12], 0);
    state[0] = 1;
}
/* in place of 0x15bff0 */
static void cl_list(void)
{
    s32 *state = ch_state(cl.scene), row = state[12], count = cl.count[row], now = cl_sprite(CL_LIST)[0] & 0xffff, step, n;
    ch_view(cl.scene);
    if (cl_done(cl_sprite(CL_LIST))) spr_set(cl_sprite(CL_LIST), CH_SCREEN | (count <= CL_ICONS ? CL_ALONE : CL_PAGE + cl.slot), 1);
    cl_title(row, state[30], 284, 90);
    if (now == CL_OPENS || now == CL_TO_FIRST || now == CL_TO_SECOND) return;
    cl_light_moves(0);
    for (n = state[30] / CL_ICONS, step = -1; step < 2; step += 2) { cl_picture(row, (n + step) * CL_ICONS, 3); LOOP_PAD(); }          /* the pages before and after it */
    if ((step = cl_pressed()) || (step = cl_leaf())) {
        n = state[30] + step;
        if (step * step > 1) n = n < 0 ? 0 : n >= count ? count - 1 : n;
        else n = (n + count) % count;
        if (n == state[30]) return;
        if (n / CL_ICONS != state[30] / CL_ICONS) {
            cl.slot = n > state[30];
            cl.base[!cl.slot] = state[30] / CL_ICONS * CL_ICONS; cl.base[cl.slot] = n / CL_ICONS * CL_ICONS;
            spr_set(cl_sprite(CL_LIST), CH_SCREEN | (cl.slot ? CL_TO_SECOND : CL_TO_FIRST), 0x10);
        }
        state[30] = n;
        cl_light(216 + 102 * (n % 4), 133 + 45 * (n % CL_ICONS / 4));
        cl_sound(CL_MOVE);
    } else if (((s32 (*)(void))0x130490)()) { cl_sound(CL_OK); state[13 + row] = state[30]; cl_leave(); }
    else if (((s32 (*)(void))0x130450)()) { cl_sound(CL_BACK); cl_leave(); }
}

/* ---- the keybeams with their length below them, one cursor for both; OK takes one of a part and stays */
enum { CL_LINES = 3, CL_LENGTH_TOP = 292 };
enum { CL_MARK = 54 };                                  /* the game's own sprite beside what is chosen */
static void cl_mark(s32 x, s32 y, s32 high)
{
    static const short screen[4] = { 0, 0, 640, 480 };
    E8_DRAW(CH_SCREEN | CL_MARK, x, y, 100, high, 0, 0, 100, 0, 2, (u32)screen, 7);
}
static void cl_beam_page(void)
{
    static const short screen[4] = { 0, 0, 640, 480 };
    s32 *state = ch_state(cl.scene), count = cl.count[CL_BEAMS], now = cl_sprite(CL_LIST)[0] & 0xffff, n, k, on = state[30], beam, step;
    u32 lengths = cl_fid(CHOICE_PAGE_KIND, CHOICE_LENGTHS);
    ch_view(cl.scene);
    if (cl_done(cl_sprite(CL_LIST))) spr_set(cl_sprite(CL_LIST), CH_SCREEN | CL_ALONE, 1);
    beam = on < count ? on : state[13 + CL_BEAMS];
    cl_title(CL_BEAMS, beam, 284, 90);
    if (now == CL_OPENS) return;
    if (on < count) { if (on / 4 < cl.top) cl.top = on / 4; if (on / 4 >= cl.top + CL_LINES) cl.top = on / 4 - CL_LINES + 1; }
    for (n = 4 * cl.top; n < count && n < 4 * (cl.top + CL_LINES); n++) {
        s32 x = 230 + 102 * (n % 4), y = 140 + 45 * (n / 4 - cl.top), icon = cl_picture(CL_BEAMS, n, 1);
        if (icon != -1) E8_DRAW(icon, x, y, 100, 100, 0, 0, 100, 0, 2, (u32)screen, 7);
        E8_DRAW(n == cl_random(CL_BEAMS) ? CH_RANDOM_NAME : cl_row_art(CL_LABEL + CL_BEAMS - CL_NOTES), x + 2, y + 33, 100, 100, 0, 0, 100, 0, 2, (u32)screen, 7);
        if (n == state[13 + CL_BEAMS]) cl_mark(x - 10, y - 3, 100);
        LOOP_PAD();
    }
    E8_DRAW(cl_row_art(CL_LENGTH), 226, 275, 100, 100, 0, 0, 100, 0, 2, (u32)screen, 7);
    for (s32 place = 0; place < CL_LENGTHS; place++) {
        s32 x = 230 + 136 * place;
        k = CL_LENGTHS - 1 - place;                     /* the shortest first */
        if (cl_there(lengths, 1)) E8_DRAW(lengths << 16 | ((beam == cl_random(CL_BEAMS) ? 0 : beam) * CL_LENGTHS + k), x, CL_LENGTH_TOP, 100, 100, 0, 0, 100, 0, 2, (u32)screen, 7);
        E8_DRAW(cl_row_art(CL_LENGTH_LABEL + k), x, CL_LENGTH_TOP + 60, 100, 100, 0, 0, 100, 0, 2, (u32)screen, 7);
        if (k == cl.length) cl_mark(x - 10, CL_LENGTH_TOP - 3, 130);
        LOOP_PAD();
    }
    cl_light_moves(on >= count);
    if ((step = cl_pressed()) || (step = cl_leaf() / 5)) {
        n = on + step;
        state[30] = n = step * step > 1 && (n < 0 || n >= count + CL_LENGTHS) ? on : (n + count + CL_LENGTHS) % (count + CL_LENGTHS);
        if (n < count) { s32 line = n / 4, top = line < cl.top ? line : line >= cl.top + CL_LINES ? line - CL_LINES + 1 : cl.top; cl_light(216 + 102 * (n % 4), 133 + 45 * (line - top)); }
        else cl_light(216 + 136 * (n - count), CL_LENGTH_TOP - 9);
        cl_sound(CL_MOVE);
    } else if (((s32 (*)(void))0x130490)()) { cl_sound(CL_OK); if (on < count) state[13 + CL_BEAMS] = on; else cl.length = CL_LENGTHS - 1 - (on - count); }
    else if (((s32 (*)(void))0x130450)()) { cl_sound(CL_BACK); cl_leave(); }
}

/* a list, and the rows before one is opened: in place of the scene's calls to 0x15bff0 and 0x15cea0 */
void ch_choose(u8 *scene)
{
    if (skin.home_game || ch_state(scene)[12] == CL_MUSIC) ((void (*)(u8 *))0x15bff0)(scene);
    else if (ch_state(scene)[12] == CL_BEAMS) cl_beam_page();
    else cl_list();
}
void ch_rows(u8 *scene)
{
    s32 *state = ch_state(scene), n;
    if (!skin.home_game && cl.open == 2) { ch_view(scene); if (!cl.loading) state[0] = 3; return; }
    ((void (*)(u8 *))0x15cea0)(scene);
    if (skin.home_game) return;
    if (state[0] == 3) { cl.open = 2; if (cl.loading) state[0] = 1; }        /* not while the loader writes */
    if (state[0] != 2 || state[12] == CL_MUSIC) return;
    n = state[30]; cl.slot = 0; cl.base[0] = cl.base[1] = n / CL_ICONS * CL_ICONS;
    spr_set(cl_sprite(CL_LIST), CH_SCREEN | CL_OPENS, 0x10);
    if (state[12] != CL_BEAMS) return;
    cl.top = n / 4 < CL_LINES ? 0 : n / 4 - CL_LINES + 1;
    state[26] = state[25] = 216 + 102 * (n % 4); state[28] = state[27] = 133 + 45 * (n / 4 - cl.top);
}
