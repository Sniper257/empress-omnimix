/* CUSTOMIZE PLAY SCENE on the host (32-bit): the menu and its art loader over the game's memory map, with real container
 * files. Arguments: a note container for each choice (0 = the game's own, the others skins), then --, then the
 * judgement containers, the first with the shorter header of explosion_packs.py. tools/release/test_scene_menu.py makes them. */
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
typedef unsigned char u8;typedef unsigned short u16;typedef unsigned int u32;typedef int s32;
#define LOOP_PAD() ((void)0)
#define I32(p) (*(s32 *)(p))
#include "menu_settings.h"
#include "songdb.h"
#define CS_NATIVE(at,type) ((type)native(at))
#define PV_CALL(at,type) ((type)native(at))
#define PV0(at) PV_CALL(at,u32 (*)(void))()
#define RM_ACTIVE(bit) ((skin.remod&(bit))!=0)
static void *native(u32 at);
skin_t skin;static struct event kept_event;static sdb_t sdb;static u32 on_disc;u32 vd_on_disc(void){return on_disc;}
#include "customize_render.c"
struct mm_control menu_control={1,MM_OPTIONS_INITIALIZER,{0}};
static struct cs_preferences menu_customize;
static struct {u32 dirty,skins,owner,saved;struct mm_options draft;} menu;
enum {MENU_DOWN=1,MENU_UP=2,MENU_OK=4,MENU_BACK=8,MENU_LEFT=16,MENU_RIGHT=32};
static u32 keys,shortcut,fs_type[2],fs_counters_enabled;
#define menu_navigation(s) ((s)?0u:keys)
#define menu_raw(s) 0u
#define menu_scheme(s) 1u
static u32 menu_shortcut(void){u32 k=shortcut;shortcut=0;return k;}
#define fs_word(a) (*(volatile u32 *)(unsigned long)(a))
#define fs_phase() fs_word(0x2ad534)
static char screen[4096];
static s32 fs_text_sized(const char *s,s32 c,s32 x,s32 y,s32 a,u32 step,s32 r,s32 l,const void *q,s32 f){assert(x>=0&&x+(s32)(strlen(s)*step)<=640&&step>=6);strcat(strcat(screen,s),"|");return 0;}
#define fs_text(s,c,x,y,a) fs_text_sized(s,c,x,y,a,10,0,2,0,0)
#define fs_ghost_text(...) 0
static u32 fs_font_ready(void){return 1;}
static void fs_word_position(u32 h,u32 s,u32 t,s32 *x,s32 *y){*x=*y=100;}
static int bn_position(u32 h,u32 s,u32 t,u32 n,s32 *x,s32 *y){*x=*y=100;return 1;}
static u32 fs_outside(u32 h,u32 s,u32 n,u32 c,s32 *x,u32 *step){return 1;}
static void menu_native_rect(const short *r,unsigned long long c,u32 a,s32 l){assert(r[0]>=0&&r[0]+r[2]<=640&&r[2]>0);}
static struct {s32 turn[2],bomb[2];u32 cover[2],filter,custom_cover;const struct custom_art_pack *custom_bomb[2];} ca;
static u32 ca_random(u32 n){return 1;}
static u32 ca_cover_resolve(u32 v){return v==36?5:v;}
static u32 ca_cover_id(u8 *hud,u32 s){return ca.custom_cover?ca.custom_cover:*(u32 *)(unsigned long)(0x281e00+ca.cover[s]*8+(hud[5]?0:4));}
#include "beam_show.inc"                                         /* customize_assets.c's, cut out by the test */
static void ca_show_effect(u32 side,u32 kind,u32 v){if(kind){ca.bomb[side]=v;ca.custom_bomb[side]=cs_pack(1,v-CUSTOM_BOMB_BASE);}else ca.turn[side]=v;}

