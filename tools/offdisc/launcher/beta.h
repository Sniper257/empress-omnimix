/* A beta Builder's mark (release/builder_core.py beta_mark): two lines of plain rectangles at the foot of the title screen. They
 * are one packet of the game's drawing lists, made here; songdb.S beta_hook puts it into each frame of that screen. */
#include "../boot_text_font.h"
#define BETA_FILE "skins/beta.txt"
#define BETA_NAME 20
#define BETA_SIZE 2                     /* pixels to a dot of the lettering, 6 x 8 dots to a letter */
#define BETA_LIST 0x10034000            /* a tag's upper word: opaque sprites */
#define BETA_AT(x, y) ((u32)((x) + 0x6c0) * 16 - 8 | ((u32)((y) + 0x710) * 16 - 8) << 16)

/* a letter as the longest runs of dots, each a rectangle `edge` pixels larger on all sides; 0 = only counted */
static u32 beta_letter(int c, int x, int y, int edge, u32 *to)
{
    u8 left[8];
    u32 n = 0;
    memcpy(left, bt_text_font + (c - 32) * 8, 8);
    for (int r = 0; r < 8; r++) for (int j = 0; j < 8; j++) {
        int across = 0, down = 0, w, h;
        while (j + across < 8 && left[r] & 0x80 >> (j + across)) across++;
        while (r + down < 8 && left[r + down] & 0x80 >> j) down++;
        if (!across) continue;
        w = across >= down ? across : 1; h = across >= down ? 1 : down;
        for (int k = 0; k < h; k++) left[r + k] &= ~((0xff00 >> w & 0xff) >> j);
        if (to) {
            to[0] = BETA_AT(x + j * BETA_SIZE - edge, y + r * BETA_SIZE - edge);
            to[2] = BETA_AT(x + (j + w) * BETA_SIZE + edge, y + (r + h) * BETA_SIZE + edge);
            to[1] = to[3] = 0x13880;    /* the game's depth for what is in front */
            to += 4;
        }
        n++;
    }
    return n;
}

static u32 beta_lines(const char *const line[2], int edge, u32 *to)
{
    u32 n = 0;
    for (int i = 0; i < 2; i++) {
        int x = 320 - (int)strlen(line[i]) * 3 * BETA_SIZE;
        for (const char *c = line[i]; *c; c++, x += 6 * BETA_SIZE) n += beta_letter(*c, x, 424 + i * 18, edge, to ? to + 4 * n : 0);
    }
    return n;
}

static int beta_build(void)
{
    static const u32 colour[2] = { 0x80000000, 0x801010ff };
    char name[12 + BETA_NAME + 1] = "BETA COPY: ";
    const char *const line[2] = { "THIS IS BETA SOFTWARE, DO NOT DISTRIBUTE", name };
    int len = 0;
    u32 n, *p, at = 11;
    char *file = fsize(BETA_FILE) > 0 ? slurp(BETA_FILE, &len) : 0;
    sdb->beta = 0;
    if (!file) return 0;
    for (int i = 0; i < len && file[i] != '\n' && at < 11 + BETA_NAME; i++)
        if (file[i] >= 32 && file[i] < 127) name[at++] = file[i] >= 'a' && file[i] <= 'z' ? file[i] - 32 : file[i];
    name[at > 11 ? at : 0] = 0;
    free(file);
    n = beta_lines(line, 0, 0);
    if (!(p = sdb->beta = tab_alloc((1 + 2 * (3 + n)) * 16))) return -1;
    p[0] = 0x20000000 | 2 * (3 + n);    /* the address of the packet behind it follows */
    p += 4;
    for (int i = 0; i < 2; i++) {       /* the black edges, then the letters */
        p[0] = 0x8001; p[1] = BETA_LIST; p[2] = 14;
        p[4] = colour[i]; p[5] = 1; p[6] = 1;
        p[8] = 0x8000 | n; p[9] = 0x24000000; p[10] = 0x55;
        p += 12;
        p += 4 * beta_lines(line, !i, p);
    }
    return 0;
}
