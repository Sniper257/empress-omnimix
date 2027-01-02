/* Host test of select_badges.c: what is drawn beside the difficulty panel's own sprites and the wheel's rows. */
#include <assert.h>
#include <stdio.h>
#include <string.h>
typedef unsigned u32;typedef int s32;typedef unsigned char u8;typedef unsigned short u16;typedef signed char s8;
#define LOOP_PAD()
#define RM_EXH_FOLDER 58
#define RM_EXHARD 16u
#define RM_ACTIVE(bit) 1
#define SELECT_BADGES_TEST
#define SLOT_SHIFT 89
#define I32(p) (*(s32 *)(p))
#define memcpy_ memcpy
static struct event {struct {u32 file[1][2],fans[2];} party;} event;
static struct {u32 *chart_notes,badge[5],logo,won_row;u8 *logo_of;struct event *event;} sdb;
static s32 in_party;
s32 party_on(void){return in_party;}
u32 party_shown(u32 had){return event.party.fans[had];}
static s32 story;
static s32 behind;void stepup_behind(s32 layer){behind=layer;}static s32 figure;void dellar_begin(void){}void qpro_select(s32 layer){figure=layer;}
static s32 mark,row_chart;s32 stepup_mark(s32 song,s32 d){(void)song;(void)d;return mark;}s32 party_row_chart(void){return row_chart;}
s32 story_counts(s32 at){return story?(s32[]){3,12,14,20}[at]:-1;}
static u32 mode_game[13][8],mode_flow[1]={0x33};
#define MODE_GAME(row) mode_game[row]
#define MODE_FLOW mode_flow
static u8 state[0x700],*MS_STATE=state;
static const u8 MIXED_DIFFS[4]={0,1,2,4};
static s32 club_layer_shown=-1;
u32 club_shown(s32 layer){club_layer_shown=layer;return 1;}
enum { MODE_STANDARD, MODE_EXPERT, MODE_CLASS, MODE_BEGINNER, MODE_TUTORIAL, MODE_FREE, MODE_TRAINING, MODE_GALLERY, MODE_STATISTICS, MODE_OPTIONS,
       MODE_CUSTOMIZE, MODE_RIVAL, MODE_SAVE, MODES, MODE_PARTY = MODES };
static struct {u32 menu_look,home_game;u8 modes[16];} skin;
#include "looks.h"
static const u8 *SELECT_WHEEL;
static s32 song_catalog_row(s32 id){return id==-9||id==9?1:-1;}
#define FIRST 1
s32 song_new(s32 slot){return slot==0;}
u32 event_inside;static s32 event_key_won(s32 k,s32 d){return d==1;}static s32 event_note(s32 k,s32 line){(void)k;(void)line;return 0;}static s32 scene_was=-1;static void event_scene(s32 inside){scene_was=inside;}
static s32 style,score,missing=-1;
#define song_level(song,dp,d) ((d)==missing?0:7)
#define select_dp() style
#define WHEEL_MIXED mixed
#define WHEEL_MOTION_TEST
#define WHEEL_OPENS(wheel) (opened++,0)
#define WHEEL_STANDS(wheel) ((void)(wheel),stood++)
#define LIST_OPENS(list) (opened++,0)
#define LIST_STANDS(list) ((void)(list),stood++)
#define LIST_TURNS(list,way) ((void)(way),I32((list)+0x158)=0)
#define LIST_CLOSES(list,way) ((void)(list),(void)(way),closed=1)
#define LIST_SHOWN(list,way) ((void)(list),(void)(way),closed=2)
static s32 mixed,opened,stood,closed;
static s32 play_style;static u32 clip_begun;
#define select_style() play_style
#define select_start(part,clip,flag) ((void)(part),(void)(flag),clip_begun=(clip))
#define score_shown(song,mode,d) score
static u32 folder_title(s32 id){return id;}
static const u32 FOLDER_KIND[2]={0,700};
static const s32 STAGE_SPRITES[6]={0x12e0008,0x12e0005,0x12e0006,0x12e0007,0x12e0004,0x12e0003};
static s32 chosen;
#define folder_kind(id) ((id)==32)
#define chosen_difficulty() chosen
static s32 box_high=85,remod_drawn;
static void sprite_size(u32 sprite,short *size){size[2]=sprite==35?304:sprite==0x129004d?177:247;size[3]=box_high;}
static u32 LAMP_SPRITES[9];static s32 lamp_kind,lamp_exhard,lamp_x;
#define SCORE_LAMP(r,x,y,o) (lamp_x=(x)+(y)-(o))
#define score_lamp_of(save) ((void)(save),lamp_kind)
#define score_exhard_of(save) ((void)(save),lamp_exhard)
#define REMOD_DRAW(s,x,y,l,o,u,c,w) (remod_drawn+=(x)*1000+(y))
#define REMOD_BOX(...) (remod_drawn=-1)
static u32 spr_panel_genre(s32 id){return 1000+id;}
static u32 given=31;static u32 event_opened(s32 k,u32 charts){(void)k;return charts&given;}                /* event.c */
static s32 panel_row(s32 id){return song_catalog_row(id);}
static u32 spr_panel_big(s32 id){return 2000+id;}
static u32 spr_panel_artist(s32 id){return 3000+id;}
typedef struct {u32 sprite;s32 x,y,ax,own,under;} draw_t;
static draw_t drawn[16];static s32 n;
#define BADGE_DRAW(s,b,p) (drawn[n++]=(draw_t){s,I32((p)+8),I32((p)+12),I32((p)+0x18),I32((p)+0x20),I32((p)+0x24)})
#define BADGE_DRAW_AT(s,x,y,a,b,c,d,o,q,m,r,l) (drawn[n++]=(draw_t){s,x,y,(s32)(r)[2]+(l)*0+(o)+(q)-100})

