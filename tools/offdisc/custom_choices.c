/* What the game's CUSTOMIZE has more in the PS2 game of an arcade (tools/release/note_choices.py): the kinds of notes and in LINCLE PS2 its
 * FULL COMBOs, as categories after EMPRESS's six, one choice for both players, and the length of the keybeams. The launcher puts the calls in
 * (customize_rows) where the containers with the pictures are there. Every kind of notes is in the containers of the notes; a FULL COMBO is
 * another file for each of the two. Below them in LINCLE PS2 is a row that is no choice: OK on it opens qpro_screen.c. OMNIMIX's rows are
 * choice_list.c's. Included by songdb.c. */
enum { CH_NOTES, CH_COMBO, CH_ROWS, CH_QPRO = CH_ROWS, CH_LENGTH };            /* by their pictures; in the list the last two change places: ch_kind */
enum { CH_FIRST = 6, CH_SHOP = CH_FIRST + 3, CH_SCREEN = 453 << 16, CH_LOCKED = CH_SCREEN | 111, CH_RANDOM_ICON = 0x264fa0 + 36 * 4, CH_RANDOM_NAME = CH_SCREEN | 622 };
enum { CH_NONE = 9999 };                                /* a place with nothing in it: the page draws its own */
enum { CH_ICON, CH_NEW, CH_NEW_PLATE, CH_NAME };        /* the parts of a row (0x15af20) */
static const u8 ch_count[CH_ROWS + 1] = { NOTE_KINDS, LINCLE_COMBOS + 1, 1 };   /* then RANDOM; one icon for the Qpro */
#define ch_state(scene) (*(s32 **)((scene) + 0xd4))     /* 0: 1 the categories, 2 one's choices; 12: the category; 13 and on: what is chosen in each; 30: the cursor */

/* choice_list.c: OMNIMIX's, there while CL_ON */
static __attribute__((noinline)) void cl_begin(u8 *scene), cl_end(u8 *scene), cl_view(u32 under), cl_load(void), cl_choose(u8 *scene), cl_rows(u8 *scene);
static __attribute__((noinline)) s32 cl_icon(s32 row, s32 n), cl_row(s32 row, s32 part), cl_label(s32 row, s32 n), cl_cell(s32 cell), cl_cover(void);
static int ui_load(u32 kind);
static void ui_release(void);
#define CL_UI 3
#define CL_ON (ui_active == CL_UI)

static u32 ch_there(void)
{
    return skin.home_game && sdb.event && sdb.event->note_first[0];
}
/* what a category after the game's own is: without the containers of the notes only the length is there */
static s32 ch_kind(s32 category)
{
    s32 row = category - CH_FIRST, rows = ch_there() ? 1 + (sdb.event->combo[0][0][1] != 0) : 0;
    return row < rows ? row : row == rows && !gone(AC_LANE) ? CH_LENGTH : CH_QPRO;
}

/* where the row to the shop is in the list: ACCURACY MODE has no BEAM LENGTH before it */
static s32 ch_shop(void) { return CH_SHOP - gone(AC_LANE); }

/* kept beside customize_render.c's (cs_keep), 0 = the usual ones */
static u32 ch_kept(u32 row)
{
    u32 n = ev_kept[6] >> (21 + 4 * row) & 15;
    return n <= ch_count[row] && shop_open(CH_FIRST + row, n) ? n : 0;
}

static u32 ch_note(u32 wide, u32 kind, u32 i)
{
    static u32 own[2][4];
    if (!own[wide][0]) for (u32 k = 0; k < 4; k++) { own[wide][k] = skin_word(skin_note_tab[wide])[k]; LOOP_PAD(); }
    return kind ? skin_note_cont[wide] << 16 | (sdb.event->note_first[wide] + 4 * (kind - 1) + i) : own[wide][i];
}

