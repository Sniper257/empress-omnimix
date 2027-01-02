/* The covers of ACCURACY MODE: SUDDEN+, HIDDEN+ and LIFT by the arcades' own rule, one for the three (SIRIUS 0x41e370 a song's start,
 * 0x41e480 START twice, 0x41e560 START with the turntable, 0x420610 the numbers; Resort Anthem 0x100590b0 to 0x10059990; Lincle
 * 0x1005a680 to 0x1005b0b0, 0x1002f7d0). The game's and ReMOD's own movers are left out and get the result to draw. Heights are in
 * lines of the lane, the arcades' number less one. All that is kept is apart from normal mode's. SUD+ and HID+ have a height for each
 * song, as EMPRESS's own have. */
enum {AC_SUD=1,AC_HID=2,AC_LIFT=4};
#define AC_FULL 320
#define AC_FIRST 40                     /* of a cover in a song without one of its own, and of LIFT after a song without it; Lincle keeps LIFT's */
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
/* A song is known by its first chart (chart_identity_row) */
static void ac_song_key(u8 *key)
{
 s32 row=song_catalog_row(SONG_OVERRIDE>=0?SONG_OVERRIDE:song_now());const u8 *id=0;
 for(s32 k=0;k<10&&!id&&row>=0;k++){LOOP_PAD();id=chart_identity_row(row,k/5,k%5);}
 for(u32 i=0;i<8;i++){LOOP_PAD();key[i]=id?id[i]:0;}
}
#endif
#define AC_SIRIUS() (skin.home_game==GAME_SIRIUS)
#define AC_KEEPS() (skin.home_game==GAME_LINCLE)                                     /* LIFT's height */
#define AC_TIME 30000u                                                               /* EMPRESS's first for TYPE B, green number 300 */
static struct {s32 sud[2],hid[2],lift[2],seen[2],twice[2],pace[2],shade[2],turned[2];u32 speed[2][2],type[2],fit;u8 out[2],start[2],song[8];} ac;
static u32 ac_on(void){return accurate()&&fhs.live&&fhs.mask;}
static u32 ac_owner(u32 s){return fs_dp()&&fh_links(1)?0:s;}                         /* EMPRESS's LINK: one cover for both halves of DOUBLE */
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
/* EMPRESS's two kinds of SUD+, switched on its buttons (fhs_ab_set_call): TYPE A has its height, TYPE B goes with the hi-speed so that the
 * green number stays. It is kept as the time that the notes are seen, in 1/1000 frames. */
