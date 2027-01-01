/* Host test of party_flow.c: which scene comes after which, and what the game is told on the way. */
#include <assert.h>
#include <string.h>
#include <sys/mman.h>
typedef unsigned u32;typedef int s32;typedef unsigned char u8;typedef unsigned short u16;typedef signed char s8;
#include "songdb.h"
#define PARTY_FLOW_TEST
#define LOOP_PAD()
#define I32(p) (*(s32 *)(p))
enum {PARTY_SELECT,PARTY_BEFORE,PARTY_LIST,PARTY_PLAY,PARTY_STAGE,PARTY_RESULT,PARTY_AFTER,PARTY_EXTRA,PARTY_END,PARTY_DECIDE};
static sdb_t sdb;static struct event event;static s32 mode_party=1,mode=-1,side=1,played_as=-1,difficulty,EV_STAGE=9,EV_SONG,EV_CHART,flow_song,finished,staged,bound=1;
static u8 state[0x100],*MS_STATE=state;static struct {s32 active,view;u8 *diffs;} window;
#define party_there() 1
#define flow_standard(flow,arg) ((void)(flow),(void)(arg),1)
#define flow_mode(m) (mode=(m))
#define flow_side() side
#define flow_play_as(s) (played_as=(s))
#define flow_difficulty(d) (difficulty=(d))
#define alias_key(song) ((song)+1000)
#define key_alias(key) ((key)-SONG_KEY)
#define ensure_saves() 1
#define bind_keys(keys,n) ((void)(keys),bound)
#define ev_second() 0
#define ev_result(k) ((s32 *)0)
#define party_stage(r,k) ((void)(r),staged++)
#define party_finish() (finished++)
#define party_extra(e) 0
static s32 story,plain,story_cleared=3;
#define story_on() story
#define stepup_on() (story==MODE_STEPUP)
#define STORY_OFF 1
#define options_away(off,hard) (plain=(off))
#define STEPUP_OFF 2
#define story_needs(e) 7
#define story_songs(e,what) ((what)?story_cleared:20)
#define party_fans() 5u
#define party_left(e,f) (7u-(f))
static u32 container[4];static s32 put;
#define PARTY_STAGES 3
#define SKIN_ENTRIES 0
#define skin_word(a) container
#define play_kind() 5
static u8 flow_extra=1;
#define number_put(n,v,x,y) ((void)(n),(void)(x),(void)(y),put=(v))
static s32 party_chart(s32 k){return k==1000+3-SONG_KEY?1:-1;}
static s32 party_next(s32 screen)
{
    struct party *p=&event.party;
    switch(screen){case PARTY_SELECT:return PARTY_BEFORE;case PARTY_BEFORE:return PARTY_LIST;case PARTY_LIST:return PARTY_PLAY;case PARTY_PLAY:case PARTY_EXTRA:return PARTY_STAGE;
    case PARTY_STAGE:return ++p->stage<3?PARTY_LIST:p->stage>3?PARTY_END:PARTY_RESULT;case PARTY_RESULT:return PARTY_AFTER;case PARTY_AFTER:return PARTY_EXTRA;}
    return PARTY_END;
}
void party_make0_hook(void){}void party_make1_hook(void){}void party_make5_hook(void){}void party_make6_hook(void){}void party_make9_hook(void){}
void party_make16_hook(void){}void party_make17_hook(void){}void party_make18_hook(void){}
/* LINCLE KINGDOM: its rules and screens stand in; own[] is what the game itself has after each scene */
enum{KINGDOM_MAP=16,KINGDOM_BOSSES,KINGDOM_RESULT,BOSSES=9,PLACE_BOSSES=6};
static struct{s32 on,place,stage;}kd;static s32 kingdom_here,own[8],asked,met[5],ended;static u32 kingdom_pictures[2]={1,1};
#define kingdom_there() kingdom_here
#define kingdom_file(n) kingdom_pictures
#define kingdom_on() kd.on
#define kingdom_bosses() (kd.on&&kd.place==PLACE_BOSSES)
#define flow_own(flow,scene) ((void)(scene),own[asked++])
#define event_of(k) (k)
static s32 bosses_chosen(s32 *chart){*chart=2;return 4;}
static void kingdom_stage_begins(s32 stage,s32 boss){met[stage]=boss;}
static void kingdom_finish(void){ended++;kd.on=0;}
static s32 decides;
#define decide_there() decides
#include "party_flow.c"
static u8 flow[0x40],scene[0x60];
static s32 after(s32 answer){return party_flow_next(flow,answer);}
static s32 from(s32 scene,s32 answer){I32(flow+FLOW_SCENE)=scene;return after(answer);}
static void kingdom(void)
{
    s32 i,k;
    /* without it, and for two players, STANDARD stays as it is */
    mode_party=story=0;party_flow_begin(flow,0);assert(party_flow_first()==FLOW_LIST&&!after(0));
    kingdom_here=1;side=2;assert(party_flow_first()==FLOW_LIST);side=3;assert(party_flow_first()==FLOW_LIST);side=1;
    /* EXIT on the map leaves, EXIT on the first list goes back to it */
    assert(party_flow_first()==FLOW_PARTY+KINGDOM_MAP&&from(FLOW_PARTY+KINGDOM_MAP,0)==FLOW_LEAVE);
    kd.on=1;kd.stage=0;assert(from(FLOW_PARTY+KINGDOM_MAP,0)==FLOW_LIST&&from(FLOW_LIST,FLOW_LEAVE)==FLOW_PARTY+KINGDOM_MAP&&!ended);
    /* two songs and the way out: what they brought, then where the game went anyway */
    for(k=0;k<2;k++){
        kd.on=1;kd.place=k?PLACE_BOSSES:0;kd.stage=asked=ended=0;for(i=0;i<5;i++)met[i]=-9;EV_SONG=7;
        own[0]=FLOW_PLAY;own[1]=FLOW_STAGE;own[2]=FLOW_LIST;EV_STAGE=0;assert(from(FLOW_LIST,0)==FLOW_PLAY&&met[0]==-1&&from(FLOW_PLAY,0)==FLOW_STAGE);kd.stage=1;assert(from(FLOW_STAGE,0)==FLOW_LIST&&asked==3);
        assert(from(FLOW_LIST,FLOW_PLAY)==FLOW_PLAY&&asked==3);
        /* the EXTRA STAGE: the list, or BOSS SELECT and the boss that was chosen there */
        EV_STAGE=3;asked=0;own[0]=FLOW_LIST;kd.stage=3;bound=1;
        if(k){assert(from(FLOW_STAGE,0)==FLOW_PARTY+KINGDOM_BOSSES);sdb.event->song[4]=SONG_KEY+4;assert(from(FLOW_PARTY+KINGDOM_BOSSES,0)==FLOW_PLAY&&EV_SONG==4&&EV_CHART==2);}
        else{assert(from(FLOW_STAGE,0)==FLOW_LIST);assert(from(FLOW_LIST,FLOW_PLAY)==FLOW_PLAY);}
        asked=0;own[0]=FLOW_TOTAL;assert(from(FLOW_STAGE,0)==FLOW_PARTY+KINGDOM_RESULT&&ended==1&&from(FLOW_PARTY+KINGDOM_RESULT,0)==FLOW_TOTAL&&from(FLOW_TOTAL,0)==0&&ended==1);
    }
}
int main(void)
{
    static u32 game[FLOW_SCENES*3+1];const u32 *scenes;s32 i;struct party *p=&event.party;static u8 diffs[3]={3,0,1};
    assert(mmap((void *)0x25d000,0x1000,3,MAP_PRIVATE|MAP_ANONYMOUS|MAP_FIXED,-1,0)==(void *)0x25d000);
    DIFFICULTY_ROW[0]=3;for(i=1;i<5;i++)DIFFICULTY_ROW[i]=6;
    /* the game's scenes and ours */
    for(i=0;i<FLOW_SCENES*3;i++)game[i]=i;assert(party_scenes(game)==game);game[FLOW_SCENES*3]=FLOW_LEAVE;scenes=party_scenes(game);
    assert(scenes[7]==7&&scenes[FLOW_SCENES*3]==0x40&&scenes[FLOW_SCENES*3+5]==(u32)party_make1_hook&&scenes[FLOW_SCENES*3+9]==0x46&&scenes[(FLOW_SCENES+4)*3]==0x49&&scenes[(FLOW_SCENES+5)*3]==0x50&&scenes[(FLOW_SCENES+7)*3]==0x52&&scenes[(FLOW_SCENES+FLOW_OURS)*3]==FLOW_LEAVE);
    /* STANDARD itself stays as it is */
    sdb.event=&event;mode_party=0;assert(party_flow_begin(flow,0)&&!party_on()&&mode<0&&party_flow_first()==FLOW_LIST&&party_kind()==1);
    I32(flow+FLOW_PHASE)=2;assert(after(5)==5&&after(0)==0&&party_sign()==5);party_total(0,9,0,0);assert(put==9);
    /* left between two songs it shows the total of what was played, before the first it just ends */
    I32(flow+FLOW_SCENE)=FLOW_LIST;EV_STAGE=0;assert(after(FLOW_LEAVE)==FLOW_LEAVE&&!EV_STAGE);
    EV_STAGE=2;assert(after(FLOW_LEAVE)==FLOW_TOTAL&&EV_STAGE==1&&!flow_extra);
    /* the ONE MORE EXTRA STAGE: Resort Anthem has the screen after the choice before it */
    decides=1;assert(!from(FLOW_TOTAL,0));flow_extra=1;assert(from(FLOW_TOTAL,0)==FLOW_PARTY+PARTY_DECIDE&&from(FLOW_PARTY+PARTY_DECIDE,0)==FLOW_PLAY&&!from(FLOW_PLAY,0));
    decides=0;assert(!from(FLOW_TOTAL,0));flow_extra=0;
    I32(flow+FLOW_SCENE)=FLOW_TOTAL;assert(after(FLOW_LEAVE)==FLOW_LEAVE&&EV_STAGE==1);I32(flow+FLOW_SCENE)=0;
    mode_party=1;party_flow_begin(flow,0);assert(party_on()&&!mode&&played_as==1&&!EV_STAGE&&DIFFICULTY_ROW[1]==0&&DIFFICULTY_ROW[2]==1);
    assert(party_flow_first()==0x40&&after(0)==0x41&&after(0)==FLOW_LIST&&difficulty==3);
    I32(flow+FLOW_PHASE)=1;assert(after(0)==0);I32(flow+FLOW_PHASE)=2;
    /* its results have a picture and a number of their own, and both go again */
    p->result[1]=1;p->result[0]=33;container[1]=11;p->fans[0]=160;assert(party_sign()==1);
    party_scene_of(PARTY_LIST);assert(container[1]==11);party_scene_of(PARTY_STAGE);assert(container[1]==33);
    party_total(0,9,0,0);assert(!put);for(i=0;i<FLOW_COUNTS+40;i++)party_total(0,9,0,0);assert(put==40);party_scene_of(PARTY_LIST);assert(container[1]==11);p->result[1]=0;party_scene_of(PARTY_LIST);
    /* a song that is not in the list is not played */
    flow_song=4;assert(after(0x24)==FLOW_LIST);
    flow_song=3;for(i=0;i<3;i++){assert(after(0x24)==FLOW_PLAY&&EV_SONG==3&&EV_CHART==1&&EV_STAGE==i&&p->played[i]==1003);assert(after(0)==FLOW_STAGE&&staged==i+1);assert(after(0)==(i<2?FLOW_LIST:0x45));}
    EV_CHART=3;assert(party_kind()==PARTY_CHART_KIND);
    /* the extra song, or none of it */
    p->extra[0].key=SONG_KEY+8;p->extra[0].chart=0;decides=1;assert(after(0)==0x46&&after(0)==FLOW_PARTY+PARTY_DECIDE&&from(FLOW_PARTY+PARTY_DECIDE,0)==FLOW_PLAY&&EV_SONG==8&&!EV_CHART&&EV_STAGE==3&&from(FLOW_PLAY,0)==FLOW_STAGE&&after(0)==0x40);decides=0;
    party_way.screen=PARTY_AFTER;bound=0;assert(after(0)==0x40);
    /* EXIT: to the events, with what was played, and out */
    party_way.screen=PARTY_LIST;p->stage=0;assert(after(FLOW_LEAVE)==0x40&&!finished);
    party_way.screen=PARTY_LIST;p->stage=1;assert(after(FLOW_LEAVE)==0x45&&finished==1);
    /* every row its own difficulty */
    window.active=1;window.view=3;window.diffs=diffs;I32(state+0x3c)=3;EV_STAGE=2;
    for(i=0;i<3;i++){I32(state+8)=i;party_select_step(scene);assert(I32(scene+0x54)==i&&DIFFICULTY_ROW[i]==diffs[i]&&I32(state+0x34)==2);}
    I32(state+0x3c)=1;party_select_step(scene);assert(!I32(scene+0x54));
    side=0;party_way.screen=PARTY_SELECT;assert(after(FLOW_LEAVE)==FLOW_LEAVE&&!party_on()&&played_as==1&&DIFFICULTY_ROW[1]==6&&DIFFICULTY_ROW[2]==6);
    assert(party_shown(0)==2&&party_shown(1)==5);
    /* STORY: the options that it does not have are off from a song to its result; what song select counts */
    assert(story_counts(0)<0);story=1;party_scene_of(PARTY_PLAY);assert(plain);party_scene_of(PARTY_STAGE);assert(plain);party_scene_of(PARTY_LIST);assert(!plain);
    assert(story_counts(0)==3&&story_counts(1)==7&&story_counts(2)==3&&story_counts(3)==20);story_cleared=9;assert(story_counts(0)==7&&story_counts(2)==9);
    /* STEP UP: they are off from its beginning to its end, and the player may turn them on again */
    story=MODE_STEPUP;plain=0;mode_party=1;party_flow_begin(flow,0);assert(party_on()&&plain&&story_counts(0)<0);plain=2;party_scene_of(PARTY_PLAY);assert(plain==2);
    party_way.screen=PARTY_SELECT;assert(after(FLOW_LEAVE)==FLOW_LEAVE&&!plain);
    kingdom();
    return 0;
}
