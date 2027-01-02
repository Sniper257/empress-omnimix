/* Mode select's rows: the one list of the modes each game has. Without one of them the game counts to as many rows less, and its table
 * of what a mode shows goes by the rows; where it asks which mode was chosen the runtime tells it (select_badges.c). */
static const u16 MODES_OF[] = {         /* by home_game: OMNIMIX, then the PS2 games */
    1 << MODE_BEGINNER | 1 << MODE_FREE | 1 << MODE_TRAINING | 1 << MODE_STATISTICS | 1 << MODE_OPTIONS | 1 << MODE_CUSTOMIZE | OMNIMIX_RIVAL << MODE_RIVAL | 1 << MODE_SAVE,
    (1 << MODES) - 1 - (1 << MODE_RIVAL), (1 << MODES) - 1 - (1 << MODE_RIVAL), (1 << MODES) - 1 - (1 << MODE_RIVAL),
};
#define MODE_TABLE 0x25c3e0u            /* eight words a mode */
#define MODE_CURSOR 0x2acc80u           /* the first time: .., the list's first row, the chosen one after that */
static int modes_build(void)
{
    /* the words that count: 13, or 12, 19 and 20 for the row before, the last in view and the next */
    static const u32 COUNT[] = {
        0x157e40, 0x157ec4, 0x157ef8, 0x157f2c, 0x157f80, 0x157fe4, 0x157ff4, 0x158018, 0x15802c, 0x158050, 0x158064, 0x158088, 0x15809c, 0x1580c0, 0x1580d4,
        0x1580f8, 0x15810c, 0x158130, 0x158144, 0x158168, 0x15817c, 0x1581a0, 0x1581b4, 0x158784, 0x158814, 0x15a3ac, 0x15a3fc, 0x15a44c, 0x15a454, 0x15a478,
        0x15a494, 0x15a4a4, 0x15a4c4, 0x15a5b4, 0x15a614, 0x15a61c, 0x15a640, 0x15ac6c, 0x15ac7c, 0x15aca0, 0x15ad20, 0x15ad40, 0x15ae70, 0x15ae80 };
    static const struct { u32 at, was; u8 mode; } NUMBER[] = {{ 0x158a9c, 0x24020002, MODE_CLASS }, { 0x158aa8, 0x24020006, MODE_TRAINING }},        /* not with five keys */
        LIT[] = {{ 0x159ba4, 0xac43c4d4, MODE_GALLERY }, { 0x159bb0, 0xac43c4d4, MODE_GALLERY }, { 0x159bd4, 0xac43c534, MODE_CUSTOMIZE }, { 0x159be0, 0xac43c534, MODE_CUSTOMIZE }};      /* something new in it */
    u32 own[MODES][8], i, n = 0;
    u8 row[MODES + 1];
    int errs = 0;
    memset(row, 0x7f, sizeof row);
    memset(skin->modes, 0, sizeof skin->modes);
    for (i = 0; i < MODES; i++) {
        if (MODES_OF[home_game] >> i & 1) { row[i] = n; skin->modes[n++] = i; }
        if (i == MODE_BEGINNER && home && sdb->event && sdb->event->party.file[0][1]) { row[MODE_PARTY] = n; skin->modes[n++] = MODE_PARTY; }
    }
    skin->modes[sizeof skin->modes - 1] = n;
    memcpy(own, W(MODE_TABLE), sizeof own);
    for (i = 0; i < n; i++) memcpy(W(MODE_TABLE + i * sizeof own[0]), own[skin->modes[i] == MODE_PARTY ? MODE_BEGINNER : skin->modes[i]], sizeof own[0]);
    for (i = 0; i < sizeof COUNT / sizeof *COUNT; i++) errs += apply_word(COUNT[i], *W(COUNT[i]), *W(COUNT[i]) - (MODES - n), "modes");
    for (i = 0; i < sizeof NUMBER / sizeof *NUMBER; i++) errs += apply_word(NUMBER[i].at, NUMBER[i].was, 0x24020000u | row[NUMBER[i].mode], "modes");
    for (i = 0; i < sizeof LIT / sizeof *LIT; i++)
        errs += apply_word(LIT[i].at, LIT[i].was, row[LIT[i].mode] < n ? 0xac430000u | ((MODE_TABLE + row[LIT[i].mode] * sizeof own[0] + 0x14) & 0xffff) : 0, "modes");
    if (row[MODE_STANDARD] >= n) { W(MODE_CURSOR)[0] = row[MODE_FREE]; W(MODE_CURSOR)[1] = (row[MODE_FREE] + n - 1) % n; }
    return errs;
}
