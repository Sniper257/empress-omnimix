"""USB controllers: a report that arrives while the last one is read is not a disconnection, a host that is there already is used,
and Yuancon's miniDX is read, one device for joystick, mouse and keyboard."""
import subprocess
import tempfile
import unittest
from pathlib import Path

OFFDISC = Path(__file__).resolve().parents[1] / 'offdisc'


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
static unsigned char mui_usbd[4];static unsigned mui_usbd_size;static char status[128];static int module,left;
static int SifExecModuleBuffer(void *p,unsigned n,unsigned a,const char *b,int *r){(void)p;(void)n;(void)a;(void)b;*r=left;return module;}
%s
static int host(int id,int result){module=id;left=result;return usb_host();}
int main(void){assert(!host(40,0)&&!host(40,2)&&!host(40,1)&&!host(-1,1));assert(host(-400,0)&&host(40,-1));return 0;}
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
 bind(MK_CW,0,32767,1);bind(MK_CCW,0,-32767,1);                                              /* its other mode: the turntable as a stick */
 assert(held(0,32767,8)==1u<<MK_CW&&!held(0,0,8)&&held(0,-32767,8)==1u<<MK_CCW&&!held(0,0,8));
 return 0;}
''', 'usb_hid/hid_report.c', 'usb_hid/bindings.c', 'usb_hid/scratch.c')

    def run_c(self, test, *sources):
        with tempfile.TemporaryDirectory() as d:
            source, exe = Path(d, 'a.c'), Path(d, 'a')
            source.write_text(test)
            subprocess.run(['gcc', '-std=gnu11', '-w', '-I', OFFDISC, source, *(OFFDISC / s for s in sources), '-o', exe], check=True)
            subprocess.run([exe], check=True)


if __name__ == '__main__':
    unittest.main()
