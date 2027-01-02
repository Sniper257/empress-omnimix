/* The covers: SUDDEN+, HIDDEN+ and LIFT by the arcades' own rule, in the PS2 games each its own arcade's (SIRIUS 0x41e370 a song's start,
 * 0x41e480 START twice, 0x41e560 START with the turntable, 0x420610 the numbers; Resort Anthem 0x100590b0 to 0x10059990; Lincle
 * 0x1005a680 to 0x1005b0b0, 0x1002f7d0). The game's and ReMOD's own movers are left out and get the result to draw. Heights are in
 * lines of the lane, the arcades' number less one. ACCURACY MODE keeps all its own apart; SUD+ and HID+ have a height for each song there, as
 * EMPRESS's own have. Without it there is floating hi-speed besides, by the rule of a later arcade (LDJ 2026081900: 0x18090a1e0 START twice,
 * 0x18090bc70 START with the turntable, 0x18090b8f0 the switch, 0x180906ea0 the keys, 0x1808294d0 speed, 0x180829020 green number). That
 * one is OMNIMIX's for the covers too: its lane has 723 lines, SUD+ and HID+ at least 30, LIFT at most 600. */
enum {AC_SUD=1,AC_HID=2,AC_LIFT=4};
#define AC_FULL 320
#define AC_FIRST 40                     /* of a cover in a song without one of its own, and of LIFT after a song without it; Lincle keeps LIFT's */
#define AC_LEAST (skin.home_game?16:13) /* of SUD+ and HID+ */
#define AC_PAIR 160                     /* most of each, SUD+ and HID+ together */
#define AC_LIFT_MOST (skin.home_game?304:265)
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
#ifndef ARCADE_COVERS_TEST
/* EMPRESS's own kind of SUD+ and its green number, of this play style; ReMOD's page of detail options (4 floating, 16 lock, 32 and 64 when the
 * numbers show) at the end of a player's options */
#define AC_STYLE() ((u32 (*)(u32))0x1959a0)(((u32 (*)(void))0x1686f0)())
#define AC_GAME_SAVE() ((u32 (*)(void))0x168650)()
#define AC_GAME_TYPE(s) ((u32)fhs_ab_body(AC_GAME_SAVE(),AC_STYLE(),s,0,0,0,0,0)&255u)
#define AC_GAME_SET_TYPE(s,b) ((void)fhs_ab_set_body(AC_GAME_SAVE(),AC_STYLE(),s,b,0,0,0,0))
#define AC_GAME_GREEN(s) ((s32)(short)((u32 (*)(u32,u32,u32))0x19b3a0)(AC_GAME_SAVE(),AC_STYLE(),s))
#define AC_GAME_SET_GREEN(s,v) ((void (*)(u32,u32,u32,s32))0x19b450)(AC_GAME_SAVE(),AC_STYLE(),s,(v)>32767?32767:(v))
static u8 *ac_page(u32 s){return (u8 *)(unsigned long)(((u32 (*)(u32,u32))0x198b30)(((u32 (*)(void))0x1686d0)(),AC_STYLE())+s*0x38+0x37);}
/* ReMOD's height of LIFT, taken over once */
static u32 ac_page_lift(u32 s){u8 *page=ac_page(s);u32 height=page[-3];page[-3]=0;return height;}
#define AC_PAGE_LIFT(s) ac_page_lift(s)
#define AC_PAGE(s) ((u32)*ac_page(s))
#define AC_PAGE_FLOATS(s,on) (*ac_page(s)=(u8)((*ac_page(s)&~4u)|((on)?4u:0u)))
#define AC_PAGE_LOCKS(s,on) (*ac_page(s)=(u8)((*ac_page(s)&~16u)|((on)?16u:0u)))
#define AC_SET_STEP(s,n) ((void)fhs_index_set_body(s,n,0,0,0,0,0,0))
#define AC_LEAVES() fh_byte(0x2ad544)
#endif
#define AC_SIRIUS() (skin.home_game==GAME_SIRIUS)
#define AC_KEEPS() (skin.home_game==GAME_LINCLE)                                     /* LIFT's height */
#define AC_TIME 30000u                                                               /* EMPRESS's first for TYPE B, green number 300 */
static struct {u32 time[2],first[2],floats[2],tap[2],up[2],select[2],lock[2],info[2];s32 sud[2],hid[2],lift[2],seen[2],twice[2],pace[2],shade[2],turned[2];u32 speed[2][2],type[2],fit;u8 out[2],start[2],song[8];} ac;
static u32 ac_on(void){return fhs.live&&fhs.mask;}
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
static u32 ac_floats(u32 s){return s<2&&ac_on()&&ac.floats[ac_owner(s)];}
static u32 ac_units(u32 s){return ac_floats(s)?fhs.units[s]:fh_step(s);}
/* Hi-speed (400000 is 1.00), the time that a note is seen in 1/1000 frames and the lines that it passes meanwhile: with two of them the third, rounded up */
static u32 ac_third_at(u32 bpm,s32 lines,u32 other){unsigned long long by=fh_mul(bpm*301,other);return bpm>100000||lines<=0||!by?0:fh_div(fh_mul((u32)lines<<16,100000000u)+by-1,by);}
static u32 ac_third(u32 s,s32 lines,u32 other){return ac_third_at(fh_bpm_for(s),lines,other);}
/* rounded up as the arcades do; a floating speed is the nearest that the lanes have, and shows the number that it is for */
static u32 ac_green_at(u32 s,s32 lines,u32 bpm){u32 time=(ac_third_at(bpm,lines,ac_units(s))+(ac_floats(s)?50:99))/100;return time>9999?9999:time;}
static u32 ac_green(u32 s,s32 lines){return ac_green_at(s,lines,fh_bpm_for(s));}
/* EMPRESS's two kinds of SUD+, switched on its buttons (fhs_ab_set_call): TYPE A has its height, TYPE B goes with the hi-speed so that the
 * green number stays. It is kept as the time that the notes are seen, in 1/1000 frames. */
