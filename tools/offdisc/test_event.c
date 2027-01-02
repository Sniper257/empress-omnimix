/* Host test of event.c: how SIRIUS PS2's extra stages open and what is won there. */
#include <assert.h>
#include <string.h>
#include <sys/mman.h>
typedef unsigned u32;typedef int s32;typedef unsigned char u8;typedef unsigned short u16;typedef signed char s8;
#include "songdb.h"
#include "custom_art.h"
#define EVENT_TEST
#define LOOP_PAD()
#define ALBUM 40                                        /* slots 0..22 the event's songs; 23.. older ones; 30.. SIRIUS's */
static void play(s32 stage,s32 slot,s32 d,s32 great,s32 failed),stages(s32 version,s32 level,s32 great);
static sdb_t sdb;static struct event event;static struct courses courses;
static u8 versions[600],records[600][5][28],summary[600][SUMMARY_BYTES],expert[COURSE_BYTES(1)];
static s32 side_dp,second_only,standard=1,hard,gauge,game_kind,legacy_used,options[2][14],judged_as[32];static u32 play_fresh;
static s32 party_there(void){return event.party.file[0][1]!=0;}
static u8 dan[COURSE_BYTES(0)];static u32 pools_stale;
#define course_side() side_dp
#define alias_key(song) (song)
#define slot_summary(k) summary[k]
#define ensure_saves() 1
#define bind_keys(keys,n) ((void)(keys),(n))
#define key_alias(key) ((key)-SONG_KEY+104)
#define party_on() 0
#define ev_game_stage(scene) ((void)(scene),*(s32 *)0x794710=game_kind)
#define ev_standard() standard
#define ev_second() second_only
static s32 begins_with=-1;
#define ev_difficulty(d) (begins_with=(d))
#define ev_result(player) ((void)(player),(const s32 *)judged_as)
#define ev_options(side) options[side]
#define ev_easy(side) options[side][5]
#define ev_hard(player) hard
#define ev_hard_kind(side) (options[side][6]?options[side][6]:hard)
static s32 luck[8],lucky;
#define kingdom_random(n) ((s32)(luck[lucky++&7]%(n)))
#define ev_gauge(player) gauge
static u8 *slot_save(s32 k,s32 mode,s32 d){(void)mode;return records[k][d];}
static skin_t skin;static u32 chosen,rolled;
s32 qpro_locked(s32 k){(void)k;return 0;}
static s32 outfit_song;void qpro_song_won(s32 won){outfit_song=won;}
#define AUTO_PLAY_TEST
static u8 auto_flags;
#include "auto_play.c"
static s32 dj_points[2],dj_class[2];
#define item_points(side) dj_points[side]
#define item_class(side) dj_class[side]
static s32 prize_open(s32 i);
static s32 shop_open(s32 category,s32 n){return skin.home_game!=GAME_LINCLE||category||n<1||n>3||prize_open(NARRATOR_SONGS+n-1);}      /* test_qpro_screen.c has the shop */
#include "event.c"
static u32 cs_native_asset(u32 category){assert(!category);return chosen;}
static u32 ca_random(u32 n){assert(n==OWN_FRAME_RANDOM(skin.home_game));return rolled;}

#define ENTRY(n) skin_word(SKIN_ENTRIES+(n)*16)
/* a song's frame: the first container it is asked for, and the pack its layout goes by; then all as before */
static void frame(u32 choice,u32 file,u32 pack,u32 theme)
{
    u8 play[16]={0};
    chosen=choice;event_frame(play);
    assert(ENTRY(67)[1]==file&&skin.frame_pack==pack&&play[9]==theme&&play[4]==(theme==6));
    assert(ENTRY(183)[1]==((choice==9?rolled:choice)>6?2009:3)&&ENTRY(189)[1]==((choice==9?rolled:choice)>6?2006:4)&&EFFECT_NONE==(pack?77:~0u));
    event_frame(0);assert(ENTRY(67)[1]==1&&ENTRY(183)[1]==3&&ENTRY(189)[1]==4&&skin.frame_pack==9&&EFFECT_NONE==77);
}
/* the same in Resort Anthem and Lincle: the launcher's, the arcade's other three, EMPRESS's own, RANDOM */
static void later(s32 choice,u32 file,u32 pack)
{
    u8 play[16]={0};
    chosen=choice;event_frame(play);
    assert(ENTRY(67)[1]==file&&skin.frame_pack==pack&&!play[4]&&!play[9]);
    event_frame(0);assert(ENTRY(67)[1]==1&&skin.frame_pack==9);
}
static void frames(void)
{
    s32 i,k;
    for(i=0;i<EVENT_FRAMES;i++)for(k=0;k<EVENT_FRAME_FILES;k++)event.frame[i][k][0]=1000+i*10+k,event.frame[i][k][1]=1;
    for(k=0;k<EMPRESS_FILES;k++)event.empress[k][0]=2000+k,event.empress[k][1]=1;
    for(k=67;k<73;k++)ENTRY(k)[1]=k-66;
    ENTRY(183)[1]=3;ENTRY(189)[1]=4;EFFECT_NONE=77;skin.frame_pack=9;skin.home_game=1;event.folder=-1;
    ev_kept[4]=0;frame(1,1050,EVENT_FRAME_PACK,0);frame(2,1,9,0);frame(6,1,9,0);frame(7,2000,0,0);             /* a style's: with a song of its folder */
    ev_kept[4]=1<<2;frame(2,1000,EVENT_FRAME_PACK,0);frame(3,1,9,0);event.open=1;frame(3,1010,EVENT_FRAME_PACK,0);event.open=0;ev_kept[4]=0x11111;
    frame(0,1,9,0);frame(1,1050,EVENT_FRAME_PACK,0);frame(2,1000,EVENT_FRAME_PACK,0);frame(6,1040,EVENT_FRAME_PACK,0);
    frame(7,2000,0,0);frame(8,2000,0,6);
    rolled=0;frame(9,1,9,0);rolled=6;frame(9,1040,EVENT_FRAME_PACK,0);rolled=7;frame(9,2000,0,0);rolled=8;frame(9,2000,0,6);
    event.frame[1][0][1]=0;frame(3,1,9,0);                                                  /* not made: SIRIUS's */
    skin.home_game=0;frame(2,1,9,0);
    event.frame[1][0][1]=1;ev_kept[4]=0;                                                    /* theirs are their own also inside an event's folder */
    event.open=1;
    for(skin.home_game=GAME_RESORT;skin.home_game<=GAME_LINCLE;skin.home_game++){
        s32 own=OWN_FRAMES(skin.home_game);
        event.folder=0;later(0,1,9);for(i=1;i<own;i++)later(i,990+10*i,EVENT_FRAME_PACK);later(own,2000,0);
        event.folder=-1;rolled=own-1;later(own+1,980+10*own,EVENT_FRAME_PACK);
    }
    event.open=0;
    skin.home_game=GAME_SIRIUS;
}

