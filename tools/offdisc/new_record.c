/* NEW RECORD on the stage result, which EMPRESS has the clip for and never shows, as the arcades of Resort Anthem (its 1005bc60, 1005dd00,
 * 1005be60 to 1005c1f0) and Lincle (1005de20, 1005fbd0, 1005e140 to 1005e410) have it: in the place of the DJ LEVEL's letters, with the clear, DJ LEVEL, EX SCORE and MISS COUNT; what is better than
 * the record stands beside the old one. Its pictures: release/resort_screens.py. Included by fast_slow.c. */
#define RECORD_BYTES 28
#define RECORD_CLIP 12                  /* animations of container 2, 1P's and 2P's */
#define RECORD_PICTURES (2u<<16|222)
enum { RECORD_LAMPS, RECORD_COMBO = 6, RECORD_LEVELS = 9, RECORD_ARROW = 17, RECORD_SCORE, RECORD_MISS, RECORD_DIGITS, RECORD_EXHARD = 30 };       /* of them; the last one is Lincle's */
enum { LAMP_HARD = 5, LAMP_EXHARD, LAMP_COMBO };                      /* Lincle's numbers */
enum { RECORD_LETTERS = 5, RECORD_AFTER = 120, RECORD_KEY = 60, RECORD_STAYS = 60, RECORD_OPEN = 25, RECORD_LAYER = 14 };     /* the player's state in the scene; frames */
#ifndef RECORD_TEST
#define record_key(side) ((s32 (*)(s32))0x130690)(side)
#define record_sound() ((void (*)(u32))0x140260)(0x10004)
#define record_letters(scene, side, own) ((void (*)(s32, s32, s32))0x130d10)(I32((scene) + 0x54 + (side) * 4), own, 0)
#endif
struct record_line { s32 old, now, better; };
static struct {
    u8 before[RECORD_BYTES];
    u32 played, tick[2], shown[2];      /* frames since the letters came and since the sign came, each + 1 */
    struct record_line lamp, level, score, miss;
} new_record;

/* save_runtime.c, before a stage is saved, and whether that changed the record (a lesson of TUTORIAL is not saved); none: no record of
 * that chart. Nobody has a sign in BEGINNER */
