/* The Qpros of Lincle's PS2 game: each player's figure, five parts of the arcade's (release/lincle_qpro.py) freely mixed, dressed
 * by a number for each kind. All of them move by the arcade's one clip. A scene that shows them asks for their container with
 * its own (qpro_with); whoever loads that fills its empty sheets with what the players wear, so nothing is read later on.
 * The arcade narrows its parts after it has turned them, which slants them: the game's own drawing knows no such picture, so the
 * packet that it makes for each is written over with one for the four corners. Included by songdb.c. */
#define QPRO_CONTAINER 19               /* the second of EMPRESS's announcements, which her songs alone would show */
#define QPRO_WIDTH 90                   /* the box that a figure is cut to */
#define QPRO_HEIGHT 120
#define QPRO_FIRST 2048                 /* of the file of all parts, after the bits of those that are there */
enum { QPRO_HEAD, QPRO_HAIR, QPRO_FACE, QPRO_HAND, QPRO_BODY };
enum { QPRO_NEUTRAL, QPRO_ATTACK, QPRO_DAMAGE, QPRO_MOTIONS };
enum { QPRO_FACES = 3, QPRO_SPRITES = 14, QPRO_PICTURES = 12, QPRO_CORNERS = 6 };       /* a figure's first face; its sprites; what a frame shows of them; three corners each */
typedef unsigned long long qpro_u64;
#ifndef QPRO_TEST
#define QPRO_LOADED (*(volatile s32 *)0x2ad030)
#define qpro_entry(n) ((u32 *)(0x34aa80 + (n) * 0x228))         /* a loaded container, [0] where it lies, [6 + 4 n] its sheets */
#define qpro_packet (*(qpro_u64 **)0x2ad040)                         /* where the next one goes */
#define QPRO_3D (*(volatile s32 *)0x2ad048)                     /* the layer that the game's 3D stands on */
#define qpro_pread vd_pread
#define qpro_style() (((s32 (*)(s32))0x1959a0)(((s32 (*)(void))0x1686f0)()))            /* 0 and 1 SINGLE on either side, 2 and 3 DOUBLE, then two players */
#endif

static const u16 qpro_count[QPRO_KINDS] = { 36, 51, 26, 58, 52 };
static const u16 qpro_bytes[QPRO_KINDS] = { 1024 + 128 * 96, 1024 + 128 * 208, 1024 + 256 * 64, 1024 + 128 * 112, 1024 + 256 * 80 };
static struct { s32 motion, tick; } qpro_moves[QPRO_FIGURES];

#define qpro_there() (sdb.event && sdb.event->qpro)
#define qp_kept ((struct qpro_kept *)(sdb.event->qpro->state + 4))
/* a part's place among all */
static u32 qpro_place(s32 kind, s32 part) { while (kind--) { part += qpro_count[kind]; LOOP_PAD(); } return part; }
#define QPRO_BIT(bits, place) ((bits)[(place) >> 3] >> ((place) & 7) & 1)
static s32 qpro_made(s32 kind, s32 part) { u32 place = qpro_place(kind, part); return QPRO_BIT(sdb.event->qpro->there, place); }

/* a part is the player's from now on; whether it was not and can be seen */
static s32 qpro_win(s32 kind, s32 part)
{
    u32 place = qpro_place(kind, part);
    u8 *kept = &qp_kept->won[place >> 3], bit = 1 << (place & 7), had = *kept;
    if (!qpro_made(kind, part)) return 0;
    *kept = had | bit;
    return !(had & bit);
}

