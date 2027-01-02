/* LEGGENDARIA in place of the black ANOTHER, and the CN / HCN / MSS badges, in the game's own sprite containers.
 * Made at the launcher's build from the player's graphics and our art (badge_art.h, badges/make_badge_art.py): painted
 * over the old sprites, since PLAY beside a full-size sample bank has no memory for another sheet; song select, with
 * sprites of its own to add, gets one. Built on the PC by test_badges.c too. */
typedef struct { u16 w, h; const u32 *pal; const u8 *px; } art_t;
#include "badge_art.h"

enum { HUE_NONE, HUE_MAGENTA, HUE_RAMP, HUE_CLEAR };
typedef struct {
    u16 cont, sprite, count, from;     /* sprites replaced (`count` in a row; 0 = one added), and those they start from */
    u8 hue;
    const art_t *over;                 /* ours, drawn over it */
    int badge;                         /* 1.. = the runtime's badge */
} badge_t;

#define GEM 54                         /* song select's black ANOTHER gem; 58 = HARD, whose short word hides less of the bows */
#define GEM_BOWS 58
#define GEM_WORD_Y 39
static const badge_t badge_list[] = {
    { 0, 6, 1, 1, HUE_MAGENTA, 0, 0 }, { 0, 11, 1, 8, HUE_MAGENTA, 0, 0 }, { 0, 17, 1, 14, HUE_MAGENTA, 0, 0 }, /* its rows' edge, whole and halves */
    { 0, 7, 1, 7, HUE_CLEAR, 0, 0 }, { 0, 12, 1, 12, HUE_CLEAR, 0, 0 }, { 0, 18, 1, 18, HUE_CLEAR, 0, 0 },      /* the black one over it */
    { 0, 128, 12, 101, HUE_RAMP, 0, 0 },                /* the song wheel's levels, from ANOTHER's */
    { 2, 151, 1, 0, 0, &art_result, 0 }, { 2, 200, 1, 0, 0, &art_score, 0 },        /* stage result */
    { 183, 68, 1, 0, 0, &art_play, 0 },                 /* play */
    { 294, 101, 1, 0, 0, &art_training, 0 }, { 294, 102, 1, 0, 0, &art_training_off, 0 },
    { 294, 176, 1, 0, 0, &art_training_mode, 0 }, { 294, 177, 1, 0, 0, &art_training_lit, 0 },
    { 302, 11, 1, 0, 0, &art_card, 0 },                 /* stage card and options */
    { 302, 29, 12, 14, HUE_MAGENTA, 0, 0 },             /* the levels in the gems, from ANOTHER's */
    { 303, GEM, 1, GEM, HUE_MAGENTA, &art_badge, 0 },
    { 303, 33, 1, 30, HUE_MAGENTA, 0, 0 },              /* the glow and DECIDE? on the chosen gem, from ANOTHER's */
    { 303, 0, 0, 0, 0, &art_cn, 1 }, { 303, 0, 0, 0, 0, &art_hcn, 2 }, { 303, 0, 0, 0, 0, &art_mss, 3 },
    { 303, 0, 0, 0, 0, &art_ex, 4 },
    { 305, 82, 1, 0, 0, &art_records, 0 },
    { 306, 316, 1, 0, 0, &art_stats, 0 },
    { 306, 332, 1, 331, HUE_MAGENTA, &art_letter, 0 },  /* DP */
    { 306, 336, 1, 335, HUE_MAGENTA, &art_letter, 0 },  /* SP */
    { 312, 98, 1, 0, 0, &art_result, 0 },               /* course result */
    { 454, 195, 1, 0, 0, &art_stats, 0 },               /* rivals */
};
#define NBADGE (int)(sizeof badge_list / sizeof *badge_list)
static int badge_look;                 /* skin_t.menu_look: SIRIUS's song select comes with its own LEGGENDARIA */
static int badge_black;                /* SIRIUS PS2: EMPRESS's black ANOTHER stays */
static int badge_wanted(const badge_t *b, int cont, int sheet)
{
    if (badge_black && !b->badge) return 0;
    return b->cont == cont && (cont == 303 && b->over) == sheet && !(badge_look && cont == 303 && !b->badge);
}

