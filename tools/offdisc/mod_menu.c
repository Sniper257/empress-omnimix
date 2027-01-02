/* Song-select-only modal. No controller polls/history edits or PLAY callbacks.
 * Native select update is held at its action boundary; draw remains native. */
#ifndef RM_ACTIVE
#define RM_ACTIVE(bit) 0                /* host tests: no ReMOD */
#endif
#ifndef accurate
#define accurate() 0
#define gone(what) 0
#endif
#include "menu_settings.h"
struct mm_control menu_control={1,MM_OPTIONS_INITIALIZER,{0}};
#if !defined(MOD_MENU_TEST) || defined(CUSTOMIZE_MENU_TEST)
static struct cs_preferences menu_customize;
#endif
#include "native_modifiers.c"
#ifndef MOD_MENU_TEST
extern unsigned long long menu_update_body(FS_ARGS),menu_draw_body(FS_ARGS);
extern s32 vd_config_load(const char *,char *,u8 *),vd_config_commit(const char *,const char *,u32,u8 *);
#define menu_raw(s) (*(volatile u16 *)(unsigned long)(0x724c8a+(s)*0x1c0))
#define menu_scheme(s) fs_word(0x724c9c+(s)*0x1c0)
#define menu_system() (((u8 *(*)(void))0x1686e0)())
#define menu_get_timing(p) (((s32 (*)(u8 *))0x16a3c0)(p))
#define menu_set_timing(p,v) (((void (*)(u8 *,s32))0x16a3d0)(p,v))
#define menu_option_timing(v) (((void (*)(s32))0x1cb450)(v))
#define menu_native_rect ((void (*)(const short *,unsigned long long,u32,s32))0x137ec0)
#endif
/* CUSTOMIZE PLAY SCENE: play_preview.c */
#if (defined(__mips__) && (defined(USB_HID) || defined(PLAY_PREVIEW))) || defined(MOD_MENU_TEST)
#define MENU_PREVIEW_ROW 1
#else
#define MENU_PREVIEW_ROW 0
#endif
/* MENU_LOOKS: all there is in SIRIUS as a PS2 game */
enum {MENU_ROOT,MENU_GAME,MENU_FHS,MENU_PLAYER,MENU_LANE,MENU_PATTERN,MENU_BIND,MENU_LOOKS};
enum {LOOKS_LANE,LOOKS_BEAM,LOOKS_USB,LOOKS_SAVE,LOOKS_ROWS};
#define MENU_HOME (skin.home_game?MENU_LOOKS:MENU_ROOT)
static struct {u32 active,owner,row,page,release,armed,repeat,held,edit,seeded,native_seeded,dirty,skins,fhs_attempt,field,capture,cap_count,cap_keys,timing_dirty;u8 seq[7];u8 *scene;struct mm_options draft;struct nm_state native;s32 error;u32 nav_seen[2],hot_held;} menu;
#include "lane_options.c"
static int menu_eligible(u8 *scene)
{
    if(!scene || !MS_STATE || fs_word(0x2ad5e8) || I32(scene+0x2c)!=3)return 0;
    s32 phase=I32(MS_STATE+0x3c);
    return (phase==1 || phase==3) && (!fs_word(0x78af08)
#ifdef SPR_ASYNC
      || sa_owned_queue()
#endif
    );
}
static void menu_apply(void)
{
    gauge_shift_enabled=mm_any_gas(&menu_control.options);fast_slow_enabled=!RM_ACTIVE(RM_ON); /* ReMOD draws its own */
    fs_type[0]=menu_control.options.type[0];fs_type[1]=menu_control.options.type[1];
    fs_counters_enabled=mm_any_counters(&menu_control.options);
}
/* ReMOD's DETAIL OPTION turns the game's own offset off (0x1e7c3c) and applies the same byte itself, one for both
 * players: 1/20 a step up to 5.00, where the game's is 1/10 up to 5.0. The page for it stays so in ACCURACY MODE (launcher/main.c). */
#define MENU_TIMING_REMOD (RM_ACTIVE(RM_DETAIL)||accurate())
static s32 menu_timing_clamp(s32 v){s32 most=MENU_TIMING_REMOD?100:50;return v>most?most:v<-most?-most:v;}
static s32 menu_timing(const struct mm_options *p,u32 side){return mm_timing(p,MENU_TIMING_REMOD?0:side);}
static void menu_timing_text(char *line,s32 v){
 unsigned n=0,value=(v<0?-v:v)*(MENU_TIMING_REMOD?5:10);
 mm_append(line,79,&n,"ADJUSTMENT TIMING: ",19);mm_append(line,79,&n,v<0?"-":"+",1);
 mm_number(line,79,&n,value/100);mm_append(line,79,&n,".",1);mm_number(line,79,&n,value/10%10);
 if(MENU_TIMING_REMOD)mm_number(line,79,&n,value%10);
}
/* One-time config precedence AFTER native startup LOAD. Later native Options
 * changes are read on opening and can be committed here; no second offset. */
static void menu_seed(void)
{
    if(menu.seeded)return;u8 *system=menu_system();if(!system)return;
    if(menu_control.options.timing==MM_TIMING_UNSET){menu_control.options.timing=menu_timing_clamp((signed char)menu_get_timing(system));menu.dirty=1;}
    else {menu_set_timing(system,menu_control.options.timing);menu_option_timing(menu_control.options.timing);}
    mm_players(&menu_control.options);menu_apply();menu.seeded=1;
}
/* Only retail1e7720's offset lookup is replaced. Native clocks, +10 bias,
 * 0.1 conversion, windows and F/S signed hit deltas stay native. */
