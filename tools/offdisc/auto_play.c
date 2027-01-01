/* The code AUTO (DEMO; event.c): AUTO PLAY plays every song and its results count as the player's own. The play engine and the holds
 * read the game's own flags; whatever else asks whether AUTO PLAY played hears no. TRAINING and the title screen's demo, which
 * set the flags themselves, keep theirs. Until the game is started anew or the code is entered again. */
#ifndef AUTO_PLAY_TEST
#define auto_flags (*(volatile u8 *)0x2ad440)       /* bit 0 1P, bit 1 2P */
#endif
static u32 auto_code, auto_ours;

/* a song begins, after the game has cleared the flags */
static void auto_begin(void)
{
    if (!auto_code || auto_flags) return;
    auto_flags = 3; auto_ours = 1;
}
/* 0x1eae10, 0x1eade0, 0x1eae00 */
void auto_set(s32 side, s32 on)
{
    u32 flags = auto_ours ? 0 : auto_flags;
    auto_ours = 0;
    auto_flags = on ? flags | 1u << side : flags & ~(1u << side);
}
s32 auto_played(s32 side) { return !auto_ours && auto_flags >> side & 1; }
s32 auto_any(void) { return !auto_ours && auto_flags; }
/* .. where the lights of the keys ask */
s32 auto_keys(s32 side) { return auto_flags >> side & 1; }
