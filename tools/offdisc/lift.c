/* LIFT: visual hit-line displacement only. No clocks, hit windows, audio,
 * input sampling or note-event mutation. The original input owner supplies
 * cover motion; LIFT and SUD keep independent lengths and white numbers. */
#ifndef RM_ACTIVE
#define RM_ACTIVE(bit) 0                /* host tests: no ReMOD */
#endif
u32 lift_y[2];
static u32 lift_route_mask;
static u32 lift_on(u32 side){return side<2&&!RM_ACTIVE(RM_LIFT)&&fs_word(0x2ad5e8)&&(fh_active_mask()&(1u<<side))&&menu_control.options.lift[fs_dp()?0:side];}
static u32 lift_pixels(u32 side){if(!lift_on(side))return 0;u32 n=menu_control.options.lift_height[fs_dp()?0:side];return n>265?265:n;}
#define LIFT_SPAN_NONE 321
/* A new song: SUD+ that was put away comes back at its own height, as the lines noted then were those of another LIFT */
static void toggle_forget(void){for(u32 i=0;i<4;i++){LOOP_PAD();fh_store(&menu_control.options.lift_span[i],LIFT_SPAN_NONE);}}
/* The way in: what is under the line comes up from the keys while the lanes do, in this many frames */
#define LIFT_RISE 12
#define LIFT_REMOD(side) (*(volatile s32 *)(unsigned long)(0xfa7f0+(side)*4))      /* ReMOD's height, by which it draws all that it lifts */
static struct {s32 left,remod[2];} lift_way;
static s32 lift_shown(s32 n){return n-n*lift_way.left*lift_way.left/(LIFT_RISE*LIFT_RISE);}
static void lift_sync(void){for(u32 s=0;s<2;s++){LOOP_PAD();lift_y[s]=(u32)lift_shown((s32)lift_pixels(s));}}
void full_combo_lift(u8 *shown,u32 side){*(short *)(shown+0xa)=(short)-((s32)lift_pixels(side)+remod_lift(side));}
static void lift_prepare(void){lift_route_mask=0;lift_way.left=0;lift_sync();if(RM_ACTIVE(RM_LIFT)&&!accurate())toggle_forget();}
/* around a frame's cover update, in which ReMOD reads and moves its own */
static void lift_way_update(u32 after)
{
 u32 s,rises=lift_way.left>0;
 if(!after){
  if(rises&&RM_ACTIVE(RM_LIFT))for(s=0;s<2;s++){LOOP_PAD();LIFT_REMOD(s)=lift_way.remod[s];}
  if(fs_phase()<3){lift_way.left=LIFT_RISE;if(!rises&&RM_ACTIVE(RM_LIFT))for(s=0;s<2;s++){LOOP_PAD();lift_way.remod[s]=LIFT_REMOD(s);}}else if(rises)lift_way.left--;
 }else if(rises&&RM_ACTIVE(RM_LIFT))for(s=0;s<2;s++){LOOP_PAD();lift_way.remod[s]=LIFT_REMOD(s);LIFT_REMOD(s)=lift_shown(lift_way.remod[s]);}
}
/* SUD+ put away and back (START twice) as the arcade does it, for ReMOD's LIFT and floating hi-speed (MEGAMIX's own: fhs_cover_call).
 * Away: with LIFT the lines seen between the two covers are noted, and the hi-speed is fitted to the song's speed of this moment as if
 * SUD+ were still there; without LIFT it stays as it is. Back: with LIFT SUD+ comes back those lines above it, at the same hi-speed;
 * without, the hi-speed is fitted to the green number from before unless the player changed it meanwhile. */
#define REMOD_FLOATS(s) (RM_ACTIVE(RM_DETAIL)&&fs_word(0xf44d4)==0x27bdffe0&&fs_word(0xf4508)==0x27bdffe0&&fs_word(0xf7f00+(s)*4))
#define REMOD_LIFTS(s) (RM_ACTIVE(RM_LIFT)&&fs_word(0xfa1f0+(s)*4))
#define REMOD_GREEN(s) fs_word(0xf7f08+(s)*4)
#define REMOD_SEEN(s) fs_word(0xf7f18+(s)*4)                                       /* what it knows a change by */
#define REMOD_SPEED(s) fs_word(0xf7fa0+(s)*4)
#define remod_seen(s) ((u32 (*)(u32))0xf4198)(s)
#define remod_green(s) ((void (*)(u32))0xf44d4)(s)                                 /* green number from the hi-speed */
#define remod_speed(s) ((void (*)(u32))0xf4508)(s)                                 /* hi-speed from the green number */
#define LIFT_ROOM 304                   /* the two covers together, as ReMOD has it (0xfa44c) */
static struct {u32 speed[2],green[2],away_speed[2],away_green[2];s32 lift[2],cover[2];u8 shown[2];} toggle;
static void toggle_before(void)
{
 for(u32 s=0;s<2;s++){LOOP_PAD();toggle.speed[s]=REMOD_SPEED(s);toggle.green[s]=REMOD_GREEN(s);toggle.lift[s]=LIFT_REMOD(s);toggle.cover[s]=FH_COVER(s);toggle.shown[s]=FH_VISIBLE(s)!=0;}
}
static void toggle_after(void)
{
 for(u32 s=0;s<2;s++){LOOP_PAD();
  u32 shown=FH_VISIBLE(s)!=0,lift=REMOD_LIFTS(s),floats=REMOD_FLOATS(s);
  if(!fhs.live||!(fhs.mask&(1u<<s))||!fh_sudden(s)||shown==toggle.shown[s]||!(lift||floats))continue;
  u32 *span=&menu_control.options.lift_span[fh_profile(s)],fit=shown?toggle.speed[s]==toggle.away_speed[s]&&toggle.away_green[s]&&!lift:lift;
  if(lift&&!shown){s32 lines=320-toggle.cover[s]-toggle.lift[s];fh_store(span,lines<0?0:(u32)lines);}
  if(lift&&shown&&*span<=320){s32 cover=320-(s32)*span-LIFT_REMOD(s);if(cover>0)FH_COVER(s)=cover>LIFT_ROOM-LIFT_REMOD(s)?LIFT_ROOM-LIFT_REMOD(s):cover;}
  if(!floats)continue;
  REMOD_SPEED(s)=toggle.speed[s];
  if(fit){REMOD_GREEN(s)=shown?toggle.away_green[s]:toggle.green[s];FH_VISIBLE(s)=1;remod_speed(s);FH_VISIBLE(s)=shown;}
  if(!shown){toggle.away_speed[s]=REMOD_SPEED(s);toggle.away_green[s]=toggle.green[s];}
  remod_green(s);REMOD_SEEN(s)=remod_seen(s);
 }
}
extern unsigned long long lift_hidden_body(FS_ARGS);
static u32 hid_masked;                  /* hidden.c: players whose HID+ the game must not see now */
unsigned long long lift_hidden_call(FS_ARGS){return lift_on((u32)a)||((u32)a<2&&hid_masked&(1u<<(u32)a))?0:lift_hidden_body(FS_PASS);}
/* The arcade's own plate there, in ACCURACY MODE: one half of it in three parts in the notes' container, where the
 * Builder found it (sirius_play.py PLATE) */
