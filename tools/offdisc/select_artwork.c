/* Main owns demand/texture publication. One native CD-worker request owns an
 * immutable bundle description and private SELECT heap buffer until dequeue.
 * No custom thread, IOP module, read from draw, or PLAY prefetch. */
#define SA_LIMIT (4u*(12u+SPR_W*48u))
#define SA_DEMAND SPR_SLOTS
#define WC_LOOP() LOOP_PAD()
#include "wheel_cache.h"
wheel_cache_config wheel_cache={WC_VERSION,0};
#ifndef SELECT_ART_TEST
#define sa_word(a) (*(volatile u32 *)(unsigned long)(a))
#define sa_enqueue(p,b) (((void (*)(u32,u32,u32,u32))0x14cf90)(0,(u32)(unsigned long)(b),(u32)(unsigned long)sa_worker,(u32)(unsigned long)(p)))
#define sa_yield() (((void (*)(void))0x13bed0)())
#endif
extern u32 vd_extent_size(u32);
static struct {
 u8 *data,*focus_data;u32 capacity,bank,bank_bytes,entered,live,turn,show,waiting;   /* waiting: the list is shown, its reader not there yet */
 volatile u32 state;
 u32 job,off,bytes,wanted[SA_DEMAND],seen[SA_DEMAND],rank[SA_DEMAND],clock;
 u32 focus_key,focus_off,focus_bytes,drawing,published;
 u32 reads,ready,failed,discarded,peak,badkey;
 u32 kind,read_bank,need[SA_DEMAND],wheel_state,wheel_bank,wheel_bytes,page_first,uploads;
 u32 record,records_bad,had_clock;s32 had_focus;volatile u32 record_ok;u32 record_data[0x134/4];
 u32 *index;u8 *pages;u32 page_count;u32 page[WC_MOST],page_age[WC_MOST],page_bytes[WC_MOST];
} sa;
static int sa_cached(u32,u32);
static u32 list_records(void);
static u8 *spr_cont(spr_cache_t *);
static void sa_publish(void);
static void spr_ensure(s32,u8 *,s32);
static u32 sa_owned_queue(void);
static s32 sa_near_focus(u8 *scene);
static u32 sa_near_key(s32 focus,s32 step);
/* the song whose title, genre and artist are shown beside the list */
static u32 sa_focus(void){
 if(window_records())return NOSLOT;
 if(window_training()||window_editor()){s32 at=sa_near_focus(0);return at<0?NOSLOT:sa_near_key(at,0);}
 s32 row=MS_STATE?song_catalog_row(I32(MS_STATE+0x24)):-1;
 return row>=FIRST?(u32)row-FIRST:NOSLOT;
}
static void sa_barrier(void){
#ifdef __mips__
 __asm__ volatile("sync":::"memory");
#else
 __asm__ volatile("":::"memory");
#endif
}
static int sa_wheel_index(void){
 u32 count=sdb.n_new,bytes=16+count*4,first=bytes;
 if(first>sa.capacity)first=16;
 if(vd_pread(sa.wheel_bank,0,first,sa.data)!=(s32)first)return 0;
 u32 *h=(u32*)sa.data;
 if(h[0]!=WC_MAGIC||h[1]!=WC_VERSION||h[2]!=count||h[3]!=WC_PAGE)return 0;
 if(first>16)memcpy_(sa.index,sa.data+16,count*4);
 else for(u32 at=0;at<count*4;){
  u32 n=count*4-at;if(n>sa.capacity)n=sa.capacity;
  if(vd_pread(sa.wheel_bank,16+at,n,sa.data)!=(s32)n)return 0;
  memcpy_((u8*)sa.index+at,sa.data,n);at+=n;LOOP_PAD();
 }
 for(u32 k=0;k<count;k++){
  u32 off=sa.index[k];
  if(off!=~0u&&(off<sa.page_first||off>sa.wheel_bytes-12||(off&(WC_PAGE-1))>WC_PAGE-12))return 0;
  LOOP_PAD();
 }
 return 1;
}
/* Songlist records ahead of the cursor: the song it comes to is asked for its notes in that very frame, and a read there
 * stops the picture. The nearest row's that is missing goes along with whatever else is read, or alone. */
