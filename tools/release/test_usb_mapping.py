"""USB controllers: a report that arrives while the last one is read is not a disconnection, a host that is there already is used,
and Yuancon's miniDX is read, one device for joystick, mouse and keyboard."""
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

OFFDISC = Path(__file__).resolve().parents[1] / 'offdisc'

# A USB host and the console's calls for usb_hid/driver.c: what it asks is answered from the_config, about and size, one answer per turn()
HOST = '''#include <assert.h>
#include <stdint.h>
#include <string.h>
#define MU_DRIVER_TEST
#define IRX_ID(...)
#define USB_RC_OK 0
#define USB_RC_DATAUNDER 9
#define USB_DT_DEVICE 1
#define USB_DT_CONFIG 2
#define USB_DT_INTERFACE 4
#define USB_DT_ENDPOINT 5
#define USB_CLASS_HID 3
#define USB_DIR_IN 0x80
#define USB_RECIP_INTERFACE 1
#define USB_REQ_GET_DESCRIPTOR 6
#define USB_ENDPOINT_XFER_INT 3
#define TH_C 0
#define MODULE_NO_RESIDENT_END 1
#define MODULE_RESIDENT_END 0
typedef struct {uint32_t lo,hi;} iop_sys_clock_t;
typedef struct {int attr;void (*thread)(void *);int priority,stacksize;} iop_thread_t;
typedef struct {void *src,*dest;int size,attr;} SifDmaTransfer_t;
typedef struct {int x;} SifRpcDataQueue_t;
typedef struct {int x;} SifRpcServerData_t;
typedef struct {uint8_t bLength,bDescriptorType,bcdUSB[2],bDeviceClass,a,b,c;uint16_t idVendor,idProduct;} UsbDeviceDescriptor;
typedef struct {uint8_t bLength,bDescriptorType;uint16_t wTotalLength;uint8_t bNumInterfaces,bConfigurationValue;} UsbConfigDescriptor;
typedef struct {uint8_t bLength,bDescriptorType,bEndpointAddress;} UsbEndpointDescriptor;
typedef struct {const char *name;int (*probe)(int),(*connect)(int),(*disconnect)(int);} sceUsbdLddOps;
typedef void (*answer)(int,int,void *);
static const uint8_t *the_config,*about[4];static int size[4],lost,protocol;
static struct {answer f;void *arg,*to;int bytes;} wait[32];
static UsbDeviceDescriptor the_device={18,1,{0},0,0,0,8,0x1ccf,0x8048};
static void *sceUsbdScanStaticDescriptor(int d,void *x,int t){return t==USB_DT_DEVICE?(void *)&the_device:(void *)the_config;}
static int sceUsbdGetDeviceLocation(int d,uint8_t *p){p[0]=1;return 0;}
static int sceUsbdOpenPipe(int d,UsbEndpointDescriptor *e){return e?e->bEndpointAddress&15:0;}
static int sceUsbdClosePipe(int p){return 0;}
static int later(answer f,void *arg,int n){for(int i=16;i<32;i++)if(!wait[i].f){wait[i].f=f;wait[i].arg=arg;wait[i].bytes=n;return 0;}return 1;}
static int sceUsbdControlTransfer(int p,int type,int request,int value,int index,int n,void *to,answer f,void *arg){
 if(type==0x21&&request==0x0b){protocol=value;return later(f,arg,0);}
 assert(type==0x81&&request==6&&value==0x2200&&n==size[index]);memcpy(to,about[index],n-lost);return later(f,arg,n-lost);}
static int sceUsbdSetConfiguration(int p,int c,answer f,void *arg){return later(f,arg,0);}
static int sceUsbdInterruptTransfer(int p,void *to,int n,answer f,void *arg){assert(!wait[p].f);wait[p].f=f;wait[p].arg=arg;wait[p].to=to;wait[p].bytes=n;return 0;}
static int turn(void){for(int i=16;i<32;i++)if(wait[i].f){answer f=wait[i].f;wait[i].f=0;f(lost&&wait[i].bytes?USB_RC_DATAUNDER:0,wait[i].bytes,wait[i].arg);return 1;}return 0;}
static void send(int face,const void *r,int n){int p=face+1;answer f=wait[p].f;assert(f&&n<=wait[p].bytes);memcpy(wait[p].to,r,n);wait[p].f=0;f(0,n,wait[p].arg);}
static int GetSystemTime(iop_sys_clock_t *c){c->lo=c->hi=0;return 0;}static void USec2SysClock(int n,iop_sys_clock_t *c){c->lo=n;c->hi=0;}
static int sceSifDmaStat(int d){return -1;}static int sceSifSetDma(SifDmaTransfer_t *t,int n){return 1;}
static void CpuSuspendIntr(int *s){}static void CpuResumeIntr(int s){}static void DelayThread(int n){}
static int GetThreadId(void){return 1;}static int CreateThread(iop_thread_t *t){return 1;}static int StartThread(int i,void *a){return 0;}
static void DeleteThread(int i){}static void TerminateThread(int i){}
static int RegisterVblankHandler(int a,int b,int (*f)(void *),void *c){return 0;}static void ReleaseVblankHandler(int a,int (*f)(void *)){}
static int sceUsbdRegisterLdd(sceUsbdLddOps *d){return 0;}static void sceUsbdUnregisterLdd(sceUsbdLddOps *d){}
static void sceSifInitRpc(int a){}static void sceSifSetRpcQueue(void *q,int i){}static void sceSifRpcLoop(void *q){}
static void sceSifRegisterRpc(void *s,int i,void *(*f)(int,void *,int),void *b,void *c,void *d,void *q){}
#define _start driver_start
#include "usb_hid/driver.c"
'''


