/* SLPM_573.17, the first program of an ISO made by release/disc_image.py: puts the finished game in memory and starts it, showing nothing.
 * With START held while it loads, on a USB controller too once one is set up, a page for what cannot be changed in the game (its resolution, USB controllers, ACCURACY MODE) comes
 * first, always in 480i; the choice is kept on the memory card. What the page's options say and do is in
 * GAME.BIN. With a USB controller set up, the console's drivers for it are started here, and the game leaves them be. */
#include <tamtypes.h>
#include <kernel.h>
#include <sifrpc.h>
#include <loadfile.h>
#include <iopcontrol.h>
#include <iopheap.h>
#include <libcdvd.h>
#include <libpad.h>
#include <libmc.h>
#include <malloc.h>
#include <stdio.h>
#include <string.h>
#include <unistd.h>
#include <gsKit.h>
#include <dmaKit.h>
#include <sbv_patches.h>
#include "disc_game.h"
#include "usb_input.h"
#include "loader_usb.h"
#include "usbd_small.h"

#define SECTOR 2048u
#define CHUNK 256u                                      /* sectors between two looks at the controllers */
#define TRIES 16
#define VRAM_ROWS 1664                                  /* of 640 pixels: 4 MB and a little more */
#define HOLD_FRAMES 45                                  /* how long a controller may take to answer */
#define RGBA(r, g, b, a) GS_SETREG_RGBAQ(r, g, b, a, 0)

static struct dg_header head __attribute__((aligned(64)));
static u32 game_lba;
static char pads[2][256] __attribute__((aligned(64)));
static int start_held;
static GSGLOBAL *gs;
static GSTEXTURE font, sky, wheel_art[DG_PICTURES], pad_art[DG_PADS + DG_BUTTONS];
static const struct dg_font *letters;
#define ID_BITS (PAD_LEFT | PAD_DOWN | PAD_RIGHT)       /* a pop'n music controller, which some for beatmania pass for, always holds these */
#define NAV_BACK 0x10000u                               /* usb_input_ui.h MUI_BACK */
static int keys_used;                                   /* the controller last used is one for beatmania */

static u32 port_held(int port)
{
    struct padButtonStatus b;
    int state = padGetState(port, 0);
    return (state == PAD_STATE_STABLE || state == PAD_STATE_FINDCTP1) && padRead(port, 0, &b) ? 0xffff ^ b.btns : 0;
}
static u32 pad_now(void) { return port_held(0) | port_held(1); }

/* What is held on a player's USB controller, as navigation() has it */
static u32 usb_navigation(int player)
{
    unsigned held = mui_held(player), type = mui_players[player].profile.type;
    if (type == MK_DUALSHOCK) return (held & 1 ? PAD_UP : 0) | (held & 2 ? PAD_DOWN : 0) | (held & 1 << 6 ? PAD_SQUARE : 0) | (held & 1 << 7 ? PAD_CROSS : 0) | (held & 1 << 5 ? NAV_BACK : 0) | (held & 1 << 12 ? PAD_START : 0);
    return (held & 1 << MK_CCW ? PAD_UP : 0) | (held & 1 << MK_CW ? PAD_DOWN : 0) | (held & 0x55 ? PAD_CROSS : 0) | (held & 0x2a ? NAV_BACK : 0) | (held & 1 << MK_START ? PAD_START : 0);
}
static int usb_set(void) { return mui_players[0].enabled || mui_players[1].enabled; }
static void start_seen(void)
{
    if (pad_now() & PAD_START) start_held = 1;
    for (int p = 0; p < 2; p++) if (usb_navigation(p) & PAD_START) start_held = 1;
}
/* Time for the controllers to answer. Before the USB drivers start: until one of the console's has, or none does, as those that answer later
 * can go unseen beside a busy USB one. After the game is read: until all are known. */
static void controllers_wait(int before_usb)
{
    for (int i = 0, seen = 0; i < HOLD_FRAMES && !start_held; i++) {
        int ready = before_usb || !usb_set() || mui_present();
        for (int port = 0; port < 2; port++) {
            int state = padGetState(port, 0);
            seen += state == PAD_STATE_STABLE;
            ready &= state == PAD_STATE_STABLE || state == PAD_STATE_DISCONN;
        }
        start_seen();
        if (ready && i > 8 && (!before_usb || seen > 4)) break;
        usleep(16000);
    }
}
static void usb_start(void)
{
    sbv_patch_enable_lmb(); sbv_patch_disable_prefix_check();
    mui_ensure_boot();
}

