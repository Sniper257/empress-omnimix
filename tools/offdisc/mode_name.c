/* The DJ's name on mode select's plate, as the arcade has it: with the plate it comes in from the left. */
#ifndef MODE_NAME_TEST
#define name_ask(container) ((void (*)(s32))0x136190)(container)
#define name_draw(node) (((void (*)(const u8 *))0x1e15f0)(node))
#endif
#define NAME_LETTERS 452                /* the container of its letters */
/* 0x136190 of the screens with one container: mode select's gets the letters too */
void mode_load(s32 container)
{
    name_ask(container);
    if (container == MODE_CONTAINER && skin.menu_look == LOOK_SIRIUS) name_ask(NAME_LETTERS);
}
static void mode_name(s32 frame)
{
    static const short at[4] = {15, 27, 29, 30}, x[4] = {-82, 171, 167, 171};
    s32 i = 0;
    u8 node[0x40];
    if (frame < at[0]) return;
    if (frame > at[3]) frame = at[3];
    while (i < 2 && frame >= at[i + 1]) { i++; LOOP_PAD(); }
    I32(node + 8) = x[i] + (x[i + 1] - x[i]) * (frame - at[i]) / (at[i + 1] - at[i]);
    I32(node + 0xc) = 430;
    I32(node + 0x3c) = MODE_LAYER - 2;
    name_draw(node);
}