class Mapping(unittest.TestCase):
    def test_a_busy_service_is_asked_again(self):
        page = (OFFDISC / 'launcher' / 'usb_input_ui.h').read_text(encoding='utf-8')
        fetch = page[page.index('static int mui_fetch('):page.index('static void mui_enter(')]
        test = '''#include <assert.h>
#include "usb_hid/native.h"
static int mui_device,busy,last,asked;static unsigned mui_generation;static void usleep(unsigned n){(void)n;}
static int mui_call(int o,mu_request *q,mu_reply *r){(void)o;(void)q;(void)r;asked++;return busy-->0?MU_BUSY:last;}
%s
static int fetched(int times,int result){mu_reply r;busy=times;last=result;asked=0;return mui_fetch(MU_VALUES,&r);}
int main(void){assert(!fetched(0,0)&&asked==1);assert(!fetched(5,0)&&asked==6);assert(fetched(3,-1)==-1);assert(fetched(999,0)==MU_BUSY);return 0;}
''' % fetch
        self.run_c(test)

    def test_a_usb_host_that_is_there_already_is_used(self):
        # Open PS2 Loader reads the game from a USB drive with a host of its own: ours leaves (1), which was taken for a failure
        code = (OFFDISC / 'launcher' / 'usb_input.c').read_text(encoding='utf-8')
        host = code[code.index('static int usb_host('):code.index('static int mui_boot_common(')]
        test = '''#include <assert.h>
#include <stdio.h>
static unsigned char mui_usbd[4];static unsigned mui_usbd_size;static char status[128];static int module,left,loader_host,mui_host_ours;
static int SifExecModuleBuffer(void *p,unsigned n,unsigned a,const char *b,int *r){(void)p;(void)n;(void)a;(void)b;*r=left;return module;}
%s
static int host(int id,int result){module=id;left=result;return usb_host();}
int main(void){assert(!host(40,0)&&!loader_host&&!host(40,2)&&!host(40,1)&&loader_host&&!host(-1,1));mui_host_ours=1;assert(!host(40,1)&&!loader_host);assert(host(-400,0)&&host(40,-1));return 0;}
''' % host
        self.run_c(test)

    def test_the_minidx(self):
        """Its description and reports as posted for dinsfire64/snekbox_firmware (issue 22, pull request 23): 1100 counts a step."""
        self.run_c('''#include <assert.h>
#include <string.h>
#include "usb_hid/scratch.h"
#include "usb_hid/capture.h"
static const uint8_t about[]={0x05,1,0x09,4,0xa1,1,0x85,6,0x05,9,0x19,1,0x29,0x20,0x15,0,0x25,1,0x75,1,0x95,0x20,0x81,2,0x05,1,0xa1,0,0x09,0x30,
 0x09,0x31,0x09,0x33,0x09,0x34,0x16,0,0x80,0x26,0xff,0x7f,0x75,16,0x95,4,0x81,2,0x09,0x32,0x09,0x35,0x15,0x80,0x25,0x7f,0x75,8,0x95,2,0x81,2,0xc0,
 0x05,1,0x09,0x39,0x09,0x39,0x15,1,0x25,8,0x95,2,0x75,4,0x81,2,0xc0,0x05,1,0x09,2,0xa1,1,0x85,1,0x05,9,0x19,1,0x29,8,0x15,0,0x25,1,0x95,8,0x75,1,
 0x81,2,0x05,1,0x09,0x30,0x09,0x31,0x09,0x38,0x15,0x81,0x25,0x7f,0x75,8,0x95,3,0x81,6,0xc0,0x05,1,0x09,6,0xa1,1,0x85,8,0x05,7,0x19,0xe0,0x29,0xe7,
 0x15,0,0x25,1,0x75,1,0x95,8,0x81,2,0x19,0,0x29,0x67,0x15,0,0x25,1,0x75,1,0x95,0x68,0x81,2,0x95,1,0x75,8,0x15,0,0x26,0xe7,0,0x19,0,0x29,0xe7,0x81,0,0xc0};
static mh_model m;static mh_values v,rest;static mk_profile p;static mk_scratch s;static mk_motion motion;static uint64_t now;
static void report(uint32_t buttons,int x){uint8_t r[16]={6};memcpy(r+1,&buttons,4);r[5]=x;r[6]=x>>8;assert(!mh_decode(&m,r,16,&v));}
static unsigned held(uint32_t buttons,int x,unsigned ms){now+=ms;report(buttons,x);mk_scratch_observe(&m,&v,0,&p,&s,now,80);return mk_scratch_peek(&m,&v,&p,&motion,&s,now,80);}
static void bind(unsigned key,uint32_t buttons,int x,unsigned stick){report(0,0);assert(mu_capture_released(&m,&v));rest=v;report(buttons,x);assert(mu_capture_control(&m,&rest,&v,key,stick,p.control+key));}
int main(void){
 uint16_t missing,twice;static const uint8_t mouse[5]={1},keys[16]={8};
 assert(!mh_parse(&m,about,sizeof about)&&m.report_count==3&&m.reports[0].bits[0]==120);
 for(unsigned k=0;k<7;k++)bind(k,1u<<k,0,0);
 bind(MK_START,1u<<8,0,0);bind(MK_SELECT,1u<<10,0,0);bind(MK_CW,0,1100,0);bind(MK_CCW,0,-1100,0);
 assert(!mk_validate(&m,&p,&missing,&twice)&&!missing&&!twice);
 report(0,0);mk_scratch_reset(&m,&v,&p,&s);
 assert(held(0x5,0,1)==0x5);
 int x=0;
 for(int i=0;i<200;i++){x+=1100;assert(held(0x40,(int16_t)x,8)==(0x40|1u<<MK_CW));}          /* on over the end of its count */
 for(int i=0;i<200;i++){x-=1100;assert(held(0,(int16_t)x,8)==1u<<MK_CCW);}                  /* the other way from the first step on */
 assert(!held(0,(int16_t)x,81));
 assert(!mh_decode(&m,mouse,5,&v)&&!mh_decode(&m,keys,16,&v)&&v.value[0]==0);                /* its other two reports change nothing */
 bind(MK_CW,0,32767,0);bind(MK_CCW,0,-32767,0);                                              /* its other mode: the turntable as a stick */
 assert(held(0,32767,8)==1u<<MK_CW&&!held(0,0,8)&&held(0,-32767,8)==1u<<MK_CCW&&!held(0,0,8));
 return 0;}
''', 'usb_hid/hid_report.c', 'usb_hid/bindings.c', 'usb_hid/scratch.c')

    def test_a_loaders_usb_host_gives_way_to_ours(self):
        """Tables as Open PS2 Loader's {image, number << 24 | size} and Neutrino's {image, size, ..} have them, in a made-up memory."""
        self.run_c('''#include <assert.h>
static unsigned char ram[0x100000];
#define LU_AT(a) (ram+((a)&0xfffff))
#include "launcher/loader_usb.h"
static void image(unsigned at,unsigned table,const char *name){unsigned magic=0x464c457f,t[3]={table,0,0x101};memcpy(ram+at,&magic,4);memcpy(ram+at+0x90,t,12);strcpy((char *)ram+at+0x9c,name);}
static unsigned *word(unsigned at){return (unsigned *)(ram+at);}
int main(void){
 static const char ours[]="ours";
 assert(!loader_usb_ours(ours,0x6761));loader_usb_back();
 image(0x98000,0x41e00000,"usbd");image(0xa0000,0x41c00000,"usbd");       /* one that needs it, and the one that is it */
 unsigned *t=word(0x97000);t[0]=0x97008;t[1]=2;t[2]=0x98000;t[3]=1u<<24|0x6000;t[4]=0xa0000;t[5]=6u<<24|0x6681;
 unsigned char before[64];memcpy(before,t,64);
 assert(loader_usb_ours(ours,0x6761)&&t[4]==(unsigned)(unsigned long)ours&&t[5]==(6u<<24|0x6761)&&t[2]==0x98000);
 loader_usb_back();assert(!memcmp(before,t,64));loader_usb_back();assert(!memcmp(before,t,64));
 t[5]=0x6681;assert(loader_usb_ours(ours,0x6761)&&t[5]==0x6761);loader_usb_back();
 t[5]=0x800;assert(!loader_usb_ours(ours,0x6761));                       /* not a whole image */
 return 0;}
''')

    def test_which_devices_are_controllers(self):
        """The driver with a host that plays the device: a controller that calls itself a keyboard, a keyboard, both in one, and looser descriptions."""
        self.run_c(HOST + '''
static const uint8_t pad[]={5,1,9,4,0xa1,1,0x85,6,5,9,0x19,1,0x29,16,0x15,0,0x25,1,0x75,1,0x95,16,0x81,2,5,1,9,0x30,0x16,0,0x80,0x26,0xff,0x7f,0x75,16,0x95,1,0x81,2,0xc0,
 5,1,9,6,0xa1,1,0x85,8,5,7,0x19,0xe0,0x29,0xe7,0x25,1,0x15,0,0x75,1,0x95,8,0x81,2,0xc0};
static const uint8_t board[]={5,1,9,6,0xa1,1,5,7,0x19,0xe0,0x29,0xe7,0x15,0,0x25,1,0x75,1,0x95,8,0x81,2,0xc0};
#define DEVICE(...) static const uint8_t config[]={9,2,sizeof((uint8_t[]){__VA_ARGS__})+9,0,1,1,0,0x80,50,__VA_ARGS__}
#define FACE(n,sub,kind) 9,4,n,0,1,3,sub,kind,0
#define HID(size) 9,0x21,0x11,1,0,1,0x22,size,0
#define INPUT(at,packet) 7,5,at,3,packet,0,1
static int found(void){mu_request r={.version=MU_VERSION};mu_reply *a=rpc(MU_LIST,&r,sizeof r);int n=0;for(int i=0;i<MU_DEVICES;i++)n+=a->data.devices[i].generation!=0;return n;}
static void plug(const uint8_t *c){the_config=c;protocol=-1;assert(probe(1));assert(!connect(1));while(turn()){}}
static void unplug(void){disconnect(1);memset(wait,0,sizeof wait);assert(!found());}
int main(void){
 about[0]=pad;size[0]=sizeof pad;
 {DEVICE(FACE(0,0,0),HID(sizeof pad),INPUT(0x81,64));plug(config);assert(found()==1&&protocol==-1);unplug();}
 {DEVICE(FACE(0,1,1),HID(sizeof pad),INPUT(0x81,16));plug(config);assert(found()==1&&protocol==1);                 /* as a boot keyboard: told to use its description */
  uint8_t r[5]={6,1,0,0x4c,4},key[2]={8,2},odd[2]={9,1};
  send(0,r,5);assert(devices[0].info.connected&&devices[0].values.value[0]==1&&devices[0].values.value[16]==1100);
  send(0,key,2);send(0,odd,2);assert(devices[0].info.connected&&devices[0].values.value[0]==1&&!devices[0].info.errors);  /* what is not its joystick's changes nothing */
  unplug();}
 {DEVICE(FACE(0,1,1),INPUT(0x81,4),HID(sizeof pad));plug(config);assert(found()==1&&devices[0].transfer_bytes==8);unplug();}    /* a report of two packets; the older order */
 lost=3;size[0]=sizeof pad+3;
 {DEVICE(FACE(0,0,0),HID(sizeof pad+3),INPUT(0x81,64));plug(config);assert(found()==1);unplug();}                     /* fewer bytes than it says */
 lost=0;about[0]=board;size[0]=sizeof board;about[1]=pad;size[1]=sizeof pad;
 {DEVICE(FACE(0,1,1),HID(sizeof board),INPUT(0x81,8),FACE(1,0,0),HID(sizeof pad),INPUT(0x82,64));plug(config);assert(found()==1);unplug();}
 {DEVICE(FACE(0,1,1),HID(sizeof board),INPUT(0x81,8));plug(config);assert(!found()&&diagnostics.stage==MU_REJECTED&&diagnostics.result==MH_NOT_GAMEPAD);}
 return 0;}
''', 'usb_hid/hid_report.c', 'usb_hid/bindings.c', 'usb_hid/scratch.c')

    def test_the_minidx_on_a_console(self):
        """Its configuration as USB TEST 3 showed it on a PS2 (1 Jan 2027): a serial port's two interfaces, then the controller's, reports of 16 bytes."""
        about = re.search(r'static const uint8_t about\[\]=\{.*?\};', Path(__file__).read_text(encoding='utf-8'), re.S).group(0)
        self.run_c(HOST + about.replace('about[]', 'joystick[]') + '''
static const uint8_t config[]={9,2,100,0,3,1,0,160,250,8,11,0,2,2,2,0,0,9,4,0,0,1,2,2,0,0,5,36,0,16,1,4,36,2,6,5,36,6,0,1,5,36,1,1,1,7,5,129,3,16,0,16,9,4,1,0,2,10,0,0,0,7,5,2,2,64,0,0,7,5,131,2,64,0,0,9,4,2,0,1,3,0,0,0,9,33,1,1,0,1,34,177,0,7,5,132,3,64,0,1};
int main(void){
 about[2]=joystick;size[2]=sizeof joystick;the_config=config;
 assert(sizeof joystick==177&&probe(1)&&!connect(1));while(turn()){}
 assert(devices[0].configured&&devices[0].info.identity.interface==2&&!devices[1].running);
 uint8_t r[16]={6,1},rest[16]={6};
 for(int i=0;i<5000;i++){send(3,i&1?rest:r,16);assert(devices[0].info.connected&&!devices[0].info.errors&&devices[0].values.value[0]==!(i&1));}    /* on and on */
 return 0;}
''', 'usb_hid/hid_report.c', 'usb_hid/bindings.c', 'usb_hid/scratch.c')

    def test_a_turntable_by_its_place(self):
        """SIRIUS's rules, bm2dx.exe 2009122100: 0x42a710 while playing, 0x4044d0 in the menus."""
        self.run_c('''#include <assert.h>
#include <stdint.h>
#define MU_NATIVE_TEST
#include "usb_hid/turntable.h"
static tt_state t;static unsigned at;static int moved,way,row;static unsigned lines=8,pause;
static void frame(int by){at+=by;moved=tt_step(&t,at&255);way=tt_scratch(&t);row=tt_menu(&t,lines,pause);}
static void rest(void){for(int i=0;i<10;i++)frame(0);assert(!way);}
int main(void){
 at=250;frame(0);assert(!moved&&!way&&!row);
 for(int i=0;i<8;i++){frame(i&1);assert(!way);}                         /* one in two frames is nothing */
 frame(1);assert(!way||way==1);frame(1);assert(way==1&&moved==1);           /* over the end of the count */
 for(int i=0;i<7;i++){frame(0);assert(way==1);}
 frame(0);assert(!way);
 frame(2);assert(way==1);frame(-3);assert(way==1);frame(-3);assert(way==-1);rest();  /* turned round at once: the same scratch */
 for(int i=0;i<6;i++)frame(3);
 frame(-3);frame(-3);assert(!way);frame(-3);assert(way==-1);rest();              /* later: another one, after a frame */
 t.ready=0;frame(0);
 int rows=0;for(int i=0;i<64;i++){frame(1);rows+=row;}assert(rows==8);           /* a row each eight, a frame long */
 for(int i=0;i<16;i++){frame(-4);rows+=row;}assert(rows==0);
 lines=10;pause=15;t.ready=0;frame(0);int last=-99;                           /* MODE SELECT: every ten, and not while its wheel moves */
 for(int i=0;i<200;i++){frame(i%2?5:0);if(row){assert(row==1&&i-last>15);rows++;last=i;}}assert(rows>=9&&rows<=13);
 return 0;}
''')

    def test_a_menus_pace_and_direction(self):
        """Clockwise is down in every menu of the arcade (0x404515, 0x457f8d) and clockwise while playing."""
        self.run_c('''#include <assert.h>
#include <stdint.h>
typedef uint32_t u32;
#define MU_NATIVE_TEST
static int in_play,game;
enum {GAME_SIRIUS=1,GAME_RESORT,GAME_LINCLE};
#define MU_PLAYING() in_play
#define MU_GAME() game
#define MU_SETUP(p) ((void)(p))
#define MU_READ(p,s,b) 0
#define MU_DMA_FRAMES ((volatile mu_frame *)usb_input_frames)
#define MU_ARM_DMA(d) 0
#define MU_ARM_WORDS usb_input_arm_words
#define MU_ARM_BARRIER() ((void)0)
#include "usb_hid/bindings.h"
#include "usb_hid/native.c"
static int rows(u32 scene,int by,int frames){int n=0;unsigned at=0;usb_input_scene=scene;usb_input_turn[0].ready=0;
 for(int i=0;i<frames;i++){usb_input_snapshot.turn[0]=(at&255)<<8;at+=by;unsigned o=usb_input_turning(0,1u);assert(o&1);n+=(int)(o>>MK_CCW&1)-(int)(o>>MK_CW&1);}return n;}
int main(void){
 assert(rows(0x2ab6b0,1,161)==20&&rows(0x2ab6b0,-1,161)==-20);                 /* song select: clockwise down, which is EMPRESS's other way */
 assert(rows(0x2aaae0,1,161)==8&&rows(0x2ab140,1,181)==30);                    /* mode select, class select */
 game=GAME_RESORT;assert(rows(0x2aaae0,1,161)==16&&rows(0x2ab140,1,161)==20&&rows(0x2aac90,1,181)==30);
 game=GAME_LINCLE;assert(rows(0x2aaae0,1,161)==8&&rows(0x2aaae0,5,201)==10&&rows(0x2ab140,1,161)==20);game=0;
 in_play=1;assert(rows(0x2ab6b0,2,60)<-50);in_play=0;
 usb_input_snapshot.turn[0]=-1;assert(usb_input_turning(0,1u<<MK_CW|1)==(1u<<MK_CCW|1)&&!usb_input_turn[0].ready);      /* a turntable of two keys too */
 in_play=1;assert(usb_input_turning(0,1u<<MK_CW)==1u<<MK_CW);
 return 0;}
''')

    def test_where_a_turntable_is(self):
        self.run_c('''#include <assert.h>
#include "usb_hid/bindings.h"
static mh_model m;static mh_values v;static mk_profile p;
static int at(int low,int high,int value,int kind){
 m.field_count=1;m.fields[0].kind=MH_AXIS;m.fields[0].minimum=low;m.fields[0].maximum=high;v.valid[0]=1;v.value[0]=value;m.fields[0].size=high<256?8:high<1024?10:high<65536?16:32;p.control[MK_CW].kind=kind;return mk_turn(&m,&v,&p);}
int main(void){
 assert(at(0,255,0,MK_MOTION_POS)==0&&at(0,255,255,MK_MOTION_POS)==0xff00&&at(0,255,1,MK_MOTION_NEG)==0xfeff);        /* PHOENIXWAN, DJ DAO */
 assert(at(-128,127,0,MK_MOTION_POS)==0x8000&&at(-32768,32767,32767,MK_MOTION_POS)==0xffff);                           /* Arduino's; miniDX */
 assert(at(0,1023,512,MK_MOTION_POS)==0x8000&&at(-2147483647-1,2147483647,0,MK_MOTION_POS)==0x8000);
 assert(at(-127,127,127,MK_MOTION_POS)==0xfe00&&at(-127,127,-128,MK_MOTION_POS)==0xff00&&at(-127,127,-127,MK_MOTION_POS)==0);
 assert(at(0,255,300,MK_MOTION_POS)<0&&at(0,255,9,MK_HIGH)<0&&at(0,3,1,MK_MOTION_POS)<0);
 m.fields[0].flags=MH_RELATIVE;assert(at(-127,127,5,MK_MOTION_POS)<0);m.fields[0].flags=0;                              /* a mouse only moves */
 p.type=MK_DUALSHOCK;assert(at(0,255,9,MK_MOTION_POS)<0);return 0;}
''', 'usb_hid/bindings.c')

    def run_c(self, test, *sources):
        with tempfile.TemporaryDirectory() as d:
            source, exe = Path(d, 'a.c'), Path(d, 'a')
            source.write_text(test)
            subprocess.run(['gcc', '-std=gnu11', '-w', '-I', OFFDISC, source, *(OFFDISC / s for s in sources), '-o', exe], check=True)
            subprocess.run([exe], check=True)


if __name__ == '__main__':
    unittest.main()