extern unsigned char mui_usbd[];
extern unsigned mui_usbd_size;
static void iop_restart(const char *with)
{
    while (!SifIopReset(with, 0));
    while (!SifIopSync());
}

/* The loader's USB host gives way to ours, with the small pools and stacks that the loader's has */
static void loader_usb(void)
{
    static unsigned char host[0x8000] __attribute__((aligned(64)));
    memcpy(host, mui_usbd, mui_usbd_size);
    for (u32 i = 0; i < sizeof usbd_small / sizeof *usbd_small; i++) host[usbd_small[i][0]] = usbd_small[i][1];
    if (!loader_usb_ours(host, mui_usbd_size)) return;
    FlushCache(0);
    mui_host_ours = 1;
    iop_restart("");
    SifInitRpc(0);
}

static void modules(void)
{
    static const char *const name[] = { "rom0:SIO2MAN", "rom0:PADMAN", "rom0:MCMAN", "rom0:MCSERV" };
    SifInitRpc(0);
    loader_usb();
    for (u32 i = 0; i < sizeof name / sizeof *name; i++) SifLoadModule(name[i], 0, 0);
    padInit(0);
    for (int port = 0; port < 2; port++) padPortOpen(port, 0, pads[port]);
    sceCdInit(SCECdINIT);
    sceCdMmode(SCECdMmodeDvd);
}

/* What is held, as a pad's directions with PAD_CROSS to select and NAV_BACK: circle and cross of a pad; the turntable, the white and
 * the black keys of a beatmania controller. That is one with a pop'n music controller's bits held, or without a DUAL SHOCK's modes. The
 * keys are where the game has them (0x23c1d0..0x23c2c0). */
static u32 navigation(int usb)
{
    static const struct keys { u16 up, down, white, black; } keys[3] = {
        { PAD_UP, PAD_DOWN, PAD_SQUARE | PAD_CROSS | PAD_CIRCLE | PAD_LEFT, PAD_L1 | PAD_R1 | PAD_L2 },
        { PAD_CIRCLE, PAD_TRIANGLE, PAD_L1 | PAD_R1 | PAD_L2 | PAD_R2, PAD_UP | PAD_CROSS | PAD_SQUARE },
        { PAD_L2, PAD_UP, PAD_L1 | PAD_R1 | PAD_R2 | PAD_TRIANGLE, PAD_CIRCLE | PAD_CROSS | PAD_SQUARE },
    };
    static u32 last[4];
    u32 all = 0;
    for (int port = 0; port < 2; port++) {
        u32 raw = port_held(port), out = raw & PAD_START;
        int popn = (raw & ID_BITS) == ID_BITS, beatmania = popn || !padInfoMode(port, 0, PAD_MODETABLE, -1);
        if (beatmania) {
            const struct keys *k = keys + (popn ? 1 + port : 0);
            if (raw & k->up) out |= PAD_UP;
            if (raw & k->down) out |= PAD_DOWN;
            if (raw & k->white) out |= PAD_CROSS;
            if (raw & k->black) out |= NAV_BACK;
        } else {
            out |= raw & (PAD_UP | PAD_DOWN | PAD_LEFT | PAD_RIGHT | PAD_SQUARE);
            if (raw & PAD_CIRCLE) out |= PAD_CROSS;
            if (raw & PAD_CROSS) out |= NAV_BACK;
        }
        if (out & ~last[port]) keys_used = beatmania;
        last[port] = out;
        all |= out;
    }
    for (int player = 0; player < 2; player++) {
        u32 out = usb ? usb_navigation(player) : 0;
        if (out & ~last[2 + player]) keys_used = mui_players[player].profile.type != MK_DUALSHOCK;
        last[2 + player] = out;
        all |= out;
    }
    return all;
}

/* sectors of GAME.BIN; a disc that cannot be read is tried again for good, as there is nothing else to do */
static void game_read(u32 at, u32 sectors, void *to)
{
    static sceCdRMode mode = { TRIES, SCECdSpinNom, SCECdSecS2048, 0 };
    u8 *out = to;
    while (sectors) {
        u32 n = sectors < CHUNK ? sectors : CHUNK;
        sceCdDiskReady(0);
        if (sceCdRead(game_lba + at, n, out, &mode) && !sceCdSync(0) && sceCdGetError() == SCECdErNO) {
            at += n; out += n * SECTOR; sectors -= n;
        }
        start_seen();
    }
}

static void *game_file(u32 at, u32 bytes)
{
    void *p = bytes ? memalign(128, (bytes + SECTOR - 1) & ~(SECTOR - 1)) : 0;
    if (p) game_read(at, (bytes + SECTOR - 1) / SECTOR, p);
    return p;
}

