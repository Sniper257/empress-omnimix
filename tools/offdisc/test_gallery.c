/* Host test of gallery.c: what wins a picture, what is drawn for a callback, which picture is opened. */
#include <assert.h>
#include <string.h>
typedef unsigned u32;typedef int s32;typedef unsigned char u8;typedef unsigned short u16;typedef signed char s8;
#include "songdb.h"
#define LOOP_PAD()
#define I32(p) (*(s32 *)(p))
#define GALLERY_TEST
enum { EV_FIRST = 21, EV_BONUS, PLACE_BOSSES = 6, GAUGES_SEEN = 8, BOSS_SECOND = 7 };
static struct { u32 experience, feathers, beaten; u8 enemy[8]; } kept;
static s32 kingdom, level, second_map, guardian;
#define kd_kept (&kept)
#define kingdom_there() kingdom
#define kingdom_map() second_map
#define kingdom_beaten(boss) ((boss) == BOSS_SECOND && guardian)
#define kingdom_place_open(at) ((at) <= level)
#define ev_plays ev_kept[5]
#define PLAYS_STANDARD (1u << 3)
#define PLAYS_ALL (1u << 4)
static u32 ev_kept[10];
#define ev_home ev_kept[7]
#define ev_ranks ev_kept[8]
#define party_won(event) (ev_kept[9] >> (18 + (event)) & 1)
static u8 won[64],screen[64],view[64],grades[COURSE_GRADE+2];
#define GALLERY_SCREEN screen
#define GALLERY_VIEW view
static s32 drawn[4][3],draws,asked;
static u32 entries[GALLERY_FIRST*4+4];
static struct {u32 home_game;} skin={GAME_SIRIUS};static s32 experts,stories;enum{STORY_LEVELS=5,STORY_CHAPTERS=3,STORY_STAGES=18};static s32 story_complete(s32 e){assert(e%6==5);return stories>>(e/6)&1;}static s32 event_experts(void){return experts;}
static sdb_t sdb;static struct event event;static struct courses courses;
#undef SKIN_ENTRIES
#define SKIN_ENTRIES 0
#define skin_word(at) (entries+(at)/4)
static s32 gallery_native(s32 *node){drawn[draws][0]=node[0];drawn[draws][1]=node[2];drawn[draws++][2]=node[3];node[8]=0;return 0;}
#define gallery_won(state,place) ((void)(state),won[place])
#define gallery_unseen(state,place) ((void)(state),(void)(place),1)
#define gallery_ask(container) (asked=(container))
void gallery_place_hook(void){}
#include "gallery.c"
static void place(s32 id,s32 x,s32 y){s32 node[GALLERY_NODE]={id,0,x,y};draws=0;gallery_place(node);}
static s32 opened(s32 at){I32(screen+4)=at;gallery_load(0x55);assert(!gallery_ours()||I32(view+0xc)==asked<<16);return asked;}
static s32 count(void){s32 n=0,i;for(i=0;i<GALLERY_PLACES;i++)n+=gallery_open(0,i)!=0;return n;}
int main(void)
{
    u32 *entry=skin_word(SKIN_ENTRIES+GALLERY_FIRST*16);
    s32 i;
    won[3]=1;
    assert(gallery_open(0,3)&&!gallery_open(0,4)&&gallery_new(0,3)&&!gallery_new(0,41)&&opened(3)==0x55);           /* EMPRESS's own gallery */
    place(39,440,274);assert(draws==1&&drawn[0][0]==39);place(41,0,0);assert(draws==1&&drawn[0][0]==41);
    sdb.event=&event;event.rotation=1;for(i=0;i<LINCLE_FILES;i++){event.gallery[i][0]=100+i;event.gallery[i][1]=200+i;}
    /* a new player has the title and, until PARTY MODE is there, its scenes */
    assert(count()==11&&gallery_open(0,GALLERY_TITLE)&&gallery_open(0,40)&&gallery_open(0,49)&&!gallery_open(0,50));
    event.party.file[0][1]=1;assert(count()==1);ev_kept[9]=1u<<20|1u<<23;assert(count()==5&&gallery_open(0,42)&&gallery_open(0,44)&&!gallery_open(0,45)&&gallery_open(0,49));     /* events 3 and 6 */
    event.party.file[0][1]=0;
    ev_ranks=4;assert(gallery_open(0,0)&&count()==12);ev_ranks=7;assert(gallery_open(0,2)&&count()==14);           /* A, AA, AAA */
    ev_plays=PLAYS_ALL;for(i=0;i<GALLERY_PLACES;i++)assert(gallery_open(0,i));assert(!gallery_open(0,GALLERY_PLACES));
    ev_plays=PLAYS_STANDARD;assert(gallery_open(0,GALLERY_STAFF)&&count()==15);
    ev_kept[4]=1u<<5;assert(gallery_open(0,6)&&count()==16);ev_kept[4]|=1u<<EV_FIRST;assert(gallery_open(0,GALLERY_EXTRA)&&count()==17);
    sdb.courses=&courses;courses.results[0]=grades;grades[COURSE_GRADE]=8;grades[COURSE_GRADE+1]=18;assert(count()==17);
    courses.ready=1;assert(count()==17+8+11&&gallery_open(0,18)&&!gallery_open(0,19)&&gallery_open(0,39));          /* 1st dan SP; every DP dan */
    grades[COURSE_GRADE+1]=7;assert(!gallery_open(0,29));grades[COURSE_GRADE+1]=8;assert(gallery_open(0,29)&&!gallery_open(0,30));
    place(29,320,274);assert(draws==1);
    place(39,440,274);assert(draws==1&&drawn[0][0]==39);
    place(GALLERY_FURTHER,500,82);assert(draws==1&&drawn[0][0]==40&&drawn[0][1]==500&&drawn[0][2]==82);
    place(GALLERY_FURTHER+9,560,274);assert(draws==1&&drawn[0][0]==49&&drawn[0][1]==560&&drawn[0][2]==274);
    for(i=40;i<45;i++){place(i,9,9);assert(draws==1&&drawn[0][0]==i+10&&drawn[0][1]==9);}                          /* the numbers under them */
    assert(opened(0)==4&&opened(2)==6&&opened(11)==31&&opened(28)==48&&opened(29)==55&&opened(39)==65);
    assert(opened(3)==GALLERY_FIRST&&entry[1]==100&&entry[2]==200&&opened(10)==GALLERY_FIRST&&entry[1]==107);
    /* OMNIMIX's SIRIUS menus: no events to win a picture in, courses only where their songs are */
    event.rotation=0;ev_kept[4]=ev_plays=ev_ranks=0;for(i=0;i<EVENT_SONGS;i++)event.song[i]=NOSLOT;
    assert(gallery_open(0,6)&&gallery_open(0,GALLERY_EXTRA)&&!gallery_open(0,0)&&!gallery_open(0,19)&&count()==1+6+10+8+1);
    sdb.courses=0;assert(gallery_open(0,19)&&count()==GALLERY_PLACES-4);
    assert(opened(40)==GALLERY_FIRST&&entry[1]==108&&opened(49)==GALLERY_FIRST&&entry[1]==117);
    /* Resort Anthem's: good results, the title, the sunset, a view for each course played */
    skin.home_game=GAME_RESORT;sdb.courses=&courses;grades[COURSE_GRADE]=grades[COURSE_GRADE+1]=0;
    assert(count()==1+1+10&&!gallery_open(0,GALLERY_STAFF)&&gallery_open(0,40)&&!gallery_open(0,GALLERY_PLACES));
    experts=3;assert(count()==15&&gallery_open(0,7)&&!gallery_open(0,8));ev_ranks=1;ev_plays=PLAYS_STANDARD;assert(gallery_open(0,2)&&gallery_open(0,4)&&count()==17);
    grades[COURSE_GRADE]=2;assert(count()==19);
    assert(opened(0)==4&&opened(1)==8&&opened(2)==5&&opened(3)==GALLERY_FIRST&&entry[1]==100&&opened(11)==31&&opened(29)==55);
    event.party.file[0][1]=1;assert(count()==9&&!gallery_open(0,40));stories=1|1<<4|1<<14;assert(gallery_open(0,42)&&!gallery_open(0,43)&&count()==12);
    event.song[EV_FIRST]=9;assert(!gallery_open(0,GALLERY_EXTRA));ev_kept[4]=1u<<EV_FIRST;assert(gallery_open(0,GALLERY_EXTRA));
    ev_plays=PLAYS_ALL;assert(count()==GALLERY_PLACES);
    /* Lincle's: results by the gauge, the title, the rings, secret songs, the kingdom's places and enemies */
    skin.home_game=GAME_LINCLE;ev_plays=ev_kept[4]=0;assert(count()==1+2+14+24+1);          /* without the kingdom its pictures are open; no DIAVOLO there */
    kingdom=1;assert(count()==2&&gallery_open(0,LINCLE_TITLE)&&gallery_open(0,LINCLE_DIAVOLO)&&!gallery_open(0,LINCLE_SHADE));
    ev_plays=1u<<(GAUGES_SEEN+5)|PLAYS_STANDARD;ev_kept[4]=1u<<EV_FIRST;assert(count()==5&&gallery_open(0,5)&&gallery_open(0,LINCLE_RINGS)&&gallery_open(0,LINCLE_SHADE));
    kept.experience=10;level=2;assert(count()==8&&gallery_open(0,LINCLE_PLACES+2)&&!gallery_open(0,LINCLE_PLACES+3));
    kept.feathers=8;second_map=1;level=0;assert(count()==14&&gallery_open(0,LINCLE_BOSS)&&gallery_open(0,LINCLE_PLACES+7)&&!gallery_open(0,LINCLE_PLACES+8));
    guardian=1;assert(count()==15);kept.enemy[3]=1<<3;assert(count()==15);kept.enemy[5]=1<<1;assert(count()==16&&gallery_open(0,49));         /* 27 has no picture, 41 the last one */
    assert(opened(0)==10&&opened(5)==15&&opened(6)==GALLERY_FIRST&&entry[1]==100&&opened(49)==GALLERY_FIRST&&entry[1]==143);
    return 0;
}
