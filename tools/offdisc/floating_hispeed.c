/* Floating hi-speed on the way of the notes and beside the lanes; when and how it changes: arcade_covers.c. Never changes chart or
 * audio time, input, judgement windows or the held way out. */
#include "menu_settings.h"
extern struct mm_control menu_control;
#define fh_byte(a) (*(volatile u8 *)(unsigned long)(a))
#define fh_short(a) (*(volatile short *)(unsigned long)(a))
#define fh_start(s) (((u32 (*)(u32))0x13ad80)(s))
#define fh_select(s) (((u32 (*)(u32))0x13ad30)(s))
#define fh_chart_events() ((const u32 *)(unsigned long)fs_word(0x2ad0c4))
#define fh_native_rect ((void (*)(const short *,unsigned long long,u32,s32))0x137ec0)
#define fh_bpm() (((s32 (*)(void))0x1ea850)())
#define fh_regul(s) (((u32 (*)(u32))0x205b60)(s))
#define fh_kind() (((u32 (*)(void))0x1f5830)())
#define fh_links(bit) (((u32 (*)(void *,u32))0x16a280)(((void *(*)(void))0x1686e0)(),bit))
#define fh_active_mask() (fs_dp()?3u:gsm_mask())
#define fh_side_visible(s) (fs_dp() || (((u32 (*)(void))0x202eb0)()&(1u<<(s))))
extern unsigned long long fhs_restore_body(FS_ARGS),fhs_commit_body(FS_ARGS),fhs_speed_body(FS_ARGS),fhs_cover_body(FS_ARGS),fhs_index_body(FS_ARGS),fhs_index_set_body(FS_ARGS),fhs_ab_body(FS_ARGS),fhs_ab_set_body(FS_ARGS),fhs_velocity_body(FS_ARGS),fhs_ring_body(FS_ARGS);
extern unsigned long long fhs_hud0_body(FS_ARGS),fhs_hud1_body(FS_ARGS),fhs_hud2_body(FS_ARGS),fhs_hud3_body(FS_ARGS),fhs_hud4_body(FS_ARGS),fhs_hud5_body(FS_ARGS);
extern unsigned long long fhs_chart_body(FS_ARGS),fhs_prime_body(FS_ARGS);
#define FH_COVER(s) fh_short(0x2ad560+(s)*2)
#define FH_VISIBLE(s) fh_byte(0x2ad564+(s))
#define FH_HOLD(s) fh_byte(0x2ad548+(s))
#define FH_PULSE(s) fh_byte(0x2ad554+(s))
static struct {u32 live,mask,dp,scope,dirty,paired,paired_value,start_bpm,need_start,units[2];} fhs;
/* R5900 has 32-bit MULTU and 64-bit shifts, but no DMULT/DDIV. */
static unsigned long long fh_mul(u32 a,u32 b)
{
#ifdef __mips__
 u32 lo,hi;__asm__ volatile("multu %2,%3\n\tmflo %0\n\tmfhi %1":"=r"(lo),"=r"(hi):"r"(a),"r"(b):"hi","lo");return ((unsigned long long)hi<<32)|lo;
#else
 return (unsigned long long)a*b;
#endif
}
static u32 fh_div(unsigned long long n,unsigned long long d)
{
 if(!d)return ~0u;unsigned long long r=0;u32 q=0;
 for(s32 i=63;i>=0;i--){LOOP_PAD();r=(r<<1)|((n>>i)&1);if(r>=d){r-=d;if(i>=32)return ~0u;q|=1u<<i;}}return q;
}
static u32 fh_profile(u32 side){return fhs.dp?2+side:side;}
#define fh_fixed() (*(u32 *)0x2ad624)     /* BEGINNER: the game sets the hi-speed by the song's BPM (0x203320) */
static u32 ac_floats(u32);
#define FH_KEY 100000                   /* 0.25, a hi-speed key with floating hi-speed */
#define fh_floating(side) ac_floats(side)
static void fh_store(u32 *p,u32 v){if(*p!=v){*p=v;fhs.dirty=1;}}
static const u32 fh_steps[11]={400000,600000,800000,900000,1000000,1100000,1200000,1300000,1400000,1500000,1600000};
static u32 fh_step(u32 side){u32 n=fhs_index_body(side,0,0,0,0,0,0,0);return fh_steps[n<=10?n:0];}
static u32 fh_nearest(u32 units){u32 best=0,diff=~0u;for(u32 i=0;i<11;i++){LOOP_PAD();u32 d=fh_steps[i]>units?fh_steps[i]-units:units-fh_steps[i];if(d<diff){diff=d;best=i;}}return best;}
/* Called at loaded1e65d0, NOT pre-load1e5e80. Catalog1e3460 is the default/display BPM (OOSANBASHI168), not necessarily
 * the opening chart event (84). Constructor runs only after chart read/unpack.
 * Read the selected native event stream, stop at the first positive tick, and
 * take the last valid time-zero tempo exactly as the native dispatch would. */
