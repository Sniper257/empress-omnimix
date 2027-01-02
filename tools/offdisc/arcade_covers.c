/* The covers of ACCURACY MODE: SUDDEN+, HIDDEN+ and LIFT by the arcades' own rule, one for the three (SIRIUS 0x41e370 a song's start,
 * 0x41e480 START twice, 0x41e560 START with the turntable, 0x420610 the numbers; Resort Anthem 0x100590b0 to 0x10059990; Lincle
 * 0x1005a680 to 0x1005b0b0, 0x1002f7d0). The game's and ReMOD's own movers are left out and get the result to draw. Heights are in
 * lines of the lane, the arcades' number less one. All that is kept is apart from normal mode's. */
enum {AC_SUD=1,AC_HID=2,AC_LIFT=4};
#define AC_FULL 320
#define AC_FIRST 40                     /* of a cover that the last song was played without; Lincle keeps LIFT's */
#define AC_LEAST 16                     /* of SUD+ and HID+ */
#define AC_PAIR 160                     /* most of each, SUD+ and HID+ together */
#define AC_LIFT_MOST 304
#define AC_TWICE 15                     /* frames from START to START */
#define AC_SHADE 15                     /* START darkens the lanes by two a frame. Until they are light again a turn counts with START let go too */
#ifndef ARCADE_COVERS_TEST
#define AC_FORM_SUD(s) ((u32 (*)(u32))0x205970)(s)                                  /* 1 SUDDEN, 2 SUDDEN+ */
#define AC_FORM_HID(s) ((u32 (*)(u32))0x205a30)(s)                                  /* 1 HIDDEN, 2 HIDDEN+, 3 LIFT */
#define AC_SAVE() ((u32 *)(unsigned long)(fs_word(0x7945b8)+4))                     /* as options_of_player */
/* START twice with no cover, or with LIFT alone: SUD+ comes out and is the player's choice from now on */
static void ac_choose(u32 s)
{
 u32 styles=((u32 (*)(void))0x1686f0)(),style=((u32 (*)(u32))0x1959a0)(styles),save=((u32 (*)(void))0x1686d0)();
 ((void (*)(u32,u32,u32))0x1d8170)(((u32 (*)(u32,u32))0x198b30)(save,style),s,2);
 ((void (*)(u32,u32))0x2059a0)(s,2);
}
#endif
#define AC_SIRIUS() (skin.home_game==GAME_SIRIUS)
#define AC_KEEPS() (skin.home_game==GAME_LINCLE)                                     /* SUD+ that follows the hi-speed, LIFT's height */
/* bpm, tempo: the song's first, and whether it has changed */
static struct {s32 sud[2],hid[2],lift[2],seen[2],twice[2],pace[2],shade[2],turned[2];u32 speed[2],tap[2],bpm,tempo,fit;u8 out[2],start[2],select[2];} ac;
static u32 ac_on(void){return accurate()&&fhs.live&&fhs.mask;}
static u32 ac_owner(u32 s){return fs_dp()?0:s;}                                      /* DOUBLE has one cover for both halves */
static u32 ac_kinds(u32 s){return (AC_FORM_SUD(s)==2?AC_SUD:0u)|(AC_FORM_HID(s)==2?AC_HID:AC_FORM_HID(s)==3?AC_LIFT:0u);}
static s32 ac_between(s32 v,s32 least,s32 most){return v<least?least:v>most?most:v;}
/* of the lane, with all covers that are out or with LIFT alone */
static s32 ac_lines(u32 s,u32 kinds)
{
 u32 o=ac_owner(s);s32 n=AC_FULL+1;
 if(kinds&AC_SUD)n-=ac.sud[o]+1;
 if(kinds&AC_HID)n-=ac.hid[o]+1;
 if(kinds&AC_LIFT)n-=ac.lift[o]+1;
 return n>0?n:0;
}
/* One line in one frame is AC_SCALE over this: the lanes' pace at the song's speed of this moment */
#define AC_SCALE 65536000u
static u32 ac_pace(u32 s){u32 bpm=fh_bpm_for(s);return bpm>100000?0:bpm*301*(fh_step(s)/100000);}
static u32 ac_green(u32 s,s32 lines){u32 pace=ac_pace(s);return pace?((u32)lines*(AC_SCALE/100)+pace-1)/pace:0;}
/* Lincle: the time that the notes are seen, in 1/1000 frames, and SUD+ for it */
static void ac_keep(u32 o,u32 kinds)
{
 if(!AC_KEEPS())return;
 u32 pace=ac_pace(o),time=pace?fh_div(fh_mul((u32)ac_lines(o,kinds),AC_SCALE)+pace-1,pace):0;
 if(time)fh_store(&menu_control.options.ac_time[o],time>999999?999999:time);
}
static void ac_follow(u32 o,u32 kinds)
{
 if(menu_control.options.ac_follow[o]!=1||(kinds&(AC_SUD|AC_HID))!=AC_SUD||!menu_control.options.ac_time[o])return;
 s32 lines=ac_lines(o,kinds&AC_LIFT)-1-(s32)fh_div(fh_mul(menu_control.options.ac_time[o],ac_pace(o)),AC_SCALE);
 ac.sud[o]=lines<AC_LEAST?AC_LEAST:lines;
}
static void ac_limits(u32 o,u32 kinds)
{
 s32 most=(kinds&(AC_SUD|AC_HID))==(AC_SUD|AC_HID)?AC_PAIR:AC_FULL;
 ac.lift[o]=ac_between(ac.lift[o],0,AC_LIFT_MOST);
 ac.hid[o]=ac_between(ac.hid[o],AC_LEAST,most);
 if(kinds&AC_SUD&&(ac.out[o]||AC_SIRIUS()))ac.sud[o]=ac_between(ac.sud[o],AC_LEAST,kinds&AC_LIFT?AC_FULL-ac.lift[o]:most);
}
/* what the game and ReMOD draw by, and what is kept */
static void ac_show(u32 s,u32 kinds)
{
 u32 o=ac_owner(s);
 FH_COVER(s)=(short)(kinds&AC_SUD?ac.sud[o]:kinds&AC_HID?AC_FULL-ac.hid[o]:AC_FIRST);
 FH_VISIBLE(s)=ac.out[o]&&kinds&(AC_SUD|AC_HID);
 fh_byte(0x2ad568+s)=0;
 if(RM_ACTIVE(RM_LIFT))LIFT_REMOD(s)=kinds&AC_LIFT?ac.lift[o]:0;
 if(s!=o)return;
 fh_store(&menu_control.options.ac_cover[o],kinds&AC_SUD?(u32)ac.sud[o]:AC_FIRST);
 if(kinds&AC_LIFT||!AC_KEEPS())fh_store(&menu_control.options.ac_lift[o],kinds&AC_LIFT?(u32)ac.lift[o]:AC_FIRST);
}
static s32 ac_hidden(u32 s){return ac.hid[ac_owner(s)];}
static void ac_start(void)
{
 for(u32 s=0;s<2;s++){LOOP_PAD();if(!(fh_active_mask()&(1u<<s)))continue;
  u32 o=ac_owner(s),kinds=ac_kinds(s);
  if(s==o){
   ac.sud[o]=kinds&AC_SUD?(s32)menu_control.options.ac_cover[o]:AC_FIRST;
   ac.lift[o]=kinds&AC_LIFT||AC_KEEPS()?(s32)menu_control.options.ac_lift[o]:AC_FIRST;
   if(!(kinds&AC_HID)||!ac.hid[o])ac.hid[o]=AC_FIRST;
   if((kinds&(AC_SUD|AC_HID))==(AC_SUD|AC_HID)){if(AC_SIRIUS()&&ac.sud[o]>ac.hid[o])ac.sud[o]=ac.hid[o];ac.hid[o]=ac.sud[o];}
   ac.out[o]=1;ac.twice[o]=ac.seen[o]=ac.shade[o]=ac.turned[o]=0;ac.speed[o]=fh_step(o);
  }
  ac.pace[s]=0;ac.tap[s]=0;ac.start[s]=ac.select[s]=1;
  ac_limits(o,kinds);ac_show(s,kinds);
 }
 ac.bpm=ac.tempo=0;ac.fit=1;
}
static u32 ac_twice(u32 o,u32 kinds)
{
 ac.out[o]^=1;
 if((kinds&(AC_SUD|AC_LIFT))==(AC_SUD|AC_LIFT)){
  if(ac.out[o]){
   /* with no line between them before, the others leave SUD+ where it was */
   if(AC_SIRIUS()||ac.seen[o]<AC_FULL)ac.sud[o]=ac.seen[o]>=ac.lift[o]?ac.seen[o]-ac.lift[o]:-1;
   ac_keep(o,kinds);
  }
  else ac.seen[o]=ac.sud[o]+ac.lift[o];
 }
 if(AC_FORM_SUD(o)||(AC_FORM_HID(o)&&!(kinds&AC_LIFT))||fh_fixed())return kinds;
 for(u32 s=0;s<2;s++){LOOP_PAD();if(ac_owner(s)==o&&fh_active_mask()&(1u<<s))ac_choose(s);}
 ac.out[o]=1;
 return kinds|AC_SUD;
}
/* A side's turn in lines, clockwise up; a turntable that only says which way it turns moves at the game's own pace */
static s32 ac_turn(u32 s)
{
 int lines;s32 way=HID_TURN(s);
 if(usb_input_turned(s,&lines))return lines;
 if(!FH_HOLD(s))way=0;
 return cover_pace(s,way,&ac.pace[s]);
}
static void ac_update(void)
{
 if(fs_phase()>=6)return;
 u32 mask=fh_active_mask(),dp=fs_dp();
 if(fs_phase()>=5){if(!ac.bpm)ac.bpm=(u32)fh_bpm();ac.tempo|=ac.bpm!=(u32)fh_bpm();}
 for(u32 o=0;o<(dp?1u:2u);o++){LOOP_PAD();if(!(mask&(1u<<o)))continue;
  u32 kinds=ac_kinds(o),start=fh_start(o),select=fh_select(o),held=FH_HOLD(o);s32 turn=ac_turn(o);
  if(dp){start|=fh_start(1);select|=fh_select(1);held|=FH_HOLD(1);turn+=ac_turn(1);}
  if(start&&!ac.start[o]){
   if(ac.twice[o]&&!(AC_SIRIUS()&&ac.twice[o]>AC_TWICE-3)){ac.twice[o]=0;kinds=ac_twice(o,kinds);}
   else ac.twice[o]+=AC_TWICE;
  }
  if(ac.twice[o])ac.twice[o]--;
  turn=ac.shade[o]?ac.turned[o]+turn:0;ac.turned[o]=held?0:turn;
  ac.shade[o]=ac_between(ac.shade[o]+(held?2:-2),0,AC_SHADE);
  if(held&&turn){
   /* SIRIUS turns a HID+ on that is put away */
   if(kinds&AC_SUD&&ac.out[o])ac.sud[o]-=turn;
   else if(kinds&AC_LIFT)ac.lift[o]+=turn;
   if(kinds&AC_HID&&(ac.out[o]||AC_SIRIUS()))ac.hid[o]+=kinds&AC_SUD?-turn:turn;
   ac_limits(o,kinds);
   if(kinds)ac_keep(o,kinds);
  }
  if(AC_KEEPS()){
   u32 speed=fh_step(o),whole=kinds&AC_SUD&&ac.out[o]&&!(kinds&AC_HID)&&!ac.tempo;
   if(select&&!ac.select[o]&&start&&whole&&!QUIT_AT_ONCE)ac.tap[o]=1;
   else if(ac.tap[o]&&(!start||!whole||ac.tap[o]>FH_TAP_FRAMES))ac.tap[o]=0;
   else if(ac.tap[o]&&select)ac.tap[o]++;
   else if(ac.tap[o]){ac.tap[o]=0;fh_store(&menu_control.options.ac_follow[o],menu_control.options.ac_follow[o]!=1);ac_keep(o,kinds);}
   if(((ac.fit&&!fhs.need_start)||speed!=ac.speed[o])&&!ac.tempo)ac_follow(o,kinds);
   ac.speed[o]=speed;
  }
  ac_limits(o,kinds);
  ac.start[o]=start!=0;ac.select[o]=select!=0;
  for(u32 s=o;s<(dp?2u:o+1);s++){LOOP_PAD();FH_PULSE(s)=0;ac_show(s,ac_kinds(s));}
 }
 if(!fhs.need_start)ac.fit=0;
}
#ifndef ARCADE_COVERS_TEST
/* The arcade's own pictures in the notes' container, where the Builder found them (sirius_play.py PLATE, DIGITS): one half of the plate
 * under LIFT in six parts, the ten white digits and the ten green ones */