static u32 lift_plate(s32 y,s32 blend,const short *clip,s32 layer)
{
 static const u16 parts[2][3]={{144,145,582},{143,144,581}};
 u32 narrow=*(u8 *)(unsigned long)(fs_word(0x2ad5e8)+5)!=0;s32 width=narrow?144:233,zoom=narrow?100:162;
 if(!accurate())return 0;
 for(s32 k=0;k<6;k++){LOOP_PAD();
  u32 plate=(narrow?109u:146u)<<16|parts[narrow][k>>1];s32 right=k&1;short size[4];
  ((void (*)(u32,short *))0x12fe80)(plate,size);
  if(size[2]!=72||size[3]!=107)return 0;
  fs_native_glyph(plate,clip[0]+right*width,y+(k>>1)*107,right?-zoom:zoom,100,0,0,100,0,blend,clip,layer);
 }
 return 1;
}
/* ReMOD's draw of the lane cover under its lifted line, from the launcher's remod_apply: cut to the clip */
s32 lift_cover(u32 sprite,s32 x,s32 y,s32 zoom_x,s32 zoom_y,s32 px,s32 py,s32 seen,s32 under,s32 blend,const short *clip,s32 layer)
{
 if(lift_plate(y,blend,clip,layer))return 0;
 if(!skin.lift_classic)return fs_native_glyph(sprite,x,y,zoom_x,zoom_y,px,py,seen,under,blend,clip,layer);
 fh_native_rect(clip,0,100,layer);return 0;
}
static u32 lift_cover_ready(u32 id){
 u32 n=fs_word(0x2ad030);if(n>64)return 0;
 for(u32 i=0;i<n;i++){LOOP_PAD();u32 *p=(u32 *)(unsigned long)(0x34aa80+i*0x228);if(p[0x84]==id&&p[0]&&p[3])return 1;}return 0;
}
static void lift_draw(void){
 u32 hud=fs_word(0x2ad5e8),phase=fs_phase();if(!hud||phase<2||phase>=8||!fs_font_ready())return;
 u32 layout=fs_word(hud);if(layout>5)return;u32 wide=*(u8 *)(unsigned long)(hud+5),width=wide?144:233;
 for(u32 s=0;s<2;s++){LOOP_PAD();if(!lift_on(s))continue;u32 dy=lift_y[s],id=ca_cover_id((u8 *)(unsigned long)hud,s);
  s32 x=*(short *)(unsigned long)(0x2815a0+layout*4+s*2),line=321-(s32)dy;
  short clip[4]={(short)x,(short)line,(short)width,(short)dy};
  if(dy&&(skin.lift_classic||lift_cover_ready(id))){
   /* Reuse this player's already resident SUD texture. Match native
    * asymmetric-cover orientation; keep clipping in physical lane space.
    *12FDD0 arg10 is blend mode, arg12 is priority (not the reverse).
    * Priority15: behind READY9/judgement10/bombs11, above notes16/beams25. */
   u32 mirror=(ca.cover[s]==10||ca.cover[s]==12)&&!*(u8 *)(unsigned long)(hud+6+s);
   lift_cover(id<<16,x+(mirror?(s32)width:0),line,mirror?-100:100,100,0,0,100,0,0,clip,15);
   short red[4]={(short)x,(short)(line-2),(short)width,2};
   /*137EC0 accepts RRGGBB, then packs GS low-byte red.*/
   fh_native_rect(red,0xc02020,100,15);
  }
  if(!FH_HOLD(s))continue;
  char text[12];unsigned n=0;u32 wn=dy*1000/320;
  mm_number(text,11,&n,wn);fs_text(text,0,x+width/2-43,line+7,100);
  n=0;u32 units=fh_floating(s)?fhs.units[s]:fh_step(s),gn=fh_green(s,fh_bpm_for(s),units);
  mm_number(text,11,&n,gn);fs_text(text,2,x+width/2+7,line+7,100);
  fs_text("L",0,x+width/2-61,line+7,100);
 }
}