/* a container that is there, else 0 */
static u32 *container_loaded(u32 container)
{
    s32 i, n = QPRO_LOADED;
    for (i = 0; i < n; i++) { if (qpro_entry(i)[0x84] == container) return qpro_entry(i)[0] ? qpro_entry(i) : 0; LOOP_PAD(); }
    return 0;
}
#define qpro_loaded() container_loaded(QPRO_CONTAINER)
/* a part's sheet to `to` */
static s32 qpro_read(s32 kind, s32 part, void *to)
{
    u32 at = QPRO_FIRST + part * qpro_bytes[kind];
    s32 k;
    for (k = 0; k < kind; k++) { at += (u32)qpro_count[k] * qpro_bytes[k]; LOOP_PAD(); }
    return qpro_pread(sdb.event->qpro->parts, at, qpro_bytes[kind], to) == qpro_bytes[kind];
}
/* what a player wears; a part that is not there any more gives way to the first of its kind */
static s32 qpro_wears(s32 player, s32 kind)
{
    s32 part = qp_kept->wears[player][kind];
    return part < qpro_count[kind] && qpro_made(kind, part) ? part : 0;
}
/* a figure's parts, while it is not shown or in a frame that has not been sent yet */
static void qpro_dress(u32 *entry, s32 figure, const u8 *part)
{
    s32 kind;
    for (kind = 0; kind < QPRO_KINDS; kind++) { qpro_read(kind, part[kind], (void *)(unsigned long)entry[6 + 4 * (figure * QPRO_KINDS + kind)]); LOOP_PAD(); }
}
/* whose figure is shown where there is one: the only player's; two players: -1 */
static s32 qpro_alone(void) { s32 style = qpro_style(); return style < 4 ? style & 1 : -1; }
/* The loader has a container: ours is dressed at once, one figure as the only player's */
void qpro_filled(u32 *entry)
{
    u8 part[QPRO_KINDS];
    s32 figure, kind, figures = entry[1] / QPRO_KINDS, first = figures == 1 && qpro_alone() > 0;
    if (entry[0x84] != QPRO_CONTAINER || !entry[0] || !qpro_there()) return;
    for (figure = 0; figure < figures && figure < QPRO_FIGURES; figure++) {
        for (kind = 0; kind < QPRO_KINDS; kind++) { part[kind] = qpro_wears(first + figure, kind); LOOP_PAD(); }
        qpro_dress(entry, figure, part);
        qpro_moves[figure].motion = qpro_moves[figure].tick = 0;
    }
}
/* a scene's list of containers with one of ours behind it, whose file is given */
static const s32 *list_with(const s32 *list, s32 container, const u32 *file)
{
    static s32 longer[32];
    u32 *entry = skin_word(SKIN_ENTRIES + container * 16);
    s32 i;
    entry[1] = file[0]; entry[2] = file[1];
    for (i = 0; i < 30 && list[i] != -1; i++) { longer[i] = list[i]; LOOP_PAD(); }
    longer[i] = container; longer[i + 1] = -1;
    return longer;
}
/* the container is for so many figures from now on; 0 = there are none */
static s32 qpro_file(s32 figures)
{
    const u32 *file = qpro_there() ? sdb.event->qpro->file[figures - 1] : 0;
    u32 *entry = skin_word(SKIN_ENTRIES + QPRO_CONTAINER * 16);
    if (!file || !file[1]) return 0;
    entry[1] = file[0]; entry[2] = file[1];
    return 1;
}
/* a scene's list of containers with the figures' behind it */
static const s32 *qpro_with(const s32 *list, s32 figures)
{
    const u32 *file = qpro_there() ? sdb.event->qpro->file[figures - 1] : 0;
    return file && file[1] ? list_with(list, QPRO_CONTAINER, file) : list;
}

static void qpro_play(s32 figure, s32 motion) { qpro_moves[figure].motion = motion; qpro_moves[figure].tick = 0; }

#ifdef QPRO_GAMES_DRAWING
/* The way back, if the packets below should make trouble: the game's own drawing of a turned sprite, upright and unsmoothed, so
 * up to 12 pixels off at the tip of a hand's picture */
static s32 qpro_length(s32 x, s32 y)
{
    s32 square = x * x + y * y, root = 0, bit = 1 << 14;
    for (; bit; bit >>= 1) { if ((root + bit) * (root + bit) <= square) root += bit; LOOP_PAD(); }
    return root;
}
static void qpro_quad(const u32 *entry, u32 sprite, const s32 *at, const short *box, u32 colour, s32 layer)
{
    const u16 *rect = (const u16 *)(unsigned long)(entry[0x85] + (sprite & 0xffff) * 8);
    s32 ux = at[2] - at[0], uy = at[3] - at[1], vx = at[4] - at[0], vy = at[5] - at[1], mirror = ux * vy < uy * vx, params[15], i, turn, n, d;
    (void)colour;
    if (mirror) { ux = -ux; uy = -uy; }
    n = uy < 0 ? -uy : uy; d = ux < 0 ? -ux : ux;
    turn = n <= d ? 57 * n * d / (d * d + n * n * 28 / 100 + 1) : 90 - 57 * n * d / (n * n + d * d * 28 / 100 + 1);
    if (ux < 0) turn = 180 - turn;
    if (uy < 0) turn = -turn;
    for (i = 0; i < 15; i++) { params[i] = 0; LOOP_PAD(); }
    params[0] = (at[2] + at[4]) / 32; params[1] = (at[3] + at[5]) / 32; params[2] = rect[2] / 2; params[3] = rect[3] / 2;
    params[4] = qpro_length(ux, uy) * 100 / (rect[2] * 16) * (mirror ? -1 : 1); params[5] = qpro_length(vx, vy) * 100 / (rect[3] * 16);
    params[6] = 100; params[8] = 2; params[10] = 1;
    for (i = 0; i < 4; i++) { ((short *)(params + 11))[i] = box[i] - (i > 1 ? box[i - 2] : 0); LOOP_PAD(); }
    params[13] = layer; params[14] = turn;
    ((void (*)(s32, u32, s32 *))0x135720)(sprite >> 16, sprite & 0xffff, params);
}
#else
/* a sprite (container << 16 | number, entry: that container) whose corners 0,0  w,0  0,h stand in 1/16 pixel at `at`, smoothed as the arcade does, cut to a box */
static void qpro_quad(const u32 *entry, u32 sprite, const s32 *at, const short *box, u32 colour, s32 layer)
{
    qpro_u64 *q = qpro_packet, z = QPRO_3D < layer ? 0 : (qpro_u64)0x13880 << 32, sheet;
    const u16 *rect;
    s32 i, x[4], y[4], u, v;
    BADGE_DRAW_AT(sprite, 0, 0, 100, 100, 0, 0, 100, 0, 2, 0, layer);
    if (qpro_packet == q) return;                     /* it is not there */
    rect = (const u16 *)(unsigned long)(entry[0x85] + (sprite & 0xffff) * 8);
    u = rect[0] << 4; v = (rect[1] & 1023) << 4;
    x[0] = at[0]; x[1] = at[2]; x[3] = at[4]; x[2] = at[2] + at[4] - at[0];
    y[0] = at[1]; y[1] = at[3]; y[3] = at[5]; y[2] = at[3] + at[5] - at[1];
    sheet = q[4];
    ((u32 *)q)[0] = 0x20000000 | 15;                            /* it goes on to the packet before it, as made */
    q[2] = (qpro_u64)0x10aac000 << 32 | 0x8000 | 14; q[3] = 0xe;     /* registers by their numbers; a fan with a picture, blended */
    q[4] = sheet; q[5] = 6;
    q[6] = 0x60; q[7] = 0x14;                                   /* between the picture's points */
    q[8] = (qpro_u64)(u32)box[0] | (qpro_u64)(u32)(box[2] - 1) << 16 | (qpro_u64)(u32)box[1] << 32 | (qpro_u64)(u32)(box[3] - 1) << 48; q[9] = 0x40;
    q[10] = (qpro_u64)0x3f800000 << 32 | colour; q[11] = 1;
    for (i = 0; i < 4; i++) {
        q[12 + 4 * i] = (u32)(u + (i == 1 || i == 2 ? rect[2] << 4 : 0)) | (qpro_u64)(u32)(v + (i > 1 ? rect[3] << 4 : 0)) << 16; q[13 + 4 * i] = 3;
        q[14 + 4 * i] = (u32)(x[i] + 0x6c00 - 8) | (qpro_u64)(u32)(y[i] + 0x7100 - 8) << 16 | z; q[15 + 4 * i] = 5;
        LOOP_PAD();
    }
    q[28] = 1; q[29] = 0x14; q[30] = (qpro_u64)0x01df0000 << 32 | 0x027f0000; q[31] = 0x40;          /* as the game's own drawing expects it */
    qpro_packet = q + 32;
}
#endif

