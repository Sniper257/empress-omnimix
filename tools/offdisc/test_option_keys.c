/* Host test of option_keys.c: the chosen rows, the ASSIST key's order, LEGACY NOTE's chart. */
#include <assert.h>
#include <stdio.h>
#include <string.h>
typedef unsigned u32;typedef int s32;typedef unsigned char u8;
#define LOOP_PAD()
#include "looks.h"
#define ARCADE_WINDOW look_any()
#define RM_ON 1u
#define RM_LIFT 2u
#define RM_DETAIL 4u
#define RM_RRAN 8u
#define RM_EXHARD 16u
#define RM_ASSIST 32u
static u32 remod,exact;
#define accurate() exact
#define RM_ACTIVE(bit) ((remod&(bit))!=0)
#define I32(p) (*(s32 *)(p))
static struct {u32 menu_look;} skin={GAME_SIRIUS};
static u8 windows[0x600];
static s32 block[28],mode,easy,hard;
#define OPTION_KEYS_TEST
#define OK_WINDOWS windows
#define ok_mode() mode
#define ok_block() block
#define ok_easy(o,p) easy
#define ok_hard(o,p) hard
static u8 pads[2][0x1c0];static u32 clock_now,types[2];
#define TB_PAD(s) pads[s]
#define tb_clock() clock_now
#define tb_store(at,value) (*(at)=(value))
#define tb_types types
static u32 heard;void assist_sound(u32 sound);
#define ok_sound(id) (heard=(id))
static void assist_native(s32 p){s32 *w=block+p*14,v=((w[7]|w[8]<<1)+1)&3;w[7]=v&1;w[8]=v>>1;if(v)heard=0x10007;else assist_sound(0x10008);}
#define ok_assist_native(p) assist_native(p)
#define ok_assist_line(p) assist_native(p)
static s32 cells;                       /* whether the window shown is the console's own */
static u8 node_seen[0x30];
#define ok_node_native(node,layer) memcpy(node_seen,node,sizeof node_seen)
#define ok_cell_native(node,sprite,x,y,wide,high,turn) ((void)0)
void option_cell(void *node,u32 sprite,s32 x,s32 y,s32 wide,s32 high,s32 turn);
static void class_native(void){for(s32 i=0;i<28;i++)if(i%14!=0&&i%14!=3&&i%14!=4&&i%14!=9)block[i]=0;}     /* 0x207010 */
#define ok_class_native() class_native()
static short lift_art;                  /* whether the Builder made LIFT's pictures */
static u32 training[3][8];
#define OK_TRAINING (&training[0][0])
static s32 red_art=1;
static s32 box_art=1;
static void sprite_size(u32 sprite,short *size){
    if(sprite==(skin.menu_look?OK_BOXES:0x1290000u+78)){size[2]=box_art?177:30;size[3]=85;return;}
    if(sprite>>16==0x126||sprite==0x1290000u+208){size[2]=lift_art;size[3]=26;return;}
    if(sprite==0x1290000u+209){size[2]=red_art?106:46;size[3]=red_art?20:52;return;}
    size[2]=sprite==0x1290000u+78+3*38+1+6?111:sprite==0x1290000u+78+3*38+1+8?221:101;size[3]=24;}
static s32 windows_seen[3];
static void windows_native(s32 layer){windows_seen[0]=I32(windows+0x50);windows_seen[1]=I32(windows+0x54);windows_seen[2]=layer;
    if(cells){option_cell(0,0x1290000u+27,206,176,0,0,0);option_cell(0,0x1290000u+24,206,263,0,0,0);}}
#define ok_windows_native(layer) windows_native(layer)
static s32 dark;
#define ok_black(opacity,layer) (dark=(opacity),(void)(layer))
#define OK_SHADED 1
static struct {u32 sprite;s32 x,y;} drawn[64];static s32 n;
#define BADGE_DRAW_AT(s,x_,y_,a,b,c,d,o,q,m,r,l) (drawn[n].sprite=(s),drawn[n].x=(x_),drawn[n++].y=(y_),(void)(o),(void)(l))
static u32 *packets;
#define ok_packets packets
static u8 graphs=1;
#define ok_graphs graphs
#include "option_keys.c"

