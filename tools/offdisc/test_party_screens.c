/* Host test of party_screens.c: what its screens do with the player's keys, and what they draw. With arguments (screen, event,
 * fans, frame, keys as frame:input ...) it writes the draws of that frame. */
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
typedef unsigned u32;typedef int s32;typedef unsigned char u8;typedef unsigned short u16;typedef signed char s8;
#include "songdb.h"
#define key_alias(key) (key)
#define PARTY_TEST
#define LOOP_PAD()
#define I32(p) (*(s32 *)(p))
#define EV_NOTES 2
#define EV_FAILED 22
#define EV_JUDGED 7
#define ev_hard(player) 0
#define ev_options(side) no_options
#define ev_easy(side) 0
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
#define event_all() 0
static u32 pools_stale;
#define NPOOL 5
#include "party.c"
#define kingdom_random(n) 0
#define ev_need(n) (n)
#define event_of(k) (k)
static u32 events_won;
#define event_wins(bits) (events_won|=(bits))
#define event_level(key,d) (10+(d))
#include "kingdom.c"
static u32 pressing;static s32 ended=-1,going,loaded,show,sounds;
#define LAIR 1000                                        /* the clips of the second container */
static struct {u32 what,tick,over;s32 x,y,own,under,layer;} drawn[200];static u32 n;static s32 kingdom_scene;
static void ANIMATION_DRAW(u32 c,u32 a,u32 t,u32 o,const s32 *p){assert((c==GALLERY_FIRST||c==GALLERY_FIRST+1)&&(s32)t>=0&&p[4]==100);drawn[n].what=c==GALLERY_FIRST?a:LAIR+a;drawn[n].x=p[0];drawn[n].y=p[1];drawn[n].tick=t;drawn[n].over=o;drawn[n].own=-1;drawn[n++].layer=p[13];}
static void BADGE_DRAW_AT(u32 s,s32 x,s32 y,s32 a,s32 b,s32 c,s32 d,s32 own,s32 under,s32 m,const short *r,s32 l)
{assert((s>>16==GALLERY_FIRST||(s>>16)-0x12b<3)&&a==b&&((a==100||a==80)||kingdom_scene)&&!c&&!d&&m==2&&(r[2]==640||story_on()||kingdom_scene));drawn[n].what=s&0xffff;drawn[n].x=x;drawn[n].y=y;drawn[n].own=own;drawn[n].under=under;drawn[n++].layer=l;}
#define party_starts(side) (!(side)&&(pressing&PARTY_SKIP))
#define party_says_ok(side) (!(side)&&(pressing&PARTY_OK))
#define party_goes_back(side) ((side)&&(pressing&PARTY_BACK))
#define pad_ccw(side) (pressing&PARTY_LEFT)
#define pad_cw(side) (pressing&PARTY_RIGHT)
static u32 sound_files[64][3],heard;static s32 quiet,hushed;
#undef SOUND_FILES
#define SOUND_FILES sound_files
#define party_quiet() (quiet++)
#define party_hush(id) (hushed=(id))
#define party_load(s,list,o) ((void)(s),heard=sound_files[48][0],loaded=(s)->screen==PARTY_DECIDE?(list)[1]==0x12b&&(list)[3]==0x12d&&(list)[4]==-1:(list)[0]==GALLERY_FIRST&&(kingdom_scene?(list)[1]==-1||(list)[1]==GALLERY_FIRST+1:(list)[1]==(story_on()&&(s)->screen==PARTY_SELECT?452:-1))&&(list)[2]==-1?(o):0)
#define party_come(s) (I32((s)->game+0x2c)=2)
#define party_go(s) ((void)(s),going=1)
#define party_end(s,to) ((void)(s),ended=(to))
#define party_run(s,a,b) ((void)(s),(void)(a),(void)(b))
#define party_sound(id) (sounds++,last_sound=(id))
static u32 last_sound,bank,streamed;static s32 silent,held;static const u16 *words;
#define story_callback(c,f,a) ((void)0)
#define story_bank(file,v) (bank=sound_files[file][0])
#define story_stream(file) (streamed=sound_files[file][0])
#define story_silence() (silent++)
#define story_random(n) 0
#define story_effect(side) (held)
#define pad_select(side) (pressing&PARTY_CHART)
#define story_name(node) (named=(node)[0])
static s32 named,style;
#define story_style() style
#define story_words() words
#define container_words(number) lair_words
static const u16 *lair_words;
#define story_fill_hook 0
#define ANIMATION_OF drawn_of
static u32 drawn_of=303;static s32 at_party=1;s32 party_on(void){return at_party;}
#define QPRO_TEST
static u32 figures[1][0x8a];static unsigned long long packets[64],*packet=packets;static s32 figures_loaded;
#define QPRO_LOADED figures_loaded
#define qpro_entry(k) figures[k]
#define qpro_packet packet
#define QPRO_3D 27
#define qpro_pread(lba,off,k,to) (k)
#define qpro_style() 0
#include "qpro.c"
static s32 figure[2];
#define qpro_draw_in(cut,p,x,y,z,m,c,l) (assert((cut)[2]-(cut)[0]==52))
#define qpro_draw(p,x,y,z,m,c,l) (figure[0]=(x),figure[1]=(y))
static s32 EV_SONG=5,EV_CHART,select_as;
#define select_style() select_as
#define spr_genre(id) (0x12c0000+(id))
#define spr_big(id) (0x12b0000+(id))
#define spr_artist(id) (0x12d0000+(id))
#include "party_screens.c"

