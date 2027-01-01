/* Where the arcade's screens show the player's Qpro (qpro.c), other than STEP UP and LINCLE KINGDOM. Included by songdb.c. */
/* Song select has the player's figure at its left edge, below the song's texts, if there is one player: */
/* in STEP UP it walks on the road behind the list instead (stepup_screens.c) */
#define qpro_walks() (party_on() && stepup_on())
static const void *qpro_beside(const void *list) { return qpro_alone() < 0 || qpro_walks() ? list : qpro_with(list, 1); }
void qpro_select(s32 layer) { if (qpro_alone() >= 0 && !qpro_walks()) qpro_draw(0, -13, 237, 100, 0, QPRO_PLAIN, layer); }
/* CLASS MODE's result has it on the arcade's shadow, turned round on the second player's side, and DELLAR. 0x1559e0 there: a frame */
#define QPRO_CLASS_LAYER 22             /* before the ground, behind what EMPRESS lays over it for her window */
void qpro_class(u8 *scene, u32 a, u32 b)
{
    static const short place[] = { 185, 365, 268, 268 };
    s32 style = qpro_style(), phase = I32(scene + 0x2c);
    if (phase >= 2 && phase <= 4 && style < 4) qpro_draw(0, place[style], 289, 100, style == 1, QPRO_PLAIN, QPRO_CLASS_LAYER);
    if (phase >= 2 && phase <= 4 && dellar_there()) dellar_shown(dellar.game, 320, 268, QPRO_CLASS_LAYER - 1);       /* over the figure */
    dellar_goes_on(scene, a, b);
}