static u32 ac_picture(u32 n,s32 w,s32 h)
{
 static const u16 pictures[2][8]={{27,34,35,37,78,113,144,145},{26,33,34,36,77,112,143,144}};
 u32 narrow=*(u8 *)(unsigned long)(fs_word(0x2ad5e8)+5)!=0,id=(narrow?109u:146u)<<16|pictures[narrow][n];short size[4];
 ((void (*)(u32,short *))0x12fe80)(id,size);
 return size[2]==w&&size[3]==h?id:0;
}
static u32 ac_plate(s32 y,s32 blend,const short *clip,s32 layer)
{
 u32 parts[6];s32 width=clip[2],zoom=(width*100+143)/144;
 if(!accurate())return 0;
 for(u32 k=0;k<6;k++){LOOP_PAD();if(!(parts[k]=ac_picture(k,72,51)))return 0;}
 for(s32 k=0;k<12;k++){LOOP_PAD();s32 right=k&1;
  fs_native_glyph(parts[k>>1],clip[0]+right*width,y+(k>>1)*51,right?-zoom:zoom,100,0,0,100,0,blend,clip,layer);
 }
 return 1;
}
#define AC_LAYER 11
static void ac_digits(u32 v,u32 green,s32 x,s32 y)
{
 u32 strip=ac_picture(6+green,60,8),places=v<1000?3:4;
 for(u32 k=places;k--;v/=10){LOOP_PAD();
  short clip[4]={(short)(x+(s32)k*5),(short)y,6,8};
  if(strip)fs_native_glyph(strip,clip[0]-(s32)(v%10)*6,y,100,100,0,0,100,0,0,clip,AC_LAYER);
  else {char digit[2]={(char)('0'+v%10),0};HID_NUMBER(digit,green*2,x-2+(s32)green*15+(s32)k*10,y+2);}
 }
}
static void ac_row(u32 s,s32 height,s32 lines,s32 x,s32 y)
{
 u32 white=(u32)height*1000/AC_FULL;
 ac_digits(white>999?999:white,0,x,y);ac_digits(ac_green(s,lines),1,x+25,y);
}
/* while START is held, at every cover that is out */
static void ac_numbers(const u8 *held)
{
 u32 hud=fs_word(0x2ad5e8),layout=hud?fs_word(hud):6;if(layout>5)return;
 for(u32 s=0;s<2;s++){LOOP_PAD();
  if(!held[s]||!(fh_active_mask()&(1u<<s)))continue;
  u32 o=ac_owner(s),kinds=ac_kinds(s),out=ac.out[o]?kinds:kinds&AC_LIFT;
  s32 x=*(short *)(unsigned long)(0x2815a0+layout*4+s*2)+(*(u8 *)(unsigned long)(hud+5)?64:109),lines=ac_lines(s,out);
  if(out&AC_SUD)ac_row(s,ac.sud[o],lines,x,ac.sud[o]-9);
  if(out&AC_HID)ac_row(s,ac.hid[o],lines,x,323-ac.hid[o]);
  if(out&AC_LIFT)ac_row(s,ac.lift[o],lines,x,323-ac.lift[o]);
 }
}
/* HIDDEN+'s picture: the arcades turn five of their covers upside down there, 0, 16, 21, 22 and 23 (SIRIUS 0x4fb39c, lane%03d in the
 * others' tables), by the number that the choice has there too or that of the arcade's own (customize_assets.c) */
