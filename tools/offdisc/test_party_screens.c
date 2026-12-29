/* Host test of party_screens.c: what its screens do with the player's keys, and what they draw. With arguments (screen, event,
 * fans, frame, keys as frame:input ...) it writes the draws of that frame. */
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
typedef unsigned u32;typedef int s32;typedef unsigned char u8;typedef unsigned short u16;typedef signed char s8;
#include "songdb.h"
#define PARTY_TEST
#define LOOP_PAD()
#define I32(p) (*(s32 *)(p))
#define EV_NOTES 2
#define EV_FAILED 22
#define EV_JUDGED 7
#define ev_hard(player) 0
#define ev_options(side) no_options
#define event_combo(result) 0
#define MENU_DOWN 1u
#define MENU_UP 2u
#define MENU_OK 4u
#define MENU_BACK 8u
#define MENU_LEFT 16u
#define MENU_RIGHT 32u
static sdb_t sdb;static struct event event;static s32 no_options[14],legacy_used;static u32 kept[16];
#define ev_kept kept
#define ev_plays kept[5]
#define PLAYS_STANDARD (1u << 3)
#define PLAYS_ALL (1u << 4)
static u32 ev_test;
#define party_there() 1
#include "party.c"
static u32 pressing;static s32 ended=-1,going,loaded,show,sounds;
static struct {u32 what,tick,over;s32 x,y,own,under,layer;} drawn[200];static u32 n;
static void ANIMATION_DRAW(u32 c,u32 a,u32 t,u32 o,const s32 *p){assert(c==GALLERY_FIRST&&(s32)t>=0&&p[4]==100);drawn[n].what=a;drawn[n].tick=t;drawn[n].over=o;drawn[n].own=-1;drawn[n++].layer=p[13];}
static void BADGE_DRAW_AT(u32 s,s32 x,s32 y,s32 a,s32 b,s32 c,s32 d,s32 own,s32 under,s32 m,const short *r,s32 l)
{assert(s>>16==GALLERY_FIRST&&a==b&&(a==100||a==80)&&!c&&!d&&m==2&&r[2]==640);drawn[n].what=s&0xffff;drawn[n].x=x;drawn[n].y=y;drawn[n].own=own;drawn[n].under=under;drawn[n++].layer=l;}
#define party_starts(side) (!(side)&&(pressing&PARTY_SKIP))
#define party_says_ok(side) (!(side)&&(pressing&PARTY_OK))
#define party_goes_back(side) ((side)&&(pressing&PARTY_BACK))
#define pad_ccw(side) (pressing&PARTY_LEFT)
#define pad_cw(side) (pressing&PARTY_RIGHT)
static u32 sound_files[64][3],heard;static s32 quiet,hushed,fetched;
#undef SOUND_FILES
#define SOUND_FILES sound_files
#define party_quiet() (quiet++)
#define party_hush(id) (hushed=(id))
#define party_fetch(id) (fetched=(id))
#define party_load(s,list,o) ((void)(s),heard=sound_files[48][0],loaded=(list)[0]==GALLERY_FIRST&&(list)[1]==-1?(o):0)
#define party_come(s) (I32((s)->game+0x2c)=2)
#define party_go(s) ((void)(s),going=1)
#define party_end(s,to) ((void)(s),ended=(to))
#define party_run(s,a,b) ((void)(s),(void)(a),(void)(b))
#define party_sound(id) (sounds++)
#include "party_screens.c"

static struct party_scene scene;
static void open_(s32 screen){memset(&scene,0,sizeof scene);scene.screen=screen;going=0;pressing=0;loaded=0;assert(party_scene_begin(&scene)&&loaded);I32(scene.game+0x2c)=1;party_scene_run(&scene,0,0);I32(scene.game+0x2c)=3;}
static void frames(s32 count){while(count--){n=0;party_scene_run(&scene,0,0);}}
static void press(u32 key){pressing=key;frames(1);pressing=0;frames(1);}
static s32 has(u32 what,s32 sprite){u32 i;for(i=0;i<n;i++)if(drawn[i].what==what&&(drawn[i].own>=0)==sprite)return 1;return 0;}
static u32 number(s32 y,s32 end){u32 i,v=0,at=1;for(i=0;i<n;i++)if(drawn[i].own>=0&&drawn[i].what<10&&drawn[i].y==y&&drawn[i].x<end&&drawn[i].x>=end-17*7)v+=drawn[i].what*at,at*=10;return v;}
static u32 small(s32 y){u32 i,v=0,at=1;for(i=0;i<n;i++)if(drawn[i].own>=0&&drawn[i].what>=PARTY_SMALL&&drawn[i].what<PARTY_SMALL+10&&drawn[i].y==y)v+=(drawn[i].what-PARTY_SMALL)*at,at*=10;return v;}

