/* The SIRIUS arcade's courses (SIRIUS as a PS2 game) in place of EMPRESS's. Its songs get aliases when a course screen
 * opens, and those go into the game's own tables, so everything that plays or shows a course is as it was. A course with
 * a song that is not installed has no row, and the cursor passes over it. */
#define DAN_TABLE ((s32 *)0x267f60)       /* {song, chart} */
#define DAN_ROWS ((u32 *)0x266e00)
#define DAN_NO_ROW (455u << 16 | 25)      /* an animation without anything in it (sirius_rest.py) */
#define EXPERT_TABLE ((s32 *)0x267a90)    /* 16 words a course: its name, {song, SP, DP} x 5 */
#define EXPERT_ROWS ((u32 *)0x266fb0)     /* 4 words a course */
#define EXPERT_NO_ROW (457u << 16 | 31)
#define MADE 10                           /* EXPERT's first course of the player's own */
#define course_side() (((s32 (*)(void))0x1d9de0)())

static s32 course_there(s32 kind, s32 n)
{
    const u16 *song = sdb.courses->song;
    if (!kind) return song[(course_side() * 18 + n) * 4] != NOSLOT;
    return n >= MADE && !sdb.courses->number ? sdb.courses->own : song[COURSE_DAN + n * 5] != NOSLOT;
}

/* The player's own courses (SIRIUS as a PS2 game). The game's object has songs by their ids, which for ours last only as long
 * as a screen: they are saved by the arcade's numbers instead, and put into the object when EXPERT opens. */
#define made_course(m) ((struct made_course *)(sdb.courses->made + 4) + (m))
#define MADE_OBJECT(m) (((u8 *(*)(void))0x168670)() + 4 + (m) * 52)        /* name; {song, SP | DP << 8} x 5 from +12 on */
static u16 made_key(const u8 *number)
{
    u32 want = number[0] | number[1] << 8, k;
    for (k = 0; want && k < sdb.n_new; k++) {
        if (sdb.courses->number[k] == want) return event_locked(k) || !course_fit(k) ? NOSLOT : SONG_KEY + k;
        LOOP_PAD();
    }
    return NOSLOT;
}
static s32 made_edited(const struct made_course *c) { return c->name[0] != 0; }
static void made_keys(void)
{
    s32 m, i;
    for (m = 0; m < 6; m++) {
        const struct made_course *c = made_course(m);
        u16 *song = sdb.courses->song + COURSE_DAN + COURSE_EXPERT + m * 5;
        s32 there = 1;
        for (i = 0; i < 5; i++) { song[i] = made_edited(c) ? made_key(c->song[i].number) : first_song(); there &= song[i] != NOSLOT; LOOP_PAD(); }
        for (i = 0; !there && i < 5; i++) { song[i] = NOSLOT; LOOP_PAD(); }
        LOOP_PAD();
    }
}
static void made_open(void)
{
    s32 m, i;
    ((void (*)(u8 *))0x1e4720)(MADE_OBJECT(0) - 4);         /* USER 1 .. USER 6 */
    for (m = 0; m < 6; m++) {
        const struct made_course *c = made_course(m);
        const u16 *song = sdb.courses->song + COURSE_DAN + COURSE_EXPERT + m * 5;
        u8 *to = MADE_OBJECT(m);
        EXPERT_ROWS[(MADE + m) * 4] = song[0] == NOSLOT ? EXPERT_NO_ROW : sdb.courses->made_row[m];
        for (i = 0; i < 5; i++) {
            I32(to + 12 + i * 8) = song[i] == NOSLOT ? 0 : (signed char)key_alias(song[i]);
            if (made_edited(c)) { to[16 + i * 8] = c->song[i].charts & 15; to[17 + i * 8] = c->song[i].charts >> 4; }
            LOOP_PAD();
        }
        for (i = 0; made_edited(c) && i < 8; i++) { to[i] = c->name[i]; LOOP_PAD(); }
        LOOP_PAD();
    }
}
/* 0x14a2f0 where the course editor ends: the course it leaves */
#define EDIT_NAME 0x214
#define EDIT_COURSE 0x220
void course_edited(void)
{
    struct made_course *c;
    s32 i, m;
    if (sdb.courses && sdb.courses->number && (u32)(m = I32(ED_STATE + EDIT_COURSE) - MADE) < 6) {
        c = made_course(m);
        for (i = 0; i < 8; i++) { u8 letter = ED_STATE[EDIT_NAME + i]; c->name[i] = letter ? letter : ' '; LOOP_PAD(); }
        for (i = 0; i < 5; i++) {
            const u8 *entry = ED_STATE + ED_ENTRIES + i * ED_ENTRY;
            s32 key = alias_key(I32(entry));
            u32 number = key < SONG_KEY ? 0 : sdb.courses->number[key - SONG_KEY];
            c->song[i].number[0] = number; c->song[i].number[1] = number >> 8;
            c->song[i].charts = I32(entry + 8) | I32(entry + 0x14) << 4;
            LOOP_PAD();
        }
        window_reset();
    }
    ((void (*)(void))0x14a2f0)();
}