static u32 rgba(int r, int g, int b, u32 a) { return r | g << 8 | b << 16 | a << 24; }

/* reds and pinks to magenta, greys kept */
static u32 to_magenta(u32 c)
{
    int r = c & 255, g = c >> 8 & 255, b = c >> 16 & 255;
    int hi = r > g ? r > b ? r : b : g > b ? g : b, lo = r < g ? r < b ? r : b : g < b ? g : b;
    return (hi - lo) * 6 > hi ? rgba(hi, lo, hi, c >> 24) : c;
}

static int light(u32 c) { return ((c & 255) * 77 + (c >> 8 & 255) * 150 + (c >> 16 & 255) * 29) >> 8; }

/* by brightness, so the bevel stays: black, magenta (255, 21, 255), near white */
static u32 ramp(u32 c, int most)
{
    static const u8 stop[6][4] = { { 0, 0, 0, 0 }, { 46, 96, 0, 96 }, { 107, 214, 0, 214 }, { 158, 255, 21, 255 },
                                   { 209, 255, 140, 255 }, { 255, 255, 238, 255 } };
    int t = light(c) * 255 / most, k = 0, v[3], i;
    while (k < 4 && t > stop[k + 1][0]) k++;
    for (i = 0; i < 3; i++)
        v[i] = stop[k][i + 1] + (stop[k + 1][i + 1] - stop[k][i + 1]) * (t - stop[k][0]) / (stop[k + 1][0] - stop[k][0]);
    return rgba(v[0], v[1], v[2], c >> 24);
}

/* the gem: 76 wide for the longer word, the bows beside it from GEM_BOWS */
static u32 *badge_gem(const u8 *data, int len, u32 *px, int *w, int h)
{
    int bw, bh, x, y;
    u32 *bows = cont_sprite_rgba(data, len, GEM_BOWS, &bw, &bh), *out = calloc(76 * h, 4);
    for (y = 0; bows && out && y < h; y++)
        for (x = 0; x < *w && x < 73; x++) {
            if (y < GEM_WORD_Y) out[y * 76 + x + 3] = px[y * *w + x];
            else if (y < bh && x < bw && (x < 13 || x > 56)) out[y * 76 + x + 3] = bows[y * bw + x];
        }
    free(bows);
    if (!bows) { free(out); out = 0; }
    *w = 76;
    return out;
}

static u32 *badge_image(const u8 *data, int len, const badge_t *b, int k, int *w, int *h)
{
    u32 *px;
    int i, most = 1;
    if (b->hue) {
        if (!(px = cont_sprite_rgba(data, len, b->from + k, w, h))) return 0;
        for (i = 0; i < *w * *h; i++) if (px[i] >> 24 && light(px[i]) > most) most = light(px[i]);
        for (i = 0; i < *w * *h; i++) px[i] = b->hue == HUE_CLEAR ? 0 : b->hue == HUE_RAMP ? ramp(px[i], most) : to_magenta(px[i]);
        if (b->cont == 303 && b->sprite == GEM) {
            u32 *gem = badge_gem(data, len, px, w, *h);
            free(px);
            if (!(px = gem)) return 0;
        }
    } else if (b->count) {                                                 /* a later arcade's word has a larger picture: in its middle */
        if (!(px = cont_sprite_rgba(data, len, b->sprite + k, w, h))) return 0;
        memset(px, 0, *w * *h * 4);
    } else {
        *w = b->over->w; *h = b->over->h;
        if (!(px = calloc(*w * *h, 4))) return 0;
    }
    if (b->over && (*w < b->over->w || *h < b->over->h)) { free(px); return 0; }
    for (i = 0; b->over && i < b->over->w * b->over->h; i++) {
        u32 c = b->over->pal[b->over->px[i]];
        if (c >> 24) px[(i / b->over->w + (*h - b->over->h) / 2) * *w + i % b->over->w + (*w - b->over->w) / 2] = c;
    }
    return px;
}

/* a colour's entry in the palette all sprites added to one container share: its own while there is room, else the
 * nearest */