#define SA_ROWS 8
static u32 sa_record_missing(u32 k){
 u32 a=k<sdb.n_new?sdb.alias_of[k]:0;return a>=FIRST&&sdb.rec_key[a-FIRST]!=k;
}
static void sa_record_find(u8 *scene){
 s32 focus=sa_near_focus(scene);sa.record=NOSLOT;
 if(focus<0||sa.records_bad||(sa.had_focus==focus&&sa.had_clock==sdb.clock))return;
 for(s32 hop=0;hop<=SA_ROWS;hop++)for(s32 dir=0;dir<(hop?2:1);dir++){
  u32 k=sa_near_key(focus,dir?-hop:hop);LOOP_PAD();
  if(sa_record_missing(k)){sa.record=k;return;}
 }
 sa.had_focus=focus;sa.had_clock=sdb.clock;                              /* all there until the cursor or the bound songs change */
}
static void sa_record_publish(void){
 u32 k=sa.record;sa.record=NOSLOT;
 if(k==NOSLOT)return;
 if(!sa.record_ok)sa.records_bad=1;       /* no more of them until the scene comes again */
 else if(sa_record_missing(k)){
  memcpy_(sdb.recs+(sdb.alias_of[k]-FIRST)*0x134,sa.record_data,0x134);sdb.rec_key[sdb.alias_of[k]-FIRST]=k;
 }
}
/* Only main mutates the page cache, after the native request was dequeued.
 * The worker's staging is separate from every published/retained page. */