static void done(s32 slot,s32 d,s32 lamp,s32 rank){records[slot][d][15]=lamp<<5;records[slot][d][11]=rank<<4;}
/* the home version songs in slots 500..510, on a new save */
static u32 spelt(const char *word){u32 last=0;while(*word)last=event_code(*word++);return last;}
static void home(void)
{
    s32 i,k;
    memset(records,0,sizeof records);memset(expert,0,sizeof expert);memset(event.state,0,sizeof event.state);memset(versions,0,sizeof versions);
    memset(summary,0,sizeof summary);side_dp=second_only=hard=0;
    for(i=0;i<HOME_SONGS;i++)event.home[i]=SONG_KEY+500+i;
    for(i=0;i<100;i++)versions[100+i]=17,versions[200+i]=5;
    home_check();assert(!ev_home&&event_locked(500)&&event_locked(510)&&!event_locked(499));
    event.open=1;assert(!event_locked(500));event.open=0;
    #define WON(n) (ev_home>>(n)&1)
    #define BPM(slot,a,b) (((short *)(summary[slot]+SUM_BPM))[0]=(a),((short *)(summary[slot]+SUM_BPM))[1]=(b))
    done(130,0,2,5);done(131,0,1,5);home_check();assert(!ev_home);                          /* ASSIST and FAILED are no clear */
    for(i=0;i<16;i++)done(100+i,1,4,5);home_check();assert(!ev_home);
    done(116,2,3,5);home_check();assert(ev_home==1u<<HOME_SIRIUS);                          /* Space Dog: 17 of SIRIUS's */
    for(i=0;i<4;i++){versions[200+i]=1+i;done(200+i,0,3,5);if(i==2){home_check();assert(!WON(HOME_EARLY));}}
    versions[204]=5;done(204,0,3,5);home_check();assert(WON(HOME_EARLY)&&!WON(HOME_FAST));  /* Clione: four from 4th style or before */
    for(i=0;i<5;i++){BPM(100+i,i%2?180:120,i%2?-1:170);if(i==3){home_check();assert(!WON(HOME_FAST));}}
    home_check();assert(WON(HOME_FAST)&&!WON(HOME_TEMPO)&&!WON(HOME_RIPPLES));              /* JET WORLD: five of 170 BPM */
    for(i=0;i<3;i++){done(100+i,0,3,5);done(100+i,2,4,5);if(i==1){home_check();assert(!WON(HOME_RIPPLES));}}
    home_check();assert(WON(HOME_RIPPLES));                                                 /* 少年リップルズ: all three charts of three songs */
    done(100,1,5,5);done(102,1,5,5);done(101,1,5,5);home_check();assert(!WON(HOME_TEMPO));  /* 雪上断火: HARD on three whose tempo changes */
    done(104,1,6,5);home_check();assert(WON(HOME_TEMPO)&&!WON(HOME_COMBO));
    done(105,1,6,5);done(106,1,6,5);home_check();assert(WON(HOME_COMBO));                   /* Ignited Night: three full combos */
    /* a song played: concon for five clears with RANDOM, 雫 for one BAD or POOR at level 7 */
    EV_SONG=SONG_KEY+300;EV_CHART=1;summary[300][SUM_LEVELS+1]=6;memset(judged_as,0,sizeof judged_as);judged_as[EV_JUDGED+4]=1;options[0][1]=2;
    for(i=0;i<4;i++){play_fresh=1;home_play(0);home_play(0);}home_check();assert(!WON(HOME_RANDOM)&&!WON(HOME_DROP));
    options[0][5]=2;play_fresh=1;home_play(0);options[0][5]=0;judged_as[EV_FAILED]=1;play_fresh=1;home_play(0);judged_as[EV_FAILED]=0;
    home_check();assert(!WON(HOME_RANDOM));play_fresh=1;home_play(0);home_check();assert(WON(HOME_RANDOM)&&!WON(HOME_DROP));
    summary[300][SUM_LEVELS+1]=7;judged_as[EV_JUDGED+3]=1;play_fresh=1;home_play(0);assert(!WON(HOME_DROP));
    judged_as[EV_JUDGED+3]=0;play_fresh=1;home_play(0);assert(WON(HOME_DROP));options[0][1]=0;
    /* a game of STANDARD: 100sec. Kitchen Battle!! for its three kinds of chart, ♥LOVE² シュガ→♥ for a clear where there is no PARTY MODE */
    assert(!WON(HOME_PARTY));for(i=0;i<3;i++)play(i,300,1,20,0);assert(WON(HOME_PARTY)&&!WON(HOME_COURSES));
    options[0][8]=1;for(i=0;i<3;i++)play(i,300,i,20,0);assert(!WON(HOME_COURSES));options[0][8]=0;
    for(i=0;i<3;i++)play(i,300,2-i,20,0);assert(WON(HOME_COURSES)&&!WON(HOME_MORE));
    /* 3y3s for a ONE MORE EXTRA STAGE reached */
    stages(3,11,10);assert(event.folder==EV_OPENING);play(3,EV_FIRST,2,0,0);assert(event.next==EV_BONUS&&WON(HOME_MORE));play(4,EV_BONUS,2,0,1);
    assert((ev_home&HOME_ALL)==HOME_ALL&&!event_locked(510));
    /* codes */
    ev_home=0;ev_kept[4]=0;pools_stale=0;
    assert(!spelt("SIRIU")&&!spelt("ZSIRIUZ")&&!spelt("IRIUS")&&!pools_stale&&!ev_home);
    assert(spelt("SSIrIUS")==1&&(ev_home&HOME_ALL)==HOME_ALL&&pools_stale&&!ev_kept[4]);
    assert(spelt("XROTATION")==2);for(k=0;k<EVENT_SONGS;k++)assert(!event_locked(k));
    assert(!spelt("SIRIU")&&spelt("S")==1);
    /* AUTO: every song is played and nobody is told; the game's own AUTO PLAY stays what it is */
    auto_set(0,0);auto_begin();assert(!auto_flags&&!auto_any());
    assert(spelt("AUTO")==6);auto_begin();assert(auto_flags==3&&!auto_any()&&!auto_played(0)&&!auto_played(1)&&auto_keys(0)&&auto_keys(1));
    auto_set(0,0);auto_set(1,0);assert(!auto_flags&&!auto_any());auto_begin();auto_begin();assert(auto_flags==3&&!auto_played(0));
    auto_set(0,1);assert(auto_flags==1&&auto_played(0)&&!auto_played(1)&&auto_any());auto_begin();assert(auto_flags==1&&auto_played(0));
    auto_set(0,0);assert(spelt("AUTO")==CODE_OFF);auto_begin();assert(!auto_flags);
    sdb.event=0;assert(!spelt("SIRIUS"));home_check();sdb.event=&event;
}

/* SIRIUS's turntable and explosion */
static void items(void)
{
    memset(event.state,0,sizeof event.state);event.open=0;
    dj_points[0]=299;assert(!item_won(0));dj_points[1]=1;assert(item_won(0)&&!item_won(1));
    dj_class[0]=7;assert(!item_won(1));dj_class[1]=8;assert(item_won(1));dj_class[1]=0;dj_points[1]=0;event.open=1;assert(item_won(0)&&item_won(1));event.open=0;
}

/* what a song opens in CUSTOMIZE, in slots 510..518 */
static void rewards(void)
{
    s32 i;
    memset(records,0,sizeof records);memset(event.state,0,sizeof event.state);event.musics=1;
    for(i=0;i<REWARDS;i++)event.reward[i]=SONG_KEY+510+i;
    for(i=0;i<OWN_COVERS(GAME_SIRIUS);i++)assert(cover_won(OWN_COVER+i)==(i==1));                   /* the second is no song's */
    assert(cover_won(0)&&cover_won(OWN_COVER-1)&&cover_won(OWN_COVER_RANDOM(GAME_SIRIUS)));
    done(510,3,4,5);assert(!cover_won(OWN_COVER));                                       /* BEGINNER */
    done(510,0,1,5);assert(!cover_won(OWN_COVER));done(510,0,2,5);assert(cover_won(OWN_COVER)&&!cover_won(OWN_COVER+2));   /* FAILED, ASSIST CLEAR */
    done(511,4,3,5);assert(cover_won(OWN_COVER+2));done(514,2,3,5);assert(cover_won(OWN_COVER+5)&&!cover_won(OWN_COVER+4));
    assert(music_won(0)&&music_won(SIRIUS_MUSIC_EMPRESS)&&!music_won(1)&&!music_won(4)&&!music_won(SIRIUS_MUSIC_RANDOM)&&!music_won(12));
    done(515,3,1,5);assert(!music_won(1));done(515,1,1,5);assert(music_won(1)&&!music_won(2));  /* played is enough */
    event.reward[6]=event.reward[7]=NOSLOT;assert(music_won(2)&&music_won(3)&&!music_won(SIRIUS_MUSIC_RANDOM));                     /* a song that is not there locks nothing */
    done(518,0,1,5);assert(music_won(4)&&music_won(SIRIUS_MUSIC_RANDOM)&&!music_won(SIRIUS_MUSIC_RANDOM+1));
    memset(records,0,sizeof records);event.open=1;assert(cover_won(OWN_COVER)&&music_won(1));event.open=0;
    event.musics=0;assert(music_won(12));
}

static void play(s32 stage,s32 slot,s32 d,s32 great,s32 failed)
{
    EV_STAGE=stage;EV_SONG=SONG_KEY+slot;EV_CHART=d;game_kind=stage==2&&!failed;
    judged_as[EV_NOTES]=100;judged_as[EV_FAILED]=failed;judged_as[EV_JUDGED]=100-great;judged_as[EV_JUDGED+1]=great;
    judged_as[EV_JUDGED+2]=judged_as[EV_JUDGED+3]=judged_as[EV_JUDGED+4]=0;
    event_stage(0);
}
static void stages(s32 version,s32 level,s32 great){s32 i;for(i=0;i<3;i++){versions[23+i]=version;summary[23+i][1]=level;play(i,23+i,1,great,0);}EV_STAGE=3;}
static void style(s32 version,s32 level){stages(version,level,100);}