static s32 note_timing(s32 v){return accurate()?v/2:v;}        /* in the game's steps */
unsigned long long player_note_timing(FS_ARGS){
 u32 node=(u32)b,side;if(!menu.seeded||node<0x100000||node>0x2000000-32)return (unsigned long long)note_timing((signed char)menu_get_timing((u8 *)(unsigned long)a));
 side=*(u8 *)(unsigned long)(node+10);if(side>1)return (unsigned long long)note_timing((signed char)menu_get_timing((u8 *)(unsigned long)a));
 return (unsigned long long)(long long)note_timing(mm_timing(&menu_control.options,fs_dp()?0:side));
}
static void menu_sync_timing(void){
 if(menu.active)return;u8 *system=menu_system();if(!system)return;s32 v=(signed char)menu_get_timing(system);
 if(v==menu_timing_clamp(v)&&v!=menu_control.options.timing){menu_control.options.timing=v;menu.dirty=menu.timing_dirty=1;menu.fhs_attempt=0;}
}
#define MENU_DOWN 1u
#define MENU_UP 2u
#define MENU_OK 4u
#define MENU_BACK 8u
#define MENU_LEFT 16u
#define MENU_RIGHT 32u
#define MENU_PAD(s) (menu_scheme(s)==1||menu_scheme(s)==4)
/* MENU_LOOKS: a pad's directions, circle and cross; or the turntable, the white and the black keys */
static __attribute__((noinline)) u32 menu_looks_navigation(u32 side)
{
    static const struct{u16 bit;u8 pad,to;} key[]={{0x4000,1,MENU_DOWN},{0x1000,1,MENU_UP},{0x8000,1,MENU_LEFT},{0x2000,1,MENU_RIGHT},{0x20,1,MENU_OK},{0x40,1,MENU_BACK},
     {0x80,0,MENU_DOWN},{0x100,0,MENU_UP},{0x55,0,MENU_OK},{0x2a,0,MENU_BACK}};
    u32 pad=MENU_PAD(side),held=pad?menu_raw(side):fs_word(0x724cec+side*0x1c0)|fs_word(0x724cf0+side*0x1c0),b=0;
    for(u32 i=0;i<sizeof key/sizeof *key;i++){LOOP_PAD();if(key[i].pad==pad&&(held&key[i].bit))b|=key[i].to;}
    return b;
}
static u32 menu_navigation(u32 side)
{
    if(menu.page==MENU_LOOKS||(menu.page==MENU_BIND&&MENU_HOME==MENU_LOOKS))return menu_looks_navigation(side);
    u32 raw_mask=menu_raw(side),key_mask=fs_keys(side),b=0;
    if(MENU_PAD(side)){
        if(raw_mask&0x4000)b|=MENU_DOWN;if(raw_mask&0x1000)b|=MENU_UP;
        if(raw_mask&0x20)b|=MENU_OK;if(raw_mask&0x80)b|=MENU_BACK;
        if(raw_mask&0x8000)b|=MENU_LEFT;if(raw_mask&0x2000)b|=MENU_RIGHT;
    }else if(menu_scheme(side)==3){
        if(raw_mask&0x80)b|=MENU_DOWN;if(raw_mask&4)b|=MENU_UP;if(raw_mask&0x20)b|=MENU_OK;
    }else{
        if(key_mask&1)b|=MENU_DOWN;if(key_mask&2)b|=MENU_UP;if(key_mask&32)b|=MENU_OK;
    }return b;
}
static u32 menu_release_keys(void)
{
    u32 s=menu.owner,held=fs_keys(s)&127;
    if(fs_dp())held|=fs_keys(1)&127;
    held|=(menu_raw(0)|menu_raw(1))&0x900; /* START/SELECT, not KOC's permanent ID bits */
    held|=menu_navigation(s);return held;
}
/* One press, from either physical/logical player, in every modal page. */
static __attribute__((noinline)) u32 menu_shortcut(void){
    u32 held=(menu_raw(0)|menu_raw(1))&0x900,press=held&~menu.hot_held;
    menu.hot_held=held;return press&0x100?2:press&0x800?1:0;
}
#ifndef MOD_MENU_TEST
/* The launcher's own settings CUSTOMIZE PLAY SCENE changed (menu.skins): one note skin, judgement, lane cover and lane beam, and
 * an explosion pack when both players have the same */
static const char *const menu_skin_keys[5]={"noteskin","judgeskin","coverpack","bombpack","beampack"};
static int menu_skin_line(char *out,unsigned cap,unsigned *n,u32 key,const char *dir,u32 number){
 return mm_append(out,cap,n,menu_skin_keys[key],mm_length(menu_skin_keys[key]))||mm_append(out,cap,n," ",1)||
  (dir?mm_append(out,cap,n,dir,mm_length(dir)):mm_number(out,cap,n,number))||mm_append(out,cap,n,"\n",1);
}
static int menu_skin_emit(char *out,unsigned cap){
 unsigned n=0;const struct skin_set *t=skin.set;int bomb=menu_customize.art[0][1],bad=0;
 if(t&&t->note)bad|=menu_skin_line(out,cap,&n,0,t->n[t->note].dir,0);
 if(t&&t->judge)bad|=menu_skin_line(out,cap,&n,1,t->j[t->judge].dir,0);
 if(skin.cover_pack)bad|=menu_skin_line(out,cap,&n,2,0,skin.cover_pack);
 if(skin.beam_pack)bad|=menu_skin_line(out,cap,&n,4,0,skin.beam_pack);
 if(bomb>(int)CUSTOM_BOMB_BASE&&bomb==menu_customize.art[1][1])bad|=menu_skin_line(out,cap,&n,3,0,bomb-CUSTOM_BOMB_BASE);
 return bad?-1:(int)n;
}
#endif
static int menu_save(void)
{
#ifndef MOD_MENU_TEST
    if(vd_on_disc()){cs_keep(&menu_customize);return 0;}
#endif
    if(!menu_control.path[0])return -10;
    char *old=malloc_(MM_CFG_MAX+1),*out=malloc_(MM_CFG_MAX+1);
    u8 *scratch=malloc_(MM_CFG_MAX+MM_PENDING_HEADER+1);s32 result=-11;
    if(old && out && scratch){
        int n=vd_config_load(menu_control.path,old,scratch);
        if(n>=0){
            struct mm_options check;mm_defaults(&check);
            if(mm_parse(&check,old,n))result=-12;
            else {
                /* ReMOD: the play options are forced off this session, so the file keeps its own; only the SUD+
                 * white number and its visibility, carried between songs (floating_hispeed.c), are written */
                const struct mm_options *src=&menu.draft;
                if(RM_ACTIVE(RM_ON)){for(u32 i=0;i<4;i++){LOOP_PAD();check.cover[i]=menu.draft.cover[i];check.visible[i]=menu.draft.visible[i];}src=&check;}
                char fields[1536];int size=mm_emit(src,fields,sizeof fields-1);
                #if !defined(MOD_MENU_TEST) || defined(CUSTOMIZE_MENU_TEST)
                const char *keys[MM_KEY_COUNT+CS_KEYS+5];u32 count=MM_KEY_COUNT+CS_KEYS;for(u32 k=0;k<MM_KEY_COUNT;k++){LOOP_PAD();keys[k]=mm_keys[k];}for(u32 k=0;k<CS_KEYS;k++){LOOP_PAD();keys[MM_KEY_COUNT+k]=cs_keys[k];}
                struct cs_preferences check_skin;cs_defaults(&check_skin);
                int add=size<0?-1:cs_emit(&menu_customize,fields+size,sizeof fields-size-1);
#ifndef MOD_MENU_TEST
                if(menu.skins&&add>=0){
                 int more=menu_skin_emit(fields+size+add,sizeof fields-size-add-1);add=more<0?-1:add+more;
                 for(u32 k=0;k<sizeof menu_skin_keys/sizeof *menu_skin_keys;k++){LOOP_PAD();keys[count++]=menu_skin_keys[k];}
                }
#endif
                int merged=(size<0||add<0||cs_parse(&check_skin,old,n))?-1:mm_merge(old,n,fields,size+add,keys,count,out,MM_CFG_MAX-1);
#else
                int merged=size<0?-1:mm_merge(old,n,fields,size,mm_keys,MM_KEY_COUNT,out,MM_CFG_MAX-1);
#endif
                result=merged<0?-13:vd_config_commit(menu_control.path,out,merged,scratch);
            }
        }else result=n;
    }
    if(old)free_(old);if(out)free_(out);if(scratch)free_(scratch);
    return result;
}
static u32 menu_pending_changes(void){
 u32 changed=menu.dirty;
#if !defined(MOD_MENU_TEST) || defined(CUSTOMIZE_MENU_TEST)
 changed|=!mm_equal(&menu_customize,&customize,sizeof customize);
#endif
#if !defined(MOD_MENU_TEST) || defined(MOD_MENU_FHS_TEST)
 changed|=fhs.dirty;
#endif
 return changed;
}