s32 hid_cover_draw(u32 sprite,s32 x,s32 y,s32 zoom_x,s32 zoom_y,s32 px,s32 py,s32 seen,s32 under,s32 blend,const short *clip,s32 layer)
{
 s32 own=skin.home_game?ca_own_cover(ca.pick[2]):-1,late=own-(AC_SIRIUS()?3:1);u32 n=(u32)ca.cover[cs_style()==1];
 if(ac_on()&&(own>=0?late==0||late==1:n==0||n==16||(n>=21&&n<=23))){y+=AC_FULL+1;zoom_y=-zoom_y;}
 return fs_native_glyph(sprite,x,y,zoom_x,zoom_y,px,py,seen,under,blend,clip,layer);
}
#endif
/* The forms chosen in the two modes are kept apart: the save has those of the mode that is on, the settings the other's (four play
 * styles a player, each SUDDEN's value and HIDDEN's). They change places in select music, where the settings are written at once. */
static void ac_forms(void)
{
 struct mm_options *kept=&menu_control.options;
 if(!skin.home_game||kept->ac_mode==(unsigned)accurate())return;
 u32 *of=AC_SAVE();
 for(u32 p=0;p<2;p++){LOOP_PAD();
  u32 now=0;
  for(u32 k=0;k<4;k++){LOOP_PAD();
   u32 *form=of+(k*2+p)*14,other=kept->ac_forms[p]>>k*4&15;
   now|=((form[4]&3)|(form[3]&3)<<2)<<k*4;
   form[4]=other&3;form[3]=other>>2;
  }
  fh_store(&kept->ac_forms[p],now);
 }
 fh_store(&kept->ac_mode,accurate());
}
extern unsigned long long covers_end_body(FS_ARGS);
unsigned long long covers_end_call(FS_ARGS){return ac_on()?0:covers_end_body(FS_PASS);}
