/* Host test of popup.c: what is shown, in which order, how often, and that a scene waits for it. */
#include <assert.h>
#include <string.h>
typedef unsigned u32;typedef int s32;typedef unsigned char u8;typedef unsigned short u16;typedef signed char s8;
#include "songdb.h"
#define LOOP_PAD()
#define POPUP_TEST
enum { EV_LAST = 20 };
#define HOME_ALL ((1u << HOME_SONGS) - 1)
#define EVENT_ALL ((1u << EVENT_SONGS) - 1)
static u32 ev_kept[10];
#define ev_home ev_kept[7]
#define ev_ranks ev_kept[8]
#define ev_party ev_kept[9]
#define ev_plays ev_kept[5]
#define PARTY_TOLD (1u<<31)
static u32 rewards;
#define reward_won(i) (rewards>>(i)&1)
enum { PRIZES = 5 };
static s32 prizes[PRIZES];
#define prize(i) prizes[i]
#define party_there() 1
#define party_song_won() (ev_party>>23&1)
static sdb_t sdb;static struct event event;
static u32 entries[32*4],room=0x200000;static s32 loaded,button,sounds,asked,level_drawn,checks;static u32 sprite_drawn;
#undef SKIN_ENTRIES
#define SKIN_ENTRIES 0
#define skin_word(at) (entries+(at)/4)
#define popup_loaded() loaded
#define popup_ask(container) (asked=(container),loaded=0)
#define popup_button() button
#define popup_sound() (sounds++)
#define popup_draw(sprite,level) (sprite_drawn=(sprite),level_drawn=(level))
#define popup_room() room
static void home_check(void){checks++;}
#define event_all() event.open
static s32 plays;static void home_play(s32 course){assert(course==3);plays++;}
#define popup_course(scene) 3
#define popup_end(scene) (ended++)
#define popup_free() (freed++,loaded=0)
#define popup_black() ((void)0)
#define SCENE_NOTHING 0
static s32 ended,freed;static u32 result_table;
void popup_frame_hook(void){}
static u32 kind;
#undef RESULT_SCENE
#define RESULT_SCENE result_table
static s32 standard,party;
#define ev_standard() standard
#define party_on() party
static skin_t skin={.home_game=GAME_SIRIUS};
#include "popup.c"
static u32 scene[4];
/* the scene's frames until it may end: which pictures were shown */
static s32 shown[40];
static s32 end(void)
{
    s32 n=0,frames=0;
    scene[0]=kind;button=0;ended=0;asked=-1;
    if(!popup_hold((u8 *)scene)){assert(scene[0]==kind);return 0;}
    assert(scene[0]==(u32)popup.method&&popup.method[SCENE_FRAME]==(u32)popup_frame_hook&&!popup.method[SCENE_DRAW]);
    freed=0;
    while(!ended){
        assert(++frames<4000);sprite_drawn=0;
        popup_frame((u8 *)scene);
        if(asked>=0){assert(asked==POPUP_CONTAINER&&freed==n+1);shown[n++]=entries[asked*4+1]-100;assert(entries[asked*4+2]==7&&!sprite_drawn);asked=-1;}
        else if(!loaded)loaded=1;
        else if(sprite_drawn){assert(sprite_drawn==(u32)POPUP_CONTAINER<<16&&level_drawn>=0&&level_drawn<=100);button=popup.tick>40;}
    }
    assert(popup.method[SCENE_FRAME]==popup.own&&!popup_hold((u8 *)scene));
    return n;
}
int main(void)
{
    s32 i;
    static u32 methods[SCENE_METHODS]={1,2,3};
    u32 table=kind=(u32)methods,elsewhere=(u32)(methods+1);result_table=table;
    sdb.event=&event;event.rotation=1;asked=-1;
    for(i=0;i<POPUPS;i++)event.popup[i][0]=100+i,event.popup[i][1]=7;
    assert(!end()&&checks>0&&plays>0);
    ev_home=1;standard=1;assert(!end()&&ev_home==1);party=1;assert(end()==1&&shown[0]==0&&sounds==1);standard=party=0;assert(!end()&&ev_home==(1|1<<HOME_SONGS));
    ev_party=1u<<23;assert(end()==1&&shown[0]==POPUPS-REWARDS-1&&ev_party>>31&&!end());
    rewards=1u<<1|1u<<REWARD_COVERS;assert(end()==1&&shown[0]==POPUPS-REWARDS+1&&!end());               /* no select musics there */
    event.musics=1;assert(end()==1&&shown[0]==POPUPS-REWARDS+REWARD_COVERS&&!end());
    rewards|=1;event.reward[0]=NOSLOT;assert(!end());event.reward[0]=0;assert(end()==1&&shown[0]==POPUPS-REWARDS&&ev_plays==(3u<<8|1u<<(8+REWARD_COVERS)));
    ev_home|=1<<5;ev_kept[4]=1<<6;                                                          /* a song of HAPPY SKY's: its frame comes with the first */
    assert(end()==3&&shown[0]==5&&shown[1]==HOME_SONGS+6&&shown[2]==HOME_SONGS+EVENT_SONGS+1);
    ev_kept[4]|=1<<7|1<<20|1<<21;assert(end()==3&&shown[0]==HOME_SONGS+7&&shown[1]==HOME_SONGS+20&&shown[2]==HOME_SONGS+21&&!end());
    ev_ranks|=7;assert(!end());
    kind=elsewhere;ev_home|=2;assert(!end());kind=table;                      /* another scene */
    event.open=1;assert(!end());event.open=0;
    event.popup[1][1]=0;assert(!end()&&ev_home>>(HOME_SONGS+1)&1);                          /* no picture of it */
    ev_home=HOME_ALL|3<<HOME_SONGS|1<<(5+HOME_SONGS);assert(end()==8&&shown[0]==2&&shown[7]==10&&!end());
    ev_home=1|1<<3;room=1000;assert(!end()&&ended);room=0x200000;assert(end()==2&&shown[0]==0&&shown[1]==3);     /* no room: the scene ends, they wait */
    ev_home=0;memset(prizes,0,sizeof prizes);skin.home_game=GAME_RESORT;prizes[0]=1;assert(!end());              /* the other games': narrators and frames */
    prizes[0]=prizes[4]=2;ev_home=1;assert(end()==3&&shown[0]==0&&shown[1]==POPUP_PRIZE&&shown[2]==POPUP_PRIZE+4&&!end()&&ev_home==(1|1<<HOME_SONGS|17u<<PRIZE_TOLD));
    sdb.event=0;assert(!popup_hold((u8 *)scene));
    return 0;
}