static void select_draw_body(u8 *p){BADGE_DRAW(1,2,p);}                                     /* the title */
static s32 mode_drawn[256],mode_y[256],mode_draws,mode_dark;
#define mode_black(level) (mode_dark=(level))
#define MODE_NAME_TEST
static s32 named,name_x[2];
#define name_ask(container) 0
#define name_draw(node) (name_x[named++&1]=I32((node)+8))
static void ANIMATION_DRAW(u32 c,u32 a,u32 t,u32 f,const s32 *p){(void)t;if(c==459){mode_y[mode_draws&255]=p[1];mode_drawn[mode_draws++&255]=a;}}
#undef GEM_LEVELS
static s32 signs,sign_x;
#define mode_sign_draw(scene,row,params) (signs++,sign_x=I32((params)+8))
#include "select_badges.c"
#define row_x(wheel,x,y) row_put(x,y,I32((wheel)+0x620),100,0)
static u8 params[64];
static s32 draw(s32 type,s32 x){memset(params,0,64);I32(params)=type;I32(params+8)=x;I32(params+12)=284;I32(params+0x18)=36;I32(params+0x38)=1;n=0;select_draw(params);assert(!I32(params+0x38)==(I32(params+8)!=x));return I32(params+8);}
int main(void){
 static u8 wheel[0xe10];
 u32 notes[2]={0,1u|3u<<4|2u<<18};                                      /* SP N CN, SP A MSS, DP X HCN */
 sdb.chart_notes=notes;sdb.badge[1]=101;sdb.badge[2]=102;sdb.badge[3]=103;
 I32(state+0x28)=-9;
 assert(draw(0xd,304)==304&&!n);                                        /* BEGINNER's panel stays */
 I32(state+0x38)=1;assert(draw(0xd,304)==215&&!n);                      /* no LEGGENDARIA to choose */
 I32(state+0x38)=2;assert(draw(0xd,304)==215&&n==1&&drawn[0].sprite==LEGGENDARIA_GEM&&drawn[0].x==290&&drawn[0].ax==39);
 assert(draw(0xe,159)==70&&!n&&draw(0x2a,346)==346&&!n&&draw(0xb,229)==140&&!n);
 assert(draw(0xa,304)==215&&n==2&&drawn[0].sprite==101&&drawn[0].x==215-150-33&&drawn[0].ax==0&&drawn[0].y==256);
 assert(drawn[1].sprite==103&&drawn[1].x==182);
 style=1;draw(0xa,304);assert(n==1&&drawn[0].sprite==102&&drawn[0].x==257);
 /* a difficulty the song does not have: its gem, darkened, under the badges */
 missing=1;draw(0xa,304);assert(n==2&&drawn[0].sprite==0x12f0037&&drawn[0].x==228-89&&drawn[0].y==288&&drawn[0].ax==36);
 missing=4;draw(0xa,304);assert(n==2&&drawn[0].sprite==LEGGENDARIA_GEM&&drawn[0].x==290&&drawn[0].ax==39);
 I32(state+0x28)=125;draw(0xa,304);assert(!n);                          /* a folder's rows */
 wheel[3]=(u8)-9;wheel[4]=125;I32(wheel+0x5f0)=2;style=0;
 n=0;select_row(wheel,3,0,380,200,100,100);assert(n==1&&drawn[0].sprite==101&&drawn[0].x==355&&drawn[0].y==206&&drawn[0].ax==640);
 score=1;n=0;select_row(wheel,3,2,380,200,50,100);assert(n==1&&drawn[0].sprite==103&&drawn[0].x==319);
 score=0;n=0;select_row(wheel,3,0,370,200,100,100);assert(drawn[0].x==339);
 {s32 last=355;for(s32 x=380;x>=370;x--){n=0;select_row(wheel,3,0,x,200,100,100);assert(last-drawn[0].x<=2&&drawn[0].x<=last);last=drawn[0].x;}assert(last==339);}
 n=0;select_row(wheel,3,0,380,200,100,300);assert(drawn[0].y==206-17);    /* a list opening: the middle stays */
 n=0;select_row(wheel,3,1,380,200,100,100);select_row(wheel,4,0,380,200,100,100);select_row(wheel,3,0,380,200,0,100);assert(!n);
 /* the game's own wheel, and SIRIUS's */
 SELECT_WHEEL=wheel;skin.menu_look=1;assert(row_x(wheel,380,-19)==380&&row_at.y==-19&&row_at.level==100);
 assert(folder_x(380,-19,0x21b8b4,100)==row_x(wheel,380,-19)&&folder_x(380,-19,0x1dd500,100)==380);
 /* Resort Anthem's as in its arcade: 34 px apart, on an arc, fading; a badge goes along */
 skin.menu_look=GAME_RESORT;assert(row_x(wheel,370,217)==371&&row_at.y==215&&row_at.level==100);
 assert(row_x(wheel,380,217+28)==377&&row_at.y==249&&row_at.level==100&&row_x(wheel,380,217-84)==386&&row_at.y==113&&row_at.level==100);
 assert(row_x(wheel,380,217+8*28)&&!row_at.level&&row_x(wheel,380,217-7*28)>424&&row_at.level==46);
 for(s32 y=1,last=371;y<=196;y++){s32 x=row_x(wheel,y<11?370+y:380,217+y);assert(x>=last&&x-last<=2);last=x;}
 skin.home_game=GAME_RESORT;n=0;{s32 at=select_row(wheel,3,0,380,245,100,100);assert(n==1&&drawn[0].sprite==LOOK_CN&&drawn[0].x==at-20&&drawn[0].y==254);n=0;}
 /* Lincle's the same without the arc */
 skin.home_game=0;skin.menu_look=GAME_LINCLE;assert(row_x(wheel,370,217)==371&&row_at.y==215&&row_x(wheel,380,217+28)==376&&row_at.y==249&&row_x(wheel,380,217-7*28)==376&&row_at.level==46);

 {s32 at=select_row(wheel,3,0,380,245,100,100);assert(n==1&&drawn[0].sprite==101&&drawn[0].x==at-25&&drawn[0].y==255);n=0;}      /* OMNIMIX's signs, as far from every row */
 {s32 at=select_row(wheel,3,0,370,217,100,100);assert(n==1&&drawn[0].x==at-25);n=0;}
 skin.home_game=GAME_LINCLE;
 {s32 at=select_row(wheel,3,0,380,245,100,100);assert(n==1&&drawn[0].sprite==LOOK_CN&&drawn[0].x==at-28&&drawn[0].y==254);n=0;}
 skin.home_game=0;
 /* the wheel comes in, glides and turns as both arcades' (wheel_motion.c), no other look's does */
 {static u8 w[0xe20],list[0x200];
 const s32 at=ROW_ANCHOR,step=ROW_NATIVE;
 SELECT_WHEEL=w;I32(w+0x618)=at;I32(w+0xe10)=60;I32(w+0x5f0)=0;w[0]=5;I32(w+0x5dc)=1;
 skin.menu_look=GAME_SIRIUS;assert(!wheel_opens(w)&&opened==1&&!stood);skin.menu_look=GAME_LINCLE;
 assert(!wheel_opens(w)&&stood==1&&!I32(w+0x604)&&row_x(w,370,at)==371+26+26&&row_at.level==25);
 assert(row_x(w,380,at+step)==376+30&&row_at.level==39&&row_x(w,380,at-step)==406);
 for(s32 t=1;t<12;t++){I32(w+0xe00)=I32(w+0xe04)=t;assert(!wheel_opens(w));}
 assert(row_x(w,370,at)==371&&row_at.level==100&&row_x(w,380,at+step)==376&&row_x(w,380,at+5*step)==376+21&&row_x(w,380,at-6*step)==376+30);
 I32(w+0xe04)=60;assert(wheel_opens(w));I32(w+0x604)=1;for(s32 t=0;t<20;t++)wheel_stands(w);
 /* two steps: the second adds to what is left of the first; 12 frames after it all stands */
 I32(w+0xe14)=1;I32(w+0xe00)=0;I32(w+0x618)=at+step;wheel_stands(w);row_x(w,370,at+step);assert(row_at.y==215+30);
 for(s32 t=1;t<4;t++){I32(w+0xe00)=t;wheel_stands(w);}row_x(w,370,at+step);assert(row_at.y==215+17);
 I32(w+0xe00)=0;wheel_stands(w);row_x(w,370,at+step);assert(row_at.y==215+51-6);
 for(s32 t=1;t<12;t++){I32(w+0xe00)=t;I32(w+0x618)=at;wheel_stands(w);}row_x(w,370,at);assert(row_at.y==215);
 /* a new difficulty: the rows come again; where each has its own, the chosen one */
 I32(w+0xe14)=0;I32(w+0x5dc)=2;wheel_stands(w);assert(row_x(w,380,at+step)==406&&row_x(w,370,at)==371+26);
 for(s32 t=0;t<40;t++)wheel_stands(w);mixed=1;I32(w+0x5dc)=0;wheel_stands(w);assert(row_x(w,380,at+step)==376&&row_x(w,370,at)==371+26);mixed=0;
 /* the folders come as one; one that opens or closes does it at once */
 I32(list+0x70)=at;opened=0;assert(!folders_open(list)&&!opened&&folder_x(380,at+3*step,0x21b8b4,100)==376+52&&folder_x(370,at,0x21b8b4,100)==371+52);
 folders_turn(list,0);assert(I32(list+0x148)==-56&&I32(list+0x158)==9);folders_close(list,1);assert(closed==2);
 skin.menu_look=0;I32(list+0x148)=7;folders_turn(list,0);folders_close(list,1);assert(I32(list+0x148)==7&&!I32(list+0x158)&&closed==1);
 rows.frames=rows.own=ROWS_STAND;rows.from=rows.left=rows.glide=rows.native=0;SELECT_WHEEL=wheel;}
 skin.menu_look=2;
 /* mode select's list: the modes the launcher gives a game (launcher/modes.h), both ways round; a mode that is gone: FREE */
 {static const u16 has[3]={0x1768,0x17ff,0x17ff};
 sdb.event=&event;
 for (s32 game=0;game<3;game++) {
  s32 n=0,party=game==2;skin.home_game=game;event.party.file[0][1]=party;memset(skin.modes,0,sizeof skin.modes);
  for (s32 m=0;m<MODES;m++) {if(has[game]>>m&1)skin.modes[n++]=m;if(m==MODE_BEGINNER&&party)skin.modes[n++]=MODE_PARTY;}
  skin.modes[15]=n;assert(n==(game?13-!party:7)&&MODE_ROWS==n);
  for (s32 at=0;at<6;at++) for (s32 base=0;base<n;base++) {
   u8 modes[0x30]={0};s32 row;I32(modes+0x24)=base;I32(modes+0x28)=at;row=mode_chosen(modes);
   assert(row==(base+at)%n&&mode_row(row_mode(row))==row&&mode_party==(row_mode(row)==MODE_PARTY)&&(s32)mode_now==(mode_party?MODE_BEGINNER:row_mode(row)));
   if (party)assert(mode_flow[0]==(mode_party?0x2du:0x33u)&&MODE_GAME(4)[7]==0x1cb00f1u&&MODE_GAME(4)[2]==(459u<<16|MODE_PARTY_NAME));
  }
  for (s32 m=0;m<7;m++) {u8 save[8]={0};save[4]=m;mode_party=0;assert(row_mode(mode_start(save))==(has[game]>>m&1?m:MODE_FREE));}
  if (party) {u8 save[8]={0};save[4]=MODE_BEGINNER;mode_party=1;assert(mode_start(save)==4);mode_party=0;}
  {u8 sign[64]={0};I32(sign+8)=100;signs=0;for(s32 k=0;k<MODES;k++)mode_sign(0,k,sign);assert(signs==n&&sign_x==100+(13-n)*45/2&&I32(sign+8)==100);}
 }}
 in_party=1;event.party.fans[0]=0;event.party.fans[1]=1200;memset(params,0,64);n=0;look_fans(params);assert(!n);I32(params+0x14)=100;look_fans(params);
 assert(n==13&&drawn[5].sprite==LOOK_FANS&&drawn[5].x==344-6*17&&drawn[5].y==281&&drawn[9].sprite==LOOK_FANS+1&&drawn[9].x==344-4*17&&drawn[9].y==333);n=0;
 story=1;look_fans(params);assert(n==7&&drawn[0].sprite==LOOK_FANS+3&&drawn[0].x==283&&drawn[0].y==261&&drawn[1].sprite==LOOK_FANS+2&&drawn[2].sprite==LOOK_FANS+1&&drawn[2].x==309&&drawn[5].sprite==LOOK_FANS&&drawn[5].y==283);story=0;n=0;in_party=0;
 skin.home_game=0;
 skin.menu_look=2;free_background();assert(club_layer_shown==-1);skin.menu_look=1;free_background();assert(club_layer_shown==27);
 SELECT_WHEEL=0;skin.menu_look=0;
 I32(wheel+0x5d4)=1;select_row(wheel,3,0,380,200,100,100);assert(!n);       /* the folder wheel */
 sdb.chart_notes=0;I32(wheel+0x5d4)=0;select_row(wheel,3,0,380,200,100,100);assert(!n);
 assert(row_pulse(0)==35&&row_pulse(38)>=99&&row_pulse(76)<45&&row_pulse(113)>=99);sdb.won_row=50;wheel[0]=9;select_row(wheel,0,0,370,217,100,100);assert(!n&&row_bar(wheel,380,413,100)==380);assert(n==1&&drawn[0].sprite==51&&drawn[0].x==370&&drawn[0].y==217);n=0;select_row(wheel,3,0,380,200,100,100);row_bar(wheel,380,200,100);assert(n==1);n=0;select_row(wheel,4,0,380,200,100,100);row_bar(wheel,380,200,100);assert(!n);sdb.won_row=0;  /* a song that was won */
 /* titles: as they are, ASSIST CLEAR's narrower, EX- before HARD CLEAR's */
 memset(params,0,64);I32(params)=9;I32(params+8)=347;I32(params+0x10)=100;n=0;
 I32(state+0x30)=32;select_draw(params);assert(!n&&I32(params+0x10)==100&&I32(params+8)==347);
 I32(state+0x30)=35;select_draw(params);assert(!n&&I32(params+0x10)==90);
 sdb.badge[4]=104;I32(params+0x10)=100;I32(state+0x30)=58;select_draw(params);
 assert(n==1&&drawn[0].sprite==104&&I32(params+0x10)==93&&drawn[0].x==347-244*93/100&&drawn[0].ax==EX_WIDTH);
 /* the score window's lamp: right as the game has it, left as in the arcades */
 {u8 record[16]={0};lamp_kind=3;LAMP_SPRITES[3]=0x129004d;score_lamp(record,20,5,5);assert(lamp_x==20);
  skin.menu_look=1;score_lamp(record,20,5,5);assert(lamp_x==20+177-LAMP_WIDTH);lamp_kind=5;LAMP_SPRITES[5]=0x129004d;
  score_lamp(record,20,5,5);assert(lamp_x==20+177-LAMP_WIDTH);
  lamp_exhard=1;score_lamp(record,20,5,5);assert(lamp_x==20+177-LAMP_WIDTH+EX_BEFORE);lamp_exhard=0;lamp_kind=3;
  I32(record)=RANDOM_ROW;score_lamp(record,20,5,5);assert(lamp_x==20);skin.menu_look=0;}
 /* SIRIUS's look: all of the panel from the one callback left, front to back */
 I32(state+0x28)=7;
 for (s32 k=0;k<3;k++) {memset(params,0,64);I32(params)=LOOK_TEXT+k;I32(params+8)=69;I32(params+0x18)=34;n=0;assert(decide_draw(params)&&n==1&&drawn[0].sprite==1000*(k+1)+7&&drawn[0].x==69&&!drawn[0].ax);}
 I32(params)=72;n=0;assert(!decide_draw(params)&&!n);                   /* the game's own, centred */
 skin.menu_look=1;
 sdb.chart_notes=notes;style=0;I32(state+0x28)=-9;I32(state+0x38)=2;I32(state+0x2c)=3;
 I32(state+0x62c)=5;I32(state+0x630)=0;I32(state+0x634)=12;I32(state+0x638)=12;
 memset(params,0,64);I32(params)=LOOK_ROAD;I32(params+0x3c)=31;assert(select_draw(params)==1&&behind==31);I32(params)=LOOK_QPRO;assert(select_draw(params)==1&&figure==31);
 memset(params,0,64);I32(params)=LOOK_PANEL;I32(params+8)=91;I32(params+12)=278;n=0;assert(select_draw(params)==1&&n==12);
 assert(drawn[0].sprite==101&&drawn[0].x==91&&drawn[1].sprite==LOOK_LEVELS+4&&drawn[2].sprite==103&&drawn[2].x==215);
 assert(drawn[3].sprite==LOOK_LEVELS+11&&drawn[4].sprite==LOOK_LEVELS+48+11&&drawn[5].sprite==LOOK_DECIDE&&drawn[5].x==277&&drawn[5].under==100);
 assert(drawn[7].sprite==LEGGENDARIA_GEM&&drawn[7].y==278&&drawn[7].own==0&&drawn[7].under==100&&I32(params+8)==91);
 assert(drawn[8].sprite==LOOK_COLOUR+3&&drawn[8].own==0&&drawn[8].under==100&&drawn[9].sprite==LOOK_UNDER_LEFT&&drawn[10].sprite==LOOK_BAR&&drawn[11].sprite==LOOK_LEFT&&drawn[11].x==91);
 for(s32 k=0;k<15;k++){n=0;select_draw(params);}                       /* all of it is light that is added, brightest after 15 frames */
 assert(drawn[7].own==100&&drawn[8].own==30&&drawn[8].under==100);
 /* to another difficulty: its colours at once, their place in 8 frames, meanwhile the left end out and back; then a second one on the way */
 I32(state+0x2c)=2;
 {s32 last=277,most=0;for(s32 k=0;k<40;k++){n=0;select_draw(params);assert(n==12&&drawn[7].sprite==(LOOK_SPRITE|53)&&drawn[7].x<=last&&drawn[7].x==drawn[6].x);last=drawn[7].x;if(91-drawn[11].x>most)most=91-drawn[11].x;if(k==LOOK_SLIDE)assert(last==215);if(k>=LOOK_SLIDE)assert(drawn[11].x==91);}assert(most==18);}
 I32(state+0x2c)=1;for(s32 k=0;k<4;k++){n=0;select_draw(params);}
 {s32 last=drawn[7].x;assert(last<215&&last>153);I32(state+0x2c)=0;n=0;select_draw(params);assert(last-drawn[7].x>=0&&last-drawn[7].x<16);}
 I32(state+0x38)=0;I32(state+0x62c)=2;for(s32 k=0;k<10;k++){n=0;assert(select_draw(params)==1&&n==7);}
 assert(drawn[2].sprite==(LOOK_SPRITE|57)&&drawn[2].x==153&&drawn[5].sprite==LOOK_BAR+1);
 skin.menu_look=3;n=0;assert(select_draw(params)==1&&n==2&&drawn[1].sprite==(LOOK_SPRITE|57)&&drawn[1].x==153);
 /* SIRIUS as a PS2 game: the arcade's three boxes where it has them, no badges in them, its own mark beside a row */
 skin.menu_look=1;skin.home_game=1;I32(state+0x62c)=5;I32(state+0x38)=2;I32(state+0x2c)=0;I32(params+8)=154;I32(params+12)=278;
 for(s32 k=0;k<20;k++){n=0;assert(select_draw(params)==1&&n==9);}
 given=1;n=0;select_draw(params);assert(n==8&&drawn[0].sprite==LOOK_LEVELS+12+4);given=31;n=0;select_draw(params);     /* no level for a chart that was not earned */
 assert(drawn[0].sprite==LOOK_LEVELS+12+4&&drawn[0].x==154&&drawn[1].x==154+160&&drawn[7].sprite==LOOK_BAR&&drawn[8].sprite==LOOK_LEFT);
 /* the black ANOTHER in ANOTHER's place, with its own level */
 I32(state+0x62c+8)=10;I32(state+0x62c+12)=12;I32(state+0x2c)=2;for(s32 k=0;k<20;k++){n=0;select_draw(params);}
 assert(drawn[n-8].sprite==LOOK_LEVELS+36+9&&drawn[n-5].sprite==(LOOK_SPRITE|53)&&drawn[n-1].x==154);
 I32(state+0x2c)=3;n=0;select_draw(params);
 assert(drawn[n-8].sprite==LOOK_LEVELS+48+11&&drawn[n-8].x==154+160&&drawn[n-4].sprite==(LOOK_SPRITE|54)&&drawn[n-4].x==drawn[n-6].x&&!drawn[n-4].under&&drawn[n-5].sprite==LOOK_COLOUR+3);
 for(s32 k=0;k<4;k++){n=0;select_draw(params);}assert(drawn[n-1].x==136&&drawn[n-4].x==154+160);      /* the left end jumps out as for any other */
 {s32 q=select_dp();(void)q;n=0;I32(wheel+0x5d4)=0;select_row(wheel,3,0,380,200,100,100);assert(n==1&&drawn[0].sprite==LOOK_CN&&drawn[0].x==363&&drawn[0].y==204);}
 skin.home_game=0;
 /* the logo of the song's style, with its title */
 {static u8 of[2]={0,18};box_high=25;sdb.logo_of=of;sdb.logo=500;
  for(s32 look=0;look<2;look++){
   skin.menu_look=look;I32(state+0x28)=-9;memset(params,0,64);
   I32(params)=SONG_TITLE;I32(params+8)=TITLE_X-10;I32(params+12)=(look?161:176)-10;I32(params+0x20)=40;I32(params+0x24)=60;
   n=0;assert(select_draw(params)==1&&n==2&&drawn[0].sprite==1&&drawn[1].sprite==518&&drawn[1].own==40&&drawn[1].under==60&&drawn[1].ax==123);     /* behind it */
   assert(drawn[1].y==(look?142:126)&&(look?drawn[1].x-123==8:drawn[1].x-123+247==286));
   I32(state+0x28)=125;n=0;assert(!select_draw(params)&&!n);                                 /* a folder */
  }
  I32(state+0x28)=-9;of[1]=0;n=0;select_draw(params);assert(!n);sdb.logo=0;box_high=85;}
 I32(params)=0xd;assert(!select_draw(params));
 {short clip[4]={0,369,640,128};                            /* ReMOD's box: the arcade's frame, ReMOD's texts over it */
  n=0;option_box(0,347,365,100,100,0,0,100,0,0,clip,8);assert(n==1&&drawn[0].sprite==OPTION_BOX&&drawn[0].x==347&&remod_drawn==397367+399407);
  box_high=17;n=0;option_box(0,347,365,100,100,0,0,100,0,0,clip,8);assert(!n&&remod_drawn==-1);}     /* art without it: ReMOD's own */
 /* Resort Anthem as a PS2 game: one lit box, the others' levels in white, the count up, DECIDE? gliding, the black ANOTHER in ANOTHER's place */
 skin.home_game=skin.menu_look=GAME_RESORT;memset(params,0,64);I32(params)=LOOK_PANEL;I32(params+8)=117;I32(params+12)=307;I32(params+0x10)=100;
 I32(state+0x28)=9;I32(state+0x38)=2;I32(state+0x2c)=0;I32(state+0x62c)=5;I32(state+0x630)=0;I32(state+0x634)=10;I32(state+0x638)=12;
 I32(params+0x14)=50;n=0;assert(select_draw(params)==1&&n==1&&drawn[0].sprite==LOOK_BAR&&drawn[0].x==117&&drawn[0].ax==68);        /* it opens */
 I32(params+0x14)=100;n=0;select_draw(params);
 assert(n==4&&drawn[0].sprite==RESORT_DECIDE&&drawn[1].sprite==LOOK_LEVELS+12&&drawn[2].sprite==LOOK_LEVELS&&drawn[2].x==297&&drawn[3].sprite==LOOK_BAR);
 for(s32 k=0,a=1,b=1;k<=RESORT_COUNT;k++){n=0;select_draw(params);s32 x=drawn[1].sprite-LOOK_LEVELS-11,y=drawn[2].sprite-LOOK_LEVELS+1;assert(x>=a&&y>=b);a=x;b=y;if(k==RESORT_COUNT)assert(a==5&&b==10);}
 I32(state+0x2c)=2;for(s32 k=0,last=117;k<=RESORT_SLIDE;k++){n=0;select_draw(params);assert(drawn[0].x>=last&&drawn[3].x==297&&drawn[3].sprite==LOOK_BAR+2);last=drawn[0].x;if(k==RESORT_SLIDE)assert(last==297);}
 I32(state+0x2c)=3;n=0;select_draw(params);assert(drawn[0].x==297&&drawn[3].sprite==RESORT_BLACK&&drawn[2].sprite==LOOK_LEVELS+36+11);
 I32(state+0x38)=0;I32(state+0x62c)=2;for(s32 k=0;k<30;k++){n=0;select_draw(params);}
 assert(n==5&&drawn[0].x==207&&drawn[1].sprite==RESORT_SIGNS&&drawn[4].sprite==LOOK_BAR+4&&drawn[4].x==207);
 /* its texts from the left, the stage's mark, the pictures after the choice */
 I32(state+0x30)=32;
 for(s32 k=0;k<5;k++){static const u32 is[5]={700,32,1009,2009,3009};I32(params)=RESORT_TEXT+k;I32(params+0x18)=99;n=0;assert(select_draw(params)==1&&n==1&&drawn[0].sprite==is[k]&&!drawn[0].ax);}
 /* OMNIMIX's: a song's as far to the left as its longest needs for the signs, not more than its panel's own way; a folder's stay */
 skin.home_game=0;for(s32 k=0;k<5;k++){I32(params)=RESORT_TEXT+k;I32(params+8)=TEXT_LEFT;n=0;assert(select_draw(params)==1&&n==1&&drawn[0].x==TEXT_LEFT-(k>1?TEXT_LEFT+247-TEXT_END:0));}
 I32(params+8)=117;skin.home_game=GAME_RESORT;
 I32(state+0x30)=1;I32(params)=RESORT_TEXT;n=0;assert(select_draw(params)==1&&!n);
 for(s32 k=-1;k<6;k++){static const signed char is[7]={3,0,1,2,2,2,-1};I32(state+0x34)=k;I32(params)=RESORT_BEAT;n=0;assert(select_draw(params)==1&&n==(is[k+1]>=0));if(n)assert(drawn[0].sprite==STAGE_BEATS+is[k+1]);}
 for(chosen=0;chosen<5;chosen++){I32(params)=LOOK_TEXT+4;n=0;assert(decide_draw(params)&&n==1&&drawn[0].sprite==STAGE_LEVELS+chosen);}
 for(play_style=0;play_style<6;play_style++){decide_clip(state,0x12f000c,16);assert(clip_begun==0x12f000cu+(play_style>3));
  I32(params)=LOOK_TEXT+5;n=0;assert(decide_draw(params)&&drawn[0].sprite==RESORT_PLAYERS+play_style%2u);}
 skin.home_game=skin.menu_look=GAME_LINCLE;play_style=5;decide_clip(state,0x12f000c,16);n=0;assert(clip_begun==0x12f000d&&decide_draw(params)&&drawn[0].sprite==LINCLE_PLAYERS+1);
 skin.home_game=skin.menu_look=GAME_SIRIUS;decide_clip(state,0x12f000c,16);assert(clip_begun==0x12f000c);play_style=0;skin.home_game=skin.menu_look=GAME_RESORT;
 I32(state+0x34)=4;I32(params)=LOOK_TEXT+3;n=0;assert(decide_draw(params)&&drawn[0].sprite==STAGE_ART+1);
 /* Lincle's: names and levels one after the other, the chosen ones in colour, the mark behind them anew on a change; no level: the folder's letter */
 skin.home_game=skin.menu_look=GAME_LINCLE;memset(params,0,64);I32(params)=LOOK_PANEL;I32(params+0x10)=I32(params+0x14)=100;
 I32(state+0x28)=9;I32(state+0x38)=2;I32(state+0x2c)=1;I32(state+0x62c)=5;I32(state+0x630)=0;I32(state+0x634)=10;I32(state+0x638)=12;
 I32(params+8)=-640;n=0;assert(select_draw(params)==1&&!n);I32(params+8)=0;
 for(s32 k=0;k<=LEVELS_COME+10;k++){n=0;select_draw(params);if(k<=NAMES_COME)assert(!n);}
 n=0;select_draw(params);
 assert(n==5&&drawn[0].sprite==LOOK_LEVELS+4&&drawn[0].x==0&&drawn[0].ax==-135&&drawn[1].sprite==LOOK_LEVELS+9&&drawn[1].x==160);
 assert(drawn[2].sprite==LOOK_BAR+LINCLE_DARK&&drawn[3].sprite==LOOK_BAR+1&&drawn[3].x==80&&drawn[3].ax==-84&&drawn[4].sprite==LOOK_BAR+LINCLE_DARK+2);
 I32(state+0x2c)=3;n=0;select_draw(params);assert(n==5&&drawn[1].sprite==LOOK_LEVELS+48+11&&drawn[4].sprite==LOOK_BAR+3);
 I32(state+0x28)=125;I32(state+0x2c)=0;n=0;select_draw(params);assert(n==4&&drawn[0].sprite==LINCLE_FOLDER);
 I32(state+0x28)=9;I32(state+0x38)=0;I32(state+0x62c)=2;n=0;select_draw(params);assert(n==3&&drawn[0].sprite==LINCLE_SIGNS&&drawn[0].ax==-139);
 in_party=1;row_chart=2;for(s32 k=0;k<20;k++){n=0;select_draw(params);}                       /* STEP UP: the row's own chart */
 assert(n==6&&drawn[2].sprite==LOOK_LEVELS+36+6&&drawn[1].sprite==LOOK_LEVELS+6&&drawn[5].sprite==LOOK_BAR+2);
 row_chart=3;n=0;select_draw(params);assert(n==6&&drawn[5].sprite==LOOK_BAR+LINCLE_DARK+2);in_party=0;
 I32(params)=RESORT_TEXT+3;n=0;assert(select_draw(params)==1&&n==1&&drawn[0].ax==247);          /* its texts end at the wheel */
 {u8 wheel[0xe10]={0};wheel[2]=9;SELECT_WHEEL=0;I32(wheel+0x61c)=I32(wheel+0x620)=0;I32(wheel+0xe08)=38;
  mark=0;n=0;select_row(wheel,2,1,376,215,100,100);assert(!n);
  mark=1;n=0;select_row(wheel,2,1,376,215,100,100);assert(n==1&&drawn[0].sprite==LINCLE_PLAYED&&drawn[0].x==392&&drawn[0].y==210);
  mark=2;n=0;select_row(wheel,2,1,376,215,100,100);assert(n==2&&drawn[1].sprite==LINCLE_PLAYED+1);mark=0;}
 static const short edge[4]={0,0,640,480};
 n=0;lincle_marker(1,0,MARKER_TOP,100,100,0,0,100,0,2,edge,3);assert(drawn[0].x+8==626&&drawn[0].y+11==66);
 for(s32 y=MARKER_TOP,was=0;y<=MARKER_TOP+MARKER_WAY;y++){n=0;lincle_marker(1,0,y,100,100,0,0,100,0,2,edge,3);assert(drawn[0].x+8>=619&&drawn[0].x+8<=626&&drawn[0].y>=was);was=drawn[0].y;if(y==MARKER_TOP+MARKER_WAY)assert(was+11==396&&drawn[0].x+8==626);}
 I32(params)=0x2d;assert(!select_draw(params));skin.home_game=skin.menu_look=0;
 /* Resort Anthem's panels: none jumps, also when the next key comes on the way, there or back; then the chosen one stands in the middle */
 {u32 scene[0xc0]={0};u8 modes[0x30]={0},*own=modes;s32 at[MODE_NAMED];
  skin.home_game=skin.menu_look=GAME_RESORT;scene[0x2c/4]=3;memcpy((u8 *)scene+0x2d4,&own,sizeof own);
  for(s32 k=0;k<MODE_NAMED;k++)at[k]=-999;
  for(s32 t=0;t<400;t++){
   s32 step=t>100&&t<300&&t%7==0?t%5?1:MODES-1:0,now[MODE_NAMED];
   scene[0x38/4]=t;I32(modes+0x24)=(I32(modes+0x24)+step)%MODES;
   mode_draws=0;mode_wheel((u8 *)scene);
   for(s32 k=0;k<MODE_NAMED;k++)now[k]=-999;
   for(s32 k=0;k<mode_draws;k++){s32 name=mode_drawn[k]-MODE_ROW_LIGHT-PANEL_PARTS;if(name>=0&&name<MODE_NAMED)now[name]=mode_y[k]+90;}
   for(s32 k=0;k<MODE_NAMED;k++){if(t>90&&at[k]>-999&&now[k]>-999)assert(now[k]-at[k]<=16&&at[k]-now[k]<=16);at[k]=now[k];}
   if(t>350)assert(now[skin.modes[I32(modes+0x24)%MODES]]==204);
  }named=0;}
 /* Lincle's ovals: six places, one chosen; past the last one they go on by one and stand still again; the signs go as a mode is decided */
 {u32 scene[0xc0]={0};u8 modes[0x30]={0},*own=modes;s32 lit=0,right=-99;
  skin.home_game=skin.menu_look=GAME_LINCLE;scene[0x2c/4]=3;memcpy((u8 *)scene+0x2d4,&own,sizeof own);
  for(s32 t=0;t<900;t++){
   s32 step=t>200&&t%60==0&&t<=860;
   scene[0x38/4]=t;if(step)I32(modes+0x24)=(I32(modes+0x24)+1)%MODES;
   mode_draws=0;mode_wheel((u8 *)scene);
   assert(named==(t>=80)&&(!named||name_x[0]==175));named=0;assert(mode_drawn[0]==OVAL_PLATES&&(t>OVAL_COME||mode_draws==1));
   for(s32 k=1;k<mode_draws;k++)assert(mode_drawn[k]>=OVAL_RING&&mode_drawn[k]<OVAL_DECIDED+3);
   if(t>200&&t%60==59){lit=right=0;for(s32 k=0;k<mode_draws;k++){lit+=mode_drawn[k]>=OVAL_NAMES&&mode_drawn[k]<OVAL_NAMES+MODE_NAMED;right+=mode_drawn[k]>=OVAL_SHAPES&&mode_drawn[k]<OVAL_SHAPES+2;}assert(lit==1&&right==OVALS);}
  }
  I32(modes)=4;mode_draws=0;mode_wheel((u8 *)scene);for(s32 k=0;k<mode_draws;k++)assert(mode_drawn[k]!=OVAL_DECIDED-1&&mode_drawn[k]!=OVAL_RING);
  for(s32 k=1;k<80;k++)mode_wheel((u8 *)scene);assert(mode_dark==100);I32(modes)=0;mode_dark=0;mode_wheel((u8 *)scene);assert(!mode_dark);}
 skin.home_game=skin.menu_look=0;
 puts("select badges: ok");return 0;
}
