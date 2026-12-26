/* Artwork of CUSTOMIZE PLAY SCENE (overlay). Containers are loaded by the game's graphics worker into `staged` and
 * put into the scene's records between frames, after the previous frame's DMA. */
#ifndef PV_ART_TEST
#define pa_entries ((u32 *)0x34aa80)
#define pa_count (*(u32 *)0x2ad030)
#define pa_idle_native() PV0(0x14cf70)
#define pa_hud() (*(u8 **)0x2ad5e8)
#endif
#define PA_NONE 16u
static u32 *pa_entry(u32 n){return pa_entries+n*(0x228/4);}
static void pa_zero(u32 *p,u32 words){for(u32 i=0;i<words;i++){p[i]=0;LOOP_PAD();}}
static void pa_barrier(void){
#ifdef __mips__
 __asm__ volatile("sync":::"memory");
#else
 __asm__ volatile("":::"memory");
#endif
}
static u32 pa_width(void){return pa_hud()[5]?0:1;}          /* the scene's lanes: 0 narrow, 1 wide */
static u32 pa_find(u32 id){
 for(u32 i=0;i<pa_count&&i<PA_NONE;i++){LOOP_PAD();if(pa_entry(i)[0]&&pa_entry(i)[0x84]==id)return i;}return PA_NONE;
}
static s32 *pa_choice(u32 job){
 return job==PA_COVER?&pv->skins.cover:job==PA_FRAME?&pv->cs_draft.frame:job==PA_NOTES?&pv->skins.note:job==PA_JUDGE?&pv->skins.judge:job==PA_BEAM?&pv->skins.beam:&pv->cs_draft.art[job-PA_BOMB][1];
}

/* Lane cover choices, one for both players: the game's 0-35, RANDOM, then the launcher's covers */
#define PC_RANDOM 36u
static const struct custom_art_pack *pc_pack(u32 v){
 const struct custom_art_catalog *c=skin.custom_art;
 return v>PC_RANDOM&&c&&c->version==CUSTOM_ART_VERSION&&v-PC_RANDOM-1<c->count[2]?c->packs+c->count[0]+c->count[1]+v-PC_RANDOM-1:0;
}
static u32 pc_count(void){const struct custom_art_catalog *c=skin.custom_art;return PC_RANDOM+1+(c&&c->version==CUSTOM_ART_VERSION?c->count[2]:0);}
static u32 pc_container(u32 v){
 if(v<PC_RANDOM)return *(u32 *)(unsigned long)(0x281e00+v*8+pa_width()*4);
 const struct custom_art_pack *p=pc_pack(v);if(p&&!pa_width())p=cs_pack(3,p->id);return p?p->fid:0;
}
static u32 pc_shown(u32 id){return ca.custom_cover?id==ca.custom_cover:id==ca_cover_id(pa_hud(),0)||id==ca_cover_id(pa_hud(),1);}
static void pc_show(u32 v){
 u8 *hud=pa_hud();ca.custom_cover=v>PC_RANDOM?pc_container(v):0;if(v>PC_RANDOM)return;
 ca.cover[0]=ca.cover[1]=hud[12]=v;hud[13]=v==10||v==12;*(u32 *)(hud+0x228)=pc_container(v)<<16;
}

/* Lane beam choices, one for both players: 0 EMPRESS's own, then the launcher's */
static u32 pb_count(void){const struct custom_art_catalog *c=skin.custom_art;return 1+(c&&c->version==CUSTOM_ART_VERSION?c->count[LANE_BEAM_KIND]:0);}
static const struct custom_art_pack *pb_pack(u32 v){
 const struct custom_art_catalog *c=skin.custom_art;if(!v||v>=pb_count())return 0;
 for(u32 k=0;k<LANE_BEAM_KIND;k++){LOOP_PAD();v+=c->count[k];}return c->packs+v-1;
}

static u32 pn_hand(u32 i){return skin.set->n[pv->art.want[PA_NOTES]].hand[pa_width()][i]&0xffff;}
/* A note skin differs from the others in the last sheet of the note container and its four sprites' places in it, so
 * only those are read. The scene is loaded with some skin's container (pv_skins_use), which has the sheet. */