static int badge_colour(u32 *pal, int *n, u32 c)
{
    int i, best = 0;
    u32 least = ~0u;
    if (!(c >> 24)) return 0;
    for (i = 1; i < *n; i++) if (pal[i] == c) return i;
    if (*n < 256) { pal[*n] = c; return (*n)++; }
    for (i = 1; i < 256; i++) {
        int r = (int)(pal[i] & 255) - (int)(c & 255), g = (int)(pal[i] >> 8 & 255) - (int)(c >> 8 & 255);
        int b = (int)(pal[i] >> 16 & 255) - (int)(c >> 16 & 255), a = (int)(pal[i] >> 24) - (int)(c >> 24);
        u32 d = r * r + g * g + b * b + a * a * 4;
        if (d < least) { least = d; best = i; }
    }
    return best;
}

/* song select (303): the difficulty gems of the N / H / A layout, moved left for a fourth (songdb.h SLOT_SHIFT) */
static void badge_slots(u8 *meta, int len)
{
    int records = 0x10 + 4 * (meta[2] | meta[3] << 8), table = *(int *)(meta + 12), anims = meta[4] | meta[5] << 8, a;
    for (a = 0; a < anims; a++) {
        int at = *(int *)(meta + table + 4 * a);
        for (; at >= records && at + 36 <= len; at += 36) {
            u16 *r = (u16 *)(meta + at);
            int key = *(int *)(r + 10), from = r[1] == 0x37 ? 228 : 153;
            if (r[1] == 0xffff) break;
            if (r[0] || (r[1] != 0x37 && r[1] != 0x38) || key < records) continue;
            for (; key + 8 <= len; key += 8) {                             /* tick, x, y, ? .. tick 0xffff */
                short *pos = (short *)(meta + key);
                if (pos[0] == -1) break;
                if (pos[1] == from && pos[2] == 288) pos[1] -= SLOT_SHIFT;
            }
        }
    }
}

/* one container with its sprites on a sheet of their own or painted over the old ones (malloc'd, 0 on failure) */
static u8 *badge_sprites(const u8 *data, int len, int cont, int sheet, u32 *handle, int *outlen, char *err, int errlen)
{
    static spr_t s[32];
    static u32 pal[256], stored[256];
    static u8 which[32];
    int i, k, j, n = 0, colours = 1, w, h, bad = 0;
    u8 *out = 0;
    memset(s, 0, sizeof s); memset(pal, 0, sizeof pal);
    for (i = 0; i < NBADGE; i++)
        for (k = 0; badge_wanted(&badge_list[i], cont, sheet) && k < (badge_list[i].count ? badge_list[i].count : 1); k++) {
            u32 *px = badge_image(data, len, &badge_list[i], k, &w, &h);
            u8 *index = px ? malloc(w * h) : 0;
            if (!index) { free(px); bad = 1; break; }
            for (j = 0; j < w * h; j++) index[j] = badge_colour(pal, &colours, px[j]);
            free(px);
            s[n].w = w; s[n].h = h; s[n].px = index; s[n].pal = (const u8 *)stored;
            s[n].replace = badge_list[i].count ? badge_list[i].sprite + k + 1 : 0;
            which[n++] = badge_list[i].badge;
        }
    for (i = 0; i < 256; i++) stored[i ^ (((i >> 3 ^ i >> 4) & 1) * 0x18)] = pal[i];          /* CSM1 */
    if (bad) snprintf(err, errlen, "a sprite is missing");
    else out = sheet ? cont_replace(data, len, cont, s, n, badge_look ? 0 : badge_slots, outlen, err, errlen)
                     : cont_paint(data, len, s, n, outlen, err, errlen);
    for (i = 0; i < n; i++) {
        if (out && which[i]) handle[which[i]] = s[i].handle;
        free((void *)s[i].px);
    }
    return out;
}

/* handle[1..4] = the runtime's badges */
static u8 *badge_container(const u8 *data, int len, int cont, u32 *handle, int *outlen, char *err, int errlen)
{
    if (badge_look && cont == 303) return badge_sprites(data, len, cont, 1, handle, outlen, err, errlen);
    u8 *painted = badge_sprites(data, len, cont, 0, handle, outlen, err, errlen), *out;
    if (!painted || cont != 303) return painted;
    out = badge_sprites(painted, *outlen, cont, 1, handle, outlen, err, errlen);
    free(painted);
    return out;
}
