/* SORT BY STYLE, a row of our own among SETTINGS' in song select: 1st style first, by title within a style. The game keeps its
 * number like that of its own five orders. TRAINING has a button for two of those and no others. */
#define STYLE_ROW 56                    /* NO USE of the player's own folders, which SETTINGS never lists */
#define STYLE_SORT 5                    /* after the game's */
#define ALPHABET_ROW 45
#define SORT_ROW 44                     /* the game's five */
#define SORT_ROWS 5
#define UNKNOWN_STYLE 255
#ifndef STYLE_SORT_TEST
#define sort_save ((u8 *(*)(void))0x168600)()
#define sort_state (*(u8 **)0x2ad328)
#define sort_list (*(u8 **)0x2ad334)
#define sort_rows_native(scene) ((void (*)(u8 *))0x1923a0)(scene)
#define sort_chosen_native(scene, at) ((void (*)(u8 *, s32))0x18f620)(scene, at)
#define sort_there_native(save, id, mode, stage) ((s32 (*)(u8 *, s32, s32, s32))0x1d8be0)(save, id, mode, stage)
#define sort_rows_show(ids, n) (((void (*)(u8 *, u8 *, s32))0x21bf60)(sort_list, ids, n))
#define sort_lights_show(lit, n) (((void (*)(u8 *, u8 *, s32))0x21bf50)(sort_list, lit, n))
#define sort_context(scene, k, mode) ((void (*)(u32, s32))0x210d00)(*(u32 *)((scene) + 0xc8 + 4 * (k)), mode)
#define sort_sound() ((void (*)(u32))0x140260)(0x10011)
#endif
#define SORT_COUNT(scene) I32((scene) + 0x714)
#define SORT_IDS(scene) ((scene) + 0x718)
#define SORT_LIT(scene) ((scene) + 0x744)
#define SORT_MODE(scene) I32((scene) + 0x48)
#define SORT_SAVED(save) (save)[0x48]
#define SORT_NOW(save) I32((save) + 0x50)

/* the light of the chosen order's row, and of no other's */
static void sort_light(u8 *scene, s32 at)
{
    s32 i;
    for (i = 1; i < SORT_COUNT(scene); i++) {
        u32 id = SORT_IDS(scene)[i];
        if (id - SORT_ROW < SORT_ROWS || id == STYLE_ROW) SORT_LIT(scene)[i] = i == at ? 3 : 0;
        LOOP_PAD();
    }
}

/* 0x1923a0, SETTINGS' rows */
void sort_rows(u8 *scene)
{
    u8 *save = sort_save;
    s32 i, at, ours = SORT_SAVED(save) == STYLE_SORT;
    if (ours) SORT_SAVED(save) = 0;                     /* a number the game's own rows do not have */
    if (SORT_NOW(save) == STYLE_SORT) SORT_NOW(save) = 0;
    sort_rows_native(scene);
    for (at = 1; at < SORT_COUNT(scene) && SORT_IDS(scene)[at] != ALPHABET_ROW; at++) LOOP_PAD();
    if (!sdb.style_sort || at++ >= SORT_COUNT(scene)) return;       /* no orders to choose from */
    for (i = SORT_COUNT(scene)++; i > at; i--) {
        SORT_IDS(scene)[i] = SORT_IDS(scene)[i - 1];
        SORT_LIT(scene)[i] = SORT_LIT(scene)[i - 1];
        LOOP_PAD();
    }
    SORT_IDS(scene)[at] = STYLE_ROW;
    SORT_LIT(scene)[at] = 0;
    if (ours) {
        sort_light(scene, at);
        SORT_SAVED(save) = SORT_NOW(save) = SORT_MODE(scene) = STYLE_SORT;
    }
    sort_rows_show(SORT_IDS(scene), SORT_COUNT(scene));
    sort_lights_show(SORT_LIT(scene), SORT_COUNT(scene));
}

/* 0x1d8be0 where song select asks for MISS COUNT's row: without it, late in STANDARD, it goes back to DIFFICULTY from any order
 * behind ALPHABET. Not from ours. */
s32 sort_there(u8 *save, s32 id, s32 mode, s32 stage)
{
    return (sdb.style_sort && SORT_SAVED(save) == STYLE_SORT) || sort_there_native(save, id, mode, stage);
}

/* 0x18f620, one of them is chosen */
void sort_chosen(u8 *scene, s32 at)
{
    u32 id = SORT_IDS(scene)[at], k;
    if (id - SORT_ROW < SORT_ROWS) sort_light(scene, at);
    if (id != STYLE_ROW) { sort_chosen_native(scene, at); return; }
    sort_sound();
    I32(sort_state + 0x1c) = id;
    sort_light(scene, at);
    SORT_SAVED(sort_save) = SORT_NOW(sort_save) = SORT_MODE(scene) = STYLE_SORT;
    for (k = 0; k < 3; k++) { sort_context(scene, k, STYLE_SORT); LOOP_PAD(); }
    sort_lights_show(SORT_LIT(scene), SORT_COUNT(scene));
}
