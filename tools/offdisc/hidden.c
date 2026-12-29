/* SUDDEN+ with HIDDEN+. The game keeps one height and one switch for the two; here they follow ReMOD's SUD+ with LIFT:
 * tapping START twice hides SUD+ alone, START with the turntable moves SUD+ while it shows and HID+ while it does not.
 * SUD+ keeps the game's own height and switch, so the game (and ReMOD) see SUD+ alone wherever hid_masked is set. */
#define HID_SUDDEN(s) (((u32 (*)(u32))0x205910)(s))
#define HID_TURN(s) ((s32)((u32 (*)(u32))0x130710)(s)-(s32)((u32 (*)(u32))0x1306d0)(s)) /* +1: the way HID+ grows */
#define HID_DIGITAL(s) (((u32 (*)(u32))0x13a9c0)(s))                                  /* keys, not a turntable */
#define HID_LOCKED(s) (RM_ACTIVE(RM_DETAIL)&&fs_word(0xf7fc0+(s)*4))                   /* ReMOD: display area lock */
#define HID_ALWAYS(s) (RM_ACTIVE(RM_DETAIL)&&(fs_word(0xf7fb8+(s)*4)&2))               /* ReMOD: numbers without START */
#define HID_REMOD_GREEN() (RM_ACTIVE(RM_LIFT)&&fs_word(0xf7800)==0x27bdffd0&&fs_word(0xf7808)==0xafa40010)
#define HID_MOST 192                    /* ReMOD's most LIFT */
#define HID_ROOM 304                    /* the two together, as ReMOD's SUD+ and LIFT */
#define HID_FIRST 160                   /* the game's most for the pair */
static struct {u32 pair;s32 count[2];short cover[2];u8 visible[2],hold[2];} hid;
static u32 hid_pair(u32 s){return s<2&&!lift_on(s)&&(fh_active_mask()&(1u<<s))&&HID_SUDDEN(s)&&lift_hidden_body(s,0,0,0,0,0,0,0);}
static u32 *hid_slot(u32 s){return &menu_control.options.hid_height[fh_profile(fs_dp()&&fh_links(1)?0:s)];}
static u32 hid_height(u32 s){
 u32 h=*hid_slot(s);if(h>320){s32 cover=FH_COVER(s);h=cover<0?0:cover>HID_FIRST?HID_FIRST:(u32)cover;}
 return h>HID_MOST?HID_MOST:h;
}
static void hid_mask(void){hid_masked=0;for(u32 s=0;s<2;s++){LOOP_PAD();if(hid_pair(s))hid.pair|=1u<<s;else hid.pair&=~(1u<<s);}hid_masked=hid.pair;}
/* The first song with the pair: both start at the height the game saved for it. */
static void hid_restore(void){for(u32 s=0;s<2;s++){LOOP_PAD();hid.count[s]=0;if(hid_pair(s)&&*hid_slot(s)>320)fh_store(hid_slot(s),hid_height(s));}}
/* The game's own pace: one line each ten counts, faster after 24. */
static void hid_move(u32 s){
 s32 turn=HID_TURN(s),count=turn>0?hid.count[s]:-hid.count[s],next;
 if(!turn){hid.count[s]=0;return;}
 if(count<0)count=0;
 next=count;if(HID_DIGITAL(s)&&next<10)next+=10;
 next+=next<24?1:10;if(next>30000)next=30000;
 hid.count[s]=turn>0?next:-next;
 if(next/10<=count/10&&next<30000)return;
 s32 h=(s32)hid_height(s)+turn,most=HID_ROOM-FH_COVER(s);if(most>HID_MOST)most=HID_MOST;
 if(h<0||(turn>0&&h>most))return;
 fh_store(hid_slot(s),(u32)h);
}
/* Around the game's cover update: which of the two START moves. The caller puts FH_HOLD back. */
static void hid_cover(void){
 hid_mask();
 for(u32 s=0;s<2;s++){LOOP_PAD();if(!(hid.pair&(1u<<s)))continue;
  s32 room=HID_ROOM-(s32)hid_height(s);if(FH_COVER(s)>room)FH_COVER(s)=(short)room;
  u32 moving=FH_HOLD(s)&&!FH_PULSE(s)&&!HID_LOCKED(s);
  if(moving&&!FH_VISIBLE(s)){hid_move(s);FH_HOLD(s)=0;continue;}
  hid.count[s]=0;
  if(moving&&FH_COVER(s)>=room&&HID_TURN(s)<0)FH_HOLD(s)=0;
 }
}
/* The game draws HID+ at the pair's height: its own height meanwhile. Its number is left out for the pair's own two, and
 * with ReMOD's LIFT, which has the number and the green one a few lines further down. */
static void hid_draw_begin(void){
 hid_mask();hid_masked=0;
 for(u32 s=0;s<2;s++){LOOP_PAD();
  hid.cover[s]=FH_COVER(s);hid.visible[s]=FH_VISIBLE(s);hid.hold[s]=FH_HOLD(s);
  if(RM_ACTIVE(RM_LIFT))FH_HOLD(s)=0;
  if(!(hid.pair&(1u<<s)))continue;
  u32 h=hid_height(s);FH_COVER(s)=(short)h;FH_VISIBLE(s)=h!=0;FH_HOLD(s)=0;
 }
}
#define HID_NUMBER(text,colour,x,y) fs_native_small_text((u32)(unsigned long)(text),colour,x,y,100,0,0,0,11)    /* as the game's on its covers */
static void hid_draw_end(void){
 u32 hud=fs_word(0x2ad5e8),layout=hud?fs_word(hud):6,wide=hud?*(u8 *)(unsigned long)(hud+5):0;
 for(u32 s=0;s<2;s++){LOOP_PAD();
  FH_COVER(s)=hid.cover[s];FH_VISIBLE(s)=hid.visible[s];FH_HOLD(s)=hid.hold[s];
  u32 h=hid.pair&(1u<<s)?hid_height(s):0;if(!h||layout>5||!(hid.hold[s]||HID_ALWAYS(s)))continue;
  s32 x=*(short *)(unsigned long)(0x2815a0+layout*4+s*2)+(wide?62:107),y=(RM_ACTIVE(RM_LIFT)?332:328)-(s32)h;char text[12];unsigned n=0;
  mm_number(text,11,&n,(int)(h*1000/320));HID_NUMBER(text,0,x,y);
  n=0;mm_number(text,11,&n,(int)(HID_REMOD_GREEN()?((u32 (*)(u32))0xf7800)(s):fh_green(s,fh_bpm_for(s),fh_floating(s)?fhs.units[s]:fh_step(s))));
  HID_NUMBER(text,2,x+40,y);
 }
}
