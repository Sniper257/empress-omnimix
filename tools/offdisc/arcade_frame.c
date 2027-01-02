/* The arcade's SPARKLE SHOWER frame (tools/release/arcade_frame.py) while 1P plays alone: the frame container of the
 * layout the game chose is ours, the movie moves to its window and one callback draws the numbers. Layout 0 (narrow
 * lane, the arcade display mode) has the arcade's whole surround, layout 2 (wide lane, the standard one) the lane panel
 * over a large movie. Included by songdb.c. */
enum { AF_LIT, AF_DIM, AF_LANE_WIDE, AF_LANE, AF_HARD, AF_HARD_DIM, AF_TIMER, AF_DOT, AF_LEVEL,
       AF_PERCENT, AF_SCORE=AF_PERCENT+10, AF_SPEED=AF_SCORE+10, AF_BPM=AF_SPEED+10, AF_NAMES=AF_BPM+10, AF_BACKDROP=AF_NAMES+5 };
enum { AF_OFF, AF_WIDE, AF_FULL };
u32 arcade_frame_on;                    /* AF_*, of the song being played (songdb.S reads it) */
#ifndef AF_TEST
#define af_movie ((short *)0x2ad5f0)    /* x, y, w, h (gp-0x7600), set by 0x1fa1e0 */
#define af_screen ((short *)0x2acef8)   /* x, y, w, h (gp-0x7cf8): what the movie is cut to */
#define af_entry(n) skin_word(SKIN_ENTRIES+(n)*16)
#define af_double ((u32 (*)(void))0x205d50)
#define af_players ((u32 (*)(void))0x202eb0)            /* bit 0 = 1P, bit 1 = 2P */
#define af_graph() (((u32 (*)(void))0x203c10)()!=0)     /* the score graph is shown over the 2P side */
#define af_song ((s32 (*)(void))0x205e00)
#define af_chart_level ((s32 (*)(s32,s32,s32))0x1e3860)
#define af_speed() (fh_floating(0)?fhs.units[0]:fh_step(0))
#define af_view ((void (*)(s32 *,s32,s32))0x22c9a0)
#define af_draw(sprite,x,y,layer) E8_DRAW(af_sprites|(sprite),x,y,100,100,0,0,100,0,0,0,layer)
#define af_part(sprite,x,y,u,w,h,layer) E8_BLIT(af_sprites|(sprite),x,y,100,100,0,0,u,0,w,h,100,0,0,0,layer)
#endif

/* [AF_* - 1][score graph]: the movie, and the part of it left free for the song's layers. The wide layout's graph (from
 * x 275) hides the movie; af_backdrop fills what it leaves free. */
static const struct { short movie[4],pane[4]; } af_window[2][2]={
    {{{282,-4,366,488},{291,0,349,480}},{{300,10,280,300},{300,10,280,300}}},
    {{{137,44,366,366},{180,44,323,366}},{{104,44,366,366},{180,44,290,366}}}};
static const short af_backdrop[6][2]={{288,410},{288,322},{390,380},{552,380},{590,0},{590,322}};
static u32 af_sprites,af_shown;                         /* container of the frame << 16; af_window's score graph */

/* right ends and digit steps */
static const struct af_places { short percent,percent_step,score,score_step,speed,speed_step,bpm,bpm_step,min,max,range_step,
                                      timer,gauge,gauge_w; } af_places[2]={
    {263,15,169,18,258,15,495,20,441,543,14,29,29,241},
    {163,10,105,12,157,10,341,13,302,370,10,16,17,150}};

/* after the scene's geometry, before its containers are queued */
static void arcade_frame_select(u8 *play)
{
    static u32 native[2][2];
    s32 layout=I32(play);
    arcade_frame_on=skin.frame_pack!=3||af_double()||af_players()!=1?AF_OFF:layout==0?AF_FULL:layout==2?AF_WIDE:AF_OFF;
    for(u32 i=0;i<2;i++){
        u32 *entry=af_entry(69-2*i);                    /* layout 2's, layout 0's */
        if(!native[i][1]){native[i][0]=entry[1];native[i][1]=entry[2];}
        const u32 *file=arcade_frame_on==i+1?skin.frame_file[i]:native[i];
        entry[1]=file[0];entry[2]=file[1];
    }
    af_screen[2]=layout==2&&!arcade_frame_on?602:640;   /* the game's own cut for layout 2, in place of 0x1fa150's */
    af_screen[3]=arcade_frame_on?480:422;
    if(!arcade_frame_on)return;
    play[9]=play[4]=0;
    af_sprites=(arcade_frame_on==AF_WIDE?69u:67u)<<16;
    af_shown=af_graph();
    for(u32 i=0;i<4;i++){af_movie[i]=af_window[arcade_frame_on-1][af_shown].movie[i];LOOP_PAD();}
}