static __attribute__((noinline)) void menu_close(u32 save)
{
    if(save){
        if(!mm_equal(&menu.draft,&menu_control.options,sizeof menu.draft) || menu_pending_changes()){
            if((menu.error=menu_save()))return;
        }
        menu_control.options=menu.draft;menu_apply();
#if !defined(MOD_MENU_TEST) || defined(CUSTOMIZE_MENU_TEST)
        customize=menu_customize;cs_apply();
#endif
        if(nm_available())nm_store(&menu.native);
        u8 *system=menu_system();if(system){menu_set_timing(system,menu.draft.timing);menu_option_timing(menu.draft.timing);}
        menu.dirty=menu.skins=0;
#if !defined(MOD_MENU_TEST) || defined(MOD_MENU_FHS_TEST)
        fhs.dirty=0;
#endif
        menu.timing_dirty=0;
    }
    menu.active=2;menu.release=1;menu.edit=0;menu.held=0;
}
/* Rows of features ReMOD replaces are left out while it is applied (DETAIL OPTION: FAST/SLOW, its counters and
 * floating hi-speed; LIFT), and in ACCURACY MODE what the arcade does not have. Row numbers stay; drawing and stepping skip them. */
static u32 menu_hidden(u32 page,u32 row){
 if(page==MENU_LOOKS)return row<LOOKS_USB&&gone(AC_LANE);
 if(page!=MENU_PLAYER)return 0;
 return row==5?RM_ACTIVE(RM_LIFT):row>=1&&row<=3&&RM_ACTIVE(RM_DETAIL);
}
static u32 menu_rows(void){return menu.page==MENU_LOOKS?LOOKS_ROWS:menu.page==MENU_FHS?3:menu.page==MENU_GAME?5:menu.page==MENU_PLAYER?7:menu.page==MENU_PATTERN?11:menu.page==MENU_ROOT?7+MENU_PREVIEW_ROW:6;}
static void menu_back(void){
 if(menu.page==MENU_FHS){menu.page=MENU_PLAYER;menu.row=3;}
 else if(menu.page==MENU_PATTERN){menu.page=MENU_LANE;menu.row=3;menu.capture=0;}
 else {menu.row=menu.page==MENU_GAME?3:menu.page==MENU_PLAYER?1:0;menu.page=MENU_ROOT;}
 menu.edit=0;
}
static u32 menu_pattern_profile(void){return lq_profile(menu.owner,menu.field);}
static void menu_pattern_open(void){u32 m=menu.draft.lane[menu.owner];if(m!=LQ_EXACT&&m!=LQ_COLOUR)return;lq_pattern_get(menu.draft.lanep[menu_pattern_profile()],m==LQ_COLOUR,menu.seq);menu.page=MENU_PATTERN;menu.row=0;menu.error=0;}
static void menu_change(int delta){
 menu.error=0;
 if(menu.page==MENU_LOOKS){
  if(menu.row<LOOKS_USB){s32 *v=&menu_customize.value[menu.owner][menu.row];*v+=delta;if(*v<cs_low[menu.row])*v=cs_low[menu.row];if(*v>cs_high[menu.row])*v=cs_high[menu.row];}
  return;
 }
 if(menu.page==MENU_FHS){u32 *flags=&menu.draft.fhs[menu.owner];if(menu.row==0)*flags^=FH_MASTER;else if(menu.row==1&&(*flags&FH_MASTER))*flags^=FH_LOCK;return;}
 if(menu.page==MENU_PATTERN){if(menu.row<7){u32 n=menu.draft.lane[menu.owner]==LQ_COLOUR?2:7;menu.seq[menu.row]=(menu.seq[menu.row]+n+(delta<0?-1:1))%n;}return;}
 if(menu.page==MENU_LANE){
  if(menu.row==0){u32 m=menu.draft.lane[menu.owner];m=(m+9+(delta<0?-1:1))%9;
   if(m==LQ_RRAN&&RM_ACTIVE(RM_RRAN))m=(m+9+(delta<0?-1:1))%9; /* ReMOD's R-RANDOM instead */
   u8 *opt=nm_options(nm_preferences(),nm_style())+menu.owner*0x38;
   if(m>=6&&*(u32 *)(opt+0x20)){menu.error=-20;return;}
   menu.draft.lane[menu.owner]=m;lq_set_base(&menu.native,menu.owner,m);nm_encode(&menu.draft,&menu.native);
  }else if(menu.row==1||menu.row==2){if(menu.draft.lane[menu.owner]>=6){menu.error=-23;return;}nm_change(&menu.native,menu.row==1?4:5,menu.owner,delta);nm_encode(&menu.draft,&menu.native);}
  else if(menu.row==4&&fs_dp())menu.field^=1;
  return;
 }
 if(menu.page==MENU_GAME){if(menu.row==3)menu.draft.quick_retry[menu.owner]^=1;else if(nm_available()&&menu.row<3){nm_change(&menu.native,menu.row+1,menu.owner,delta);nm_encode(&menu.draft,&menu.native);}return;}
 if(menu.page==MENU_PLAYER){if(menu.row==5){menu.draft.lift[menu.owner]^=1;return;}if(menu.row==0){if(menu.owner)menu.draft.gas2^=1;else menu.draft.gas^=1;}
  else {u32 s=menu.owner;if(menu.row==1)menu.draft.type[s]=(menu.draft.type[s]+(delta<0?3:1))&3;else if(menu.row==2){if(s)menu.draft.counters2^=1;else menu.draft.counters^=1;}else if(menu.row==4)menu.draft.bpm_notice[s]=(menu.draft.bpm_notice[s]+(delta<0?4:1))%5;}
  return;}
 if(menu.row==2){s32 v=menu_timing_clamp(menu_timing(&menu.draft,menu.owner)+delta);if(menu.owner&&!MENU_TIMING_REMOD)menu.draft.timing2=v;else menu.draft.timing=v;}
}
static void menu_pattern_accept(void){
 u32 colour=menu.draft.lane[menu.owner]==LQ_COLOUR;
 if(menu.row==7){menu.capture=1;menu.cap_count=menu.cap_keys=0;menu.release=1;menu.error=0;return;}
 if(menu.row==8){if(!lq_valid(menu.seq,colour)){menu.error=colour?-22:-21;return;}u32 p=menu_pattern_profile();menu.draft.lanep[p]=lq_pattern_put(menu.draft.lanep[p],colour,menu.seq);menu_back();menu.error=0;return;}
 if(menu.row==9){lq_pattern_get(MM_LANE_PATTERN_DEFAULT,colour,menu.seq);menu.error=0;return;}
 if(menu.row==10){menu_back();menu.error=0;return;}menu.edit=1;
}
static void menu_capture_step(void){
 u32 side=fs_dp()?menu.field:menu.owner,held=fs_keys(side)&127,old=menu.cap_keys;menu.cap_keys=held;
 if((menu_raw(menu.owner)|(fs_dp()?menu_raw(1):0))&0x800){menu.capture=0;menu.release=1;menu.error=0;return;}
 if(old||!held||(held&(held-1)))return;u32 key=0;while(!(held&(1u<<key))){LOOP_PAD();key++;}
 u32 colour=menu.draft.lane[menu.owner]==LQ_COLOUR,v=colour?(key&1):key,n=0;
 for(u32 i=0;i<menu.cap_count;i++){LOOP_PAD();if(!colour&&menu.seq[i]==v){menu.error=-21;return;}n+=menu.seq[i]==v;}
 if(colour&&n>=(v?3u:4u)){menu.error=-22;return;}
 menu.seq[menu.cap_count++]=v;menu.error=0;if(menu.cap_count==7){menu.capture=0;menu.row=8;menu.release=1;}
}
#ifndef MOD_MENU_TEST
/* Codes (event.c) in the way of EMPRESS's own commands: SELECT on songs whose first letters spell a word. It counts when it is
 * let go, and not together with START. */
