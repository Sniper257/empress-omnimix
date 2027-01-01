/* Host test of new_record.c: who gets the sign, when it comes, what stands on it and how long the scene waits for it. */
#include <assert.h>
#include <string.h>
typedef unsigned u32;typedef int s32;typedef unsigned char u8;typedef unsigned short u16;
#define LOOP_PAD()
#define I32(p) (*(s32 *)(p))
#define RECORD_TEST
enum {GAME_RESORT=2,GAME_LINCLE};
enum {EV_JUDGED=7,EV_FAILED=22};
static struct {u32 home_game;} skin={GAME_RESORT};
static s32 results[2][32],options[2][14],mode,level,combo,hard,easy,legacy_used,key,sounds,letters,drawn[64],n;
#define ev_result(side) results[side]
#define ev_options(side) options[side]
#define ev_hard(side) hard
#define ev_hard_kind(side) hard
#define ev_easy(side) easy
#define event_rank(r) level
#define event_combo(r) combo
#define ok_mode() mode
#define record_key(side) key
#define record_sound() sounds++
#define record_letters(scene,side,own) letters++
#define sprite_size(s,size) ((size)[2]=20,(size)[3]=12)
#define fs_native_glyph(s,x,y,zx,zy,px,py,own,under,blend,clip,layer) (drawn[n++]=(s)-(2u<<16|222))
#define animation_draw(...) (drawn[n++]=-1)
#include "new_record.c"
static s32 leaving;
static void frames(s32 side,s32 count){while(count--){leaving=1;n=0;new_record_frame(0,side,RECORD_LETTERS,&leaving);}}
static void record(s32 ex,s32 lamp,s32 level,s32 miss){u8 r[28]={0};*(u16 *)(r+8)=ex;r[15]=lamp<<5;r[11]=level<<4;*(u16 *)(r+12)=miss&0x7fff;new_record_before(r,2);sounds=letters=0;}
static void played(s32 great,s32 good,s32 bad){memset(results,0,sizeof results);for(s32 i=0;i<2;i++){results[i][7]=great;results[i][8]=good;results[i][10]=bad;}}
int main(void)
{
    played(500,100,7);level=1;record(1000,4,2,20);
    frames(0,120);assert(!sounds&&!leaving);frames(0,1);assert(sounds==1&&letters==1&&!leaving&&n==1);       /* 120 frames after the letters */
    frames(0,RECORD_OPEN);assert(n>1&&drawn[n-1]==-1);
    frames(0,RECORD_STAYS);assert(leaving&&sounds==1);                                                         /* the scene waits a second for it */
    assert(drawn[0]==4);                                                                                       /* the clear is no better: alone */
    assert(drawn[1]==RECORD_ARROW&&drawn[2]==RECORD_LEVELS+2&&drawn[3]==RECORD_LEVELS+1);
    assert(drawn[4]==RECORD_SCORE&&drawn[5]==RECORD_ARROW&&drawn[6]==RECORD_DIGITS&&drawn[9]==RECORD_DIGITS+1&&drawn[13]==RECORD_DIGITS+1);
    record(1000,4,2,20);key=1;frames(0,60);assert(!sounds);frames(0,1);assert(sounds==1);key=0;                /* a key: after 60 */
    record(1100,4,1,7);frames(0,200);assert(!sounds&&leaving);                                                 /* as good is not better */
    record(1100,4,1,8);frames(0,200);assert(sounds==1);                                                        /* one BAD less */
    results[0][EV_FAILED]=1;record(1100,4,1,8);frames(0,200);assert(!sounds);results[0][EV_FAILED]=0;          /* but not of a failed one */
    hard=1;record(1100,4,1,7);frames(0,200);assert(sounds==1&&new_record.lamp.now==5);hard=0;
    combo=1;record(1100,5,1,7);frames(0,150);assert(new_record.lamp.now==LAMP_COMBO);combo=0;
    new_record_before(0,2);sounds=0;frames(0,200);assert(sounds==1&&drawn[0]==4&&drawn[1]==RECORD_LEVELS+1&&drawn[2]==RECORD_SCORE&&drawn[3]==RECORD_DIGITS);       /* the first play: no old values */
    options[0][7]=1;record(0,0,0,0);frames(0,200);assert(!sounds);options[0][7]=0;
    new_record_before(0,3);frames(0,200);assert(!sounds);new_record_before(0,2);new_record_after(0);frames(0,200);assert(!sounds);      /* BEGINNER; a lesson, which is not saved */
    mode=1;record(1000,4,2,20);frames(0,200);assert(!sounds);frames(1,200);assert(sounds==1);                 /* 2P alone */
    mode=4;record(1000,4,2,20);frames(0,200);frames(1,200);assert(sounds==2);mode=0;
    hard=3;record(1100,5,1,7);frames(0,200);assert(!sounds);                                                   /* Resort Anthem knows no EX-HARD */
    skin.home_game=GAME_LINCLE;record(1100,5,1,7);frames(0,200);assert(sounds==1&&drawn[0]==RECORD_ARROW&&drawn[1]==5&&drawn[2]==RECORD_EXHARD);
    new_record.before[27]=0x80;new_record.tick[0]=new_record.shown[0]=sounds=0;frames(0,200);assert(!sounds);hard=0;
    skin.home_game=1;record(1000,4,2,20);frames(0,200);assert(!sounds&&leaving);
    return 0;
}
