/* The arcade's SPARKLE SHOWER frame (tools/release/arcade_frame.py) while 1P plays alone: the standard frame's
 * container (67) is ours, the movie moves to its window and one callback draws the numbers. The arcade display mode
 * plays it on the standard layout too, whose lane it was made for. Included by songdb.c. */
#define AF_CONT 67
#define AF_GRAPH 186                    /* the score graph over the 2P side, x 470.. */
enum { AF_LIT, AF_DIM, AF_HARD, AF_LANE, AF_HARD_DIM, AF_TIMER, AF_DOT, AF_LEVEL,
       AF_PERCENT, AF_SCORE=AF_PERCENT+10, AF_SPEED=AF_SCORE+10, AF_BPM=AF_SPEED+10, AF_NAMES=AF_BPM+10 };
enum { AF_OFF, AF_LEFT, AF_FULL };
u32 arcade_frame_on;                    /* AF_*, of the song being played (songdb.S reads it) */
static u32 af_next,af_file[2];
#ifndef AF_TEST
#define af_movie ((short *)0x2ad5f0)    /* x, y, w, h (gp-0x7600), set by 0x1fa1e0 */
#define af_entry skin_word(SKIN_ENTRIES+AF_CONT*16)
#define af_mode ((u32 (*)(u8 *))0x16a470)               /* 1 = the standard display mode */
#define af_double ((u32 (*)(void))0x205d50)
#define af_players ((u32 (*)(void))0x202eb0)            /* bit 0 = 1P, bit 1 = 2P */
#define af_song ((s32 (*)(void))0x205e00)
#define af_chart_level ((s32 (*)(s32,s32,s32))0x1e3860)
#define af_loaded(n) I32(E8_ENTRIES+(n)*0x228+0x210)
#define af_loads() E8_COUNT
#define af_speed() (fh_floating(0)?fhs.units[0]:fh_step(0))
#define af_draw(sprite,x,y,layer) E8_DRAW((u32)AF_CONT<<16|(sprite),x,y,100,100,0,0,100,0,0,0,layer)
#define af_part(sprite,x,y,u,w,h,layer) E8_BLIT((u32)AF_CONT<<16|(sprite),x,y,100,100,0,0,u,0,w,h,100,0,0,0,layer)
#endif

/* 0x1fa5ac, where the play scene asks for the display mode */
u32 arcade_frame_mode(u8 *system)
{
    u32 mode=af_mode(system);
    if(skin.frame_pack!=3 || af_double() || af_players()!=1)return mode;
    af_next=mode==1?AF_LEFT:AF_FULL;
    return 1;
}

/* a sprite of the song's layers, made for the standard layout's movie window (162, 0, 314 x 416): moved and sized with
 * the movie. af_layers is 1 while they are drawn (0x1f3594, songdb.S) */
u32 af_layers;
void arcade_frame_layer(s32 *p)
{
    if(!af_layers||!arcade_frame_on)return;
    p[0]=af_movie[0]+(p[0]-162)*af_movie[2]/314;
    p[1]=af_movie[1]+p[1]*af_movie[3]/416;
    p[4]=(p[4]*af_movie[2]+313)/314;                            /* rounded up: no gaps between tiles */
    p[5]=(p[5]*af_movie[3]+415)/416;
    p[10]=0;                                                    /* no cut to the old window */
}

static s32 af_graph(void)
{
    for(s32 i=0;i<af_loads();i++){if(af_loaded(i)==AF_GRAPH)return 1;LOOP_PAD();}
    return 0;
}

/* the movie: beside the lane panel, or between it and the score graph */
static void af_place_movie(s32 graph)
{
    static const short window[2][2][4]={{{168,0,480,480},{85,0,480,480}},{{137,44,366,366},{104,44,366,366}}};
    const short *w=window[arcade_frame_on-1][graph];
    for(u32 i=0;i<4;i++){af_movie[i]=w[i];LOOP_PAD();}
}

/* after the scene's geometry, before its containers are queued */
static void arcade_frame_select(u8 *play)
{
    u32 *entry=af_entry;
    arcade_frame_on=af_next;af_next=AF_OFF;
    if(!af_file[1]){af_file[0]=entry[1];af_file[1]=entry[2];}
    const u32 *file=arcade_frame_on?skin.frame_file[arcade_frame_on-1]:af_file;
    entry[1]=file[0];entry[2]=file[1];
    if(!arcade_frame_on)return;
    play[9]=play[4]=0;
    af_place_movie(0);
}

/* right-aligned; least = the digits always shown */
static s32 af_number(s32 value,s32 least,u32 first,s32 step,s32 x,s32 y,u32 layer)
{
    if(value<0)value=0;
    for(s32 n=0;n<least||value;n++){x-=step;af_draw(first+value%10,x,y,layer);value/=10;LOOP_PAD();}
    return x;
}

static s32 arcade_hud(const s32 *node)
{
    static u8 *scene;
    static s32 seen;
    static const u8 widths[]={31,24,34,39,54};                      /* the names' */
    u32 layer=(u16)node[13];
    s32 gauge=E8_GAUGE_VALUE(),hard=E8_HARD(),tick=E8_TICK(),lit,frame=E8_FRAME(),end=E8_END(),difficulty=E8_DIFFICULTY(),speed,x,graph=af_graph();
    s32 great=E8_JUDGEMENT(1),just=E8_JUDGEMENT(0),good=E8_JUDGEMENT(2);
    const u8 *record=rec_of(0,af_song());
    if(gauge<0)gauge=0;
    if(gauge>100)gauge=100;
    lit=hard?gauge/2:eighth_gauge_edge(gauge/2,tick,scene!=E8_PLAY||tick<seen,just+great+good,E8_JUDGEMENT(3)+E8_JUDGEMENT(4));
    scene=E8_PLAY;seen=tick;
    af_place_movie(graph);
    /* one layer draws its newest packet first: front to back here is back to front there */
    af_number(gauge,1,AF_PERCENT,10,163,386,layer);
    af_number(just*2+great,4,AF_SCORE,12,105,427,layer);
    speed=(s32)((af_speed()+2000)/4000);
    if(speed<1000)x=af_number(speed%100,2,AF_SPEED,10,157,427,layer);
    else x=af_number(speed%100/10,1,AF_SPEED,10,157,427,layer);
    x-=3;af_draw(AF_DOT,x,433,layer);
    af_number(speed/100,1,AF_SPEED,10,x-1,427,layer);
    af_number(E8_BPM(),1,AF_BPM,13,341,432,layer);
    af_number(*(const short *)(record+0x42),1,AF_SPEED,10,302,434,layer);
    af_number(*(const short *)(record+0x44),1,AF_SPEED,10,370,434,layer);
    if(arcade_frame_on==AF_FULL && !graph && (u32)difficulty<5){
        af_draw(AF_NAMES+difficulty,484-widths[difficulty]/2,20,layer);
        x=af_number(af_chart_level(af_song(),0,difficulty),1,AF_SPEED,10,500,31,layer);
        af_draw(AF_LEVEL,x-17,33,layer);
    }
    if(end>0){
        if(frame<0)frame=0;
        if(frame>end)frame=end;
        af_draw(AF_TIMER,16,24+frame*274/end,layer);
    }
    if(lit>0)af_part(hard?AF_HARD:AF_LIT,17,399,0,lit*3,10,layer);
    af_draw(hard?AF_HARD_DIM:AF_DIM,17,399,layer);
    return 0;
}
