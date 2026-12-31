/* Host test of vdisc.c on a disc: whole sectors straight in, the rest through its room, small files from memory. */
#include <assert.h>
#include <string.h>
#define HOST_TEST
static int sceOpen(const char *p,int f,int m){(void)p;(void)f;(void)m;assert(0);return -1;}
static int sceClose(int f){(void)f;return 0;}
static int sceLseek(int f,int o,int w){(void)f;(void)o;(void)w;assert(0);return -1;}
static int sceRead(int f,void *b,int n){(void)f;(void)b;(void)n;assert(0);return -1;}
static unsigned char disc[64*2048];static int fail,reads,longest;static int waited;
static int sceCdRead(unsigned lba,unsigned n,void *to,const unsigned char *mode)
{
    (void)mode;assert(!((unsigned long)to&63)&&(lba+n)*2048<=sizeof disc);reads++;if((int)n>longest)longest=n;
    if(!fail)memcpy(to,disc+lba*2048,n*2048);return 1;
}
static int sceCdSync(int m){assert(!m);return 0;}
static int sceCdGetError(void){if(fail){fail--;return 48;}return 0;}
static int DelayThread(unsigned n){(void)n;waited++;return 0;}
#include "vdisc.c"
static unsigned char room[4*2048] __attribute__((aligned(64))),to[40*2048+64] __attribute__((aligned(64))),kept[3000];
int main(void)
{
    unsigned i,k,done;
    static ext_t base[]={{100,3,5000,10},{103,30,30*2048,20},{200,2,3000,0}};
    for(i=0;i<sizeof disc;i++)disc[i]=i*7+(i>>11);
    for(i=0;i<sizeof kept;i++)kept[i]=i*3;
    base[2].path=VD_RESIDENT|(unsigned)(unsigned long)kept;
    vd.n_base=3;vd.base=base;vd.disc=room;vd.disc_sectors=4;vd.disc_layer=~0u;
    memset(to,1,sizeof to);assert(!vread(100,4,to,&done)&&done==4);                 /* a file's end, zeros, the next file */
    assert(!memcmp(to,disc+10*2048,5000)&&!memcmp(to+3*2048,disc+20*2048,2048));
    for(i=5000;i<3*2048;i++)assert(!to[i]);
    reads=longest=0;assert(!vread(103,30,to,&done)&&reads==1&&longest==30&&!memcmp(to,disc+20*2048,30*2048));
    for(k=0;k<2;k++)for(i=0;i<5000;i+=617){                                         /* any place, to any address */
        memset(to,9,sizeof to);assert(vd_pread(103,i,9001,to+k*5)==9001&&!memcmp(to+k*5,disc+20*2048+i,9001)&&to[k*5+9001]==9);
    }
    assert(vd_pread(100,4990,100,to)==10&&!to[10]&&!to[99]);
    reads=0;assert(vd_pread(200,100,2900,to)==2900&&!memcmp(to,kept+100,2900)&&!vread(200,2,to,&done)&&!memcmp(to,kept,3000)&&!to[3000]&&!reads);
    memmove(disc+36*2048,disc+20*2048,28*2048);vd.disc_layer=20;                      /* the second layer, as the driver counts it */
    assert(!vread(103,28,to,&done)&&!memcmp(to,disc+36*2048,28*2048)&&vd_pread(103,700,5000,to)==5000&&!memcmp(to,disc+36*2048+700,5000));
    assert(!vread(100,2,to,&done)&&!memcmp(to,disc+10*2048,4096)&&disc_head==DISC_LAYER_HEAD);
    memcpy(disc+20*2048,"\1CD001",6);disc_head=-1;reads=0;                          /* and as Open PS2 Loader does: asked once */
    assert(!vread(103,28,to,&done)&&!memcmp(to,disc+20*2048,28*2048)&&reads==2&&!vread(103,4,to,&done)&&reads==3&&!disc_head);vd.disc_layer=~0u;
    fail=3;waited=0;assert(!vread(100,1,to,&done)&&waited==3&&!vd_error());           /* a scratch: again */
    fail=99;assert(vread(103,2,to,&done)&&!done&&vd_error()==VD_READ_ERROR);
    return 0;
}
