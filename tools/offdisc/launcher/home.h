/* The arcades that can be played as a PS2 game of their own: their look, song folder, narrator and save. launcher.cfg
 * `menus <name>` chooses one; `home` is 0 in OMNIMIX. Its files are the look's, skins/menus/<look>/ (home_path). */
struct home {
    const char *name, *config;          /* in Skin settings and in launcher.cfg */
    int look;                           /* of LOOK_NAME */
    int voices;                         /* its variant in voices/voices.txt */
    const char *style;                  /* the folder of its own songs, songs/<style> */
    const char *save;                   /* on the memory card. A number that no real game has */
    const char *title;                  /* there, for "16 EMPRESS": full width, no longer than that */
    u32 accurate;                       /* what ACCURACY MODE takes away, songdb.h AC_*: what neither EMPRESS nor this arcade has */
};
#define NEVER_THERE (RM_DETAIL | RM_RRAN | RM_ASSIST | AC_LANE | AC_COUNTS)
static const struct home HOMES[] = {
    { "SIRIUS PS2", "sirius_ps2", 1, 3, "sirius", "BISLPM-57317SIRIUS", "\x82\x50\x82\x56\x81\x40\x82\x72\x82\x68\x82\x71\x82\x68\x82\x74\x82\x72", NEVER_THERE | RM_EXHARD | AC_NOTES },
    { "RESORT ANTHEM PS2", "resort_anthem_ps2", 2, 4, "resort_anthem", "BISLPM-57318RESORT", "\x82\x50\x82\x57\x81\x40\x82\x71\x82\x64\x82\x72\x82\x6e\x82\x71\x82\x73", NEVER_THERE | RM_EXHARD | AC_NOTES },
    { "LINCLE PS2", "lincle_ps2", 3, 5, "lincle", "BISLPM-57319LINCLE", "\x82\x50\x82\x58\x81\x40\x82\x6b\x82\x68\x82\x6d\x82\x62\x82\x6b\x82\x64", NEVER_THERE },
};
#define HOME_COUNT (int)(sizeof HOMES / sizeof *HOMES)
static const struct home *home;
static int home_game;                   /* songdb.h GAME_*, for the runtime */