/* On a disc with two layers the console's driver counts the second one with 16 sectors more: the runtime is told from where on. The
 * disc says it, as a burning program may have put the change elsewhere. Open PS2 Loader counts on as the ISO does and shows that by 16 less. */
static void second_layer(void)
{
    static u8 toc[4096] __attribute__((aligned(64)));
    u32 first;
    for (int i = 0; i < TRIES && !sceCdGetToc(toc); i++) { sceCdSync(0); sceCdDiskReady(0); }
    sceCdSync(0);
    if (!(toc[14] & 0x60)) return;
    first = (toc[21] << 16 | toc[22] << 8 | toc[23]) + 1 - 0x30000;
    if (!head.layer.first || first != head.layer.first - 16) *(u32 *)head.layer.at = first;
}

/* ---- the memory card: a folder of its own, as the game's save may not be there yet ---- */
#define SETTINGS_ROOT "/" DG_SAVE "/"
#define KEPT SETTINGS_ROOT "SETTINGS"
static int card_wait(void) { int cmd, r = -1; mcSync(0, &cmd, &r); return r; }
static int card_there(int port)
{
    int type = 0, room = 0, format = 0;
    mcGetInfo(port, 0, &type, &room, &format);
    return card_wait() >= -1 && type == MC_TYPE_PS2 && format;
}
static int card_read(int port, const char *path, void *to, int bytes)
{
    int fd, n = -1;
    mcOpen(port, 0, path, sceMcFileAttrReadable);         /* fcntl.h's O_RDONLY is 0 here, which cannot read */
    if ((fd = card_wait()) < 0) return -1;
    mcRead(fd, to, bytes); n = card_wait();
    mcClose(fd); card_wait();
    return n;
}
static int card_write(int port, const char *path, const void *from, int bytes)
{
    int fd, n;
    mcOpen(port, 0, path, sceMcFileAttrWriteable | sceMcFileCreateFile);
    if ((fd = card_wait()) < 0) return -1;
    mcWrite(fd, from, bytes); n = card_wait();
    mcClose(fd);
    return card_wait() < 0 || n != bytes ? -1 : 0;
}

/* The folder with its icon, on the first card there is: its port, or -1 */
static int card_folder(void)
{
    static mcIcon icon __attribute__((aligned(64)));
    static const iconIVECTOR colour[4] = { { 4, 10, 32, 0 }, { 4, 10, 32, 0 }, { 14, 48, 96, 0 }, { 14, 48, 96, 0 } };
    static const iconFVECTOR way[3] = { { .5f, .5f, .5f, 0 }, { 0, -.4f, -.1f, 0 }, { -.5f, -.5f, .5f, 0 } };
    static const iconFVECTOR light[3] = { { .5f, .5f, .5f, 0 }, { .4f, .4f, .4f, 0 }, { .3f, .3f, .3f, 0 } }, ambient = { .5f, .5f, .5f, 0 };
    static char had[sizeof icon] __attribute__((aligned(64)));
    int port = 0, bad = 1;
    void *shape;
    while (port < 2 && !card_there(port)) port++;
    if (port == 2) return -1;
    memcpy(icon.head, "PS2D", 4);
    icon.nlOffset = DG_TITLE_BREAK * 2; icon.trans = 0x60;
    memcpy(icon.bgCol, colour, sizeof colour); memcpy(icon.lightDir, way, sizeof way); memcpy(icon.lightCol, light, sizeof light);
    memcpy(icon.lightAmbient, ambient, sizeof ambient);
    memcpy(icon.title, head.title, sizeof head.title);
    strcpy((char *)icon.view, "save.ico"); strcpy((char *)icon.copy, "save.ico"); strcpy((char *)icon.del, "save.ico");
    if (card_read(port, SETTINGS_ROOT "icon.sys", had, sizeof had) == sizeof had && !memcmp(had, &icon, sizeof had)) return port;
    mcMkDir(port, 0, "/" DG_SAVE); card_wait();
    if ((shape = game_file(head.icon.at, head.icon.bytes)))
        bad = card_write(port, SETTINGS_ROOT "save.ico", shape, head.icon.bytes) || card_write(port, SETTINGS_ROOT "icon.sys", &icon, sizeof icon);
    free(shape);
    return bad ? -1 : port;
}

