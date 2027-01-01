/* Lines on the title screen (release/builder_core.py title_marks): the build at the top left with an arcade's own menus, where
 * SIRIUS's and Resort Anthem's (1004e030) have their date code, and a beta Builder's mark at the foot. They are plain rectangles in
 * one packet of the game's drawing lists, made here; songdb.S title_marks_hook puts it into each frame of that screen. */
#include "../boot_text_font.h"
#define BETA_FILE "skins/beta.txt"
#define BUILD_FILE "skins/build.txt"
#define MARK_LETTERS 24
#define MARK_LIST 0x10034000            /* a tag's upper word: opaque sprites */
#define MARK_AT(x, y) ((u32)((x) + 0x6c0) * 16 - 8 | ((u32)((y) + 0x710) * 16 - 8) << 16)

/* the arcade's date code, letters of 8 x 10 pixels: what a build's number and date have */
static const char build_letters[] = "0123456789ABCDEFT:";
static const u8 build_font[][10] = {
    { 0x7e, 0xff, 0xcf, 0xcf, 0xcb, 0xd3, 0xf3, 0xf3, 0xff, 0x7e }, { 0x3c, 0x3c, 0x0c, 0x0c, 0x0c, 0x0c, 0x0c, 0x0c, 0x0c, 0x0c },
    { 0xfe, 0xff, 0x03, 0x03, 0x7f, 0xfe, 0xc0, 0xc0, 0xff, 0xff }, { 0xfe, 0xff, 0x03, 0x03, 0x7f, 0x7f, 0x03, 0x03, 0xff, 0xfe },
    { 0xc3, 0xc3, 0xc3, 0xc3, 0xc3, 0xff, 0x7f, 0x03, 0x03, 0x03 }, { 0xff, 0xff, 0xc0, 0xc0, 0xfe, 0xff, 0x03, 0x03, 0xff, 0xfe },
    { 0x7f, 0xff, 0xc0, 0xc0, 0xfe, 0xff, 0xc3, 0xc3, 0xff, 0x7e }, { 0xfe, 0xff, 0xc3, 0x03, 0x03, 0x03, 0x03, 0x03, 0x03, 0x03 },
    { 0x7e, 0xff, 0xc3, 0xc3, 0x7e, 0xff, 0xc3, 0xc3, 0xff, 0x7e }, { 0x7e, 0xff, 0xc3, 0xc3, 0xff, 0x7f, 0x03, 0x03, 0xff, 0xfe },
    { 0x7e, 0xff, 0xc3, 0xc3, 0xff, 0xff, 0xc3, 0xc3, 0xc3, 0xc3 }, { 0xfe, 0xff, 0xc3, 0xc3, 0xfe, 0xff, 0xc3, 0xc3, 0xff, 0xfe },
    { 0x7f, 0xff, 0xc0, 0xc0, 0xc0, 0xc0, 0xc0, 0xc0, 0xff, 0x7f }, { 0xfe, 0xff, 0xc3, 0xc3, 0xc3, 0xc3, 0xc3, 0xc3, 0xff, 0xfe },
    { 0xff, 0xff, 0xc0, 0xc0, 0xfc, 0xfc, 0xc0, 0xc0, 0xff, 0xff }, { 0xff, 0xff, 0xc0, 0xc0, 0xfc, 0xfc, 0xc0, 0xc0, 0xc0, 0xc0 },
    { 0xff, 0xff, 0x18, 0x18, 0x18, 0x18, 0x18, 0x18, 0x18, 0x18 },
    { 0x00, 0x18, 0x18, 0x00, 0x00, 0x00, 0x00, 0x18, 0x18, 0x00 } };

struct mark { const char *text; int x, y, step, dot, rows; u32 colour; };       /* step from letter to letter, dot: pixels to one */

static const u8 *mark_glyph(const struct mark *m, int c)
{
    const char *at = m->rows == 10 ? strchr(build_letters, c) : 0;
    return m->rows == 8 ? bt_text_font + (c - 32) * 8 : at && c ? build_font[at - build_letters] : 0;
}

