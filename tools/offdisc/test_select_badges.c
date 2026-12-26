/* Host test of select_badges.c: what is drawn beside the difficulty panel's own sprites and the wheel's rows. */
#include <assert.h>
#include <stdio.h>
#include <string.h>
typedef unsigned u32;typedef int s32;typedef unsigned char u8;typedef unsigned short u16;typedef signed char s8;
#define LOOP_PAD()
#define RM_EXH_FOLDER 58
#define RM_EXHARD 16u
#define RM_ACTIVE(bit) 1
#define SELECT_BADGES_TEST
#define SLOT_SHIFT 89
#define I32(p) (*(s32 *)(p))
#define memcpy_ memcpy
static struct {u32 *chart_notes,badge[5];} sdb;
static u8 state[0x700],*MS_STATE=state;
static const u8 MIXED_DIFFS[4]={0,1,2,4};
static s32 song_catalog_row(s32 id){return id==-9?1:-1;}
static s32 style,score,missing=-1;
#define song_level(song,dp,d) ((d)==missing?0:7)
#define select_dp() style
#define score_shown(song,mode,d) score
static u32 folder_title(s32 id){return id;}
static void sprite_size(u32 sprite,short *size){size[2]=sprite==35?304:247;}
typedef struct {u32 sprite;s32 x,y,ax;} draw_t;
static draw_t drawn[8];static s32 n;
#define BADGE_DRAW(s,b,p) (drawn[n++]=(draw_t){s,I32((p)+8),I32((p)+12),I32((p)+0x18)})
#define BADGE_DRAW_AT(s,x,y,a,b,c,d,o,q,m,r,l) (drawn[n++]=(draw_t){s,x,y,(s32)(r)[2]+(l)*0+(o)+(q)-100})
#undef GEM_LEVELS
#include "select_badges.c"
static u8 params[64];
static s32 draw(s32 type,s32 x){memset(params,0,64);I32(params)=type;I32(params+8)=x;I32(params+12)=284;I32(params+0x18)=36;I32(params+0x38)=1;n=0;select_draw(params);assert(!I32(params+0x38)==(I32(params+8)!=x));return I32(params+8);}
int main(void){
 static u8 wheel[0x700];
 u32 notes[2]={0,1u|3u<<4|2u<<18};                                      /* SP N CN, SP A MSS, DP X HCN */
 sdb.chart_notes=notes;sdb.badge[1]=101;sdb.badge[2]=102;sdb.badge[3]=103;
 I32(state+0x28)=-9;
 assert(draw(0xd,304)==304&&!n);                                        /* BEGINNER's panel stays */
 I32(state+0x38)=1;assert(draw(0xd,304)==215&&!n);                      /* no LEGGENDARIA to choose */
 I32(state+0x38)=2;assert(draw(0xd,304)==215&&n==1&&drawn[0].sprite==LEGGENDARIA_GEM&&drawn[0].x==290&&drawn[0].ax==39);
 assert(draw(0xe,159)==70&&!n&&draw(0x2a,346)==346&&!n&&draw(0xb,229)==140&&!n);
 assert(draw(0xa,304)==215&&n==2&&drawn[0].sprite==101&&drawn[0].x==215-150-34&&drawn[0].ax==0&&drawn[0].y==256);
 assert(drawn[1].sprite==103&&drawn[1].x==181);
 style=1;draw(0xa,304);assert(n==1&&drawn[0].sprite==102&&drawn[0].x==256);
 /* a difficulty the song does not have: its gem, darkened, under the badges */
 missing=1;draw(0xa,304);assert(n==2&&drawn[0].sprite==0x12f0037&&drawn[0].x==228-89&&drawn[0].y==288&&drawn[0].ax==36);
 missing=4;draw(0xa,304);assert(n==2&&drawn[0].sprite==LEGGENDARIA_GEM&&drawn[0].x==290&&drawn[0].ax==39);
 I32(state+0x28)=125;draw(0xa,304);assert(!n);                          /* a folder's rows */
 wheel[3]=(u8)-9;wheel[4]=125;I32(wheel+0x5f0)=2;style=0;
 n=0;select_row(wheel,3,0,380,200,100,100);assert(n==1&&drawn[0].sprite==101&&drawn[0].x==353&&drawn[0].y==206&&drawn[0].ax==640);
 score=1;n=0;select_row(wheel,3,2,380,200,50,100);assert(n==1&&drawn[0].sprite==103&&drawn[0].x==317);
 score=0;n=0;select_row(wheel,3,0,370,200,100,100);assert(drawn[0].x==337);
 {s32 last=353;for(s32 x=380;x>=370;x--){n=0;select_row(wheel,3,0,x,200,100,100);assert(last-drawn[0].x<=2&&drawn[0].x<=last);last=drawn[0].x;}assert(last==337);}
 n=0;select_row(wheel,3,0,380,200,100,300);assert(drawn[0].y==206-17);    /* a list opening: the middle stays */
 n=0;select_row(wheel,3,1,380,200,100,100);select_row(wheel,4,0,380,200,100,100);select_row(wheel,3,0,380,200,0,100);assert(!n);
 I32(wheel+0x5d4)=1;select_row(wheel,3,0,380,200,100,100);assert(!n);       /* the folder wheel */
 sdb.chart_notes=0;I32(wheel+0x5d4)=0;select_row(wheel,3,0,380,200,100,100);assert(!n);
 /* titles: as they are, ASSIST CLEAR's narrower, EX- before HARD CLEAR's */
 memset(params,0,64);I32(params)=9;I32(params+8)=347;I32(params+0x10)=100;n=0;
 I32(state+0x30)=32;select_draw(params);assert(!n&&I32(params+0x10)==100&&I32(params+8)==347);
 I32(state+0x30)=35;select_draw(params);assert(!n&&I32(params+0x10)==90);
 sdb.badge[4]=104;I32(params+0x10)=100;I32(state+0x30)=58;select_draw(params);
 assert(n==1&&drawn[0].sprite==104&&I32(params+0x10)==93&&drawn[0].x==347-244*93/100&&drawn[0].ax==EX_WIDTH);
 puts("select badges: ok");return 0;
}