/* files and heap */
static struct {u8 *b;u32 n;} files[80];static u32 nfiles;static s32 live;
static u32 fail_reads;
static s32 vd_pread(u32 lba,u32 off,u32 n,void *out){if(fail_reads)return -1;assert(lba<nfiles);if(off+n>files[lba].n)n=files[lba].n-off;memcpy(out,files[lba].b+off,n);return n;}
static void *asset_alloc(u32 n){live++;return malloc(n);}
static void asset_free(void *p){if(p)live--;free(p);}
static void asset_release(void *p){asset_free(p);}
static int asset_stream_chunk(u32 lba,u32 off,u32 packed,u8 *out,u32 raw,u32 keep){
 u8 ring[4096]={0},*in=files[lba].b+off,*end=in+packed;u32 w=0xfee,k=0,flags=0;if(fail_reads)return 0;
 while(k<raw){flags>>=1;if(!(flags&256)){if(in>=end)return 0;flags=*in++|0xff00;}
  if(flags&1){out[k++]=ring[w]=*in++;w=(w+1)&4095;}
  else{u32 a=*in++,v=*in++,n=(v&15)+3;a|=(v&240)<<4;for(u32 i=0;i<n&&k<raw;i++){u8 c=ring[(a+i)&4095];out[k++]=ring[w]=c;w=(w+1)&4095;}}
 }return in<=end;
}
/* 0x135860 as asset_register: the record of a container unpacked in one piece at entry[0] */
static void asset_register(u32 *entry){
 u8 *b=(u8 *)entry[0];u32 n=*(u16 *)(b+2);
 for(u32 i=0;i<n;i++)entry[4+i*4]=*(u16 *)(b+16+i*4)/2|(u32)*(u16 *)(b+18+i*4)/2<<16;
 entry[1]=n;entry[2]=*(u16 *)(b+4);entry[3]=*(u16 *)(b+6);entry[0x85]=(u32)b+*(u32 *)(b+8);entry[0x86]=(u32)b+*(u32 *)(b+12);
}
#define asset_preview_decode real_decode
#include "preview_decode.inc"                                    /* asset_memory.c's, cut out by the test */
#undef asset_preview_decode
static u32 sectors(u32 file){return (files[file].n+2047)>>11;}
static void container(u32 *entry,u32 file){u32 q[7]={0,0,0,0,file,sectors(file)};assert(real_decode(q,entry));}      /* the game's own load of a whole container */
static int asset_preview_decode(u32 *q,u32 *staged){return real_decode(q,staged);}

static u8 *play_preview_record;
#include "preview_artwork.h"
enum {PV_FADE=1,PV_PUSH,PV_PLAY,PV_RETURN,PV_DONE};
static struct pv_state {
 u32 phase,exit,armed,style,reload,quit_menu;struct cs_preferences cs_draft;struct mm_options display_draft;
 struct pv_skins skins,skins_was;u32 edit_mask,row,nav_held[2],nav_repeat[2],accept,hide;
 struct {u32 on,option[2];short cover[2];u8 visible[2];} peek;struct pv_art_state art;
} *pv;
static u32 arcade_frame_on;
#include "preview_artwork.c"
static void menu_close(u32 save){menu.saved=save;if(save){customize=menu_customize;cs_apply();}}
#define PLAY_PREVIEW_EDITOR_TEST
enum {MENU_EDGE,MENU_LINE,MENU_RULE,MENU_BAND};
#define menu_ink(part) (0x603060+(part))
static u32 menu_accent(void){return 3;}
#include "play_preview_editor.c"