static void menu_code_step(void){
 static u32 was;u32 done,held=(menu_raw(0)|menu_raw(1))&0x900,over=was==0x100&&!held;s32 key=alias_key((s8)I32(MS_STATE+0x28));u8 one[2];
 was=was&&held?was|held:held;
  if(over&&key>=0&&(done=event_code(*row_title(key,one))))((void (*)(u32))0x140260)(done==CODE_OFF?0x1000f:0x10017);      /* a song past 127 arrives negative; the arcade's 59, an event won: 0x1000d is SELECT's own here; back's for AUTO's end */
}
#endif
static void menu_center(const char *,u32,s32,s32,s32);
static void menu_place(s32,s32,u32),menu_window(const char *,const char *,s32,s32),menu_looks_buttons(u32);
static u32 menu_accent(void);
#if defined(__mips__) && (defined(USB_HID) || defined(PLAY_PREVIEW))
#include "ui_overlay.c"
#endif
#if defined(__mips__) && defined(USB_HID)
#define lb_open uib_open
#define lb_update uib_update
#define lb_draw uib_draw
#pragma clang section text=".ui_bind.text" rodata=".ui_bind.rodata" data=".ui_bind.data" bss=".ui_bind.bss"
#include "live_controller.c"
#pragma clang section text="" rodata="" data="" bss=""
#undef lb_open
#undef lb_update
#undef lb_draw
static void lb_open(u32 player){if(ui_load(1))uib_open(player);else menu.error=-30;}
static void lb_update(void){if(ui_active==1){uib_update();if(!lb)ui_release();}}
static void lb_draw(void){if(ui_active==1)uib_draw();}
#else
#include "live_controller.c"
#endif
#if defined(__mips__) && (defined(USB_HID) || defined(PLAY_PREVIEW))
static void pve_open(u8 *),pve_select(u8 *);static u32 pve_draw_hold(void);
#define PVE_PRESENT 1
#endif
static u32 menu_update(u8 *scene)
{
#ifdef PVE_PRESENT
    if(ui_active==2){pve_select(scene);return 1;}
#endif
    if(!menu_eligible(scene)){
        menu.active=menu.armed=menu.held=menu.fhs_attempt=0;menu.scene=scene;return 0;
    }
    #if !defined(MOD_MENU_TEST) || defined(MOD_MENU_FHS_TEST)
    fhs.live=0;
#endif
    lq.live=0;
#if !defined(MOD_MENU_TEST) || defined(QUICK_RETRY_TEST)
    qr_select_clear();
#endif
    menu_seed();menu_sync_timing();if(!menu.seeded || menu_control.schema!=1)return 0;
    /* Seed optional native preferences only at the first real FREE select.
     * Later leaving-mode clears and original command shortcuts stay native. */
    ac_forms();
    if(!menu.native_seeded && nm_available()){
        lq_restore(&menu_control.options);nm_restore_preferences(&menu_control.options);menu.native_seeded=1;
    }
    #if !defined(MOD_MENU_TEST) || defined(MOD_MENU_FHS_TEST)
    if(!menu.active && (fhs.dirty||menu.timing_dirty) && !menu.fhs_attempt){
        menu.fhs_attempt=1;menu.draft=menu_control.options;
#if !defined(MOD_MENU_TEST) || defined(CUSTOMIZE_MENU_TEST)
        /* Automatic preference commits can happen before MOD MENU was ever
         * opened. Its dormant draft is zero/stale; serialize live artwork. */
        menu_customize=customize;
#endif
        if(!menu_save()){fhs.dirty=menu.dirty=menu.skins=menu.timing_dirty=0;}
    }
#endif
    if(menu.active){
        if(menu.release){menu_shortcut();if(!menu_release_keys()){menu.release=0;if(menu.active==2)menu.active=0;}return 1;}
        if(menu.page==MENU_BIND){lb_update();return 1;}
        u32 shortcut=menu_shortcut();if(shortcut==1||(shortcut&&menu.page!=MENU_LOOKS)){
            if(shortcut==1&&menu.page==MENU_PATTERN){u32 row=menu.row;menu.row=8;menu_pattern_accept();if(menu.page==MENU_PATTERN){menu.row=row;return 1;}}
            menu.capture=0;menu_close(shortcut==1);return 1;
        }
        if(menu.capture){menu_capture_step();return 1;}
        u32 nav[2]={menu_navigation(0),menu_navigation(1)};
        if(!fs_dp()&&nm_style()>=4&&!menu.edit&&menu.page!=MENU_PATTERN){u32 other=1-menu.owner;if(!nav[menu.owner]&&(nav[other]&~menu.nav_seen[other])){menu.owner=other;menu.held=menu.repeat=0;}}
        menu.nav_seen[0]=nav[0];menu.nav_seen[1]=nav[1];
        u32 held=nav[menu.owner],press=held&~menu.held;
        if(held && held==menu.held){if(++menu.repeat>=24 && ((menu.repeat-24)%5)==0)press=held&(MENU_UP|MENU_DOWN|MENU_LEFT|MENU_RIGHT);}
        else menu.repeat=0;
        menu.held=held;
        if(press&MENU_BACK){if(menu.edit)menu.edit=0;else if(menu.page!=MENU_HOME)menu_back();else menu_close(menu.page==MENU_LOOKS&&!menu.error);return 1;}
        if(menu.edit){
            if(press&(MENU_UP|MENU_RIGHT))menu_change(1);
            if(press&(MENU_DOWN|MENU_LEFT))menu_change(-1);
            if(press&MENU_OK)menu.edit=0;
        }else{
            if(press&MENU_DOWN)do{LOOP_PAD();menu.row=menu.row+1==menu_rows()?0:menu.row+1;}while(menu_hidden(menu.page,menu.row));
            if(press&MENU_UP)do{LOOP_PAD();menu.row=menu.row?menu.row-1:menu_rows()-1;}while(menu_hidden(menu.page,menu.row));
            if(press&MENU_LEFT)menu_change(-1);
            if(press&MENU_RIGHT)menu_change(1);
            if(press&MENU_OK){
                if(menu.page==MENU_PATTERN)menu_pattern_accept();
                else if(menu.page==MENU_LOOKS){if(menu.row<LOOKS_USB)menu.edit=1;else if(menu.row==LOOKS_USB)lb_open(menu.owner);else menu_close(1);}
                else if(menu.page){
                 if(menu.row+1==menu_rows())menu_back();
                 else if(menu.page==MENU_PLAYER&&menu.row==3){menu.page=MENU_FHS;menu.row=0;}
                 else if(menu.page==MENU_LANE&&menu.row==3)menu_pattern_open();
                 else menu.edit=1;
                }else if(menu.row==0){if(nm_available()){menu.page=MENU_LANE;menu.row=0;}}
                else if(menu.row==1){menu.page=MENU_PLAYER;menu.row=0;}
                else if(menu.row==2)menu.edit=1;
                else if(menu.row==3){if(nm_available()){menu.page=MENU_GAME;menu.row=0;}}
                else if(menu.row==4)lb_open(menu.owner);
                #ifdef PVE_PRESENT
                else if(menu.row==5&&MENU_PREVIEW_ROW)pve_open(scene);
#else
                else if(menu.row==5&&MENU_PREVIEW_ROW)menu.error=-31;
#endif
                else if(menu.row==5+MENU_PREVIEW_ROW)menu_close(1);else menu_close(0);
            }
        }
        return 1;
    }
#ifndef MOD_MENU_TEST
    menu_code_step();
#endif
    u32 logical[2]={fs_keys(0)&127,fs_keys(1)&127};
    if(!logical[0]&&!logical[1])menu.armed=1;
    if(!menu.armed || !fs_font_ready())return 0;
    u32 side=2;
    if(fs_dp()){if((menu_scheme(0)==3?(menu_raw(0)&0xc0)==0xc0:(logical[0]&5)==5) && (menu_scheme(1)==3?(menu_raw(1)&0xc0)==0xc0:(logical[1]&5)==5))side=0;}
    else for(u32 s=0;s<2;s++)if(menu_scheme(s)==3?(menu_raw(s)&0xe0)==0xe0:(logical[s]&21)==21){side=s;break;}
    if(side>1)return 0;
    menu.owner=side;menu.row=menu_hidden(MENU_HOME,0)?LOOKS_USB:0;menu.page=MENU_HOME;menu.active=1;menu.release=1;menu.armed=0;menu.error=0;menu.edit=0;menu.held=0;menu.field=menu.capture=0;
    menu.nav_seen[0]=menu.nav_seen[1]=0;menu.scene=scene;menu.draft=menu_control.options;
#if !defined(MOD_MENU_TEST) || defined(CUSTOMIZE_MENU_TEST)
    cs_kept();menu_customize=customize;
#endif
    if(nm_available()){nm_capture(&menu.native);lq_import(&menu.draft,&menu.native);nm_encode(&menu.draft,&menu.native);}
    return 1;
}
unsigned long long menu_update_call(FS_ARGS)
{
#ifdef SPR_ASYNC
    roulette_turn();
    sa_select((u8 *)(unsigned long)a,menu.active);
#endif
    song_preview_update((u8 *)(unsigned long)a,menu.active);
#ifdef SELECT_PROFILE
    sp_tick();
#endif
    if(menu_update((u8 *)(unsigned long)a))return 0;
    song_window_update((u8 *)(unsigned long)a);
    mixed_update((u8 *)(unsigned long)a);
    event_step((u8 *)(unsigned long)a);
    select_layout((u8 *)(unsigned long)a);
    unsigned long long result=menu_update_body(FS_PASS);
#ifdef SELECT_PROFILE
    sp_after_update();
#endif
    return result;
}
static void menu_line(char *out,const char *label,const char *value)
{
    unsigned n=0;mm_append(out,79,&n,label,mm_length(label));mm_append(out,79,&n,value,mm_length(value));
}
static const char *menu_save_error(s32 error)
{
    if(error==-31)return "COULD NOT LOAD PLAY PREVIEW - RETRY";
    if(error==-30)return "COULD NOT LOAD CONTROLLER EDITOR - RETRY";
    if(error==-23)return "PLUS VARIANTS REQUIRE NATIVE ARRANGEMENT";
    if(error==-20)return "R-RAN / TRAINER REQUIRE 7KEYS";
    if(error==-21)return "USE EACH KEY 1-7 EXACTLY ONCE";
    if(error==-22)return "NEED FOUR WHITE AND THREE BLUE LANES";
    if(error==-101)return "COULD NOT OPEN SETTINGS - RETRY SAVE";
    if(error==-102)return "COULD NOT READ SETTINGS - RETRY SAVE";
    if(error==-104)return "COULD NOT SIZE SETTINGS - RETRY SAVE";
    if(error==-103)return "COULD NOT CLOSE SETTINGS - RETRY SAVE";
    if(error==-4)return "COULD NOT WRITE UNDO JOURNAL - RETRY SAVE";
    if(error==-5)return "COULD NOT VERIFY UNDO JOURNAL - RETRY SAVE";
    if(error==-6)return "COULD NOT WRITE SETTINGS - RETRY SAVE";
    if(error==-7)return "COULD NOT VERIFY SETTINGS - RETRY SAVE";
    if(error==-8 || error==-9)return "COULD NOT FINISH SETTINGS SAVE - RETRY";
    if(error==-10)return "SETTINGS PATH UNAVAILABLE - CANCEL";
    if(error==-11)return "NOT ENOUGH MEMORY - CANCEL AND RETRY";
    if(error==-12)return "INVALID SETTINGS FILE - CANCEL";
    if(error==-13 || error==-3)return "SETTINGS FILE TOO LARGE - CANCEL";
    return "SETTINGS NOT SAVED - RETRY SAVE AND EXIT";
}
static void menu_row_text(u32 i,u32 s,char *line,u32 *pink_out,u32 *pattern_out){
 const char *types[4]={"TYPE A","TYPE B","TYPE C","OFF"};const char *bpmtypes[5]={"OFF","TYPE A","TYPE B","TYPE C","TYPE D"};
 u32 pink=0,pattern=0;

        if(menu.page==MENU_LOOKS){
         if(i<LOOKS_USB){unsigned n=0,v=menu_customize.value[s][i];char value[12];mm_number(value,11,&n,v/10);mm_append(value,11,&n,".",1);mm_number(value,11,&n,v%10);menu_line(line,i?"BEAM LENGTH: ":"LANE BRIGHTNESS: ",value);}
         else menu_line(line,i==LOOKS_USB?"USB CONTROLLER  >":"SAVE AND EXIT","");
        }
        else if(menu.page==MENU_FHS){u32 flags=menu.draft.fhs[s];if(i==0)menu_line(line,"FLOATING HI-SPEED: ",flags&FH_MASTER?"ON":"OFF");else if(i==1)menu_line(line,"LOCK COVER / START RESET: ",!(flags&FH_MASTER)?"FHS REQUIRED":flags&FH_LOCK?"ON":"OFF");else menu_line(line,"BACK","");}
        else if(menu.page==MENU_GAME){if(i==0){menu_line(line,"REGUL SPEED: ",menu.native.regul?"ON":"OFF");pink=1;}else if(i==1){const char *v[3]={"OFF","HYPER","ANOTHER"};menu_line(line,"GAMBOL TIMING: ",v[menu.native.gambol]);}else if(i==2)menu_line(line,"HAZARD: ",menu.native.hard[s]==2?"ON":menu.native.hard[s]==1?"OFF":"SELECT HARD FIRST");else if(i==3)menu_line(line,"QUICK RETRY: ",menu.draft.quick_retry[s]?"ON":"OFF");else menu_line(line,"BACK","");}
        else if(menu.page==MENU_PLAYER){if(i==0)menu_line(line,"GAUGE AUTO SHIFT: ",mm_gas(&menu.draft,s)?"ON":"OFF");else if(i==5)menu_line(line,"LIFT: ",menu.draft.lift[s]?"ON":"OFF");else if(i==1)menu_line(line,"FAST/SLOW: ",types[menu.draft.type[s]]);else if(i==2)menu_line(line,"F/S COUNTERS: ",mm_counters(&menu.draft,s)?"ON":"OFF");else if(i==4)menu_line(line,"BPM CHANGE NOTICE: ",bpmtypes[menu.draft.bpm_notice[s]]);else menu_line(line,i==3?"FLOATING HI-SPEED  >":"BACK","");}
        else if(menu.page==MENU_LANE){u32 m=menu.draft.lane[s];if(m==LQ_RRAN&&RM_ACTIVE(RM_RRAN))m=LQ_NORMAL;if(i==0){menu_line(line,"ARRANGEMENT: ",m<9?lq_names[m]:"NATIVE");pink=m==4||m==5;}else if(i==1){u32 r=menu.native.random[s];menu_line(line,r>=3?"S-RAN+: ":"RANDOM+: ",m>=6?"NATIVE ARRANGEMENT ONLY":!nm_plus_allowed(s)?"ASSIST INCOMPATIBLE":!r?"SELECT RANDOM / S-RAN":(r==2||r==4)?"ON":"OFF");pink=1;}else if(i==2){menu_line(line,"MIRROR+: ",!nm_plus_allowed(s)?"ASSIST INCOMPATIBLE":!menu.native.mirror[s]?"SELECT MIRROR FIRST":menu.native.mirror[s]==2?"ON":"OFF");pink=1;}else if(i==3)menu_line(line,"TRAINER PATTERN",m>=7?"  >":"  (SELECT TRAINER)");else if(i==4)menu_line(line,"FIELD: ",fs_dp()?(menu.field?"RIGHT":"LEFT"):s?"PLAYER 2":"PLAYER 1");else menu_line(line,"BACK","");}
        else if(menu.page==MENU_PATTERN){if(i<7){char label[16]="LANE 0: ";label[5]='1'+i;u32 colour=menu.draft.lane[s]==LQ_COLOUR;char glyph[2]={colour?(menu.seq[i]?'B':'W'):'1'+menu.seq[i],0};menu_line(line,label,glyph);pattern=1;}else {const char *v[]={"RECORD KEY SEQUENCE","APPLY PATTERN","RESET PATTERN","BACK"};menu_line(line,v[i-7],"");}}
        else if(i==0)menu_line(line,"LANE OPTIONS",nm_available()?"  >":"  (FREE ONLY)");
        else if(i==1)menu_line(line,"PLAYER OPTIONS  >","");
        else if(i==2)menu_timing_text(line,menu_timing(&menu.draft,s));
        else if(i==3)menu_line(line,"GAME OPTIONS",nm_available()?"  >":"  (FREE ONLY)");
        else menu_line(line,i==4?"REBIND CONTROLLER  >":i==5&&MENU_PREVIEW_ROW?"CUSTOMIZE PLAY SCENE  >":i==5+MENU_PREVIEW_ROW?"SAVE AND EXIT":"CANCEL","");
 *pink_out=pink;*pattern_out=pattern;
}
static void menu_center(const char *text,u32 colour,s32 x,s32 y,s32 width){
 u32 n=mm_length(text);if(!n)return;u32 step=width/n;if(step>10)step=10;
 fs_text_sized(text,colour,x+(width-(s32)(n*step))/2,y,100,step,0,2,0,0);
}
static u32 menu_paired(u32 row){
 if(fs_dp()||nm_style()<4)return 0;
 return menu.page==MENU_LOOKS?row<LOOKS_USB:menu.page==MENU_ROOT?row==2:menu.page==MENU_PLAYER?(row<=2||row==4||row==5):menu.page==MENU_FHS?row<2:menu.page==MENU_GAME?(row==2||row==3):menu.page==MENU_LANE?row<3:0;
}
/* the window's colours, and its text: purple and pink, or black, white and yellow with an arcade's menus */
enum {MENU_EDGE,MENU_LINE,MENU_RULE,MENU_BAND,MENU_EDIT,MENU_PANEL,MENU_FRAME};
static __attribute__((noinline)) u32 menu_ink(u32 part)
{
 static const u32 ink[2][7]={{0x603060,0x603060,0x503040,0x582850,0x904088,0x100810,0xff70d0},{0xffe040,0x606060,0x484848,0x504000,0xa08000,0,0xffe040}};
 return ink[skin.menu_look!=0][part];
}
#define MENU_HEADING (skin.menu_look?0:3)
static u32 menu_accent(void){return skin.menu_look?5:3;}
/* The lane as brightness and beam length leave it, on the little play frame of the arcade's HOW TO PLAY: notes come down as
 * a staircase and each lights its beam. In front of the shade that darkens song select. */
