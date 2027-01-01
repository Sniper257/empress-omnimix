/* Resort Anthem's screen after the choice for the two songs that no song select offers there: that of the ONE MORE EXTRA STAGE (the
 * arcade's flow 1006db92) and the one more that ends a stage of STORY (1006cb20). Scene, clip and length are the arcade's (CMusicDecideScene);
 * release/resort_story.py has its container. It says nothing and no key shortens it, as there. Included by party_screens.c. */
#define DECIDE_LENGTH 210
#define DECIDE_LAYER 12
enum { DECIDE_GENRE = 60, DECIDE_TITLE, DECIDE_ARTIST, DECIDE_LEVEL, DECIDE_PLAYER };      /* its callbacks, as story_fill's */
enum { DECIDE_LEVELS, DECIDE_PLAYERS = 4 };                                                /* its sprites */

static void decide_scene_begin(struct party_scene *s)
{
    static const s32 list[5] = { PARTY_CONTAINER, 0x12b, 0x12c, 0x12d, -1 };               /* the songs' titles, genres, artists */
    u32 *entry = skin_word(SKIN_ENTRIES + PARTY_CONTAINER * 16);
    entry[1] = sdb.event->party.decide[0]; entry[2] = sdb.event->party.decide[1];
    s->tick = 0;
    story_scene = s;
    party_load(s, list, PARTY_WITH_NONE);
}
static s32 decide_scene_step(const struct party_scene *s)
{
    party_draw(select_style() >= 4, s->tick < DECIDE_LENGTH ? s->tick : DECIDE_LENGTH - 1, 0, DECIDE_LAYER);
    return s->tick >= DECIDE_LENGTH - 1;
}
static s32 decide_fill(const s32 *node)
{
    static const short screen[4] = { 0, 0, 640, 480 };
    s32 what = node[0] - STORY_NODE;
    u32 sprite = what == DECIDE_GENRE ? spr_genre(EV_SONG) : what == DECIDE_TITLE ? spr_big(EV_SONG) : what == DECIDE_ARTIST ? spr_artist(EV_SONG) :
                 PARTY_SPRITE(what == DECIDE_LEVEL ? DECIDE_LEVELS + (EV_CHART & 3) : DECIDE_PLAYERS + (select_style() & 1));
    if (sprite) BADGE_DRAW_AT(sprite, node[2], node[3], node[4], node[5], node[6], node[7], node[8], node[9], 2, screen, node[15]);
    return 0;
}