/* PARTY MODE in slots 400..: event e's song i is slot 400 + i, its extra ones 450 and 451 */
static void party_play(s32 great,s32 failed)
{
    struct party *p=&event.party;
    judged_as[EV_NOTES]=1000;judged_as[EV_FAILED]=failed;judged_as[EV_JUDGED]=1000-great;judged_as[EV_JUDGED+1]=great;
    judged_as[EV_JUDGED+2]=judged_as[EV_JUDGED+3]=0;judged_as[EV_JUDGED+4]=1;           /* no full combo */
    party_stage(judged_as,0);
}
static s32 party_run(s32 e,s32 story,s32 failed)                                         /* to the screen after the result */
{
    s32 i,at;
    party_start(e,story);at=party_next(PARTY_SELECT);
    if(at==PARTY_BEFORE)at=party_next(at);
    for(i=0;i<PARTY_STAGES;i++){assert(at==PARTY_LIST);at=party_next(at);assert(at==PARTY_PLAY);party_play(100,failed);at=party_next(at);assert(at==PARTY_STAGE);at=party_next(at);}
    assert(at==PARTY_RESULT);return party_next(at);
}
/* STORY in slots 100..: song i of every stage is slot 100 + i, its extra ones 450 (after chapter 2) and 451 */
static s32 story_game(s32 e,s32 first,s32 failed)
{
    struct party *p=&event.party;s32 i,at;
    party_start(e,0);at=party_next(PARTY_SELECT);assert((at==PARTY_BEFORE)==!story_songs(e,1));
    if(at==PARTY_BEFORE)at=party_next(at);
    for(i=0;i<PARTY_STAGES;i++){assert(at==PARTY_LIST);at=party_next(at);p->played[i]=SONG_KEY+100+first+i;party_play(100,failed);at=party_next(at);assert(at==PARTY_STAGE);at=party_next(at);}
    assert(at==PARTY_RESULT);return party_next(at);
}
static void story(void)
{
    static struct party_song songs[STORY_LISTS*STORY_SONGS];struct party *p=&event.party;s32 e,i,n;
    static const u16 of_level[5]={0,0,1,1,2};
    p->story_mode=1;p->song=songs;p->songs=STORY_SONGS;event.party.file[0][1]=1;options[0][5]=options[0][6]=0;
    for(e=0;e<STORY_LISTS;e++)for(i=0;i<STORY_SONGS;i++)songs[e*STORY_SONGS+i]=(struct party_song){i<story_length(e)?SONG_KEY+100+i:NOSLOT,e%4,0};
    for(i=0;i<PARTY_EXTRAS;i++)p->extra[i]=(struct party_song){SONG_KEY+450+i%2,of_level[i/2],0};
    for(n=e=0;e<STORY_STAGES;e++)n+=story_length(e);assert(n==STORY_LIST);
    assert((STORY_MARKS+STORY_LEVELS*STORY_CHAPTERS*STORY_PANELS+7)/8<STORY_BYTES);
    /* a stage opens with the one before it, whose number of cleared songs can come over many games; every level by itself */
    for(e=0;e<5;e++)assert(!story_open(e));
    assert(story_needs(0)==2&&story_game(0,0,1)==PARTY_END&&!story_songs(0,2)&&story_songs(0,1)==3&&!story_open(0));
    assert(story_game(0,1,0)==PARTY_AFTER&&p->won&&party_next(PARTY_AFTER)==PARTY_END&&story_songs(0,2)==3&&story_open(0)==1&&!story_open(1));
    assert(story_game(0,1,1)==PARTY_END&&story_songs(0,2)==3);                               /* a cleared song stays so; no second end */
    party_start(0,1);assert(p->story&&party_next(PARTY_SELECT)==PARTY_BEFORE);party_finish();assert(!p->won&&party_next(PARTY_RESULT)==PARTY_AFTER&&party_next(PARTY_AFTER)==PARTY_END);  /* seen again */
    party_start(0,0);p->stage=1;p->played[0]=SONG_KEY+101;assert(party_chart(101)==0&&party_chart(100+STORY_SONGS)<0&&party_chart(450)<0);       /* the same song again is allowed */
    /* the puzzle: as many panels as songs of its chapter are cleared, of 25 */
    for(n=i=0;i<6;i++)n+=story_length(i);assert(story_new_panels(0,0)==25*3/n&&!story_new_panels(0,1)&&!story_new_panels(1,0));
    story_put(story_puzzle(0,0),2,1);assert(!story_new_panels(0,0));
    /* the ends of chapters 2 and 3 bring one more song, once, and open its chart in the other modes */
    assert(story_closed(450)==7&&story_closed(451)==7&&!story_closed(100));
    for(i=0;story_game(11,i,0)!=PARTY_AFTER;i+=3)assert(i<9);
    assert(p->won&&party_next(PARTY_AFTER)==PARTY_EXTRA&&p->extra[party_extra(11)].key==SONG_KEY+450&&party_next(PARTY_EXTRA)==PARTY_STAGE);
    n=story_songs(11,1);party_play(100,0);assert(party_next(PARTY_STAGE)==PARTY_END&&story_songs(11,1)==n&&story_closed(450)==6&&story_closed(451)==7);
    for(i=0;story_game(4*STORY_STAGES+17,i,0)!=PARTY_AFTER;i+=3)assert(i<12);
    assert(party_next(PARTY_AFTER)==PARTY_EXTRA&&p->extra[party_extra(4*STORY_STAGES+17)].key==SONG_KEY+451&&p->extra[party_extra(89)].chart==2&&story_closed(451)==3);
    /* a list with fewer songs than it asks for asks for those that it has; one without any is no obstacle */
    for(i=1;i<STORY_SONGS;i++)songs[STORY_SONGS+i].key=NOSLOT;assert(story_needs(1)==1);
    songs[STORY_SONGS].key=NOSLOT;assert(!story_needs(1)&&story_open(0)==2);
    /* the remark by the DJ LEVEL of the whole game, AAA first */
    p->notes=900;p->fans[0]=1800;assert(!story_rank());p->fans[0]=1600;assert(!story_rank());p->fans[0]=1599;assert(story_rank()==1);p->fans[0]=0;assert(story_rank()==7);
    /* EASY to LEGACY are off in its songs, and as they were afterwards */
    for(i=0;i<14;i++)options[1][i]=i+1;options_away(STORY_OFF,0);assert(options[1][4]==5&&!options[1][5]&&!options[1][9]&&options[1][10]==11);options_away(STORY_OFF,0);options_away(0,0);for(i=0;i<14;i++)assert(options[1][i]==i+1);
    memset(options,0,sizeof options);event.open=1;assert(!story_closed(451)&&!story_open(3));event.open=0;ev_plays|=PLAYS_ALL;assert(!story_closed(451)&&story_open(3)==17);ev_plays&=~PLAYS_ALL;p->story_mode=0;event.party.file[0][1]=0;
}
/* STEP UP in slots 100..: song i of every month is slot 100 + i */
static s32 stepup_game(s32 level,s32 month,s32 cleared)                                  /* the place after it */
{
    struct party *p=&event.party;s32 i,at,place=stepup_place();
    stepup_start(level,month,place?place:1);at=party_next(PARTY_SELECT);
    for(i=0;i<PARTY_STAGES;i++){assert(at==PARTY_LIST);at=party_next(at);p->played[i]=SONG_KEY+100+i;party_play(100,i>=cleared);at=party_next(at);assert(at==PARTY_STAGE);at=party_next(at);}
    assert(at==PARTY_RESULT&&party_next(at)==PARTY_END);return stepup_place();
}
static void step_up(void)
{
    static struct party_song songs[STEPUP_LISTS*STORY_SONGS];struct party *p=&event.party;s32 i,place,test=ev_test;
    ev_test=0;memset(event.story,0,sizeof event.story);p->story_mode=MODE_STEPUP;p->song=songs;p->songs=STORY_SONGS;event.party.file[0][1]=1;
    for(i=0;i<STEPUP_LISTS*STORY_SONGS;i++)songs[i]=(struct party_song){SONG_KEY+100+i%STORY_SONGS,i%4,0};
    for(i=0;i<PARTY_EXTRAS;i++)p->extra[i].key=NOSLOT;
    assert((STEPUP_END+7)/8<=STORY_BYTES);
    /* the months: four stages each to October, five from November; the goal is still March's */
    for(i=0;i<STEPUP_MONTHS;i++)assert(stepup_month(stepup_first(i))==i&&(!i||stepup_month(stepup_first(i)-1)==i-1));
    assert(!stepup_month(0)&&stepup_first(7)==29&&stepup_first(11)==49&&stepup_month(STEPUP_GOAL)==11);
    /* three cleared songs lead on, over as many games as it takes; every level counts for itself; a lost one costs nothing */
    assert(stepup_game(0,0,2)==1&&stepup_count(0)==2&&stepup.from==1&&stepup_game(1,0,1)==1&&stepup_game(0,0,0)==1&&stepup_count(0)==2);
    assert(stepup_game(0,0,3)==2&&stepup.from==1&&stepup.had==5&&stepup.has==2&&stepup_count(0)==2&&stepup_count(1)==1);
    assert(story_songs(0,2)==3&&!story_songs(1,1)&&!story_songs(12,2)==0&&story_songs(12,1)==3&&story_songs(12,2)==1&&!party_song(100));
    assert(stepup_game(0,0,1)==3&&stepup_game(0,0,3)==4&&!stepup_count(0));
    /* a new month begins without what was over, in every level; songs of an older one count no more, but are cleared there */
    assert(stepup_game(1,0,2)==5&&stepup_month(5)==1&&!stepup_count(1)&&stepup_open(5)==1);
    assert(stepup_game(2,0,3)==5&&!stepup_count(2)&&story_songs(24,2)==3);
    /* leaving the list keeps what was played; the same song may come again */
    stepup_start(3,1,5);p->played[0]=SONG_KEY+100;party_play(100,0);p->stage=1;assert(party_chart(100)==songs[37*STORY_SONGS].chart&&party_chart(120)<0);party_finish();assert(stepup_count(3)==1&&stepup_place()==5&&party_next(PARTY_RESULT)==PARTY_END);
    for(place=5;place<STEPUP_GOAL;place++)assert(stepup_game(4,stepup_month(place),3)==place+1);
    for(i=0;i<9;i++)assert(stepup_game(4,11,3)==STEPUP_GOAL&&stepup.from==STEPUP_GOAL&&stepup_count(4)<=7);
    ev_plays|=PLAYS_ALL;assert(stepup_open(1)==11);ev_plays&=~PLAYS_ALL;assert(!story_closed(100));
    for(i=0;i<14;i++)options[1][i]=i+1;options_away(STEPUP_OFF,0);assert(options[1][5]==6&&options[1][6]==7&&!options[1][7]&&!options[1][9]&&options[1][10]==11);options_away(0,0);for(i=0;i<14;i++)assert(options[1][i]==i+1);
    memset(options,0,sizeof options);memset(event.story,0,sizeof event.story);p->story_mode=0;event.party.file[0][1]=0;ev_test=test;
}
static void party(void)
{
    static struct party_song songs[PARTY_EVENTS*PARTY_SONGS];struct party *p=&event.party;s32 e,i,n;
    ev_party=0;legacy_used=hard=0;memset(options,0,sizeof options);
    for(e=0;e<PARTY_EVENTS;e++)for(i=0;i<PARTY_SONGS;i++){songs[e*PARTY_SONGS+i].key=i<11+e?SONG_KEY+400+i:NOSLOT;songs[e*PARTY_SONGS+i].chart=e<3?3:0;}p->song=songs;p->songs=PARTY_SONGS;
    for(i=0;i<2;i++)p->extra[i]=(struct party_song){SONG_KEY+450+i,0,0};
    assert(!party_open());party_start(0,0);assert(p->story&&party_next(PARTY_SELECT)==PARTY_BEFORE);
    assert(party_chart(400)==3&&party_chart(411)<0&&party_chart(450)<0);
    /* 900 PGREAT, 100 GREAT: 1900 points */
    party_play(100,1);assert(p->fans[0]==1900&&p->notes==1000);party_play(100,0);assert(p->fans[0]==2090);
    hard=1;party_play(100,0);assert(p->fans[0]==2280);hard=0;
    options[0][5]=1;party_play(100,0);assert(p->fans[0]==1900);
    judged_as[EV_JUDGED+4]=0;assert(party_song_fans(judged_as,0)==2470);                    /* FULL COMBO */
    options[0][5]=2;assert(party_song_fans(judged_as,0)==1900);options[0][5]=0;options[0][7]=1;assert(party_song_fans(judged_as,0)==1900);options[0][7]=0;legacy_used=1;assert(party_song_fans(judged_as,0)==1900);legacy_used=0;
    /* failing does not end an event, and brings fans */
    assert(party_run(0,0,1)==PARTY_AFTER&&party_fans()==5700&&party_won(0)&&party_open()==1);
    assert(party_next(PARTY_AFTER)==PARTY_END);
    assert(party_run(0,0,0)==PARTY_END&&party_fans()==5700+3*209&&!p->story);               /* won before: a tenth, without the story */
    assert(party_run(0,1,0)==PARTY_AFTER&&!p->won&&party_next(PARTY_AFTER)==PARTY_END);
    assert(party_run(1,0,0)==PARTY_AFTER&&party_open()==2);
    {   /* won by leaving the list after one song: its song is the player's and ends the event */
        u32 kept=ev_party;s32 at;
        ev_party=(ev_party&~0x3ffffu)|(party_needs(2)-1000);party_start(2,0);at=party_next(PARTY_SELECT);if(at==PARTY_BEFORE)at=party_next(at);
        at=party_next(at);party_play(100,0);at=party_next(at);assert(party_next(at)==PARTY_LIST&&p->stage==1);
        party_finish();assert(p->won&&party_next(PARTY_RESULT)==PARTY_AFTER&&party_next(PARTY_AFTER)==PARTY_EXTRA&&party_next(PARTY_EXTRA)==PARTY_STAGE);
        i=party_fans();party_play(100,0);assert(party_fans()==i+2090&&party_next(PARTY_STAGE)==PARTY_END);ev_party=kept;
    }
    for(n=0;party_run(2,0,0)==PARTY_END;n++)assert(!party_won(2)&&party_open()==2);
    assert(n==2&&party_next(PARTY_AFTER)==PARTY_EXTRA&&party_next(PARTY_EXTRA)==PARTY_STAGE);
    i=party_fans();n=p->notes;party_play(100,0);assert(p->fans[3]==2090&&party_fans()==i+2090&&p->notes==n&&party_next(PARTY_STAGE)==PARTY_END);   /* in full, and the player's */
    assert(!party_chart(450)&&party_chart(451)<0);
    i=party_fans();assert(party_run(2,1,0)==PARTY_AFTER&&party_next(PARTY_AFTER)==PARTY_END&&party_fans()==i+3*209);    /* one more song only once */
    for(e=3;e<5;e++)while(party_run(e,0,0)!=PARTY_AFTER)assert(party_open()==e);
    p->extra[1].key=NOSLOT;while(party_run(5,0,0)!=PARTY_AFTER);
    assert(party_fans()==PARTY_MOST&&party_open()==5&&party_next(PARTY_AFTER)==PARTY_END);  /* its song is not installed */
    for(e=0;e<6;e++)assert(party_won(e)&&party_played(e));
    party_run(5,0,0);assert(party_fans()==PARTY_MOST&&ev_party>>30==0);
    /* its song is in the folders once the last event is won */
    p->extra[1].key=SONG_KEY+451;assert(!event_locked(451)&&!song_new(451));event.party.file[0][1]=1;assert(!event_locked(451)&&!event_locked(450));
    ev_party&=~(1u<<23);assert(event_locked(451)&&!song_new(451)&&party_chart(451)<0);event.open=1;assert(!event_locked(451));event.open=0;
    ev_party|=PARTY_OPENED;assert(!event_locked(451)&&song_new(451)&&party_chart(451)<0);records[451][1][15]=1<<5;assert(!song_new(451));records[451][1][15]=0;assert(song_new(451));event.party.file[0][1]=0;
    /* TEST: a hundredth, and one of everything; RELOCK takes back what was won */
    ev_test=1;assert(party_needs(0)==12&&ev_need(60)==1);ev_test=0;assert(party_needs(0)==1200);
    ev_kept[4]=ev_home=ev_plays=ev_kept[9]=0;event.open=0;skin.home_game=1;assert(event_locked(0)&&event_locked(500)&&!frame_won(3)&&!party_open());
    assert(spelt("SNIPER")==5&&!event_locked(0)&&!event_locked(500)&&frame_won(3)&&party_open()==PARTY_EVENTS-1&&!ev_kept[4]&&!ev_home);       /* everything, and nothing counted as won */
    assert(spelt("RELOCK")==4&&event_locked(0)&&!frame_won(3));
    ev_kept[6]=77;ev_kept[4]=5;assert(spelt("TEST")==3&&ev_test&&spelt("RELOCK")==4&&!ev_party&&!ev_kept[4]&&ev_kept[6]==77);ev_test=0;
}

