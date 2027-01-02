/* What the game's CUSTOMIZE has more in the PS2 game of an arcade (tools/release/note_choices.py): the kinds of notes and in LINCLE PS2 its
 * FULL COMBOs, as categories after EMPRESS's six, one choice for both players. The launcher puts the calls in (home_choices) where the
 * containers with the pictures are there. Every kind of notes is in the containers of the notes; a FULL COMBO is another file for
 * each of the two. Below them in LINCLE PS2 is a row that is no choice: OK on it opens qpro_screen.c. Included by songdb.c. */
enum { CH_NOTES, CH_COMBO, CH_ROWS, CH_QPRO = CH_ROWS };
enum { CH_FIRST = 6, CH_SCREEN = 453 << 16, CH_LOCKED = CH_SCREEN | 111, CH_RANDOM_ICON = 0x264fa0 + 36 * 4, CH_RANDOM_NAME = CH_SCREEN | 622 };
enum { CH_ICON, CH_NEW, CH_NEW_PLATE, CH_NAME };        /* the parts of a row (0x15af20) */
static const u8 ch_count[CH_ROWS + 1] = { NOTE_KINDS, LINCLE_COMBOS + 1, 1 };   /* then RANDOM; one icon for the Qpro */
#define ch_state(scene) (*(s32 **)((scene) + 0xd4))     /* 0: 1 the categories, 2 one's choices; 12: the category; 13 and on: what is chosen in each; 30: the cursor */

/* choice_list.c: OMNIMIX's */
static void cl_begin(u8 *scene), cl_end(u8 *scene), cl_view(void), cl_load(void);
static s32 cl_icon(s32 row, s32 n), cl_row(s32 row, s32 part), cl_label(s32 row, s32 n), cl_cell(s32 cell), cl_cover(void);

static u32 ch_there(void)
{
    return skin.home_game && sdb.event && sdb.event->note_first[0];
}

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
    u32 notes = ch_kept(CH_NOTES), combo = ch_kept(CH_COMBO), w, i;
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

/* the pictures of a category in CUSTOMIZE: its icons, its name, the same small with each one's number (not the Qpro's); then two sentences of help */
static u32 ch_picture(s32 category, u32 n)
{
    for (s32 row = 0; row < category - CH_FIRST; row++) { n += 2 * ch_count[row] + 3u; LOOP_PAD(); }
    return CH_SCREEN | (sdb.event->choice_art + n);
}

/* 0x15baa0: the icon of a choice */
s32 ch_icon(u8 *scene, s32 category, s32 n)
{
    if (!skin.home_game) return cl_icon(category, n);
    if (category < CH_FIRST) return ((s32 (*)(u8 *, s32, s32))0x15baa0)(scene, category, n);
    if (!shop_open(category, n)) return CH_LOCKED;
    return n < ch_count[category - CH_FIRST] ? (s32)ch_picture(category, n) : *(s32 *)CH_RANDOM_ICON;
}

/* 0x15af20: what a row of the categories shows */
s32 ch_row(u8 *scene, s32 category, s32 part, u8 *place)
{
    const s32 *state = ch_state(scene);
    if (!skin.home_game && (category >= CH_FIRST - 1 || part == CH_ICON)) return cl_row(category, part);
    if (category < CH_FIRST) return ((s32 (*)(u8 *, s32, s32, u8 *))0x15af20)(scene, category, part, place);
    if (part == CH_ICON) return ch_icon(scene, category, state[0] == 2 && state[12] == category ? state[30] : state[13 + category]);
    return part == CH_NAME ? (s32)ch_picture(category, ch_count[category - CH_FIRST]) : -1;
}

/* the name under a choice's icon, where 0x15b5b0 has none */
s32 ch_label(u8 *scene, s32 n)
{
    s32 category = ch_state(scene)[12];
    if (!skin.home_game) return cl_label(category, n);
    if (category < CH_FIRST) return -1;
    return n < ch_count[category - CH_FIRST] ? (s32)ch_picture(category, ch_count[category - CH_FIRST] + 1u + n) : CH_RANDOM_NAME;
}

/* 0x15b490: the choice in a place of the list, whose callbacks are for two pages of twenty; from choice 40 on it is the third page */
s32 ch_cell(u8 *scene, s32 cell)
{
    if (!skin.home_game) return ch_state(scene)[12] == 4 ? cell : cl_cell(cell);
    return cell >= 20 && ch_state(scene)[30] >= 40 ? cell + 20 : cell;
}
s32 ch_cover(u8 *scene) { (void)scene; return cl_cover(); }

/* the screen opens (0x15d8c4) and closes (0x15d820) */
void ch_open(u8 *scene, u32 table, u32 count)
{
    if (!skin.home_game) { ((void (*)(u8 *, u32, u32))0x155b80)(scene, table, count); cl_begin(scene); return; }
    for (u32 row = 0; row < CH_ROWS; row++) { ch_state(scene)[13 + CH_FIRST + row] = ch_kept(row); LOOP_PAD(); }
    ((void (*)(u8 *, u32, u32))0x155b80)(scene, table, count);
}

void ch_close(u8 *scene)
{
    const s32 *chosen = ch_state(scene) + 13 + CH_FIRST;
    if (!skin.home_game) { cl_end(scene); ((void (*)(u8 *))0x155b40)(scene); return; }
    u32 kept = (ev_kept[6] & 0x1fffff) | chosen[CH_NOTES] << 21 | chosen[CH_COMBO] << 25;
    if (kept != ev_kept[6]) {
        ev_kept[6] = kept;
        ((void (*)(u8 *, s32))0x1959f0)(((u8 *(*)(void))0x1686f0)(), 1);        /* there is something to save */
    }
    ((void (*)(u8 *))0x155b40)(scene);
}

/* the picture of the play screen beside the list (0x15bbc0), with notes that come down its lanes */
void ch_view(u8 *scene)
{
    enum { TOP = 141, HIGH = 180, SPEED = 2, LAYER = 11 };       /* under the lane cover, down to the keys */
    static const u8 lane[8] = { 57, 88, 106, 120, 138, 152, 170, 184 }, from[8] = { 120, 0, 72, 24, 96, 48, 168, 144 };
    static const short room[4] = { 57, TOP, 144, HIGH };
    static u32 tick;
    const s32 *state = ch_state(scene);
    u32 kind = state[0] == 2 && state[12] == CH_FIRST ? state[30] : state[13 + CH_FIRST];
    if (!skin.home_game) cl_view();
    ((void (*)(u8 *))0x15bbc0)(scene);
    if (!skin.home_game) return;
    if (kind == ch_count[CH_NOTES]) kind = 0;
    tick = (tick + 1) % (HIGH / SPEED);
    for (u32 i = 0; i < 8; i++) {
        s32 y = TOP + (from[i] + tick * SPEED) % HIGH;
        E8_DRAW(ch_note(0, kind, i ? ~i & 1 : 2), lane[i], y, 100, 100, 0, 0, 100, 0, 2, (u32)room, LAYER);
        LOOP_PAD();
    }
}