enum {PN_SHEET,PN_SIZE,PN_RECT};
static u32 pn_load(u32 *q,u32 *out,const u32 *entry){
 u32 h[2+2*33],n=entry[1],at,meta;u8 *base,*sheet=0;const u32 *live=(const u32 *)(unsigned long)entry[0];
 if(n<1||n>32||vd_pread(q[4],0,16+n*8,h)!=(s32)(16+n*8)||h[0]!=(n<<16|(16+n*8)))return 0;
 meta=h[2];if(meta<36||meta>65536||!(base=asset_alloc(meta)))return 0;
 at=16+n*8;
 if(asset_stream_chunk(q[4],at,h[3],base,meta,meta)&&*(u32 *)base==live[0]&&*(u32 *)(base+4)==live[1]&&*(u32 *)(base+8)==live[2]){
  u32 size=*(u32 *)(base+12+n*4),raw=1024+(size&0xffff)*(size>>16),ok=h[n*2+2]==raw;
  for(u32 i=0;i<4;i++){LOOP_PAD();
   const u32 *rect=(const u32 *)(base+live[2]+pn_hand(i)*8);
   out[PN_RECT+i*2]=rect[0];out[PN_RECT+i*2+1]=rect[1];if(rect[0]>>26!=n-1)ok=0;
  }
  for(u32 i=0;i<n;i++){LOOP_PAD();at+=h[3+i*2];}
  if(ok&&(sheet=asset_alloc(raw))&&!asset_stream_chunk(q[4],at,h[n*2+3],sheet,raw,raw)){asset_free(sheet);sheet=0;}
  out[PN_SIZE]=size;
 }
 asset_free(base);out[PN_SHEET]=(u32)(unsigned long)sheet;return sheet!=0;
}
static void pn_show(u32 *entry,const u32 *in){
 u32 last=entry[1]-1,sheet=in[PN_SHEET],size=in[PN_SIZE],*rects=(u32 *)(unsigned long)entry[0x85];
 for(u32 i=0;i<4;i++){LOOP_PAD();u32 *r=rects+pn_hand(i)*2;r[0]=in[PN_RECT+i*2];r[1]=in[PN_RECT+i*2+1];}
 entry[4+last*4]=(size&0xffff)>>1|(size>>17)<<16;
 entry[5+last*4]=sheet+1024;entry[6+last*4]=entry[7+last*4]=sheet;
 if(pv->art.sheet)asset_free((void *)(unsigned long)pv->art.sheet);
 pv->art.sheet=sheet;
}

/* PLAY draws its notes from its own copy of the sprite table, {handle, s16 width, height}, made as a play starts (0x1e6314) */
static void pn_draw(void){
 const u32 *entry=pa_entry(pv->art.slot[PA_NOTES]),*tab=skin_word(skin_note_tab[pa_width()]);
 for(u32 i=0;i<4;i++){LOOP_PAD();u32 *own=(u32 *)(unsigned long)(0x79d9f0+i*8);
  own[0]=tab[i];own[1]=((const u32 *)(unsigned long)entry[0x85])[(tab[i]&0xffff)*2+1];}
}

