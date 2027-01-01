#ifndef MEGAMIX_WHEEL_BANK_H
#define MEGAMIX_WHEEL_BANK_H
#include "wheel_cache.h"
/* Launcher-only construction. The index lives in launcher heap, never the
 * game's reserved tables. No song/style limit beyond the caller's count. */
static FILE *wheel_file;
static u32 *wheel_offsets,wheel_count,wheel_pos;
static int wheel_pad(u32 n){
 static const u8 zero[512]={0};
 while(n){u32 k=n>sizeof zero?sizeof zero:n;if(fwrite(zero,1,k,wheel_file)!=k)return -1;n-=k;}
 return 0;
}
static int wheel_begin(u32 count){
 wheel_file=0;wheel_offsets=0;wheel_count=count;wheel_pos=0;
 if(!count)return 0;
 if(count>(0x7fffffffu-16-WC_PAGE)/4)return -1;
 wheel_offsets=malloc(count*4);if(!wheel_offsets)return -1;
 memset(wheel_offsets,255,count*4);
 wheel_file=fopen(game_path("cache/wheel_build.tmp"),"wb");
 if(!wheel_file){free(wheel_offsets);wheel_offsets=0;return -1;}
 wheel_pos=(16+count*4+WC_PAGE-1)&~(WC_PAGE-1);
 if(wheel_pad(wheel_pos)){fclose(wheel_file);wheel_file=0;free(wheel_offsets);wheel_offsets=0;return -1;}
 return 0;
}
/* as wheel_unpack reads it; out has room for size + size / 128 + 1 */
static u32 wheel_pack(const u8 *in,u32 size,u8 *out){
 static u32 last[4096];u32 at=0,i=0,lit=0;
 memset(last,0,sizeof last);                                   /* where three pixels stood last, and one more */
 while(i<size){
  u32 n=0;
  if(size-i>=3){
   u32 *slot=&last[(in[i]*33u^in[i+1]*1031u^in[i+2]*131u)&4095],from=*slot;
   *slot=i+1;
   if(from&&i+1-from<=2048)while(n<18&&i+n<size&&in[from-1+n]==in[i+n])n++;
   if(n>=3){u32 back=i-from;out[at++]=128|(n-3)<<3|back>>8;out[at++]=(u8)back;i+=n;lit=0;continue;}
  }
  if(!lit||out[lit-1]==127){lit=++at;out[lit-1]=0;}else out[lit-1]++;
  out[at++]=in[i++];
 }
 return at;
}
static int wheel_add(u32 k,const u8 *sprite,u32 size){
 static u8 data[12+SPR_W*49];
 if(!wheel_file||k>=wheel_count||size<12||size>12+SPR_W*48||memcmp(sprite,"SPR1",4))return -1;
 memcpy(data,sprite,12);memcpy(data,"SPRZ",4);
 u32 bytes=wheel_pack(sprite+12,size-12,data+12);
 data[8]=(u8)bytes;data[9]=(u8)(bytes>>8);bytes+=12;
 u32 left=WC_PAGE-(wheel_pos&(WC_PAGE-1));
 if(bytes>left){if(wheel_pad(left))return -1;wheel_pos+=left;}
 if(wheel_pos>0x7fffffffu-bytes)return -1;
 wheel_offsets[k]=wheel_pos;
 if(fwrite(data,1,bytes,wheel_file)!=bytes)return -1;
 wheel_pos+=bytes;return 0;
}
static int wheel_finish(void){
 if(!wheel_file)return wheel_count?-1:0;
 int bad=0;u32 pad=(-wheel_pos)&(WC_PAGE-1);
 if(wheel_pad(pad))bad=1;wheel_pos+=pad;
 u32 h[4]={WC_MAGIC,WC_VERSION,wheel_count,WC_PAGE};
 if(fseek(wheel_file,0,SEEK_SET)||fwrite(h,1,16,wheel_file)!=16||fwrite(wheel_offsets,4,wheel_count,wheel_file)!=wheel_count)bad=1;
 if(fclose(wheel_file))bad=1;wheel_file=0;free(wheel_offsets);wheel_offsets=0;
 return bad?-1:0;
}
#endif