/* before the play scene asks for its containers */
static void ch_put(void)
{
    static u32 file[2][2];
    if (!ch_there()) return;
    u32 notes = gone(AC_NOTES) ? 0 : ch_kept(CH_NOTES), combo = ch_kept(CH_COMBO), w, i;
    if (notes == ch_count[CH_NOTES]) notes = ca_random_of(CH_FIRST + CH_NOTES, notes);
    if (combo == ch_count[CH_COMBO]) combo = ca_random_of(CH_FIRST + CH_COMBO, combo);
    for (w = 0; w < 2; w++) {
        u32 *entry = skin_word(SKIN_ENTRIES + skin_note_cont[w] * 16) + 1, hand[4];
        for (i = 0; i < 4; i++) { hand[i] = ch_note(w, notes, i); LOOP_PAD(); }
        for (i = 0; i < 4; i++) { skin_word(skin_note_tab[w])[i] = hand[i]; LOOP_PAD(); }
        if (!sdb.event->combo[0][w][1]) continue;
        if (!file[w][1]) { file[w][0] = entry[0]; file[w][1] = entry[1]; }
        const u32 *from = combo ? sdb.event->combo[combo - 1][w] : file[w];
        entry[0] = from[0]; entry[1] = from[1];
    }
}

/* the pictures of a kind in CUSTOMIZE: its icons, its name, the same small with each one's number (not the Qpro's); then two sentences of help */
static u32 ch_picture(s32 kind, u32 n)
{
    if (kind == CH_LENGTH) return CH_SCREEN | (sdb.event->length_art + n);
    for (s32 row = 0; row < kind; row++) { n += 2 * ch_count[row] + 3u; LOOP_PAD(); }
    return CH_SCREEN | (sdb.event->choice_art + n);
}
/* of BEAM LENGTH: an icon, its name, a picture of each length and their names, normal first */
enum { CH_LENGTH_NAME = 1, CH_LENGTH_PICTURES, CH_LENGTH_NAMES = CH_LENGTH_PICTURES + 3 };

/* 0x15baa0: the icon of a choice */
s32 ch_icon(u8 *scene, s32 category, s32 n)
{
    if (CL_ON) return cl_icon(category, n);
    if (category < CH_FIRST) return ((s32 (*)(u8 *, s32, s32))0x15baa0)(scene, category, n);
    if (ch_kind(category) == CH_LENGTH) return n == CH_NONE ? -1 : (s32)ch_picture(CH_LENGTH, 0);
    if (!shop_open(category, n)) return CH_LOCKED;
    return n < ch_count[ch_kind(category)] ? (s32)ch_picture(ch_kind(category), n) : *(s32 *)CH_RANDOM_ICON;
}

/* The list has six places, from two before the category to three after it, and while it slides (state[35]: 1 up, -1 down) a seventh row, one of
 * them drawn at the other end: the same category there only with EMPRESS's six. */
static s32 ch_slid(const s32 *state, s32 category, const s32 *place)
{
    enum { PLACES = 6, MIDDLE = 228 };
    s32 count = *(const u16 *)0x15b83c, from = (category - state[12] - state[35] + count) % count, below = place[3] > MIDDLE;
    if (below && from == count - 2) category += PLACES;
    if (!below && from == PLACES / 2) category += count - PLACES;
    return category % count;
}

/* 0x15af20: what a row of the categories shows */
s32 ch_row(u8 *scene, s32 category, s32 part, u8 *place)
{
    const s32 *state = ch_state(scene);
    category = ch_slid(state, category, (const s32 *)place);
    if (CL_ON && (category >= CH_FIRST - 1 || part == CH_ICON)) return cl_row(category, part);
    if (category < CH_FIRST) return ((s32 (*)(u8 *, s32, s32, u8 *))0x15af20)(scene, category, part, place);
    if (part == CH_ICON) return ch_icon(scene, category, state[0] == 2 && state[12] == category ? state[30] : state[13 + category]);
    if (part != CH_NAME) return -1;
    return (s32)(ch_kind(category) == CH_LENGTH ? ch_picture(CH_LENGTH, CH_LENGTH_NAME) : ch_picture(ch_kind(category), ch_count[ch_kind(category)]));
}