static u32 chart[128];
static u32 *put(u32 *e,u32 tick,u32 side,u32 lane){e[0]=tick;e[1]=side|lane<<4;return e+2;}
static void make(u32 count,const hold_def *holds)
{
    u32 *e=put(chart,10,0,1);
    e=put(e,20,0,3);e=put(e,40,0,3);                        /* a hold on key 3, its end */
    e=put(e,40,0,2);e=put(e,50,1,7);e=put(e,60,1,7);e=put(e,70,1,7);      /* scratches of the other side: two sections, the last's end */
    e=put(e,80,6,0);e=put(e,0x7fff,0,0);
    e[0]=0x4c484d4du;e[1]=count<<16|1;memcpy(e+2,holds,count*sizeof *holds);
}
static u32 notes(u32 *kept){u32 k=0,*e=chart;for(;*e!=0x7fff;e+=2)k+=(e[1]&15)<2;*kept=e[3]>>16;assert(e[2]==0x4c484d4du);return k;}

/* LIFT among the covers of a PS2 game: after HIDDEN+ and SUDDEN+ together, with its own pictures */
static void test_lift(void)
{
    static const s32 next[9][3]={{0,0,-1},{1,0,-1},{0,1,-1},{1,1,-1},{2,0,-1},{0,2,-1},{2,2,3},{3,0,3|2<<16},{3,2,0}};
    static const short wide[3]={220,108,83};
    s32 i,kind;
    for(i=0;i<9;i++)assert(lift_step(next[i][0],next[i][1])==next[i][2]);
    assert(ok_there(OK_RANGE,6)&&ok_there(OK_RANGE,7));
    lift_art=0;assert(!lift_cell());lift_art=111;assert(lift_cell()==OK_LIFT&&OK_LIFT==0x1290000u+208);
    for(kind=0;kind<3;kind++){
        for(i=0;i<7;i++)training[kind][i]=100*kind+i;
        lift_art=wide[kind];
        for(i=0;i<7;i++)assert(*training_cover(i,kind)==(u32)(100*kind+i));
        assert(*training_cover(7,kind)==0x1260000u+340+2*kind&&*training_cover(8,kind)==0x1260000u+341+2*kind);
        lift_art=0;assert(*training_cover(8,kind)==(u32)(100*kind));                                     /* a game folder from before */
    }
}

