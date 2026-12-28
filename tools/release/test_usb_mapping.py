"""Setting up a USB controller: a report that arrives while the last one is read is not a disconnection."""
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
        with tempfile.TemporaryDirectory() as d:
            source, exe = Path(d, 'a.c'), Path(d, 'a')
            source.write_text(test)
            subprocess.run(['gcc', '-std=gnu11', '-w', '-I', OFFDISC, source, '-o', exe], check=True)
            subprocess.run([exe], check=True)


if __name__ == '__main__':
    unittest.main()