/* the name under a choice's icon, where 0x15b5b0 has none */
s32 ch_label(u8 *scene, s32 n)
{
    s32 category = ch_state(scene)[12], kind;
    if (CL_ON) return cl_label(category, n);
    if (category < CH_FIRST || (kind = ch_kind(category)) == CH_LENGTH) return -1;
    return n < ch_count[kind] ? (s32)ch_picture(kind, ch_count[kind] + 1u + n) : CH_RANDOM_NAME;
}

/* ---- the length of the keybeams */
#define ch_sprite(scene, n) ((u32 *)(unsigned long)ch_state(scene)[n])
enum { CH_HELP = 3, CH_LIST = 8, CH_LIGHT = 11, CH_LENGTHS = 3, CH_LENGTH_STEP = 136, CH_CLOSES = 0x1f, CH_ALONE = 0x21, CH_OPENS = 0x1d, CH_CLIP_LIGHT = 0x24, CH_MARK = 54 };     /* in the scene's state; of 453 */
typedef void (*ch_clip_t)(u32, s32, s32, s32, s32, s32, s32, s32, s32, s32, s32, s32, const short *, s32, s32);
#define ch_clip ((ch_clip_t)0x12fae0)
static const u8 ch_lane[8] = { 57, 88, 106, 120, 138, 152, 170, 184 };          /* the lanes at the side, turntable first */
static const short ch_screen[4] = { 0, 0, 640, 480 };
/* the game's own sprite beside what is chosen; high: % */
static void ch_mark(s32 x, s32 y, s32 high) { E8_DRAW(CH_SCREEN | CH_MARK, x, y, 100, high, 0, 0, 100, 0, 2, (u32)ch_screen, 7); }
/* three pictures beside each other, the shortest first, under them their names; the one in use is marked, the light is round `on` if that is one */
static void ch_lengths(u32 pictures, u32 names, s32 top, u32 chosen, s32 on, u32 tick)
{
    for (s32 place = 0; place < CH_LENGTHS; place++) {
        s32 x = 230 + CH_LENGTH_STEP * place, k = CH_LENGTHS - 1 - place;
        if (pictures) E8_DRAW(pictures + k, x, top, 100, 100, 0, 0, 100, 0, 2, (u32)ch_screen, 7);
        E8_DRAW(names + k, x, top + 60, 100, 100, 0, 0, 100, 0, 2, (u32)ch_screen, 7);
        if (k == (s32)chosen) ch_mark(x - 10, top - 3, 130);
        if (place == on) ch_clip(CH_SCREEN | CH_CLIP_LIGHT, tick % 60, x - 14, top - 9, 92, 180, 0, 0, 100, 100, 0, 2, ch_screen, 5, 0);
        LOOP_PAD();
    }
}
/* a hand that plays in the lanes at the side; fid: a kind of keybeams (skin.beam_fid's numbers), 0 = the game's own. Ticks as beam_hook has them: the
 * game's stand at 3 while a key is held, the arcade's begin there and stand at 5, and the turntable's run on */
