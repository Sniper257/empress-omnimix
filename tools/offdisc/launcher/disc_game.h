/* The first sector of an ISO's GAME.BIN, as release/disc_image.py writes it and disc_boot.c reads it. */
#ifndef DISC_GAME_H
#define DISC_GAME_H
#define DG_MAGIC 0x44373153u            /* "S17D" */
#define DG_VERSION 9u
#define DG_PARTS 4
#define DG_OPTIONS 4
#define DG_VALUES 4
#define DG_PADS 3
#define DG_BUTTONS 8
#define DG_BUTTON_H 30
#define DG_SAVE "BISLPM-57317OPTION"    /* the page's settings on the memory card */
#define DG_TITLE_BREAK 13               /* characters of the title's first line */
#define DG_SKY_W 320                    /* the art: sirius_launcher.py's sky */
#define DG_SKY_H 240
#define DG_FONT_W 512                   /* page_font.py: its pixels follow from DG_FONT_AT on */
#define DG_FONT_CELL 32
#define DG_FONT_AT 1024
struct dg_font { int height; short glyph[95][5]; };                         /* x, y, width, where it starts, how far the next one is */
#define DG_PAGE_MAGIC 0x31474150u       /* "PAG1", sirius_page.py: */
#define DG_FOLDERS 4                    /* RESOLUTION, USB CONTROLLERS, ACCURACY MODE, START GAME */
enum { PG_TOP, PG_RESOLUTION, PG_USB, PG_ACCURACY, PG_START, PG_ROW, PG_CHOSEN, PG_CLEAR, PG_FULL1, PG_FULL2, PG_FULL3, PG_UP, PG_UNDER, PG_LINE, PG_MARK, PG_LOGO, PG_NAME, PG_LARGE = PG_NAME + DG_FOLDERS, PG_ON = PG_LARGE + DG_FOLDERS, PG_VALUE };     /* ACCURACY MODE's card when it is on; a value has its name on the wheel, then its card */
#define DG_PICTURES (PG_VALUE + 2 * DG_VALUES)
struct dg_file { unsigned at, bytes; };                                     /* sectors into GAME.BIN */
struct dg_part { unsigned to; struct dg_file file; };                       /* the game's memory */
struct dg_value { char key[12], label[20]; unsigned words, n_words; };      /* pairs of address and word; the address odd: so many words from there on are 0 */
struct dg_option { char key[12], label[20]; unsigned values, chosen; struct dg_value value[DG_VALUES]; };
struct dg_picture { unsigned w, h, at; };                                   /* bytes into its file */
struct dg_page { unsigned magic, pictures; struct dg_picture picture[DG_PICTURES]; };
struct dg_usb { unsigned config, frames, words, n_words; };                 /* the runtime's (native.h), and what the game needs with it */
struct dg_layer { unsigned at, first; };                                    /* the runtime's word for the second layer's first sector, and that; 0 = none */
struct dg_header {
    unsigned magic, version, entry, parts, options;
    struct dg_file words, art, icon, pads, page, font;
    struct dg_picture pad[DG_PADS + DG_BUTTONS];                            /* the controllers MK_7KEY, MK_DUALSHOCK, MK_5KEY, then sirius_options.py buttons() */
    struct dg_usb usb;
    struct dg_layer layer;
    struct dg_part part[DG_PARTS];
    unsigned char title[68];                                                /* Shift-JIS, for the memory card's screen */
    struct dg_option option[DG_OPTIONS];
    unsigned char rest[2048 - 5 * 4 - 6 * 8 - (DG_PADS + DG_BUTTONS) * 12 - 16 - 8 - DG_PARTS * 12 - 68 - DG_OPTIONS * (40 + DG_VALUES * 40)];
};
_Static_assert(sizeof(struct dg_header) == 2048, "one sector");
#endif
