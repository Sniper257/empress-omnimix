/* The DJ's name on mode select's plate, as the arcades have it: in SIRIUS's it comes in from the left with the plate. */
#ifndef MODE_NAME_TEST
#define name_ask(container) ((void (*)(s32))0x136190)(container)
#define name_draw(node) (((void (*)(const u8 *))0x1e15f0)(node))
#endif
#define NAME_LETTERS 452                /* the container of its letters */
/* 0x136190 of the screens with one container: mode select's gets the letters too */
void mode_load(s32 container)
{
    name_ask(container);
    if (container == MODE_CONTAINER && (skin.menu_look == LOOK_SIRIUS || skin.home_game >= GAME_RESORT)) name_ask(NAME_LETTERS);
}
static void name_at(s32 x, s32 y, s32 layer)
{
    u8 node[0x40];
    I32(node + 8) = x;
    I32(node + 0xc) = y;
    I32(node + 0x3c) = layer;
    name_draw(node);
}
/* The foot in Resort Anthem (resort_screens.py, bars) and Lincle (lincle_select.py, plates): one player has one plate, at the left */
static void mode_plates(s32 frame)
{
    static const struct { short first, come, last, y, x[4], second; } own[2] = {      /* its animations for 1P, both, 2P and DOUBLE; when the names come; where they are */
        {MODE_PLATES, 71, 200, 435, {174, 174, 174, 174}, 475}, {OVAL_PLATES, 80, 239, 434, {175, 175, 183, 175}, 544} };
    static const u8 plates[8] = {0, 2, 3, 3, 1, 1};     /* by style */
    s32 style = select_style() & 7, lincle = skin.home_game == GAME_LINCLE, plate = plates[style];
    if (frame >= own[lincle].come) {
        name_at(own[lincle].x[plate], own[lincle].y, PANEL_LAYER);
        if (plate == 1) name_at(own[lincle].second, own[lincle].y, PANEL_LAYER);
    }
    mode_draw(own[lincle].first + plate, frame < own[lincle].last ? frame : own[lincle].last, 0, 0, 0, 100, 100, 100, PANEL_LAYER);
}
static void mode_name(s32 frame)
{
    static const short at[4] = {15, 27, 29, 30}, x[4] = {-82, 171, 167, 171};
    s32 i = 0;
    if (frame < at[0]) return;
    if (frame > at[3]) frame = at[3];
    while (i < 2 && frame >= at[i + 1]) { i++; LOOP_PAD(); }
    name_at(x[i] + (x[i + 1] - x[i]) * (frame - at[i]) / (at[i + 1] - at[i]), 430, MODE_LAYER - 2);
}