static u32 queued[8],pending;
static void queue(u32 id,u32 a,u32 callback,u32 arg){
 u32 *entry=skin_word(id==109||id==146||id==183?SKIN_ENTRIES+id*16:0x500000+id*16);
 queued[0]=callback;queued[1]=arg;queued[2]=0;queued[4]=entry[1];queued[5]=entry[2];pending=1;fs_word(0x78af08)=1;
}
static u8 settings[0x100];
static u32 zero(void){return 0;}
static u8 *settings_of(void){return settings;}
static u32 style_of(u8 *p){return pv?pv->style:0;}
static u32 asset_of(u8 *p,u32 k){return k==0?1:0;}
static u32 idle(void){return !pending&&!fs_word(0x78af08);}
static u32 frame_object(void){return 0x2b9c50;}
static void *native(u32 at){
 switch(at){case 0x14d1c0:return queue;case 0x14cf70:return idle;case 0x205d50:return zero;case 0x1959a0:return style_of;case 0x196cb0:return asset_of;
 case 0x1310f0:case 0x131460:return frame_object;default:return settings_of;}
}
static u8 hud[0x2b0];
#define SLOT(i) (pa_entry(i))
static void frame(u32 k){
 keys=k;pv_art_tick();pv_editor_update();screen[0]=0;pv_editor_draw();
 if(pending){static u32 wait;if(++wait%3==0){assert(pv_art_queue(queued));pending=0;}}
 else fs_word(0x78af08)=0;
}
static void frames(u32 n,u32 k){while(n--)frame(k);}
static void press(u32 k){frame(k);frame(0);}
static void go(u32 row){for(u32 i=0;pv->row!=row;i++){assert(i<PR_ROWS);press(MENU_DOWN);}}
/* one of the note container's four sprites, as drawn: size and pixels with their colours */
static u32 *sprite(u32 *entry,u32 handle,u32 *w,u32 *h){
 u16 *r=(u16 *)entry[0x85]+(handle&0xffff)*4;u32 sheet=r[1]>>10,wide=(entry[4+sheet*4]&0xffff)*2,*out;*w=r[2];*h=r[3];
 out=malloc(*w**h*4+4);for(u32 y=0;y<*h;y++)for(u32 x=0;x<*w;x++)
  out[y**w+x]=((u32 *)entry[6+sheet*4])[((u8 *)entry[5+sheet*4])[((r[1]&1023)+y)*wide+r[0]+x]];
 return out;
}
static void same_notes(u32 choice,u32 file,u32 w){
 u32 fresh[0x8a]={0};container(fresh,file);
 for(u32 i=0;i<4;i++){u32 a,b,c,d,*drawn=(u32 *)(0x79d9f0+i*8),*p=sprite(SLOT(1),drawn[0],&a,&b),*q=sprite(fresh,skin.set->n[choice].hand[w][i],&c,&d);
  assert(a==c&&b==d&&!memcmp(p,q,a*b*4)&&drawn[1]==(a|b<<16));free(p);free(q);}
 asset_free((void *)fresh[0]);
}
static void load_scene(u32 w){                                    /* what PLAY loads: frame, notes, cover, judgement */
 memset((void *)0x34aa80,0,16*0x228);fs_word(0x2ad030)=5;
 u32 ids[5]={7,skin_note_cont[w],(w?147:110)+ca.cover[0],183,452};
 for(u32 i=0;i<5;i++)if(i==1||i==3)container(SLOT(i),skin_word(SKIN_ENTRIES+ids[i]*16)[1]);else{SLOT(i)[0]=(u32)asset_alloc(16);SLOT(i)[3]=414;}
 for(u32 i=0;i<5;i++)SLOT(i)[0x84]=ids[i];
 for(u32 i=0;i<4;i++){u32 *own=(u32 *)(0x79d9f0+i*8);own[0]=skin_word(skin_note_tab[w])[i];own[1]=((u32 *)SLOT(1)[0x85])[(own[0]&0xffff)*2+1];}   /* 0x1e6314 */
}
static void unload(void){pv_art_clear();for(u32 i=0;i<fs_word(0x2ad030);i++)if(SLOT(i)[0])asset_free((void *)SLOT(i)[0]);fs_word(0x2ad030)=0;}
static struct pv_state state;
static void open_menu(u32 style,u32 w){
 memset(&state,0,sizeof state);pv=&state;pv->phase=PV_PLAY;pv->style=style;hud[5]=!w;menu.saved=~0u;pv_editor_begin();
 load_scene(w);frames(3,0);assert(pv->art.attached==1&&pv->armed);
}

