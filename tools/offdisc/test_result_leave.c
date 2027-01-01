/* Host test of result_leave.c: 60 even frames to black, the half behind a window, EMPRESS's own in the other games. */
#include <assert.h>
typedef int s32;typedef unsigned u32;typedef unsigned char u8;
#define I32(p) (*(s32 *)(p))
#define LEAVE_TEST
enum {GAME_RESORT=2,GAME_LINCLE};
static struct {s32 home_game;} skin={GAME_LINCLE};
static s32 drawn,on,quiet,music;
#define leave_black(level,layer) (drawn=(level),on=(layer))
#define leave_quiet(frames) (quiet=(frames))
#define leave_music() music
#include "result_leave.c"
#define CALL(f,level,layer) f(0,0,640,480,level,100,0,layer)
int main(void)
{
    s32 i,state[8]={0};u8 scene[0x230];*(s32 **)(scene+0x220)=state;
    for(i=1;i<=60;i++){assert(result_waits());CALL(result_leaves,100,12);assert(drawn==i*100/60&&on==0&&quiet==(i==60));}
    music=1;assert(result_waits());music=0;assert(!result_waits());CALL(result_leaves,100,12);assert(drawn==100);       /* its last frame is black too */
    quiet=0;assert(!result_quiet(10)&&!quiet&&!result_dark);
    for(i=1;i<=40;i++)CALL(result_behind,50,12);
    assert(drawn==50&&on==12);CALL(result_leaves,50,12);assert(drawn==51);result_dark=0;
    for(i=1;i<=11;i++)CALL(result_leaves,5*i,20);
    for(state[2]=11;i<=60;i++){class_leaves(scene);assert(drawn==i*100/60&&(state[2]+1>=21)==(i==60));}
    skin.home_game=1;CALL(result_leaves,37,12);assert(drawn==37&&on==12);CALL(result_behind,50,12);assert(drawn==50&&on==12);
    state[2]=13;class_leaves(scene);assert(drawn==65&&state[2]==13&&!on);music=1;assert(result_waits());music=0;assert(!result_waits());
    return result_quiet(10)!=10;
}