/* usb_input.c's files, and this program's */
int mui_store_read(const char *path, void *to, int bytes)
{
    int n = -1;
    for (int port = 0; port < 2 && n < 0; port++) if (card_there(port)) n = card_read(port, path, to, bytes);
    return n;
}
int mui_store_write(const char *path, const void *from, int bytes)
{
    int port = card_folder();
    return port < 0 ? -1 : card_write(port, path, from, bytes);
}

/* a line for each option: its name and its value's */
static void settings_read(u32 *value)
{
    static char text[1024] __attribute__((aligned(64)));
    char key[32], name[32], *p, *end;
    int n = mui_store_read(KEPT, text, sizeof text - 1);
    if (n <= 0) return;
    text[n] = 0;
    for (p = text; (end = strchr(p, '\n')); p = end + 1) {
        *end = 0;
        if (sscanf(p, "%31s %31s", key, name) != 2) continue;
        for (u32 i = 0; i < head.options; i++)
            for (u32 v = 0; !strcmp(key, head.option[i].key) && v < head.option[i].values; v++)
                if (!strcmp(name, head.option[i].value[v].key)) value[i] = v;
    }
}

static int settings_write(const u32 *value)
{
    static char text[1024] __attribute__((aligned(64))), kept[1024] __attribute__((aligned(64)));
    int n = 0;
    for (u32 i = 0; i < head.options; i++) n += snprintf(text + n, sizeof text - n, "%s %s\n", head.option[i].key, head.option[i].value[value[i]].key);
    return mui_store_write(KEPT, text, n) || mui_store_read(KEPT, kept, sizeof kept) != n || memcmp(kept, text, n) ? -1 : 0;
}

/* ---- the page ---- */
#define TEXT RGBA(0x6c, 0x72, 0x78, 0x80)
#define DIM RGBA(0x48, 0x5a, 0x6c, 0x80)
#define LIT RGBA(0x80, 0x80, 0x80, 0x80)
#define BAR RGBA(0x0c, 0x48, 0x78, 0x58)
#define FONT_CELL DG_FONT_CELL

static const short *letter(char c) { return letters->glyph[c >= 32 && c < 127 ? c - 32 : 0]; }
static int width(const char *s) { int w = 0; for (; letters && *s; s++) w += letter(*s)[4]; return w; }
static void text_fit(int x, int y, const char *s, u64 colour, int most)
{
    int w = width(s);
    float scale = w > most && w ? (float)most / w : 1, at = x;
    if (!letters) return;
    gsKit_TexManager_bind(gs, &font);
    for (; *s; s++) {
        const short *g = letter(*s);
        if (g[2] > 1) gsKit_prim_sprite_texture(gs, &font, at + g[3] * scale, y, g[0], g[1], at + (g[3] + g[2]) * scale, y + FONT_CELL, g[0] + g[2], g[1] + FONT_CELL, 1, colour);
        at += g[4] * scale;
    }
}
static void text(int x, int y, const char *s, u64 colour) { text_fit(x, y, s, colour, gs->Width - 24 - x); }
static void text_c(int y, const char *s, u64 colour)
{
    int w = width(s), most = gs->Width - 48;
    text_fit((gs->Width - (w < most ? w : most)) / 2, y, s, colour, most);
}
static void picture(GSTEXTURE *t, int w, int h, void *data, int filter) { t->Width = w; t->Height = h; t->PSM = GS_PSM_CT32; t->Mem = data; t->Filter = filter; }

/* All of the GS's memory: else what the loader drew is seen between the page's first frames */
static void black(void)
{
    static const struct { u64 value, reg; } packet[] __attribute__((aligned(64))) = {
        { 10 | 1ull << 15 | 1ull << 60, GIF_AD },                     /* ten registers, the last of the packet */
        { GS_SETREG_FRAME_1(0, 640 / 64, GS_PSM_CT32, 0), GS_FRAME_1 }, { GS_SETREG_ZBUF_1(0, 0, 1), GS_ZBUF_1 }, { 0, GS_XYOFFSET_1 },
        { GS_SETREG_SCISSOR_1(0, 639, 0, VRAM_ROWS - 1), GS_SCISSOR_1 }, { GS_SETREG_TEST_1(0, 0, 0, 0, 0, 0, 1, 1), GS_TEST_1 }, { 1, GS_PRMODECONT },
        { GS_PRIM_PRIM_SPRITE, GS_PRIM }, { 0, GS_RGBAQ }, { 0, GS_XYZ2 }, { GS_SETREG_XYZ2(640 << 4, VRAM_ROWS << 4, 0), GS_XYZ2 },
    };
    FlushCache(0);
    dmaKit_send(DMA_CHANNEL_GIF, (void *)packet, sizeof packet / 16);
    dmaKit_wait(DMA_CHANNEL_GIF, 0);
}