static void sa_wheel_publish(void){
 if(sa.published||sa.state!=2||!sa.kind||sa_word(0x78af08)||sa_word(0x78b70c)||ui_active)return;
 if(sa.kind==1)sa.wheel_state=1;
 else if(sa.kind==2){
  u32 oldest=0;
  for(u32 i=0;i<sa.page_count;i++){
   if(sa.page[i]==~0u){oldest=i;break;}
   if(sa.page_age[i]<sa.page_age[oldest])oldest=i;LOOP_PAD();
  }
  memcpy_(sa.pages+oldest*WC_PAGE,sa.data,sa.bytes);
  sa.page[oldest]=sa.off;sa.page_bytes[oldest]=sa.bytes;sa.page_age[oldest]=sa.clock;
 }else if(sa.kind==4){
  memcpy_(sdb.rec_buf,sa.data,sa.bytes);rec_buf_first=sa.job;rec_buf_n=sa.bytes/0x134;records_notes_take();
 }
 sa.published=1;sa.ready++;
}
static const u8 *sa_wheel_source(u32 k,u32 touch){       /* packed: sa_unpacked */
 if(sa.wheel_state!=1||k>=sdb.n_new||ui_active||sa_word(0x78b70c)||
    (sa_word(0x78af08)&&!sa_owned_queue()))return 0;
 u32 off=sa.index[k];if(off==~0u)return 0;
 for(u32 i=0;i<sa.page_count;i++){if(off>=sa.page[i]&&off-sa.page[i]<sa.page_bytes[i]){
  u32 pos=off-sa.page[i];if(sa.page_bytes[i]-pos<12)continue;
  const u8 *p=sa.pages+i*WC_PAGE+pos;
  u32 w=spr_u16(p+4),h=spr_u16(p+6),short_=12+spr_u16(p+8)>sa.page_bytes[i]-pos;
  if(short_&&sa.page_bytes[i]<WC_PAGE)continue;                       /* only its beginning came with the one before it */
  if(spr_u32(p)!=WC_PACKED||!w||!h||w>SPR_W||h>48||short_){sa.wheel_state=2;return 0;}
  if(touch)sa.page_age[i]=sa.clock;return p;
 }LOOP_PAD();}
 return 0;
}
/* A title as spr_ensure draws it, in the scratch buffer where it was packed; 0 when it is damaged. */
static const u8 *sa_unpacked(const u8 *p){
 if(spr_u32(p)!=WC_PACKED)return p;
 spr_read_bytes=0;spr_forget_result();
 memcpy_(spr_buf,p,12);*(u32*)spr_buf=0x31525053u;
 return wheel_unpack(p+12,spr_u16(p+8),spr_buf+12,spr_u16(p+4)*spr_u16(p+6))?spr_buf:0;
}
/* The first page of a list that fits whole and is not there yet, 0 when there is none. */
static u32 sa_page_left(void){
 if(sa.wheel_state!=1||sa.page_count*WC_PAGE<sa.wheel_bytes-sa.page_first)return 0;
 for(u32 off=sa.page_first;off<sa.wheel_bytes;off+=WC_PAGE){
  u32 i=0;while(i<sa.page_count&&sa.page[i]!=off){i++;LOOP_PAD();}
  if(i==sa.page_count)return off;
 }
 return 0;
}
static int sa_range(u32 k,u32 *off,u32 *bytes){
 if(k>=sdb.n_new)return 0;u32 lo=~0u,hi=0,end=sa.bank_bytes;
 for(u32 c=0;c<NSPR;c++){u32 v=sdb.spr_off[k*NSPR+c];if(v!=~0u){if(v<lo)lo=v;if(v>hi)hi=v;}LOOP_PAD();}
 if(lo==~0u)return 0;
 for(u32 j=k+1;j<sdb.n_new;j++){
  u32 next=~0u;for(u32 c=0;c<NSPR;c++){u32 v=sdb.spr_off[j*NSPR+c];if(v<next)next=v;LOOP_PAD();}
  if(next!=~0u){end=next;break;}LOOP_PAD();
 }
 if(end>sa.bank_bytes||lo>=end||hi>=end||end-lo>SA_LIMIT)return 0;
 *off=lo;*bytes=end-lo;return 1;
}
/* Kept resident even when a menu overlay occupies spr_buf. */
static __attribute__((noinline)) int sa_worker(u32 *q){
 if(q[0]!=(u32)(unsigned long)sa_worker || q[1]!=(u32)(unsigned long)&sa || q[2]!=(u32)(unsigned long)sa.data)return 0;
 if(sa.state!=1)return 1;
 int ok=1;
 if(sa.record!=NOSLOT)sa.record_ok=vd_pread(sdb.rec_lba,sa.record*0x134,0x134,sa.record_data)==0x134;
 if(sa.kind==1)ok=sa_wheel_index();
 else if(sa.kind==3);                    /* the record alone */
 else ok=sa.bank==sdb.spr_lba&&vd_pread(sa.read_bank,sa.off,sa.bytes,sa.data)==(s32)sa.bytes;
 sa.reads++;
 for(u32 c=0;!sa.kind&&c<NSPR&&ok;c++){
  u32 off=sdb.spr_off[sa.job*NSPR+c];if(off==~0u)continue;
  if(off<sa.off||off-sa.off>sa.bytes||sa.bytes-(off-sa.off)<12){ok=0;break;}
  u8 *p=sa.data+off-sa.off;u32 w=spr_u16(p+4),h=spr_u16(p+6);
  if(spr_u32(p)!=0x31525053u||!w||!h||w>SPR_W||h>48||12+w*h>sa.bytes-(off-sa.off))ok=0;
  LOOP_PAD();
 }
 sa_barrier();sa.state=ok?2:3;return 1;
}
static void sa_start(void){sa_barrier();sa.state=1;sa_enqueue(&sa,sa.data);}
static u32 sa_owned_queue(void){
 u32 n=sa_word(0x78af08),head=sa_word(0x78af00);
 if(!sa.data||!sa.state||n!=1||head>=72)return 0;
 u32 q=0x78af0c+head*28;
 return sa_word(q)==(u32)(unsigned long)sa_worker&&sa_word(q+4)==(u32)(unsigned long)&sa&&sa_word(q+8)==(u32)(unsigned long)sa.data;
}
static void sa_clear_demand(void){for(u32 i=0;i<SA_DEMAND;i++){sa.wanted[i]=NOSLOT;sa.seen[i]=sa.need[i]=0;LOOP_PAD();}}
static void sa_release(void){
 if(sa.data)free_(sa.data);sa.data=sa.focus_data=0;sa.focus_key=NOSLOT;
 sa.state=sa.live=sa.entered=sa.waiting=sa.show=sa.published=sa.drawing=0;sa_clear_demand();
 sa.index=0;sa.pages=0;sa.wheel_bank=sa.wheel_state=sa.kind=0;
}
static void sa_retire(void){
 sa.live=0;sa_clear_demand();
 /* Only a scene/modal boundary may wait; draw never calls this. Ready is not
  * dequeue. All loader requests ahead of our one job must finish before free. */
 while(sa.data&&sa.state&&(sa.state==1||sa_word(0x78af08)))sa_yield();
 sa_release();
}
/* The buffers with all of the list's titles, or as many as leave enough. */
static u32 sa_whole(u32 least,u32 index){
 u32 pages=(sa.wheel_bytes-sa.page_first)/WC_PAGE;void *left;
 for(pages=pages>WC_MOST?WC_MOST:pages;pages>WC_PAGES;pages--){
  u32 extra=index+pages*WC_PAGE;
  if((sa.data=malloc_(least+extra))){
   if((left=malloc_(WC_LEAVE))){free_(left);return extra;}
   free_(sa.data);sa.data=0;
  }
  LOOP_PAD();
 }
 return 0;
}
static void sa_enter(void){
 if(sa.entered)return;sa.entered=1;sa.bank=sdb.spr_lba;sa.bank_bytes=vd_extent_size(sa.bank);
 u32 cap=0,off,n;sa_clear_demand();
 for(u32 k=0;k<sdb.n_new;k++){if(sa_range(k,&off,&n)&&n>cap)cap=n;LOOP_PAD();}
 if(!cap)return;sa.badkey=sa.focus_key=NOSLOT;sa.capacity=(cap+127)&~127u;
 /* One worker half plus one main-owned current-song half. The latter survives
  * later wheel reads, so native delayed title/genre/artist callbacks stay hits.
  * Both halves are SELECT-only and retire before preview/chart workspace. */
 u32 basic=sa.capacity,extra=0,index=(sdb.n_new*4+127)&~127u;
 sa.wheel_bank=wheel_cache.version==WC_VERSION?wheel_cache.bank:0;
 if(sa.wheel_bank&&sdb.n_new<=(0x7fffffffu-16-WC_PAGE)/4){
  sa.wheel_bytes=vd_extent_size(sa.wheel_bank);sa.page_first=(16+sdb.n_new*4+WC_PAGE-1)&~(WC_PAGE-1);
  if(sa.wheel_bytes>=sa.page_first+WC_PAGE&&!(sa.wheel_bytes&(WC_PAGE-1))){
   if(sa.capacity<WC_PAGE)sa.capacity=WC_PAGE;
   if(!(extra=sa_whole(2*sa.capacity,index)))extra=index+WC_PAGES*WC_PAGE;
  }else sa.wheel_bank=0;
 }else sa.wheel_bank=0;
 RT_STEP(0x54);
 /* A tight heap (back from a large-bank song) keeps fewer cached wheel pages before it gives up the cache. */
 while(!sa.data&&!(sa.data=malloc_(2*sa.capacity+extra))&&extra>index+WC_PAGE){extra-=WC_PAGE;LOOP_PAD();}
 if(!sa.data&&extra){sa.capacity=basic;sa.wheel_bank=0;extra=0;sa.data=malloc_(2*sa.capacity);}
 if(sa.data&&extra){
  sa.index=(u32*)(sa.data+2*sa.capacity);sa.pages=(u8*)sa.index+index;sa.page_count=(extra-index)/WC_PAGE;
  for(u32 i=0;i<sa.page_count;i++){sa.page[i]=~0u;sa.page_age[i]=sa.page_bytes[i]=0;LOOP_PAD();}
 }
 sa.wheel_state=sa.records_bad=0;sa.had_focus=-1;
 if(sa.data){sa.focus_data=sa.data+sa.capacity;sa.live=1;if(2*sa.capacity+extra>sa.peak)sa.peak=2*sa.capacity+extra;}
}
static void sa_need(u32 k,u32 rank,u32 mask){
 if(!sa.live||k>=sdb.n_new||sa.badkey==k||(sa.state&&!sa.kind&&sa.job==k))return;
 u32 oldest=0;
 for(u32 i=0;i<SA_DEMAND;i++){
  if(sa.wanted[i]==k){
   sa.seen[i]=sa.clock;
   if(sa.need[i]==1&&mask==1)sa.rank[i]=rank;
   else if(rank>sa.rank[i])sa.rank[i]=rank;
   sa.need[i]|=mask;return;
  }
  if(sa.wanted[i]==NOSLOT){oldest=i;break;}
  if(sa.rank[i]<sa.rank[oldest]||(sa.rank[i]==sa.rank[oldest]&&sa.seen[i]<sa.seen[oldest]))oldest=i;LOOP_PAD();
 }
 if(sa.wanted[oldest]!=NOSLOT&&sa.rank[oldest]>rank)return;
 sa.wanted[oldest]=k;sa.seen[oldest]=sa.clock;sa.rank[oldest]=rank;sa.need[oldest]=mask;
}
static void sa_want(u32 k,u32 rank){sa_need(k,rank,15);}
static void sa_hold_focus(void){
 if(sa.kind)return;
 LOOP_PAD();
 if(sa.state!=2||sa_word(0x78af08)||sa.bank!=sdb.spr_lba||sa.job!=sa_focus()||sa.focus_key==sa.job)return;
 memcpy_(sa.focus_data,sa.data,sa.bytes);sa.focus_off=sa.off;sa.focus_bytes=sa.bytes;sa.focus_key=sa.job;
}
static const u8 *sa_source(u32 c,u32 k){
 if(sa.focus_data&&sa.focus_key==k&&sa.bank==sdb.spr_lba){
  u32 off=sdb.spr_off[k*NSPR+c];
  if(!sa_word(0x78b70c)&&(!sa_word(0x78af08)||sa_owned_queue())&&off>=sa.focus_off&&off-sa.focus_off<sa.focus_bytes)return sa.focus_data+off-sa.focus_off;
  return 0; /* Retained bytes need no duplicate read while a foreign owner waits. */
 }
 if(!c){const u8 *p=sa_wheel_source(k,sa.drawing);if(p)return p;}
 if(!sa.kind&&sa.state==2&&!sa_word(0x78af08)&&!sa_word(0x78b70c)&&sa.job==k&&sa.bank==sdb.spr_lba){
  u32 off=sdb.spr_off[k*NSPR+c];
  if(off>=sa.off&&off-sa.off<sa.bytes)return sa.data+off-sa.off;
 }
 if(sa.badkey==k||(sa.state&&!sa.kind&&sa.job==k))return 0; /* Invalid input: retry only after scene re-entry. */
 /* Native handle queries may enumerate the whole97-row alias window. They
  * are not evidence that those labels are visible. Nearby priming and real
  * draws own wheel demand; panel getters retain their existing behaviour. */
 if(c||sa.drawing||k==sa_focus()||sa.wheel_state!=1)sa_need(k,sa.drawing?2:1,1u<<c);
 return 0;
}
static s32 sa_near_focus(u8 *scene){
 u8 *wheel=window_wheel();
 if(!window.active||!window.rows||!wheel||(scene&&window.ctx!=(u8*)(unsigned long)I32(scene+0xd4))||window.n<=0)return -1;
 s32 physical=I32(wheel+0x5f0);if((u32)physical>=(u32)window.view)return -1;
 return view_global(physical);
}
static u32 sa_near_key(s32 focus,s32 step){
 s32 at=wrap_row(focus+step,window.n+window.header);if(at<window.header)return NOSLOT;
 u32 key=window.rows[at-window.header].key;
 return key>=SONG_KEY&&key-SONG_KEY<sdb.n_new?key-SONG_KEY:NOSLOT;
}
/* Prepare only nearby rows, nearest first, using already-published bytes on
 * main. Never wait/read here or upload an entire page at once. A four-strip
 * update budget is shared with getters/draw, including the selected label. */
