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
