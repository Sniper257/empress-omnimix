#ifndef MEGAMIX_WHEEL_CACHE_H
#define MEGAMIX_WHEEL_CACHE_H
/* WHL1: LE header magic/version/count/page_bytes, then count absolute u32
 * offsets (~0 for absent). Payload starts on a page boundary; SPR1 records
 * never cross pages. Cache identity covers the complete padded file. */
#define WC_MAGIC 0x314c4857u
#define WC_VERSION 1u
#define WC_PAGE 32768u
#define WC_PAGES 4u                 /* kept in memory where it is tight */
#define WC_MOST 48u                 /* and at most: all of them where there is room, so that a title is never waited for */
#define WC_LEAVE (1024u*1024u)      /* what more than WC_PAGES has to leave in one piece for song select itself */
typedef struct {unsigned version,bank;} wheel_cache_config;
#endif