static void page_open(void)
{
    u8 *art = game_file(head.art.at, head.art.bytes);
    gs = gsKit_init_global();
    gs->PSM = GS_PSM_CT24; gs->ZBuffering = GS_SETTING_OFF; gs->PrimAlphaEnable = GS_SETTING_ON;
    dmaKit_init(D_CTRL_RELE_OFF, D_CTRL_MFD_OFF, D_CTRL_STS_UNSPEC, D_CTRL_STD_OFF, D_CTRL_RCYC_8, 1 << DMA_CHANNEL_GIF);
    dmaKit_chan_init(DMA_CHANNEL_GIF);
    gs->Width = 640; gs->Height = 448; gs->Mode = GS_MODE_NTSC; gs->Interlace = GS_INTERLACED; gs->Field = GS_FIELD;
    black();
    gsKit_init_screen(gs);
    gsKit_mode_switch(gs, GS_ONESHOT);
    gsKit_set_primalpha(gs, GS_SETREG_ALPHA(0, 1, 0, 1, 0), 0);
    gsKit_set_test(gs, GS_ATEST_OFF);
    gsKit_TexManager_init(gs);
    if (art && head.art.bytes == DG_SKY_W * DG_SKY_H * 4) picture(&sky, DG_SKY_W, DG_SKY_H, art, GS_FILTER_LINEAR);
    if ((art = game_file(head.page.at, head.page.bytes))) {
        const struct dg_page *p = (void *)art;
        for (u32 i = 0; p->magic == DG_PAGE_MAGIC && i < p->pictures && i < DG_PICTURES; i++) picture(wheel_art + i, p->picture[i].w, p->picture[i].h, art + p->picture[i].at, GS_FILTER_NEAREST);
    }
    if ((art = game_file(head.font.at, head.font.bytes))) {
        letters = (void *)art;
        picture(&font, DG_FONT_W, letters->height, art + DG_FONT_AT, GS_FILTER_NEAREST);
    }
    if ((art = game_file(head.pads.at, head.pads.bytes)))
        for (int i = 0; i < DG_PADS + DG_BUTTONS; i++) if (head.pad[i].w) picture(pad_art + i, head.pad[i].w, head.pad[i].h, art + head.pad[i].at, GS_FILTER_LINEAR);
}

static void frame_begin(void)
{
    gsKit_clear(gs, RGBA(0x02, 0x08, 0x18, 0x80));
    if (!sky.Mem) return;
    gsKit_TexManager_bind(gs, &sky);
    gsKit_prim_sprite_texture(gs, &sky, 0, 0, 0, 0, gs->Width, gs->Height, sky.Width, sky.Height, 1, LIT);
}
static void frame_end(void) { gsKit_queue_exec(gs); gsKit_sync_flip(gs); gsKit_TexManager_nextFrame(gs); }

/* what the buttons do, each with its picture for the controller in use */
static void labels(int y)
{
    static const char *const does[4] = { "MOVE", "SELECT", "BACK", "SAVE AND EXIT" };
    GSTEXTURE *art[4];
    int gap = 16, x = gs->Width + gap;
    for (int i = 0; i < 4; i++) {
        art[i] = pad_art + DG_PADS + (i == 3 ? 6 + keys_used : i + 3 * keys_used);
        if (!art[i]->Mem) return;
        x -= art[i]->Width + 6 + width(does[i]) + gap;
    }
    x /= 2;
    for (int i = 0; i < 4; i++) {
        GSTEXTURE *t = art[i];
        int top = y + (DG_BUTTON_H - (int)t->Height) / 2;
        gsKit_TexManager_bind(gs, t);
        gsKit_prim_sprite_texture(gs, t, x, top, 0, 0, x + t->Width, top + t->Height, t->Width, t->Height, 1, LIT);
        x += t->Width + 6;
        text(x, y + (DG_BUTTON_H - FONT_CELL) / 2, does[i], TEXT);
        x += width(does[i]) + gap;
    }
}

/* The page as the arcade's song select: a wheel with a folder for each thing there is to do. RESOLUTION opens, and its values are songs:
 * the chosen one shows its title card, the one that is set has the light of a cleared NORMAL. ACCURACY MODE goes on and off. */