/* a letter as the longest runs of dots, each a rectangle `edge` pixels larger on all sides; without `to` only counted */
static u32 mark_letter(const struct mark *m, int c, int x, int edge, u32 *to)
{
    const u8 *glyph = mark_glyph(m, c);
    u8 left[10];
    u32 n = 0;
    if (!glyph) return 0;
    memcpy(left, glyph, m->rows);
    for (int r = 0; r < m->rows; r++) for (int j = 0; j < 8; j++) {
        int across = 0, down = 0, w, h;
        while (j + across < 8 && left[r] & 0x80 >> (j + across)) across++;
        while (r + down < m->rows && left[r + down] & 0x80 >> j) down++;
        if (!across) continue;
        w = across >= down ? across : 1; h = across >= down ? 1 : down;
        for (int k = 0; k < h; k++) left[r + k] &= ~((0xff00 >> w & 0xff) >> j);
        if (to) {
            to[0] = MARK_AT(x + j * m->dot - edge, m->y + r * m->dot - edge);
            to[2] = MARK_AT(x + (j + w) * m->dot + edge, m->y + (r + h) * m->dot + edge);
            to[1] = to[3] = 0x13880;    /* the game's depth for what is in front */
            to += 4;
        }
        n++;
    }
    return n;
}

static u32 mark_line(const struct mark *m, int edge, u32 *to)
{
    u32 n = 0;
    int x = m->x;
    for (const char *c = m->text; *c; c++, x += m->step) n += mark_letter(m, *c, x, edge, to ? to + 4 * n : 0);
    return n;
}

/* a file's first line in capitals; whether the file has anything */
static int mark_text(const char *path, char *to)
{
    int len = 0, at = 0;
    char *file = fsize(path) > 0 ? slurp(path, &len) : 0;
    if (!file) return 0;
    for (int i = 0; i < len && file[i] != '\n' && at < MARK_LETTERS; i++)
        if (file[i] >= 32 && file[i] < 127) to[at++] = file[i] >= 'a' && file[i] <= 'z' ? file[i] - 32 : file[i];
    to[at] = 0;
    free(file);
    return 1;
}

static int title_marks(void)
{
    char build[MARK_LETTERS + 1], name[11 + MARK_LETTERS + 1] = "BETA COPY: ";
    struct mark marks[3];
    u32 n[3], count = 0, all = 0, *p;
    sdb->title_marks = 0;
    if (look_whole() && mark_text(BUILD_FILE, build)) marks[count++] = (struct mark){ build, 27, 18, 10, 1, 10, 0x80ffffff };
    if (mark_text(BETA_FILE, name + 11)) {
        const char *line[2] = { "THIS IS BETA SOFTWARE, DO NOT DISTRIBUTE", name[11] ? name : "" };
        for (int i = 0; i < 2; i++) marks[count++] = (struct mark){ line[i], 320 - (int)strlen(line[i]) * 6, 424 + i * 18, 12, 2, 8, 0x801010ff };
    }
    for (u32 i = 0; i < count; i++) {
        n[i] = mark_line(marks + i, 0, 0);
        if (n[i]) all += 2 * (3 + n[i]);
    }
    if (!all) return 0;
    if (!(p = sdb->title_marks = tab_alloc((1 + all) * 16))) return -1;
    p[0] = 0x20000000 | all;            /* the address of the packet behind it follows */
    p += 4;
    for (u32 i = 0; i < count; i++) for (int edge = 1; edge >= 0 && n[i]; edge--) {     /* the black edges, then the letters */
        p[0] = 0x8001; p[1] = MARK_LIST; p[2] = 14;
        p[4] = edge ? 0x80000000 : marks[i].colour; p[5] = 1; p[6] = 1;
        p[8] = 0x8000 | n[i]; p[9] = 0x24000000; p[10] = 0x55;
        p += 12;
        p += 4 * mark_line(marks + i, edge, p);
    }
    return 0;
}