static void pa_drop(void){
 struct pv_art_state *a=&pv->art;
 if(a->staged[0]){if(a->owner==PA_NOTES)asset_free((void *)(unsigned long)a->staged[0]);else asset_release((void *)(unsigned long)a->staged[0]);}
 a->staged[0]=0;
}
static void pv_art_init(void){pa_zero((u32 *)&pv->art,sizeof pv->art/4);}
/* The scene's containers are unloaded next; the request has been drained (pv_art_idle) */
static void pv_art_clear(void){
 pa_drop();if(pv->art.sheet)asset_free((void *)(unsigned long)pv->art.sheet);pv_art_init();
}
#include "preview_frame.c"
/* Leaving waits for the request, and saving for every choice to be on screen or refused */
static int pv_art_idle(void){
 struct pv_art_state *a=&pv->art;if(a->state!=PA_IDLE)return 0;
 if(a->attached==1&&pv->exit&&pv->accept&&!pv->reload&&!a->finished)
  for(u32 j=0;j<PA_JOBS;j++){LOOP_PAD();if(a->shown[j]!=*pa_choice(j))return 0;}
 return 1;
}
static u32 pa_mask(void){return pv->style==0?1:pv->style==1?2:cs_dp()?1:3;}
/* the container of a job's choice; 0: nothing to load */
static u32 pa_container(u32 job){
 u32 v=pv->art.want[job];
 if(job==PA_COVER)return pc_container(v);
 if(job==PA_FRAME)return pf_id(v);
 if(job==PA_JUDGE)return SKIN_JUDGE_CONT;
 if(job==PA_NOTES)return v&&skin.set->n[v].file[pa_width()][1]?skin_note_cont[pa_width()]:0;
 const struct custom_art_pack *p=job==PA_BEAM?pb_pack(v):cs_pack(1,v-CUSTOM_BOMB_BASE);return p?p->fid:0;
}
/* a record of its own for art the scene was loaded without */
static u32 pa_append(void){
 if(pa_count>=PA_NONE)return PA_NONE;
 u32 k=pa_count;pa_zero(pa_entry(k),0x228/4);pa_entry(k)[0x84]=0xffff;pa_count=k+1;return k;
}
/* the record a loaded container goes into: its own, or one nothing on screen uses */
static u32 pa_target(u32 job){
 struct pv_art_state *a=&pv->art;
 if(job==PA_COVER){
  for(u32 i=0;i<a->covers;i++){LOOP_PAD();if(!pc_shown(pa_entry(a->cover[i])[0x84]))return a->cover[i];}
  return a->covers?a->cover[0]:PA_NONE;
 }
 if(job==PA_BEAM&&a->slot[job]==PA_NONE)a->slot[job]=pa_append();
 if(job<PA_BOMB)return a->slot[job];
 u32 peer=pa_mask()==3&&ca.custom_bomb[(job-PA_BOMB)^1]?ca.custom_bomb[(job-PA_BOMB)^1]->fid:0;
 for(u32 i=0;i<2;i++){LOOP_PAD();
  u32 k=a->slot[PA_BOMB+i];
  if(k==PA_NONE)k=a->slot[PA_BOMB+i]=pa_append();
  if(k!=PA_NONE&&(!peer||pa_entry(k)[0x84]!=peer))return k;
 }
 return PA_NONE;
}
static int pa_attach(void){
 struct pv_art_state *a=&pv->art;u32 first=pa_width()?147:110;
 for(u32 j=0;j<PA_JOBS;j++){LOOP_PAD();a->shown[j]=*pa_choice(j);a->want[j]=a->shown[j];a->slot[j]=PA_NONE;}
 if(pa_count>PA_NONE)return 0;
 a->want[PA_FRAME]=pa_hud()[9];
 a->slot[PA_FRAME]=pa_find(pf_id(a->want[PA_FRAME]));
 a->slot[PA_NOTES]=pa_find(skin_note_cont[pa_width()]);a->slot[PA_JUDGE]=pa_find(SKIN_JUDGE_CONT);
 {u32 id=pa_container(PA_BEAM);if(id)a->slot[PA_BEAM]=pa_find(id);}
 for(u32 s=0;s<2;s++){LOOP_PAD();u32 id=pa_container(PA_BOMB+s);if(id&&!(s&&a->slot[PA_BOMB]==pa_find(id)))a->slot[PA_BOMB+s]=pa_find(id);}
 for(u32 i=0;i<pa_count;i++){LOOP_PAD();u32 id=pa_entry(i)[0x84];
  if(pa_entry(i)[0]&&a->covers<3&&((id>=first&&id<first+36)||id==ca.custom_cover))a->cover[a->covers++]=i;}
 return 1;
}
static void pa_show(u32 job){
 struct pv_art_state *a=&pv->art;u32 v=a->want[job];
 if(job==PA_COVER)pc_show(v);
 else if(job==PA_NOTES){skin_note_sprites(&skin,v);if(a->slot[job]!=PA_NONE)pn_draw();cs_apply();}
 else if(job==PA_JUDGE)skin_judge_sprites(&skin,v);
 else if(job==PA_BEAM)ca_beam_show(pa_container(job));
 else if(job>=PA_BOMB)ca_show_effect(job-PA_BOMB,1,v);
 a->shown[job]=*pa_choice(job);if(job==PA_BOMB&&cs_dp())a->shown[PA_BOMB+1]=*pa_choice(PA_BOMB+1);
}
/* A choice that did not load goes back to the one on screen, and the editor stays open */
static void pa_failed(u32 job){
 struct pv_art_state *a=&pv->art;
 a->error=120;*pa_choice(job)=a->shown[job];a->delay[job]=0;a->want[job]=a->shown[job];
 if(job==PA_FRAME&&pa_hud())a->want[job]=pa_hud()[9];
 if(job==PA_JUDGE)skin_judge_file(skin.set,a->shown[job]);
 if(pv->exit&&pv->accept)pv->exit=pv->accept=0;
}
/* The draft's choice for `job` changed */
static void pv_art_change(u32 job){
 struct pv_art_state *a=&pv->art;u32 v=*pa_choice(job);
 if(a->attached!=1){pa_failed(job);return;}
 a->serial[job]++;a->error=0;a->delay[job]=8;
 if(job==PA_COVER)v=ca_cover_resolve(v);
 if(job==PA_FRAME){
  if(v==7){v=ca_random(7);if(v==6)v=0;}
  if(pa_hud()[9]==6||v==6||arcade_frame_on||FRAME_FITS(skin.frame_pack,*(s32 *)pa_hud())){pv->reload=1;return;}
  if(a->slot[job]==PA_NONE||!pf_reserve()){pa_failed(job);return;}
 }
 a->want[job]=v;
}
/* The game's graphics worker, for this overlay's request only */
static __attribute__((noinline)) int pv_art_queue(u32 *q){
 if(!pv||q[0]!=0x1359d0||q[1]!=(u32)(unsigned long)pv->art.staged||pv->art.state!=PA_LOADING)return 0;
 struct pv_art_state *a=&pv->art;
 u32 ok=a->owner==PA_NOTES?pn_load(q,a->staged,pa_entry(a->slot[PA_NOTES])):(u32)asset_preview_decode(q,a->staged);
 pa_barrier();a->state=ok?PA_LOADED:PA_FAILED;return 1;
}
static void pa_take_up(u32 job){
 struct pv_art_state *a=&pv->art;
 if(job==PA_NOTES){pn_show(pa_entry(a->slot[job]),a->staged);a->staged[0]=0;pa_show(job);return;}
 u32 k=pa_target(job);if(k==PA_NONE){pa_failed(job);return;}
 u32 *p=pa_entry(k),old=p[0],own[3]={p[0x87],p[0x88],p[0x89]};
 mm_copy(p,a->staged,0x228);a->staged[0]=0;
 if(job==PA_FRAME||job==PA_JUDGE)mm_copy(p+0x87,own,sizeof own);
 if(job==PA_FRAME){pf_show();a->shown[job]=*pa_choice(job);}else pa_show(job);
 if(old)asset_release((void *)(unsigned long)old);
}
static void pv_art_tick(void){
 struct pv_art_state *a=&pv->art;
 u32 saving=pv->exit&&pv->accept&&!pv->reload&&!a->finished,closing=(pv->exit&&!pv->accept)||pv->reload||a->finished;
 if(a->error)a->error--;
 if(!a->attached){
  if(closing||fs_phase()!=5||!pa_idle_native())return;
  a->attached=pa_attach()?1:2;if(a->attached==2)a->error=120;
 }
 if(a->attached!=1)return;
 if(a->state!=PA_IDLE){
  /* loaded is not yet dequeued: the worker may still be in this overlay */
  if(a->state==PA_LOADING||!pa_idle_native())return;
  pa_barrier();u32 job=a->owner,current=!closing&&a->serial[job]==a->sequence;
  if(current){if(a->state==PA_LOADED)pa_take_up(job);else pa_failed(job);}
  pa_drop();a->state=PA_IDLE;
 }
 if(closing||fs_phase()!=5)return;
 for(u32 j=0;j<PA_JOBS;j++){LOOP_PAD();if(saving)a->delay[j]=0;else if(a->delay[j])a->delay[j]--;}
 for(u32 i=0;i<PA_JOBS;i++){LOOP_PAD();u32 job=(a->turn+i)%PA_JOBS;
  if(a->delay[job]||a->shown[job]==*pa_choice(job))continue;
  if(job>=PA_BOMB&&!(pa_mask()>>(job-PA_BOMB)&1)){a->shown[job]=*pa_choice(job);continue;}
  u32 id=pa_container(job);
  if(!id||((job==PA_COVER||job>=PA_BEAM)&&pa_find(id)!=PA_NONE)){
   if(!id&&job==PA_COVER)pa_failed(job);else pa_show(job);continue;
  }
  if(!pa_idle_native())return;
  if(pa_target(job)==PA_NONE){pa_failed(job);continue;}
  if(job==PA_NOTES)skin_note_files(skin.set,a->want[job]);
  if(job==PA_JUDGE)skin_judge_file(skin.set,a->want[job]);
  pa_zero(a->staged,0x228/4);a->staged[0x84]=id;a->owner=job;a->sequence=a->serial[job];a->turn=job+1;
  pa_barrier();a->state=PA_LOADING;
  PV_CALL(0x14d1c0,void (*)(u32,u32,u32,u32))(id,0,0x1359d0,(u32)(unsigned long)a->staged);return;
 }
}
