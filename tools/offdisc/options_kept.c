/* BEGINNER and TUTORIAL set all options of SINGLE anew as they begin, and TRAINING's are its own: whatever they do, the player
 * has the options from before again once they are left. */
#ifndef OPTIONS_KEPT_TEST
#define options_of_player ((u32 *)(*(u8 **)0x7945b8 + 4))       /* four pairs of players, by play style */
#define flow_kind(save, kind) (((void (*)(u8 *, s32))0x1d8600)(save, kind))
#define flow_styles() (((u8 *(*)(void))0x1686f0)())
#define flow_end(flow) (((void (*)(u8 *))0x172b00)(flow))
#endif
#define OPTIONS_WORDS (4 * 2 * 0x38 / 4)
static u32 options_kept[OPTIONS_WORDS], options_to_come;

static void options_copy(u32 *to, const u32 *from)
{
    for (u32 i = 0; i < OPTIONS_WORDS; i++) { to[i] = from[i]; LOOP_PAD(); }
}
/* the first call of TRAINING's flow, which then takes back most options of every play style, 0x1686f0 */
u8 *options_keep_all(void)
{
    options_copy(options_kept, options_of_player);
    options_to_come = 1;
    return flow_styles();
}
/* .. and the 0x1d8600 of the two others, before they change anything */
void options_keep(u8 *save, s32 kind)
{
    options_keep_all();
    flow_kind(save, kind);
}
/* .. and the 0x172b00 they end with */
void options_back(u8 *flow)
{
    if (options_to_come) options_copy(options_of_player, options_kept);
    options_to_come = 0;
    flow_end(flow);
}

/* ACCURACY MODE: an option that it takes away acts as its neighbour and is there again without the mode, unless another is chosen meanwhile:
 * a bit beside the player's options says so. EX-HARD's and ASSIST EASY's are ReMOD's own in +0x37, which has the two kept as HARD and EASY
 * with them; its others there, +0x34 and +0x36 are its option page's. R-RANDOM's is ours, in +0x35, which nothing else has.
 * All that asks for the options of a play style goes through 0x198b30, whose answer comes here. */
enum { KEPT_RANDOM = 1, KEPT_EASY = 5, KEPT_HARD = 6, KEPT_OURS = 0x35, KEPT_REMOD = 0x37, KEPT_PLAYER = 14 };
u32 *options_block(u32 *o)
{
    static const struct { u8 word, more, at, bit; u32 section; } kept[] = {
        { KEPT_RANDOM, 5, KEPT_OURS, 1, RM_RRAN }, { KEPT_EASY, 2, KEPT_REMOD, 1, RM_ASSIST }, { KEPT_HARD, 3, KEPT_REMOD, 2, RM_EXHARD } };
    for (u32 *player = o; skin.home_game && player < o + 2 * KEPT_PLAYER; player += KEPT_PLAYER) {
        for (u32 i = 0; i < sizeof kept / sizeof *kept; i++) {
            u32 *now = player + kept[i].word, bit = kept[i].bit;
            u8 *bits = (u8 *)player + kept[i].at;
            LOOP_PAD();
            if (!RM_ACTIVE(kept[i].section)) {
                if (*now == kept[i].more) { *now = 1; *bits |= bit; }
                else if (*now != 1) *bits &= ~bit;
            } else if (kept[i].at == KEPT_OURS && *bits & bit) {
                if (*now == 1) *now = kept[i].more;
                *bits &= ~bit;
            }
        }
    }
    return o;
}