/* a whole number (1..) as a float's bits */
static s32 af_float(u32 n)
{
    u32 exponent=150;
    while(!(n&0x800000)){n<<=1;exponent--;LOOP_PAD();}
    return (s32)(exponent<<23|(n&0x7fffff));
}

/* the layers at a movie's place m, seen in the pane */
static void af_place(s32 *view,const short *m,const short *pane)
{
    s32 zoom_x=(m[2]*100+313)/314,zoom_y=(m[3]*100+415)/416;
    view[0]=m[0]+m[2]/2-319*zoom_x/100;
    view[1]=m[1]+m[3]/2-208*zoom_y/100;
    view[2]=af_float((u32)zoom_x);view[3]=af_float((u32)zoom_y);
    for(u32 i=0;i<4;i++){((short *)(view+4))[i]=pane[i];LOOP_PAD();}
}

/* in place of 0x22c9a0(view, layout, ..), the placing of the song's layers over its movie: view = {s32 x, y; float
 * zoom x, y in percent; s16 pane x, y, w, h}. They are drawn for layout 0, where the movie is 314 x 416 at 162, 0 */
void arcade_layers_place(s32 *view,s32 layout,s32 option)
{
    af_view(view,layout,option);
    if(party_play_on()){party_layers(view);return;}
    if(!arcade_frame_on)return;
    af_place(view,af_window[arcade_frame_on-1][af_shown].movie,af_window[arcade_frame_on-1][af_shown].pane);
}

/* right-aligned; least = the digits always shown */
static s32 af_number(s32 value,s32 least,u32 first,s32 step,s32 x,s32 y,u32 layer)
{
    if(value<0)value=0;
    for(s32 n=0;n<least||value;n++){x-=step;af_draw(first+value%10,x,y,layer);value/=10;LOOP_PAD();}
    return x;
}

/* Lincle's own frames (lincle_play.py): the lowest and the highest tempo and their words, where it changes; from the
 * first digit of the BPM, the arcade's places (its program 1005876b). node: that digit's callback */
static void tempo_range(const s32 *node)
{
    enum { DIGITS=183<<16|134, WORDS=DIGITS+10, STEP=7 };
    static const signed char at[3][6]={{-31,58,5,-30,58,-1},{-30,59,5,-31,57,-5},{-29,60,6,-30,58,-4}};     /* digits' x, y, words' x, y */
    const short *bpm;
    s32 style=0,k,i;
    if(skin.letters!=GAME_LINCLE||!skin.frame_pack)return;
    if(skin.frame_pack!=EVENT_FRAME_PACK||!sdb.event)style=skin.frame_pack-LINCLE_FRAME_PACK;
    else {
        while(style<EVENT_FRAMES&&sdb.event->frame[style][0][0]!=af_entry(67)[1]){style++;LOOP_PAD();}
        style++;
    }
    bpm=(const short *)(rec_of(0,af_song())+0x42);
    if(style<0||style>2||bpm[0]<=0||bpm[1]<=0||bpm[0]==bpm[1])return;
    for(k=0;k<2;k++){
        s32 value=bpm[(bpm[0]>bpm[1])^k],x=node[2]+at[style][k]+2*STEP;
        E8_DRAW(WORDS+2*(style>0)+k,node[2]+at[style][3+k],node[3]+at[style][5],100,100,0,0,node[8],0,(u32)node[13],0,node[15]);
        for(i=0;i<3;i++){
            E8_DRAW(DIGITS+value%10,x-i*STEP,node[3]+at[style][2],100,100,0,0,value||!i?node[8]:node[8]*3/10,0,(u32)node[13],0,node[15]);
            value/=10;
            LOOP_PAD();
        }
    }
}