int main(int argc,char **argv)
{
    struct party *p=&event.party;s32 i;
    assert(mmap((void *)0x239000,0x3000,3,MAP_PRIVATE|MAP_ANONYMOUS|MAP_FIXED,-1,0)==(void *)0x239000);
    sdb.event=&event;for(i=0;i<PARTY_FILES;i++)p->file[i][0]=100+i,p->file[i][1]=1;
    if(argc>4){
        s32 screen=atoi(argv[1]),frame=atoi(argv[4]);
        p->event=atoi(argv[2]);kept[9]=atoi(argv[3]);for(i=0;i<p->event;i++)kept[9]|=1u<<(18+i);
        if(screen==PARTY_RESULT){p->fans[0]=1850;p->fans[1]=2210;p->fans[2]=1420;p->notes=3100;party_finish();}
        open_(screen);
        for(i=0;i<=frame;i++){s32 k;pressing=0;for(k=5;k<argc;k++)if(atoi(argv[k])==i)pressing=atoi(strchr(argv[k],':')+1);frames(1);}
        for(i=0;i<(s32)n;i++)printf("%u %u %u %d %d %d %d %d\n",drawn[i].what,drawn[i].tick,drawn[i].over,drawn[i].x,drawn[i].y,drawn[i].own,drawn[i].under,drawn[i].layer);
        return 0;
    }
    /* the choice: only what is open, one at a time */
    kept[9]=5000|3u<<18;open_(PARTY_SELECT);assert(skin_word(SKIN_ENTRIES+GALLERY_FIRST*16)[1]==100&&scene.at==2);
    press(PARTY_LEFT);assert(scene.at==2);frames(PARTY_READY);assert(has(3,0)&&number(175,440)==21000&&number(227,440)==5000&&has(PARTY_CLOSED,1));
    press(PARTY_RIGHT);assert(scene.at==2&&!sounds);press(PARTY_LEFT);assert(scene.at==1&&sounds==1&&has(2,0)&&number(175,440)==1000);
    pressing=PARTY_LEFT;frames(30);assert(scene.at==0);pressing=0;frames(400);assert(!going);
    press(PARTY_OK);assert(going&&p->event==0&&p->story);kept[9]|=1u<<24;
    open_(PARTY_SELECT);frames(PARTY_READY);press(PARTY_LEFT);press(PARTY_LEFT);press(PARTY_OK);assert(!p->story);
    open_(PARTY_SELECT);frames(PARTY_READY);press(PARTY_LEFT);press(PARTY_LEFT);press(PARTY_SKIP);assert(p->event==0&&p->story);
    open_(PARTY_SELECT);frames(PARTY_READY);press(PARTY_BACK);assert(going&&p->event<0);
    I32(scene.game+0x2c)=5;frames(1);assert(ended==0x7fffffff);
    /* the story: a key shows the whole text, the next one goes on; START leaves it */
    p->event=0;open_(PARTY_BEFORE);frames(10);assert(!scene.at&&!has(13,0));press(PARTY_OK);assert(!scene.at&&has(13,0));
    for(i=1;i<13;i++){press(PARTY_OK);assert(scene.at==i&&!going);press(PARTY_OK);}
    press(PARTY_OK);assert(going&&scene.at==12);
    p->event=1;open_(PARTY_AFTER);frames(PARTY_SILENCE);assert(!scene.at&&!has(27,0));frames(2);assert(scene.at==1);frames(400);assert(scene.at==1&&has(27,0));   /* nobody speaks: by itself */
    p->event=5;open_(PARTY_AFTER);assert(skin_word(SKIN_ENTRIES+GALLERY_FIRST*16)[1]==100+13);frames(20);press(PARTY_SKIP);assert(going);
    /* the result counts, a key ends that */
    kept[9]=500;party_start(0,0);p->fans[0]=1000;p->fans[1]=200;p->fans[2]=30;p->notes=750;party_finish();assert(p->won&&p->before==500);
    sounds=0;open_(PARTY_RESULT);assert(fetched==PARTY_WINS&&sounds==1);frames(PARTY_READY);assert(!number(229,574)&&number(276,574)==500&&number(322,574)==700&&!small(138));
    frames(PARTY_COUNT+1);assert(number(229,574)==1230&&small(138)==1000&&small(198)==30&&number(276,574)==500&&has(PARTY_RANK+1,0)&&!has(PARTY_WON,0));
    frames(PARTY_PAUSE+PARTY_COUNT);assert(!number(229,574)&&number(276,574)==1730&&!number(322,574)&&has(PARTY_BARS+3,1)&&has(PARTY_WON,0)&&!going);
    /* a key ends each of the counts; leaving, its sounds stop */
    open_(PARTY_RESULT);frames(PARTY_READY);press(PARTY_OK);assert(!going&&number(229,574)==1230&&number(276,574)==500);press(PARTY_OK);assert(number(276,574)==500);
    frames(PARTY_PAUSE);press(PARTY_OK);assert(number(276,574)==1730&&has(PARTY_WON,0));press(PARTY_OK);assert(!going);frames(PARTY_READY);quiet=0;press(PARTY_OK);assert(going&&quiet&&hushed==PARTY_BEHIND);
    /* the arcade's music goes in the way of the menus', whose file stays theirs; without it none */
    assert(loaded==PARTY_WITH_NONE);p->music[0][0]=77;p->music[0][1]=1;SOUND_FILES[MENU_FILE][0]=5;open_(PARTY_SELECT);assert(loaded==PARTY_WITH_MUSIC&&heard==77&&SOUND_FILES[MENU_FILE][0]==5);
    return 0;
}