/* Resort Anthem's: the tours by songs with AA, the same first event, its own home songs and codes */
static void resort(void)
{
    s32 i,k;
    skin.home_game=GAME_RESORT;
    memset(records,0,sizeof records);memset(expert,0,sizeof expert);memset(dan,0,sizeof dan);memset(event.state,0,sizeof event.state);memset(versions,0,sizeof versions);memset(summary,0,sizeof summary);
    side_dp=second_only=hard=0;ev_test=0;event.folder=-1;for(k=0;k<600;k++)for(i=0;i<3;i++)records[k][i][11]=0x90;
    for(i=0;i<EVENT_SONGS;i++){event.song[i]=i>=TOUR_SONGS && i<=EV_LAST?NOSLOT:SONG_KEY+i;versions[i]=18;}
    for(i=0;i<HOME_SONGS;i++)event.home[i]=SONG_KEY+500+i;
    for(i=0;i<50;i++)versions[100+i]=18;
    home_check();assert(!ev_kept[4]&&!ev_home&&event_locked(0)&&event_locked(12)&&!event_locked(13)&&!event_locked(19)&&event_locked(500));
    done(100,0,3,1);home_check();assert(event_locked(0));done(101,2,6,0);home_check();assert(!event_locked(0)&&event_locked(1));
    done(102,2,3,2);done(103,1,1,0);home_check();assert(event_locked(1));                    /* an A, and AA that failed */
    for(i=0;i<8;i++)done(300+i,1,3,1);home_check();assert(!event_locked(4)&&event_locked(5));              /* ten, of any style */
    for(i=0;i<16;i++)done(320+i,1,3,1);home_check();assert(!event_locked(12)&&event_locked(EV_FIRST));
    for(i=0;i<30;i++)done(110+i,0,3,5);home_check();                                        /* of its own */
    assert(ev_home==1u<<RESORT_OWN);
    dan[COURSE_GRADE+1]=1;done(102,2,6,2);home_check();assert(WON(RESORT_CLASS)&&!WON(RESORT_COMBO)&&!WON(RESORT_CHARTS));
    for(i=0;i<3;i++)for(k=0;k<3;k++){done(120+i,k,3,4);if(i==2&&k==1){home_check();assert(!WON(RESORT_CHARTS));}}
    done(103,1,7,2);home_check();assert(WON(RESORT_COMBO)&&WON(RESORT_CHARTS));
    for(i=0;i<5;i++){home_check();assert(!WON(RESORT_FAST));((short *)(summary[110+i]+SUM_BPM))[0]=170;}
    home_check();assert(WON(RESORT_FAST)&&!WON(RESORT_HARD));
    for(i=0;i<3;i++){((short *)(summary[110+i]+SUM_BPM))[1]=87;done(110+i,0,i<2?5:4,4);}home_check();assert(!WON(RESORT_HARD));
    done(112,0,5,4);home_check();assert(WON(RESORT_HARD)&&!WON(RESORT_COURSE));
    memset(expert,0,sizeof expert);for(i=0;i<96;i++)expert[COURSE_LAMPS+i*COURSE_KEPT]=i%2?9:1;home_check();assert(!WON(RESORT_COURSE));     /* not played, failed */
    expert[COURSE_LAMPS+95*COURSE_KEPT]=3;home_check();assert(WON(RESORT_COURSE));
    /* a song played: five clears with MIRROR, one at 80 to 84 % */
    EV_SONG=SONG_KEY+300;EV_CHART=1;summary[300][SUM_LEVELS+1]=7;memset(judged_as,0,sizeof judged_as);gauge=86;
    options[0][1]=2;play_fresh=1;home_play(0);assert(!PLAYS_TURNED(ev_plays));options[0][1]=0;options[0][2]=1;
    for(i=0;i<5;i++){home_check();assert(!WON(RESORT_MIRROR));play_fresh=1;home_play(0);home_play(0);}home_check();assert(WON(RESORT_MIRROR)&&!WON(RESORT_BARELY));options[0][2]=0;
    gauge=84;play_fresh=1;home_play(1);assert(!WON(RESORT_BARELY));options[0][5]=1;play_fresh=1;home_play(0);assert(!WON(RESORT_BARELY));options[0][5]=0;
    hard=1;play_fresh=1;home_play(0);assert(!WON(RESORT_BARELY));hard=0;summary[300][SUM_LEVELS+1]=6;play_fresh=1;home_play(0);assert(!WON(RESORT_BARELY));
    summary[300][SUM_LEVELS+1]=7;judged_as[EV_FAILED]=1;play_fresh=1;home_play(0);assert(!WON(RESORT_BARELY));judged_as[EV_FAILED]=0;gauge=80;play_fresh=1;home_play(0);assert(WON(RESORT_BARELY));gauge=0;
    play(0,300,0,60,1);play(1,300,0,60,0);play(2,300,0,60,0);assert(!WON(RESORT_STANDARD));     /* the first one failed */
    stages(3,2,60);assert(WON(RESORT_STANDARD)&&!WON(RESORT_EXTRA));play(3,101,0,60,1);assert(WON(RESORT_EXTRA)&&(ev_home&HOME_ALL)==HOME_ALL);
    versions[23]=versions[24]=versions[25]=11;options[0][5]=2;stages(11,9,10);assert(event.folder!=EV_OPENING);
    options[0][5]=1;stages(11,9,10);assert(event.folder==EV_OPENING);options[0][5]=0;              /* EASY counts, ASSIST EASY does not; and no folder of a style here */
    EV_STAGE=3;assert(event_lists(EV_FIRST,1)&&!event_lists(EV_FIRST,2));
    /* not in a folder of its own: among all songs, as far as it is open, where the cursor waits */
    assert(EV_KIND==1&&begins_with==1&&event_waits()==EV_FIRST&&!event_locked(EV_FIRST)&&event_locked(EV_BONUS)&&event_opened(EV_FIRST,31)==3&&event_opened(100,31)==31);
    EV_STAGE=2;assert(event_waits()<0&&event_locked(EV_FIRST));EV_STAGE=3;
    /* its second song: only after AAA with HARD on ANOTHER, with the notes as they are written; then with HARD alone, and the options as they were after it */
    play(3,EV_FIRST,1,0,0);assert(event.next<0&&EV_KIND==0&&!event_locked(EV_FIRST));
    stages(11,11,10);assert(event_lists(EV_FIRST,2));play(3,EV_FIRST,2,0,0);assert(event.next<0);
    hard=1;stages(11,11,10);play(3,EV_FIRST,2,30,0);assert(event.next<0);stages(11,11,10);options[0][2]=1;play(3,EV_FIRST,2,0,0);assert(event.next<0);options[0][2]=0;
    for(i=0;i<14;i++)options[1][i]=i+1;options[0][0]=7;options[0][4]=3;options[0][5]=0;options[0][6]=0;
    stages(11,11,10);play(3,EV_FIRST,2,0,0);assert(event.next==EV_BONUS&&EV_KIND==10&&EV_CHART==2&&options[0][6]==1&&options[0][0]==7&&options[0][4]==3&&options[1][6]==1&&!options[1][1]&&!options[1][5]&&options[1][3]==4);
    play(4,EV_BONUS,2,60,0);assert(!event_locked(EV_BONUS)&&!options[0][6]);for(i=0;i<14;i++)assert(options[1][i]==i+1);memset(options,0,sizeof options);hard=0;
    assert(spelt("RELOCK")==4&&event_locked(0)&&event_locked(500)&&!spelt("SIRIUS")&&!spelt("ROTATION")&&!spelt("SNIPER"));
    assert(spelt("TRAVEL")==2&&!event_locked(0)&&!event_locked(EV_PREVIEW)&&event_locked(500)&&spelt("RESORT")==1&&!event_locked(500)&&spelt("RELOCK")==4&&spelt("ANTHEM")==5&&!event_locked(3));
    spelt("RELOCK");skin.home_game=GAME_SIRIUS;
}
/* Lincle's: SHADE and DIAVOLO by the arcade's own numbers, then LINCLE KINGDOM. Songs: 0..8 the bosses, 100.. the others */
static struct kingdom_song alike[600];static struct kingdom kingdom;
static void rolls(s32 v){s32 i;for(i=0;i<8;i++)luck[i]=v;lucky=0;}
static void lplay(s32 stage,s32 slot,s32 d,s32 great,s32 failed){if(kd.on)kingdom_stage_begins(stage,slot<BOSSES?slot:-1);if(stage==2){game_kind=1;EV_EXTRA=1;}play(stage,slot,d,great,failed);}
static void credit(s32 place,s32 a,s32 b,s32 c,s32 extra)
{
    kingdom_begin(place);lplay(0,a,2,0,0);lplay(1,b,2,0,0);lplay(2,c,2,0,0);if(extra>=0)lplay(3,extra,2,0,0);kingdom_finish();
}
static void lincle(void)
{
    struct kingdom_kept *kept;s32 i,k,n;
    static const u32 level[]={1,0,2,500,11,5000,12,6000,22,17000,32,40000,46,135000,52,200000,53,220000,82,800000,83,900000,99,2500000};
    skin.home_game=GAME_LINCLE;ev_test=0;memset(event.state,0,sizeof event.state);memset(options,0,sizeof options);side_dp=second_only=hard=legacy_used=0;gauge=0;event.kingdom=0;
    for(i=0;i<EVENT_SONGS;i++)event.song[i]=i==14||i==15||i==EV_PREVIEW?NOSLOT:SONG_KEY+i;for(i=0;i<HOME_SONGS;i++)event.home[i]=NOSLOT;
    for(k=100;k<200;k++)for(i=0;i<3;i++)summary[k][i]=11;
    /* SHADE: three stages of AA; DIAVOLO: AAA on ANOTHER with EX-HARD and the notes as written */
    lplay(0,100,2,0,0);lplay(1,101,2,0,0);lplay(2,102,2,0,0);EV_STAGE=3;assert(event.folder==EV_OPENING&&EV_KIND==1&&event_waits()==EV_FIRST);
    #define SHADE(d,great) (event.folder=EV_OPENING,EV_STAGE=3,lplay(3,EV_FIRST,d,great,0),event.next)
    hard=3;assert(SHADE(2,0)==EV_BONUS&&SHADE(1,0)<0&&SHADE(2,30)<0);hard=1;assert(SHADE(2,0)<0);hard=3;options[0][1]=1;assert(SHADE(2,0)<0);options[0][1]=0;
    SHADE(2,0);lplay(4,EV_BONUS,2,0,0);assert(!event_locked(EV_BONUS));lplay(0,100,2,0,0);lplay(1,101,2,0,0);lplay(2,102,2,0,0);assert(event.folder==EV_OPENING);       /* again and again */
    /* the arcade's condition for the EXTRA STAGE itself */
    for(i=0;i<3;i++)summary[110][i]=4;lplay(2,110,0,60,0);assert(EV_KIND==1&&EV_EXTRA);judged_as[EV_JUDGED]--;judged_as[EV_JUDGED+4]=1;EV_STAGE=2;game_kind=EV_EXTRA=1;event_stage(0);assert(!EV_KIND&&!EV_EXTRA);
    /* levels, places */
    event.kingdom=&kingdom;kingdom.of=alike;memset(kingdom.state,0,sizeof kingdom.state);kept=kd_kept;assert(sizeof *kept<=10*COURSE_CELL);
    for(i=0;i<(s32)(sizeof level/8);i++){assert(kingdom_from(level[2*i])==level[2*i+1]&&kingdom_level_of(level[2*i+1])==(s32)level[2*i]);assert(!level[2*i+1]||kingdom_level_of(level[2*i+1]-1)==(s32)level[2*i]-1);}
    assert(kingdom_place_open(2)&&!kingdom_place_open(3)&&!kingdom_place_open(6)&&!kingdom_map()&&kingdom_boss_of(0)<0);kept->experience=2500;assert(kingdom_place_open(3)&&!kingdom_place_open(4));
    for(i=0;i<BOSSES;i++)assert(event_locked(i)&&kingdom_closed(i)==7);assert(!kingdom_closed(9)&&!kingdom_closed(100));
    /* pieces: the four songs of one version in the first boss's place; the same again gives nothing, another version the next */
    for(k=100;k<500;k++)alike[k]=(struct kingdom_song){(k-100)/10,(k-100)/10+1,(k-100)/10+1,(k-100)/10,'a'+(k-100)/10,'a'+(k-100)/10};
    rolls(99);credit(3,100,101,102,103);assert(kingdom_pieces(0)==1&&kd.piece==0);credit(3,100,101,102,103);assert(kingdom_pieces(0)==1&&kd.piece<0);
    credit(3,110,100,102,103);assert(kingdom_pieces(0)==1);credit(3,120,121,122,-1);assert(kingdom_pieces(0)==1);        /* without the EXTRA STAGE there is none */
    for(i=1;i<4;i++)credit(3,100+10*i,101+10*i,100+10*i,100+10*i);assert(!kingdom_place_open(6));credit(3,140,140,140,140);assert(kingdom_pieces(0)==5&&kingdom_place_open(6)&&kingdom_charts(0)==1);
    for(i=5;i<15;i++)credit(3,100+10*i,101+10*i,100+10*i,100+10*i);assert(kingdom_charts(0)==7&&!kingdom_charts(3));
    kd.place=5;
    for(i=0;i<4;i++){kd.song[i].key=SONG_KEY+100+i;kd.song[i].met=1;kd.song[i].notes=1200+i*30;}
    assert(kingdom_common(BOSS_NOTES)==12&&kingdom_common(BOSS_LENGTH)==0&&kingdom_common(BOSS_GENRE)==0&&kingdom_common(BOSS_LETTERS)==0);kd.song[3].notes=1300;assert(kingdom_common(BOSS_NOTES)<0);
    for(i=0;i<4;i++){alike[100+i].length=32+i;alike[100+i].first="abcd"[i];alike[100+i].last="bcda"[i];}
    assert(kingdom_common(BOSS_LENGTH)==32&&kingdom_common(BOSS_LETTERS)==0);alike[103].last='b';assert(kingdom_common(BOSS_LETTERS)<0);alike[100].genre=0;for(i=1;i<4;i++)alike[100+i].genre=0;assert(kingdom_common(BOSS_GENRE)<0);
    /* enemies, by chance; experience, DERA; a lost one brings nothing */
    memset(kingdom.state,0,sizeof kingdom.state);ev_kept[4]=0;rolls(49);assert(kingdom_meet(0)==0);rolls(50);assert(kingdom_meet(0)==1);rolls(99);assert(kingdom_meet(6)==21&&kingdom_meet(3)==11);
    rolls(99);kingdom_begin(0);lplay(0,100,2,0,0);lplay(1,101,2,0,0);lplay(2,102,2,0,1);kingdom_finish();
    assert(kept->experience==400&&kept->dera==480&&kept->combo==2&&kd.song[2].enemy==2&&!kept->jewels&&kingdom_level()==1);         /* level 2 opens a song */
    kept->experience=499;kingdom_begin(0);rolls(0);lplay(0,100,2,0,0);kingdom_finish();assert(kept->jewels==1&&kingdom_level()==2&&!event_locked(16)&&event_locked(9));
    kept->experience=1500;kingdom_begin(0);lplay(0,100,2,0,0);kingdom_finish();assert(!event_locked(9)&&event_locked(17));
    kept->combo=50;assert(kingdom_luck()==15);rolls(14);assert(kingdom_jewel(0)==0);rolls(16);assert(kingdom_jewel(0)<0);kept->combo=99;rolls(21);assert(kingdom_jewel(0)<0);rolls(19);assert(kingdom_jewel(0)==0);
    kept->treasure[TREASURE_DERA]=2;assert(kingdom_times(80,TREASURE_DERA)==120&&kingdom_times(80,TREASURE_EXPERIENCE)==80);kept->treasure[0]=0;
    /* the twelfth jewel: all are given back with the combo, for a bonus by the level */
    kept->experience=1000;kept->dera=0;kept->jewels=0xffe;kept->combo=7;rolls(0);kingdom_begin(0);lplay(0,100,2,0,0);kingdom_finish();
    assert(kingdom_complete&&!kept->jewels&&!kept->combo&&kept->experience==1000+80+900&&kept->dera==80+2700);
    kept->experience=KINGDOM_EXPERIENCE-5;kept->dera=KINGDOM_DERA;kingdom_begin(0);lplay(0,100,2,0,0);kingdom_finish();assert(kept->experience==KINGDOM_EXPERIENCE&&kept->dera==KINGDOM_DERA&&kingdom_level()==99);
    /* the bosses: EX-HARD, clear, A / AA / AAA; what is lost with BOSS_FIRST, BOSS_SECOND, BOSS_LAST */
    memset(kingdom.state,0,sizeof kingdom.state);ev_kept[4]=0;kingdom_begin(6);
    lplay(0,100,2,0,0);lplay(1,100,2,0,0);lplay(2,100,2,0,0);assert(EV_KIND==1&&event.folder<0);
    hard=1;lplay(3,0,2,0,0);assert(!kingdom_feather(0,2));hard=3;lplay(3,0,2,30,0);assert(!kingdom_feather(0,2));lplay(3,0,2,0,1);assert(!kingdom_feather(0,2));lplay(3,0,2,0,0);assert(kingdom_feather(0,2)&&!event_locked(0)&&kingdom_closed(0)==3&&event.next<0&&!kingdom_charts(3));
    assert(kingdom_judge(0,1,1,1,1,3)&&!kingdom_judge(0,1,1,1,2,3)&&kingdom_judge(0,0,1,1,2,3)&&!kingdom_judge(0,0,1,1,3,3)&&!kingdom_judge(0,0,1,0,0,3));
    lplay(3,1,2,0,0);lplay(3,2,2,0,0);assert(kingdom_charts(3)==4&&!kingdom_map());lplay(3,0,2,0,1);assert(kingdom_feather(0,2));                /* beaten once is beaten */
    lplay(3,3,2,0,1);assert(!kingdom_feather(0,2)&&!kingdom_feather(2,2)&&!kingdom_charts(3)&&!kingdom_closed(1)==0&&kingdom_closed(0)==3);      /* its feathers are gone, not its chart */
    for(i=0;i<4;i++)lplay(3,i,2,0,0);assert(kingdom_map()==1&&kingdom_boss_of(0)==0&&kingdom_boss_of(3)==4&&!kingdom_place_open(3));
    hard=0;lplay(3,0,1,40,0);assert(kingdom_feather(0,1));lplay(3,4,2,0,0);assert(!kingdom_feather(4,2));hard=3;               /* on the second map the first bosses ask for no gauge */
    for(i=4;i<7;i++)lplay(3,i,2,0,0);assert(kingdom_charts(7)==4);lplay(3,7,2,0,1);assert(event.next<0&&!kingdom_charts(7));
    for(i=4;i<8;i++)lplay(3,i,2,0,0);assert(event.next==BOSS_LAST&&EV_KIND==10&&EV_GOES_ON&&event_song()!=0x61);
    lplay(4,8,2,0,1);assert(!kingdom_feather(7,2)&&!kingdom_feather(4,2)&&kingdom_feather(3,2)&&event_locked(8));
    for(i=4;i<8;i++)lplay(3,i,2,0,0);lplay(4,8,2,0,0);assert(kingdom_feather(8,2)&&kingdom_charts(8)==4&&!event_locked(8));lplay(3,7,2,0,0);assert(event.next<0);
    kept->treasure[TREASURE_RANK]=1;assert(kingdom_judge(0,2,1,1,1,3)&&!kingdom_judge(4,2,1,1,1,3));kept->treasure[TREASURE_RANK]=4;assert(kingdom_judge(4,2,1,1,2,3)&&kingdom_judge(8,2,1,1,1,3)&&!kingdom_judge(8,2,1,1,2,3));kept->treasure[TREASURE_RANK]=5;assert(kingdom_judge(8,2,1,1,7,3));
    n=kd.on;assert(n);kingdom_finish();assert(!kd.on&&!kingdom_bosses());
    kept->dera=777;kept->treasure[1]=2;ev_kept[4]=0;assert(spelt("RELOCK")==4&&kept->dera==777&&kept->treasure[1]==2&&!kept->experience&&!kept->feathers&&!kingdom_map()&&!stepup_place()&&!outfit_song&&event_locked(16)&&kingdom_closed(4)==7&&!spelt("SIRIUS")&&!spelt("RESORT"));
    assert(spelt("LINCLE")==1&&stepup_place()==STEPUP_GOAL&&outfit_song&&event_locked(16));assert(spelt("KINGDOM")==2&&!event_locked(16)&&!event_locked(8)&&!kingdom_closed(4)&&kingdom_map()==1);
    spelt("RELOCK");assert(!stepup_place()&&event_locked(8)&&spelt("QPRO")==5&&!event_locked(8)&&!kingdom_closed(4));spelt("RELOCK");
    event.open=1;assert(!kingdom_closed(5));event.open=0;event.kingdom=0;assert(!kingdom_closed(5));skin.home_game=GAME_SIRIUS;
}
/* the narrators and frames that are to be won; songs 520, 521 are the narrators', the events' in their places */
static void prizes(void)
{
    static struct kingdom kingdom;
    s32 i;
    memset(records,0,sizeof records);memset(event.state,0,sizeof event.state);memset(kingdom.state,0,sizeof kingdom.state);event.kingdom=0;
    for(i=0;i<EVENT_SONGS;i++)event.song[i]=SONG_KEY+i;
    skin.home_game=GAME_SIRIUS;assert(prize_open(0)&&!prize(0)&&!prize(2));
    event.narrator[0]=SONG_KEY+520;event.narrator[1]=NOSLOT;skin.home_game=GAME_RESORT;
    assert(narrator_won(0)&&!narrator_won(1)&&narrator_won(2)&&!narrator_won(3)&&prize(1)==0);          /* a song that is not there locks nothing */
    event.narrator[1]=SONG_KEY+521;assert(!narrator_won(2));
    done(520,3,6,0);done(520,0,5,0);assert(!narrator_won(1));done(520,4,6,0);assert(narrator_won(1)&&prize(0)==2&&!narrator_won(3));       /* BEGINNER, no FULL COMBO */
    done(521,2,7,0);assert(narrator_won(2)&&narrator_won(3));
    assert(frame_won(0)&&!frame_won(1)&&!frame_won(2)&&!frame_won(3)&&frame_won(4)&&frame_won(5));
    done(4,1,2,0);assert(!frame_won(1));done(4,1,3,0);assert(frame_won(1)&&!frame_won(2));done(12,0,4,0);assert(frame_won(2)&&!frame_won(3));
    done(EV_PREVIEW,2,4,0);assert(!frame_won(3));done(EV_BONUS,2,4,0);assert(frame_won(3));
    records[4][1][15]=0;event.open=1;assert(frame_won(1));event.open=0;assert(!frame_won(1));
    for(i=0;i<5;i++)event.song[i]=NOSLOT;assert(frame_won(1)&&prize(NARRATOR_SONGS)==0);
    skin.home_game=GAME_LINCLE;assert(frame_won(1)&&frame_won(2));                          /* without the kingdom */
    event.kingdom=&kingdom;for(i=0;i<5;i++)event.song[i]=SONG_KEY+i;
    assert(!frame_won(1)&&!frame_won(2)&&frame_won(3));kd_kept->feathers=FEATHER(BOSS_FIRST,1);assert(frame_won(1)&&!frame_won(2));
    kd_kept->beaten=FEATHER(BOSS_SECOND,0);assert(frame_won(2)&&prize(NARRATOR_SONGS+1)==2&&prize(NARRATOR_SONGS+2)==0);
    event.kingdom=0;ev_plays=0;gallery_gauge(100);gallery_gauge(81);gallery_gauge(80);gallery_gauge(2);assert(ev_plays==(1u|2|4|32)<<GAUGES_SEEN);
    skin.home_game=GAME_SIRIUS;
}
int main(void)
{
 options[1][5]=2;options[1][6]=3;assert(event_easy_kept(1)==2&&event_hard_kept(1)==3);options[1][5]=options[1][6]=0;
    s32 i,d,f;
    assert(mmap((void *)0x2ad000,0x1000,3,MAP_PRIVATE|MAP_ANONYMOUS|MAP_FIXED,-1,0)==(void *)0x2ad000);
    assert(mmap((void *)0x794000,0x1000,3,MAP_PRIVATE|MAP_ANONYMOUS|MAP_FIXED,-1,0)==(void *)0x794000);
    assert(mmap((void *)0x239000,0x3000,3,MAP_PRIVATE|MAP_ANONYMOUS|MAP_FIXED,-1,0)==(void *)0x239000);
    assert(mmap((void *)0x281000,0x1000,3,MAP_PRIVATE|MAP_ANONYMOUS|MAP_FIXED,-1,0)==(void *)0x281000);
    assert(!event_locked(0)&&!event_on()&&event_message()==0&&event_song()==0x61);         /* EMPRESS's */
    skin.home_game=GAME_SIRIUS;sdb.event=&event;sdb.n_new=600;event.version=versions;event.rotation=1;event.folder=event.next=-1;
    sdb.courses=&courses;courses.ready=1;courses.results[0]=dan;courses.results[1]=expert;
    for(i=0;i<EVENT_SONGS;i++){event.song[i]=SONG_KEY+i;versions[i]=17;for(d=0;d<3;d++)summary[i][d]=8+d;}
    event.song[EV_PREVIEW]=event.preview=NOSLOT;
    for(i=0;i<600;i++)for(d=0;d<3;d++)records[i][d][11]=0x90;
    for(i=0;i<EV_PREVIEW;i++)assert(event_locked(i));
    assert(!event_locked(23));event.open=1;assert(!event_locked(0));event.open=0;

    style(3,9);assert(EV_KIND==1&&event.folder<0);                                          /* no AA */
    begins_with=-1;stages(3,9,10);assert(EV_KIND==1&&event.folder==EV_OPENING);             /* the first event's: 10 levels give all its charts, among all songs */
    EV_STAGE=3;assert(event_on()&&event_waits()==EV_FIRST&&!event_locked(EV_FIRST)&&event_opened(EV_FIRST,7)==7&&event_opened(100,7)==7&&!event_lists(0,1)&&begins_with==-1);standard=0;assert(!event_on());standard=1;
    for(i=0;i<2;i++){                                                                       /* 9 and 10 levels */
        stages(3,8,10);summary[23][1]=1;summary[24][1]=i;play(0,23,1,10,0);play(1,24,1,10,0);play(2,25,1,10,0);assert((event.folder==EV_OPENING)==i);
    }
    options[0][1]=options[0][2]=1;stages(3,9,10);assert(event.folder==EV_OPENING);options[0][1]=options[0][2]=0;            /* RANDOM and MIRROR are fair, EASY, ASSIST, AUTO SCRATCH and 5KEYS are not */
    options[0][5]=1;stages(3,9,10);assert(event.folder<0);options[0][5]=2;stages(3,9,10);assert(event.folder<0);options[0][5]=0;
    options[0][7]=1;stages(3,9,10);assert(event.folder<0);options[0][7]=0;options[0][8]=1;stages(3,9,10);assert(event.folder<0);options[0][8]=0;
    legacy_used=1;stages(3,9,10);assert(event.folder<0);legacy_used=0;stages(3,9,10);
    stages(3,4,10);play(0,23,1,10,0);play(1,24,1,10,0);judged_as[EV_JUDGED]--;judged_as[EV_JUDGED+4]=1;EV_STAGE=game_kind=2;event_stage(0);assert(event.folder==EV_OPENING);      /* whatever the third one was */
    style(3,4);assert(EV_KIND==1);judged_as[0]=0;                                              /* every note GREAT or better is enough */
    play(2,25,1,100,0);judged_as[0]=0;EV_STAGE=2;judged_as[EV_JUDGED]=0;judged_as[EV_JUDGED+1]=99;judged_as[EV_JUDGED+4]=1;event_stage(0);assert(EV_KIND==1&&event.folder<0);
    play(2,25,1,100,1);assert(EV_KIND==0&&event.folder<0);

    /* a style's folder: 21 levels together, whatever the DJ LEVEL */
    for(f=0;f<5;f++){stages(11+f,7,60);assert(event.folder==f&&EV_KIND==3&&event_lists(f*4,2)&&event_lists(f*4+2,0)&&!event_lists(f*4+3,2)&&!event_lists((f*4+4)%20,2));}
    stages(11,6,10);assert(event.folder==EV_OPENING&&EV_KIND==1);side_dp=1;for(i=0;i<3;i++)summary[23+i][6]=6;stages(11,6,10);assert(event.folder==EV_RED);side_dp=0;    /* DP: one more each */
    style(11,9);assert(event.folder==EV_RED);stages(11,9,10);versions[24]=12;play(0,23,1,10,0);play(1,24,1,10,0);play(2,25,1,10,0);assert(event.folder!=EV_RED);
    stages(11,9,10);play(0,23,1,100,1);versions[24]=11;play(1,24,1,10,0);play(2,25,1,10,0);assert(event.folder<0);          /* one that failed */
    options[0][1]=1;stages(11,9,10);assert(event.folder==EV_RED);options[0][1]=0;for(i=1;i<3;i++){options[0][5]=i;stages(11,9,10);assert(event.folder<0);}options[0][5]=0;       /* RANDOM is fair here, EASY and ASSIST are not */

    /* keys: a clear is enough */
#define folder(v) stages(v,9,10)
    folder(11);play(3,0,2,100,1);assert(!event_has(0,2)&&EV_KIND==0&&event.folder<0);
    folder(11);play(3,0,2,100,0);assert(event_has(0,2)&&!event_has(0,1)&&!event_locked(0)&&event_locked(1));
    for(i=1;i<3;i++){options[0][5]=i;event.folder=EV_RED;play(3,1,2,60,0);assert(!event_has(1,2));}options[0][5]=0;
    legacy_used=1;event.folder=EV_RED;play(3,1,2,60,0);assert(!event_has(1,2));legacy_used=0;
    folder(11);play(3,1,0,100,0);folder(11);play(3,2,1,100,0);assert(event_has(1,0)&&event_has(2,1));
    folder(11);EV_STAGE=3;assert(!event_lists(3,2));                                        /* the last one without an A */
    play(3,2,1,60,0);folder(11);EV_STAGE=3;assert(event_lists(3,0)&&event_lists(3,2)&&!event_lists(7,2));
    play(3,3,0,100,0);assert(event_has(3,0)&&EV_KIND==0&&!event_locked(3));

    ev_kept[4]|=1u<<7|1u<<11|1u<<15|7u<<16;folder(15);EV_STAGE=3;assert(!event_lists(19,2));
    play(3,16,2,10,0);assert(EV_KIND==0);folder(15);
    play(3,19,2,100,0);assert(EV_KIND==10&&EV_GOES_ON==1&&event.next==EV_LAST&&event.folder==EV_MORE);
    assert(!event_locked(19)&&event_locked(EV_LAST)&&event_song()==(s8)(EV_LAST+104)&&event_message()==10);
    play(4,EV_LAST,2,60,1);assert(event_locked(EV_LAST)&&event.folder<0);
    folder(11);play(3,0,2,10,0);assert(EV_KIND==0);folder(11);play(3,3,1,100,0);assert(event.next==EV_LAST);
    play(4,EV_LAST,2,60,0);assert(!event_locked(EV_LAST));
    ev_test=1;ev_kept[4]=ev_ranks=0;style(12,1);assert(event.folder==EV_HAPPY);play(3,5,0,100,0);style(12,1);EV_STAGE=3;assert(event_lists(7,1));
    play(3,7,0,100,0);assert(event.next==EV_LAST);ev_test=0;

    versions[23]=3;stages(3,11,10);assert(event.folder==EV_OPENING);
    EV_STAGE=3;assert(event_chart(0,7,2)<0);
    options[0][5]=2;play(3,EV_FIRST,1,60,0);assert(event_locked(EV_FIRST));options[0][5]=0;
    stages(3,9,10);options[0][7]=1;play(3,EV_FIRST,1,60,0);assert(event_locked(EV_FIRST));options[0][7]=0;        /* nor with AUTO SCRATCH */  /* not with ASSIST EASY, 5KEYS or a legacy chart */
    stages(3,9,10);options[0][8]=1;play(3,EV_FIRST,1,60,0);assert(event_locked(EV_FIRST));options[0][8]=0;
    stages(3,11,10);play(3,EV_FIRST,2,60,0);assert(!event_locked(EV_FIRST)&&EV_KIND==0);    /* won, but no AA */
    stages(3,9,10);assert(event.folder==EV_OPENING);                                        /* it comes back for the song after it */
    play(3,EV_FIRST,1,10,0);assert(event.next==EV_BONUS&&EV_KIND==10&&EV_CHART==1);         /* AA on the chart it had: the next one on the same */
    options[0][5]=2;play(4,EV_BONUS,2,0,0);assert(event_locked(EV_BONUS));options[0][5]=0;stages(3,11,10);play(3,EV_FIRST,2,0,0);      /* not with ASSIST EASY either */
    play(4,EV_BONUS,2,0,1);assert(event_locked(EV_BONUS));stages(3,11,10);assert(event.folder==EV_OPENING);                         /* and again after a fail */
    play(3,EV_FIRST,2,0,0);play(4,EV_BONUS,2,0,0);assert(!event_locked(EV_BONUS));
    stages(3,11,10);assert(EV_KIND==1&&event.folder<0);                                     /* everything as in EMPRESS again */
    /* the next version's songs: AA on the open one as the EXTRA STAGE of a game with AA all through, with the home version songs won */
    event.song[EV_PREVIEW]=SONG_KEY+60;event.preview=SONG_KEY+61;for(i=0;i<HOME_SONGS;i++)event.home[i]=NOSLOT;ev_kept[4]=~(1u<<EV_PREVIEW);hard=0;
    stages(3,2,10);assert(event.folder<0&&EV_KIND==1&&event_locked(60));
    play(3,61,1,60,0);assert(event.next<0&&event_locked(60));                               /* no AA on it */
    stages(3,2,10);play(3,30,1,10,0);assert(event.next<0);                                  /* another song */
    stages(3,2,60);play(3,61,1,10,0);assert(event.next<0);                                  /* a stage without AA */
    event.home[HOME_DROP]=SONG_KEY+500;ev_home=0;stages(3,2,10);play(3,61,1,10,0);assert(event.next<0);event.home[HOME_DROP]=NOSLOT;      /* a home version song is left */
    stages(3,2,10);play(3,61,0,10,0);assert(event.next==EV_PREVIEW&&EV_KIND==10&&!event_locked(60)&&event_song()==(s8)(60+104));   /* reached is won */
    stages(3,2,10);play(3,61,0,10,0);assert(event.next<0);
    frames();
    home();
    rewards();items();
    party();
    story();
    step_up();
    resort();lincle();
    prizes();
    return 0;
}