static struct party_scene scene;
static void open_(s32 screen){memset(&scene,0,sizeof scene);scene.screen=screen;going=0;pressing=0;loaded=0;assert(party_scene_begin(&scene)&&loaded);I32(scene.game+0x2c)=1;party_scene_run(&scene,0,0);I32(scene.game+0x2c)=3;}
static void frames(s32 count){while(count--){n=0;party_scene_run(&scene,0,0);}}
static void press(u32 key){pressing=key;frames(1);pressing=0;frames(1);}
static s32 has(u32 what,s32 sprite){u32 i;for(i=0;i<n;i++)if(drawn[i].what==what&&(drawn[i].own>=0)==sprite)return 1;return 0;}
static u32 number(s32 y,s32 end){u32 i,v=0,at=1;for(i=0;i<n;i++)if(drawn[i].own>=0&&drawn[i].what<10&&drawn[i].y==y&&drawn[i].x<end&&drawn[i].x>=end-17*7)v+=drawn[i].what*at,at*=10;return v;}
static u32 small(s32 y){u32 i,v=0,at=1;for(i=0;i<n;i++)if(drawn[i].own>=0&&drawn[i].what>=PARTY_SMALL&&drawn[i].what<PARTY_SMALL+10&&drawn[i].y==y)v+=(drawn[i].what-PARTY_SMALL)*at,at*=10;return v;}

