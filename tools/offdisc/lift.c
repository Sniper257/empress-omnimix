/* LIFT: how far the judgement line and all that goes with it stand higher. Its height: arcade_covers.c. */
u32 lift_y[2];
static u32 ac_on(void),ac_lifted(u32);static s32 ac_lift_height(u32);
static u32 lift_on(u32 side){return ac_on()&&side<2&&ac_lifted(side);}
static u32 lift_pixels(u32 side){return lift_on(side)?(u32)ac_lift_height(side):0;}
/* The way in: what is under the line comes up from the keys while the lanes do, in this many frames */
#define LIFT_RISE 12
#define LIFT_REMOD(side) (*(volatile s32 *)(unsigned long)(0xfa7f0+(side)*4))      /* ReMOD's height, by which it places FAST/SLOW */
static s32 lift_rise;
static void lift_way_update(void){if(fs_phase()<3)lift_rise=LIFT_RISE;else if(lift_rise)lift_rise--;}
static void lift_sync(void)
{
 for(u32 s=0;s<2;s++){LOOP_PAD();
  s32 n=(s32)lift_pixels(s);
  lift_y[s]=(u32)(n-n*lift_rise*lift_rise/(LIFT_RISE*LIFT_RISE));
  if(ac_on()&&RM_ACTIVE(RM_DETAIL))LIFT_REMOD(s)=(s32)lift_y[s];
 }
}
static void lift_prepare(void){lift_rise=0;lift_sync();}
void full_combo_lift(u8 *shown,u32 side){*(short *)(shown+0xa)=(short)-(s32)lift_pixels(side);}
extern unsigned long long lift_hidden_body(FS_ARGS);
static u32 hid_masked;                  /* hidden.c: players whose HID+ the game must not see now */
unsigned long long lift_hidden_call(FS_ARGS){return lift_on((u32)a)||((u32)a<2&&hid_masked&(1u<<(u32)a))?0:lift_hidden_body(FS_PASS);}
static u32 ac_plate(s32 y,s32 blend,const short *clip,s32 layer);
static u32 lift_cover_ready(u32 id){
 u32 n=fs_word(0x2ad030);if(n>64)return 0;
 for(u32 i=0;i<n;i++){LOOP_PAD();u32 *p=(u32 *)(unsigned long)(0x34aa80+i*0x228);if(p[0x84]==id&&p[0]&&p[3])return 1;}return 0;
}
/* Under the line: the arcade's plate in ACCURACY MODE, else SUD+'s cover, turned as there, or black. Over the notes and beams */
#define LIFT_LAYER 12
static void lift_draw(void)
{
 u32 hud=fs_word(0x2ad5e8),phase=fs_phase();if(!hud||phase<2||phase>=8||!fs_font_ready())return;
 u32 layout=fs_word(hud);if(layout>5)return;u32 wide=*(u8 *)(unsigned long)(hud+5),width=wide?144:233;
 for(u32 s=0;s<2;s++){LOOP_PAD();if(!lift_y[s]||!lift_on(s))continue;
  s32 x=*(short *)(unsigned long)(0x2815a0+layout*4+s*2),line=321-(s32)lift_y[s];u32 id=ca_cover_id((u8 *)(unsigned long)hud,s);
  short clip[4]={(short)x,(short)line,(short)width,(short)lift_y[s]};
  if(ac_plate(line,0,clip,LIFT_LAYER))continue;
  if(skin.lift_classic){fh_native_rect(clip,0,100,LIFT_LAYER);continue;}
  if(!lift_cover_ready(id))continue;
  u32 mirror=(ca.cover[s]==10||ca.cover[s]==12)&&!*(u8 *)(unsigned long)(hud+6+s);
  fs_native_glyph(id<<16,x+(mirror?(s32)width:0),line,mirror?-100:100,100,0,0,100,0,0,clip,LIFT_LAYER);
 }
}
