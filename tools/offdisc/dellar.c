/* DELLAR in Lincle's PS2 game. The arcade gave it for playing and took it on its web site for parts of the Qpros; the program only
 * counts it, for LINCLE KINGDOM. Here there is one purse, the kingdom's, and every cleared song brings some too. What the results
 * say of it is in the arcade's word and digits from the kingdom's map (release/lincle_qpro.py), in the free place below the title
 * of the song, in the middle, so for either player, both and DOUBLE. Included by songdb.c. */
#define DELLAR_CONTAINER 21             /* the fourth of EMPRESS's announcements */
/* THE TABLE, ours: for a cleared song, by its DJ LEVEL from AAA to F; what a part costs, by its kind (head, hair, face, hand, body) */
static const u16 dellar_song[8] = { 500, 400, 300, 250, 200, 200, 150, 150 };
static const u16 dellar_part[QPRO_KINDS] = { 1200, 1500, 900, 1500, 2400 };

enum { DELLAR_WORD = 10, DELLAR_PLUS };                         /* sprites after the digits */
#define DELLAR_DIGIT 10                 /* from one digit to the next */
#define DELLAR_WIDE 41                  /* the word with its colon */
#define DELLAR_GAP 10
#define DELLAR_FROM 120                 /* frames: the results have come in */
#define DELLAR_COUNTS 60
#define DELLAR_LAYER 8
static struct { s32 earned, game, tick, told; } dellar;         /* by this song, since the game began; told: the kingdom's result does */
#define dellar_there() (qpro_there() && sdb.event->kingdom && sdb.event->qpro->dellar[1])
#define dellar_purse (kd_kept->dera)

static s32 dellar_digits(u32 value) { s32 n = 1; while (value > 9) { value /= 10; n++; LOOP_PAD(); } return n; }
static s32 dellar_sprite(u32 sprite, s32 x, s32 y, s32 own, s32 layer)
{
    BADGE_DRAW_AT(DELLAR_CONTAINER << 16 | sprite, x, y, 100, 100, 0, 0, own, 100 - own, 2, 0, layer);
    return x + (sprite == DELLAR_WORD ? DELLAR_WIDE : DELLAR_DIGIT);
}
/* a number from x on; where it ends */
static s32 dellar_number(u32 value, s32 x, s32 y, s32 own, s32 layer)
{
    s32 n = dellar_digits(value), i;
    for (i = n - 1; i >= 0; i--) { dellar_sprite(value % 10, x + i * DELLAR_DIGIT, y, own, layer); value /= 10; LOOP_PAD(); }
    return x + n * DELLAR_DIGIT;
}
/* the purse, and what has come into it, counting up; x: the middle */
static void dellar_shown(s32 brought, s32 x, s32 y)
{
    s32 t = dellar.tick++ - DELLAR_FROM, own = t < 10 ? t * 10 : 100, count;
    if (t <= 0) return;
    t -= 20;
    count = brought * (t < 0 ? 0 : t < DELLAR_COUNTS ? t : DELLAR_COUNTS) / DELLAR_COUNTS;
    x -= (DELLAR_WIDE + dellar_digits(dellar_purse) * DELLAR_DIGIT + (brought ? DELLAR_GAP + (1 + dellar_digits(brought)) * DELLAR_DIGIT : 0)) / 2;
    dellar_sprite(DELLAR_WORD, x, y - 1, own, DELLAR_LAYER);
    dellar_number(dellar_purse - brought + count, x + DELLAR_WIDE, y, own, DELLAR_LAYER);
    x += DELLAR_WIDE + dellar_digits(dellar_purse) * DELLAR_DIGIT + DELLAR_GAP;
    if (brought) dellar_number(brought, dellar_sprite(DELLAR_PLUS, x, y, own, DELLAR_LAYER), y, own, DELLAR_LAYER);
}

static void dellar_give(s32 sum)
{
    if (sum > KINGDOM_DERA - (s32)dellar_purse) sum = KINGDOM_DERA - dellar_purse;
    dellar_purse += sum; dellar.earned += sum; dellar.game += sum;
}
/* what a player has done for the song just played */
static s32 dellar_of(s32 player)
{
    const s32 *result = ev_result(player);
    return result[EV_FAILED] || !event_fair(player, 0) ? 0 : dellar_song[event_rank(result)];
}
/* MODE SELECT: a game is over */
void dellar_begin(void) { dellar.game = dellar.told = 0; }

/* a scene's list of containers with one of ours behind it, whose file is given */
static const s32 *list_with(const s32 *list, s32 container, const u32 *file)
{
    static s32 longer[32];
    u32 *entry = skin_word(SKIN_ENTRIES + container * 16);
    s32 i;
    entry[1] = file[0]; entry[2] = file[1];
    for (i = 0; i < 30 && list[i] != -1; i++) { longer[i] = list[i]; LOOP_PAD(); }
    longer[i] = container; longer[i + 1] = -1;
    return longer;
}
static const void *qpro_beside(const void *list);        /* qpro_scenes.c */
static const s32 *dellar_with(const s32 *list) { dellar.tick = 0; return dellar_there() ? list_with(list, DELLAR_CONTAINER, sdb.event->qpro->dellar) : list; }
#ifndef DELLAR_TEST
#define dellar_load(scene, list, music) ((void (*)(void *, const void *, s32))0x155b80)(scene, list, music)
#define dellar_goes_on(scene, a, b) ((void (*)(u8 *, u32, u32))0x1559e0)(scene, a, b)
#endif
/* 0x155b80 as a song's result begins: it is paid */
void dellar_stage_load(void *scene, const s32 *list, s32 music)
{
    s32 style = qpro_style();
    dellar.earned = 0;
    if (dellar_there() && play_fresh) {
        dellar.told |= kingdom_on();
        dellar_give(style < 4 ? dellar_of(style == 1) : dellar_of(0) + dellar_of(1));
    }
    dellar_load(scene, dellar_with(list), music);
}
/* 0x155c40 as a game's or a class's result begins, which frees all and loads one container: ours come after it */
#define CLASS_RESULT 30
void dellar_total_load(void *scene, s32 container, s32 music)
{
    static const s32 none[] = { -1 };
    const s32 *more = none;
    ((void (*)(void *, s32, s32))0x155c40)(scene, container, music);
    if (dellar_there() && !dellar.told) more = dellar_with(more);
    if (container == CLASS_RESULT) more = qpro_beside(more);
    for (; *more != -1; more++) { ((void (*)(s32))0x136190)(*more); LOOP_PAD(); }
}
/* 0x1559e0 in the frames of both; the class's is qpro_scenes.c's */
void dellar_frame(u8 *scene, u32 a, u32 b)
{
    s32 phase = I32(scene + 0x2c), stage = *(u32 *)scene == RESULT_SCENE;
    if (dellar_there() && phase >= 2 && phase <= 4 && (stage || !dellar.told)) dellar_shown(stage ? dellar.earned : dellar.game, 320, 433);
    dellar_goes_on(scene, a, b);
}
