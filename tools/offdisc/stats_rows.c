/* OMNIMIX has no class and no EXPERT (launcher/modes.h): without their three rows in STATISTICS the other five of the first box stand in its whole height.
 * Everything in it is drawn by two calls of the game's (0x1312c4, 0x210804), whose place this moves; the lines between the rows are part of
 * the ground (306's first picture), so pieces of that cover the old ones and make the new: a multiple of four lines away, as EMPRESS's is striped */
#define STATS_ART 306
#define STATS_LABEL (STATS_ART<<16|0x185)                /* DJ POINT, the first row */
enum { STATS_X=25,STATS_WIDE=261,STATS_TOP=88,STATS_ROW=20,STATS_ROWS=8,STATS_LINE=109,STATS_OPEN=32,STATS_LINES=121,STATS_GROUND=29 };
static void stats_piece(s32 to,s32 from)
{
    const short clip[4]={STATS_X,to,STATS_WIDE,2};
    BADGE_DRAW_AT(STATS_ART<<16,0,to-from,100,100,0,0,100,0,2,clip,STATS_GROUND);
}
static void stats_ground(void)
{
    static const u8 line[4]={129,149,189,209};
    s32 i;
    for (i=0;i<4;i++) {stats_piece(STATS_LINES+i*STATS_OPEN,line[i]);LOOP_PAD();}            /* what is drawn first is in front */
    for (i=0;i<STATS_ROWS-1;i++) {stats_piece(STATS_LINE+i*STATS_ROW,STATS_LINE-4+i*STATS_ROW);LOOP_PAD();}
}
void stats_place(u32 sprite,s32 x,s32 y,s32 wide,s32 high,s32 px,s32 py,s32 own,s32 under,s32 blend,const short *clip,s32 layer)
{
    static const signed char to[STATS_ROWS]={0,-1,1,2,3,4,-1,-1};
    s32 row=(y-STATS_TOP)/STATS_ROW;
    if (sprite>>16==STATS_ART && mode_row(MODE_CLASS)<0 && x<STATS_X+STATS_WIDE && y>=STATS_TOP && row<STATS_ROWS) {
        if (to[row]<0)return;
        if (sprite==STATS_LABEL)stats_ground();
        y+=to[row]*STATS_OPEN-row*STATS_ROW+(STATS_OPEN-STATS_ROW)/2;
    }
    BADGE_DRAW_AT(sprite,x,y,wide,high,px,py,own,under,blend,clip,layer);
}