static void ch_beams(u32 fid, u32 length, u32 tick)
{
    enum { EVERY = 48, HELD = 14, LINE = 321 };
    static const u8 own[3] = { 0x19, 0x1a, 0x18 }, narrow[3] = { 61, 65, 59 }, from[8] = { 0, 0, 24, 12, 36, 0, 24, 12 };
    static const short room[4] = { 56, 0, 144, LINE };
    u32 cut = ca_beam_cut(fid, length), high = cut ? 100 : cs_beam_percent(length), first = fid ? 3 : 0, stands = fid ? 5 : 3;
    for (u32 i = 0; i < 8; i++) {
        u32 kind = !i ? 0 : 2 - (i & 1), t = (tick + from[i]) % EVERY + first;
        LOOP_PAD();
        if ((i || !fid) && t > stands) t = t < stands + HELD ? stands : t - HELD;
        ch_clip(fid ? (cut ? cut : fid) << 16 | kind : (u32)skin_note_cont[0] << 16 | own[kind], t, ch_lane[i], LINE - 256 * (s32)high / 100, fid ? narrow[kind] : 100, high, 0, 0, 100, 90, 0, 2, room, 11, 0);
    }
}
static struct { u32 tick, was; } ch_beam;
/* the row's page in the PS2 game of an arcade: as the lists, in place of 0x15bff0 */
void ch_view(u8 *scene);
static void ch_length_page(u8 *scene)
{
    s32 *state = ch_state(scene), step;
    u32 now = ch_sprite(scene, CH_LIST)[0] & 0xffff, press;
    ch_view(scene);
    if (((s32 (*)(u32 *))0x130dd0)(ch_sprite(scene, CH_LIST))) spr_set(ch_sprite(scene, CH_LIST), CH_SCREEN | CH_ALONE, 1);
    if (now == CH_OPENS) return;
    ch_lengths(ch_picture(CH_LENGTH, CH_LENGTH_PICTURES), ch_picture(CH_LENGTH, CH_LENGTH_NAMES), 150, state[13 + state[12]], CH_LENGTHS - 1 - state[30], ch_beam.tick);
    step = ((s32 (*)(void))0x130550)() ? 1 : ((s32 (*)(void))0x1304d0)() ? CH_LENGTHS - 1 : 0;         /* up is shorter, to the left */
    if (step) { state[30] = (state[30] + step) % CH_LENGTHS; ((void (*)(u32))0x140260)(0x10010); return; }
    press = ((s32 (*)(void))0x130490)() ? 0x10011 : ((s32 (*)(void))0x130450)() ? 0x1000f : 0;
    if (!press) return;
    ((void (*)(u32))0x140260)(press);
    if (press == 0x10011) state[13 + state[12]] = state[30];
    spr_set(ch_sprite(scene, CH_LIST), CH_SCREEN | CH_CLOSES, 0x10);
    spr_set(ch_sprite(scene, CH_HELP), CH_SCREEN | sdb.event->length_text, 0x10);
    state[0] = 1;
}

/* 0x15b490: the choice in a place of the list, whose callbacks are for two pages of twenty; from choice 40 on it is the third page */
s32 ch_cell(u8 *scene, s32 cell)
{
    if (CL_ON) return ch_state(scene)[12] == 4 ? cell : cl_cell(cell);
    if (ch_state(scene)[12] >= CH_FIRST && ch_kind(ch_state(scene)[12]) == CH_LENGTH) return CH_NONE;
    return cell >= 20 && ch_state(scene)[30] >= 40 ? cell + 20 : cell;
}
/* 30: the lane cover at the side, in OMNIMIX */
s32 ch_cover(u8 *scene) { return CL_ON ? cl_cover() : *(const s32 *)(unsigned long)(0x264f00 + 4 * (ch_state(scene)[14] % 36)); }
void ch_choose(u8 *scene)
{
    s32 category = ch_state(scene)[12];
    if (CL_ON) cl_choose(scene);
    else if (skin.home_game && category >= CH_FIRST && ch_kind(category) == CH_LENGTH) ch_length_page(scene);
    else ((void (*)(u8 *))0x15bff0)(scene);
}
void ch_rows(u8 *scene) { if (CL_ON) cl_rows(scene); else ((void (*)(u8 *))0x15cea0)(scene); }

/* the screen opens (0x15d8c4) and closes (0x15d820) */
void ch_open(u8 *scene, u32 table, u32 count)
{
    if (!skin.home_game) {
        u32 there = ui_load(CL_UI);
        ((void (*)(u8 *, u32, u32))0x155b80)(scene, table, count);
        if (there) cl_begin(scene);
        return;
    }
    for (s32 category = CH_FIRST; category <= CH_SHOP; category++) {
        s32 kind = ch_kind(category);
        ch_state(scene)[13 + category] = kind == CH_LENGTH ? cs_beam_length(0) : kind < CH_ROWS ? ch_kept(kind) : 0;
        LOOP_PAD();
    }
    ch_beam.was = cs_beam_length(0);
    ((void (*)(u8 *, u32, u32))0x155b80)(scene, table, count);
}

