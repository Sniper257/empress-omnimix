#ifndef MEGAMIX_WHEEL_CACHE_H
#define MEGAMIX_WHEEL_CACHE_H
/* WHL1: LE header magic/version/count/page_bytes, then count absolute u32
 * offsets (~0 for absent). Payload starts on a page boundary; SPRZ records
 * (SPR1 with packed pixels, their length at +8) never cross pages. Cache identity covers the complete padded file. */
#ifndef WC_LOOP
#define WC_LOOP()
#endif
#define WC_MAGIC 0x314c4857u
#define WC_VERSION 2u
#define WC_PAGE 32768u
#define WC_PAGES 4u                 /* kept in memory where it is tight */
#define WC_MOST 48u                 /* and at most: all of them where there is room, so that a title is never waited for */
#define WC_LEAVE (1024u*1024u)      /* what more than WC_PAGES has to leave in one piece for song select itself */
#define WC_PACKED 0x5a525053u
typedef struct {unsigned version,bank;} wheel_cache_config;
/* A title's pixels, packed: a byte under 128 = that many and one more to copy from here; else two bytes, 1LLLLDDD DDDDDDDD =
 * L + 3 pixels again from D + 1 back. About half. 1 when it gives exactly `size` pixels. */
static int wheel_unpack(const unsigned char *in,unsigned bytes,unsigned char *out,unsigned size){
 unsigned i=0,at=0;
 while(i<bytes){
  unsigned c=in[i++],n,back;
  if(c<128){
   n=c+1;if(n>bytes-i||n>size-at)return 0;
   while(n){out[at++]=in[i++];n--;WC_LOOP();}
  }else{
   if(i==bytes)return 0;
   back=((c&7)<<8|in[i++])+1;n=(c>>3&15)+3;if(back>at||n>size-at)return 0;
   while(n){out[at]=out[at-back];at++;n--;WC_LOOP();}
  }
  WC_LOOP();
 }
 return at==size;
}
#endif
