/* The heading of ReMOD v0.5.3's box under song select's option windows as SIRIUS letters the box beside it: white with a soft
 * navy edge and nothing behind, where ReMOD has it on its own bar (option_box in select_badges.c lays it on the arcade's).
 * The colours are those that only ReMOD's bar, frame and picture have, which are not drawn then. */
#define RH_SHEET 0xd0000u                       /* its two sheets of 256 x 128, one after the other */
#define RH_COLOURS 0xe0000u
#define RH_PLACE 0xe1c40u                       /* the heading's x, y, width, height */
#define RH_X 115
#define RH_Y 49
#define RH_W 76
#define RH_H 20
#define RH_STEPS 8                              /* of white in the navy, and of all that in what is behind */

static int rh_inside(int x, int y, int left, int top, int w, int h) { return x >= left && x < left + w && y >= top && y < top + h; }

static int remod_heading(void)
{
    static const u8 near_[3][3] = { { 0, 110, 22 }, { 110, 55, 14 }, { 22, 14, 6 } };        /* of 255: the edge by dx, dy */
    static const u8 navy[3] = { 19, 52, 101 };
    u8 *sheet = (u8 *)W(RH_SHEET), *colours = (u8 *)W(RH_COLOURS), used[256] = { 0 }, free_[RH_STEPS * RH_STEPS], white[RH_H][RH_W];
    int x, y, i, n = 0;
    if (*W(RH_PLACE) != (RH_Y << 16 | RH_X) || *W(RH_PLACE + 4) != (RH_H << 16 | RH_W)) return 0;
#define RH_PIXEL(x, y) sheet[((y) >> 7) * 0x8000 + swz8(x, (y) & 127, 256)]
#define RH_COLOUR(i) (colours + 4 * (((i) & 0xe7) | ((i) & 8) << 1 | ((i) & 16) >> 1))
    for (y = 0; y < 256; y++)
        for (x = 0; x < 256; x++)
            if (!rh_inside(x, y, RH_X, RH_Y, RH_W, RH_H) && !rh_inside(x, y, 235, 1, 21, 85) && !rh_inside(x, y, 1, 129, 85, 85)) used[RH_PIXEL(x, y)] = 1;
    for (i = 0; i < 256 && n < (int)sizeof free_; i++) if (!used[i]) free_[n++] = i;
    if (n < (int)sizeof free_) return 0;
    for (y = 0; y < RH_H; y++) {
        int bar = RH_COLOUR(RH_PIXEL(RH_X, RH_Y + y))[1];
        for (x = 0; x < RH_W; x++) {
            int v = RH_COLOUR(RH_PIXEL(RH_X + x, RH_Y + y))[1] - bar;
            v = v * 420 / (255 - bar);                          /* as heavy as the arcade's */
            white[y][x] = v < 0 ? 0 : v > 255 ? 255 : v;
        }
    }
    for (y = 0; y < RH_H; y++)
        for (x = 0; x < RH_W; x++) {
            int own = white[y][x], edge = 0, all;
            for (int dy = -2; dy <= 2; dy++)
                for (int dx = -2; dx <= 2; dx++)
                    if (rh_inside(x + dx, y + dy, 0, 0, RH_W, RH_H)) edge += white[y + dy][x + dx] * near_[abs(dy)][abs(dx)] / 255;
            all = own + (255 - own) * (edge > 255 ? 255 : edge) / 255;
            RH_PIXEL(RH_X + x, RH_Y + y) = free_[(all ? (own * 255 / all * (RH_STEPS - 1) + 127) / 255 : 0) * RH_STEPS + (all * (RH_STEPS - 1) + 127) / 255];
        }
    for (i = 0; i < n; i++) {
        u8 *c = RH_COLOUR(free_[i]);
        int share = i / RH_STEPS, all = i % RH_STEPS, dark = all < 2 ? all : 2;       /* black where it fades out */
        for (int k = 0; k < 3; k++) c[k] = navy[k] * dark / 2 * (RH_STEPS - 1 - share) / (RH_STEPS - 1) + 255 * share / (RH_STEPS - 1);
        c[3] = 128 * all / (RH_STEPS - 1);
    }
#undef RH_PIXEL
#undef RH_COLOUR
    return 1;
}