static u32 fh_opening_bpm(void){
 const u32 *p=fh_chart_events();u32 address=(u32)(unsigned long)p,bpm=0;
 if((address&3)||address<0x100000||address>0x2000000-4096)return 0;
 for(u32 i=0;i<512;i++){LOOP_PAD();if(p[i*2])break;u32 event=p[i*2+1];if((event&15)==4){u32 value=(event>>8&255)+(event&240)*16;if(value)bpm=value;}}
 return bpm;
}
static u32 fh_bpm_for(u32 side){return fh_regul(side)?150:fhs.start_bpm&&fs_phase()<5?fhs.start_bpm:fh_bpm();}
static u32 ac_on(void);static void ac_forms(void),ac_start(void),ac_update(void);
static u32 ac_type_b(u32);static void ac_set_type(u32,u32);
/* Native1e6bb0 divides the smoothed ring value by100 before spawning.
 * Quantize targets to that real 1/4000-HS resolution, so the green number
 * never promises precision that the note path discards. */
static u32 fh_speed_clamp(u32 v){v=v<200000?200000:v>4000000?4000000:v;return v-v%100;}
static void fh_speed(u32 side,u32 units){fhs.units[side]=fh_speed_clamp(units);if(fhs.dp && fh_links(0))fhs.units[1-side]=fhs.units[side];}
/* START + SELECT held is the game's own way out (0x1f5280: past 48 frames, or at once with QUIT_AT_ONCE); a tap is ours */
#define QUIT_AT_ONCE fs_word(0x2ad624)
#define FH_TAP_FRAMES 12              /* 0.2 s */
unsigned long long fhs_restore_call(FS_ARGS)
{
 lift_prepare();
#ifdef PLAY_PREVIEW_ACTIVE
 if(PLAY_PREVIEW_ACTIVE()) {fhs.live=0;return 0;}
#endif
 fhs.live=1;fhs.dp=fs_dp()!=0;fhs.mask=fh_active_mask()&3;u32 kind=fh_kind();if(kind==5||kind==8)fhs.mask=0;
 fhs.scope=fhs.paired=0;fhs.start_bpm=0;fhs.need_start=1;
 for(u32 s=0;s<2;s++){LOOP_PAD();fhs.units[s]=fh_step(s);}
 unsigned long long r=fhs_restore_body(FS_PASS);
 if(ac_on()){ac_start();lift_sync();}
 return r;
}
static void fh_start_chart(void){if(fhs.need_start&&ac_on()){fhs.start_bpm=fh_opening_bpm();fhs.need_start=0;}}
static void fh_start_cache(void){for(u32 s=0;s<2;s++){LOOP_PAD();if(fh_floating(s))fs_word(0x2ad4a0+s*4)=fh_div(fhs.units[s],100);}}
unsigned long long fhs_chart_call(FS_ARGS){fh_start_chart();unsigned long long r=fhs_chart_body(FS_PASS);fh_start_cache();
 bn_start();
 return r;}
unsigned long long fhs_prime_call(FS_ARGS){fh_start_chart();unsigned long long r=fhs_prime_body(FS_PASS);fh_start_cache();
 bn_start();
 return r;}
