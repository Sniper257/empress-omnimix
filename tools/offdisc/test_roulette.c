/* RANDOM's panel: only titles that are in memory while it goes round, the chosen song's when it stands */
#include <assert.h>
#include <stdio.h>
#include <string.h>
typedef unsigned char u8;typedef unsigned short u16;typedef unsigned int u32;typedef signed int s32;
#define LOOP_PAD() ((void)0)
#define SPR_ASYNC
#define FIRST 104
#define NSPR 4
#define SONG_KEY 256
#define ADDED 100
#define NOSLOT 0xffffu
#define REC_GROUP 16
#define ROULETTE_TRIES 12
static u8 state[64];
#define MS_STATE (state)
#define I32(p) (*(s32 *)(p))
static u32 offs[ADDED*NSPR];
static struct {u32 *spr_off;u32 n_new;struct {u32 n,key[6];} spr[2];} sdb={offs,ADDED,{{0},{6,{~0u,~0u,~0u,~0u,~0u,~0u}}}};
static struct {u32 key;} rows[40];
static struct {__typeof__(rows[0]) *rows;s32 n;} window={rows,40};
static u8 there[ADDED];static s32 asked=-1,asks,seed=1;
static s32 wheel_random(s32 n){seed=seed*1103515245+12345;return (s32)((u32)seed>>16)%n;}
static s32 song_catalog_row(s32 id){return id;}
static int sa_cached(u32 c,u32 k){(void)c;return there[k];}
static u32 title_of(s32 row,s32 c){(void)c;if(row>=FIRST&&!there[row-FIRST]){asked=row;asks++;}return (u32)row+1;}
static u32 title_spr(s32 id,s32 c,s32 field){(void)field;return title_of(id,c);}
static u32 group;static int key_there(u32 key){return key<SONG_KEY||(key-SONG_KEY)/REC_GROUP*REC_GROUP==group;}
static s32 window_records(void){return 0;}static u32 records_notes_left(void){return NOSLOT;}static struct{u32 reads;}sa;
#include "roulette.c"
static u32 (*const listed)(void)=list_records;
static s32 shown(s32 id){s32 a=(s32)spr_panel_genre(id),b=(s32)spr_panel_big(id);assert(a==b&&a==(s32)spr_panel_artist(id));return b-1;}
int main(void)
{
    s32 i,turn,seen=0,loads=0,parts[ADDED/REC_GROUP+1]={0};u8 had[FIRST+ADDED]={0};
    for(i=0;i<40;i++)rows[i].key=i<4?(u32)i:SONG_KEY+(u32)i;                  /* four of EMPRESS's own, 36 added */
    I32(state+0x24)=ROULETTE_ROW;
    for(turn=0;turn<3000;turn++) {
        static s32 at;u32 *k=sdb.spr[1].key+at;
        if(asked>=0 && turn%3==0) {                                             /* read meanwhile, in the place of the oldest */
            if(*k<ADDED)there[*k]=0;
            *k=(u32)(asked-FIRST);there[*k]=1;at=(at+1)%6;loads++;asked=-1;
        }
        do i=rows[wheel_random(40)].key;while(i==I32(state+0x28));
        i=i>=SONG_KEY?i-SONG_KEY+FIRST:i;I32(state+0x28)=i;asks=0;
        roulette_turn();
        assert(asks<=NSPR-1);                                                   /* one song is read at a time */
        i=shown(I32(state+0x28));
        {u32 part=roulette_records();if(part!=NOSLOT){assert(part%REC_GROUP==0&&part!=group);group=part;parts[part/REC_GROUP]++;}}
        assert(row_ready(i));if(!had[i]){had[i]=1;seen++;}
    }
    assert(parts[0]>10&&parts[1]>10&&parts[2]>10&&!parts[3]);                   /* and the records of all of them: 4 to 39 */
    assert(seen==40 && loads>30);                                               /* all of the list's come round */
    memset(there,0,sizeof there);I32(state+0x28)=FIRST+20;
    for(i=0;i<=ROULETTE_STILL+1;i++)roulette_turn();
    assert(shown(FIRST+20)==FIRST+20 && asked==FIRST+20);                       /* chosen: itself, and asked for */
    assert(roulette_records()==NOSLOT);
    I32(state+0x24)=7;roulette_turn();assert(roulette_records()==NOSLOT);assert(shown(FIRST+9)==FIRST+9);          /* any other row */
    puts("ok");return 0;
}
