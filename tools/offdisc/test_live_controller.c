/* Host test of live_controller.c's message page without a USB controller: every button goes back one step, also beside a pop'n
 * controller, whose three directions are held for good. */
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
typedef uint8_t u8;typedef uint16_t u16;typedef uint32_t u32;typedef int32_t s32;
#define LIVE_BIND_TEST
#define LOOP_PAD()
#define malloc_ malloc
#define free_ free
#define MENU_DOWN 1u
#define MENU_UP 2u
#define MENU_OK 4u
#define MENU_BACK 8u
#define MENU_LEFT 16u
#define MENU_RIGHT 32u
enum {MENU_ROOT,MENU_BIND=6,MENU_LOOKS};enum {LOOKS_USB=1};
#define MENU_HOME MENU_LOOKS
#include "menu_settings.h"
static struct {u32 page,row,release,owner;s32 error;} menu;
static struct {char path[96];} menu_control={"host:x/launcher.cfg"};
static u32 scheme[2],raw[2],keys[2],shortcut,closed,drawn,wide;
#define menu_scheme(s) scheme[s]
#define menu_raw(s) raw[s]
#define MENU_PAD(s) (menu_scheme(s)==1||menu_scheme(s)==4)
static u32 menu_shortcut(void){u32 s=shortcut;shortcut=0;return s;}
static void menu_close(u32 save){(void)save;closed=1;}
static u32 menu_navigation(u32 s){
 u32 b=0;if(!MENU_PAD(s))return (keys[s]&1?MENU_DOWN:0)|(keys[s]&2?MENU_UP:0)|(keys[s]&32?MENU_OK:0);
 if(raw[s]&0x4000)b|=MENU_DOWN;if(raw[s]&0x1000)b|=MENU_UP;if(raw[s]&0x20)b|=MENU_OK;if(raw[s]&0x80)b|=MENU_BACK;
 if(raw[s]&0x8000)b|=MENU_LEFT;if(raw[s]&0x2000)b|=MENU_RIGHT;return b;
}
static u32 menu_looks_navigation(u32 s){return MENU_PAD(s)?(raw[s]&0x20?MENU_OK:0)|(raw[s]&0x40?MENU_BACK:0):(keys[s]&0x55?MENU_OK:0)|(keys[s]&0x2a?MENU_BACK:0);}
static u32 menu_accent(void){return 5;}
static void menu_center(const char *t,u32 c,s32 x,s32 y,s32 w){(void)c;(void)x;(void)y;drawn++;if((s32)strlen(t)*10>w)puts(t),wide=1;}
static void menu_place(s32 y,s32 w,u32 h){(void)y;(void)w;(void)h;}
static void menu_window(const char *t,const char *who,s32 y,s32 h){(void)t;(void)who;(void)y;(void)h;}
static void menu_looks_buttons(u32 from){(void)from;}
#include "usb_hid/native.h"
#include "usb_hid/profile_store.h"
static mu_native_config usb_input_config;static mu_frame lb_frames[2];
static s32 vd_on_disc(void){return 1;}
static s32 vd_controller_load(const char *p,mu_saved *s){(void)p;(void)s;return 0;}
static s32 vd_controller_save(const char *p,const mu_saved *s,const mu_saved_player *q,u32 n){(void)p;(void)s;(void)q;(void)n;return 0;}
#define lb_bind(c) 0
#define lb_call(c,o,q,r) 0
#define lb_busy(c) 0
#include "live_controller.c"
static void frames(int n){while(n--&&menu.page==MENU_BIND){lb_update();if(lb)lb_draw();}}
static void opened(void){lb_open(0);assert(lb&&lb->state==LB_ERROR&&menu.page==MENU_BIND);frames(40);assert(menu.page==MENU_BIND);}
int main(void){
 for(int pad=0;pad<2;pad++)for(int popn=0;popn<2;popn++){
  scheme[0]=pad?1:0;scheme[1]=1;raw[1]=popn?0xe000:0;
  for(int b=0;b<7;b++){
   static const u32 button[]={0x20,0x40,0x80};if(pad&&b>2)break;
   raw[0]=keys[0]=0;opened();
   if(pad)raw[0]=button[b];else keys[0]=1u<<b;
   frames(3);assert(menu.page==MENU_LOOKS&&menu.row==LOOKS_USB&&!lb&&!closed);
  }
  raw[0]=pad?0x20:0;keys[0]=pad?0:4;opened();                       /* the button that opened it has to be let go first */
  raw[0]=keys[0]=0;frames(1);raw[0]=pad?0x20:0;keys[0]=pad?0:4;frames(1);assert(menu.page==MENU_LOOKS);
  raw[0]=keys[0]=0;
  for(u32 s=1;s<3;s++){opened();shortcut=s;frames(1);assert(menu.page==MENU_LOOKS&&!closed);}
 }
 /* every page: no line longer than the window */
 raw[1]=0;lb_open(0);assert(lb);lb->missing=lb->duplicates=0xffff;lb->candidates[1].connected=1;lb->message="RELEASE / RECONNECT USB; RESTORE TO RETRY";
 for(u32 type=0;type<3;type++)for(lb->state=0;lb->state<=LB_HOME;lb->state++)for(lb->cursor=0;lb->cursor<20;lb->cursor++)for(lb->clear=0;lb->clear<2;lb->clear++){
  lb->draft.type=type;u32 rows=mk_control_count(type)+(lb->clear?1:6);
  if(lb->state==LB_EDIT&&lb->cursor>=rows||lb->state==LB_CAPTURE&&(!lb->cursor||lb->cursor>mk_control_count(type)))continue;
  drawn=0;lb_draw();assert(drawn);
 }
 assert(!wide);return 0;
}
