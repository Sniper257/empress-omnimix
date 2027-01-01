/* Host test of wheel_pack (launcher) and wheel_unpack (game): any pixels come back, damaged ones never write past their place. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <assert.h>
typedef unsigned char u8;typedef unsigned u32;
#define SPR_W 384
static const char *game_path(const char *p){(void)p;return "wheel.tmp";}
#include "launcher/wheel_bank.h"
int main(void){
 static u8 in[12+SPR_W*48],packed[sizeof in*2];
 wheel_begin(3000);
 for(u32 t=0;t<3000;t++){
  u32 w=rand()%SPR_W+1,h=rand()%48+1,n=w*h,colours=1+t%250;u8 *out=malloc(n);
  for(u32 i=0;i<n;i++)in[12+i]=t%2&&i>=w&&rand()%9?in[12+i-w]:rand()%colours;
  u32 m=wheel_pack(in+12,n,packed);
  assert(m<=n+n/128+1&&wheel_unpack(packed,m,out,n)&&!memcmp(out,in+12,n));
  memcpy(in,"SPR1",4);in[4]=w;in[5]=w>>8;in[6]=h;assert(!wheel_add(t,in,12+n));
  for(int i=0;i<4;i++)packed[rand()%m]=rand();
  wheel_unpack(packed,m,out,n);free(out);
 }
 assert(!wheel_finish());return 0;
}