static u32 ac_type_b(u32 s){s=ac_owner(s);return !ac_floats(s)&&(accurate()?menu_control.options.ac_follow[s]==1:AC_GAME_TYPE(s)!=0);}
static void ac_set_type(u32 s,u32 b){s=ac_owner(s);if(accurate())fh_store(&menu_control.options.ac_follow[s],b!=0);else if(!ac_floats(s))AC_GAME_SET_TYPE(s,b!=0);}
/* Without ACCURACY MODE the green number is EMPRESS's own for TYPE B, which ReMOD's floating hi-speed has used as well */
static u32 ac_kept_time(u32 o)
{
 s32 green=accurate()?0:AC_GAME_GREEN(o);u32 time=accurate()?menu_control.options.ac_time[o]:green>0?(u32)green*100:0;
 return time?time:AC_TIME;
}
static void ac_keep_time(u32 o,u32 time)
{
 if(!time)return;
 ac.time[o]=time>999999?999999:time;
 if(accurate())fh_store(&menu_control.options.ac_time[o],ac.time[o]);
 else {s32 green=(s32)(ac.time[o]+50)/100;if(AC_GAME_GREEN(o)!=green)AC_GAME_SET_GREEN(o,green);}
}
/* The green number of this moment is the one to keep: for TYPE B while SUD+ is out, for floating hi-speed always */
static void ac_keep(u32 o,u32 kinds)
{
 if(ac_floats(o)||(ac_type_b(o)&&kinds&AC_SUD&&ac.out[o]))ac_keep_time(o,ac_third(o,ac_lines(o,kinds),ac_units(o)));
}
#define AC_SCALE 65536000u
static void ac_follow(u32 o,u32 kinds)
{
 if((kinds&(AC_SUD|AC_HID))!=AC_SUD||fh_fixed())return;
 s32 lines=ac_lines(o,kinds&AC_LIFT)-1-(s32)fh_div(fh_mul(ac.time[o],fh_bpm_for(o)*301*(fh_step(o)/100000)),AC_SCALE);
 ac.sud[o]=lines<AC_LEAST?AC_LEAST:lines;
}
/* Floating hi-speed: 0.50 to 10.00, for both halves with LINK's hi-speed */
#define AC_TICK 4000                    /* 0.01, a line of the turntable without a cover */
static void ac_speed(u32 o,s32 units)
{
 for(u32 s=o;s<(fs_dp()&&fh_links(1)?2u:o+1);s++){LOOP_PAD();fh_speed(s,units<0?0:(u32)units);}
 fh_store(&menu_control.options.speed[o],fhs.units[o]/4000);
}
static u32 ac_seen(u32 o,u32 kinds){return kinds&AC_LIFT||(ac.out[o]&&kinds&(AC_SUD|AC_HID));}
/* the speed for the green number that is kept; a cover put away counts while LIFT is there */
static void ac_fit(u32 o,u32 kinds){s32 lines=ac_lines(o,kinds);u32 units=ac_third(o,lines,ac.time[o]<1000?1000:ac.time[o]);if(units||!lines)ac_speed(o,(s32)units);}
static void ac_switch(u32 o,u32 kinds)
{
 ac_keep_time(o,ac_third(o,ac_lines(o,kinds),ac_units(o)));
 if(ac.floats[o])for(u32 s=o;s<(fs_dp()&&fh_links(1)?2u:o+1);s++){LOOP_PAD();u32 best=fh_nearest(fhs.units[s]);ac.floats[o]=0;AC_SET_STEP(s,best);}
 else {for(u32 s=o;s<(fs_dp()&&fh_links(1)?2u:o+1);s++){LOOP_PAD();fhs.units[s]=fh_step(s);}ac.floats[o]=1;}
 AC_PAGE_FLOATS(o,ac.floats[o]);
}
/* The song's heights: one player's, each of two, each half of DOUBLE; for SUD+, HID+ and the two together */
static const u8 *ac_song(void){for(u32 i=0;i<8;i++){LOOP_PAD();if(ac.song[i])return ac.song;}return 0;}
static u32 ac_slot(u32 o,u32 kinds){return (fs_dp()?3+o:fh_active_mask()==3?1+o:0)*3+((kinds&(AC_SUD|AC_HID))==(AC_SUD|AC_HID)?2:kinds&AC_HID?1:0);}
static u32 *ac_player_height(u32 o,u32 kinds){return kinds&AC_HID&&!(kinds&AC_SUD)?&menu_control.options.hid_height[fh_profile(o)]:&menu_control.options.cover[fh_profile(o)];}
static s32 ac_height(u32 o,u32 kinds){u32 h=accurate()?song_height(ac_song(),ac_slot(o,kinds)):*ac_player_height(o,kinds);return h<AC_LEAST||h>AC_FULL?AC_FIRST:(s32)h;}
static void ac_height_keep(u32 o,u32 kinds)
{
 s32 h=kinds&AC_SUD?ac.sud[o]:ac.hid[o];
 if(!(kinds&(AC_SUD|AC_HID))||h==ac_height(o,kinds))return;
 if(accurate())song_height_keep(ac_song(),ac_slot(o,kinds),(u32)h);else fh_store(ac_player_height(o,kinds),(u32)h);
}
static void ac_song_end(void)
{
 for(u32 o=0;o<2;o++){LOOP_PAD();
  if(fh_active_mask()&(1u<<o)&&ac_owner(o)==o&&(ac_kinds(o)&(AC_SUD|AC_HID))&&((ac_kinds(o)&AC_HID)||!ac_type_b(o)))ac_height_keep(o,ac_kinds(o));
 }
}
static u32 *ac_lift_kept(u32 o){return accurate()?&menu_control.options.ac_lift[o]:&menu_control.options.lift_height[o];}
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
 if(kinds&AC_LIFT)fh_store(ac_lift_kept(o),(u32)ac.lift[o]);
 else if(accurate()&&!AC_KEEPS())fh_store(ac_lift_kept(o),AC_FIRST);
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
   if(kinds&AC_LIFT&&*ac_lift_kept(o)>AC_FULL){u32 h=AC_PAGE_LIFT(o);fh_store(ac_lift_kept(o),h>0&&h<=AC_LIFT_MOST?h:AC_FIRST);}
   ac.lift[o]=kinds&AC_LIFT||AC_KEEPS()||!accurate()?(s32)*ac_lift_kept(o):AC_FIRST;
   ac.out[o]=1;ac.twice[o]=ac.seen[o]=ac.shade[o]=ac.turned[o]=0;
   ac.floats[o]=!accurate()&&!fh_fixed()&&!fh_regul(o)&&AC_PAGE(o)&4;ac.lock[o]=!accurate()&&AC_PAGE(o)&16;ac.info[o]=accurate()?0:AC_PAGE(o)>>5&3;
   ac.tap[o]=ac.up[o]=0;ac.time[o]=ac.first[o]=ac_kept_time(o);ac.type[o]=ac_type_b(o);
  }
  ac.pace[s]=0;ac.start[s]=ac.select[s]=1;ac.speed[o][s]=fh_step(s);fhs.units[s]=fh_speed_clamp(fh_step(s));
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
   if(AC_SIRIUS()||ac.seen[o]<AC_FULL)ac.sud[o]=ac.seen[o]>=ac.lift[o]?ac.seen[o]-ac.lift[o]:skin.home_game?-1:ac.sud[o];
   ac_keep(o,kinds);
  }
  else ac.seen[o]=ac.sud[o]+ac.lift[o];
 }
 if(AC_FORM_SUD(o)||(AC_FORM_HID(o)&&!(kinds&AC_LIFT))||fh_fixed())return kinds;
 for(u32 s=0;s<2;s++){LOOP_PAD();if(ac_owner(s)==o&&fh_active_mask()&(1u<<s))ac_choose(s);}
 ac.out[o]=1;
 return kinds|AC_SUD;
}
#define AC_SELECT_UP 3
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
  u32 select=fh_select(o);
  if(pair){start|=fh_start(1);select|=fh_select(1);held|=FH_HOLD(1);turn+=ac_turn(1);}
  u32 locked=ac.lock[o]&&fs_phase()>=5;if(locked)turn=0;
  if(start&&!ac.start[o]){
   if(ac.twice[o]&&!(AC_SIRIUS()&&ac.twice[o]>AC_TWICE-3)){
    ac.twice[o]=0;
    if(locked)ac.time[o]=ac.first[o];else kinds=ac_twice(o,kinds);
    if(ac_floats(o)&&ac_seen(o,kinds))ac_fit(o,kinds);
   }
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
   if(!ac_floats(o))ac_keep(o,kinds);
   else if(!ac_seen(o,kinds)){ac_speed(o,(s32)fhs.units[o]+turn*AC_TICK);ac_keep(o,kinds);}
   else if(!(kinds&AC_LIFT&&kinds&AC_SUD&&!ac.out[o]))ac_fit(o,kinds);
  }
  /* START held and SELECT tapped. The two together for 49 frames leave the song (0x1f5280); a contact that bounces does not count */
  if(!start||accurate()||fh_fixed()||fh_regul(o)||QUIT_AT_ONCE||AC_LEAVES()||ac.tap[o]>FH_TAP_FRAMES)ac.tap[o]=ac.up[o]=0;
  else if(select){if(!ac.select[o]&&!ac.tap[o])ac.tap[o]=1;else if(ac.tap[o])ac.tap[o]++;ac.up[o]=0;}
  else if(ac.tap[o]&&++ac.up[o]>=AC_SELECT_UP){ac.tap[o]=ac.up[o]=0;ac_switch(o,kinds);if(ac.floats[o]&&ac_seen(o,kinds))ac_fit(o,kinds);}
  ac.select[o]=select!=0;
  if(ac_floats(o)&&ac.fit&&!fhs.need_start){if(ac_seen(o,kinds))ac_fit(o,kinds);else if(menu_control.options.speed[o])ac_speed(o,(s32)menu_control.options.speed[o]*4000);}
  u32 type=ac_type_b(o),fit=type!=ac.type[o]||(ac.fit&&!fhs.need_start);
  if(type!=ac.type[o]&&!ac_floats(o)&&(kinds&(AC_SUD|AC_HID))==AC_SUD){if(type)ac_height_keep(o,kinds);else ac.sud[o]=ac_height(o,kinds);}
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
/* OMNIMIX, as the later arcade: in a song whose tempo varies also the green numbers at its highest and its lowest. Whether, and those two */
static u32 ac_tempos(s32 *bpm)
{
 const short *of=(const short *)(rec_of(0,af_song())+0x42);u32 high=of[1]>of[0];
 bpm[0]=of[high];bpm[1]=of[!high];
 return !skin.home_game&&bpm[1]>0&&bpm[0]!=bpm[1];
}
#define AC_RANGE 14                     /* rows from a number to those two, away from the notes, where the cover has room for them */
#define AC_DIGIT 10                     /* from digit to digit */
/* while START is held, at every cover that is out, in EMPRESS's own digits and places */
static void ac_numbers(const u8 *held)
{
 u32 hud=fs_word(0x2ad5e8),layout=hud?fs_word(hud):6;if(layout>5)return;
 s32 bpm[2];u32 varies=ac_tempos(bpm);
 for(u32 s=0;s<2;s++){LOOP_PAD();
  if(!(fh_active_mask()&(1u<<s)))continue;
  u32 o=ac_owner(s),kinds=ac_kinds(s),info=ac.info[o],out=(ac.out[o]?kinds:kinds&AC_LIFT)&(held[s]||info==1?7u:info==2?AC_SUD:info==3?AC_HID|AC_LIFT:0u),narrow=*(u8 *)(unsigned long)(hud+5)!=0;
  s32 lane=*(short *)(unsigned long)(0x2815a0+layout*4+s*2),x=lane+(narrow?62:107),lines=ac_lines(s,ac.out[o]?kinds:kinds&AC_LIFT);
  s32 height[3]={ac.sud[o],ac.hid[o],ac.lift[o]},row[3]={ac.sud[o]-7,328-ac.hid[o],328-ac.lift[o]};
  if(out&AC_SUD&&AC_TYPED(s)&&(ac_floats(s)||!(kinds&AC_HID)))HID_NUMBER(ac_floats(s)?"F":ac_type_b(s)?"B":"A",0,lane+(narrow?17:27),row[0]);
  for(u32 k=0;k<3;k++){LOOP_PAD();
   if(!(out&(1u<<k)))continue;
   char text[12];unsigned n=0;s32 white=height[k]*1000/AC_FULL;
   mm_number(text,11,&n,white>999?999:white);HID_NUMBER(text,0,x,row[k]);
   n=0;mm_number(text,11,&n,ac_green(s,lines));HID_NUMBER(text,2,x+40,row[k]);
   if(!varies||lines<=0||height[k]<2*AC_RANGE)continue;
   n=0;mm_number(text,11,&n,ac_green_at(s,lines,(u32)bpm[0]));mm_append(text,11,&n,"-",1);mm_number(text,11,&n,ac_green_at(s,lines,(u32)bpm[1]));
   {s32 last=lane+(narrow?142:231)-(s32)n*AC_DIGIT;HID_NUMBER(text,2,x<last?x:last,row[k]+(k?AC_RANGE:-AC_RANGE));}
  }
 }
}
/* HIDDEN+'s picture: the arcades turn five of their covers upside down there, 0, 16, 21, 22 and 23 (SIRIUS 0x4fb39c, lane%03d in the
 * others' tables), by the number that the choice has there too or that of the arcade's own (customize_assets.c) */
s32 hid_cover_draw(u32 sprite,s32 x,s32 y,s32 zoom_x,s32 zoom_y,s32 px,s32 py,s32 seen,s32 under,s32 blend,const short *clip,s32 layer)
{
 s32 own=skin.home_game?ca_own_cover(ca.pick[2]):-1,late=own-(AC_SIRIUS()?3:1);u32 n=(u32)ca.cover[cs_style()==1];
 if(accurate()&&(own>=0?late==0||late==1:n==0||n==16||(n>=21&&n<=23))){y+=AC_FULL+1;zoom_y=-zoom_y;}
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