enum { RESOLUTION, USB_CONTROLLERS, ACCURACY_MODE, START_GAME };
enum { OPTION_RESOLUTION, OPTION_ACCURACY };            /* of the disc's options, as cache_builder.c lists them */
#define PITCH 28                                        /* from row to row */
#define WHEEL_X 380                                     /* the chosen row is WHEEL_OUT further left */
#define WHEEL_OUT 10
#define WHEEL_Y 228                                     /* the chosen one's top */
#define OPENING 8                                       /* frames */
#define ROW_MIDDLE (WHEEL_Y + PITCH / 2)                /* the chosen row's and the title card's */
#define CARD_RIGHT 350                                  /* the logo and the title card end beside the wheel, as the arcade's card */
#define LOGO_Y 54
#define GAUGE_X 624
#define GAUGE_TOP 62
#define GAUGE_END 390
static struct { int at, open, opened, turn, frame, usb; } wheel;        /* the chosen row; whether RESOLUTION is open, how far; what is left of a turn, in pixels; whether the USB controllers are there */
#define USB_LOOK 16                                     /* frames from one look at them to the next */

static int wheel_values(void) { return wheel.open || wheel.opened ? (int)head.option[OPTION_RESOLUTION].values : 0; }
static int wheel_rows(void) { return DG_FOLDERS + wheel_values(); }
/* a row's folder; or its value, and -1 */
static int wheel_folder(int row, int *value)
{
    int values = wheel_values();
    *value = row - RESOLUTION - 1;
    return row <= RESOLUTION ? row : *value < values ? -1 : row - values;
}

static void art_at(int which, int x, int y, int h)
{
    GSTEXTURE *t = wheel_art + which;
    if (!t->Mem) return;
    gsKit_TexManager_bind(gs, t);
    gsKit_prim_sprite_texture(gs, t, x, y, 0, 0, x + t->Width, y + h, t->Width, t->Height, 1, LIT);
}
static int art_h(int which) { return wheel_art[which].Height; }

/* A folder's lamp: USB CONTROLLERS has a cleared NORMAL's while all that are set up are there, else a failed one's, which the game shows
 * every other frame; ACCURACY MODE the same one while it is on; START GAME a FULL COMBO's */
static int folder_lamp(int folder, const u32 *set)
{
    if (folder == ACCURACY_MODE) return set[OPTION_ACCURACY] ? PG_CLEAR : 0;
    if (folder == START_GAME) return PG_FULL1 + wheel.frame / 2 % 3;
    return folder == USB_CONTROLLERS && usb_set() && (wheel.usb || wheel.frame & 1) ? PG_CLEAR : 0;
}
static int wheel_tall(int row) { int value; return wheel_folder(row, &value) < 0 ? PITCH * wheel.opened / OPENING : PITCH; }
static void wheel_row(int row, int y, const u32 *set)
{
    int value, folder = wheel_folder(row, &value), tall = wheel_tall(row);
    int far = y > WHEEL_Y ? y - WHEEL_Y : WHEEL_Y - y, x = WHEEL_X - (far < PITCH ? WHEEL_OUT * (PITCH - far) / PITCH : 0);
    int name = folder < 0 ? PG_VALUE + 2 * value : PG_NAME + folder, lamp = folder >= 0 ? folder_lamp(folder, set) : value == (int)set[OPTION_RESOLUTION] ? PG_CLEAR : 0;
    if (!tall) return;
    art_at(folder < 0 ? PG_ROW : PG_RESOLUTION + folder, x, y, tall);
    if (tall < PITCH) return;
    art_at(name, x + 17, y + (PITCH - art_h(name)) / 2, art_h(name));
    if (lamp) art_at(lamp, x - 4, y - 4, art_h(lamp));
}

static void wheel_draw(const u32 *set)
{
    int rows = wheel_rows(), value, folder = wheel_folder(wheel.at, &value), y = WHEEL_Y + wheel.turn, large;
    for (int k = 0; k < wheel.at; k++) y -= wheel_tall(k);
    for (int k = 0; k < rows; k++) { wheel_row(k, y, set); y += wheel_tall(k); }
    if (!wheel.turn) art_at(PG_CHOSEN, WHEEL_X - WHEEL_OUT - 6, WHEEL_Y - 5, art_h(PG_CHOSEN));
    art_at(PG_LINE, GAUGE_X - 5, GAUGE_TOP + 50, GAUGE_END - GAUGE_TOP - 100);
    art_at(PG_UP, GAUGE_X - 9, GAUGE_TOP, art_h(PG_UP));
    art_at(PG_UNDER, GAUGE_X - 9, GAUGE_END - art_h(PG_UNDER), art_h(PG_UNDER));
    art_at(PG_MARK, GAUGE_X - 8, GAUGE_TOP + 86 + (GAUGE_END - GAUGE_TOP - 172 - art_h(PG_MARK)) * wheel.at / (rows - 1), art_h(PG_MARK));
    large = folder < 0 ? PG_VALUE + 2 * value + 1 : folder == ACCURACY_MODE && set[OPTION_ACCURACY] ? PG_ON : PG_LARGE + folder;
    art_at(large, CARD_RIGHT - (int)wheel_art[large].Width, ROW_MIDDLE - art_h(large) / 2, art_h(large));
}
static void wheel_step(void)
{
    if (!(wheel.frame++ % USB_LOOK)) wheel.usb = usb_set() && mui_present();
    if (wheel.open && wheel.opened < OPENING) wheel.opened++;
    if (!wheel.open && wheel.opened) wheel.opened--;
    if (wheel.turn) wheel.turn -= wheel.turn > 0 ? (wheel.turn + 3) / 4 : (wheel.turn - 3) / 4;
}

