/* Host harness for arcade_frame.c: prints the movie window, the frame file and every sprite drawn (test_arcade_frame.py).
 * argv: f(ull) / l(eft), score graph 0/1, hard gauge 0/1, players mask */
#include <stdio.h>
#include <string.h>
typedef unsigned char u8;typedef unsigned short u16;typedef unsigned u32;typedef int s32;typedef signed char s8;
#define LOOP_PAD() ((void)0)
#define AF_TEST
static struct {u32 frame_pack,frame_file[2][2];} skin={3,{{11,12},{21,22}}};
static short af_movie[4];static u32 slot67[4]={67,1,2,0},dmode=1,dbl,players=1;static u8 play[600];static s32 G=78,H,T=100;
#define af_entry slot67
#define af_mode(s) dmode
#define af_loads() n_loads
#define af_loaded(n) 186
#define af_double() dbl
#define af_players() players
#define af_song() 5
#define af_chart_level(a,b,c) 12
#define af_speed() 1736000
#define af_draw(s,x,y,l) printf("D %d %d %d 0 0 0\n",s,x,y)
#define af_part(s,x,y,u,w,h,l) printf("P %d %d %d %d %d %d\n",s,x,y,u,w,h)
#define E8_PLAY play
#define E8_GAUGE_VALUE() G
#define E8_HARD() H
#define E8_TICK() T
#define E8_FRAME() 500
#define E8_END() 1000
#define E8_DIFFICULTY() 4
#define E8_BPM() 190
#define E8_JUDGEMENT(n) (n==0?600:n==1?84:3)
static s32 n_loads;static u8 rec[256];
#define rec_of(a,b) rec
static s32 eighth_gauge_edge(s32 c,s32 t,s32 r,s32 g,s32 b){return c;}
#include "arcade_frame.c"
int main(int n,char **v){s32 node[16]={100};node[13]=16;*(short *)(rec+0x42)=95;*(short *)(rec+0x44)=190;
 dmode=v[1][0]=='f'?2:1;n_loads=v[2][0]-'0';H=v[3][0]-'0';players=v[4][0]-'0';arcade_frame_mode(0);arcade_frame_select(play);if(arcade_frame_on)arcade_hud(node);
 printf("M %d %d %d %d %d %d\n",af_movie[0],af_movie[1],af_movie[2],af_movie[3],slot67[1],slot67[2]);
 {s32 p[12]={162,0,0,0,100,100};p[10]=1;af_layers=1;arcade_frame_layer(p);printf("L %d %d %d %d %d\n",p[0],p[1],p[4],p[5],p[10]);}
 skin.frame_pack=0;arcade_frame_mode(0);arcade_frame_select(play);printf("E %d %d %d\n",arcade_frame_on,slot67[1],slot67[2]);return 0;}
