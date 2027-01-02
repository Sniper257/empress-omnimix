/* The switch for all that shows a rival (songdb.h OMNIMIX_RIVAL): RIVAL is out of mode select (modes.h), its folders are out of song select
 * (folder_build), and the game finds none, neither on the card nor on the disc, so that no window, graph, list or result has one (rivals.c).
 * The score graph against the own best and the pacemakers stay. */
static int rivals_build(void)
{
    static const u32 none[][3] = {
        { 0x178360, 0x00a41821, 0x03e00008 }, { 0x178364, 0x3c020009, 0x0000102d },         /* there is a rival n: of the card */
        { 0x178100, 0x00a41821, 0x03e00008 }, { 0x178104, 0x3c020009, 0x0000102d },         /* .. of the disc */
        { 0x166e1c, 0x18400003, 0x24010003 }, { 0x166e20, 0x00000000, 0x00221023 }, { 0x166e28, 0x2442ffff, 0 },     /* MUSIC RECORDS: from one of two views to the other */
        { 0x167134, 0x0000102d, 0x24020001 } };
    int errs = 0;
    skin->rivals = home || OMNIMIX_RIVAL;
    for (u32 i = 0; !skin->rivals && i < sizeof none / sizeof *none; i++) errs += apply_word(none[i][0], none[i][1], none[i][2], "rivals");
    return errs;
}