static s32 drew(u32 what,s32 sprite){u32 i;for(i=0;i<n;i++)if(drawn[i].what==what&&(drawn[i].own>=0)==sprite)return i;return -1;}
static void fill(s32 what){s32 node[16]={STORY_NODE+what,0,100,50,100,100,0,0,100,0,2,0,0,0,0,9};n=0;story_fill(node);}
static void decide(void)
{
    s32 i;
    event.party.decide[0]=77;event.party.decide[1]=3;select_as=1;EV_CHART=2;
    open_(PARTY_DECIDE);assert(skin_word(SKIN_ENTRIES+GALLERY_FIRST*16)[1]==77);
    frames(DECIDE_LENGTH-1);assert(!going&&drew(0,0)>=0);pressing=PARTY_OK;frames(1);pressing=0;assert(going&&drew(0,0)>=0);
    for(i=0;i<5;i++){fill(DECIDE_GENRE+i);assert(n==1);}
    fill(DECIDE_LEVEL);assert(has(2,1));fill(DECIDE_PLAYER);assert(has(5,1));
    select_as=4;frames(1);assert(drew(1,0)>=0);
    I32(scene.game+0x2c)=5;ended=9;party_scene_run(&scene,0,0);assert(!ended);select_as=0;
}
static void story_screens(void)
{
    static struct party_song songs[STORY_LISTS*STORY_SONGS];struct party *p=&event.party;s32 i,e;
    /* first clip: people from 1, frame 2, window 3, names from 4; three steps: a text of two letters, by itself on; one that waits; the end */
    static const u16 tale[]={1,2,3,5,TALE_MARK,3,5,18,26, 101,STEP_NEXT,4,TALE_PLAY,0,TALE_TEXT,0,2,7|10<<10,8|10<<10,TALE_EFFECT,3,0, 30,0,TALE_NOBODY,TALE_STOP,0,TALE_MUSIC,2,0, 0,STEP_END,TALE_NOBODY,0};
    memset(kept,0,sizeof kept);memset(event.story,0,sizeof event.story);p->story_mode=1;p->song=songs;p->songs=STORY_SONGS;
    for(e=0;e<STORY_LISTS;e++)for(i=0;i<STORY_SONGS;i++)songs[e*STORY_SONGS+i].key=i<story_length(e)?SONG_KEY+i:NOSLOT;
    for(i=0;i<STORY_FILES;i++)p->file[i][0]=100+i,p->file[i][1]=1;
    for(i=0;i<1+2*STORY_TALES;i++)p->effects[i][0]=300+i,p->effects[i][1]=1;
    for(i=0;i<PARTY_MUSIC;i++)p->music[i][0]=400+i,p->music[i][1]=1;
    for(e=0;e<7;e++)for(i=0;i<story_asks[e];i++)story_put(story_place(STORY_STAGES+e,i),2,2);
    /* the choice: a level, which stops at the ends, then one of its open stages, which go round */
    open_(PARTY_SELECT);assert(skin_word(SKIN_ENTRIES+GALLERY_FIRST*16)[1]==100&&!scene.at&&heard==400);
    press(PARTY_RIGHT);assert(!scene.at);frames(STORY_CHOICE);press(PARTY_LEFT);assert(!scene.at);press(PARTY_RIGHT);assert(scene.at==1&&last_sound==STORY_MOVES);
    fill(FILL_LEVEL);assert(drew(STORY_LEVEL+1,1)>=0);fill(FILL_STAGE);assert(drew(STORY_STAGE+1,1)>=0);fill(FILL_CHAPTER);assert(drew(STORY_CHAPTER+1,1)>=0);
    fill(FILL_BALL+7);assert(drew(STORY_BALL+7,1)>=0);fill(FILL_BALL+8);assert(drew(STORY_BALL_CLOSED,1)>=0);
    press(PARTY_OK);assert(story.phase==1&&story_last==1);press(PARTY_OK);assert(!story.decided);frames(STORY_SLIDE);assert(story.phase==2&&scene.at==STORY_STAGES+7);
    press(PARTY_RIGHT);assert(scene.at==STORY_STAGES);fill(FILL_CLEARED);assert(drew(STORY_DIGIT+2,1)>=0);press(PARTY_LEFT);assert(scene.at==STORY_STAGES+7);
    press(PARTY_OK);assert(!going&&p->event==STORY_STAGES+7&&p->story);frames(STORY_DECIDE_LENGTH);assert(going);
    open_(PARTY_SELECT);assert(scene.at==1);frames(STORY_CHOICE);press(PARTY_BACK);assert(going&&p->event<0&&last_sound==STORY_BACK);
    fill(FILL_NAME+1);assert(!n&&named==STORY_NODE+FILL_NAME+1);
    for(style=0;style<6;style++){static const u8 at[6]={0,2,3,3,1,1};frames(1);assert(drew(STORY_PLATES+at[style],0)>=0);}style=0;
    /* a story: its files, its own sounds, a button for the whole text and one for the next step */
    p->event=STORY_STAGES+7;words=tale;open_(PARTY_AFTER);assert(skin_word(SKIN_ENTRIES+GALLERY_FIRST*16)[1]==100u+1+STORY_PUZZLES+STORY_TALES+7&&bank==300u+1+STORY_TALES+7&&loaded==PARTY_WITH_NONE);
    frames(2);assert(last_sound==0x20003&&drew(0,0)>=0&&drew(4,0)>=0&&drew(7,1)>=0&&drew(8,1)<0&&drew(5,0)<0);frames(1);assert(drew(8,1)>=0);
    pressing=PARTY_OK;frames(1);pressing=0;assert(!story.step&&drew(8,1)>=0&&drew(5,0)>=0);frames(1);assert(story.step==1&&streamed==402&&drew(0,0)<0);
    frames(30+TALE_WAITS);assert(story.step==1&&!going);frames(2);assert(story.step==2);frames(1);assert(going);
    I32(scene.game+0x2c)=5;ended=-1;frames(1);assert(!ended&&!bank);
    open_(PARTY_BEFORE);assert(skin_word(SKIN_ENTRIES+GALLERY_FIRST*16)[1]==100u+1+STORY_PUZZLES+7);frames(2);press(PARTY_SKIP);assert(going);
    /* the puzzle: what the songs brought, one after another, and kept */
    p->event=STORY_STAGES;open_(PARTY_RESULT);assert(skin_word(SKIN_ENTRIES+GALLERY_FIRST*16)[1]==100u+1+3&&bank==300);i=story.left;assert(i==25*(2+3+3+4+5+7)/43);
    fill(FILL_PANEL+4);assert(drew(PUZZLE_COVER,1)>=0);
    for(e=0;e<20000&&!going;e++)frames(1);assert(going&&story_ones(story_bits(story_puzzle(1,0),STORY_PANELS))==i&&!story_new_panels(1,0));
    for(e=0;e<6;e++)for(i=0;i<story_length(e);i++)story_put(story_place(STORY_STAGES+e,i),2,2);
    open_(PARTY_RESULT);for(e=0;e<20000&&!going;e++){press(PARTY_OK);}assert(going&&story_bits(story_puzzle(1,0),STORY_PANELS)==(1u<<STORY_PANELS)-1);fill(FILL_PANEL+4);assert(!n);
    p->story_mode=0;
}
static s32 through(s32 limit){s32 i;for(i=0;i<limit&&!going;i++)frames(1);return i;}
static void step_up(void)
{
    static u16 places[2*(STEPUP_GOAL+1)];struct party *p=&event.party;s32 i;static const s32 list[3]={303,302,-1};const s32 *longer;
    memset(kept,0,sizeof kept);memset(event.story,0,sizeof event.story);p->story_mode=MODE_STEPUP;words=places;sounds=0;
    for(i=0;i<=STEPUP_GOAL;i++)places[2*i]=5850-100*i,places[2*i+1]=300;
    for(i=0;i<STEPUP_FILES;i++)p->file[i][0]=100+i,p->file[i][1]=1;
    for(i=0;i<PARTY_MUSIC;i++)p->music[i][0]=400+i,p->music[i][1]=1;
    p->effects[0][0]=300;p->effects[0][1]=1;sound_files[LIST_FILE][0]=77;sound_files[LIST_FILE][1]=1;
    /* the first time: what it is, the level, whose ends stop the turntable, then the figure walks to the first place */
    open_(PARTY_SELECT);assert(skin_word(SKIN_ENTRIES+GALLERY_FIRST*16)[1]==100&&heard==77&&bank==300&&way.phase==PHASE_INTRO);
    press(PARTY_OK);assert(way.phase==PHASE_INTRO);frames(ROAD_READY);assert(drew(ROAD_INTRO,0)>=0&&drew(ROAD_GROUND,0)>=0&&drew(ROAD_PATH,0)<0&&drew(ROAD_PATH+9,0)>=0);
    press(PARTY_OK);assert(way.phase==PHASE_LEVEL&&last_sound==ROAD_CHOSEN);press(PARTY_RIGHT);assert(!way.level);frames(ROAD_READY);press(PARTY_LEFT);assert(!way.level&&last_sound==ROAD_CHOSEN);
    for(i=1;i<7;i++){press(PARTY_RIGHT);assert(way.level==(i<5?i:4)&&last_sound==ROAD_MOVES);}
    fill(WAY_LEVEL);assert(drew(ROAD_LEVEL+4,1)>=0);fill(WAY_LEVEL_WAS);assert(drew(ROAD_LEVEL+3,1)>=0);fill(WAY_SMALL+4);assert(!n);fill(WAY_SMALL+3);assert(drew(ROAD_SMALL+3,1)>=0);
    press(PARTY_LEFT);press(PARTY_OK);assert(way.phase==PHASE_DECIDED);frames(ROAD_FIRST);assert(way.phase==PHASE_FIRST&&last_sound==ROAD_ARRIVES);
    fill(WAY_PLACE);assert(drew(ROAD_PLACE+1,1)>=0);fill(WAY_PLACE_WAS);assert(drew(ROAD_PLACE,1)>=0);
    through(200);assert(going&&p->event==3*STEPUP_MONTHS&&stepup.place==1&&!stepup_place()&&drew(ROAD_GROUND,0)>=0);frames(1);assert(p->event==36&&way.phase==PHASE_GONE);
    I32(scene.game+0x2c)=5;ended=-1;frames(1);assert(!ended&&!bank);
    /* song select has it behind it, at the place, with the level's passes */
    story_put(STEPUP_COUNT+9,3,2);longer=stepup_with_road(list);assert(longer[0]==303&&longer[1]==302&&longer[2]==PARTY_CONTAINER&&longer[3]==-1&&skin_word(SKIN_ENTRIES+GALLERY_FIRST*16)[1]==102);
    n=0;stepup_behind(20);assert(n&&drawn_of==303);for(i=0;i<(s32)n;i++)assert(drawn[i].layer==20);assert(drawn[n-1].what==ROAD_GROUND&&drawn[0].what==ROAD_NAMES);
    fill(WAY_PASS+1);assert(drew(ROAD_PASS,1)>=0);fill(WAY_PASS+2);assert(!n);
    at_party=0;assert(stepup_with_road(list)==list);n=0;stepup_behind(20);assert(!n);at_party=1;
    /* the result: the passes that lead on are seen until the figure walks; a button goes on, or time */
    stepup.place=2;stepup.from=1;stepup.had=4;stepup.has=1;open_(PARTY_RESULT);assert(skin_word(SKIN_ENTRIES+GALLERY_FIRST*16)[1]==101&&heard==400+PARTY_RESULT_MUSIC);
    frames(ROAD_RESULT);assert(way.phase==PHASE_RESULT);fill(WAY_PASS+2);assert(drew(ROAD_PASS,1)>=0);frames(1);assert(way.phase==PHASE_PASSED&&last_sound==ROAD_PASSED&&drew(ROAD_NEXT,0)>=0);
    press(PARTY_OK);assert(way.phase==PHASE_WALK&&last_sound==ROAD_ARRIVES);fill(WAY_PASS+2);assert(drew(ROAD_PASS,1)>=0);frames(ROAD_WALKS);assert(way.phase==PHASE_END);fill(WAY_PASS+1);assert(!n);
    assert(!going&&through(400)>200&&going);
    stepup.place=stepup.from=1;open_(PARTY_RESULT);assert(through(1000)==ROAD_RESULT+ROAD_WAITS+1&&last_sound==ROAD_ARRIVES);
    stepup.place=STEPUP_GOAL;stepup.from=STEPUP_GOAL-1;open_(PARTY_RESULT);frames(ROAD_RESULT+1);press(PARTY_OK);frames(ROAD_WALKS);assert(way.phase==PHASE_GOAL&&last_sound==ROAD_AT_GOAL&&drew(ROAD_GOAL,0)>=0);
    for(i=n=0,frames(1);i<(s32)n;i++)ended+=drawn[i].own<0&&drawn[i].what==ROAD_SEASON;assert(ended>=ROAD_FALLS);press(PARTY_OK);assert(way.phase==PHASE_END);press(PARTY_BACK);assert(going);
    /* on the way: no introduction; an older month after the level, and back */
    story_put(STEPUP_PLACE,6,12);story_put(STEPUP_LAST,3,2);story_put(STEPUP_COUNT+6,3,1);open_(PARTY_SELECT);assert(way.phase==PHASE_LEVEL&&way.level==2&&way.passes==1&&way.month==2);
    frames(ROAD_READY);press(PARTY_OK);frames(ROAD_DECIDES);assert(way.phase==PHASE_MONTH&&!going);frames(ROAD_READY);press(PARTY_RIGHT);assert(way.month==2);
    press(PARTY_LEFT);assert(way.month==1&&way.place==5&&!way.passes);press(PARTY_BACK);assert(way.phase==PHASE_LEVEL&&way.place==12&&way.passes==1&&way.month==2);
    frames(ROAD_READY);press(PARTY_OK);frames(ROAD_DECIDES+ROAD_READY);press(PARTY_LEFT);press(PARTY_LEFT);press(PARTY_LEFT);assert(!way.month&&way.place==1);press(PARTY_OK);assert(going&&p->event==24&&stepup.place==12);
    stepup_with_road(list);assert(way.place==1&&!way.passes);
    open_(PARTY_SELECT);frames(ROAD_READY);press(PARTY_BACK);assert(going&&p->event<0);I32(scene.game+0x2c)=5;frames(1);assert(ended==0x7fffffff);
    /* parts for the Qpro: the outfit of each month whose songs are all cleared in this level, that of the goal; only what is new and has pictures */
    {static struct qpro qpro;u32 all=0;s32 month=4;event.qpro=&qpro;memset(qpro.there,0xff,sizeof qpro.there);p->event=2*STEPUP_MONTHS+month;
    for(i=0;i<(s32)p->songs;i++)if(p->song[p->event*p->songs+i].key!=NOSLOT){if(all++)story_put(story_place(p->event,i),2,2);else month=i;}
    stepup.place=stepup.from=20;open_(PARTY_RESULT);assert(all&&!way.prize);story_put(story_place(p->event,month),2,2);
    open_(PARTY_RESULT);assert(way.prize);frames(ROAD_RESULT+1);assert(way.phase==PHASE_PRIZE&&last_sound==ROAD_PASSED&&drew(ROAD_PRIZE,0)>=0);press(PARTY_OK);assert(way.phase==PHASE_END);
    #define WON(kind,part) (QPRO_BIT(qp_kept->won,qpro_place(kind,part)))
    assert(WON(QPRO_HEAD,7)&&WON(QPRO_HAIR,8)&&WON(QPRO_HAND,8)&&WON(QPRO_BODY,8)&&!WON(QPRO_FACE,1)&&!WON(QPRO_BODY,7));       /* August's */
    open_(PARTY_RESULT);assert(!way.prize);
    stepup.place=STEPUP_GOAL;stepup.from=STEPUP_GOAL-1;qpro.there[qpro_place(QPRO_FACE,1)>>3]&=~(1<<(qpro_place(QPRO_FACE,1)&7));open_(PARTY_RESULT);
    assert(way.prize&&WON(QPRO_HEAD,12)&&WON(QPRO_BODY,13)&&!WON(QPRO_FACE,1));event.qpro=0;open_(PARTY_RESULT);assert(!way.prize);}
    p->story_mode=0;words=0;
}
static void kingdom_fills(s32 what){s32 node[16]={STORY_NODE+what,0,100,50,100,100,0,0,100,0,2,0,0,0,0,9};n=0;story_fill(node);}
static void kingdom_screens(void)
{
    static struct kingdom land;static u16 places[256];static const short middles[8]={0};struct party *p=&event.party;struct kingdom_kept *kept;s32 i,beaten;
    kingdom_scene=1;memset(kept,0,sizeof kept);event.kingdom=&land;kept=kd_kept;words=places;lair_words=(const u16 *)middles;p->story_mode=MODE_STEPUP;
    for(i=0;i<KINGDOM_FILES;i++)land.file[i][0]=200+i,land.file[i][1]=1;
    for(i=0;i<PARTY_MUSIC;i++)p->music[i][0]=400+i,p->music[i][1]=1;
    for(i=1;i<3;i++)p->effects[i][0]=300+i,p->effects[i][1]=1;
    for(i=0;i<BOSSES;i++)event.song[i]=SONG_KEY+i;
#define FILE_OF_SCREEN skin_word(SKIN_ENTRIES+GALLERY_FIRST*16)[1]
    /* the first visit: what it is about, then only the places that are open, round and round */
    open_(KINGDOM_MAP);assert(FILE_OF_SCREEN==201&&bank==301&&heard==401);frames(MAP_READY+2);assert(drew(MAP_ABOUT,0)>=0&&drew(MAP_CURSOR,0)<0);
    press(PARTY_OK);assert(kingdom.phase==MAP_TELLS);frames(MAP_TOLD);press(PARTY_OK);assert(kingdom.phase==MAP_CHOICE&&drew(MAP_CURSOR,0)>=0);
    press(PARTY_RIGHT);assert(kingdom.at==1&&last_sound==KINGDOM_MOVES);press(PARTY_LEFT);press(PARTY_LEFT);assert(kingdom.at==2);
    press(PARTY_OK);assert(kd.on&&kd.place==2&&kd.boss<0&&!going);frames(MAP_ENDS);assert(going);
    open_(KINGDOM_MAP);kept->experience=500;frames(MAP_READY+2);assert(kingdom.phase==MAP_CHOICE&&kingdom.at==2);press(PARTY_BACK);assert(going&&!kd.on);
    /* pieces: a boss's place shows them, and the bosses' place is open */
    kept->experience=10000;kept->pieces[0]=0x3ff;open_(KINGDOM_MAP);assert(heard==402);frames(MAP_READY+2);while(kingdom.at!=3)press(PARTY_RIGHT);assert(kingdom_shown.boss==0&&drew(MAP_PIECES,0)>=0);
    kingdom_fills(FILL_PIECES);assert(n==5);kingdom_fills(FILL_PIECES+2);assert(!n);kingdom_fills(FILL_OPEN+1);assert(drew(WINDOW_OPEN+1+3,1)>=0);
    while(kingdom.at!=PLACE_BOSSES)press(PARTY_RIGHT);press(PARTY_OK);assert(kingdom_bosses());
    /* BOSS SELECT: the ones with an open chart; the chart stays where the next one has it */
    kept->pieces[2]=0x1f;open_(KINGDOM_BOSSES);assert(FILE_OF_SCREEN==200&&kingdom.n==2&&heard==405);frames(BOSS_ROUND);
    press(PARTY_CHART);assert(kingdom.chart==1&&last_sound==KINGDOM_CHART);press(PARTY_CHART);assert(!kingdom.chart);press(PARTY_CHART);
    press(PARTY_RIGHT);assert(kingdom.boss[kingdom.at]==2&&!kingdom.chart);press(PARTY_RIGHT);assert(!kingdom.boss[kingdom.at]&&kingdom.chart==1);frames(BOSS_TURNS);
    kingdom_fills(FILL_BOSS_NAME);assert(drew(BOSS_NAMES+1,1)>=0);kingdom_fills(FILL_COVER+2);assert(drew(BOSS_COVER,1)>=0);kingdom_fills(FILL_COVER+1);assert(!n);
    press(PARTY_OK);assert(!going);frames(BOSS_ENDS);assert(going);i=-1;assert(!bosses_chosen(&i)&&i==1);
    /* the result: two enemies beaten, one got away; a level reached; whatever is pressed, it ends as the rules have it */
    for(beaten=0;beaten<2;beaten++){
        memset(kept,0,sizeof *kept);kept->experience=2400;kept->jewels=beaten?0xffe:0;kingdom_begin(0);
        for(i=0;i<3;i++){kd.song[i].met=1;kd.song[i].enemy=i;kd.song[i].won=beaten||i<2;}
        kingdom_finish();assert(kingdom_complete==beaten);open_(KINGDOM_RESULT);assert(FILE_OF_SCREEN==203&&skin_word(SKIN_ENTRIES+LAIR_CONTAINER*16)[1]==205&&bank==302&&heard==404);
        assert(kingdom_shown.experience==2400&&kingdom_shown.level==5&&!kingdom_shown.combo);frames(62+75);assert(figure[0]==430&&figure[1]==180&&drew(LAIR,0)>=0&&drew(LAIR+1,0)>=0&&drew(LAIR+4,0)>=0&&drew(LAIR+7,0)>=0);
        if(beaten)for(i=0;i<9000&&!going;i++)frames(1);else for(i=0;i<3000&&!going;i++)press(PARTY_OK);
        assert(going&&kingdom_shown.experience==(s32)kept->experience&&kingdom_shown.dera==(s32)kept->dera&&kingdom_shown.jewels==kept->jewels&&kingdom_shown.combo==kept->combo&&kingdom_shown.level==kingdom_level()&&kingdom_shown.level>5);
    }
    event.kingdom=0;kingdom_scene=0;p->story_mode=0;words=0;
}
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
    sounds=0;open_(PARTY_RESULT);assert(sounds==1);frames(PARTY_READY);assert(!number(229,574)&&number(276,574)==500&&number(322,574)==700&&!small(138));
    frames(PARTY_COUNT+1);assert(number(229,574)==1230&&small(138)==1000&&small(198)==30&&number(276,574)==500&&has(PARTY_RANK+1,0)&&!has(PARTY_WON,0));
    frames(PARTY_PAUSE+PARTY_COUNT);assert(!number(229,574)&&number(276,574)==1730&&!number(322,574)&&has(PARTY_BARS+3,1)&&has(PARTY_WON,0)&&!going);
    /* a key ends each of the counts; leaving, its sounds stop */
    open_(PARTY_RESULT);frames(PARTY_READY);press(PARTY_OK);assert(!going&&number(229,574)==1230&&number(276,574)==500);press(PARTY_OK);assert(number(276,574)==500);
    frames(PARTY_PAUSE);press(PARTY_OK);assert(number(276,574)==1730&&has(PARTY_WON,0));press(PARTY_OK);assert(!going);frames(PARTY_READY);quiet=0;press(PARTY_OK);assert(going&&quiet&&hushed==PARTY_BEHIND);
    /* the arcade's music goes in the way of the menus', whose file stays theirs; without it none */
    assert(loaded==PARTY_WITH_NONE);p->music[0][0]=77;p->music[0][1]=1;SOUND_FILES[MENU_FILE][0]=5;open_(PARTY_SELECT);assert(loaded==PARTY_WITH_MUSIC&&heard==77&&SOUND_FILES[MENU_FILE][0]==5);
    decide();story_screens();step_up();kingdom_screens();
    return 0;
}