static void sa_prime(u8 *scene){
 if(sa.wheel_state!=1||sa_word(0x78af08)||sa_word(0x78b70c))return;
 s32 focus=sa_near_focus(scene);if(focus<0)return;
 u8 *e=spr_cont(&sdb.spr[0]);if(!e||!sdb.spr[0].n)return;
 for(s32 hop=0;hop<=10&&sa.uploads<4;hop++)for(s32 dir=0;dir<(hop?2:1)&&sa.uploads<4;dir++){
  u32 k=sa_near_key(focus,dir?-hop:hop);
  if(k<sdb.n_new&&sdb.spr_off[k*NSPR]!=~0u&&!sa_cached(0,k)){
   sa.drawing=1;spr_ensure(0,e,k);sa.drawing=0;
  }
  LOOP_PAD();
 }
}
static void sa_neighbors(u8 *scene){
 if(sa.wheel_state!=1)return;
 s32 focus=sa_near_focus(scene);if(focus<0)return;
 for(s32 hop=0;hop<=10;hop++)for(s32 direction=0;direction<(hop?2:1);direction++){
  u32 k=sa_near_key(focus,direction?-hop:hop);if(k>=sdb.n_new)continue;
  if(sdb.spr_off[k*NSPR]!=~0u&&!sa_cached(0,k)&&!sa_wheel_source(k,0))sa_need(k,hop<=7?32-hop:1,1);
  LOOP_PAD();
 }
}
/* A shuffled/level-sorted wheel can place every nearby title in a different
 * source page. Do not pay for32KiB when only one small SPR1 is useful there. */