#define QPRO_PLAIN 0x80808080u          /* a figure in its own colours */
/* a figure as it stands, of which only what lies in `cut` (left, top, right, bottom) is seen */
static void qpro_draw_in(const short *cut, s32 figure, s32 x, s32 y, s32 zoom, s32 mirror, u32 colour, s32 layer)
{
    static const u8 shown[QPRO_PICTURES] = { 1, 8, 10, 6, 13, 12, 9, QPRO_FACES, 2, 0, 11, 7 }, from[QPRO_MOTIONS] = { 0, 60, 90 };
    const u32 *entry = qpro_loaded();
    const short *corner;
    short box[4];
    s32 motion = qpro_moves[figure].motion, i, k, at[QPRO_CORNERS];
    if (!entry || figure * QPRO_KINDS >= (s32)entry[1]) return;
    corner = (const short *)(unsigned long)entry[0x86];                  /* what its animations' table would be */
    corner += (from[motion] + qpro_moves[figure].tick) * QPRO_PICTURES * QPRO_CORNERS;
    box[0] = x < cut[0] ? cut[0] : x; box[1] = y < cut[1] ? cut[1] : y;
    box[2] = x + QPRO_WIDTH * zoom / 100; box[3] = y + QPRO_HEIGHT * zoom / 100;
    if (box[2] > cut[2]) box[2] = cut[2];
    if (box[3] > cut[3]) box[3] = cut[3];
    if (box[0] < box[2] && box[1] < box[3]) for (i = QPRO_PICTURES - 1; i >= 0; i--) {          /* the first is in front */
        for (k = 0; k < QPRO_CORNERS; k++) {
            s32 value = corner[i * QPRO_CORNERS + k];
            if (mirror && !(k & 1)) value = QPRO_WIDTH * 16 - value;
            at[k] = (k & 1 ? y : x) * 16 + value * zoom / 100;
            LOOP_PAD();
        }
        qpro_quad(entry, QPRO_CONTAINER << 16 | (figure * QPRO_SPRITES + shown[i] + (shown[i] == QPRO_FACES ? motion : 0)), at, box, colour, layer);
        LOOP_PAD();
    }
}
static void qpro_goes_on(s32 figure)
{
    static const u8 frames[QPRO_MOTIONS] = { 60, 30, 10 };
    if (++qpro_moves[figure].tick >= frames[qpro_moves[figure].motion]) qpro_moves[figure].motion = qpro_moves[figure].tick = 0;
}
/* a figure's next frame. x, y: the upper left corner of its box; zoom in %; one behind the other stands behind it by its layer */
static void qpro_draw(s32 figure, s32 x, s32 y, s32 zoom, s32 mirror, u32 colour, s32 layer)
{
    static const short screen[4] = { 0, 0, 640, 480 };
    qpro_draw_in(screen, figure, x, y, zoom, mirror, colour, layer);
    qpro_goes_on(figure);
}
