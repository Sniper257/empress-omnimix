/* Host test of song_mixed.c / song_mixed_scene.c: which chart a song shows, and that only the button changes the
 * selected difficulty. The scene is a byte array laid out as the game's. */
#include <assert.h>
#include <stdio.h>
#include <string.h>
typedef unsigned u32;typedef int s32;typedef unsigned char u8;typedef unsigned short u16;typedef signed char s8;
#define LOOP_PAD()
#define SONG_MIXED_TEST
#define FIRST 104
#define NFOLD 45
#define NOFOLD 255
#define SONG_KEY 256
#define VF_LEVEL NFOLD
#define VF_NOPLAY (VF_LEVEL+19)
#define VF_GRADE (VF_NOPLAY+3)
#define VF_LAMP (VF_GRADE+8)
#define VF_EXHARD (VF_LAMP+6)
#define SUM_LEVELS 4
#define RM_EXHARD 16u
static unsigned remod;
#define RM_ACTIVE(bit) (remod&(bit))
#define I32(p) (*(s32 *)(p))
#define LIST 1000
static struct {u32 all_charts;u8 emp_fold[FIRST];} sdb;
static struct {u32 sirius_ps2;} skin;
static u8 state[128],scene[2048],*MS_STATE=state,*play_preview_record,ctx[8000];
static struct {s32 view,header,initial,active,diff,mixed,id;u8 *ctx,*songs,*diffs;} window;
static u8 *game_list(u8 *c,s32 vf,s32 d){(void)vf;return c+1000+d*LIST;}
static s32 alias_key(s32 id){id&=255;return id<FIRST?id:SONG_KEY+id-FIRST;}
static u32 charts[256];
static u32 window_charts(s32 key){return charts[key<SONG_KEY?key:key-SONG_KEY+FIRST];}
static s32 native,black_songs;
static s32 fold_total(u8 *c,s32 id,s32 d){(void)c;(void)id;assert(d==4);return black_songs;}
static s32 mixed_native_step(u8 *s,s32 song){(void)song;native++;I32(s+0x54)=(I32(s+0x54)+1)%I32(MS_STATE+4);return 1;}
static s32 mixed_unlocked(s32 s,s32 d){(void)s;(void)d;return 1;}
static u8 summary[16];
static const u8 *slot_summary(s32 k){(void)k;return summary;}
#define party_on() 0
#define party_select_step(scene) ((void)(scene))
#include "song_lists.c"
#include "song_mixed.c"
#include "song_mixed_scene.c"
enum {N=1,H=2,A=4,X=16};
static u8 songs[]={125,124,200,201,202,203};
static const u32 have[]={N|H|A|X,N|H,H,A};
/* the folder opens again with the difficulty the game asks for, as fold_copy does */
static void open_folder(s32 asked){
 s32 d=mixed_pick(asked);window.diff=d;
 for(s32 i=0;i<6;i++)scene[0x2d5+i]=i<2?asked:chart_for(have[i-2],d);
}
/* a scroll step: the game takes the row's difficulty */
static void scroll(s32 at){mixed_update(scene);I32(state+8)=at;I32(scene+0x54)=mixed_index(at<2?window.diff:scene[0x2d5+at]);mixed_update(scene);}
static s32 shown(void){return mixed_now(scene);}
static void press(s32 at){mixed_update(scene);mixed_step(scene,(s8)songs[at]);open_folder(shown());mixed_update(scene);}
/* the one-list folders of a chart */
static void test_lists(void){
 u8 save[28]={0};static const s32 lamp[8]={5,5,4,3,2,1,0,0};s32 i;
 summary[SUM_LEVELS+2]=12;summary[SUM_LEVELS+7]=1;
 assert(level_vf(0,2,0)==VF_LEVEL+11&&level_vf(0,2,1)==VF_LEVEL&&level_vf(0,1,0)==-1);
 for(i=0;i<10;i++){save[0xb]=i<<4;assert(grade_vf(save)==(i<8?VF_GRADE+i:i==9?VF_NOPLAY:-1));}
 for(i=0;i<8;i++){save[0xf]=i<<5;assert(lamp_vf(save)==VF_LAMP+lamp[i]);}
 save[0xf]=5<<5;save[0x1b]=0x80;assert(lamp_vf(save)==VF_LAMP+1);
 for(i=0;i<8;i++){save[0xf]=i<<5;assert(failed_save(save)==(i==1));}save[0xf]=5<<5;
 remod=RM_EXHARD;assert(lamp_vf(save)==VF_EXHARD);save[0x1b]=0;assert(lamp_vf(save)==VF_LAMP+1);
}
int main(void){
 test_lists();
 assert(chart_for(N|H,4)==4&&chart_for(N,2)==2);                       /* off: as it was */
 sdb.all_charts=1;
 assert(chart_for(N|H,4)==1&&chart_for(N|H|A,4)==2&&chart_for(N,2)==0&&chart_for(A,0)==2&&chart_for(X,1)==4);
 assert(chart_for(8,3)==3&&chart_for(0,2)==2&&chart_for(8|H,2)==1);
 memset(sdb.emp_fold,NOFOLD,FIRST);sdb.emp_fold[7]=3;
 I32(ctx+4)=2;ctx[0x1f8]=7;ctx[9]=0;ctx[0x1f9]=7;ctx[10]=2;
 I32(ctx+1000+4)=1;ctx[1000+0x1f8]=5;ctx[1000+9]=0;I32(ctx+3000+4)=1;ctx[3000+0x1f8]=6;ctx[3000+9]=2;
 assert(game_songs(ctx,3,1)==1&&game_chart(7,1)==0&&game_chart(5,1)==-1);
 assert(game_songs(ctx,VF_LEVEL+19,4)==2&&game_chart(5,4)==0&&game_chart(6,4)==2);
 /* SIRIUS PS2: the black ANOTHER's page has only the songs with one */
 skin.sirius_ps2=1;assert(chart_for(N|H|A,4)==4&&chart_for(X|A,4)==4&&chart_for(N|H,2)==1);skin.sirius_ps2=0;
 sdb.all_charts=0;assert(game_songs(ctx,3,1)==0&&game_songs(ctx,3,2)==1&&game_songs(ctx,VF_LEVEL+19,2)==1);sdb.all_charts=1;

 I32(state+0x38)=2;I32(state+4)=4;window.songs=songs;window.diffs=scene+0x2d5;window.view=6;window.header=2;
 window.initial=1;window.mixed=1;window.ctx=(u8 *)(unsigned long)(u32)I32(scene+0xd4);
 for(s32 i=2;i<6;i++)charts[songs[i]]=have[i-2];
 /* LEGGENDARIA in the folder menu, then into the list */
 I32(state+0x3c)=1;I32(scene+0x54)=3;mixed_update(scene);assert(mixed.pick==4);
 window.active=1;I32(state+0x3c)=3;I32(state+8)=2;open_folder(shown());mixed_update(scene);assert(shown()==4);
 scroll(3);assert(shown()==1&&mixed.pick==4);
 scroll(4);assert(shown()==1);scroll(5);assert(shown()==2&&mixed.pick==4);
 scroll(1);assert(shown()==4);scroll(2);assert(shown()==4&&mixed.pick==4);
 /* re-sorting on a fallback row keeps the selection */
 scroll(3);open_folder(shown());mixed_update(scene);assert(window.diff==4&&shown()==1);
 /* play that HYPER and come back; also a chart RANDOM chose without a scroll step */
 mixed_played(500,1);I32(scene+0x54)=1;open_folder(shown());mixed_update(scene);assert(window.diff==4&&shown()==1);
 scroll(1);mixed_played(500,2);I32(scene+0x54)=2;open_folder(shown());assert(window.diff==4);mixed_update(scene);
 /* only HYPER: the button changes nothing */
 scroll(4);press(4);assert(shown()==1&&mixed.pick==4&&window.diff==4&&!native);
 /* NORMAL and HYPER: from the HYPER shown to NORMAL, now selected */
 scroll(3);press(3);assert(shown()==0&&mixed.pick==0&&window.diff==0);
 scroll(5);assert(shown()==2&&mixed.pick==0);scroll(2);assert(shown()==0);
 press(2);assert(mixed.pick==1);press(2);press(2);assert(mixed.pick==4);press(2);assert(mixed.pick==0);
 /* back to the folder menu from a fallback row: the selection shows, and the button goes on from it */
 press(2);assert(mixed.pick==1);scroll(5);assert(shown()==2);
 window.active=0;I32(state+0x3c)=1;mixed_update(scene);assert(shown()==1&&mixed.pick==1);
 mixed_step(scene,100);assert(native==1&&shown()==2&&mixed.pick==2);
 /* a new credit starts at another difficulty */
 I32(scene+0x54)=0;mixed_update(scene);assert(mixed.pick==0);
 /* a LEVEL folder keeps the selection while its rows go by, and the game's own button */
 mixed.pick=mixed.row=2;window.active=1;window.mixed=0;I32(state+0x3c)=3;I32(scene+0x54)=1;mixed_update(scene);
 assert(shown()==1&&mixed.pick==2);window.active=0;I32(state+0x3c)=1;mixed_update(scene);assert(shown()==2);
 /* SIRIUS PS2: from the heading of a folder without black ANOTHERs past their page to NORMAL's, else to it */
 skin.sirius_ps2=1;window.active=1;window.mixed=1;I32(state+0x3c)=3;I32(state+8)=0;I32(state+4)=4;
 mixed.pick=mixed.row=window.diff=2;I32(scene+0x54)=2;native=0;mixed_step(scene,125);assert(native==2&&shown()==0&&window.diff==0);
 black_songs=1;mixed.pick=mixed.row=window.diff=2;I32(scene+0x54)=2;native=0;mixed_step(scene,125);assert(native==1&&shown()==4&&mixed.pick==4);
 puts("song mixed: ok");return 0;
}
