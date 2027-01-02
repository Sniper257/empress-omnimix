/* Host harness for arcade_frame.c: prints the movie window, the frame files, the layers' place and every sprite drawn
 * (test_arcade_frame.py). argv: play layout, score graph 0/1, hard gauge 0/1, players mask;
 * or T, which of Lincle's frames (3: Resort Anthem's), the song's two tempos;
 * or G, the notes' container, the cell and the scene's tick: Lincle's EX-HARD gauge, lit to its 30th cell of 39 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
typedef unsigned char u8;typedef unsigned short u16;typedef unsigned u32;typedef int s32;typedef signed char s8;
#define LOOP_PAD() ((void)0)
#define I32(p) (*(s32 *)(p))
#define AF_TEST
enum {GAME_LINCLE=3,LINCLE_FRAME_PACK=15,EVENT_FRAMES=6,EVENT_FRAME_PACK=99};
static struct {u32 frame_pack,frame_file[2][2],letters;} skin={3,{{11,12},{21,22}},0};
static struct event {u32 frame[EVENT_FRAMES][1][2];} event={{{{31,1}},{{32,1}},{{33,1}}}};
static struct {struct event *event;} sdb={&event};
#define E8_DRAW(s,x,y,zx,zy,a,b,seen,c,d,e,l) printf("T %d %d %d %d %d%s\n",(s)&0xffff,x,y,seen,l,(c)==100?" 100":"")
static short af_movie[4],af_screen[4]={0,0,640,422};
static u32 slots[2][4]={{67,1,2,0},{69,3,4,0}},players;
static u8 play[600];static s32 hard,graph;
#define af_entry(n) slots[((n)-67)/2]
#define af_double() 0
#define af_players() players
#define af_graph() graph
#define af_song() 5
#define af_chart_level(a,b,c) 12
#define af_speed() 1736000
#define af_view(v,l,o) ((void)0)
#define af_draw(s,x,y,l) printf("D %d %d %d 0 0 0 %d\n",s,x,y,(s32)(l))
#define af_part(s,x,y,u,w,h,l) printf("P %d %d %d %d %d %d %d\n",s,x,y,u,w,h,(s32)(l))
#define E8_PLAY play
#define E8_GAUGE_VALUE() 78
#define E8_HARD() hard
static s32 scene_tick=100;
#define E8_TICK() scene_tick
static s32 sine(s32 degrees){s32 at=degrees*(180-degrees);return 400*at/(40500-at);}
#define E8_FRAME() 500
#define E8_END() 1000
#define E8_DIFFICULTY() 4
#define E8_BPM() 190
#define E8_JUDGEMENT(n) (n==0?600:n==1?84:3)
static u8 rec[256];
#define rec_of(a,b) rec
static s32 eighth_gauge_edge(s32 c,s32 t,s32 r,s32 g,s32 b){(void)t;(void)r;(void)g;(void)b;return c;}
s32 party_play_on(void){return 0;}void party_layers(s32 *view){(void)view;}
#include "arcade_frame.c"

static void state(const char *name)
{
    printf("%s %d %d %d %d %d %d %d\n",name,arcade_frame_on,slots[0][1],slots[0][2],slots[1][1],slots[1][2],af_screen[2],af_screen[3]);
}

int main(int n,char **v)
{
    s32 node[16]={100},view[6]={0};
    float zoom[2];
    if(n!=5)return 2;
    if(v[1][0]=='T'){
        s32 frame=v[2][0]-'0';
        node[2]=296;node[3]=453;node[8]=100;node[15]=28;
        skin.letters=GAME_LINCLE;skin.frame_pack=frame?EVENT_FRAME_PACK:LINCLE_FRAME_PACK;
        if(frame)slots[0][1]=30+(u32)frame;
        ((short *)(rec+0x42))[0]=(short)atoi(v[3]);((short *)(rec+0x42))[1]=(short)atoi(v[4]);
        tempo_range(node);
        return 0;
    }
    if(v[1][0]=='G'){
        node[3]=381;node[8]=100;node[15]=28;scene_tick=atoi(v[4]);
        exhard_cell((u32)atoi(v[2])<<16|586,23,node,atoi(v[3]),39,30);
        return 0;
    }
    node[13]=2;node[15]=28;                                  /* blend, layer */
    *(short *)(rec+0x42)=95;*(short *)(rec+0x44)=190;
    play[0]=v[1][0]-'0';graph=v[2][0]-'0';hard=v[3][0]-'0';players=v[4][0]-'0';
    arcade_frame_select(play);
    printf("M %d %d %d %d\n",af_movie[0],af_movie[1],af_movie[2],af_movie[3]);
    state("S");
    arcade_layers_place(view,play[0],0);
    memcpy(zoom,view+2,8);
    printf("V %d %d %g %g %d %d %d %d\n",view[0],view[1],zoom[0],zoom[1],((short *)view)[8],((short *)view)[9],((short *)view)[10],((short *)view)[11]);
    if(arcade_frame_on)arcade_hud(node);
    skin.frame_pack=0;arcade_frame_select(play);
    state("E");
    return 0;
}
