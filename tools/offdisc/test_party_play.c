/* Host test of party_play.c: the frame that is put in, the shown_gauge's lights and what the character does. */
#include <assert.h>
#include <string.h>
typedef unsigned u32;typedef int s32;typedef unsigned char u8;typedef unsigned short u16;typedef signed char s8;
#include "songdb.h"
#define PARTY_PLAY_TEST
#define LOOP_PAD()
#define I32(p) (*(s32 *)(p))
#define PARTY_CONTAINER GALLERY_FIRST
#undef SKIN_ENTRIES
#define SKIN_ENTRIES 0
static sdb_t sdb;static struct event event;static struct {u32 frame_pack;} skin={9};
static u32 entries[512*4];
#define skin_word(at) (entries+(at)/4)
static s32 in_party,on_side,shown_gauge,with_hard,count[5],full,phase=5,song_end=1000,time_now,graph,loaded=1,lights,reds,right,drawn[2],at[2],after,own;static u32 container=67;
s32 party_on(void){return in_party;}
static s32 story,who;
#define story_on() story
#define stepup_on() (story==MODE_STEPUP)
#define play_random(n) (who%(n))
#define play_side() on_side
#define play_gauge(s) (assert((s)==on_side),shown_gauge)
#define play_hard(s) with_hard
static s32 gauges[2][16];
#define play_gauge_of(s) gauges[s]
static void gauge_rate(s32 *g,s32 k,s32 notes){assert(!g[2]);g[5+k]=k<3?100000/(notes<350?notes:350+(notes-350)/3):100*k;}
#define play_judged(s,n) count[n]
#define play_full_combo(s) full
#define play_phase() phase
#define play_end() song_end
#define play_time() time_now
#define play_drawn container
#define play_graph graph
static short play_movie[4],once[4];static s32 copies;
#define movie_once(p,o,c,s) memcpy(once,p,8)
#define movie_twice(p,o,dx,dy,c) (assert((o)==100&&(c)==1&&(dx)==142&&!(dy)),memcpy(once,p,8),copies++)
static void af_place(s32 *view,const short *m,const short *p){memcpy(view+4,p,8);assert(m==p);}
#define play_loaded(id) ((void)(id),loaded)
static void sprite(u32 n,s32 x,s32 layer){assert(n>>16==67&&(n&65535)>=16&&(n&65535)<16+88&&layer==28);lights++;reds+=(n&65535)>=60;right=x;}
#define E8_DRAW(n,x,y,a,b,c,d,e,f,g,h,l) sprite(n,x,l)
static void shown(u32 c,u32 n,s32 tick,u32 how,const s32 *p){assert(c==GALLERY_FIRST&&p[13]==28&&p[6]+p[7]==100);drawn[n!=0]=n;at[n!=0]=tick;after=how;own=p[6];container=c;}
#define ANIMATION_DRAW shown
#include "party_play.c"
static s32 node[16]={100,0,26,375};
static s32 frames(s32 n){while(n--){lights=reds=0;drawn[1]=-1;node[0]=100;party_play_hud(node);node[0]=101;party_play_hud(node);time_now++;}assert(container==67);return drawn[1]-1;}
int main(void)
{
    gauges[0][2]=2;gauges[1][2]=5;gauges[1][5]=9;party_gauge(500,500);                         /* HARD as NORMAL, by all the notes; EX HARD its own */
    assert(gauges[0][2]==2&&gauges[0][5]==260&&gauges[0][7]==260&&gauges[0][8]==210&&gauges[0][9]==280&&gauges[1][5]==9);
    gauges[1][2]=1;party_gauge(0,200);assert(gauges[1][5]==650&&gauges[0][5]==260&&gauges[1][2]==1);
    u8 play[0x100]={0};u32 *frame=skin_word(67*16),*stage=skin_word(GALLERY_FIRST*16);struct party *p=&event.party;s32 i,far[2]={26+17*19,596-17*19};
    node[15]=28;sdb.event=&event;frame[1]=1;frame[2]=2;
    for(i=0;i<2;i++)p->frame[i][0]=10+i,p->frame[i][1]=5;
    p->event=4;p->stage_file[4][0]=20;p->stage_file[4][1]=6;
    /* only in PARTY MODE, with the narrow lane, and the game's own comes back */
    assert(!party_frame_put(play)&&frame[1]==1&&party_lane(play)==0);
    in_party=1;assert(party_lane(play)==1);
    I32(play)=2;assert(!party_frame_put(play));I32(play)=0;
    p->frame[1][1]=0;on_side=1;assert(!party_frame_put(play)&&frame[1]==1);p->frame[1][1]=5;
    graph=14;assert(party_frame_put(play)&&party_play_on()&&frame[1]==11&&stage[1]==20&&skin.frame_pack==EVENT_FRAME_PACK&&!graph&&play_movie[0]==178&&play_movie[2]==283);
    assert(!party_frame_put(0)&&!party_play_on()&&frame[1]==1&&frame[2]==2&&skin.frame_pack==9);
    party_frame_put(0);assert(frame[1]==1);
    /* twenty lights, the last five red, all of them with HARD */
    for(on_side=0;on_side<2;on_side++){
        party_frame_put(play);node[2]=on_side?596:26;
        shown_gauge=0;frames(1);assert(!lights);shown_gauge=22;frames(1);assert(lights==4&&!reds);shown_gauge=100;frames(1);assert(lights==20&&reds==5&&right==far[on_side]);
        with_hard=1;shown_gauge=50;frames(1);assert(lights==10&&reds==10);with_hard=0;party_frame_put(0);
    }
    on_side=0;party_frame_put(play);
    assert(frames(1)==REACT_WAIT&&after==PLAY_ROUND&&own==0);frames(20);assert(own==100);
    /* a reaction to its song_end, whatever is judged meanwhile */
    count[0]=1;assert(frames(1)==0&&after==PLAY_HOLD&&!at[1]);count[3]=1;assert(frames(47)==0&&at[1]==47);assert(frames(1)==REACT_WAIT&&!at[1]);
    count[3]=2;assert(frames(1)==3);assert(frames(49)==3&&frames(1)==REACT_WAIT);
    p->event=0;count[2]=1;assert(frames(42)==2&&frames(1)==REACT_WAIT);p->event=4;
    /* the song_end: when the reaction is over, and it stays */
    count[1]=1;frames(1);time_now=song_end;shown_gauge=80;assert(frames(47)==1&&frames(1)==REACT_CLEAR);count[4]++;assert(frames(2000)==REACT_CLEAR&&after==PLAY_HOLD);
    for(i=0;i<3;i++){
        party_frame_put(0);party_frame_put(play);time_now=0;full=i==0;with_hard=i==2;shown_gauge=i==1?79:1;frames(3);phase=7;count[0]=0;frames(60);
        assert(drawn[1]-1==(i==0?REACT_FULL_COMBO:i==1?REACT_FAILED:REACT_CLEAR));phase=5;
    }
    /* the movie on both screens, and what lies over it */
    {
        s32 view[12]={0};const short place[4]={162,0,314,416},*shown=(short *)(view+4);
        party_movie(place,100,1,0);assert(copies==1&&once[0]==178&&once[1]==50&&once[2]==141&&once[3]==188);
        party_layers(view);assert(shown[0]==178&&shown[4]==320&&shown[5]==50&&shown[7]==188&&!shown[8]);
        party_frame_put(0);party_movie(place,100,1,0);assert(copies==1&&once[0]==162);party_frame_put(play);frames(1);
    }
    /* STORY: one of two characters, a movie in the middle, NORMAL's own gauge */
    party_frame_put(0);story=1;on_side=0;p->stage_file[1][0]=31;p->stage_file[1][1]=6;p->event=70;who=1;
    assert(party_frame_put(play)&&stage[1]==31&&play_movie[0]==319&&play_movie[2]==314);drawn[0]=-1;count[0]=count[1]=count[2]=count[3]=count[4]=0;time_now=0;frames(1);assert(drawn[0]==-1&&drawn[1]-1==REACT_WAIT);
    {const short place[4]={162,0,314,416};copies=0;party_movie(place,100,1,0);assert(!copies&&once[0]==162);}
    gauges[0][2]=0;gauges[0][5]=77;party_gauge(500,500);assert(gauges[0][5]==77);party_frame_put(0);story=0;p->event=4;party_frame_put(play);
    /* no room for the stage */
    loaded=0;assert(frames(1)==-2&&lights==0);
    return 0;
}