/* the results of a player who has none */
static void course_reset(u32 kind, u8 *to)
{
    ((void *(*)(void *, s32, u32))0x12af00)(to, 0, COURSE_BYTES(kind));
    if (kind >= 2) return;
    I32(to) = kind ? 0x2ab7d0 : 0x2aaff0;
    ((void (*)(u8 *))(kind ? 0x196fd0 : 0x1694e0))(to);
}

static void course_results(void)
{
    struct courses *c = sdb.courses;
    c->ready = 1;
    course_reset(0, c->results[0]); course_reset(1, c->results[1]); course_reset(3, c->made);
}

static void course_open(s32 kind, u8 *results, u8 *scene)
{
    struct courses *c = sdb.courses;
    s32 i, n, at = kind ? COURSE_DAN : 0, all = kind ? COURSE_EXPERT : COURSE_DAN, side = course_side(), made = kind && c->number;
    if (!c->ready) course_results();
    if (!ensure_saves()) return;
    if (made) made_keys();
    if (!bind_keys(c->song + at, all + made * COURSE_MADE)) return;
    if (made) made_open();
    for (i = 0; i < all; i++) {
        s32 key = c->song[at + i], id = key == NOSLOT ? 0 : (signed char)key_alias(key);
        if (kind) EXPERT_TABLE[i / 5 * 16 + 1 + i % 5 * 3] = id;
        else { DAN_TABLE[i * 2] = id; DAN_TABLE[i * 2 + 1] = c->chart[i]; }
    }
    if (kind) {
        n = ((s32 (*)(void))0x1763a0)();
        for (i = 0; i < 16 && !course_there(1, n); i++) { n = (n + 1) & 15; LOOP_PAD(); }
        ((void (*)(s32))0x1763b0)(n);
        return;
    }
    for (i = 0; i < 18; i++) DAN_ROWS[i] = course_there(0, i) ? c->row[i] : DAN_NO_ROW;
    n = ((s32 (*)(u8 *, s32))0x16a160)(results, side);
    if (!course_there(0, n)) for (n = 2 * side; n < 17 && !course_there(0, n); n++) LOOP_PAD();
    ((void (*)(u8 *, s32, s32))0x16a1b0)(results, side, n);
    I32(*(u8 **)(scene + 0x398) + 0x154) = n;
}

/* The cursor went one row up or down; the row before it is in the next word. CLASS SELECT writes that only on the way up
 * and never reads it. */
static void course_moved(s32 kind, u8 *state)
{
    s32 *row = (s32 *)(state + (kind ? 0x38 : 0x150)), *slide = (s32 *)(state + (kind ? 0xf4 : 0x148));
    s32 step = row[0] - row[1], more = 0, n = row[0];
    step = step == 1 || step == -15 ? 1 : -1;
    while (!course_there(kind, n) && more != 16 * step) {
        n += step; more += step;
        if (kind) n &= 15;
        else if (n < 2 * course_side() || n >= I32(state + 0xd8)) { more = -step; n = row[1]; break; }
    }
    row[0] = n; if (!kind) row[1] = n;
    *slide += (kind ? 0x45 : -0x45) * more;
}

/* the game's calls at both screens (course_hook, songdb.S), told apart by where they return to */
u8 *course_call(u8 *a, u32 back, u8 *opening, u8 *open)
{
    s32 kind = back > 0x170000;
    if (back == 0x16e85c + 8 || back == 0x1724d4 + 8) {
        a = ((u8 *(*)(void))(kind ? 0x168690 : 0x1686a0))();
        if (sdb.courses) course_open(kind, a, opening);
        return a;
    }
    if (sdb.courses) course_moved(kind, *(u8 **)(kind ? a + 0xa30 : open + 0x398));
    ((void (*)(u8 *))(kind ? 0x16fed0 : 0x131040))(a);
    return a;
}

/* CLASS SELECT's rows at the arcade's places. Resort Anthem (its 0x1003f2f0): 72 apart, each a little further right the further
 * it is from the chosen one, at a third of their opacity near the edges. Lincle (its 100438f0): 60 apart, the chosen one 48 px
 * further left. They come from the right with the clip's `icon` (dan_in, frames 90 to 110; 40 to 60) */