static __attribute__((noinline)) void menu_lane_preview(void)
{
 enum {X=382,Y=129,W=166,H=216,LANE=144,LINE=159,SIDE=20,STEP=12,CYCLE=96,OPENS=6,LIT=20,NATIVE_LANE=321};
 static const u8 middle[8]={15,39,55,71,87,103,119,135},half[3]={15,8,6},ground[3]={0x18,0x14,0x0c};
 static u32 tick;
 const struct cs_preferences *p=&menu_customize;u32 owner=fs_dp()?0:menu.owner,now=tick++%CYCLE;
 s32 left=X+(owner?W-SIDE-LANE:SIDE),v=p->value[owner][LOOKS_LANE],n=p->value[owner][LOOKS_BEAM];
 const short clip[4]={left,Y,LANE,LINE},back[4]={X,Y,W,H};
 if(!ok_lane_art())return;
 if(v<0)v=p->value[0][LOOKS_LANE];
 if(n<0)n=p->value[0][LOOKS_BEAM];
 BADGE_DRAW_AT(OK_LANE+2,left,Y+LINE-2,100,100,0,0,100,0,2,0,2);
 for(u32 i=0;i<8;i++){LOOP_PAD();
  u32 kind=!i?0:i&1?1:2,age=(now+CYCLE-i*STEP)%CYCLE,shade=ground[kind]*v/10;
  s32 x=left+(owner?LANE-middle[i]:middle[i]),y=Y+LINE-(s32)((CYCLE-age)%CYCLE*LINE/CYCLE);
  short lane[4]={x-half[kind],Y,2*half[kind]+(kind!=0),LINE};
  BADGE_DRAW_AT(OK_LANE+3+kind,x,y,100,100,half[kind],3,100,0,2,clip,2);
  if(age<LIT){
   u32 wide=age<OPENS?(age+1)*100/OPENS:(LIT-age)*100/(LIT-OPENS);
   BADGE_DRAW_AT(OK_LANE+6+kind,x,Y+LINE,wide,n*10*LINE/NATIVE_LANE,half[kind],256,wide,100,2,clip,2);
  }
  menu_native_rect(lane,shade*0x10101,100,3);
 }
 BADGE_DRAW_AT(OK_LANE+owner,X,Y,100,100,0,0,100,100,2,0,2);
 menu_native_rect(back,0,100,3);
}
/* What the buttons do, with the pictures of those of the controller in use; from: 1 = nothing to move to */
static __attribute__((noinline)) void menu_looks_buttons(u32 from)
{
 const char *const does[3]={menu.edit?"CHANGE":"MOVE","SELECT","BACK"};
 enum {LEFT=131,STEP=164,Y=379};                       /* the middle of each picture */
 u32 first=MENU_PAD(menu.owner)?0:3,art=ok_button_art();
 for(u32 i=from;i<3;i++){LOOP_PAD();
  s32 x=LEFT+i*STEP;
  if(art){
   u32 picture=OK_BUTTONS+first+i;short size[4];sprite_size(picture,size);
   BADGE_DRAW_AT(picture,x,Y,100,100,size[2]/2,size[3]/2,100,0,2,0,2);
  }
  fs_text(does[i],0,x+33,Y-7,100);
 }
}
/* A row's place: its line, and the band where the cursor is. Like the window, after what stands on it. */
static __attribute__((noinline)) void menu_place(s32 y,s32 wide,u32 hover)
{
 if(hover){
  const short box[4]={82,(short)(y-3),wide+16,35},thick=2;      /* two lines, as one of them is gone in every other field */
  for(u32 i=0;i<4;i++){LOOP_PAD();
   short edge[4]={box[0]+(i==1?box[2]-thick:0),box[1]+(i==3?box[3]-thick:0),i<2?thick:box[2],i<2?box[3]:thick};menu_native_rect(edge,menu_ink(MENU_FRAME),100,3);
  }
  menu_native_rect(box,menu_ink(MENU_BAND),100,3);
 }
 short rule[4]={82,(short)(y+33),wide+16,1};menu_native_rect(rule,menu_ink(MENU_RULE),70,3);
}
static __attribute__((noinline)) void menu_window(const char *title,const char *who,s32 top,s32 height)
{
 menu_center(title,MENU_HEADING,80,top+12,480);
 if(who)menu_center(who,MENU_HEADING,80,top+35,480);
 short border[4]={78,(short)(top+56),484,2};menu_native_rect(border,menu_ink(MENU_EDGE),100,3);
 short panel[4]={72,(short)top,496,(short)height};menu_native_rect(panel,menu_ink(MENU_PANEL),90,3);
}
/* over the screen behind the window, so after it */
static void menu_shade(void){short all[4]={0,0,640,480};menu_native_rect(all,0,70,3);}
static void menu_draw(u8 *scene)
{
 if(I32(scene+0x2c)!=3){menu.active=menu.armed=0;return;}
 if(menu.active!=1||menu.scene!=scene||!menu_eligible(scene)||!fs_font_ready())return;
 if(menu.page==MENU_LOOKS&&!menu_hidden(menu.page,0))menu_lane_preview();
 if(menu.page==MENU_BIND){lb_draw();menu_shade();return;}
 const char *titles[]={"MOD MENU","GAME OPTIONS","FLOATING HI-SPEED","PLAYER OPTIONS","LANE OPTIONS","RANDOM TRAINER","","SETTINGS"};
 u32 looks=menu.page==MENU_LOOKS,top=looks?67:64;       /* in the middle of the screen */
 const char *who=0;
 if(!fs_dp()&&nm_style()>=4){fs_text("P1",4,190,top+35,100);fs_text("P2",1,430,top+35,100);menu_center("2 PLAYER",0,240,top+35,160);}
 else who=fs_dp()?"DOUBLE PLAY":menu.owner?"PLAYER 2":"PLAYER 1";
 s32 wide=looks?268:460;
 u32 first=menu.row/6*6,last=first+6;if(last>menu_rows())last=menu_rows();
 for(u32 i=first,k=0;i<last;i++){LOOP_PAD();if(menu_hidden(menu.page,i))continue;char line[80],label[80];u32 pink,pattern;menu_row_text(i,menu.owner,line,&pink,&pattern);
  s32 y=top+64+(s32)(k++)*39;u32 hover=i==menu.row,paired=menu_paired(i);char *value=0;
  u32 len=mm_length(line),cut=len;for(u32 j=0;j<len;j++){LOOP_PAD();if(line[j]==':'){cut=j;value=line+j+1;while(*value==' '){LOOP_PAD();value++;}break;}}
  mm_copy(label,line,cut);label[cut]=0;
  if(value){
   menu_center(label,pink?menu_accent():0,90,y,wide);
   for(u32 side=0;side<(paired?2:1);side++){LOOP_PAD();char other[80];u32 unused,pat;
    u32 owner=paired?side:menu.owner;menu_row_text(i,owner,other,&unused,&pat);char *v=other;
    for(u32 j=0;other[j];j++){LOOP_PAD();if(other[j]==':'){v=other+j+1;while(*v==' '){LOOP_PAD();v++;}break;}}
    s32 xx=paired?90+(s32)side*(wide/2+5):90,ww=paired?(wide-10)/2:wide;
    menu_center(v,unused?menu_accent():pat?((menu.draft.lane[owner]==LQ_COLOUR?menu.seq[i]:(menu.seq[i]&1))?1:0):hover&&menu.edit&&owner==menu.owner?0:paired?(side?1:4):0,xx,y+17,ww-8);
    if(hover&&menu.edit&&(!paired||owner==menu.owner)){short cell[4]={xx,(short)(y+14),ww-8,15};menu_native_rect(cell,paired?(side?0x602015:0x151560):menu_ink(MENU_EDIT),85,3);}
   }
   if(paired){short split[4]={89+wide/2,(short)(y+17),1,12};menu_native_rect(split,menu_ink(MENU_LINE),100,3);}
  }else{
   if(pattern){line[8]=0;menu_center(line,0,180,y+9,120);char glyph[2]={menu.draft.lane[menu.owner]==LQ_COLOUR?(menu.seq[i]?'B':'W'):'1'+menu.seq[i],0};fs_text(glyph,(menu.draft.lane[menu.owner]==LQ_COLOUR?menu.seq[i]:(menu.seq[i]&1))?1:0,340,y+9,100);}
   else menu_center(line,pink?menu_accent():0,90,y+9,wide);
  }
  menu_place(y,wide,hover);
 }
 u32 scheme=menu_scheme(menu.owner);
 if(looks)menu_looks_buttons(0);
 else menu_center(MENU_PAD(menu.owner)?(menu.edit?"D-PAD VALUE   O DONE":"D-PAD MOVE   O EDIT   SQUARE BACK"):menu.edit?(scheme==3?"1/2 VALUE   5 DONE":"1/2 VALUE   6 DONE"):(scheme==3?"1/2 MOVE   5 SELECT":"1/2 MOVE   6 SELECT"),0,80,380,480);
 if(menu.capture){char text[48];unsigned n=0;mm_append(text,47,&n,"PRESS KEY ",10);mm_number(text,47,&n,menu.cap_count+1);mm_append(text,47,&n," OF 7 - START CANCELS",20);menu_center(text,menu_accent(),70,406,500);}
 else if(menu.error)menu_center(menu_save_error(menu.error),4,45,looks?413:406,550);
 else if(!looks)menu_center("START SAVE AND EXIT   SELECT DISCARD",0,75,406,490);
 if(!looks){char page[20];unsigned n=0;mm_number(page,19,&n,first/6+1);mm_append(page,19,&n," / ",3);mm_number(page,19,&n,(menu_rows()+5)/6);fs_text(page,0,500,434,100);}
 menu_window(titles[menu.page],who,top,!looks?386:menu.error?370:346);
 menu_shade();
}

unsigned long long menu_draw_call(FS_ARGS)
{
#ifdef PVE_PRESENT
    if(pve_draw_hold())return 0;
#endif
    /* The native CMD block reads only these five global preference bytes.
     * Hide that legacy single-owner block while drawing, then restore before
     * any update; our per-player, multi-line equivalent uses the real flags. */
    u8 saved[5];u8 *p=nm_available()?nm_preferences():0;u32 off[5]={0x1c4,0x1c5,0x1c6,0x1c8,0x1c9};
    if(p)for(u32 i=0;i<5;i++){LOOP_PAD();saved[i]=p[off[i]];p[off[i]]=0;}
    unsigned long long r=menu_draw_body(FS_PASS);
    if(p)for(u32 i=0;i<5;i++){LOOP_PAD();p[off[i]]=saved[i];}
#ifdef PVE_PRESENT
    if(ui_active==2)return r;
#endif
    if(p&&menu_eligible((u8 *)(unsigned long)a))lq_commands();menu_draw((u8 *)(unsigned long)a);
#ifdef SELECT_PROFILE
    sp_draw();
#endif
    return r;
}