int main(int argc,char **argv){
 u32 notes=0,judges=0,*count=&notes;
 for(u32 at=0;at<1;at++){assert(mmap((void *)0x100000,0x6d0000,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_FIXED_NOREPLACE,-1,0)==(void *)0x100000);}
 for(int i=1;i<argc;i++){if(!strcmp(argv[i],"--")){count=&judges;continue;}FILE *f=fopen(argv[i],"rb");assert(f);fseek(f,0,SEEK_END);files[nfiles].n=ftell(f);rewind(f);
  files[nfiles].b=malloc(files[nfiles].n);assert(fread(files[nfiles].b,1,files[nfiles].n,f)==files[nfiles].n);fclose(f);nfiles++;++*count;}
 assert(notes>=3&&judges>=2);u32 cover_file=nfiles;files[nfiles++]=files[notes];
 fs_word(0x2ad5e8)=(u32)hud;fs_word(0x2ad534)=5;hud[9]=1;
 for(u32 i=0;i<36;i++){fs_word(0x281e00+i*8)=110+i;fs_word(0x281e04+i*8)=147+i;}
 for(u32 i=0;i<48;i++)fs_word(0x281610+i*4)=7;
 /* the launcher's table */
 struct skin_set set={notes,judges};note_choice_t n[80]={0};judge_choice_t j[80]={0};set.n=n;set.j=j;skin.set=&set;
 for(u32 k=0;k<notes;k++){u32 sprites=*(u16 *)files[k].b;(void)sprites;sprintf(n[k].name,"notes %u",k);sprintf(n[k].dir,"n%u",k);n[k].rows=6+k;
  u32 e[0x8a]={0};container(e,k);for(u32 w=0;w<2;w++){n[k].file[w][0]=k;n[k].file[w][1]=sectors(k);for(u32 i=0;i<4;i++)n[k].hand[w][i]=skin_note_cont[w]<<16|(k?e[3]-4+i:i);}
  asset_free((void *)e[0]);}
 n[2].file[1][1]=0;                                                /* not prepared for wide lanes */
 for(u32 k=0;k<judges;k++){sprintf(j[k].name,"judge %u",k);sprintf(j[k].dir,"j%u",k);j[k].step=k?0x10101010*k:0;j[k].file[0]=notes+k;j[k].file[1]=sectors(notes+k);for(u32 i=0;i<47;i++)j[k].hand[i]=183u<<16|(100+i);for(u32 i=0;i<12;i++)j[k].place[i]=k*16+i;}
 for(u32 i=0;i<50;i++)set.judge_tab[i]=183u<<16|i;
 struct {struct custom_art_catalog c;struct custom_art_pack p[12];} cat={{CUSTOM_ART_VERSION,{0,1,3,3,2,0,2,1}},{{4,900,9,0,0,"Bomb"},{1,901,1,0,0,"Cover A"},{2,902,1,0,0,"Cover B"},{9,903,1,0,0,"Cover C"},{1,911,1},{2,912,1},{9,913,1},{1,914,60,0,0,"Teal"},{10,915,60,0,0,"Flame"},{1,916,60},{10,917,60},{1,918,60}}};
 skin.custom_art=&cat.c;for(u32 id=100;id<920;id++){u32 *e=skin_word(0x500000+id*16);e[1]=cover_file;e[2]=sectors(cover_file);}
 cs_defaults(&customize);menu_customize=customize;
 skin_note_files(&set,0);skin_note_sprites(&skin,0);skin_judge_file(&set,0);skin_judge_sprites(&skin,0);
 u32 *note_entry=skin_word(SKIN_ENTRIES+109*16),*judge_entry=skin_word(SKIN_ENTRIES+183*16);

 for(u32 w=0;w<2;w++){
  /* the game's own notes to every skin and back round, each drawn as its own container draws it */
  open_menu(0,w);go(PR_NOTES);assert(strstr(screen,"NOTES 1/")&&strstr(screen,"NOTES 0|"));
  for(u32 k=1;k<=notes+1;k++){press(MENU_RIGHT);frames(40,0);u32 v=k%(notes+1),c=v==notes?1:v,f=c&&n[c].file[w][1]?c:0;assert(pv->skins.note==(s32)v&&set.note==c&&(v!=notes||strstr(screen,"|RANDOM")));same_notes(f,f,w);assert(skin.note_rows==n[c].rows);}
  /* quick presses load only the last */
  for(u32 k=1;k<notes;k++)press(MENU_RIGHT);frames(60,0);assert(set.note==notes-1);if(n[notes-1].file[w][1])same_notes(notes-1,notes-1,w);
  /* cancelled: the launcher's choice again */
  shortcut=2;frame(0);assert(pv->exit&&!pv->accept);frames(20,0);assert(pv_art_idle());unload();pv_editor_adopt();
  assert(set.note==0&&note_entry[1]==0&&skin.skin_first[0]==0xffff&&menu.saved==0);
 }
 /* judgement, lane cover and explosion, saved */
 open_menu(0,0);go(PR_JUDGE);press(MENU_RIGHT);frames(40,0);assert(set.judge==1&&judge_entry[1]==notes+1&&*skin_word(SKIN_JUDGE_TAB+8)==(183u<<16|101)&&skin.combo_step==0x10101010);
 go(PR_COVER);fs_word(0x7a32b0)=0;*(u8 *)0x2ad564=0;frame(0);assert(fs_word(0x7a32b0)==2&&*(u8 *)0x2ad564==1&&*(short *)0x2ad560==160);
 press(MENU_LEFT);assert(pv->skins.cover==39);frames(40,0);assert(ca.custom_cover==913&&strstr(screen,"COVER C")&&strstr(screen,"40/40"));
 press(MENU_LEFT);frames(40,0);assert(ca.custom_cover==912);
 go(PR_BOMB);assert(fs_word(0x7a32b0)==0&&*(u8 *)0x2ad564==0);press(MENU_LEFT);frames(40,0);assert(ca.custom_bomb[0]&&ca.custom_bomb[0]->fid==900);
 go(PR_BEAM);assert(strstr(screen,"KEYBEAMS 1/4")&&strstr(screen,"EMPRESS")&&!beam_art[0][0].animation);
 u32 records=fs_word(0x2ad030);press(MENU_RIGHT);frames(40,0);assert(beam_art[0][0].animation==914u<<16&&beam_art[1][2].animation==(914u<<16|2)&&beam_art[0][1].width==65&&beam_art[0][0].height==100&&strstr(screen,"TEAL"));
 press(MENU_RIGHT);press(MENU_RIGHT);frames(40,0);assert(pv->skins.beam==3&&beam_art[0][0].animation==914u<<16&&strstr(screen,"|RANDOM"));
 press(MENU_RIGHT);frames(40,0);assert(!pv->skins.beam&&!beam_art[0][1].animation);
 press(MENU_LEFT);press(MENU_LEFT);frames(40,0);assert(beam_art[0][1].animation==(915u<<16|1)&&fs_word(0x2ad030)==records+1);      /* one record for all of them */
 /* its lengths: the arcade's own short one, the whole one lower where it has none, a failed load */
 go(PR_BEAMLEN);assert(strstr(screen,"NORMAL"));
 press(MENU_RIGHT);frames(40,0);assert(beam_art[1][1].animation==(917u<<16|1)&&beam_art[1][1].height==100&&!beam_art[1][1].dy&&skin.field[0].beam_zoom==80&&strstr(screen,"|SHORT"));
 press(MENU_RIGHT);frames(40,0);assert(beam_art[0][0].animation==915u<<16&&beam_art[0][0].height==33&&beam_art[0][0].dy==171&&strstr(screen,"VERY SHORT")&&fs_word(0x2ad030)==records+1);
 fail_reads=1;press(MENU_LEFT);frames(40,0);assert(beam_art[0][0].animation==915u<<16&&cs_beam_length(0)==2&&pv->art.error);fail_reads=0;
 press(MENU_RIGHT);frames(40,0);assert(beam_art[0][0].animation==915u<<16&&beam_art[0][0].height==100&&skin.field[1].beam_zoom==100);
 go(PR_NOTES);press(MENU_RIGHT);shortcut=1;frame(0);                /* saved before it has loaded */
 for(u32 i=0;!pv_art_idle();i++){assert(i<60);frame(0);}
 assert(pv->exit&&pv->accept);unload();pv_editor_adopt();
 assert(menu.saved==1&&menu.skins&&set.note==1&&set.judge==1&&skin.cover_pack==2&&skin.cover_fid[0]==912&&skin.cover_fid[1]==902&&skin.beam_pack==10&&skin.beam_fid==915&&note_entry[1]==1&&menu_customize.art[0][1]==CUSTOM_BOMB_BASE+4&&menu_customize.art[0][2]==-1);
 /* open again: the saved choices; back to a cover of the game's; a failed load keeps what is on screen */
 open_menu(0,0);assert(pv->skins.cover==38&&pv->skins.note==1&&pv->skins.beam==2);
 go(PR_COVER);for(u32 i=0;i<3;i++)press(MENU_LEFT);frames(40,0);assert(pv->skins.cover==35&&!ca.custom_cover&&ca.cover[0]==35);
 fail_reads=1;go(PR_NOTES);press(MENU_RIGHT);frames(40,0);assert(pv->skins.note==1&&set.note==1&&pv->art.error&&strstr(screen,"NOT LOADED"));
 go(PR_JUDGE);press(MENU_RIGHT);frames(40,0);assert(pv->skins.judge==1&&judge_entry[1]==notes+1);fail_reads=0;
 /* a scene reload in the middle of a change keeps the change */
 go(PR_NOTES);press(MENU_RIGHT);go(PR_LAYOUT);press(MENU_RIGHT);assert(pv->reload);for(u32 i=0;!pv_art_idle();i++){assert(i<60);frame(0);}
 unload();pv_editor_reload();pv->reload=pv->armed=0;load_scene(0);frames(5,0);assert(set.note==2);same_notes(2,2,0);
 /* held through the long list: a second of steps, then faster */
 go(PR_COVER);s32 from=pv->skins.cover;frames(24+60,MENU_RIGHT);assert(pv->skins.cover!=from);frames(5,0);
 shortcut=1;frame(0);for(u32 i=0;!pv_art_idle();i++){assert(i<60);frame(0);}unload();pv_editor_adopt();
 /* every row draws inside the screen in every style */
 for(u32 s=0;s<=5;s++){hud[0]=s;open_menu(s==3?2:s,0);for(u32 i=0;i<PR_ROWS;i++)press(MENU_DOWN);shortcut=2;frame(0);frames(20,0);unload();pv_editor_adopt();}
 assert(live==0);
 puts("scene menu: ok");{   /* on a disc, brightness and length are kept with the event's state */
        const struct cs_preferences was=customize;struct cs_preferences chosen=was;
        chosen.value[0][0]=3;chosen.value[1][0]=17;chosen.value[0][1]=20;chosen.value[1][1]=-1;
        sdb.event=&kept_event;on_disc=1;cs_kept();assert(!memcmp(&customize,&was,sizeof was));
        cs_keep(&chosen);cs_kept();assert(!memcmp(&customize,&chosen,sizeof chosen));
        customize=was;on_disc=0;cs_kept();assert(!memcmp(&customize,&was,sizeof was));
    }
    return 0;
}