/* Lincle's EX-HARD gauge (its program 10058340), a cell of two percent at a time in place of ReMOD's, which tints the groove gauge's:
 * what is lit glows besides. cell and end count from 1, shown = up to where it is lit just now; node = the gauge's callback */
void exhard_cell(u32 native,s32 x,const s32 *node,s32 cell,s32 end,s32 shown)
{
    enum { CELL=183<<16|130, MARK, WIDE=2, UNLIT=20 };
    u32 sprite=(cell==end?MARK:CELL)+(native>>16==146?WIDE:0);
    s32 lit=cell<shown,tick=E8_TICK()*4%360,glow=sine(tick<180?tick:tick-180);
    if(lit)E8_DRAW(CELL+(native>>16==146?WIDE:0),x,node[3],node[4],node[5],node[6],node[7],node[8]*glow/100,100,(u32)node[13]|2,0,node[15]);
    E8_DRAW(sprite,x,node[3],node[4],node[5],node[6],node[7],lit||cell==end?node[8]:node[8]*UNLIT/100,0,(u32)node[13],0,node[15]);
}

static s32 arcade_hud(const s32 *node)
{
    static u8 *scene;
    static s32 seen;
    static const u8 widths[]={31,24,34,39,54};                      /* the names' */
    const struct af_places *at=&af_places[arcade_frame_on-1];
    u32 layer=(u32)node[15];
    s32 gauge=E8_GAUGE_VALUE(),hard=E8_HARD(),tick=E8_TICK(),lit,frame=E8_FRAME(),end=E8_END(),difficulty=E8_DIFFICULTY(),speed,x;
    s32 great=E8_JUDGEMENT(1),just=E8_JUDGEMENT(0),good=E8_JUDGEMENT(2);
    const u8 *record=rec_of(0,af_song());
    if(gauge<0)gauge=0;
    if(gauge>100)gauge=100;
    lit=hard?gauge/2:eighth_gauge_edge(gauge/2,tick,scene!=E8_PLAY||tick<seen,just+great+good,E8_JUDGEMENT(3)+E8_JUDGEMENT(4));
    scene=E8_PLAY;seen=tick;
    /* one layer draws its newest packet first: front to back here is back to front there */
    af_number(gauge,1,AF_PERCENT,at->percent_step,at->percent,386,layer);
    af_number(just*2+great,4,AF_SCORE,at->score_step,at->score,427,layer);
    speed=(s32)((af_speed()+2000)/4000);
    x=af_number(speed<1000?speed%100:speed%100/10,speed<1000?2:1,AF_SPEED,at->speed_step,at->speed,427,layer)-3;
    af_draw(AF_DOT,x,433,layer);
    af_number(speed/100,1,AF_SPEED,at->speed_step,x-1,427,layer);
    af_number(E8_BPM(),1,AF_BPM,at->bpm_step,at->bpm,432,layer);
    af_number(*(const short *)(record+0x42),1,AF_SPEED,at->range_step,at->min,434,layer);
    af_number(*(const short *)(record+0x44),1,AF_SPEED,at->range_step,at->max,434,layer);
    if(arcade_frame_on==AF_FULL && !af_shown && (u32)difficulty<5){
        af_draw(AF_NAMES+difficulty,484-widths[difficulty]/2,20,layer);
        x=af_number(af_chart_level(af_song(),0,difficulty),1,AF_SPEED,at->speed_step,500,31,layer);
        af_draw(AF_LEVEL,x-17,33,layer);
    }
    if(end>0){
        if(frame<0)frame=0;
        if(frame>end)frame=end;
        af_draw(AF_TIMER,at->timer,24+frame*274/end,layer);
    }
    if(lit>0)af_part(hard?AF_HARD:AF_LIT,at->gauge,399,0,(lit*at->gauge_w+25)/50,10,layer);
    af_draw(hard?AF_HARD_DIM:AF_DIM,at->gauge,399,layer);
    if(arcade_frame_on==AF_WIDE && af_shown)                        /* behind the panel, with the movie */
        for(u32 i=0;i<6;i++){af_draw(AF_BACKDROP+i,af_backdrop[i][0],af_backdrop[i][1],layer+1);LOOP_PAD();}
    return 0;
}
