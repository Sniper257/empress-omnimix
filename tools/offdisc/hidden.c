/* SUDDEN+ with HIDDEN+. The game keeps one height and one switch for the two; the pair's heights are ours (arcade_covers.c). SUD+ has the
 * game's own, so the game sees SUD+ alone wherever hid_masked is set. */
#define HID_SUDDEN(s) (((u32 (*)(u32))0x205910)(s))
#define HID_TURN(s) ((s32)((u32 (*)(u32))0x130710)(s)-(s32)((u32 (*)(u32))0x1306d0)(s)) /* +1: the way HID+ grows */
#define HID_DIGITAL(s) (((u32 (*)(u32))0x13a9c0)(s))                                  /* keys, not a turntable */
static struct {u32 pair;short cover[2];u8 hold[2];} hid;
static s32 ac_hidden(u32);static void ac_numbers(const u8 *);
static u32 hid_pair(u32 s){return ac_on()&&!lift_on(s)&&(fh_active_mask()&(1u<<s))&&HID_SUDDEN(s)&&lift_hidden_body(s,0,0,0,0,0,0,0);}
static void hid_mask(void){hid.pair=0;for(u32 s=0;s<2;s++){LOOP_PAD();if(hid_pair(s))hid.pair|=1u<<s;}hid_masked=hid.pair;}
/* The passes that draw SUD+ and the lifted line: the game sees SUD+ alone and prints no number of its own */
static void hid_alone(void){hid_mask();if(ac_on())for(u32 s=0;s<2;s++){LOOP_PAD();hid.hold[s]=FH_HOLD(s);FH_HOLD(s)=0;}}
static void hid_unmask(void){hid_masked=0;if(ac_on())for(u32 s=0;s<2;s++){LOOP_PAD();FH_HOLD(s)=hid.hold[s];}}
#ifdef USB_HID
int usb_input_turned(unsigned port,int *lines);
#else
static int usb_input_turned(unsigned port,int *lines){(void)port;(void)lines;return 0;}
#endif
/* The game's own pace: one line each ten counts, faster after 24. The line that is due, or 0. */
static s32 cover_pace(u32 s,s32 turn,s32 *held){
 s32 count=turn>0?*held:-*held,next;
 if(!turn)return *held=0;
 if(count<0)count=0;
 next=count;if(HID_DIGITAL(s)&&next<10)next+=10;
 next+=next<24?1:10;if(next>30000)next=30000;
 *held=turn>0?next:-next;
 return next/10<=count/10&&next<30000?0:turn;
}
/* The game draws HID+ at the pair's height: its own height meanwhile. All numbers are ours */
static void hid_draw_begin(void){
 if(!ac_on())return;
 hid_mask();hid_masked=0;
 for(u32 s=0;s<2;s++){LOOP_PAD();
  hid.cover[s]=FH_COVER(s);hid.hold[s]=FH_HOLD(s);FH_HOLD(s)=0;
  if(hid.pair&(1u<<s))FH_COVER(s)=(short)ac_hidden(s);
 }
}
#define HID_NUMBER(text,colour,x,y) fs_native_small_text((u32)(unsigned long)(text),colour,x,y,100,0,0,0,11)    /* as the game's on its covers */
static void hid_draw_end(void){
 if(!ac_on())return;
 for(u32 s=0;s<2;s++){LOOP_PAD();FH_COVER(s)=hid.cover[s];FH_HOLD(s)=hid.hold[s];}
 ac_numbers(hid.hold);
}
