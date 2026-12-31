/* The first sector of an ISO's GAME.BIN, as release/disc_image.py writes it and disc_boot.c reads it. */
#ifndef DISC_GAME_H
#define DISC_GAME_H
#define DG_MAGIC 0x44373153u            /* "S17D" */
#define DG_VERSION 4u
#define DG_PARTS 4
#define DG_OPTIONS 4
#define DG_VALUES 4
#define DG_PADS 3
#define DG_BUTTONS 7
#define DG_SAVE "BISLPM-57317OPTION"    /* the page's settings on the memory card */
#define DG_TITLE_BREAK 16               /* characters of the title's first line */
#define DG_LOGO_W 440                   /* the art: sirius_launcher.py's logo, then its sky */
#define DG_LOGO_H 215
#define DG_SKY_W 320
#define DG_SKY_H 240
struct dg_file { unsigned at, bytes; };                                     /* sectors into GAME.BIN */
struct dg_part { unsigned to; struct dg_file file; };                       /* the game's memory */
struct dg_value { char key[12], label[20]; unsigned words, n_words; };      /* pairs of address and word */
struct dg_option { char key[12], label[20]; unsigned values, chosen; struct dg_value value[DG_VALUES]; };
struct dg_picture { unsigned w, h, at; };                                   /* bytes into `pads` */
struct dg_usb { unsigned config, frames, words, n_words; };                 /* the runtime's (native.h), and what the game needs with it */
struct dg_layer { unsigned at, first; };                                    /* the runtime's word for the second layer's first sector, and that; 0 = none */
struct dg_header {
    unsigned magic, version, entry, parts, options;
    struct dg_file words, art, icon, pads;
    struct dg_picture pad[DG_PADS + DG_BUTTONS];                            /* the controllers MK_7KEY, MK_DUALSHOCK, MK_5KEY, then sirius_options.py buttons() */
    struct dg_usb usb;
    struct dg_layer layer;
    struct dg_part part[DG_PARTS];
    unsigned char title[68];                                                /* Shift-JIS, for the memory card's screen */
    struct dg_option option[DG_OPTIONS];
    unsigned char rest[2048 - 5 * 4 - 4 * 8 - (DG_PADS + DG_BUTTONS) * 12 - 16 - 8 - DG_PARTS * 12 - 68 - DG_OPTIONS * (40 + DG_VALUES * 40)];
};
_Static_assert(sizeof(struct dg_header) == 2048, "one sector");
#endif