void resort_row(u8 *scene, s32 n, s32 *x, s32 *y, s32 *wide, s32 *high, s32 *opacity)
{
    static const u16 come[2][20] = { { 261, 246, 230, 212, 195, 177, 160, 143, 126, 110, 95, 80, 66, 53, 41, 30, 20, 12, 6, 2 },
                                     { 301, 283, 265, 245, 225, 205, 185, 165, 146, 128, 109, 92, 76, 61, 47, 35, 23, 14, 7, 2 } };
    s32 lincle = skin.home_game == GAME_LINCLE, t = I32(scene + 0x38) - (lincle ? 41 : 91), from, far;
    ((void (*)(u8 *, s32, s32 *, s32 *, s32 *, s32 *, s32 *))0x16d5c0)(scene, n, x, y, wide, high, opacity);
    from = *y - 207; far = from < 0 ? -from : from;
    if (skin.home_game < GAME_RESORT) return;
    *y = lincle ? 203 + from * 60 / 69 : 193 + from * 72 / 69;
    *x = (lincle ? 342 + (far < 69 ? far * 48 / 69 : 48) : 383 + far * 20 / 69) + (t < 0 ? 400 : t < 20 ? come[lincle][t] : 0);
    *wide = *high = 100;
    *opacity = lincle || (*y >= 20 && *y <= 440) ? 100 : 33;
    {   /* with START's window the others go behind the chosen one */
        u8 *state = *(u8 **)(scene + 0x398);
        if (n != I32(state + 0x150)) *opacity = *opacity * (100 - I32(state + 0x164 + 4 * n)) / 100;
    }
}

static s32 course_away;                 /* how many rows from the chosen one the last that was placed is */
/* COURSE SELECT's rows there (Resort Anthem's 0x100445a4): 90 apart; in Lincle (its 100329a0, 10032800) 70, the chosen one 30 px further left */
void resort_course(u8 *animation, s32 x, s32 y)
{
    course_away = 0;
    if (skin.home_game == GAME_RESORT) {
        s32 from = (y - 204) * 90 / 69;
        x = 375 + (from < 0 ? -from : from) * 32 / 90;
        y = 190 + from;
    } else if (skin.home_game == GAME_LINCLE) {
        s32 from = (y - 204) * 70 / 69, far = from < 0 ? -from : from;
        x = 358 + (far < 70 ? far * 30 / 70 : 30);
        y = 202 + from;
        course_away = (far + 35) / 70;
    }
    ((void (*)(u8 *, s32, s32))0x1310a0)(animation, x, y);
}
/* and their opacity: in Lincle (its 10032820) less by a sixteenth for the distance times itself */
void course_fade(u8 *animation, s32 opacity, s32 light)
{
    s32 left = 16 - course_away * course_away;
    ((void (*)(u8 *, s32, s32))0x130d10)(animation, left > 0 ? opacity * left / 16 : 0, light);
}
/* the light round Lincle's chosen difficulty, a callback's record: flashes as it gets there, and dots run round it (its clip diff_waku_select,
 * three animations after EMPRESS's for the boxes, lincle_courses.py) */
#define COURSE_CONTAINER 457
#define COURSE_LIGHT 78
#define COURSE_LIGHT_FRAMES 60
void course_light(const s32 *record, const u8 *state)
{
    static s32 was, tick;
    s32 difficulty = I32(state + 0x48), on = ((s32 (*)(const u8 *))(unsigned long)I32(state + 0x964))(state + 0x7c4);       /* on its way to the chosen one's box */
    if (was != difficulty) { was = difficulty; tick = 0; }
    animation_draw(COURSE_CONTAINER, COURSE_LIGHT + difficulty, tick, 1, record[2] + on - 71, record[3] - 84, 100, 100, *(const short *)(record + 8), record[15]);
    tick = (tick + 1) % COURSE_LIGHT_FRAMES;
}
/* 0x15f254, CLASS RANKING has come: Resort Anthem's arcade has the crowd there as in the courses' (1004b4ac) */
u8 *class_ranking(void)
{
    if (skin.home_game == GAME_RESORT) ((void (*)(u32))0x140260)(0x10002);
    return ((u8 *(*)(void))0x1686e0)();
}
/* CLASS MODE's result: what moves on Lincle's ground, before the picture of the class. Animations 6, failed, and 7, cleared (lincle_courses.py) */
#define CLASS_RESULT 30
#define CLASS_GROUND 6
static s32 class_cleared, class_tick;
s32 class_result_begins(void)
{
    class_cleared = ((s32 (*)(void))0x1773a0)();
    class_tick = 0;
    return class_cleared;
}
void class_ground(s32 picture, s32 mode, const s32 *record)
{
    if (skin.home_game == GAME_LINCLE && (record[0] == 14 || record[0] == 25))         /* what is drawn first lies in front */
        animation_draw(CLASS_RESULT, CLASS_GROUND + !!class_cleared, class_tick++, 1, 0, 0, 100, 100, 100, record[15]);
    ((void (*)(s32, s32, const s32 *))0x12f9b0)(picture, mode, record);
}
