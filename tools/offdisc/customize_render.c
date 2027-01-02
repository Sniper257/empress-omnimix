/* Per-owner scalar rendering. Physical field routing is captured at the same
 * native geometry setup that selects SP/DP/battle; DP always uses owner0. */
#include "customize_settings.h"
#ifndef CS_NATIVE
#define CS_NATIVE(at,type) ((type)(at))
#endif
#ifndef gone
#define gone(what) 0                    /* host tests: no ACCURACY MODE */
#endif
struct cs_preferences customize=CS_INITIALIZER;
static struct cs_preferences *cs_live;
static u32 cs_initialized;
static u32 cs_dp(void){return CS_NATIVE(0x205d50,u32 (*)(void))()!=0;}
static u32 cs_style(void){u8 *c=CS_NATIVE(0x1686f0,u8 *(*)(void))();return CS_NATIVE(0x1959a0,u32 (*)(u8 *))(c);}
static s32 cs_native_judge(void){return (signed char)CS_NATIVE(0x1686e0,u8 *(*)(void))()[0x94];}
static u32 cs_native_ghost(void){u8 *p=CS_NATIVE(0x168630,u8 *(*)(void))();return p[6]&&p[5]<3?p[5]+1:0;}
static u32 cs_ghost(u32 side){const struct cs_preferences *p=cs_live?cs_live:&customize;s32 v=p->ghost[cs_dp()?0:side];return v<0?cs_native_ghost():(u32)v;}
static u32 cs_ex_score(void){return (cs_live?cs_live:&customize)->ex_score;}
/* On a disc there is no launcher.cfg to write: what the settings menu has, lane brightness and beam length, is kept with
 * the event's in the profile (event.c, state's word 6): a bit that says so, then five for each (31: as the first side's). Above it
 * custom_choices.c's. */
extern u32 vd_on_disc(void);
#define CS_KEPT ((u32 *)(sdb.event->state+4)+6)
static void cs_keep(const struct cs_preferences *p){u32 v=1;if(!sdb.event)return;for(u32 i=0;i<4;i++){LOOP_PAD();v=v<<5|((u32)p->value[i>>1][i&1]&31);}*CS_KEPT=(*CS_KEPT&~0x1fffffu)|v;}
static void cs_kept(void){
 u32 v=sdb.event&&vd_on_disc()?*CS_KEPT:0;if(!(v>>20&1))return;
 for(u32 i=0;i<4;i++){LOOP_PAD();s32 n=v>>(15-i*5)&31,k=i&1;if(n==31)n=-1;if(i>1&&n<0||n>=cs_low[k]&&n<=cs_high[k])customize.value[i>>1][k]=n;}
}
/* An owner's keybeams: 0 normal, 1 short, 2 very short. launcher.cfg keeps tenths, as it did when any length could be set: the nearest of the three */
static const u8 cs_beam_percents[3]={100,80,33},cs_beam_tenths[3]={10,8,3};
static u32 cs_beam_nearest(s32 tenths){return tenths>=9?0:tenths>=6?1:2;}
static u32 cs_beam_length(u32 owner){if(gone(AC_LANE))return 0;const struct cs_preferences *p=cs_live?cs_live:&customize;s32 v=p->value[owner][1];return cs_beam_nearest(v<0?p->value[0][1]:v);}
static u32 cs_beam_percent(u32 length){return cs_beam_percents[length];}
static void cs_beam_choose(u32 owner,u32 length){customize.value[owner][1]=cs_beam_tenths[length];}
static void cs_apply(void){
 cs_kept();
 const struct cs_preferences *p=cs_live?cs_live:&customize;u32 dp=cs_dp(),rows=skin.note_rows?skin.note_rows:6;
 for(u32 s=0;s<2;s++){LOOP_PAD();u32 owner=dp?0:s;
  int lane=p->value[0][0],beam=p->value[owner][1],note=p->value[owner][2],judge=p->value[owner][3];
  if(beam<0)beam=p->value[0][1];if(note<0)note=p->value[0][2];if(judge<0)judge=cs_native_judge();
  if(gone(AC_LANE))lane=beam=10;
  u32 v=lane*128/10;if(v>255)v=255;
  skin.field[s].tint=v*0x10101;skin.field[s].zoom=note*10;skin.field[s].zoom_skin=note*60/rows;
  beam=cs_beam_percents[cs_beam_nearest(beam)];skin.field[s].beam_dy=256*(100-beam)/100;skin.field[s].beam_zoom=beam;skin.field[s].judge=judge;
  skin.field[s].bomb_scale=p->bomb_size[owner];
 }cs_initialized=1;
}
static u32 cs_lane_side(const u8 *params){
 u32 style=cs_style();if(style<4)return style==1?1:0;
 /* Native two-player fields lie on opposite sides of x320. Use the final
  * sprite anchor, not the shared container ID; DP is handled above. */
 return I32(params)>=320;
}
#ifdef PLAY_LIFT
static u32 lift_pixels(u32);
#else
#define lift_pixels(s) 0u
#endif
static s32 cs_judge_y(u32 hud,u32 side){
 if(!cs_initialized||side>1)return *(short *)(unsigned long)(hud+0x10c);
 u32 n=skin.field[side].judge;return 245-(s32)n*10-(s32)lift_pixels(side);
}

static u32 cs_native_asset(u32 category){u8 *p=CS_NATIVE(0x1686c0,u8 *(*)(void))();return CS_NATIVE(0x196cb0,u32 (*)(u8 *,u32))(p,category);}
static void ca_frame(u8 *play);

static u8 *cs_system(void){return CS_NATIVE(0x1686e0,u8 *(*)(void))();}

static const struct custom_art_pack *cs_pack(u32 kind,u32 id){
 const struct custom_art_catalog *c=skin.custom_art;if(!c||c->version!=CUSTOM_ART_VERSION)return 0;
 u32 at=0,n=c->count[kind];for(u32 k=0;k<kind;k++){LOOP_PAD();at+=c->count[k];}
 for(u32 i=0;i<n;i++){LOOP_PAD();if(c->packs[at+i].id==id)return c->packs+at+i;}return 0;
}
/* Keep verified native labels beside the catalog lookup, outside UI scratch. */
static __attribute__((noinline)) const char *cs_bomb_name(u32 value){
 static const char *const names[]={"DEFAULT","1ST STYLE","9TH STYLE","IIDX RED","HAPPY SKY","DISTORTED","GOLD","DJ TROOPERS","EMPRESS","RANDOM","PER HIT"};
 if(value<11)return names[value];
 const struct custom_art_pack *p=cs_pack(1,value-CUSTOM_BOMB_BASE);return p?p->name:"UNAVAILABLE";
}