/* the windows at the places of the game's arcade: corners and cuts of all that was drawn of them */
static void test_places(void)
{
    #define CORNER(x,y) (0x6bf8+(x)*16)|(0x70f8+(y)*16)<<16,0x13880,5,0
    #define CUT(x,y,r,b) (x)|(r)<<16,(y)|(b)<<16,0x40,0
    #define PACKET(quads) 0x20000000|(quads),0x35e990,5,0,0x8000|((quads)-1),0x10ab4000,14,0                    /* the link's last words are left over from before */
    static u32 list[]={PACKET(5),CORNER(177,90),CORNER(464,367),CUT(241,209,250,226),CUT(0,369,639,479),PACKET(3),CORNER(353,90),CORNER(640,367),0x20000002,5,5,0,0x8001,0,2,0,CORNER(177,90)};
    static const u32 alone[]={PACKET(5),CORNER(174,84),CORNER(461,361),CUT(238,203,247,220),CUT(0,367,639,479),PACKET(3),CORNER(350,84),CORNER(637,361),0x20000002,5,5,0,0x8001,0,2,0,CORNER(177,90)};
    u32 as[sizeof list/4],game;
    memcpy(as,list,sizeof as);packets=as+sizeof as/4;
    for(game=0;game<2;game++){skin.menu_look=game;option_place(as,0);option_place(as,1);assert(!memcmp(as,list,sizeof as));}
    for(game=2;game<4;game++){memcpy(as,list,sizeof as);packets=as+sizeof as/4;skin.menu_look=game;option_place(as,0);assert(!memcmp(as,alone,sizeof as));}
    {u32 two[]={PACKET(6),CORNER(0,90),CORNER(330,367),CORNER(353,90),CORNER(640,367),CUT(353,110,639,360)};
    static const u32 moved[]={PACKET(6),CORNER(17,84),CORNER(347,361),CORNER(337,84),CORNER(624,361),CUT(337,104,639,354)};
    packets=two+sizeof two/4;option_place(two,1);assert(!memcmp(two,moved,sizeof two));}
    for(game=0;game<4;game++){              /* the boxes at the foot: both, the second alone with its plate; in an arcade's look and in EMPRESS's, which are neither lower nor whole */
        u32 alone=game&1,arcade=game<2;
        u32 foot[]={PACKET(9),CUT(0,369,639,479),CORNER(alone?215:82,365),CORNER(alone?426:343,450),CUT(168,391,639,440),CORNER(alone?299:185,415),CORNER(alone?408:267,433),CORNER(alone?215:347,365),CORNER(alone?426:558,450)};
        s32 down=arcade?2:0,top=arcade?367:369,x=alone?141:11,by=alone?-105:-71,last=alone?141:273;
        u32 there[]={PACKET(9),CUT(0,top,639,479),CORNER(x,365+down),CORNER(x+(alone?211:261),450+down),CUT(168+(alone?-74:-71),391+down,639,440+down),
            CORNER((alone?299:185)+by,415+down),CORNER((alone?408:267)+by,433+down),CORNER(last,365+down),CORNER(last+211,450+down)};
        skin.menu_look=arcade?1+alone:0;graphs=!alone;packets=foot+sizeof foot/4;option_place(foot,0);assert(!memcmp(foot,there,sizeof foot));
    }
    {u32 plate[]={PACKET(3),CORNER(431,415),CORNER(540,433)};static const u32 there[]={PACKET(3),CORNER(326,417),CORNER(435,435)};
    skin.menu_look=3;graphs=1;packets=plate+sizeof plate/4;option_place(plate,0);assert(!memcmp(plate,there,sizeof plate));
    box_art=0;skin.menu_look=1;{u32 old[]={PACKET(3),CORNER(431,415),CORNER(540,433)},same[sizeof old/4];memcpy(same,old,sizeof old);packets=old+sizeof old/4;option_place(old,0);assert(!memcmp(old,same,sizeof old));}box_art=1;skin.menu_look=3;}
    graphs=1;
    memset(block,0,sizeof block);memset(ok_list,0,sizeof ok_list);mode=4;I32(windows+0x50)=I32(windows+0x54)=1;I32(windows+0x3c)=4;I32(windows+0x24)=OK_X;
    option_keys(1,353,10);block[OK_SPEED]=3;n=0;option_keys(1,353,10);assert(drawn[n-1].x==353+195);                /* moved with the rest to 337 + 195 */
    skin.menu_look=1;option_keys(1,353,10);n=0;option_keys(1,353,10);assert(drawn[n-1].x==337+195);packets=0;
}
/* one player's window has the arcade's form for its side */
static void test_frames(void)
{
    ok_node node={.sprite={0x1290000},.x=464,.y=90,.wide=100,.high=100},head={.sprite={0x1290000+OK_HEADED+1},.x=184,.y=90},*seen=(ok_node *)node_seen;
    memset(windows,0,sizeof windows);skin.menu_look=2;mode=0;
    option_frame(&node,7);assert(seen->x==464+OK_FRAME && seen->wide==-100 && seen->high==100 && node.wide==100);
    option_frame(&head,7);assert(seen->sprite[0]==0x1290000+OK_HEADED && seen->x==350);
    for(mode=1;mode<6;mode++)if(mode!=2){option_frame(&head,7);assert(seen->x==184);}
    mode=0;I32(windows+0x50)=1;option_frame(&head,7);assert(seen->x==184);
    I32(windows+0x50)=0;skin.menu_look=1;option_frame(&node,7);assert(seen->wide==100);
}
/* the console's own window: LEGACY NOTE in ASSIST's line and its press */
static void test_cells(void){
 s32 *shown=(s32 *)(windows+0x50),*keys=(s32 *)(windows+0x48),i;
 memset(block,0,sizeof block);memset(windows,0,sizeof windows);shown[0]=1;cells=1;mode=0;easy=hard=n=0;
 option_windows(10);assert(n==1 && drawn[0].sprite==OK_CELLS && drawn[0].x==206 && drawn[0].y==263);
 for(i=0;i<3;i++)assist_line(0);
 assert(!block[7] && !block[8] && block[9]);
 n=0;option_windows(10);assert(n==3 && drawn[1].sprite==OK_CELLS+3 && drawn[2].sprite==OK_CELLS+6 && drawn[2].x==206+147);
 keys[0]=1;n=0;cells=0;option_windows(10);assert(!n);
 memset(block,0,sizeof block);memset(windows,0,sizeof windows);
}
/* SELECT pressed twice steps through FAST and SLOW; once it reaches the game late, and only once */
static u32 taps(u32 ticks,u32 s,u32 press)      /* one read of the controllers: what the game gets of SELECT */
{
    clock_now+=ticks;memset(pads,0,sizeof pads);pads[s][TB_PRESSED]=(u8)press;tb_shown=2;timing_taps();return pads[s][TB_PRESSED];
}
static void test_taps(void)
{
    const u32 frame=TB_SECOND/60;u32 i,got;
    memset(block,0,sizeof block);memset(windows,0,sizeof windows);memset(tb_tap,0,sizeof tb_tap);
    I32(windows+0x50)=1;I32(windows+0x54)=2;I32(windows+0x38)=I32(windows+0x3c)=4;mode=4;
    remod=RM_ON;                                                            /* ACCURACY MODE: OFF, A, B, C, in the save */
    assert(timing_type(0)==0);
    for(i=1;i<6;i++){got=taps(frame,0,1);got|=taps(frame*13,0,0);got|=taps(frame,0,1);for(u32 k=0;k<30;k++)got|=taps(frame,0,0);assert(!got&&timing_type(0)==i%4&&!timing_type(1));assert(heard==(i%4?0x10007u:0x10008u));}
    for(i=1;i<4;i++){clock_now=0u-frame*i;got=taps(0,1,1);for(u32 k=0;k<14;k++)assert(!taps(frame,1,0)&&!got);assert(taps(frame,1,0)==1);for(u32 k=0;k<30;k++)assert(!taps(frame,1,0));}      /* also over the clock's end */
    assert(!timing_type(1));
    assert(!taps(0,0,1));assert(taps(frame*20,0,1)==1);assert(!taps(frame,0,0)&&taps(frame*15,0,0)==1&&timing_type(0)==1);      /* a slow second one is another */
    assert(!taps(0,0,1)&&!taps(frame,1,1)&&timing_type(0)==1&&!timing_type(1));clock_now+=frame*60;taps(0,0,0);taps(0,1,0);     /* two players' do not count together */
    mode=3;taps(0,1,1);taps(frame,1,1);assert(timing_type(0)==2&&!timing_type(1));mode=4;                                 /* DOUBLE has one, on either side */
    I32(windows+0x38)=3;assert(taps(0,0,1)==1);I32(windows+0x38)=4;                                                         /* the window is on its way: as ever */
    memset(pads,0,sizeof pads);pads[0][TB_PRESSED]=1;tb_shown=0;timing_taps();assert(pads[0][TB_PRESSED]==1);              /* no window */
    remod=RM_ON|RM_DETAIL;*tb_kept(0)=3;assert(!timing_type(0));for(i=1;i<5;i++){timing_step(0);assert(timing_type(0)==i%3);}         /* ReMOD's OFF, A, B */
    remod=0;types[0]=types[1]=3;assert(!timing_type(0));for(i=1;i<5;i++){timing_step(1);assert(timing_type(1)==i%4&&types[1]==((i+3)&3)&&types[0]==3);}     /* ours, in the settings */
    types[1]=3;memset(block,0,sizeof block);
}
static void test_box(void)
{
    static const struct {s32 mode,boxed,x;} at[]={{0,1,451},{1,1,451},{2,1,451},{3,0,451},{4,0,231},{5,1,319}};
    u32 i,k;
    memset(windows,0,sizeof windows);memset(block,0,sizeof block);remod=RM_ON;graphs=1;I32(windows+0x50)=1;
    for(k=0;k<4;k++)for(i=0;i<6;i++){
        skin.menu_look=k;mode=at[i].mode;OK_WINDOWS[0x1c]=(u8)at[i].boxed;I32(windows+0x28)=30;I32(windows+0x548)=30;
        *tb_kept(0)=0;*tb_kept(1)=2;n=0;tb_shown=0;timing_box(8);
        assert(tb_shown==2&&drawn[0].sprite==TB_BOX+(mode>3)&&drawn[0].x==at[i].x&&drawn[0].y==(k?367:365));
        assert(n==(mode==1||mode>3?2:1));if(n==2)assert(drawn[1].sprite==TB_PLATE+1&&drawn[1].x==at[i].x+(mode>3?70:53)&&drawn[1].y==drawn[0].y+(mode>3?57:50));
    }
    mode=0;for(i=0;i<TB_CYCLE;i++){I32(windows+0x548)=(s32)i;n=0;timing_box(8);assert(n==(i<6||(i>=12&&i<18)?2:1));}                 /* two flashes */
    I32(windows+0x28)=0;n=0;timing_box(8);assert(!n);I32(windows+0x28)=30;box_art=0;tb_shown=0;timing_box(8);assert(!n&&!tb_shown);box_art=1;
    remod=0;skin.menu_look=1;memset(windows,0,sizeof windows);memset(block,0,sizeof block);
}
/* HAZARD's light is red in ACCURACY MODE alone, in both windows, and no other option's is */
static void test_hazard(void){
 s32 i,k,p;
 memset(block,0,sizeof block);memset(windows,0,sizeof windows);memset(ok_list,0,sizeof ok_list);
 I32(windows+0x54)=1;I32(windows+0x3c)=4;I32(windows+0x24)=OK_X;mode=easy=0;skin.menu_look=1;
 for(k=0;k<8;k++){                      /* bits: ACCURACY MODE, HAZARD, its art */
  u32 red=0,yellow=0,want=k==7;
  exact=k&1;red_art=k>>2;hard=0;option_keys(1,177,10);
  hard=k&2?2:1;n=0;option_keys(1,177,10);
  for(i=0;i<n;i++){red+=drawn[i].sprite==OK_RED+1||drawn[i].sprite==OK_RED+2;yellow+=drawn[i].sprite==OK_NAME+9||drawn[i].sprite==OK_YELLOW+9;}
  assert(red==(want?2u:0u)&&yellow==(want?0u:2u));
  assert(option_hazard()==((k&5)==5?OK_RED:0x1290027u));
 }
 for(p=0;p<OK_GROUPS;p++)for(i=0;i<OK_FIRST[p+1]-OK_FIRST[p];i++)if(p!=OK_GAUGE||i!=OK_HARD)assert(ok_lit(0,p,i,1)==OK_NAME+OK_FIRST[p]+i);
 skin.menu_look=0;assert(option_hazard()==0x1290027u);
 skin.menu_look=1;exact=0;hard=0;
}
int main(void)
{
    static const hold_def holds[3]={{20,40,3,0,0},{50,60,15,1,0},{60,70,15,1,0}};
    u32 kept;s32 i;
    assert(sizeof(hold_def)==12);
    make(3,holds);legacy_chart(chart);assert(notes(&kept)==7&&kept==3&&!legacy_used&&legacy_counts(1)&&!legacy_assist(0)&&legacy_assist(1));       /* off */
    block[OK_LEGACY]=1;mode=0;
    make(3,holds);legacy_chart(chart);assert(notes(&kept)==5&&!kept&&legacy_used&&!legacy_counts(1)&&legacy_assist(0));
    assert(chart[2]==20&&chart[4]==40&&chart[5]==(2<<4)&&chart[6]==50&&chart[8]==60&&chart[10]==80);
    legacy_chart(chart);assert(notes(&kept)==5&&!legacy_used);                                              /* a chart without any */
    mode=1;make(3,holds);legacy_chart(chart);assert(notes(&kept)==7);                                       /* player 2 has not */
    mode=2;block[OK_BATTLE]=1;make(3,holds);legacy_chart(chart);assert(notes(&kept)==6&&kept==2);           /* BATTLE: one side */
    block[OK_BATTLE]=0;make(3,holds);legacy_chart(chart);assert(notes(&kept)==5&&!kept);
    skin.menu_look=0;make(3,holds);legacy_chart(chart);assert(notes(&kept)==7);skin.menu_look=1;

    for(i=0;i<28;i++)block[i]=1;
    class_options();                                                                                        /* a class: speed, HIDDEN, SUDDEN */
    for(i=0;i<28;i++)assert(block[i]==(i%14==0||i%14==3||i%14==4));
    memset(block,0,sizeof block);mode=0;block[OK_LEGACY]=1;
    {   /* a backspin scratch's end sounds by itself, a multi-spin one's joint and a key's end do not */
        static const hold_def spins[4]={{20,40,3,0,0},{20,50,7,1,0},{60,70,7,1,0},{70,80,7,1,0}};
        u32 *e=put(chart,10,2,7),i;e[-1]|=5<<16;
        e=put(e,20,0,3);e=put(e,20,0,7);e=put(e,30,2,7);e[-1]|=9<<16;e=put(e,40,0,3);e=put(e,50,0,7);
        e=put(e,60,0,7);e=put(e,70,0,7);e=put(e,71,0,7);e=put(e,80,0,7);e=put(e,90,6,0);e=put(e,0x7fff,0,0);
        e[0]=0x4c484d4du;e[1]=4<<16|1;memcpy(e+2,spins,sizeof spins);
        legacy_chart(chart);
        static const u32 left[10][2]={{10,0x50072},{20,0x30},{20,0x70},{30,0x90072},{50,0x90087},{60,0x70},{70,0x70},{80,0x90087},{90,6},{0x7fff,0}};
        for(i=0;i<10;i++)assert(chart[i*2]==left[i][0]&&chart[i*2+1]==left[i][1]);
        assert(legacy_used);
    }
    memset(block,0,sizeof block);mode=0;
    {static const signed char order[8]={0,1,2,3,4,5,6,-1};for(i=0;i<8;i++){assist_key(0);assert(ok_chosen(block,0,OK_ASSIST)==order[i]&&heard==(i<7?0x10007u:0x10008u));if(i==6)assert(block[OK_SCRATCH]&&block[OK_5KEYS]&&block[OK_LEGACY]);}}
    for(i=0;i<8;i++){static const s32 values[8][2]={{0,0},{1,0},{5,0},{3,0},{0,1},{1,1},{5,1},{3,1}};block[OK_RANDOM]=values[i][0];block[OK_MIRROR]=values[i][1];assert(ok_chosen(block,0,OK_STYLE)==i-1);}
    for(i=0;i<9;i++){static const s32 values[9][2]={{0,0},{1,0},{0,1},{1,1},{2,0},{0,2},{2,2},{3,0},{3,2}};block[OK_HIDDEN]=values[i][0];block[OK_SUDDEN]=values[i][1];assert(ok_chosen(block,0,OK_RANGE)==i-1);}
    easy=2;assert(ok_chosen(block,0,OK_GAUGE)==0);easy=1;assert(ok_chosen(block,0,OK_GAUGE)==1);hard=1;assert(ok_chosen(block,0,OK_GAUGE)==2);hard=3;assert(ok_chosen(block,0,OK_GAUGE)==3);

    memset(block,0,sizeof block);I32(windows+0x54)=1;I32(windows+0x3c)=4;I32(windows+0x24)=OK_X;               /* one player's window */
    n=0;option_keys(1,177,10);{s32 names=n;block[OK_SPEED]=3;n=0;option_keys(1,177,10);assert(n==names+1+1+10+1&&drawn[0].sprite!=OK_ROW);}
    assert(ok_list[1].group==OK_SPEEDS&&drawn[n-1].sprite==OK_ROW+37&&drawn[n-1].x==177+266&&drawn[n-1].y==117+14+9*24);
    for(i=0;i<OK_FADE;i++) {n=0;option_keys(1,177,10);}
    for(i=4;i<7;i++) {block[OK_SPEED]=i;n=0;option_keys(1,177,10);assert(ok_list[1].left<OK_FRAMES-OK_FADE);}      /* stepping on: not faded in again */
    block[OK_SPEED]=0;n=0;option_keys(1,177,10);assert(ok_list[1].left>OK_FRAMES/2);                              /* also to off */
    for(i=0;i<OK_FRAMES;i++){n=0;option_keys(1,177,10);}
    assert(n<4);
    I32(windows+0x24)=100;block[OK_SPEED]=4;n=0;option_keys(1,177,10);I32(windows+0x24)=OK_X;n=0;option_keys(1,177,10);assert(n<4);    /* changed elsewhere */
    {   /* DOUBLE: one window for both sides with a STYLE each, the list in two columns */
        s32 *shown=(s32 *)(windows+0x50),*keys=(s32 *)(windows+0x48),names;
        memset(block,0,sizeof block);memset(ok_list,0,sizeof ok_list);
        easy=hard=0;mode=2;shown[0]=1;shown[1]=2;keys[0]=keys[1]=1;I32(windows+0x24)=OK_X;
        I32(windows+0x28)=0;I32(windows+0x2c)=6;option_windows(10);assert(dark==25);I32(windows+0x2c)=30;option_windows(10);assert(dark==50);
        option_windows(10);assert(windows_seen[0]==0&&windows_seen[1]==3&&windows_seen[2]==10&&shown[0]==1&&shown[1]==2&&ok_shared);
        shown[0]=0;shown[1]=3;n=0;option_keys(1,177,10);names=n;assert(names==1&&drawn[0].sprite==OK_SIDES);
        block[OK_WORDS+OK_RANDOM]=1;n=0;option_keys(1,177,10);
        assert(ok_list[1].group==OK_STYLE&&drawn[1].sprite==OK_NAME&&drawn[1].x==177+57);                  /* the right one's, in STYLE-R */
        for(i=0,names=0;i<n;i++)names+=drawn[i].sprite==OK_YELLOW&&drawn[i].x==177-87+101;
        assert(names==1);
        block[OK_MIRROR]=1;n=0;option_keys(1,177,10);assert(drawn[1].sprite==OK_NAME+3&&drawn[1].x==178);
        shown[0]=1;shown[1]=2;keys[1]=0;option_windows(10);assert(!ok_shared&&windows_seen[0]==1);         /* a side with the list */
        keys[1]=1;mode=4;option_windows(10);assert(!ok_shared);
    }
    test_hazard();test_taps();test_box();test_cells();test_lift();test_places();test_frames();puts("option keys: ok");return 0;
}