/* the settings as they are now into launcher.cfg, or on a disc into the profile; 0 = done */
static s32 ch_save(void);
void ch_close(u8 *scene)
{
    u32 kept, changed = 0;
    if (CL_ON) { cl_end(scene); ui_release(); }
    if (!skin.home_game) { ((void (*)(u8 *))0x155b40)(scene); return; }
    kept = ev_kept[6];
    for (s32 category = CH_FIRST; category <= CH_SHOP; category++) {
        s32 kind = ch_kind(category), n = ch_state(scene)[13 + category];
        LOOP_PAD();
        if (kind < CH_ROWS) kept = (kept & ~(15u << (21 + 4 * kind))) | (u32)n << (21 + 4 * kind);
        else if (kind == CH_LENGTH && n != (s32)ch_beam.was) { cs_beam_choose(0, n); cs_beam_choose(1, n); cs_apply(); changed = 1; }
    }
    if (kept != ev_kept[6] || changed) {
        ev_kept[6] = kept;
        if (changed) ch_save();                         /* on a disc in the same word, beside the notes */
        ((void (*)(u8 *, s32))0x1959f0)(((u8 *(*)(void))0x1686f0)(), 1);        /* there is something to save */
    }
    ((void (*)(u8 *))0x155b40)(scene);
}

/* The list's own clip (0x15bc08, as 0x130a70): a row that comes in or goes at the bottom is under EMPRESS's INFORMATION bar, and SIRIUS's can be seen through. */
void ch_list(u32 *list, u32 layer)
{
    static const short above[4] = { 0, 0, 640, 390 };
    const s32 *speed = (const s32 *)list + 4, *frame = (const s32 *)list + 3;
    const short *at = (const short *)list;
    if (!look_is(GAME_SIRIUS)) { ((void (*)(u32 *, u32))0x130a70)(list, layer); return; }
    ch_clip(list[0], *frame / (*speed ? *speed : 1), at[4], at[5], 100, 100, at[14], at[15], at[16], at[17], (u16)at[18], (u16)at[19], above, layer, 0);
    list[3]++;
}

/* the picture of the play screen beside the list (0x15bbc0), with notes that come down its lanes */
void ch_view(u8 *scene)
{
    enum { TOP = 141, HIGH = 180, SPEED = 2, LAYER = 11 };       /* under the lane cover, down to the keys */
    static const u8 from[8] = { 120, 0, 72, 24, 96, 48, 168, 144 };
    static const short room[4] = { 57, TOP, 144, HIGH };
    static u32 tick;
    const s32 *state = ch_state(scene);
    u32 kind = state[0] == 2 && state[12] == CH_FIRST ? state[30] : state[13 + CH_FIRST];
    if (CL_ON) cl_view(0);
    ((void (*)(u8 *))0x15bbc0)(scene);
    if (CL_ON) cl_view(1);
    if (!skin.home_game) return;
    if (state[12] >= CH_FIRST && ch_kind(state[12]) == CH_LENGTH) { ch_beams(0, state[0] == 2 ? state[30] : state[13 + state[12]], ch_beam.tick++); return; }
    if (!ch_there()) return;
    if (kind == ch_count[CH_NOTES]) kind = 0;
    tick = (tick + 1) % (HIGH / SPEED);
    for (u32 i = 0; i < 8; i++) {
        s32 y = TOP + (from[i] + tick * SPEED) % HIGH;
        E8_DRAW(ch_note(0, kind, i ? ~i & 1 : 2), ch_lane[i], y, 100, 100, 0, 0, 100, 0, 2, (u32)room, LAYER);
        LOOP_PAD();
    }
}