unsigned long long fhs_commit_call(FS_ARGS)
{
#ifdef PLAY_PREVIEW_ACTIVE
 if(PLAY_PREVIEW_ACTIVE())return 0;
#endif
 return ac_on()?0:fhs_commit_body(FS_PASS);
}
unsigned long long fhs_ab_call(FS_ARGS){return ac_on()?ac_type_b((u32)c):accurate()?0:fhs_ab_body(FS_PASS);}
unsigned long long fhs_ab_set_call(FS_ARGS){if(ac_on()){ac_set_type((u32)c,(u32)d);return 0;}return accurate()?0:fhs_ab_set_body(FS_PASS);}
unsigned long long fhs_index_call(FS_ARGS){return fhs.scope && fh_floating((u32)a)?5:fhs_index_body(FS_PASS);}
unsigned long long fhs_index_set_call(FS_ARGS)
{
 u32 s=(u32)a;
 if(!fhs.scope||!fh_floating(s))return fhs_index_set_body(FS_PASS);
 if(fhs.paired==s+1 && fhs.paired_value==(u32)b){fhs.paired=0;return 0;}
 s32 units=(s32)fhs.units[s]+((s32)b-5)*FH_KEY;fh_speed(s,units<200000?200000:(u32)units);
 if(fhs.dp&&fh_links(0)){fhs.paired=2-s;fhs.paired_value=(u32)b;}return 0;
}
unsigned long long fhs_speed_call(FS_ARGS)
{
 short before[2]={FH_COVER(0),FH_COVER(1)};fhs.scope=1;fhs.paired=0;
 unsigned long long r=fhs_speed_body(FS_PASS);fhs.scope=fhs.paired=0;
 for(u32 s=0;s<2;s++){LOOP_PAD();if(ac_on())FH_COVER(s)=before[s];}return r;
}
unsigned long long fhs_cover_call(FS_ARGS)
{
 if(!ac_on())return fhs_cover_body(FS_PASS);
 lift_way_update();ac_update();lift_sync();return 0;
}
unsigned long long fhs_velocity_call(FS_ARGS){u32 s=(u32)a;return fh_floating(s)?fh_div(fh_mul((u32)b*1204,fhs.units[s]),400000):fhs_velocity_body(FS_PASS);}
unsigned long long fhs_ring_call(FS_ARGS){u32 object=(u32)a,s=object==0x79e148;return fhs_ring_body(a,(object==0x79dfa0||object==0x79e148)&&fh_floating(s)?fhs.units[s]:b,c,d,e,f,g,h);}
/* The speed in the colour of the game's own number: 20x7 pixels around the middle of its 16x7 place, which the displays of all frames
 * have room for (older_frames.py) */
static void fh_small_number(u32 hundred,s32 *node)
{
 static const u8 parts[10]={0x7d,0x50,0x37,0x57,0x5a,0x4f,0x6f,0x51,0x7f,0x5f};
 static const u8 part[7][4]={{0,0,5,1},{0,3,5,1},{0,6,5,1},{0,0,2,4},{3,0,2,4},{0,3,2,4},{3,3,2,4}};
 u32 long_=hundred>=1000,value=long_?hundred/10:hundred,layer=(u16)node[13],unit=100;
 s32 x=node[2]-2,y=node[3];
 for(u32 i=0;i<3;i++,unit/=10){
  LOOP_PAD();
  u32 on=parts[value/unit%10];
  for(u32 k=0;k<7;k++){
   LOOP_PAD();
   if(!(on&(1u<<k)))continue;
   short rect[4]={(short)(x+part[k][0]),(short)(y+part[k][1]),part[k][2],part[k][3]};fh_native_rect(rect,skin.speed_colour,node[8],layer);
  }
  x+=6;
  if(i==long_){short dot[4]={(short)x,(short)(y+6),2,1};fh_native_rect(dot,skin.speed_colour,node[8],layer);x+=3;}
 }
}
static u32 fh_hud(u32 side,s32 *node)
{
 if(!fh_floating(side))return 0;
 if(fh_side_visible(side)&&node[8]>0)fh_small_number(fh_div((unsigned long long)fhs.units[side]+2000,4000),node);
 return 1;
}
/* score = the number of the score's callback there; 10, and 18 in the last, is the BPM's first digit */
#define FH_TEMPO(node) (tempo_range(node),fight_frame(node))
#define FH_HUD(name,body,test,side,score) unsigned long long name(FS_ARGS){s32 *node=(s32 *)(unsigned long)a;if(node[0]==10)FH_TEMPO(node);if(node[0]==(score)&&ex_score_hud((side),node))return 0;if((test)&&fh_hud((side),node))return 0;return body(FS_PASS);}
FH_HUD(fhs_hud0_call,fhs_hud0_body,node[0]==5,1,3)
FH_HUD(fhs_hud1_call,fhs_hud1_body,node[0]==5,0,3)
FH_HUD(fhs_hud2_call,fhs_hud2_body,node[0]==3,0,4)
FH_HUD(fhs_hud3_call,fhs_hud3_body,node[0]==3,0,4)
FH_HUD(fhs_hud4_call,fhs_hud4_body,node[0]==3,0,4)
unsigned long long fhs_hud5_call(FS_ARGS)
{
 s32 *node=(s32 *)(unsigned long)a;
 if(node[0]>=100&&party_play_on())return party_play_hud(node);
 if(node[0]==100)return arcade_hud(node);
 if(node[0]==18)FH_TEMPO(node);
 if((node[0]==5||node[0]==11)&&ex_score_hud(node[0]==5,node))return 0;
 if((node[0]==3||node[0]==13)&&fh_hud(node[0]==3,node))return 0;
 return fhs_hud5_body(FS_PASS);
}

unsigned long long fhs_bar_index(FS_ARGS)
{
 u32 side=(u32)a;if(!fh_floating(side))return fhs_index_body(FS_PASS);
 return fh_nearest(fhs.units[side]);
}
