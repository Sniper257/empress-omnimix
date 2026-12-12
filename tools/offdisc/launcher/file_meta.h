#ifndef MEGAMIX_FILE_META_H
#define MEGAMIX_FILE_META_H
/* Launcher-only, bounded per-boot metadata reuse. No persistent stale index,
 * no game heap/reserved-block ownership; released before ExecPS2. Mutable
 * settings and generated cache products always go directly to storage. */
#define LM_LIMIT (1u*1024u*1024u)       /* size / measure entries: a speed-up only */
#define LM_TEXT_LIMIT (4u*1024u*1024u)  /* song.txt texts and their entries: both prepared caches need every one */
typedef struct lm_entry {struct lm_entry *next;long size;char *text;u32 raw,packed;unsigned measured;char path[1];} lm_entry;
static lm_entry *lm_buckets[256];
static unsigned lm_bytes,lm_text_bytes,lm_peak,lm_size_hits,lm_text_hits,lm_measure_hits,lm_queries;
static unsigned lm_hash(const char *s){unsigned h=2166136261u;while(*s)h=(h^(unsigned char)*s++)*16777619u;return h&255;}
static int lm_source(const char *s){return !strncmp(s,"songs/",6)||!strncmp(s,"EMPRESS/",8)||!strncmp(s,"skins/",6)||!strncmp(s,"mods/",5)||!strncmp(s,"catalog/",8);}
static unsigned *lm_budget(int text,unsigned *limit){*limit=text?LM_TEXT_LIMIT:LM_LIMIT;return text?&lm_text_bytes:&lm_bytes;}
static void lm_spend(unsigned *used,unsigned n){*used+=n;if(lm_bytes+lm_text_bytes>lm_peak)lm_peak=lm_bytes+lm_text_bytes;}
/* create: 1 = a size / measure entry, 2 = a song.txt entry (the text budget) */
static lm_entry *lm_find(const char *s,int create)
{
 if(!lm_source(s))return 0;
 unsigned h=lm_hash(s),limit,*used=lm_budget(create==2,&limit);lm_entry *e=lm_buckets[h];
 while(e){if(!strcmp(e->path,s))return e;e=e->next;}
 unsigned n=sizeof(lm_entry)+strlen(s);
 if(!create || n>limit-*used || !(e=calloc(1,n)))return 0;
 strcpy(e->path,s);e->size=-1;e->next=lm_buckets[h];lm_buckets[h]=e;
 lm_spend(used,n);return e;
}
static void lm_text_keep(const char *s,const char *b,unsigned n)
{
 unsigned len=strlen(s);lm_entry *e;
 if(len<9 || strcmp(s+len-9,"/song.txt") || n>16384 || !(e=lm_find(s,2)) || e->text || n+1>LM_TEXT_LIMIT-lm_text_bytes)return;
 if(!(e->text=malloc(n+1)))return;
 memcpy(e->text,b,n+1);e->size=n;
 lm_spend(&lm_text_bytes,n+1);
}
static void lm_clear(void)
{
 for(unsigned i=0;i<256;i++){lm_entry *e=lm_buckets[i];while(e){lm_entry *next=e->next;free(e->text);free(e);e=next;}lm_buckets[i]=0;}lm_bytes=lm_text_bytes=0;
}
#endif
