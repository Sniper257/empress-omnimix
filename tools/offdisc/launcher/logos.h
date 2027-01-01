/* The styles' logos on song select, and the style each song is from, by its logo's number (tools/release/style_logos.py): 1 = 1st style, 2 = substream, 3 = 2nd
 * style .. 35 = ZINRAI, 36 = INFINITAS, if the player gave a picture of it. Its folder says it, else (OLD VERSION) its arcade number; in
 * SIRIUS PS2 its folder also has Resort Anthem's two and the home version songs, which are INFINITAS's. */
static const char *const LOGO_STYLES[] = { "1st_style", "substream", "2nd_style", "3rd_style", "4th_style", "5th_style", "6th_style",
    "7th_style", "8th_style", "9th_style", "10th_style", "red", "happy_sky", "distorted", "gold", "dj_troopers", "empress", "sirius",
    "resort_anthem", "lincle", "tricoro", "spada", "pendual", "copula", "sinobuz", "cannon_ballers", "rootage", "heroic_verse",
    "bistrover", "casthour", "resident", "epolis", "pinky_crush", "sparkle_shower", "zinrai" };
#define LOGO_FILE "skins/logos.bin"
#define WON_FILE look_file("unlocked.bin", 0)     /* the light in the row of a song that was won (tools/release/sirius_menus.py) */
#define LOGO_EMPRESS 17
#define LOGO_COUNT (sizeof LOGO_STYLES / sizeof *LOGO_STYLES)
#define LOGO_INFINITAS (LOGO_COUNT + 1)
#define LOGO_WIDTHS 0x408                               /* w, h of each, after the colours */

/* a style folder's name without the mark of an older style's arcade songs (arcade_batch.py OLDER_STYLES) */
static const char *plain_dir(const char *dir) { return strncmp(dir, "ac_", 3) ? dir : dir + 3; }

static u8 logo_of_arcade(u32 sid)
{
    static const u16 substream[] = { 1004, 1005, 1007, 1008, 1015, 1017, 1019, 1020 };
    for (u32 i = 0; i < sizeof substream / sizeof *substream; i++) if (sid == substream[i]) return 2;
    sid /= 1000;
    return sid == 1 ? 1 : sid > 1 && sid < LOGO_COUNT ? sid + 1 : 0;
}

static int logo_infinitas(void)
{
    int size;
    char *file = slurp(LOGO_FILE, &size);
    int there = file && size > (int)(LOGO_WIDTHS + 4 * LOGO_INFINITAS) && *(u32 *)(file + 4) == LOGO_INFINITAS && *(u16 *)(file + LOGO_WIDTHS + 4 * LOGO_COUNT) > 1;
    free(file);
    return there;
}

/* the style of each song, and its logo; while the catalog is there */
static int logos_find(void)
{
    u8 of[NFOLD] = { 0 };
    int home = home_game == GAME_SIRIUS && sdb->event, shown = menu_look <= MENU_SIRIUS && fsize(LOGO_FILE) > 0;     /* the other arcades' looks have no room for logos */
    u32 rows = FIRST + sdb->n_new;
    sdb->logo = sdb->won_row = 0; sdb->logo_of = 0;
    if (!(sdb->style_of = tab_alloc(rows))) return -1;
    for (int i = 0; i < n_styles; i++) for (u32 n = 0; styles[i].fold < NFOLD && n < LOGO_COUNT; n++)
        if (!strcmp(plain_dir(styles[i].dir), LOGO_STYLES[n])) of[styles[i].fold] = n + 1;
    for (u32 row = 0; row < rows; row++) {
        u32 fold = row < FIRST ? sdb->emp_fold[row] : sdb->slot_fold[row - FIRST], logo = fold < NFOLD ? of[fold] : row < FIRST ? LOGO_EMPRESS : 0;
        const catalog_source_t *c = catalog_rows[row] < 0 ? 0 : catalog + catalog_rows[row];
        sdb->style_of[row] = logo || !c || strcmp(c->source, "arcade") ? logo : logo_of_arcade(c->sid);
    }
    for (u32 row = FIRST; home && row < rows; row++) {
        const catalog_source_t *c = catalog_rows[row] < 0 ? 0 : catalog + catalog_rows[row];
        if (c && !strcmp(c->source, "arcade") && c->sid / 1000 == 18) sdb->style_of[row] = logo_of_arcade(c->sid);
    }
    if (shown && home && !logo_infinitas()) {           /* without INFINITAS's logo those keep their folder's */
        if (!(sdb->logo_of = tab_alloc(rows))) return -1;
        memcpy(sdb->logo_of, sdb->style_of, rows);
    } else if (shown) sdb->logo_of = sdb->style_of;
    for (int i = 0; home && i < HOME_SONGS; i++)
        if (sdb->event->home[i] != NOSLOT) sdb->style_of[FIRST + sdb->event->home[i] - SONG_KEY] = LOGO_INFINITAS;
    return 0;
}

/* song select's container (malloc'd) with a file's pictures, and the sprite before the first; as it is without */
static u8 *pictures_added(u8 *data, int *len, const char *path, u32 count, u32 *before)
{
    static spr_t s[LOGO_INFINITAS];
    int size, out;
    char err[96] = "not as expected";
    u8 *file = data && fsize(path) > 0 ? (u8 *)slurp(path, &size) : 0, *more = 0;
    const u16 *wide = (const u16 *)(file + LOGO_WIDTHS);
    const u8 *px = file + LOGO_WIDTHS + 4 * count;
    if (!file) return data;
    if (size > (int)(LOGO_WIDTHS + 4 * count) && !memcmp(file, "LOGO", 4) && *(u32 *)(file + 4) == count) {
        for (u32 i = 0; i < count; i++) {
            s[i] = (spr_t){ .w = wide[2 * i], .h = wide[2 * i + 1], .px = px, .pal = file + 8 };
            px += s[i].w * s[i].h;
        }
        if (px == file + size) more = cont_add(data, *len, 303, s, count, &out, err, sizeof err);
    }
    free(file);
    if (!more) { logf_("%s: %s\n", path, err); return data; }
    free(data);
    *before = s[0].handle - 1;
    *len = out;
    return more;
}

static u8 *logos_added(u8 *data, int *len)
{
    if (sdb->logo_of) data = pictures_added(data, len, LOGO_FILE, LOGO_INFINITAS, &sdb->logo);
    return sdb->event ? pictures_added(data, len, WON_FILE, 1, &sdb->won_row) : data;
}