static void new_record_before(const u8 *record, s32 chart)
{
    for (u32 i = 0; i < RECORD_BYTES; i++) { new_record.before[i] = record ? record[i] : 0; LOOP_PAD(); }
    new_record.played = skin.home_game >= GAME_RESORT && chart != 3;
    for (u32 i = 0; i < 2; i++) { new_record.tick[i] = new_record.shown[i] = 0; LOOP_PAD(); }
}
static void new_record_after(s32 saved) { new_record.played = new_record.played && saved; }
static s32 record_lamp(const s32 *result, s32 side)
{
    const s32 *o = (const s32 *)ev_options(side);
    if (result[EV_FAILED]) return 1;
    if (event_combo(result)) return LAMP_COMBO;
    return ev_hard(side) ? LAMP_HARD + (skin.home_game == GAME_LINCLE && ev_hard_kind(side) == 3) : ev_easy(side) ? 3 : 4 - 2 * (o[7] || o[8]);
}
static s32 record_old_lamp(const u8 *record)
{
    s32 lamp = record[15] >> 5;
    return lamp > LAMP_HARD ? LAMP_COMBO : lamp + (lamp == LAMP_HARD && skin.home_game == GAME_LINCLE && record[27] >> 7);      /* ReMOD's mark */
}
/* whether the player has one; not with AUTO SCRATCH or 5KEYS */
static s32 record_read(s32 side)
{
    const s32 *result = ev_result(side), *o = (const s32 *)ev_options(side);
    const u8 *was = new_record.before;
    s32 old = *(const u16 *)(was + 8) & 0x3fff, missed = *(const short *)(was + 12), rank = event_rank(result);
    if (!new_record.played || o[7] || o[8] || legacy_used) return 0;
    new_record.score = (struct record_line){ old, result[EV_JUDGED] * 2 + result[EV_JUDGED + 1], 0 };
    new_record.lamp = (struct record_line){ old ? record_old_lamp(was) : 0, record_lamp(result, side), 0 };
    new_record.level = (struct record_line){ was[11] >> 4, rank, old && rank < was[11] >> 4 };
    new_record.miss = (struct record_line){ old ? (short)(missed << 1) >> 1 : -1, result[EV_FAILED] ? -1 : result[EV_JUDGED + 3] + result[EV_JUDGED + 4], 0 };
    new_record.score.better = new_record.score.now > old;
    new_record.lamp.better = new_record.lamp.now > new_record.lamp.old;
    new_record.miss.better = new_record.miss.now >= 0 && new_record.miss.now < new_record.miss.old;
    return new_record.score.now > 0 && (new_record.score.better || new_record.lamp.better || new_record.level.better || new_record.miss.better);
}
static void record_mark(u32 picture, s32 x, s32 y, s32 middle)
{
    short size[4];
    sprite_size(RECORD_PICTURES + picture, size);
    fs_native_glyph(RECORD_PICTURES + picture, x, y, 100, 100, size[2] / 2, middle ? size[3] / 2 : 0, 100, 0, 2, 0, RECORD_LAYER);
}
static void record_number(s32 v, s32 x, s32 y)
{
    for (s32 i = 3, lit = 1; i >= 0; i--, v /= 10, lit = v != 0) {
        fs_native_glyph(RECORD_PICTURES + RECORD_DIGITS + v % 10, x - 32 + 16 * i, y, 100, 100, 0, 0, lit ? 100 : 50, lit ? 0 : 50, 2, 0, RECORD_LAYER);
        LOOP_PAD();
    }
}
static s32 record_lamp_picture(s32 lamp, u32 colour) { return lamp == LAMP_EXHARD ? RECORD_EXHARD : lamp == LAMP_COMBO ? RECORD_COMBO + colour : lamp; }
/* a line's two values, or the new one alone in the middle; digits: numbers, else pictures */
static void record_values(const struct record_line *line, u32 pictures, s32 digits, s32 x, s32 y, s32 arrow, s32 apart, s32 both)
{
    s32 middle = y == arrow;
    both = both && line->better;
    if (both) record_mark(RECORD_ARROW, x, arrow, middle);
    for (s32 i = !both; i < 2; i++) {
        s32 v = i ? line->now : line->old, at = both ? x + (i ? apart : -apart) : x;
        LOOP_PAD();
        if (digits) record_number(v, at, y); else record_mark(pictures + v, at, y, middle);
    }
}
static void record_lines(s32 x, u32 tick)
{
    struct record_line lamp = new_record.lamp;
    s32 played = new_record.score.old > 0;
    lamp.old = record_lamp_picture(lamp.old, tick / 2 % 3);
    lamp.now = record_lamp_picture(lamp.now, tick / 2 % 3);
    record_values(&lamp, RECORD_LAMPS, 0, x, 58, 58, 58, played);
    record_values(&new_record.level, RECORD_LEVELS, 0, x, 89, 92, 50, played);
    record_mark(RECORD_SCORE, x, 123, 0);
    record_values(&new_record.score, 0, 1, x, 138, 136, 50, played);
    if (new_record.miss.now < 0) return;
    record_mark(RECORD_MISS, x, 158, 0);
    record_values(&new_record.miss, 0, 1, x, 173, 171, 50, new_record.miss.old >= 0);
}
/* after a frame of the result: state, the player's in the scene; leaving, whether the scene takes the key that ends it, which has to wait
 * until the sign has stood for a second */
static void new_record_frame(u8 *scene, s32 side, s32 state, s32 *leaving)
{
    s32 style = ok_mode();
    if (skin.home_game < GAME_RESORT || state != RECORD_LETTERS || (style < 4 && side != (style == 1)) || !record_read(side)) return;
    u32 since = new_record.tick[side]++;
    if (!new_record.shown[side]) {
        if (since < RECORD_AFTER && !(since >= RECORD_KEY && record_key(side))) { *leaving = 0; return; }
        record_sound();
    }
    u32 tick = new_record.shown[side]++;
    if (tick < RECORD_STAYS) *leaving = 0;
    record_letters(scene, side, 0);
    if (tick >= RECORD_OPEN) record_lines(140 + side * 360, tick);
    animation_draw(2, RECORD_CLIP + side, tick < RECORD_STAYS ? tick : RECORD_STAYS - 1, 0, 0, 0, 100, 100, 100, RECORD_LAYER);
}