static void page_draw(const u32 *set, const char *note)
{
    frame_begin();
    art_at(PG_LOGO, CARD_RIGHT - (int)wheel_art[PG_LOGO].Width, LOGO_Y, art_h(PG_LOGO));
    wheel_draw(set);
    art_at(PG_TOP, 0, 0, art_h(PG_TOP));
    if (*note) text_c(398, note, LIT); else labels(398);        /* no button does anything meanwhile */
    frame_end();
}

/* The launcher's own page for USB controllers, over the same sky */
#define ROW 26
#define C_TEXT TEXT
#define C_DIM DIM
#define C_HEAD LIT
#define C_SEL RGBA(0x80, 0x76, 0x20, 0x80)
#define WHITE LIT
static const struct { u64 bar; } theme[1] = { { BAR } };
static void row(int y, int sel, const char *s, u64 colour)
{
    if (sel) gsKit_prim_sprite(gs, 20, y + 2, gs->Width - 20, y + ROW, 1, BAR);
    text_c(y, s, sel ? C_SEL : colour);
}
static GSTEXTURE *mui_picture(unsigned type) { return pad_art[type].Mem ? pad_art + type : 0; }
#define MUI_CHANGES ""
#define MUI_CHOOSE "Choose a control to bind"
static void mui_foot(int editing) { (void)editing; labels(398); }
static void mui_note(const char *s) { text_c(352, s, LIT); }        /* between the rows and the buttons */
#include "usb_input_ui.h"

/* What is new of what is held; up and down come again while they stay held, at the pace of the game's own settings menu (mod_menu.c) */
#define REPEAT_AFTER 24
#define REPEAT_EVERY 5
static u32 pressed(u32 held, u32 *old)
{
    static int still;
    u32 press = held & ~*old;
    still = held && held == *old ? still + 1 : 0;
    *old = held;
    if (still >= REPEAT_AFTER && !((still - REPEAT_AFTER) % REPEAT_EVERY)) press |= held & (PAD_UP | PAD_DOWN);
    return press;
}

static void usb_page(void)
{
    u32 old = ~0u;
    frame_begin(); text_c(210, "Starting USB...", TEXT); frame_end();
    usb_start();
    mui_enter();
    for (;;) {
        u32 held = navigation(!mui_capture), press = pressed(held, &old);        /* what is bound is not a way through the page */
        int capturing = mui_capture;
        if (mui_ui(press, held)) return;
        if (capturing || mui_capture) old = ~0u;            /* the key being set does not move the page */
    }
}

static void page(u32 *value)
{
    u32 old = ~0u, was[DG_OPTIONS];
    memcpy(was, value, sizeof was);
    page_open();
    for (;;) {
        u32 press = pressed(navigation(1), &old);
        int rows = wheel_rows(), chosen, folder = wheel_folder(wheel.at, &chosen);
        if (press & PAD_UP && wheel.at) { wheel.at--; wheel.turn = -PITCH; }
        else if (press & PAD_DOWN && wheel.at < rows - 1) { wheel.at++; wheel.turn = PITCH; }
        if (press & PAD_START) break;
        if (press & NAV_BACK) {                         /* out of RESOLUTION, then of the page */
            if (folder >= 0) { memcpy(value, was, sizeof was); break; }
            wheel.at = RESOLUTION; wheel.open = 0;
        }
        if (press & PAD_CROSS) {
            if (folder == START_GAME) break;
            if (folder == RESOLUTION) wheel.open = !wheel.open;
            else if (folder == USB_CONTROLLERS) { usb_page(); old = ~0u; }
            else if (folder == ACCURACY_MODE) value[OPTION_ACCURACY] ^= 1;
            else value[OPTION_RESOLUTION] = chosen;
        }
        wheel_step();
        page_draw(value, "");
    }
    if (memcmp(value, was, sizeof was)) {
        page_draw(value, "Saving. Do not remove the memory card");
        if (settings_write(value)) for (int i = 0; i < 180; i++) page_draw(value, "Not saved: no memory card with room. Used this time only");
    }
    for (int i = 0; i < 2; i++) { gsKit_clear(gs, RGBA(0, 0, 0, 0x80)); gsKit_queue_exec(gs); gsKit_sync_flip(gs); }
}