static u32 sa_wheel_record_bytes(u32 k){
 u32 bytes=spr_wheel_bytes(k),left=WC_PAGE-(sa.index[k]&(WC_PAGE-1));
 if(!bytes)return 0;
 bytes+=bytes/128+1;return bytes<left?bytes:left;
}
static u32 sa_page_useful(u8 *scene,u32 k){
 s32 focus=sa_near_focus(scene);if(focus<0)return 2; /* no canonical view: existing page fallback */
 u32 page=sa.index[k]&~(WC_PAGE-1);
 for(s32 hop=0;hop<=10;hop++)for(s32 dir=0;dir<(hop?2:1);dir++){
  u32 other=sa_near_key(focus,dir?-hop:hop);
  if(other<sdb.n_new&&other!=k&&sa.index[other]!=~0u&&
     (sa.index[other]&~(WC_PAGE-1))==page&&!sa_cached(0,other)&&!sa_wheel_source(other,0))return 2;
  LOOP_PAD();
 }
 return 1;
}
static void sa_step(u8 *scene,u32 active,u32 modal);
static void sa_select(u8 *scene,u32 modal){
 /* Native SELECT opens folders through6/7 and returns through8. Retiring
  * staging there makes spr_ensure fall back to blocking FILEIO during the
  * same animation's draws. Keep the existing worker owner across the whole
  * folder transition; actual scene/modal/PLAY boundaries still retire it. */
 u32 state=MS_STATE?(u32)I32(MS_STATE+0x3c):~0u;
 sa_step(scene,scene&&MS_STATE&&I32(scene+0x2c)==3&&!sa_word(0x2ad5e8)&&!ui_active&&(state==1||state==3||state==6||state==7||state==8),modal);
}
/* TRAINING's, RECORDS' and the course editor's list, before their screen is drawn: until the screen's own files are in memory the titles wait */
void list_scene(u8 *scene){
 u32 state=I32(scene+0x2c),active=state>=1&&state<=3&&!ui_active&&window_plain();
 if(active&&!sa.entered&&(sa_word(0x78af08)||sa_word(0x78b70c))){sa.waiting=1;return;}
 sa_step(0,active,0);
 if(!window_records()||!active)records_close();
 else records_open();
}
/* one frame of the reader; scene: song select's, 0 = another list's */
static void sa_step(u8 *scene,u32 active,u32 modal){
 sa.waiting=0;
 if(!active){
  sa.live=0;sa_clear_demand();
  if(!sa.state||(!sa_word(0x78af08)&&sa.state!=1))sa_release();return;
 }
 sa_enter();if(!sa.data)return;sa.live=1;sa.clock++;sa.uploads=0;
 if(sa.state==1||sa_word(0x78af08)||sa_word(0x78b70c))return;
 sa_barrier();
 if(sa.state){
  sa_record_publish();
  if(sa.state==2){if(sa.kind)sa_wheel_publish();else sa_hold_focus();if(!sa.published)return;}
  else {sa.failed++;if(sa.kind==4);else if(sa.kind)sa.wheel_state=2;else sa.badkey=sa.job;}
  sa.state=sa.show=sa.published=0;
 }
 if(modal)return;
 sa_record_find(scene);
 if(sa.wheel_bank&&!sa.wheel_state){
  sa.kind=1;sa.job=NOSLOT;sa.off=0;sa.bytes=0;sa.read_bank=sa.wheel_bank;
  sa_start();return;
 }
 u32 part=sa.capacity>=REC_BUF&&sdb.rec_buf?list_records():NOSLOT;
 if(part!=NOSLOT){
  u32 n=sdb.n_new-part;
  sa.kind=4;sa.job=part;sa.off=part*0x134;sa.bytes=(n<REC_GROUP?n:REC_GROUP)*0x134;sa.read_bank=sdb.rec_lba;
  sa_start();return;
 }
 sa_prime(scene);sa_neighbors(scene);
 u32 focus=sa_focus(),best=SA_DEMAND;
 if(focus<sdb.n_new&&sa.focus_key!=focus){
  for(u32 c=0;c<NSPR;c++)if(sdb.spr_off[focus*NSPR+c]!=~0u&&!sa_cached(c,focus)){sa_want(focus,3);break;}
 }
 for(u32 i=0;i<SA_DEMAND;i++){
  if(sa.wanted[i]==NOSLOT)continue;
  if(sa.need[i]==1&&(sa_cached(0,sa.wanted[i])||sa_wheel_source(sa.wanted[i],0))){sa.wanted[i]=NOSLOT;continue;}
  if(sa.clock-sa.seen[i]>3){sa.wanted[i]=NOSLOT;sa.discarded++;continue;}
  if(best==SA_DEMAND||sa.wanted[i]==focus||sa.rank[i]>sa.rank[best]||(sa.rank[i]==sa.rank[best]&&sa.seen[i]<sa.seen[best]))best=i;
  if(sa.wanted[i]==focus)break;LOOP_PAD();
 }
 if(best==SA_DEMAND){
  u32 page=sa_page_left();
  if(page){sa.kind=2;sa.off=page;sa.bytes=WC_PAGE;sa.read_bank=sa.wheel_bank;}
  else if(sa.record!=NOSLOT)sa.kind=3;
  else return;
  sa.job=NOSLOT;sa_start();return;
 }
 u32 k=sa.wanted[best];sa.wanted[best]=NOSLOT;
 sa.kind=0;sa.read_bank=sa.bank;
 if(sa.wheel_state==1&&sa.need[best]==1&&sa.index[k]!=~0u){
  sa.kind=2;sa.off=sa.index[k]&~(WC_PAGE-1);sa.bytes=WC_PAGE;sa.read_bank=sa.wheel_bank;
  if(!sa_page_left()&&sa_page_useful(scene,k)==1){u32 n=sa_wheel_record_bytes(k);if(n){sa.off=sa.index[k];sa.bytes=n;}}
 }else if(!sa_range(k,&sa.off,&sa.bytes)||sa.bytes>sa.capacity)return;
 sa.job=k;sa_start();
}
