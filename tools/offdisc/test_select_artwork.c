/* Host test of select_artwork.c: song select's list, scrolled a row every four frames while a read takes eight. With room for all of
 * the titles none is waited for; without, there are fewer pages and everything is given back. argument: KB of free memory */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <assert.h>
#include <stdint.h>
typedef uint8_t u8;typedef uint16_t u16;typedef uint32_t u32;typedef int32_t s32;
#define SELECT_ART_TEST
#define SPR_W 384
#define SPR_SLOTS 32
#define NSPR 4
#define FIRST 100
#define NOSLOT (~0u)
#define SONG_KEY 1000
#define LOOP_PAD()
#define RT_STEP(x)
#define I32(p) (*(s32*)(p))
#define N 179
typedef struct{int n;}spr_cache_t;
static struct{u32 n_new,spr_lba,rec_lba,clock;u32 *spr_off;u32 *alias_of;u32 rec_key[200];u8 *recs,*rec_buf;spr_cache_t spr[4];}sdb;
#define REC_GROUP 53
#define REC_BUF (REC_GROUP*0x134)
static s32 rec_buf_first=-1,rec_buf_n;static u32 wanted_records=NOSLOT;static u32 list_records(void){u32 k=wanted_records;wanted_records=NOSLOT;return k;}
static struct{int active;struct{u32 key;}*rows;u8*ctx;int n,view,header;}window;
static u8 ms[256],whl[0x700];
#define MS_STATE ms
static int records_shown,opened,closed;static u32 taken;
static s32 window_records(void){return records_shown;}static s32 window_training(void){return 0;}static s32 window_editor(void){return 0;}static s32 window_plain(void){return records_shown;}
static u8 *window_wheel(void){extern u8 *shown_wheel;return shown_wheel;}
static void records_open(void){opened++;}static void records_close(void){closed++;}static void records_notes_take(void){taken++;}
#define MS_WHEEL whl
u8 *shown_wheel=whl;
static int ui_active;static u8 *file;static u32 fsz;static u32 heap=1812*1024;static int reads,queued;
static u32 word(u32 a){return a==0x78af08?queued:0;}
#define sa_word word
#define sa_enqueue(p,b) (queued=1)
#define sa_yield()
static void *al(u32 n){if(n>heap)return 0;heap-=n;u32*p=malloc(n+16);*p=n;return p+4;}
static void fr(void*p){u32*q=(u32*)p-4;heap+=*q;free(q);}
#define malloc_ al
#define free_ fr
#define memcpy_ memcpy
static u32 spr_u16(const u8*p){return p[0]|p[1]<<8;}static u32 spr_u32(const u8*p){return spr_u16(p)|spr_u16(p+2)<<16;}
u32 vd_extent_size(u32 b){return b==7?fsz:4u<<20;}
static s32 vd_pread(u32 b,u32 o,u32 n,void*d){if(b!=7){memset(d,0,n);return n;}assert(o+n<=fsz);memcpy(d,file+o,n);reads++;return n;}
static s32 song_catalog_row(s32 x){return 0;}
static s32 wrap_row(s32 a,s32 n){return (a%n+n)%n;}static s32 view_global(s32 p){return p;}
static u32 spr_wheel_bytes(u32 k){return 12+200*11;}
static u32 spr_read_bytes;static void spr_forget_result(void){}static u8 spr_buf[20000];
static u8 up[N];
#include "select_artwork.c"
static int sa_cached(u32 c,u32 k){return up[k];}
static u8*spr_cont(spr_cache_t*c){return ms;}
static void spr_ensure(s32 c,u8*e,s32 k){const u8*p=sa_source(c,k);if(p){assert((p=sa_unpacked(p))&&p[12]==(u8)k&&p[12+2199]==(u8)k);up[k]=1;sa.uploads++;}}
/* a page file of N titles, 200 x 11, each of its own colour and packed no smaller */
static void make(void){
 u32 at=(16+N*4+WC_PAGE-1)&~(WC_PAGE-1),*h,bytes=12+200*11+18;file=calloc(1,1<<20);h=(u32*)file;
 h[0]=WC_MAGIC;h[1]=WC_VERSION;h[2]=N;h[3]=WC_PAGE;
 for(u32 k=0;k<N;k++){
  if(WC_PAGE-(at&(WC_PAGE-1))<bytes)at=(at+WC_PAGE-1)&~(WC_PAGE-1);
  h[4+k]=at;memcpy(file+at,"SPR1",4);file[at+3]='Z';file[at+4]=200;file[at+6]=11;*(u16*)(file+at+8)=bytes-12;
  for(u32 i=0,n=2200,o=at+12;n;){u32 m=n<128?n:128;file[o++]=m-1;memset(file+o,k,m);o+=m;n-=m;}
  at+=bytes;
 }
 fsz=(at+WC_PAGE-1)&~(WC_PAGE-1);
}
int main(int c,char**v){
 (void)c;make();heap=(u32)atoi(v[1])*1024;u32 start=heap;
 static u32 off[N*4],al_[N];struct{u32 key;}rows[N];
 for(int i=0;i<N;i++){for(int j=0;j<4;j++)off[i*4+j]=i*8000+j*2000;rows[i].key=SONG_KEY+(i*67)%N;}
 sdb.n_new=N;sdb.spr_lba=5;sdb.spr_off=off;sdb.alias_of=al_;sdb.spr[0].n=1;wheel_cache.bank=7;
 static u8 scene[256];*(s32*)(scene+0x2c)=3;*(s32*)(scene+0xd4)=0;*(s32*)(ms+0x3c)=1;
 window.active=1;window.rows=(void*)rows;window.ctx=0;window.n=N;window.view=N;
 int blank=0;
 for(int t=0;t<900;t++){
  sa_select(scene,0);
  if(queued){extern int printf(const char*,...);u32 q[3]={(u32)(unsigned long)sa_worker,(u32)(unsigned long)&sa,(u32)(unsigned long)sa.data};if(t%8==7){sa_worker(q);queued=0;}}
  if(t>100&&t%4==0){int at=(t-100)/4%N;*(s32*)(whl+0x5f0)=at;for(int h=-6;h<=6;h++){u32 k=sa_near_key(at,h);if(k!=NOSLOT&&!up[k])blank++;}
   /* 24 strips only */int n=0;for(int i=0;i<N;i++)n+=up[i];if(n>32)for(int i=0;i<N;i++){int near=0;for(int h=-12;h<=12;h++)near|=sa_near_key(at,h)==(u32)i;if(!near)up[i]=0;}}
 }
 printf("%u pages, %d reads, %d rows without a title\n",sa.page_count,reads,blank);
 if(atoi(v[1])>=1800)assert(sa.page_count*WC_PAGE>=fsz-WC_PAGE&&!blank);else if(atoi(v[1])>=1200)assert(sa.page_count>WC_PAGES&&sa.page_count*WC_PAGE<fsz-WC_PAGE);else assert(sa.page_count<=WC_PAGES);
 /* a part of the records for RANDOM: beside the titles, without a read of the game's own */
 static u8 part[REC_BUF];sdb.rec_lba=6;sdb.rec_buf=part;sdb.recs=part;wanted_records=REC_GROUP;
 for(int t=0;t<64&&rec_buf_first<0;t++){
  sa_select(scene,0);
  if(queued){u32 q[3]={(u32)(unsigned long)sa_worker,(u32)(unsigned long)&sa,(u32)(unsigned long)sa.data};sa_worker(q);queued=0;}
 }
 assert(rec_buf_first==REC_GROUP&&rec_buf_n==(N-REC_GROUP<REC_GROUP?N-REC_GROUP:REC_GROUP)&&sa.wheel_state==1);
 queued=0;sa.state=0;sa_select(0,0);assert(heap==start);
 /* RECORDS' list: waits while its screen is loaded, then has its titles and a part of the records; gives all back when it closes */
 records_shown=1;for(int i=0;i<N;i++)up[i]=0;*(s32*)(whl+0x5f0)=20;
 queued=1;list_scene(scene);assert(sa.waiting&&!sa.data);queued=0;wanted_records=0;taken=0;
 for(int t=0;t<400;t++){list_scene(scene);if(queued){u32 q[3]={(u32)(unsigned long)sa_worker,(u32)(unsigned long)&sa,(u32)(unsigned long)sa.data};sa_worker(q);queued=0;}}
 assert(sa.data&&!sa.waiting&&opened&&taken==1);for(int h=-6;h<=6;h++)assert(up[sa_near_key(20,h)]);
 *(s32*)(scene+0x2c)=5;for(int t=0;t<3;t++)list_scene(scene);assert(!sa.data&&closed&&heap==start);return 0;
}