/* What the chosen values change in the game: in its memory, or in a part that is not there yet */
static void changed(void *const *part, const u32 *word)
{
    u32 at = word[0] & ~1u, *to = (u32 *)at;
    for (u32 i = 0; i < head.parts; i++) if (part[i] && at - head.part[i].to < head.part[i].file.bytes) to = (u32 *)((u8 *)part[i] + (at - head.part[i].to));
    if (word[0] & 1) memset(to, 0, word[1] * 4);
    else *to = word[1];
}

/* The console's drivers as the game would start them (IOPRP310, then the USB ones), and the game told that they are there.
 * Without them it starts as ever: with the controllers of the console. */
static int usb_boot(const u32 *words)
{
    unsigned gate, token;
    u32 *config = (u32 *)head.usb.config;
    if (!usb_set()) return -1;
    if (!words || !head.usb.config || config[0] != 2) return -1;
    SifLoadFileExit(); SifExitIopHeap();
    iop_restart("rom0:UDNL cdrom0:\\MODULES\\IOPRP310.IMG;1");
    SifInitRpc(0);
    sbv_patch_enable_lmb(); sbv_patch_disable_prefix_check();
    if (mui_boot_game() || mui_game_target(head.usb.frames, &gate, &token)) return -1;
    config[1] = mui_players[0].enabled; config[2] = mui_players[1].enabled; config[3] = gate; config[4] = token;
    for (u32 i = 0; i < head.usb.n_words; i++) *(u32 *)words[i * 2] = words[i * 2 + 1];
    return 0;
}

int main(void)
{
    static char *game_argv[] = { "cdrom0:\\SLPM_573.17;1" };
    u32 value[DG_OPTIONS] = { 0 }, *words, *usb_words;
    void *part[DG_PARTS] = { 0 };
    sceCdlFILE file;
    *GS_PMODE = 0;                                      /* the loader's picture goes out at once; who draws next turns the screen on */
    modules();
    while (!sceCdSearchFile(&file, "\\GAME.BIN;1")) sceCdDiskReady(0);
    game_lba = file.lsn;
    game_read(0, (sizeof head + SECTOR - 1) / SECTOR, &head);
    if (head.magic != DG_MAGIC || head.version != DG_VERSION || head.options > DG_OPTIONS || head.parts > DG_PARTS) SleepThread();
    for (u32 i = 0; i < head.options; i++) value[i] = head.option[i].chosen;
    mcInit(MC_TYPE_MC);
    mui_load(SETTINGS_ROOT);
    if (usb_set()) { controllers_wait(1); usb_start(); }        /* the USB ones are found while the game is read */
    /* ReMOD's part is in the kernel's memory, which this program still needs: last of all */
    for (u32 i = 0; i < head.parts; i++) {
        const struct dg_part *p = head.part + i;
        if (p->to >= 0x100000) game_read(p->file.at, (p->file.bytes + SECTOR - 1) / SECTOR, (void *)p->to);
        else part[i] = game_file(p->file.at, p->file.bytes);
    }
    second_layer();
    words = game_file(head.words.at, head.words.bytes);
    usb_words = game_file(head.usb.words, head.usb.n_words * 8);
    controllers_wait(0);
    settings_read(value);
    if (start_held) page(value);
    for (u32 i = 0; words && i < head.options; i++) {
        const struct dg_value *v = head.option[i].value + value[i];
        for (u32 k = 0; k < v->n_words; k++) changed(part, words + (v->words + k) * 2);
    }
    for (int port = 0; port < 2; port++) padPortClose(port, 0);
    padEnd();
    mui_quiesce();
    if (usb_boot(usb_words)) iop_restart("");
    loader_usb_back();
    for (u32 i = 0; i < head.parts; i++) if (part[i]) memcpy((void *)head.part[i].to, part[i], head.part[i].file.bytes);
    FlushCache(0);
    FlushCache(2);
    SifExitRpc();
    ExecPS2((void *)head.entry, 0, 1, game_argv);
    return 0;
}