static u32 ac_type_b(u32 s){return menu_control.options.ac_follow[ac_owner(s)]==1;}
static void ac_set_type(u32 s,u32 b){fh_store(&menu_control.options.ac_follow[ac_owner(s)],b!=0);}
static void ac_keep(u32 o,u32 kinds)
{
 if(!ac_type_b(o)||!(kinds&AC_SUD)||!ac.out[o])return;
 u32 pace=ac_pace(o),time=pace?fh_div(fh_mul((u32)ac_lines(o,kinds),AC_SCALE)+pace-1,pace):0;
 if(time)fh_store(&menu_control.options.ac_time[o],time>999999?999999:time);
}
static void ac_follow(u32 o,u32 kinds)
{
 if((kinds&(AC_SUD|AC_HID))!=AC_SUD||fh_fixed())return;
 u32 time=menu_control.options.ac_time[o];
 s32 lines=ac_lines(o,kinds&AC_LIFT)-1-(s32)fh_div(fh_mul(time?time:AC_TIME,ac_pace(o)),AC_SCALE);
 ac.sud[o]=lines<AC_LEAST?AC_LEAST:lines;
}
/* The song's heights: one player's, each of two, each half of DOUBLE; for SUD+, HID+ and the two together */
static const u8 *ac_song(void){for(u32 i=0;i<8;i++){LOOP_PAD();if(ac.song[i])return ac.song;}return 0;}
static u32 ac_slot(u32 o,u32 kinds){return (fs_dp()?3+o:fh_active_mask()==3?1+o:0)*3+((kinds&(AC_SUD|AC_HID))==(AC_SUD|AC_HID)?2:kinds&AC_HID?1:0);}
static s32 ac_height(u32 o,u32 kinds){u32 h=song_height(ac_song(),ac_slot(o,kinds));return h<AC_LEAST||h>AC_FULL?AC_FIRST:(s32)h;}
static void ac_height_keep(u32 o,u32 kinds)
{
 s32 h=kinds&AC_SUD?ac.sud[o]:ac.hid[o];
 if(kinds&(AC_SUD|AC_HID)&&h!=ac_height(o,kinds))song_height_keep(ac_song(),ac_slot(o,kinds),(u32)h);
}
static void ac_song_end(void)
{
 for(u32 o=0;o<2;o++){LOOP_PAD();
  if(fh_active_mask()&(1u<<o)&&ac_owner(o)==o&&(ac_kinds(o)&(AC_SUD|AC_HID))&&((ac_kinds(o)&AC_HID)||!ac_type_b(o)))ac_height_keep(o,ac_kinds(o));
 }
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
 if(s!=o)return;
 if(kinds&AC_LIFT||!AC_KEEPS())fh_store(&menu_control.options.ac_lift[o],kinds&AC_LIFT?(u32)ac.lift[o]:AC_FIRST);
}
static s32 ac_hidden(u32 s){return ac.hid[ac_owner(s)];}
static u32 ac_lifted(u32 s){return fh_active_mask()&(1u<<s)&&ac_kinds(s)&AC_LIFT;}
static s32 ac_lift_height(u32 s){return ac.lift[ac_owner(s)];}
static void ac_start(void)
{
 ac_song_key(ac.song);
 for(u32 s=0;s<2;s++){LOOP_PAD();if(!(fh_active_mask()&(1u<<s)))continue;
  u32 o=ac_owner(s),kinds=ac_kinds(s);
  if(s==o){
   ac.sud[o]=ac.hid[o]=ac_height(o,kinds);
   ac.lift[o]=kinds&AC_LIFT||AC_KEEPS()?(s32)menu_control.options.ac_lift[o]:AC_FIRST;
   ac.out[o]=1;ac.twice[o]=ac.seen[o]=ac.shade[o]=ac.turned[o]=0;ac.type[o]=ac_type_b(o);
  }
  ac.pace[s]=0;ac.start[s]=1;ac.speed[o][s]=fh_step(s);
  ac_limits(o,kinds);ac_show(s,kinds);
 }
 ac.fit=1;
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
 u32 mask=fh_active_mask(),pair=fs_dp()&&fh_links(1);
 for(u32 o=0;o<(pair?1u:2u);o++){LOOP_PAD();if(!(mask&(1u<<o)))continue;
  u32 kinds=ac_kinds(o),start=fh_start(o),held=FH_HOLD(o);s32 turn=ac_turn(o);
  if(pair){start|=fh_start(1);held|=FH_HOLD(1);turn+=ac_turn(1);}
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
  u32 type=ac_type_b(o),fit=type!=ac.type[o]||(ac.fit&&!fhs.need_start);
  if(type!=ac.type[o]&&(kinds&(AC_SUD|AC_HID))==AC_SUD){if(type)ac_height_keep(o,kinds);else ac.sud[o]=ac_height(o,kinds);}
  ac.type[o]=type;
  for(u32 s=o;s<(pair?2u:o+1);s++){LOOP_PAD();u32 speed=fh_step(s);fit|=speed!=ac.speed[o][s];ac.speed[o][s]=speed;}
  if(fit&&type)ac_follow(o,kinds);
  ac_limits(o,kinds);
  ac.start[o]=start!=0;
  for(u32 s=o;s<(pair?2u:o+1);s++){LOOP_PAD();FH_PULSE(s)=0;ac_show(s,ac_kinds(s));}
 }
 if(!fhs.need_start)ac.fit=0;
}
#ifndef ARCADE_COVERS_TEST
/* The plate under LIFT, the arcade's own in the notes' container, where the Builder found it (sirius_play.py, PLATE): one half in six parts */
static u32 ac_picture(u32 n)
{
 static const u8 pictures[2][6]={{27,34,35,37,78,113},{26,33,34,36,77,112}};
 u32 narrow=*(u8 *)(unsigned long)(fs_word(0x2ad5e8)+5)!=0,id=(narrow?109u:146u)<<16|pictures[narrow][n];short size[4];
 ((void (*)(u32,short *))0x12fe80)(id,size);
 return size[2]==72&&size[3]==51?id:0;
}
static u32 ac_plate(s32 y,s32 blend,const short *clip,s32 layer)
{
 u32 parts[6];s32 width=clip[2],zoom=(width*100+143)/144;
 if(!accurate())return 0;
 for(u32 k=0;k<6;k++){LOOP_PAD();if(!(parts[k]=ac_picture(k)))return 0;}
 for(s32 k=0;k<12;k++){LOOP_PAD();s32 right=k&1;
  fs_native_glyph(parts[k>>1],clip[0]+right*width,y+(k>>1)*51,right?-zoom:zoom,100,0,0,100,0,blend,clip,layer);
 }
 return 1;
}
#define AC_TYPED(s) (!((u32 (*)(u32))0x205b60)(s))                                    /* REGUL SPEED has no TYPE A and B */
/* while START is held, at every cover that is out, in EMPRESS's own digits and places */
static void ac_numbers(const u8 *held)
{
 u32 hud=fs_word(0x2ad5e8),layout=hud?fs_word(hud):6;if(layout>5)return;
 for(u32 s=0;s<2;s++){LOOP_PAD();
  if(!held[s]||!(fh_active_mask()&(1u<<s)))continue;
  u32 o=ac_owner(s),kinds=ac_kinds(s),out=ac.out[o]?kinds:kinds&AC_LIFT,narrow=*(u8 *)(unsigned long)(hud+5)!=0;
  s32 lane=*(short *)(unsigned long)(0x2815a0+layout*4+s*2),x=lane+(narrow?62:107),green=(s32)ac_green(s,ac_lines(s,out));
  s32 height[3]={ac.sud[o],ac.hid[o],ac.lift[o]},row[3]={ac.sud[o]-7,328-ac.hid[o],328-ac.lift[o]};
  if(out&AC_SUD&&!(kinds&AC_HID)&&AC_TYPED(s))HID_NUMBER(ac_type_b(s)?"B":"A",0,lane+(narrow?17:27),row[0]);
  for(u32 k=0;k<3;k++){LOOP_PAD();
   if(!(out&(1u<<k)))continue;
   char text[12];unsigned n=0;s32 white=height[k]*1000/AC_FULL;
   mm_number(text,11,&n,white>999?999:white);HID_NUMBER(text,0,x,row[k]);
   n=0;mm_number(text,11,&n,green>9999?9999:green);HID_NUMBER(text,2,x+40,row[k]);
  }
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
unsigned long long covers_end_call(FS_ARGS){if(!ac_on())return covers_end_body(FS_PASS);ac_song_end();return 0;}
