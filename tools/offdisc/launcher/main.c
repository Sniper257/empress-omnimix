/* Off-disc launcher for beatmania IIDX 16 EMPRESS.
 *
 * Runs from the offdisc root (PCSX2: boot LAUNCHER.ELF with the host filesystem on; host: = this folder):
 *   EMPRESS/SLPM_552.21, EMPRESS/base.txt, EMPRESS/...   the game minus its songs (unpack.py, split_songs.py)
 *   launcher/vdisc.bin, launcher/vdisc.txt              runtime (virtual disc + song database) and its exe patches
 *   songs/styles.txt                                    style folders in menu order
 *   songs/<style>/style.txt                             "name <title>"; a style with "folder <label.spr>" gets its own
 *                                                       music-select folder (ids 60.., menu in styles.txt order) with
 *                                                       "caption <caption.spr>", "voice <n>", "bar <sprite>";
 *                                                       "custom" = the CUSTOM folder (59); "gamefolder 1" = songs stay
 *                                                       in the game's EMPRESS folder (menu position)
 *   songs/<style>/<song>/song.txt                       one song (tools/offdisc/songfolder.py, split_songs.py)
 *   mods.txt, mods/<x>/mod.txt                          optional patches (W / E lines); mods/480p* = video modes
 *   cache/                                              containers grown at boot (song title sprites)
 * Menu: video mode, mods, styles (on/off). START builds the song list and boots: the game ELF is loaded and patched,
 * the runtime + its tables go into the reserved block after the game's bss, then ExecPS2. Choices -> launcher.cfg.
 *
 * Songs: EMPRESS's own songs keep their ids, records and file ids; their song.txt maps the original sectors to the
 * folder's files and marks the id present (the runtime hides absent ones). Every other song is "added": slot 0..
 * (the game sees alias ids, bound in-game, songdb.h), record from record.bin, new file ids 1062.. at virtual sectors
 * VBASE.., its title card gets data1 index 463..,
 * its text sprites are packed into the wheel/title/genre/artist containers (new sheet, cont.c). */
#ifndef HOST_TEST                                 /* tools/offdisc/test_launcher.c builds build() on the PC */
#include <kernel.h>
#include <sifrpc.h>
#include <loadfile.h>
#include <iopcontrol.h>
#include <libpad.h>
#include <gsKit.h>
#include <dmaKit.h>
#include <malloc.h>
#if defined(MMCE_BENCH) || defined(PORTABLE_LAUNCHER)
#include <sys/stat.h>
#define NEWLIB_PORT_AWARE /* Retain fileXio stdio; config absence probes use raw Dread results. */
#include <fileXio_rpc.h>
#endif
#endif
#include <dirent.h>
#include <stdarg.h>
#include <errno.h>
#include <stdio.h>
#include <time.h>
#include <stdlib.h>
#include <string.h>
#include "cont.h"
#include "input_probe.h"
#include "save_probe.h"
#include "song_resources.h"
#define LOOK_NOW menu_look
#include "songdb.h"                               /* copy of tools/offdisc/songdb.h (build_launcher.sh) */
#include "path_names.h"                           /* copy of tools/offdisc/path_names.h */

#include "hardware_boot.h"
#include "debug_config.h"
#include "menu_settings.h"
#include "profile_location.h"
static ml_target selected_profile={ML_SCHEMA,0,0,ML_OPEN,{0},{0},{0}};
static char selected_game_id[11]="PIZD-00000";
static int profile_prompt;
#include "customize_settings.h"
static struct cs_preferences shared_customize=CS_INITIALIZER;
static struct mm_options shared_options=MM_OPTIONS_INITIALIZER;
static struct mm_control *remod_ctl;                    /* runtime MOD MENU settings (its menu does not open with ReMOD) */
/* for remod_apply at every boot, with a prepared cache too (shared_settings_bind): the runtime's FAST/SLOW and gauge auto
 * shift flag words, lift_cover, option_lit_panel, option_box, exhard_cell_hook */
static u32 choice_calls[8];                         /* custom_choices.c: icon, row, label, view, open, close, choose, rows */
static u32 remod_fs_at, remod_gsm_at, lift_words_at, option_lit_at, option_box_at, exhard_cell_at;
#include "load_profile_launcher.h"
#define RES_LO 0x7c4700u
#define RES_HI 0x994700u                          /* 1,856 KB (docs/omnimix-capacity.md) */
#define TAB_HI (RES_LO + 0xd3000u)                /* 844 KB tables, 692 KB strings; heap/reserve unchanged */
#define MAXI 32
#define MAXSTYLE 48
#define MAXSONG 4096
#define FID0 1062                                 /* first added file id */
#define C_LBA 1219665u                            /* BM2DX16C.DAT: added file offsets are relative to it */
#define DATA1_LBA 134588u
#define DATA1_TAB SKIN_ENTRIES                      /* data1 entries {id, offset, sectors, ?} */
#define DATA1_PTRS 0x23b970u                      /* pointer per data1 index, 463 */
#define DATA1_N 463
#define VBASE 0x400000u                           /* virtual sectors for added files */
#define VGAP 512                                  /* zero sectors after each (movie streamer read-ahead) */
#define CUSTOM FOLD0                              /* music-select folder id of the CUSTOM folder */
#define NFTAB 104                                 /* relocated per-folder tables (bar, label, caption, voice), by folder id 0..103 */

#ifndef HOST_TEST
#include "gfx.h"
#endif

typedef struct { u32 lba, size, path; } ext_t;
#define SECTORS(bytes) (((u32)(bytes) + 2047) / 2048)


typedef struct { char dir[64], name[64]; int on; } item_t;
typedef struct {                                  /* songs/<dir>/style.txt */
    char dir[48], name[48], label[64], caption[64];   /* name, folder bar label .spr, folder caption .spr */
    int on, n;                                    /* enabled, songs */
    int custom, voice, bar, game;                 /* `custom` = the CUSTOM folder, folder voice / bar sprite,
                                                     `gamefolder N` = songs shown by the game's folder N */
    int fold;                                     /* our folder index (id FOLD0 + fold), NOFOLD = none */
    int avoice;                                   /* voices/voices.txt: its arcade folder voice */
} style_t;
typedef struct { char dir[64]; short style, id; u32 sum[2]; } song_t;   /* id -1 = added song; sum: its song.txt */
static void text_sum(u32 sum[2], const char *t)   /* the prepared caches' identity of a song.txt */
{
    u32 a = 2166136261u, b = 5381u;
    for (; *t; t++) { a = (a ^ (u8)*t) * 16777619u; b = (b * 33u) ^ (u8)*t; }
    sum[0] = a; sum[1] = b;
}

static item_t mods[MAXI];
static u8 mod_assets[MAXI];   /* its mod.txt has E lines: files in the prepared build; word-only mods patch at boot */
static int mod_combos;        /* some mod.txt has C lines, which may name any mod: then every mod is in the build */
static style_t styles[MAXSTYLE];
static song_t songs[MAXSONG];
static int input_mode,input_available;
#ifdef PORTABLE_LAUNCHER
static unsigned dl_location_changed;
static char dl_next_game[DL_ROOT],dl_location_notice[120];
#endif
static int debug_enabled,launcher_debug,usb_trace,save_profile_enabled,prep_watch_enabled;
#include "select_profiler/config.h"
static int select_profile_mode,select_profile_seconds=20,select_profile_osd;
static msp_config *select_runtime;
#ifdef PORTABLE_LAUNCHER
static const char *runtime_bin(void){return prep_watch_enabled?"launcher/vdisc-portable-prep.bin":debug_enabled?"launcher/vdisc-portable-debug.bin":"launcher/vdisc-portable.bin";}
static const char *runtime_txt(void){return prep_watch_enabled?"launcher/vdisc-portable-prep.txt":debug_enabled?"launcher/vdisc-portable-debug.txt":"launcher/vdisc-portable.txt";}
#else
static const char *runtime_bin(void){return prep_watch_enabled?"launcher/vdisc-prep.bin":select_profile_mode?"launcher/vdisc-select.bin":debug_enabled?"launcher/vdisc-debug.bin":"launcher/vdisc.bin";}
static const char *runtime_txt(void){return prep_watch_enabled?"launcher/vdisc-prep.txt":select_profile_mode?"launcher/vdisc-select.txt":debug_enabled?"launcher/vdisc-debug.txt":"launcher/vdisc.txt";}
#endif
#if defined(MMCE_BENCH) && !defined(HOST_TEST)
int msp_stage(msp_config *);
#endif

static u32 save_probe_address;
static const char *INPUT_MODES[]={"off","sample only","sample + export","I/O only + export"};
static int save_batch; /* optional autosave batching; native setting still enables/disables autosave */
static int autoboot;   /* start the game without this menu unless START is held (autoboot_go) */
static int all_songs = 1; /* launcher.cfg `allsongs 0`: folders show only songs with the selected difficulty */
static int remod_gas = 1; /* launcher.cfg `remodgas 0`: gauge auto shift with ReMOD (its MOD MENU does not open) */
static int bomb_pack;    /* launcher.cfg `bombpack N`: custom explosion pack N for both players, 0 = the in-game setting */
static int beam_pack;    /* launcher.cfg `beampack N`: custom lane beams N for both players, 0 = EMPRESS's */
static int cover_pack;   /* launcher.cfg `coverpack N`: custom lane cover N for both players, 0 = the in-game setting */
static int event_open; /* launcher.cfg `eventsongs open`: SIRIUS PS2's event songs are in its folders from the start */
static int folder_voice; /* launcher.cfg `foldervoice N`: the voices/ variant (0 EMPRESS, 1 and 2 arcade narrators, 3 SIRIUS's) */
static char select_music[28]; /* launcher.cfg `selectmusic <name>`: song select music from music/music.txt, "" = EMPRESS's */
static int save_format=1,save_config_error;
static u8 save_create_uuid[16];
static int n_mods, n_styles, n_songs, video;  /* video 0 = original 480i, 1 = 480p, 2 = 480p 480 lines */
#define LANE_SHOWN lane_b > 10 ? "+" : "", lane_b - 10       /* -10 to +10, 0 the game's own, as in the game (lane_option.c) */
static int lane_b = 10, beam_len = 10;          /* Skin settings in tenths: lane brightness 0.0-2.0, keybeam length
                                                   0.1-2.0 (1.0 = the game's own) */
static int note_skin, note_h = 10;              /* note skin: 0 = EMPRESS's own, k = nskins[k - 1]; note height in
                                                   tenths of EMPRESS's 6 rows, 0.5-3.0 */
#define SKIN_NOTE_MIN 5
#define SKIN_NOTE_MAX 30
typedef struct { char dir[16], name[40]; int rows; } nskin_t;   /* skins/notes/<dir>/ (mk_note_skins.py) */
static nskin_t nskins[32];
static int n_nskins;
typedef struct { char dir[16], name[40]; int placed; u8 step[4]; short place[12]; } jskin_t;     /* skins/judge/<dir>/ (judge_skins.py) */
static jskin_t jskins[32];
static int skin_random;                          /* launcher.cfg `noteskin *`, `judgeskin *`, `beampack 100`: another one for each song, RANDOM_* (songdb.h) */
static int n_jskins, judge_skin;                 /* judgement skin: 0 = EMPRESS's own, k = jskins[k - 1] */
static int frame_pack, frame_available;       /* bitmask of installed frame packs */
/* the choice of menus: a look, or after those one of HOMES, an arcade as a PS2 game: its look with the arcade's difficulties,
 * courses and title demo; a bit for each choice there is art for, for each look with its own music */
static int menu_choice, menu_look, menu_looks = 1, menu_music;
static const char *const LOOK_NAME[] = { "EMPRESS", "SIRIUS", "RESORT ANTHEM", "LINCLE" };
static const char *const LOOK_DIR[] = { "empress", "sirius", "resort_anthem", "lincle" };       /* *_menus.py; sirius_boxes.py */
#define LOOKS (int)(sizeof LOOK_NAME / sizeof *LOOK_NAME)
#define MENU_COUNT (LOOKS + HOME_COUNT)
#define MENU_SIRIUS 1
#include "home.h"
static const char *menu_name(int choice) { return choice < LOOKS ? LOOK_NAME[choice] : HOMES[choice - LOOKS].name; }
static const char *menu_config(int choice) { return choice < LOOKS ? LOOK_DIR[choice] : HOMES[choice - LOOKS].config; }
static void menu_chosen(void)
{
    home_game = menu_choice < LOOKS ? 0 : menu_choice - LOOKS + 1;
    home = home_game ? HOMES + home_game - 1 : 0;
    menu_look = home ? home->look : menu_choice;
}
/* a file of the look: skins/menus/<look>/<name, a number in it> */
static const char *look_file(const char *name, int n)
{
    static char path[64];
    int at = snprintf(path, sizeof path, "skins/menus/%s/", LOOK_DIR[menu_look]);
    snprintf(path + at, sizeof path - at, name, n);
    return path;
}
/* whether the look has the arcade's courses, credits and gallery: of OMNIMIX's SIRIUS's alone */
static int look_courses(void) { return home || menu_look == MENU_SIRIUS; }
static int accurate;                          /* launcher.cfg `accuracy 1`: ACCURACY MODE of a PS2 game */
static int lift_classic;                      /* under a lifted judge line: 0 the lane cover, 1 black */
static const char *FRAME_DIR[] = { 0, "djt_p1wide", "eighth_p1wide", "sparkle_shower", "sirius", "sirius_black", "iidx_red",
                                   "happy_sky", "distorted", "gold", "dj_troopers", "resort_anthem", "resort_anthem_red",
                                   "resort_anthem_blue", "resort_anthem_silver", "lincle", "lincle_silver", "lincle_purple" };
static const char *FRAME_NAME[] = { "EMPRESS", "DJT P1 wide SP", "8th P1 wide SP", "SPARKLE SHOWER", "SIRIUS", "SIRIUS BLACK",
                                    "IIDX RED", "HAPPY SKY", "DISTORTED", "GOLD", "DJ TROOPERS", "RESORT ANTHEM", "RESORT ANTHEM RED",
                                    "RESORT ANTHEM BLUE", "RESORT ANTHEM SILVER", "LINCLE", "LINCLE SILVER", "LINCLE PURPLE" };
#define FRAME_COUNT 18
#define FRAME_SIRIUS(pack) ((pack) >= 4 && (pack) <= 10)
#define FRAME_ARCADE 3                        /* two files, for the standard and the arcade display mode; before it: P1 wide SP; after it: all SP */
#define SKIN_LANE_MAX 20
static const char *VIDEO[] = { "480i (original)", "480p (448 lines)", "480p (all 480 lines)" };
static const char *VIDEO_DIR[] = { 0, "480p", "480p480" };
static char pad_buf[2][256] __attribute__((aligned(64)));
static char log_[16384];
#ifdef HARDWARE_BENCH
static int list_trace;
#endif

/* build progress screen (percent, step label); the PC harness has no screen */
#ifdef HOST_TEST
static void progress(int pct, const char *what) { (void)pct; (void)what; }
#else
static void progress(int pct, const char *what);
#endif

static int log_live;                              /* 1 = also append each line to launcher.log (during the build) */
static FILE *log_stream;
static char log_disk_buffer[4096];                 /* launcher-only; no allocation survives handoff */

static void logf_(const char *fmt, ...)
{
    va_list ap;
#ifdef CACHE_BUILDER
    va_start(ap, fmt);
    vfprintf(stderr, fmt, ap);
    va_end(ap);
#endif
    if(!launcher_debug)return;
    char msg[512];
    size_t n = strlen(log_);
    va_start(ap, fmt);
    vsnprintf(msg,sizeof msg,fmt,ap);
    va_end(ap);
    size_t len=strlen(msg);
    if(n+len>=sizeof log_){
        char *p=strchr(log_+len,'\n');
        if(p)memmove(log_,p+1,strlen(p+1)+1);else log_[0]=0;
        n=strlen(log_);
    }
    strncat(log_,msg,sizeof log_-n-1);
    if (log_live && log_stream) fputs(msg, log_stream);
}

/* Keep one buffered descriptor. FAT close/sync per verbose line made physical
 * startup pay metadata/flush latency dozens of times. Flush at phase boundaries
 * and close before IOP reset; no descriptor crosses the handoff. */
static void log_start(void)
{
    if(!launcher_debug)return;
    if(log_stream)fclose(log_stream);
    log_stream = fopen(game_path("launcher.log"), "w");
    if(log_stream)setvbuf(log_stream,log_disk_buffer,_IOFBF,sizeof log_disk_buffer);
    log_live = 1;
}

static void log_save(int errs)
{
    log_live = 0;
    if (!log_stream) return;
    fprintf(log_stream, "--- build %s\n", errs ? "FAILED (errors above)" : "ok");
    fclose(log_stream);log_stream=0;
}

#include "file_meta.h"
static long fsize(const char *rel);

#ifdef LOAD_PROFILE
#define slurp slurp_profile_body
#endif
static char *slurp(const char *rel, int *len)
{
    char path[256];
    FILE *f;
    long n;
    char *b;
    lm_entry *meta=lm_find(rel,0);
    if(meta && meta->text){
        b=malloc(meta->size+1);if(!b)return 0;
        memcpy(b,meta->text,meta->size+1);if(len)*len=meta->size;lm_text_hits++;return b;
    }
    n=fsize(rel);if(n<0 || n>0x4000000)return 0;
    snprintf(path, sizeof path, "%s%s",DEV, rel);
#ifdef HARDWARE_BENCH
    if(list_trace)bench_boot_note("L-read %s",rel);
#endif
    if (!(f = fopen(path, "rb"))) return 0;
    b=malloc(n+1);
    if(b){
        if(fread(b,1,n,f)!=(size_t)n || ferror(f)){free(b);b=0;}
        else {b[n]=0;lm_text_keep(rel,b,n);}
    }
    fclose(f);
    if (len) *len = n;
    return b;
}
#ifdef LOAD_PROFILE
#undef slurp
static char * slurp(const char *rel,int *len){if(!lpl_enabled)return slurp_profile_body(rel,len);unsigned phase=lpl_phase;lpl_u64 t=lpl_clock();char * r=slurp_profile_body(rel,len);lpl_add(phase,LPL_SLURP,t,0,0);return r;}
#endif


static long file_size_query(const char *path)
{
    long n=-1;lm_queries++;
#if defined(LAUNCHER_FILE_SIZE) || ((defined(MMCE_BENCH)||defined(PORTABLE_LAUNCHER)) && !defined(HOST_TEST))
#ifdef LOAD_PROFILE
    lpl_u64 start=lpl_enabled?lpl_clock():0;
#endif
#ifdef LAUNCHER_FILE_SIZE
    n=LAUNCHER_FILE_SIZE(path);
#else
    struct stat st;
    if(!stat(path,&st) && S_ISREG(st.st_mode) && st.st_size>=0 && st.st_size<=0x7fffffff)n=st.st_size;
#endif
#ifdef LOAD_PROFILE
    if(lpl_enabled)lpl_add(lpl_phase,LPL_STAT,start,0,n<0);
#endif
    if(n>=0)return n;
#endif
    /* Other backends and an unsupported/failed stat retain the prior path. */
    FILE *f=fopen(path,"rb");if(!f)return -1;
    if(!fseek(f,0,SEEK_END))n=ftell(f);
    if(fclose(f))n=-1;
    return n;
}
static long fsize(const char *rel)
{
    lm_entry *meta=lm_find(rel,0);char path[256];long n;
    if(meta && meta->size>=0){lm_size_hits++;return meta->size;}
    if(snprintf(path,sizeof path,"%s%s",DEV,rel)>=(int)sizeof path)return -1;
    n=file_size_query(path);
    if(n>=0 && (meta=lm_find(rel,1)))meta->size=n;
    return n;
}

/* Generated files are immutable: an active game keeps byte offsets/paths in
 * EE memory even when a second launcher or the host verifier builds a new set.
 * Include two independent 32-bit hashes and the length in each cache name. */
#ifdef LOAD_PROFILE
#define cache_hash cache_hash_profile_body
#endif
static void cache_hash(u32 *a, u32 *b, const u8 *p, int n)
{
    while (n--) { *a = (*a ^ *p) * 16777619u; *b = (*b * 33u) ^ *p++; }
}
#ifdef LOAD_PROFILE
#undef cache_hash
static void cache_hash(u32 *a,u32 *b,const u8 *p,int n){if(!lpl_enabled){cache_hash_profile_body(a,b,p,n);return;}unsigned phase=lpl_phase;lpl_u64 t=lpl_clock();cache_hash_profile_body(a,b,p,n);lpl_add(phase,LPL_HASH,t,n,0);}
#endif


#ifdef LOAD_PROFILE
#define cache_publish cache_publish_profile_body
#endif
/* One cache file written whole: from src (rewound here) or from data; 0 when every byte landed. */
/* A finished .tmp swapped in under its name. PCSX2's host: has no rename (and reports its deletes as failed), so
 * where rename is missing the bytes are copied over and the .tmp is removed. */
static int file_move(const char *from,const char *to)
{
    if (!rename(from,to)) return 0;
    remove(to);
    if (!rename(from,to)) return 0;
    FILE *in=fopen(from,"rb"),*out=in?fopen(to,"wb"):0;char buf[4096];size_t n;int bad=!out;
    while (!bad && (n=fread(buf,1,sizeof buf,in))>0) bad=fwrite(buf,1,n,out)!=n;
    if (in && ferror(in)) bad=1;
    if (in) fclose(in);
    if (out && fclose(out)) bad=1;
    remove(from);
    return bad?-1:0;
}
static int cache_write(const char *path, FILE *src, const u8 *data, int len, u8 *buf, int cap)
{
    FILE *f=fopen(path,"wb");int n,total=0,good;
    if (!f) return -1;
    if (src) {
        rewind(src);
        while ((n=fread(buf,1,cap,src))>0 && fwrite(buf,1,n,f)==(size_t)n) total+=n;
        good=total==len && !ferror(src);
    } else good=fwrite(data,1,len,f)==(size_t)len;
    if (fclose(f)) good=0;
    return good?0:-1;
}

static int cache_publish(char *rel, int cap, const char *tag, const u8 *data, int len, const char *input)
{
    u8 buf[32768];
    u32 a=2166136261u, b=5381u, ca=2166136261u, cb=5381u;
    int n, total=0, good=0;
    char path[256], temp[264];
    FILE *src=0, *f;
    if (input) {
        snprintf(path,sizeof path,"%s%s",DEV,input);
        if (!(src=fopen(path,"rb"))) return -1;
        while ((n=fread(buf,1,sizeof buf,src))>0) { cache_hash(&a,&b,buf,n);total+=n; }
        if (ferror(src) || total!=len) { fclose(src);return -1; }
    } else cache_hash(&a,&b,data,len);
    snprintf(rel,cap,"cache/%s_%08x%08x_%x.bin",tag,(unsigned)a,(unsigned)b,len);
    snprintf(path,sizeof path,"%s%s",DEV,rel);
    /* The name is the content's hash: a file there with other bytes is a copy cut off by a power loss or damaged
     * on the card, written again. New bytes go to a .tmp swapped in whole, so a cut leaves no half file under the
     * name (file_move). */
    if ((f=fopen(path,"rb"))) {
        total=0;
        while ((n=fread(buf,1,sizeof buf,f))>0) { cache_hash(&ca,&cb,buf,n);total+=n; }
        good=!ferror(f) && total==len && ca==a && cb==b;
        fclose(f);
        if (good) { if (src) fclose(src);return 0; }
        logf_("cache file damaged, writing it again: %s\n",rel);
    }
    snprintf(temp,sizeof temp,"%s.tmp",path);
    good=!cache_write(temp,src,data,len,buf,sizeof buf);
    if (good) good=!file_move(temp,path);
    else remove(temp);
    if (src) fclose(src);
    if (!good) logf_("cannot write %s\n",rel);
    return good?0:-1;
}
#ifdef LOAD_PROFILE
#undef cache_publish
static int cache_publish(char *rel,int cap,const char *tag,const u8 *data,int len,const char *input){if(!lpl_enabled)return cache_publish_profile_body(rel,cap,tag,data,len,input);unsigned phase=lpl_phase;lpl_u64 t=lpl_clock();int r=cache_publish_profile_body(rel,cap,tag,data,len,input);lpl_add(phase,LPL_CACHE,t,len,r!=0);return r;}
#endif


/* next line (in place); returns 0 at the end */
static char *line(char **p)
{
    char *s = *p, *e;
    if (!s || !*s) return 0;
    e = strchr(s, '\n');
    if (e) { *e = 0; *p = e + 1; } else *p = s + strlen(s);
    if ((e = strchr(s, '\r'))) *e = 0;
    return s;
}

static int save_uuid_parse(const char *s)
{
    u8 id[16];unsigned any=0;if(strlen(s)!=32)return -1;
    for(unsigned i=0;i<32;i++){
        unsigned d=s[i]>='0' && s[i]<='9'?s[i]-'0':s[i]>='a' && s[i]<='f'?s[i]-'a'+10:s[i]>='A' && s[i]<='F'?s[i]-'A'+10:99;
        if(d>15)return -1;if(!(i&1))id[i/2]=d<<4;else id[i/2]|=d;
    }
    for(unsigned i=0;i<16;i++)any|=id[i];if(!any)return -1;
    memcpy(save_create_uuid,id,16);return 0;
}
#define PS2_SAVE_TITLE ((char *)0x2783d0)       /* in the memory card browser: "beatmania 2DX 16 EMPRESS", full width */

/* An arcade as a PS2 game has a save of its own on the same card, which starts empty: nothing comes over from EMPRESS's */
static ml_target save_target(void)
{
    static const char empress[] = "\x82\x50\x82\x55\x81\x40\x82\x64\x82\x6c\x82\x6f\x82\x71\x82\x64\x82\x72\x82\x72";
    ml_target own = { ML_SCHEMA, 1, selected_profile.port, ML_OWN, { 0 }, { 0 }, { 0 } };
    char *number;
    if (!home) return selected_profile;
    snprintf(own.directory, sizeof own.directory, "%s", home->save);
    if ((number = strstr(PS2_SAVE_TITLE, empress))) strcpy(number, home->title);
    memcpy(own.uuid, save_create_uuid, sizeof own.uuid);
    return own;
}

/* Player state is never part of a prepared image. Resolve the selected runtime
 * anew and apply only this startup policy after BOTH cold and cached builds. */
static int save_profile_bind(void)
{
    save_probe_address=0;
    int len=0,seen=0,sp_seen=0,loc_seen=0;u32 at=0,sp_at=0,loc_at=0,loc_bytes=0;char *meta=slurp(runtime_txt(),&len),*p=meta,*l;
    long bytes=fsize(runtime_bin());
    if(!meta || !len || bytes<24 || bytes>RES_HI-RES_LO){free(meta);return -1;}
    while((l=line(&p))){
        if(!strncmp(l,"profile ",8)){
            unsigned abi;char extra;if(seen++ || sscanf(l+8,"%u %x %c",&abi,&at,&extra)!=2 || abi!=2){free(meta);return -1;}
        }else if(!strncmp(l,"profile_location ",17)){
            unsigned abi;char extra;
            if(loc_seen++ || sscanf(l+17,"%u %x %u %c",&abi,&loc_at,&loc_bytes,&extra)!=3 || abi!=ML_SCHEMA || loc_bytes!=sizeof(ml_target)){free(meta);return -1;}
        }else if(!strncmp(l,"saveprobe ",10)){
            unsigned abi,size;char extra;if(sp_seen++ || sscanf(l+10,"%u %x %u %c",&abi,&sp_at,&size,&extra)!=3 || abi!=1 || size!=sizeof(sp_control)){free(meta);return -1;}
        }
    }
    free(meta);
    if(sp_seen){
        if((sp_at&3) || sp_at<RES_LO || sp_at>RES_LO+(u32)bytes-sizeof(sp_control) || *(u32 *)(unsigned long)sp_at!=1)return -1;
        sp_control *probe=(sp_control *)(unsigned long)sp_at;
        save_probe_address=sp_at;
        probe->enabled=debug_enabled && save_profile_enabled;
        snprintf(probe->path,sizeof probe->path,"%slogs/save-",DEV);
#ifdef LOAD_PROFILE
        probe->count_lo=(u32)lpl_cal_count;probe->count_hi=(u32)(lpl_cal_count>>32);
        probe->bus_lo=(u32)lpl_cal_bus;probe->bus_hi=(u32)(lpl_cal_bus>>32);
        probe->samples=lpl_cal_samples;probe->bus_hz=(u32)lpl_hz();
#endif
    }else if(debug_enabled && save_profile_enabled){logf_("Save profiler needs matching diagnostic runtime\n");return -1;}
    if(!seen)return save_format==1 && !home?0:-1;
    if((at&3) || at<RES_LO || at>RES_LO+(u32)bytes-24 || *(u32 *)(unsigned long)at!=2)return -1;
    unsigned any=0;for(unsigned i=0;i<16;i++)any|=save_create_uuid[i];
    if((save_format==2 || home) && (save_config_error || !any)){logf_("Compact saves require a nonzero saveuuid in launcher.cfg\n");return -1;}
    ml_target target=save_target();int format=home?2:save_format;
    u32 *q=(u32 *)(unsigned long)at;q[1]=format;memcpy(q+2,save_create_uuid,16);
    if(!ml_valid(&target) || (target.managed && (format!=2 || !loc_seen)))return -1;
    if(loc_seen){
        if((loc_at&3) || loc_at<RES_LO || bytes<(int)loc_bytes || loc_at>RES_LO+(u32)bytes-loc_bytes || *(u32 *)(unsigned long)loc_at!=ML_SCHEMA)return -1;
        memcpy((void *)(unsigned long)loc_at,&target,sizeof target);
    }
    if(target.managed){
        /* These native strings are in the clean executable, never in a cached
         * selected profile. Keep the original format and maximum19B basename. */
        if(strcmp((char *)0x26a5b0,"BISLPM-55221BM2DX16"))return -1;
        memset((void *)0x26a5b0,0,20);strcpy((char *)0x26a5b0,target.directory);
    }
    logf_("Save: %s, %s\n",target.managed?target.directory:"EMPRESS's",format==2?"compact A/B (legacy read-only import)":"legacy checkpoint v1");return 0;
}
#include "save_profile_launcher.h"


#ifdef USB_HID
#include "usb_runtime_layout.h"
static mui_runtime_layout usb_layout;
static int usb_runtime_resolve(void)
{
    const char *txt=runtime_txt();
    const char *bin=runtime_bin();
    int len=0;char *meta=slurp(txt,&len);long bytes=fsize(bin);
    int result=bytes>0 && bytes<=(long)(RES_HI-RES_LO)?mui_layout_parse(meta,len,RES_LO,(unsigned)bytes,2,&usb_layout):-1;
    free(meta);
    if(result || *(u32 *)(unsigned long)usb_layout.config!=2){
        usb_layout.config=usb_layout.frames=0;
        logf_("USB runtime layout invalid in %s; matching ABI2 runtime required\n",txt);return -1;
    }
    return 0;
}
static int usb_runtime_bind(unsigned player0,unsigned player1,unsigned *config,unsigned *frames)
{
    if(!usb_layout.config || !usb_layout.frames || *(u32 *)(unsigned long)usb_layout.config!=2)return -1;
    u32 *q=(u32 *)(unsigned long)usb_layout.config;q[1]=player0;q[2]=player1;
    *config=usb_layout.config;*frames=usb_layout.frames;return 0;
}
#endif

static char megamix_remod[64];                  /* mods/<dir> with ReMOD's build for the original MEGAMIX: never loaded */
#define MEGAMIX_REMOD_NAME "PS2 IIDX ReMOD"

static void read_mods(void)
{
    char *b = slurp("mods.txt", 0), *p = b, *l;
    n_mods = mod_combos = 0;
    megamix_remod[0] = 0;
    while ((l = line(&p)) && n_mods < MAXI) {
        char path[160], *m, *q, *ml;
        if (!*l || *l == '#') continue;
        strncpy(mods[n_mods].dir, l, 63);
        strncpy(mods[n_mods].name, l, 63);
        snprintf(path, sizeof path, "mods/%s/mod.txt", l);
        mod_assets[n_mods] = 0;
        if ((m = slurp(path, 0))) {
            q = m;
            while ((ml = line(&q))) {
                if (!strncmp(ml, "name ", 5)) strncpy(mods[n_mods].name, ml + 5, 63);
                if (ml[0] == 'E' && ml[1] == ' ') mod_assets[n_mods] = 1;
                if (ml[0] == 'C' && ml[1] == ' ') mod_combos = 1;
            }
            free(m);
        }
        if (!strncmp(mods[n_mods].name, MEGAMIX_REMOD_NAME, sizeof MEGAMIX_REMOD_NAME - 1)) {
            snprintf(megamix_remod, sizeof megamix_remod, "%s", l);       /* it patches MEGAMIX's runtime, not ours */
            continue;
        }
        mods[n_mods].on = 0;
        n_mods++;
    }
    free(b);
    if (mod_combos) memset(mod_assets, 1, sizeof mod_assets);
}

/* ---- song folders ---- */
static int cmp_song(const void *a, const void *b)
{
    const song_t *x = a, *y = b;
    return x->style != y->style ? x->style - y->style : strcmp(x->dir, y->dir);
}

/* Generated releases use authoritative installed-set indexes. Developer roots
 * without the marker retain directory discovery and index fallback. */
static int list_style(int st)
{
    char path[160], *b, *p, *l;
    int n = 0, first = n_songs;
    char *marker=slurp("catalog/indexed.txt",0);
    int indexed=marker && !strcmp(marker,"1\n");
    free(marker);
    DIR *d;
    struct dirent *e;
    snprintf(path, sizeof path, "%ssongs/%s",DEV, styles[st].dir);
    if (!indexed && (d = opendir(path))) {
        while ((e = readdir(d)) && n_songs < MAXSONG) {
            if (e->d_name[0] == '.' || e->d_name[0] == '_') continue;
            strncpy(songs[n_songs].dir, e->d_name, 63);
            songs[n_songs].style = st; songs[n_songs].id = -2;
            n_songs++; n++;
        }
        closedir(d);
    }
    if (!n) {
        snprintf(path, sizeof path, "songs/%s/index.txt", styles[st].dir);
        if ((b = slurp(path, 0))) {
            p = b;
            while ((l = line(&p)) && n_songs < MAXSONG) {
                if (!*l || *l == '#') continue;
                strncpy(songs[n_songs].dir, l, 63);
                songs[n_songs].style = st; songs[n_songs].id = -2;
                n_songs++; n++;
            }
            free(b);
        }
    }
    /* keep folders with a song.txt; EMPRESS songs say "id <n>" */
    {
        int i, k = first;
        for (i = first; i < n_songs; i++) {
            char *t, *q;
            snprintf(path, sizeof path, "songs/%s/%s/song.txt", styles[st].dir, songs[i].dir);
            if (!(t = slurp(path, 0))) continue;
            songs[i].id = -1;
            text_sum(songs[i].sum, t);
            q = t;
            while ((l = line(&q))) if (!strncmp(l, "id ", 3)) { songs[i].id = atoi(l + 3); break; }
            free(t);
            songs[k++] = songs[i];
        }
        n_songs = k;
    }
    qsort(songs + first, n_songs - first, sizeof(song_t), cmp_song);
    return n_songs - first;
}

static int sc_load(void);
static void sc_store(void);
static void read_styles_inner(void)
{
    char *b = slurp("songs/styles.txt", 0), *p = b, *l, path[160];
    n_styles = n_songs = 0;
    while ((l = line(&p)) && n_styles < MAXSTYLE) {
        style_t *s = &styles[n_styles];
        char *t, *q, *tl;
        if (!*l || *l == '#') continue;
        memset(s, 0, sizeof *s);
        strncpy(s->dir, l, 47);
        strncpy(s->name, l, 47);
        snprintf(path, sizeof path, "songs/%s/style.txt", l);
        if ((t = slurp(path, 0))) {
            q = t;
            while ((tl = line(&q))) {
                if (!strncmp(tl, "name ", 5)) strncpy(s->name, tl + 5, 47);
                if (!strncmp(tl, "folder ", 7)) strncpy(s->label, tl + 7, 63);
                if (!strncmp(tl, "caption ", 8)) strncpy(s->caption, tl + 8, 63);
                if (!strcmp(tl, "custom")) s->custom = 1;
                if (!strncmp(tl, "voice ", 6)) s->voice = atoi(tl + 6);
                if (!strncmp(tl, "bar ", 4)) s->bar = strtoul(tl + 4, 0, 0);
                if (!strncmp(tl, "gamefolder ", 11)) s->game = atoi(tl + 11);
            }
            free(t);
        }
        s->on = 1;
        s->n = list_style(n_styles);
        n_styles++;
    }
    free(b);
}

/* voices/voices.txt (arcade_voices.py): the navigators' voice banks (files 39..42) in up to six variants (0 the
 * game's own voices, 1 and 2 an arcade narrator's, 3 SIRIUS's, 4 Resort Anthem's, 5 Lincle's), all with the newer styles' voices added in the same slots, and
 * those styles' voices. The picked variant's banks take fresh sectors and the game's file table points there. */
#define VOICE_FILE0 39
#define VOICE_FILES 4
#define VOICE_SETS 6                              /* the last three always their PS2 game's (home.h); silent for the folders they never name, as */
#define VOICE_SILENT 69                           /* ... FAVORITE's */
#define FILE_TABLE 0x23c2f0u
#define FILE_LBA0 0x1c7b1u                        /* files 0..0x37 count their sectors from here */
static const u32 VOICE_NATIVE[VOICE_FILES][3] = {  /* sectors from FILE_LBA0, sectors, bytes */
    { 0x2441, 0x3ad, 0x1d6060 }, { 0x27ee, 0x3bb, 0x1dd4d0 }, { 0x2ba9, 0x371, 0x1b8520 }, { 0x2f1a, 0x3c2, 0x1e0ad0 } };
static const char *const VOICE_NAMES[VOICE_SETS] = { "EMPRESS", "ARCADE 1", "ARCADE 2", "SIRIUS", "RESORT ANTHEM", "LINCLE" };
static char voice_bank[VOICE_SETS][VOICE_FILES][64];

/* music/music.txt (select_music.py): `select <file> <name>`, the arcade menu loops picked, and `decide <file>
 * <bank>`, a loop's decide jingle. The chosen loop takes the place of file 44, EMPRESS's own select music, in the
 * game's file table, as a folder voice variant does. Every pick of a mode or song plays EMPRESS's decide sound, sound 3
 * of its system bank (file 2, loaded at boot): a loop's jingle comes as that whole bank with the jingle for sound 3 (no
 * bigger than the game's own), and takes the place of file 2; a loop without one keeps EMPRESS's. */
#define MUSIC_FILE 44
#define MUSIC_MAX 64                              /* select_music.py LOOPS_MAX */
#define JINGLE_FILE 2
static const u32 MUSIC_NATIVE[3] = { 0x33c2, 0x158, 0xabf60 }, JINGLE_NATIVE[3] = { 0x19e, 0x3ce, 0x1e6ff0 };
static struct { char rel[64], name[28], decide[LOOKS][64]; } musics[MUSIC_MAX];   /* decide: its jingle's bank, on EMPRESS's own and on each look's */
static int n_musics;
static u32 *W(u32 va);
static int apply_word(u32 va, u32 orig, u32 nw, const char *who);
static u32 vfile(const char *rel, u32 *sec, u32 *size, const char *who);
static u8 narrators[VOICE_SETS];                  /* voices.txt: how many a PS2 game has, each in the bank of one of EMPRESS's navigators; 0 = one in all of them */
static int exhard_voice, failed_voice;            /* voices.txt: ReMOD's EX-HARD CLEAR folder's, 0 = HARD CLEAR's; FAILED's */
static int decide_voice[EVENT_FRAMES - 1];        /* .. and the sounds of a chosen song in PARALLEL ROTATION's folders */
#define OPENING_DECIDE 5                          /* the first event's: a sound of the look's bank (sirius_sounds.py) */
static int voice_sets;                            /* bit n: variant n has all its banks */
#define voices_present (voice_sets & 1)

static int voice_fixed(void) { return home && voice_sets >> home->voices & 1; }
static int voice_set(void) { return voice_fixed() ? home->voices : folder_voice >= 0 && folder_voice < VOICE_SETS && (voice_sets >> folder_voice & 1) ? folder_voice : 0; }

static void read_voices(void)
{
    char *b = slurp("voices/voices.txt", 0), *p = b, *l, dir[48];
    int i, set, id, v, banks[VOICE_SETS] = { 0 };
    voice_sets = exhard_voice = failed_voice = 0;
    for (i = 0; i < n_styles; i++) styles[i].avoice = 0;
    memset(voice_bank, 0, sizeof voice_bank);
    memset(narrators, 0, sizeof narrators);
    if (!b) return;
    while ((l = line(&p))) {
        char rel[64];
        if (sscanf(l, "bank %d %d %63s", &set, &id, rel) == 3 && set >= 0 && set < VOICE_SETS &&
            id >= VOICE_FILE0 && id < VOICE_FILE0 + VOICE_FILES && !voice_bank[set][id - VOICE_FILE0][0] &&
            !strncmp(rel, "voices/", 7) && !strstr(rel, "..")) {
            strcpy(voice_bank[set][id - VOICE_FILE0], rel);
            banks[set]++;
        } else if (sscanf(l, "style %47s %d", dir, &v) == 2 && v > 0 && v < 0x800) {
            for (i = 0; i < n_styles; i++) if (!strcmp(styles[i].dir, dir)) styles[i].avoice = v;
        } else if (sscanf(l, "folder exhard %d", &v) == 1 && v > 0 && v < 0x800) exhard_voice = v;
        else if (sscanf(l, "folder failed %d", &v) == 1 && v > 0 && v < 0x800) failed_voice = v;
        else if (sscanf(l, "narrators %d %d", &set, &v) == 2 && set >= 0 && set < VOICE_SETS && v > 1 && v <= VOICE_FILES) narrators[set] = v;
        else if (sscanf(l, "folder decide%d %d", &i, &v) == 2 && i >= 0 && i < EVENT_FRAMES - 1 && v > 0 && v < 0x800) decide_voice[i] = v;
    }
    free(b);
    for (set = 0; set < VOICE_SETS; set++) if (banks[set] == VOICE_FILES) voice_sets |= 1 << set;
    if (!voices_present) {
        logf_("voices: banks missing, arcade folder voices off\n");
        voice_sets = exhard_voice = failed_voice = 0;
        for (i = 0; i < n_styles; i++) styles[i].avoice = 0;
    }
}

/* the game's file table words (sectors from FILE_LBA0, sectors, bytes) of each voice variant's banks, each
 * select music and the menus' look's own, 0 = none; in the reserved block, so the prepared build keeps it (its header points here) */
/* SIRIUS PS2's select musics but the first (sirius_sounds.py): the files of EMPRESS's that each takes the place of, the bank with the
 * sound of a pick and the loop; the last one's loop is EMPRESS's own */
#define SELECTS 5
static const u8 SELECT_FILES[SELECTS][2] = { { 3, 4 }, { 5, 6 }, { 7, 8 }, { 9, 10 }, { 15, 16 } };
#define select_musics() (home_game == GAME_SIRIUS && sound_ext && sound_ext->select[SELECTS - 1][0][1])
static const u8 LOOK_FILES[] = { 1, JINGLE_FILE, MUSIC_FILE, 48, 52,       /* sirius_sounds.py: two banks, song select, the menus, the title */
                                 3, 4, 5, 6, 7, 8, 9, 10, 21, 22, 13, 14, 15, 16, 17, 18, 19, 20,     /* resort_sounds.py: CUSTOMIZE's music, each with its pick before it; */
                                 0 };                                                       /* a song's own bank */
#define LOOK_MUSICS 5
#define LOOK_SOUNDS (int)sizeof LOOK_FILES
typedef struct { u32 voice[VOICE_SETS][VOICE_FILES][3], music[MUSIC_MAX][3], jingle[MUSIC_MAX][3], look[LOOK_SOUNDS][3], credits[3], select[SELECTS][2][3]; } sound_ext_t;
static sound_ext_t *sound_ext;
static sdb_t *sdb;
static void *tab_alloc(u32 n);
static const char *look_sound(int i);
static void menu_parts(void);

static const char *music_jingle(int i) { const char *own = musics[i].decide[menu_look]; return own[0] ? own : musics[i].decide[0]; }

static int sound_file(u32 ext[3], const char *rel, const char *who)
{
    u32 sec, size, at = vfile(rel, &sec, &size, who);
    if (!at) return -1;
    ext[0] = at - FILE_LBA0; ext[1] = sec; ext[2] = size;
    return 0;
}

#define CREDITS_SOUND 53                        /* sirius_ending.py: the staff roll's music */
#define CREDITS_START 0x186150u                 /* the staff roll's frame at which it begins: none, credits.c does it */

/* prepared build: every voice variant's banks, every select music and the look's sounds get sectors */
static int sound_files(void)
{
    sound_ext = 0;
    if (!voices_present && !n_musics && !menu_look) return 0;
    if (!(sound_ext = tab_alloc(sizeof *sound_ext))) return -1;
    for (int set = 0; set < VOICE_SETS; set++)
        for (int i = 0; voice_sets >> set & 1 && i < VOICE_FILES; i++)
            if (sound_file(sound_ext->voice[set][i], voice_bank[set][i], "voices")) return -1;
    for (int i = 0; i < n_musics; i++)
        if (sound_file(sound_ext->music[i], musics[i].rel, "select music") ||
            (music_jingle(i)[0] && sound_file(sound_ext->jingle[i], music_jingle(i), "select music"))) return -1;
    for (int i = 0; i < LOOK_SOUNDS; i++)
        if (look_sound(i) && sound_file(sound_ext->look[i], look_sound(i), "menus")) return -1;
    if (look_any() && fsize(look_file("53ps2.snd", 0)) > 0 && sound_file(sound_ext->credits, look_file("53ps2.snd", 0), "credits")) return -1;
    memcpy(sound_ext->select[SELECTS - 1][1], MUSIC_NATIVE, sizeof MUSIC_NATIVE);
    for (int i = 0, all = home_game == GAME_SIRIUS; i < SELECTS * 2 - 1; i++) {
        char path[48];
        snprintf(path, sizeof path, "skins/menus/sirius/%s%d.snd", i % 2 ? "select" : "pick", i / 2 + 1);
        all = all && fsize(path) > 0;
        if (all && sound_file(sound_ext->select[i / 2][i % 2], path, "select music")) return -1;
    }
    return 0;
}

/* every boot, built or restored: the game's file table to the chosen variant (the image keeps the game's own) */
static int voice_choose(void)
{
    int i, errs = 0, set = voice_set();
    if (!sound_ext || !sound_ext->voice[set][0][1]) return 0;
    for (i = 0; i < VOICE_FILES; i++)
        for (int w = 0; w < 3; w++)
            errs += apply_word(FILE_TABLE + (VOICE_FILE0 + i) * 12 + w * 4, VOICE_NATIVE[i][w], sound_ext->voice[set][i][w], "voices");
    if (!errs) logf_("voices: %s\n", VOICE_NAMES[set]);
    return errs ? -1 : 0;
}

static void read_musics(void)
{
    char *b = slurp("music/music.txt", 0), *p = b, *l;
    n_musics = 0;
    while (b && (l = line(&p))) {
        char kind[24], rel[64], jingle[64]; int at = 0;
        if (n_musics < MUSIC_MAX && sscanf(l, "select %63s %n", rel, &at) == 1 && at && l[at] &&
            strlen(l + at) < sizeof musics[0].name && !strncmp(rel, "music/", 6) && !strstr(rel, "..")) {
            strcpy(musics[n_musics].rel, rel);
            strcpy(musics[n_musics].name, l + at);
            memset(musics[n_musics++].decide, 0, sizeof musics[0].decide);
        } else if (sscanf(l, "%23s %63s %63s", kind, rel, jingle) == 3 && !strncmp(kind, "decide", 6) && !strncmp(jingle, "music/", 6) && !strstr(jingle, "..")) {
            int look = 0;
            if (kind[6]) for (look = 1; look < LOOKS && (kind[6] != '/' || strcmp(kind + 7, LOOK_DIR[look])); look++) ;
            for (int i = 0; look < LOOKS && i < n_musics; i++)      /* after its loop's line (select_music.py) */
                if (!strcmp(musics[i].rel, rel)) strcpy(musics[i].decide[look], jingle);
        }
    }
    free(b);
}

static int music_index(void) { for (int i = 0; i < n_musics; i++) if (!strcmp(musics[i].name, select_music)) return i; return -1; }

/* every boot, built or restored: file 44 to the chosen select music (the image keeps the game's own) */
static int music_choose(void)
{
    int errs = 0, i = music_index();
    if (i < 0 || !sound_ext || !sound_ext->music[i][1]) return 0;
    for (int w = 0; w < 3; w++)
        errs += apply_word(FILE_TABLE + MUSIC_FILE * 12 + w * 4, MUSIC_NATIVE[w], sound_ext->music[i][w], "select music");
    int jingle = sound_ext->jingle[i][1] != 0;
    if (jingle)
        for (int w = 0; w < 3; w++)
            errs += apply_word(FILE_TABLE + JINGLE_FILE * 12 + w * 4, JINGLE_NATIVE[w], sound_ext->jingle[i][w], "select music");
    if (!errs) logf_("select music: %s%s\n", musics[i].name, jingle ? " (decide jingle)" : "");
    return errs ? -1 : 0;
}

/* every boot, before music_choose, whose choice goes first: the files that the menus' look has sounds for. Mode select has
 * no music of its own (1: what plays goes on); with a look's it gets the menus' (10: file 48) */
#define MODE_MUSIC 0x15ae34u
#define MENU_MUSIC 0x13d8a4u             /* the file of the records', statistics' and rivals' music: with a look's own mode select's, which then just goes on */
#define RESULT_PICK 0x21f834u            /* a pick in the small menu after the results: a sound of its own, */
#define RESULT_BANK 771600u              /* in the bank that is filled up with it (sirius_sounds.py) */
static const u32 LINCLE_PICKS[][3] = {   /* a mode's pick (EMPRESS plays a song's) and the way out of the entry: sounds of their own in the system bank (lincle_sounds.py); 5 is heard for 7 */
    { 0x159efc, 0x24040003, 0x24040007 }, { 0x15a0e0, 0x24040003, 0x24040007 }, { 0x15a21c, 0x24040003, 0x24040007 }, { 0x15a764, 0x24040003, 0x24040007 },
    { 0x1579a0, 0x24040004, 0x2404000e }, { 0x2219fc, 0x24040007, 0x24040005 } };
static int look_choose(void)
{
    int errs = 0, n = 0, i = music_index();
    for (int k = 0; sound_ext && k < LOOK_SOUNDS; k++) {
        u32 *ext = sound_ext->look[k];
        int file = LOOK_FILES[k];
        if (!ext[1] || (i >= 0 && (file == MUSIC_FILE ? sound_ext->music[i][1] : file == JINGLE_FILE ? sound_ext->jingle[i][1] : 0))) continue;
        for (int w = 0; w < 3; w++) {
            u32 at = FILE_TABLE + file * 12 + w * 4;
            errs += apply_word(at, *W(at), ext[w], "menus");
        }
        if (file == 1 && look_any() && ext[2] >= RESULT_BANK) errs += apply_word(RESULT_PICK, 0x34440011, 0x3444000a, "menus");
        for (u32 j = 0; file == JINGLE_FILE && look_is(GAME_LINCLE) && j < sizeof LINCLE_PICKS / sizeof *LINCLE_PICKS; j++)
            errs += apply_word(LINCLE_PICKS[j][0], LINCLE_PICKS[j][1], LINCLE_PICKS[j][2], "menus");
        if (file == 48) errs += apply_word(MODE_MUSIC, 0x24060001, 0x2406000a, "menus") + apply_word(MENU_MUSIC, 0x24120031, 0x24120030, "menus");
        n++;
    }
    if (sdb->event && sdb->event->credits && sound_ext && sound_ext->credits[1]) {
        for (int w = 0; w < 3; w++) { u32 at = FILE_TABLE + CREDITS_SOUND * 12 + w * 4; errs += apply_word(at, *W(at), sound_ext->credits[w], "credits"); }
        errs += apply_word(CREDITS_START, 0x2402004a, 0x2402ffff, "credits");
    }
    for (int k = 0; select_musics() && k < SELECTS * 2; k++)
        for (int w = 0; w < 3; w++) { u32 at = FILE_TABLE + SELECT_FILES[k / 2][k % 2] * 12 + w * 4; errs += apply_word(at, *W(at), sound_ext->select[k / 2][k % 2][w], "select music"); }
    if (n) logf_("menus: %d sound files\n", n);
    return errs ? -1 : 0;
}

/* custom/catalog.txt explosion packs (kind 1), for the settings page; custom_art_build checks the catalog itself */
static struct { int id, ticks; char name[28], path[96]; } bombs[CUSTOM_ART_MAX];
static int n_bombs;

static void read_bomb_packs(void)
{
    char *b = slurp("custom/catalog.txt", 0), *p = b, *l;
    n_bombs = 0;
    if (!b) return;
    if ((l = line(&p)) && !strcmp(l, "MMCA1"))
        while ((l = line(&p)) && n_bombs < (int)CUSTOM_ART_MAX) {
            unsigned kind, id, frames; int x, y, at = 0; char path[96];
            if (sscanf(l, "%u %u %u %d %d %95s %n", &kind, &id, &frames, &x, &y, path, &at) == 6 && kind == 1 && at &&
                id && id <= CUSTOM_ART_MAX && strlen(l + at) <= 27) {
                bombs[n_bombs].id = id;
                bombs[n_bombs].ticks = frames;
                snprintf(bombs[n_bombs].name, sizeof bombs[0].name, "%s", l + at);
                snprintf(bombs[n_bombs].path, sizeof bombs[0].path, "%s", path);
                n_bombs++;
            }
        }
    free(b);
}

static int bomb_index(void) { for (int i = 0; i < n_bombs; i++) if (bombs[i].id == bomb_pack) return i; return -1; }

/* custom/catalog.txt lane covers (kind 2, the wide one; its narrow one is kind 3 under the same id) */
static struct { int id; char name[28], narrow[96]; } covers[CUSTOM_COVER_MAX];
static int n_covers;

static void read_cover_packs(void)
{
    char *b = slurp("custom/catalog.txt", 0), *p = b, *l;
    n_covers = 0;
    if (!b) return;
    if ((l = line(&p)) && !strcmp(l, "MMCA1"))
        while ((l = line(&p)) && n_covers < (int)CUSTOM_COVER_MAX) {
            unsigned kind, id, frames; int x, y, at = 0; char path[96];
            int ok = sscanf(l, "%u %u %u %d %d %95s %n", &kind, &id, &frames, &x, &y, path, &at) == 6 && at;
            if (ok && kind == 2 && id && id <= CUSTOM_COVER_MAX && strlen(l + at) <= 27) {
                covers[n_covers].id = id;
                covers[n_covers].narrow[0] = 0;
                snprintf(covers[n_covers].name, sizeof covers[0].name, "%s", l + at);
                n_covers++;
            } else if (ok && kind == 3)                 /* its narrow one (after every kind 2 line), for the preview */
                for (int i = 0; i < n_covers; i++)
                    if (covers[i].id == (int)id) snprintf(covers[i].narrow, sizeof covers[0].narrow, "%s", path);
        }
    free(b);
}

/* custom/catalog.txt lane beams (kind 4) */
static struct { int id; char name[28], path[96]; } beams[CUSTOM_ART_MAX];
static int n_beams;

static void read_beam_packs(void)
{
    char *b = slurp("custom/catalog.txt", 0), *p = b, *l;
    n_beams = 0;
    if (!b) return;
    if ((l = line(&p)) && !strcmp(l, "MMCA1"))
        while ((l = line(&p)) && n_beams < (int)CUSTOM_ART_MAX) {
            unsigned kind, id, frames; int x, y, at = 0; char path[96];
            if (sscanf(l, "%u %u %u %d %d %95s %n", &kind, &id, &frames, &x, &y, path, &at) == 6 && at && kind == LANE_BEAM_KIND &&
                id && id <= CUSTOM_ART_MAX && strlen(l + at) <= 27) {
                beams[n_beams].id = id;
                snprintf(beams[n_beams].name, sizeof beams[0].name, "%s", l + at);
                snprintf(beams[n_beams].path, sizeof beams[0].path, "%s", path);
                n_beams++;
            }
        }
    free(b);
}

static int beam_index(void) { for (int i = 0; i < n_beams; i++) if (beams[i].id == beam_pack) return i; return -1; }
/* custom/covers.txt (lane_covers.py): an imported cover that is not made any more, as EMPRESS has the picture: the choice of it becomes hers */
static void cover_paired(void)
{
    char *b = cover_pack ? slurp("custom/covers.txt", 0) : 0, *p = b, *l;
    int pack, own;
    while (b && (l = line(&p))) if (sscanf(l, "%d %d", &pack, &own) == 2 && pack == cover_pack && own >= 0 && own < (int)COVER_RANDOM) {
        cover_pack = 0;
        shared_customize.art[0][2] = shared_customize.art[1][2] = own;
    }
    free(b);
}
static int cover_index(void) { for (int i = 0; i < n_covers; i++) if (covers[i].id == cover_pack) return i; return -1; }

static void read_styles(void)
{
    clock_t t=clock();int hit=sc_load();
    if(!hit){read_styles_inner();sc_store();}
    logf_("stage song folders: %lu ms (%s)\n",(unsigned long)((clock()-t)*1000.0/CLOCKS_PER_SEC),hit?"prepared":"read");
}

/* "place": 12 numbers, the word / GOOD word / first digit x tables for 1-4 digits (judge_skins.py); 1 if all 12 */
static int read_place(const char *m, short *place)
{
    int k;
    char *e;
    for (k = 0; k < 12; k++) {
        long v = strtol(m, &e, 10);
        if (e == m || v < -64 || v > 256) return 0;
        place[k] = (short)v; m = e;
    }
    return 1;
}

/* "step": digit spacing for 1-4 digit combos; one number is all four */
static void read_steps(const char *m, u8 *step)
{
    int k, v = 16;
    char *e;
    for (k = 0; k < 4; k++) {
        long n = strtol(m, &e, 10);
        if (e != m && n > 0 && n < 64) v = (int)n;
        step[k] = (u8)v; m = e;
    }
}

/* ---- judgement skins: skins/judge/list.txt (dirs in menu order), <dir>/skin.txt ("name ...") ---- */
static void read_judge_skins(void)
{
    char *b = slurp("skins/judge/list.txt", 0), *p = b, *l, path[96];
    while (b && (l = line(&p)) && n_jskins < (int)(sizeof jskins / sizeof jskins[0])) {
        jskin_t *k = &jskins[n_jskins];
        char *t, *q, *m;
        if (!*l) continue;
        snprintf(k->dir, sizeof k->dir, "%s", l);
        snprintf(k->name, sizeof k->name, "%s", l);
        snprintf(path, sizeof path, "skins/judge/%s/skin.txt", k->dir);
        if (!(t = slurp(path, 0))) continue;
        q = t;
        memset(k->step, 16, sizeof k->step);
        while ((m = line(&q))) {
            if (!strncmp(m, "name ", 5)) snprintf(k->name, sizeof k->name, "%s", m + 5);
            if (!strncmp(m, "step ", 5)) read_steps(m + 5, k->step);
            if (!strncmp(m, "place ", 6)) k->placed = read_place(m + 6, k->place);
        }
        free(t);
        n_jskins++;
    }
    free(b);
}

/* ---- note skins: skins/notes/list.txt (dirs in menu order), <dir>/skin.txt ("name ...", "rows N") ---- */
static void read_note_skins(void)
{
    char *b = slurp("skins/notes/list.txt", 0), *p = b, *l, path[96];
    while (b && (l = line(&p)) && n_nskins < (int)(sizeof nskins / sizeof nskins[0])) {
        nskin_t *k = &nskins[n_nskins];
        char *t, *q, *m;
        if (!*l) continue;
        snprintf(k->dir, sizeof k->dir, "%s", l);
        snprintf(k->name, sizeof k->name, "%s", l);
        k->rows = 6;
        snprintf(path, sizeof path, "skins/notes/%s/skin.txt", k->dir);
        if (!(t = slurp(path, 0))) continue;
        q = t;
        while ((m = line(&q))) {
            if (!strncmp(m, "name ", 5)) snprintf(k->name, sizeof k->name, "%s", m + 5);
            if (!strncmp(m, "rows ", 5)) k->rows = atoi(m + 5);
        }
        free(t);
        if (k->rows > 0) n_nskins++;
    }
    free(b);
}

/* ---- launcher.cfg: "video N", "mod <dir>", "styleoff <dir>", "lanebright N", "beamlen N" (tenths),
 *      "noteskin <dir>" (none = EMPRESS's), "noteh N" (tenths) ---- */
static void debug_load(void)
{
    #ifdef PORTABLE_LAUNCHER
    debug_options opt=debug_read(dl_join(dl_boot[0]?dl_boot:SETTINGS_ROOT,"debug.cfg"));
#else
    debug_options opt=debug_read(game_path("debug.cfg"));
#endif
    debug_enabled=opt.enabled;input_mode=debug_enabled?opt.input_mode:0;
    launcher_debug=debug_enabled && opt.launcher_log;
    usb_trace=opt.usb_trace;
    save_profile_enabled=debug_enabled && opt.save_profile;
    prep_watch_enabled=opt.prep_watch;
    select_profile_mode=opt.select_profile;select_profile_seconds=opt.select_seconds;select_profile_osd=opt.select_osd;
#ifdef MSP_RAM_CONTROL
    if(select_profile_mode==2)select_profile_mode=1;
#endif
    if(select_profile_mode){input_mode=0;save_profile_enabled=0;}
    if(prep_watch_enabled){input_mode=0;save_profile_enabled=0;select_profile_mode=0;launcher_debug=0;}
    lpl_cal_enable(save_profile_enabled || select_profile_mode);
    input_available=debug_enabled;
    lpl_enable(launcher_debug);
#ifdef MMCE_BENCH
    mmce_boot_set_debug(launcher_debug);
#endif
}
static const char *cfg_error_status="Could not save launcher settings";
static int cfg_read_io(void *ctx,const char *path,void *buffer,unsigned cap)
{
    (void)ctx;FILE *f=fopen(path,"rb");
    if(!f){
#if !defined(HOST_TEST) || defined(CONFIG_MMCE_TEST) || defined(CONFIG_HOST_TEST)
        /* Native SDK transports, including the PCSX2 host client, need not
         * preserve a missing-file ENOENT through fopen. MMCE also conflates
         * absent-file, directory EOF and transport errors.
         * No errno/EOF guessing: open-create ONLY the undo file without
         * truncation or writes, close, then require a successful read.
         * Existing valid recovery bytes are never replaced here. */
        unsigned len=strlen(path);
        if(len<8 || strcmp(path+len-8,".pending")){
            cfg_error_status="Could not open launcher.cfg";return -1;
        }
        FILE *init=fopen(path,"ab");
        if(!init){cfg_error_status="Could not open/create settings journal";return -1;}
        if(fclose(init)){cfg_error_status="Could not close settings journal";return -1;}
        f=fopen(path,"rb");
        if(!f){cfg_error_status="Could not reopen settings journal";return -1;}
#else
        return errno==ENOENT?-2:-1;
#endif
    }
    /* Query first, like the native game adapter. MMCE EOF can be -1, and
     * fileXio can mask that failure as zero. Checked exact-length reads also
     * reject premature zero/short/error responses without probing beyond EOF. */
    int error=0;long length=-1;unsigned n=0;
    if(fseek(f,0,SEEK_END) || (length=ftell(f))<0){cfg_error_status="Could not size settings file";error=-1;}
    else if((unsigned long)length>cap){cfg_error_status="Settings file exceeds capacity";error=-3;}
    else if(fseek(f,0,SEEK_SET)){cfg_error_status="Could not rewind settings file";error=-1;}
    else while(n<(unsigned)length){
        unsigned got=fread((char *)buffer+n,1,(unsigned)length-n,f);
        if(!got || ferror(f)){cfg_error_status="Settings file read failed";error=-1;break;}
        n+=got;
    }
    if(fclose(f)){cfg_error_status="Settings file close failed";error=-1;}
    return error?error:(int)n;
}

static int cfg_write_io(void *ctx,const char *path,const void *buffer,unsigned n)
{
    (void)ctx;FILE *f=fopen(path,"wb");if(!f)return -1;
    unsigned done=0;while(done<n){unsigned k=fwrite((const char *)buffer+done,1,n-done,f);if(!k){fclose(f);return -1;}done+=k;}
    return fclose(f)?-1:0;
}
static const struct mm_cfg_io cfg_io={0,cfg_read_io,cfg_write_io};
static char *cfg_read_text(void)
{
    char *text=malloc(MM_CFG_MAX+1);unsigned char *scratch=malloc(MM_CFG_MAX+MM_PENDING_HEADER+1);
    if(!text || !scratch){free(text);free(scratch);return 0;}
    cfg_error_status="Could not read settings or undo journal";
    int n=mm_cfg_load(&cfg_io,dl_settings(),text,scratch);free(scratch);
    if(n<0){free(text);return 0;}return text;
}
static void skin_scalars_apply(skin_t *);
static skin_t *skin;
static int shared_settings_bind(void)
{
    char *meta=slurp(runtime_txt(),0),*p=meta,*l;
    unsigned seen=0,at=0,gas=0,fs=0,bytes=0,cs_seen=0,cs_at=0,cs_bytes=0,skin_at=0;int length=fsize(runtime_bin());
    while((l=line(&p))){
        if(!strncmp(l,"skin ",5))skin_at=strtoul(l+5,0,16);
        if(!strncmp(l,"settings ",9)){unsigned abi;char tail;if(seen++ || sscanf(l+9,"%u %x %u %c",&abi,&at,&bytes,&tail)!=3 || abi!=1){free(meta);return -1;}}
        if(!strncmp(l,"customize ",10)){unsigned abi;char tail;if(cs_seen++||sscanf(l+10,"%u %x %u %c",&abi,&cs_at,&cs_bytes,&tail)!=3||abi!=CS_VERSION){free(meta);return -1;}}
        if(!strncmp(l,"gsm ",4))gas=strtoul(l+4,0,16);
        if(!strncmp(l,"fast_slow ",10))fs=strtoul(l+10,0,16);
        if(!strncmp(l,"lift_words ",11))lift_words_at=strtoul(l+11,0,16);
        if(!strncmp(l,"option_box ",11))option_box_at=strtoul(l+11,0,16);
        if(!strncmp(l,"exhard_cell ",12))exhard_cell_at=strtoul(l+12,0,16);
        if(!strncmp(l,"option_lit ",11))option_lit_at=strtoul(l+11,0,16);
    }
    free(meta);
    if(!seen || length<(int)sizeof(struct mm_control) || length>(int)(RES_HI-RES_LO) || save_config_error || bytes!=sizeof(struct mm_control) || (at&3) || at<RES_LO || at>RES_LO+(u32)length-bytes || (gas&3) || gas<RES_LO || gas>RES_LO+(u32)length-4 || (fs&3) || fs<RES_LO || fs>RES_LO+(u32)length-4)return -1;
    struct mm_control *control=(struct mm_control *)(unsigned long)at;
    if(control->schema!=1)return -1;control->options=shared_options;remod_ctl=control;
    snprintf(control->path,sizeof control->path,"%s",dl_settings());
    if(cs_seen!=1||cs_bytes!=sizeof(struct cs_preferences)||(cs_at&3)||cs_at<RES_LO||cs_at>RES_LO+(u32)length-cs_bytes)return -1;
    shared_customize.value[0][0]=lane_b;shared_customize.value[0][1]=beam_len;shared_customize.value[0][2]=note_h;cs_players(&shared_customize);
    if(((struct cs_preferences *)(unsigned long)cs_at)->version!=CS_VERSION)return -1;
    *(struct cs_preferences *)(unsigned long)cs_at=shared_customize;
    if(bomb_index()>=0)for(int s=0;s<2;s++)((struct cs_preferences *)(unsigned long)cs_at)->art[s][1]=CUSTOM_BOMB_BASE+bomb_pack;
    if((skin_at&3)||skin_at<RES_LO||skin_at>RES_LO+(u32)length-sizeof(skin_t))return -1;
    skin=(skin_t *)(unsigned long)skin_at;skin_scalars_apply(skin);
    *(u32 *)(unsigned long)gas=mm_any_gas(&shared_options);*(u32 *)(unsigned long)fs=1;
    remod_gsm_at=gas;remod_fs_at=fs;return 0;
}
static void cfg_load(void)
{
    debug_load();
    mm_defaults(&shared_options);cs_defaults(&shared_customize);
    char *b=cfg_read_text(), *p=b, *l;
    if(!b){
        /* Display the original canonical preferences if journal initialization
         * failed, but retain the error latch: never save/launch with guessed
         * defaults or bypass unreadable recovery state. */
        save_config_error=1;
#ifdef PORTABLE_LAUNCHER
        b=0;
#else
        b=slurp("launcher.cfg",0);
#endif
        p=b;
    }
    if(b && mm_parse(&shared_options,b,strlen(b))){save_config_error=1;cfg_error_status="Invalid shared settings in launcher.cfg";}
    if(b&&cs_parse(&shared_customize,b,strlen(b))){save_config_error=1;cfg_error_status="Invalid play-scene settings in launcher.cfg";}
    cs_players(&shared_customize);
    mm_players(&shared_options);
    int i;
    while ((l = line(&p))) {
        if (!strncmp(l, "savebatch ", 10)) save_batch = atoi(l + 10) == 1;
        if (!strncmp(l, "autoboot ", 9)) autoboot = atoi(l + 9) == 1;
        if (!strncmp(l, "allsongs ", 9)) all_songs = atoi(l + 9) != 0;
        if (!strncmp(l, "remodgas ", 9)) remod_gas = atoi(l + 9) == 1;
        if (!strcmp(l, "eventsongs open")) event_open = 1;
        if (!strncmp(l, "foldervoice ", 12)) folder_voice = atoi(l + 12);
        if (!strncmp(l, "selectmusic ", 12)) snprintf(select_music, sizeof select_music, "%s", l + 12);
        if (!strncmp(l, "bombpack ", 9)) bomb_pack = atoi(l + 9);
        if (!strncmp(l, "coverpack ", 10)) cover_pack = atoi(l + 10);
        if (!strncmp(l, "beampack ", 9)) beam_pack = atoi(l + 9);
        if (!strncmp(l, "saveformat ", 11)) {int v=atoi(l+11);if(v==1 || v==2)save_format=v;else save_config_error=1;}
        if (!strncmp(l, "saveuuid ", 9) && save_uuid_parse(l+9))save_config_error=1;
        if(!strncmp(l,"profileprompt ",14)){
            int value;char tail;if(sscanf(l+14,"%d %c",&value,&tail)!=1 || value<0 || value>1)save_config_error=1;else profile_prompt=value;
        }
        if(!strncmp(l,"profileslot ",12)){
            int slot;char tail;if(sscanf(l+12,"%d %c",&slot,&tail)!=1 || slot<1 || slot>2)save_config_error=1;
            else {selected_profile.port=slot-1;selected_profile.managed=1;selected_profile.action=ML_OPEN;}
        }
        if(!strncmp(l,"profiledir ",11)){
            if(strlen(l+11)>=ML_DIRECTORY)save_config_error=1;
            else strcpy(selected_profile.directory,l+11);
        }
        if(!strncmp(l,"profilegameid ",14)){
            const char *id=l+14;unsigned len=strlen(id);
            if(!strcmp(id,"-"))selected_game_id[0]=0;
            else if(len!=10 || !ml_game_id(id))save_config_error=1;
            else strcpy(selected_game_id,id);
        }
        if (!strncmp(l, "video ", 6)) {int v=atoi(l+6);video=v>=0 && v<3?v:0;}
        if (!strncmp(l, "lanebright ", 11)) lane_b = atoi(l + 11);
        if (!strncmp(l, "beamlen ", 8)) beam_len = atoi(l + 8);
        if (!strncmp(l, "noteh ", 6)) note_h = atoi(l + 6);
        for (i = 1; i < FRAME_COUNT; i++)
            if (!strncmp(l, "frame ", 6) && !strcmp(l + 6, FRAME_DIR[i]) && (frame_available & (1 << i))) frame_pack = i;
        for (i = 1; i < MENU_COUNT; i++) if (!strncmp(l, "menus ", 6) && !strcmp(l + 6, menu_config(i)) && (menu_looks >> i & 1)) menu_choice = i;
        if (!strcmp(l, "liftclassic 1")) lift_classic = 1;
        if (!strcmp(l, "noteskin *")) skin_random |= RANDOM_NOTES;
        if (!strcmp(l, "judgeskin *")) skin_random |= RANDOM_JUDGE;
        if (!strcmp(l, "accuracy 1")) accurate = 1;
        for (i = 0; i < n_nskins; i++) if (!strncmp(l, "noteskin ", 9) && !strcmp(l + 9, nskins[i].dir)) note_skin = i + 1;
        for (i = 0; i < n_jskins; i++) if (!strncmp(l, "judgeskin ", 10) && !strcmp(l + 10, jskins[i].dir)) judge_skin = i + 1;
        for (i = 0; i < n_mods; i++) if (!strncmp(l, "mod ", 4) && !strcmp(l + 4, mods[i].dir)) mods[i].on = 1;
        for (i = 0; i < n_styles; i++)
            if (!strncmp(l, "styleoff ", 9) && !strcmp(l + 9, styles[i].dir)) styles[i].on = 0;
    }
    free(b);
    if(selected_profile.managed){memcpy(selected_profile.uuid,save_create_uuid,16);if(!ml_valid(&selected_profile))save_config_error=1;}
    if (beam_pack == (int)RANDOM_BEAMS) skin_random |= RANDOM_BEAM;
    cover_paired();
    if (lane_b < 0 || lane_b > SKIN_LANE_MAX) lane_b = 10;
    beam_len = beam_len >= 9 ? 10 : beam_len >= 6 ? 8 : 3;      /* the nearest of CUSTOMIZE's three (cs_beam_tenths) */
    if (note_h < SKIN_NOTE_MIN || note_h > SKIN_NOTE_MAX) note_h = 10;
    menu_chosen();
}

static int cfg_emit(char *out,unsigned *n,const char *fmt,...)
{
    va_list ap;va_start(ap,fmt);int count=vsnprintf(out+*n,MM_CFG_MAX-*n,fmt,ap);va_end(ap);
    if(count<0 || (unsigned)count>=MM_CFG_MAX-*n)return -1;*n+=count;return 0;
}
static int cfg_save(void)
{
    if(save_config_error || !ml_game_id(selected_game_id) || !ml_valid(&selected_profile))return -1;
    cfg_error_status="Not enough memory for settings save";
    char *old=cfg_read_text(),*out=malloc(MM_CFG_MAX+1),*fields=malloc(MM_CFG_MAX+1);
    unsigned char *scratch=malloc(MM_CFG_MAX+MM_PENDING_HEADER+1);unsigned n=0;int result=-1;
    if(!old || !out || !fields || !scratch)goto done;
#define EMIT(...) do{if(cfg_emit(fields,&n,__VA_ARGS__))goto done;}while(0)
#ifdef PORTABLE_LAUNCHER
    EMIT("gamepath %s\n",DEV);
#endif
    EMIT("video %d\n",video);
    if(save_batch)EMIT("savebatch 1\n");
    if(autoboot)EMIT("autoboot 1\n");
    if(!all_songs)EMIT("allsongs 0\n");
    if(!remod_gas)EMIT("remodgas 0\n");
    if(event_open)EMIT("eventsongs open\n");
    if(folder_voice)EMIT("foldervoice %d\n",folder_voice);
    if(music_index()>=0)EMIT("selectmusic %s\n",select_music);
    if(bomb_pack)EMIT("bombpack %d\n",bomb_pack);
    if(cover_pack)EMIT("coverpack %d\n",cover_pack);
    if(beam_pack)EMIT("beampack %d\n",beam_pack);
    if(save_format!=1)EMIT("saveformat %d\n",save_format);
    if(profile_prompt)EMIT("profileprompt 1\n");
    if(selected_profile.managed)EMIT("profileslot %u\nprofiledir %s\n",selected_profile.port+1,selected_profile.directory);
    EMIT("profilegameid %s\n",selected_game_id[0]?selected_game_id:"-");
    {unsigned any=0;for(unsigned j=0;j<16;j++)any|=save_create_uuid[j];if(any){EMIT("saveuuid ");for(unsigned j=0;j<16;j++)EMIT("%02x",save_create_uuid[j]);EMIT("\n");}}
    shared_customize.value[0][0]=lane_b;shared_customize.value[0][1]=beam_len;shared_customize.value[0][2]=note_h;cs_players(&shared_customize);
    {int size=cs_emit(&shared_customize,fields+n,MM_CFG_MAX-n-1);if(size<0)goto done;n+=size;}
    if(note_skin||skin_random&RANDOM_NOTES)EMIT("noteskin %s\n",skin_random&RANDOM_NOTES?"*":nskins[note_skin-1].dir);
    if(judge_skin||skin_random&RANDOM_JUDGE)EMIT("judgeskin %s\n",skin_random&RANDOM_JUDGE?"*":jskins[judge_skin-1].dir);
    if(frame_pack)EMIT("frame %s\n",FRAME_DIR[frame_pack]);
    if(menu_choice)EMIT("menus %s\n",menu_config(menu_choice));
    if(lift_classic)EMIT("liftclassic 1\n");
    if(accurate)EMIT("accuracy 1\n");
    for(int i=0;i<n_mods;i++)if(mods[i].on)EMIT("mod %s\n",mods[i].dir);
    for(int i=0;i<n_styles;i++)if(!styles[i].on)EMIT("styleoff %s\n",styles[i].dir);
    int count=mm_emit(&shared_options,fields+n,MM_CFG_MAX-n-1);if(count<0)goto done;n+=count;
    {
        const char *owned[29+MM_KEY_COUNT+CS_KEYS+MAXI+MAXSTYLE]={"video","savebatch","autoboot","saveformat","saveuuid","lanebright","beamlen","noteh","noteskin","judgeskin","frame","profileslot","profiledir","profilegameid","profileprompt","remodgas"};
        char dynamic[MAXI+MAXSTYLE][80];unsigned keys=16,d=0;
#ifdef PORTABLE_LAUNCHER
        owned[keys++]="gamepath";
#endif
        owned[keys++]="allsongs";owned[keys++]="foldervoice";owned[keys++]="selectmusic";owned[keys++]="bombpack";owned[keys++]="coverpack";owned[keys++]="beampack";owned[keys++]="customnotes1";owned[keys++]="customnotes2";
        owned[keys++]="menus";owned[keys++]="liftclassic";owned[keys++]="eventsongs";owned[keys++]="accuracy";
        for(unsigned k=0;k<MM_KEY_COUNT;k++)owned[keys++]=mm_keys[k];
        for(unsigned k=0;k<CS_KEYS;k++)owned[keys++]=cs_keys[k];
        for(int i=0;i<n_mods;i++){snprintf(dynamic[d],80,"mod %s",mods[i].dir);owned[keys++]=dynamic[d++];}
        for(int i=0;i<n_styles;i++){snprintf(dynamic[d],80,"styleoff %s",styles[i].dir);owned[keys++]=dynamic[d++];}
        int len=mm_merge(old,strlen(old),fields,n,owned,keys,out,MM_CFG_MAX-1);
        if(len>=0){
            result=mm_cfg_commit(&cfg_io,dl_settings(),out,len,scratch);
            if(result==-4)cfg_error_status="Could not write settings undo journal";
            else if(result==-5)cfg_error_status="Settings undo journal verification failed";
            else if(result==-6)cfg_error_status="Could not write launcher.cfg";
            else if(result==-7)cfg_error_status="launcher.cfg verification failed";
            else if(result==-8 || result==-9)cfg_error_status="Could not clear settings undo journal";
            else if(result)cfg_error_status="Could not read settings for replacement";
        }else cfg_error_status="Launcher settings exceed config capacity";
    }
#undef EMIT
 done:free(old);free(out);free(fields);free(scratch);return result;
}

#ifndef HOST_TEST
#ifdef USB_HID
#include "usb_input.h"
#include "navigation.h"
_Static_assert(MU_NATIVE_VERSION==2 && sizeof(mu_native_config)==20 && sizeof(mu_frame)==128,"USB runtime metadata ABI changed");
#ifndef MUI_BOOT_DIAG
#define MUI_BOOT_DIAG 0
#endif
#endif
/* ---- pad ---- */
static void pad_start(void)
{
    int r;
#ifdef HARDWARE_BENCH
    bench_boot_note("L-pad prepare " BENCH_LABEL " controller");
#endif
#if !defined(MMCE_BENCH) && !defined(PORTABLE_LAUNCHER)
    r=SifLoadModule("rom0:SIO2MAN", 0, 0);
#else
    /* SDK SIO2MAN is resident already; do not load an incompatible ROM copy. */
    r=0;
#endif
#ifdef HARDWARE_BENCH
    bench_boot_note("L-pad SIO2MAN returned %d; load PADMAN",r);
#endif
    r=SifLoadModule("rom0:PADMAN", 0, 0);
#ifdef HARDWARE_BENCH
    bench_boot_note("L-pad PADMAN returned %d; padInit",r);
#endif
    r=padInit(0);
#ifdef HARDWARE_BENCH
    bench_boot_note("L-pad padInit returned %d; open port0",r);
#endif
    r=padPortOpen(0, 0, pad_buf[0]);
    padPortOpen(1, 0, pad_buf[1]);
#ifdef HARDWARE_BENCH
    bench_boot_note("L-pad padPortOpen returned %d",r);
#endif
    (void)r;
}

static u32 pad_physical_port(unsigned port,unsigned navigation)
{
#ifdef USB_HID
    static unsigned kind[2]; /* 0 unknown,1 digital,2 DualShock; reset on unplug */
#endif
    struct padButtonStatus b;
    int st = padGetState(port, 0);
    if (st != PAD_STATE_STABLE && st != PAD_STATE_FINDCTP1){
#ifdef USB_HID
        kind[port]=0;
#endif
        return 0;
    }
    if (!padRead(port, 0, &b)) return 0;
    u32 raw=0xffff ^ b.btns;
#ifdef USB_HID
    if(navigation){
        if((b.mode>>4)==PAD_TYPE_DUALSHOCK)kind[port]=2;
        /* DualShock often boots in DIGITAL mode; its advertised mode table
         * still distinguishes it from a native digital KOC controller. */
        if(!kind[port]){
            int count=padInfoMode(port,0,PAD_MODETABLE,-1);
            for(int i=0;i<count && i<8;i++)
                if(padInfoMode(port,0,PAD_MODETABLE,i)==PAD_TYPE_DUALSHOCK)kind[port]=2;
            if(!kind[port] && st==PAD_STATE_STABLE)kind[port]=1;
        }
        return launcher_physical_navigation(raw,mui_navigation,kind[port]==2);
    }
#else
    (void)navigation;
#endif
    return raw;
}
static u32 pad_physical(void)
{
    return pad_physical_port(0,0)|pad_physical_port(1,0);
}
#endif

#ifndef HOST_TEST
static u32 pad_get(void)
{
    u32 b=pad_physical_port(0,1)|pad_physical_port(1,1);
#ifdef USB_HID
    b|=launcher_usb_navigation(mui_buttons());
#endif
    return b;
}
#endif

/* ---- build the patched game in memory ---- */
static u32 *W(u32 va) { return (u32 *)va; }

static int apply_word(u32 va, u32 orig, u32 nw, const char *who)
{
    if (va < 0x100000 || va >= RES_LO || (va & 3)) { logf_("%s: bad address %x\n", who, va); return -1; }
    if (*W(va) != orig) { logf_("%s: %x is %08x, expected %08x (conflict?)\n", who, va, *W(va), orig); return -1; }
    *W(va) = nw;
    return 0;
}

/* What PCSX2 lets pass and a console stops at: pictures of a container that is not loaded are read from address 0. They are left out,
 * as animations are (asset_anim_guard). */
static int console_words(void)
{
    static const u32 word[][3] = {
        { 0x134078, 0x0000382d, 0x03e00008 }, { 0x13407c, 0x8ce20214, 0 },
        { 0x135458, 0x0000382d, 0x03e00008 }, { 0x13545c, 0x8ce20218, 0x24020001 },     /* an animation's length: 1 */
        { 0x1354d8, 0x0000482d, 0x03e00008 }, { 0x1354dc, 0xad250220, 0 },
        { 0x135528, 0x0000482d, 0x03e00008 }, { 0x13552c, 0xad25021c, 0 },
        { 0x1356b0, 0x0000582d, 0x03e00008 }, { 0x1356b4, 0x27a20018, 0x27bd0020 },
        { 0x135758, 0x0000402d, 0x03e00008 }, { 0x13575c, 0x8d020214, 0 },
        { 0x1357a8, 0x0000482d, 0x03e00008 }, { 0x1357ac, 0x8d230214, 0xa4c00004 },     /* a picture's place: no width */
    };
    int errs = 0;
    for (u32 i = 0; i < sizeof word / sizeof *word; i++) errs += apply_word(word[i][0], word[i][1], word[i][2], "console");
    return errs;
}

/* Tables and paths share the reserved block. TAB_HI is the preferred path
 * start for small builds, not a fixed table-capacity limit. Build paths in
 * launcher-only memory, then publish them after the measured final tables. */
static u8 *tab_cur;
static char *str_cur, *str_end, *str_work, *str_start;
static u32 *path_remap;
static unsigned compact_extent_paths;
static u32 *str_offsets; /* Launcher-only exact path interning, never game RAM. */
typedef struct {u32 lui,addiu,path;} module_path_t;
static module_path_t *module_paths;
static u32 module_path_count,module_path_capacity;

static void *tab_alloc(u32 n)
{
    u8 *p = (u8 *)(((u32)tab_cur + 15) & ~15u);
    if ((u32)p > RES_HI || n > RES_HI-(u32)p) return 0;
    tab_cur = p + n;
    memset(p, 0, n);
    return p;
}

/* "host:<rel>" into the string area; returns its offset from RES_LO (0 if full) */
static u32 new_str(const char *rel)
{
    char *s = str_cur;
    u32 n = strlen(DEV) + strlen(rel) + 1;
    u32 slot=~0u;
    if(str_offsets && str_start==str_work && strncmp(rel,"logs/",5)){
        u32 hash=2166136261u;const u8 *p=(const u8 *)rel;
        while(*p)hash=(hash^*p++)*16777619u;
        for(u32 i=0;i<32;i++){
            u32 at=(hash+i)&32767u,off=str_offsets[at];
            if(!off){slot=at;break;}
            if(!strcmp(str_work+off-1+strlen(DEV),rel))return (u32)(str_work+off-1)-RES_LO;
        }
    }
    if (s + n > str_end) return 0;
    strcpy(s, DEV); strcat(s, rel);
    str_cur = s + n;
    if(slot!=~0u)str_offsets[slot]=(u32)(s-str_work)+1;
    return (u32)s - RES_LO;
}

/* Only the paired profiler runtime advertises prefix decoding. Other runtimes
 * keep their exact old strings. All shortening happens AFTER builder consumers
 * finish, with an explicit map for extents, native module paths and log prefix.
 * Module/log paths remain absolute. No game catalog IDs or file extents change. */
/* A compacted extent path spelled out exactly as the runtime does (vdisc.c vd_extent_path); 0 when it would not open */
static const char *path_expand(const char *p,const char *lo,char out[256])
{
 const char *chain[VD_PATH_HOPS];unsigned k=0,n,i;
 while((u8)*p==2||(u8)*p==3){
  u32 back=(u32)(p[1]&0x7f)|(u32)(p[2]&0x7f)<<7|(u32)(p[3]&0x7f)<<14;
  if(k==VD_PATH_HOPS||back>(u32)(p-lo))return 0;
  chain[k++]=p;p-=back;
 }
 if((u8)*p!=1)return k?0:p;
 n=snprintf(out,256,"%s%s",DEV,p+1);if(n>255)return 0;
 while(k--){
  const char *t=chain[k]+4;
  if((u8)chain[k][0]==3){i=(u8)*t&0x7f;if(i>=PATH_NAMES)return 0;t=path_names[i];}
  i=strlen(t);if(n+i>255)return 0;
  memcpy(out+n,t,i+1);n+=i;
 }
 return out;
}

static int publish_paths(ext_t *base,u32 base_count,ext_t *mods,u32 mod_count)
{
 u32 original=str_cur-str_work,source=(u32)str_work,bytes=original,i,k;
 for(k=0;k<2;k++){
  ext_t *e=k?mods:base;u32 n=k?mod_count:base_count;
  for(i=0;i<n;i++)if(e[i].path+RES_LO-source>=original)return -1;
 }
 for(i=0;i<module_path_count;i++)if(module_paths[i].path+RES_LO-source>=original)return -1;
 free(path_remap);path_remap=0;
 if(compact_extent_paths){
  /* each path as 1 <path after DEV>, or as 2 <distance back to its folder's string> <name> (3 <distance>
     <0x80 + path_names index> for a song's usual files); folder strings are made the same way from their parent
     (vdisc.c vd_extent_path): each folder is spelled once */
  enum{DIRS=16384};
  char *packed=malloc(original+16);u32 *dirs=calloc(DIRS,12);path_remap=calloc(original?original:1,sizeof *path_remap);
  if(!packed||!dirs||!path_remap){free(packed);free(dirs);return -1;}
  unsigned old=0,at=0,prefix=strlen(DEV);
  while(old<original){
   const char *p=str_work+old;unsigned n=strlen(p)+1,keep;
   if(n>original-old||n<prefix+1||strncmp(p,DEV,prefix)){free(packed);free(dirs);return -1;}
   keep=!strncmp(p+prefix,"logs/",5);
   for(i=0;i<module_path_count;i++)if(module_paths[i].path+RES_LO-source==old)keep=1;
   const char *rel=p+prefix,*slash=strrchr(rel,'/');
   unsigned dn=slash?(unsigned)(slash-rel)+1:0,d=~0u,dh=0,depth;
   /* the folder's string, and its parents' first: rel[0..cut) for each '/' from the top */
   for(depth=0;!keep&&depth<dn;){
    unsigned cut=depth,h=5381,j;
    while(cut<dn&&rel[cut]!='/')cut++;
    cut++;
    for(j=0;j<cut;j++)h=h*33+(u8)rel[j];
    for(j=h&(DIRS-1);dirs[j*3];j=(j+1)&(DIRS-1))
     if(dirs[j*3+1]>>21==cut&&!memcmp(str_work+(dirs[j*3+1]&0x1fffffu),rel,cut))break;
    if(dirs[j*3]){d=dirs[j*3]-1;dh=dirs[j*3+2];depth=cut;continue;}
    if(old>0x1fffffu||cut>=1u<<11||at+cut+5>original){d=~0u;break;}
    unsigned here=at;
    if(d!=~0u&&depth>3&&dh<VD_PATH_HOPS-1&&at-d<1u<<21){u32 back=at-d;packed[at++]=2;dh++;
     packed[at++]=0x80|(back&0x7f);packed[at++]=0x80|(back>>7&0x7f);packed[at++]=0x80|(back>>14&0x7f);
     memcpy(packed+at,rel+depth,cut-depth);at+=cut-depth;}
    else{packed[at++]=1;memcpy(packed+at,rel,cut);at+=cut;dh=0;}
    packed[at++]=0;dirs[j*3]=here+1;dirs[j*3+1]=cut<<21|(old+prefix);dirs[j*3+2]=dh;d=here;depth=cut;
   }
   if(!keep&&d!=~0u&&dh<VD_PATH_HOPS&&at-d<1u<<21&&at+4+n-prefix-dn<=original+16){
    u32 back=at-d,tok=~0u;
    for(i=0;i<PATH_NAMES;i++)if(!strcmp(rel+dn,path_names[i]))tok=i;
    path_remap[old]=at+1;packed[at++]=tok!=~0u?3:2;
    packed[at++]=0x80|(back&0x7f);packed[at++]=0x80|(back>>7&0x7f);packed[at++]=0x80|(back>>14&0x7f);
    if(tok!=~0u){packed[at++]=0x80|tok;packed[at++]=0;}
    else{memcpy(packed+at,rel+dn,n-prefix-dn);at+=n-prefix-dn;}
    old+=n;continue;
   }
   path_remap[old]=at+1;
   if(keep){memcpy(packed+at,p,n);at+=n;}
   else {packed[at++]=1;memcpy(packed+at,rel,n-prefix);at+=n-prefix;}
   old+=n;
  }
  free(dirs);
  if(at>original){free(packed);return -1;}
  {unsigned bad=0,count=0;char out[256];
   for(old=0;old<original;old+=strlen(str_work+old)+1){
    if(!path_remap[old])continue;count++;
    const char *got=path_expand(packed+path_remap[old]-1,packed,out);
    if(!got||strcmp(got,str_work+old)){if(bad++<8)logf_("extent path %s read back as %s\n",str_work+old,got?got:"(nothing)");}
   }
   if(bad){logf_("extent paths: %u of %u would not open\n",bad,count);free(packed);return -1;}
   logf_("extent paths: all %u read back\n",count);}
  memcpy(str_work,packed,at);bytes=at;free(packed);
  logf_("extent path prefix: %u -> %u bytes\n",original,bytes);
 }
 /* right above the tables, which stay as they are: the BGA texture reserve and the movie work area take the free
    space above the paths (the movie decoder's work used to start 319 bytes past the last path) */
 u32 start=((u32)tab_cur+127u)&~127u;if(start<TAB_HI)start=TAB_HI;
 if(start>RES_HI||bytes>RES_HI-start){logf_("reserved block full: tables %u, paths %u\n",(u32)tab_cur-RES_LO,bytes);return -1;}
 memcpy((void *)start,str_work,bytes);
 for(k=0;k<2;k++){
  ext_t *e=k?mods:base;u32 n=k?mod_count:base_count;
  for(i=0;i<n;i++){u32 off=e[i].path+RES_LO-source;
   if(path_remap){if(!path_remap[off])return -1;off=path_remap[off]-1;}e[i].path=start+off-RES_LO;}
 }
 for(i=0;i<module_path_count;i++){
  module_path_t *m=module_paths+i;u32 off=m->path+RES_LO-source;
  if(path_remap){if(!path_remap[off])return -1;off=path_remap[off]-1;}
  u32 address=start+off;*W(m->lui)=(*W(m->lui)&0xffff0000)|((address+0x8000)>>16);*W(m->addiu)=(*W(m->addiu)&0xffff0000)|(address&0xffff);
 }
 str_start=(char *)start;str_cur=str_start+bytes;str_end=(char *)RES_HI;
 logf_("reserved layout: tables end %x, paths %x..%x\n",(u32)tab_cur,start,(u32)str_cur);return 0;
}

/* extents collected on the launcher heap, sorted and copied into the block at the end */
static ext_t *xb, *xm;                            /* base (EMPRESS + songs + added files), mods (first match wins) */
static int nxb, nxm;
#define MAXEXT 32768                              /* launcher heap; the block keeps only those used */
#define MAXMEXT 512

static int add_ext(ext_t *arr, int *n, int max, u32 lba, u32 size, const char *rel, const char *who)
{
    u32 s;
    if (*n >= max) { logf_("%s: too many extents\n", who); return -1; }
    if (!(s = new_str(rel))) { logf_("%s: string area full\n", who); return -1; }
    arr[*n].lba = lba; arr[*n].size = size; arr[*n].path = s;
    (*n)++;
    return 0;
}

static int ext_line(char *l, ext_t *arr, int *n, int max, const char *who)
{
    char *q;
    u32 lba = strtoul(l + 2, &q, 10), sec = strtoul(q, &q, 10), size = strtoul(q, &q, 10);
    while (*q == ' ') q++;
    if (sec != SECTORS(size)) { logf_("%s: %s is not %u sectors long\n", who, q, sec); return -1; }        /* the tables have the size only */
    return add_ext(arr, n, max, lba, size, q, who);
}

static int cmp_ext(const void *a, const void *b)
{
    const ext_t *x = a, *y = b;
    return x->lba < y->lba ? -1 : x->lba > y->lba;
}

/* the file holding a disc sector (base extents incl. songs); 0 if none */
static const ext_t *ext_at(u32 lba)
{
    int i;
    for (i = 0; i < nxb; i++) if (lba >= xb[i].lba && lba < xb[i].lba + SECTORS(xb[i].size)) return &xb[i];
    return 0;
}

/* the file the game will read at lba (a whole container): mods first, then base */
static const ext_t *ext_mod_at(u32 lba)
{
    int i;
    for (i = 0; i < nxm; i++) if (xm[i].lba == lba) return &xm[i];
    for (i = 0; i < nxb; i++) if (xb[i].lba == lba) return &xb[i];
    return 0;
}

static int load_mod(const char *dir)
{
    char path[160], *b, *p, *l;
    int errs = 0, nw = 0, ne = 0;
    snprintf(path, sizeof path, "mods/%s/mod.txt", dir);
    if (!(b = slurp(path, 0))) { logf_("%s: no mod.txt\n", dir); return -1; }
    p = b;
    while ((l = line(&p))) {
        if (l[0] == 'W' && l[1] == ' ') {
            char *q;
            u32 va = strtoul(l + 2, &q, 16), o = strtoul(q, &q, 16), n = strtoul(q, &q, 16);
            if (apply_word(va, o, n, dir)) errs++; else nw++;
        } else if (l[0] == 'E' && l[1] == ' ') {
            if (ext_line(l, xm, &nxm, MAXMEXT, dir)) { errs++; break; }
            ne++;
        }
    }
    free(b);
    logf_("%s: %d words, %d extents%s\n", dir, nw, ne, errs ? " (ERRORS)" : "");
    return errs ? -1 : 0;
}

/* is mod <dir> enabled ("a+b" = all of them) */
static int mods_on(const char *list)
{
    char one[64];
    while (*list) {
        int n = strcspn(list, "+"), i, on = 0;
        snprintf(one, sizeof one, "%.*s", n, list);
        for (i = 0; i < n_mods; i++) if (mods[i].on && !strcmp(mods[i].dir, one)) on = 1;
        if (!on) return 0;
        list += n + (list[n] == '+');
    }
    return 1;
}

/* `C <mods> lba sectors size path`: extent used instead of the mods' own when all of <mods> are on too (combined
 * files, e.g. simple notes on black-lane note sheets). Added before every mod's E lines: first match wins. */
static int load_combos(const char *dir)
{
    char path[160], *b, *p, *l;
    int errs = 0;
    snprintf(path, sizeof path, "mods/%s/mod.txt", dir);
    if (!(b = slurp(path, 0))) return 0;
    p = b;
    while ((l = line(&p))) {
        char other[128], *q;
        if (l[0] != 'C' || l[1] != ' ') continue;
        q = l + 2;
        snprintf(other, sizeof other, "%.*s", (int)strcspn(q, " "), q);
        q += strlen(other);
        if (!mods_on(other)) continue;
        q[-1] = 'E';                                 /* "...<other>E lba ..." -> ext_line reads from q + 1 */
        if (ext_line(q - 1, xm, &nxm, MAXMEXT, dir)) errs++;
        else logf_("%s: combined with %s\n", dir, other);
    }
    free(b);
    return errs ? -1 : 0;
}

/* ---- Skin settings (menu + preview below; tools/offdisc/findings: patch route, not new assets) ----
 * Lane brightness: the runtime's skin.lane_tint = vertex colour of the lane sprites (draw_hook, songdb.S; 0x80 = 1.0,
 * the GS modulates up to ~2.0). Keybeam length: the keybeam drawer FUN_001fe040 passes zoomY = zoomX = 100
 * (`daddu t1, t0, zero` before both jal FUN_0012fae0) -> `addiu t1, zero, N`; the beams are drawn from their top
 * (y 0x41; the element pivot does not move the sprite), so the runtime's beam_hook moves them down by skin.beam_dy. */
#define BEAM_ZOOM_A 0x1fe26cu                     /* keys */
#define BEAM_ZOOM_B 0x1fe3d4u                     /* turntable */
#define DADDU_T1_T0 0x0100482du

static u32 lane_tint(void)
{
    u32 c = lane_b * 0x80 / 10;
    if (c > 0xff) c = 0xff;
    return c | c << 8 | c << 16;
}

static void skin_scalars_apply(skin_t *skin)
{
    skin->lane_tint = lane_tint();
    skin->note_zoom = note_h * 10;                                 /* the game's 6-row sprites */
    skin->note_zoom_skin = note_skin ? note_h * 60 / nskins[note_skin - 1].rows : 100;    /* same height on screen */
    skin->lift_classic = lift_classic;
    skin->beam_dy = 256 * (10 - beam_len) / 10;    /* beams grow from their top: keep the end on the judge line */
}

#define SPEED_ORANGE 0xffa800u                          /* of EMPRESS's hi-speed display */

static int skin_apply(u32 skin_at)
{
    int errs = 0;
    if (!skin_at) { logf_("runtime has no skin settings (old vdisc.bin?)\n"); return -1; }
    skin = (skin_t *)skin_at;
    skin_scalars_apply(skin);
    skin->frame_pack = 0;                         /* enabled only after the selected pack loads successfully */
    skin->speed_colour = SPEED_ORANGE;
    skin->remod = 0;                              /* remod_apply sets it just before the game starts */

    logf_("skin: lane brightness %d.%d, keybeam length %d.%d, notes %s height %d.%d\n", lane_b / 10, lane_b % 10,
          beam_len / 10, beam_len % 10, note_skin ? nskins[note_skin - 1].name : "EMPRESS", note_h / 10, note_h % 10);
    return errs ? -1 : 0;
}

/* note skin: its white / black / turntable / auto-turntable sprites appended to the note containers #109 (SP) and
 * #146 (wide) as the game will load them (after the mods: their extents and data1 entries, e.g. CN's relocation),
 * written to cache/, data1 entry repointed; the note handle tables (0x25f330 / 0x25f360: entries 0 white, 1 black,
 * 2 turntable, 3 auto) point at them, the runtime's note_hook scales them by their own height */
static u32 vfile(const char *rel, u32 *sec, u32 *size, const char *who);

static u8 *spr_file(const char *path, spr_t *s, int *len)
{
    u8 *b = (u8 *)slurp(path, len);
    if (!b || *len < 12 || memcmp(b, "SPR1", 4)) { free(b); return 0; }
    memset(s, 0, sizeof *s);
    s->w = b[4] | b[5] << 8; s->h = b[6] | b[7] << 8; s->clear = b[10]; s->px = b + 12;
    if ((b[8] | b[9] << 8) == 0xffff) {                             /* own palette after the pixels */
        if (*len < 12 + s->w * s->h + 0x400) { free(b); return 0; }
        s->pal = b + 12 + s->w * s->h;
    } else s->sheet = b[8] | b[9] << 8;
    if (*len < 12 + s->w * s->h) { free(b); return 0; }
    return b;
}

/* EMPRESS draws two lane widths (narrow 16:9 lanes, wide 4:3 ones), each from its own note container (#109 / #146):
 * note skins and charge notes have a set for each (note_skins.py, hold_sprites.py), chosen by the width of the
 * game's own white note there, measured once before any skin replaces it */

static u8 *note_cont_read(int side, const ext_t **e, int *len)
{
    u32 *ent = (u32 *)(DATA1_TAB + skin_note_cont[side] * 16);
    *e = ext_mod_at(DATA1_LBA + ent[1]);
    return *e ? (u8 *)slurp((char *)(RES_LO + (*e)->path) + strlen(DEV), len) : 0;
}

static int notes_wide(const u8 *data, int len, int sprite)
{
    int w = 0, h = 0;
    u32 *px = data ? cont_sprite_rgba(data, len, sprite, &w, &h) : 0;
    free(px);
    return w >= 22;
}

static int note_wide(int side)
{
    static int known[2] = { -1, -1 };
    if (known[side] < 0) {
        const ext_t *e;
        int len = 0;
        u8 *d = note_cont_read(side, &e, &len);
        known[side] = notes_wide(d, len, *W(skin_note_tab[side]) & 0xffff);
        free(d);
    }
    return known[side];
}

/* a charge-note sprite for a wide-lane container: holds/wide/<name> beside holds/<name>, when the set has it (asked
 * once a file: every song names the same shared set) */
static void hold_lanes(char *path, int size, u32 cont)
{
    static char seen[64][96];
    static signed char has[64];
    static int n_seen;
    char wide[160], *name = strrchr(path, '/');
    int i;
    if ((cont != 109 && cont != 146) || !note_wide(cont == 146) || !name) return;
    snprintf(wide, sizeof wide, "%.*s/wide%s", (int)(name - path), path, name);
    for (i = 0; i < n_seen && strcmp(seen[i], wide); i++) {}
    if (i == n_seen) {
        if (n_seen == 64 || strlen(wide) >= sizeof seen[0]) { if (fsize(wide) > 0) snprintf(path, size, "%s", wide); return; }
        snprintf(seen[n_seen], sizeof seen[0], "%s", wide);
        has[n_seen++] = fsize(wide) > 0;
    }
    if (has[i]) snprintf(path, size, "%s", wide);
}

/* Every installed skin is prepared in the build; skin_choose points the game at the chosen one at every boot, so
 * changing skins never rebuilds. The table (songdb.h) is in the reserved block, and the prepared build's header
 * points at it: CUSTOMIZE PLAY SCENE switches skins with it too. */
static struct skin_set *skin_set;

static int skin_set_alloc(void)
{
    u32 n = (n_nskins + 1) * sizeof(note_choice_t), j = (n_jskins + 1) * sizeof(judge_choice_t);
    if (skin_set) return 0;
    if (!(skin_set = tab_alloc(sizeof *skin_set + n + j))) { logf_("skins: no room for the skin table\n"); return -1; }
    memset(skin_set, 0, sizeof *skin_set + n + j);
    skin_set->n = (note_choice_t *)(skin_set + 1);
    skin_set->j = (judge_choice_t *)((u8 *)skin_set->n + n);
    skin_set->notes = n_nskins + 1; skin_set->judges = n_jskins + 1;
    return 0;
}

static int note_skin_prepare(int i)
{
    static const char *kind[4] = { "white", "black", "turn", "auto" };
    int side, k, len, outlen, errs = 0;
    note_choice_t *prep = &skin_set->n[i + 1];
    snprintf(prep->name, sizeof prep->name, "%s", nskins[i].name);
    snprintf(prep->dir, sizeof prep->dir, "%s", nskins[i].dir);
    prep->rows = nskins[i].rows;
    for (side = 0; side < 2; side++) {
        u32 sec, size, at;
        const ext_t *e;
        const char *lanes = note_wide(side) ? "wide" : "narrow";
        u8 *data = note_cont_read(side, &e, &len), *out, *buf[4] = { 0 };
        spr_t s[4];
        char path[160], rel[64], err[96];
        if (!e) { logf_("note skin: container #%d not found\n", skin_note_cont[side]); errs++; continue; }
        if (!data) { logf_("note skin: cannot read container #%d\n", skin_note_cont[side]); errs++; }
        int game[4] = { 0 }, wider = 0;
        for (k = 0; k < 4; k++) {
            int l, gh = 0;
            u32 *px = data ? cont_sprite_rgba(data, len, *W(skin_note_tab[side] + k * 4) & 0xffff, &game[k], &gh) : 0;
            free(px);
            snprintf(path, sizeof path, "skins/notes/%s/%s_%s.spr", nskins[i].dir, lanes, kind[k]);
            if (!(buf[k] = spr_file(path, &s[k], &l))) { logf_("note skin: bad %s\n", path); errs++; }
            else if (game[k] && s[k].w > game[k] + 1) wider = 1;
        }
        if (wider) {    /* a note wider than the game's (one more column, as the narrow set) crashed a song */
            logf_("note skin %s: wider than the game's notes in #%d; the game's kept there\n", nskins[i].name, skin_note_cont[side]);
            free(data);
            for (k = 0; k < 4; k++) free(buf[k]);
            continue;
        }
        out = data && buf[0] && buf[1] && buf[2] && buf[3] ? cont_add(data, len, skin_note_cont[side], s, 4, &outlen, err, sizeof err) : 0;
        if (data && !out && buf[3]) { logf_("note skin #%d: %s\n", skin_note_cont[side], err); errs++; }
        free(data);
        for (k = 0; k < 4; k++) free(buf[k]);
        if (!out) continue;
        snprintf(path, sizeof path, "d%04d_notes", skin_note_cont[side]);
        if (cache_publish(rel, sizeof rel, path, out, outlen, 0)) { free(out); errs++; continue; }
        free(out);
        if (!(at = vfile(rel, &sec, &size, rel))) { errs++; continue; }
        prep->file[side][0] = at - DATA1_LBA; prep->file[side][1] = sec;
        for (k = 0; k < 4; k++) prep->hand[side][k] = s[k].handle;
    }
    logf_("note skin %s: prepared\n", nskins[i].name);
    return errs ? -1 : 0;
}

static int note_skin_build(void)
{
    int errs = 0;
    if (skin_set_alloc()) return -1;
    for (int i = 0; i < n_nskins; i++) errs += note_skin_prepare(i) != 0;
    return errs ? -1 : 0;
}

/* Judgement text and combo digits: data1 container 183 (0xb7) sprites 0-46, picked through the handle table at
 * 0x281b90 (8 bytes an entry: 10 by judgement code, then 4 colours x 10 digits). A skin is skins/judge/<dir>/NN.spr
 * for those 47 sprites at the same sizes (judge_skins.py); they are added to the container, one call per shared
 * palette, and every table entry naming sprite i is pointed at the skin's sprite i. The originals stay. */
/* ---- ReMOD: RetroGamerMatsu's PS2_IIDX_ReMOD_Patcher (github.com/RetroGamerMatsu/PS2_IIDX_ReMOD_Patcher), its
 * PCSX2 pnach for EMPRESS supplied by the user as MEGAMIX/remod/SLPM-55221_44111A43.pnach (not shipped).
 * Applied last, after every MEGAMIX patch. Its code goes to 0xd0000-0x100000 (free: the game starts at 0x100000).
 * A word it changes in the game that MEGAMIX left alone is written as given. Where MEGAMIX already hooked the same
 * site, both are chained: the site jumps to ReMOD's routine and ReMOD's own jump to the original target is pointed
 * at MEGAMIX's hook instead (a jump shared by several such sites gets a small dispatcher choosing by return
 * address). A ReMOD data word on a MEGAMIX-changed word is skipped (MEGAMIX keeps it). The sprite tint word both
 * use (FUN_00139200's colour loads) becomes ReMOD's 0xff000 for all three blend modes, MEGAMIX's lane tint written
 * into it around its lane draws. Sections that MEGAMIX also has turn MEGAMIX's off (skin->remod, runtime). */
#define RM_LO 0xd0000u
#define RM_HI 0x100000u
#define RM_TINT_VAR 0xff000u
#define RM_TIMING_PANEL 0x17eb18u                       /* the result screen: jal 0x1d95b0, its TIMING STATUS */
/* it keeps its options in four bytes of the player's of which the game clears one in a new save: sb -> sw */
#define RM_NEW_SAVE 0x1d8258u
#define RM_HARD_CELL 0x1fd9bcu                          /* a cell of a hard gauge */
static int remod_have = -1;                            /* file present (-1 unknown): ReMOD is applied whenever it is */
static const char remod_file[] = "remod/SLPM-55221_44111A43.pnach";
static const struct { const char *name; u32 flag; } remod_sections[] = {
    { "LIFT", RM_LIFT }, { "DETAIL OPTION", RM_DETAIL }, { "R-RANDOM", RM_RRAN },
    { "EX-HARD gauge", RM_EXHARD }, { "ASSIST EASY", RM_ASSIST }, { "DJ LEVEL VIEW", RM_DJLEVEL },
};
typedef struct { u32 at, val, was, sec; } rm_word;
typedef struct { u32 chain, target, site, jal, delay; } rm_link;
static int rm_jump(u32 w) { return (w >> 26) == 2 || (w >> 26) == 3; }
static u32 rm_target(u32 w) { return (w & 0x3ffffff) << 2; }
static u32 rm_make(u32 op_word, u32 to) { return (op_word & 0xfc000000u) | ((to >> 2) & 0x3ffffff); }
static u32 rm_hex(const char **q)
{
    u32 v = 0; const char *s = *q;
    for (;; s++) {
        char c = *s; u32 d;
        if (c >= '0' && c <= '9') d = c - '0'; else if (c >= 'a' && c <= 'f') d = c - 'a' + 10;
        else if (c >= 'A' && c <= 'F') d = c - 'A' + 10; else break;
        v = v << 4 | d;
    }
    *q = s; return v;
}
static int rm_find(const rm_word *w, int n, u32 at, u32 *val)
{
    int lo = 0, hi = n - 1;
    while (lo <= hi) { int m = (lo + hi) / 2; if (w[m].at == at) { *val = w[m].val; return 1; } if (w[m].at < at) lo = m + 1; else hi = m - 1; }
    return 0;
}
static void rm_sort(rm_word *w, int n)               /* shell sort by address */
{
    int gap, i, j;
    for (gap = n / 2; gap > 0; gap /= 2)
        for (i = gap; i < n; i++) { rm_word t = w[i]; for (j = i; j >= gap && w[j - gap].at > t.at; j -= gap) w[j] = w[j - gap]; w[j] = t; }
}
/* DETAIL OPTION's finer steps of the note timing: the game's check of a save and its page. In ACCURACY MODE too, as the save has them */
static int rm_timing_step(u32 at) { return at == 0x16a8cc || at == 0x16a8d8 || (at >= 0x1bf208 && at < 0x1bf490) || (at >= 0x26a168 && at < 0x26a178); }
/* ReMOD's LIFT and floating hi-speed: our own (arcade_covers.c, lift.c, lift_words; how the speed is shown, fh_hud). The choices on the page
 * of detail options are ReMOD's */
static int rm_covers_play(u32 sec, u32 at)
{
    static const u32 detail[] = { 0x1e5aa4, 0x1e5aa8, 0x1e5bb0, 0x1e60c0, 0x1e6c48, 0x1f0770, 0x1f3d70, 0x1f3d74, 0x1f3d78, 0x1f3df0, 0x1f3df4, 0x1f3df8,
                                  0x1f3dfc, 0x1f3e20, 0x1f4598, 0x1f45a0, 0x1f45f4, 0x1f4ca8, 0x1f5940, 0x1f5c18, 0x1f6114, 0x1f6350, 0x1fc21c, 0x1fc4dc, 0x204fcc };
    if (sec == RM_LIFT || (sec == RM_DETAIL && (at == 0x1ffaf0 || (at >= 0x200174 && at <= 0x2018b4)))) return 1;
    for (u32 i = 0; sec == RM_DETAIL && i < sizeof detail / sizeof *detail; i++) if (at == detail[i]) return 1;
    return 0;
}
/* ReMOD's jump to `a` or `b` nearest after `from` (1 KB on), else just before it (256 bytes back: shared tails) */
static int rm_to(u32 at, u32 a, u32 b) { u32 w = *W(at); return rm_jump(w) && (rm_target(w) == a || (b && rm_target(w) == b)); }
static u32 rm_chain(u32 from, u32 a, u32 b)
{
    u32 at;
    for (at = from; at < from + 0x400 && at < RM_HI; at += 4) if (rm_to(at, a, b)) return at;
    for (at = from - 4; at >= from - 0x100 && at >= RM_LO; at -= 4) if (rm_to(at, a, b)) return at;
    return 0;
}
static u8 rm_used[(RM_HI - RM_LO) / 32];
static u32 rm_space(int words)                         /* free (unwritten, zero) words in ReMOD's area */
{
    u32 at, run = 0;
    for (at = RM_HI - 4; at >= RM_LO; at -= 4) {
        u32 i = (at - RM_LO) / 4;
        if (!(rm_used[i >> 3] & (1 << (i & 7))) && !*W(at)) { if (++run >= (u32)words + 2) return at + 4; }
        else run = 0;
    }
    return 0;
}
#define EX_HARD_BAR 0x2d                        /* resort_select.py, EX_HARD */
#define RM_EXH_PIECES 0xfc1b8                   /* ReMOD's routine for that folder's bar asks here for its number */
/* ReMOD's EX-HARD CLEAR folder code, fitted to MEGAMIX's folder menu: folder 59 (MEGAMIX's CUSTOM) -> 58; the
 * menu's 88 entries with their lamp bytes at +0x7cc (build_vdisc.py, LAMP_RANGE) instead of 44 at +0x6e8; inserted
 * before HARD CLEAR (32) rather than before the first id >= 32, which in MEGAMIX's order is a style folder */
static u32 rm_exh_word(u32 w, u32 prev)
{
    u32 op = w >> 26, imm = w & 0xffff;
    if ((w & 0xffe0ffffu) == 0x2400003bu) return (w & 0xffff0000u) | RM_EXH_FOLDER;       /* li r,59 */
    if (op == 0x0e && imm == 0x3b) return (w & 0xffff0000u) | RM_EXH_FOLDER;              /* xori r,r,59 */
    if (w == 0x2d8c0020u) return 0x398c0020u;                                             /* sltiu t4,t4,32 -> xori */
    if (op == 0x0b && imm == 44 && (prev >> 26) == 0x23 && (prev & 0xffff) == 0x6b8) return (w & 0xffff0000u) | 88;
    if ((op == 0x24 || op == 0x28) && (imm == 0x6e7 || imm == 0x6e8)) return w + (0x7cc - 0x6e8);   /* lbu / sb */
    return w;
}
/* a wheel row's song test, slti r,s1,99 or 100: RANDOM and the folders are 124.. in MEGAMIX, added songs lie below */
static u32 rm_song_word(u32 w)
{
    u32 imm = w & 0xffff;
    return (w & 0xffe00000u) == 0x2a200000u && (imm == 99 || imm == 100) ? (w & 0xffff0000u) | 124 : w;
}
static int remod_present(void)
{
    if (remod_have < 0) remod_have = fsize(remod_file) > 0;
    return remod_have;
}

/* folders()' table (bar, label, caption, voice) from the code that reads it, so on a boot from the cache too; 0 = the
 * game's own, too short for our ids */
static u32 *fold_table(int k)
{
    static const u32 site[4][2] = { { 0x1dd17c, 0x1dd180 }, { 0x1dd110, 0x1dd120 }, { 0x190ca4, 0x190ca8 }, { 0x18cfc0, 0x18cfc4 } };
    u32 at = (*W(site[k][0]) << 16) + (int)(short)*W(site[k][1]);
    return at >= RES_LO ? (u32 *)W(at) : 0;
}

#include "remod_heading.h"

/* With SIRIUS's look, ReMOD v0.5.3's option panel and lettering: pink as white and black, orange as yellow, what is chosen
 * as in the game's own option windows */
static void remod_yellow(void)
{
    static const u32 palettes[] = { 0xe0000, 0xf5c00, 0xe4000 };                    /* the last: lettering for the game's screens */
    static const u32 words[][3] = {                     /* address, ReMOD's, ours: the light's pulse, the frame around the chosen column */
        { 0xe1564, 0x24480032, 0x24080064 },
        { 0xe1674, 0x35083e0d, 0x35088010 }, { 0xe1698, 0x3508acac, 0x3508f0a0 }, { 0xe16bc, 0x35086215, 0x3508e040 },
    };
    if (option_box_at && *W(0x20f088) == rm_make(0x0c000000u, 0xe19e8) && remod_heading()) *W(0x20f088) = rm_make(0x0c000000u, option_box_at);
    for (int p = 0; p < 3; p++) {
        u8 *c = (u8 *)W(palettes[p]);
        for (int i = 0; i < 256; i++, c += 4) {
            int r = c[0], g = c[1], b = c[2];
            if (r == 213 && g == 113 && !b) { c[0] = 16; c[1] = 10; }                          /* lettering on orange */
            else if (p == 2) { if (r == 255 && b < 100) c[1] = 120 + g * 5 / 8 > 245 ? 245 : 120 + g * 5 / 8; }     /* sirius_screens.py, lettered */
            else if (r == 255 && b < 20) { c[1] = 235; c[2] = 110; }                          /* the light over an option */
            else if (r > g + 12 && b > g + 6) c[0] = c[1] = c[2] = r > 200 ? 255 : g * 2 / 5;     /* EMPRESS's pink */
        }
    }
    for (u32 i = 0; i < sizeof words / sizeof *words; i++) if (*W(words[i][0]) == words[i][1]) *W(words[i][0]) = words[i][2];
    if (option_lit_at && *W(0xe1574) == rm_make(0x0c000000u, 0xe0400)) *W(0xe1574) = rm_make(0x0c000000u, option_lit_at);
    if (rm_to(0xff294, 0x131270, 0) && rm_jump(*W(0xff28c))) *W(0xff294) = *W(0xff28c);      /* the second way out of the same routine */
}

static const char *frame_letters(void);
static int play_letters(void);

/* ReMOD's gauge on the stage result where it crosses its border, 80 or 60 %: as RESULT_GRAPHS, the green first and the red over it */
static void remod_border(void)
{
    static const u32 word[][3] = {
        { 0xee5fc, 0x2401003f, 0x2401003d }, { 0xee600, 0x24010061, 0x2401005f }, { 0xee660, 0x0280282d, 0x26670003 }, { 0xee670, 0x8c27ef30, 0x8c25ef30 },
        { 0xee680, 0x34486000, 0x3408ff00 }, { 0xee68c, 0x26670003, 0x0280282d }, { 0xee694, 0x8c25ef30, 0x8c27ef30 }, { 0xee698, 0x3408ff00, 0x24e70003 },
        { 0xee69c, 0x0c04bfc0, 0x3c0800ff }, { 0xee6a4, 0x0805fc4e, 0x0c04bfc0 }, { 0xee6ac, 0x26670002, 0x0805fc4e }, { 0xee6b0, 0x2624ffff, 0 },
    };
    const u32 n = sizeof word / sizeof *word;
    for (u32 i = 0; i < n; i++)
        if (*W(word[i][0]) != word[i][1]) { logf_("result: another ReMOD at %x, left as it is\n", word[i][0]); return; }
    for (u32 i = 0; i < n; i++) *W(word[i][0]) = word[i][2];
}

static int customize_rows(int less);
/* ACCURACY MODE, beside the sections of ReMOD that are not there then: what neither EMPRESS nor the arcade has goes from the game's memory */
static void accurate_apply(void)
{
    struct event *e = sdb->event;
    u32 *result = (u32 *)(DATA1_TAB + 2 * 16);
    *W(0x19d22c) = 0x24020001;                          /* a record with R-RANDOM: RANDOM, where the game has nothing for it */
    if (home->accurate & AC_LANE) { *W(0x1c4594) = 0x28420005; *W(0x1c4aa8) = 0x24030004; }         /* OPTIONS, EXTRA SETTINGS: five rows (lane_option.c) */
    if (!e) return;
    if (e->length_art) customize_rows(1);
    if (e->accurate[0][1]) memcpy(result + 1, e->accurate[0], sizeof e->accurate[0]);
    if (e->accurate[1][1]) memcpy(e->party.result, e->accurate[1], sizeof e->accurate[1]);
}

/* The words of the game for LIFT's choice (songdb.S) */
static int lift_words(void)
{
    const u32 *w = (const u32 *)lift_words_at;
    if (!w) return 0;
    for (; *w; w += 3) if (*W(w[0]) != w[1]) { logf_("LIFT: %x has %08x; not changed\n", w[0], *W(w[0])); return 1; }
    for (w = (const u32 *)lift_words_at; *w; w += 3) *W(w[0]) = w[2] ? rm_make(w[2] & 1 ? 0x0c000000u : 0x08000000u, w[2] & ~1u) : 0;
    return 0;
}

static int remod_apply(void)
{
    int len = 0, n = 0, no = 0, cap, i, conflicts = 0, chained = 0, kept = 0, nl = 0;
    u32 flags = 0, sec = 0;
    const u32 without = (home ? RM_DJLEVEL : 0) | (home && accurate ? home->accurate : 0);      /* home: its rank badges stand where that has the arcade's panel */
    char *text = slurp(remod_file, &len);
    rm_word *pw, *ow;
    rm_link links[64];
    const char *q;
    if (!text) { logf_("ReMOD: %s not found; not applied\n", remod_file); return -1; }
    if (!strstr(text, "SLPM_552.21")) { logf_("ReMOD: %s is not for EMPRESS (SLPM_552.21); not applied\n", remod_file); free(text); return -1; }
    cap = 0; for (q = text; (q = strstr(q, "\npatch=")); q++) cap++;
    pw = malloc((cap + 1) * sizeof *pw); ow = malloc(2048 * sizeof *ow);
    if (!pw || !ow) { free(text); free(pw); free(ow); logf_("ReMOD: out of memory\n"); return -1; }
    for (q = text; *q; ) {                              /* [section], patch=1,EE,ADDR,word,VAL, //orig=ADDR,VAL */
        const char *e = q; while (*e && *e != '\n') e++;
        if (*q == '[') {
            sec = 0;
            for (i = 0; i < (int)(sizeof remod_sections / sizeof remod_sections[0]); i++) {
                int k = strlen(remod_sections[i].name);
                if (e - q > k && !strncmp(q + 1, remod_sections[i].name, k) && q[1 + k] == ']') sec = remod_sections[i].flag;
            }
        } else if (!strncmp(q, "patch=1,EE,", 11) && n < cap + 1) {
            const char *r = q + 11; u32 at = rm_hex(&r);
            if (!strncmp(r, ",word,", 6) && (!(sec & without) || rm_timing_step(at)) && !rm_covers_play(sec, at)) { r += 6; pw[n].at = at; pw[n].val = rm_hex(&r); pw[n].sec = sec; n++; flags |= sec & ~without; }
        } else if (!strncmp(q, "//orig=", 7) && no < 2048) {
            const char *r = q + 7; u32 at = rm_hex(&r);
            if (*r == ',') { r++; ow[no].at = at; ow[no].val = rm_hex(&r); no++; }
        }
        q = *e ? e + 1 : e;
    }
    free(text);
    rm_sort(ow, no);
    for (i = 0; i < n; i++) {                           /* checks first: nothing is written for a wrong file */
        u32 at = pw[i].at, o;
        if (at & 3 || at < RM_LO || at >= 0x2000000u) continue;
        if (at >= RM_HI && rm_find(ow, no, at, &o) && *W(at) != o) conflicts++;
    }
    if (conflicts > 40) { logf_("ReMOD: %d words differ from what it expects; another game version? not applied\n", conflicts); free(pw); free(ow); return -1; }
    for (i = 0; i < n; i++) pw[i].was = pw[i].at >= RM_HI && pw[i].at < 0x2000000u && !(pw[i].at & 3) ? *W(pw[i].at) : 0;
    memset((void *)RM_LO, 0, RM_HI - RM_LO);           /* its code keeps values between its words, and takes what is not 0 for set */
    memset(rm_used, 0, sizeof rm_used);
    for (i = 0; i < n; i++) if (pw[i].at >= RM_LO && pw[i].at < RM_HI && !(pw[i].at & 3)) {
        u32 k = (pw[i].at - RM_LO) / 4;
        *W(pw[i].at) = pw[i].sec & (RM_DJLEVEL | RM_EXHARD) ? rm_song_word(pw[i].val) : pw[i].val;
        rm_used[k >> 3] |= 1 << (k & 7);
    }
    if (flags & RM_EXHARD) {                            /* the EX-HARD CLEAR folder in MEGAMIX's folder menu */
        int moved = 0;
        for (i = 0; i < n; i++) if (pw[i].sec == RM_EXHARD && pw[i].at >= RM_LO && pw[i].at < RM_HI && !(pw[i].at & 3)) {
            u32 at = pw[i].at, w = *W(at), x = rm_exh_word(w, at > RM_LO ? *W(at - 4) : 0);
            if (x != w) { *W(at) = x; moved++; }
        }
        for (i = 0; i < 4; i++) {                       /* its bar, label, caption and voice: HARD CLEAR's (32) */
            u32 *t = fold_table(i);
            if (t) t[RM_EXH_FOLDER] = !i ? (look_later() ? EX_HARD_BAR : 0x2a) : i == 3 && exhard_voice ? (u32)exhard_voice : i == 3 && voice_fixed() ? VOICE_SILENT : t[32];
        }
        if (look_later() && *W(RM_EXH_PIECES) == (0x24010000u | RM_EXH_FOLDER)) *W(RM_EXH_PIECES) = 0x2401ffffu;     /* not out of pieces of EMPRESS's bars */
        logf_("ReMOD: EX-HARD CLEAR folder as id %d (%d words changed)\n", RM_EXH_FOLDER, moved);
    }
    for (i = 0; i < n; i++) {
        u32 at = pw[i].at, val = pw[i].val, cur, o, x, x2 = 0, c;
        if (at < RM_HI || at >= 0x2000000u || (at & 3)) continue;
        if (at == RM_TIMING_PANEL && look_any()) continue;     /* its numbers are on plates of the look (fast_slow.c) */
        if (pw[i].sec == RM_EXHARD && (at == 0x19190c || at == 0x192eb8 ||
                                       at == 0x210d70 || at == 0x2113b0 || at == 0x2113c0))
            continue;                                   /* the runtime answers for its folder (songdb.c vf_of) */
        cur = pw[i].was;                                /* MEGAMIX's word: ReMOD sections repeat shared words */
        if (!rm_find(ow, no, at, &o) || cur == o) { *W(at) = val; continue; }
        if (!rm_jump(val) || !rm_jump(cur)) { kept++; logf_("ReMOD: %x kept MEGAMIX's %08x (ReMOD %08x)\n", at, cur, val); continue; }
        if (rm_jump(o)) {
            u32 t;
            x = rm_target(o);
            if (rm_find(ow, no, x, &t) && rm_jump(t)) x2 = rm_target(t);          /* the original is a thunk */
            else if (rm_jump(*W(x)) && (*W(x) >> 26) == 2) x2 = rm_target(*W(x));
            c = rm_chain(rm_target(val), x, x2);
        } else c = rm_chain(rm_target(val), at + 4, 0);                           /* resumes after the site */
        if (!c || nl >= 64) { kept++; logf_("ReMOD: %x kept MEGAMIX's hook (no chain point)\n", at); continue; }
        links[nl].chain = c; links[nl].target = rm_target(cur); links[nl].site = at;
        links[nl].jal = rm_jump(o) && (o >> 26) == 3; links[nl].delay = !rm_jump(o); nl++;
        *W(at) = val; chained++;
    }
    for (i = 0; i < nl; i++) {                          /* one chain point: one target, or a dispatcher */
        int j, same = 1, users = 0;
        if (!links[i].chain) continue;
        for (j = i; j < nl; j++) if (links[j].chain == links[i].chain) { users++; if (links[j].target != links[i].target) same = 0; }
        u32 c = links[i].chain, w = *W(c);
        if (same) {
            *W(c) = rm_make(w, links[i].target);
            if (links[i].delay) *W(c + 4) = *W(links[i].site + 4);
        } else if ((w >> 26) != 2) {
            logf_("ReMOD: chain at %x is a call; first target kept\n", c);
            *W(c) = rm_make(w, links[i].target);
        } else {
            u32 d = rm_space(users * 6 + 2), at, fallback = rm_target(w);
            if (!d) { logf_("ReMOD: no room for a dispatcher at %x\n", c); *W(c) = rm_make(w, links[i].target); }
            else {
                at = d;
                for (j = i; j < nl; j++) if (links[j].chain == c) {
                    if (!links[j].jal) { fallback = links[j].target; continue; }
                    u32 ra = links[j].site + 8;
                    *W(at) = 0x3c010000u | (ra >> 16); *W(at + 4) = 0x34210000u | (ra & 0xffff);   /* lui at / ori at */
                    *W(at + 8) = 0x17e10003u; *W(at + 12) = 0;                                 /* bne ra,at,+3 */
                    *W(at + 16) = rm_make(0x08000000u, links[j].target); *W(at + 20) = 0;      /* j hook */
                    at += 24;
                }
                *W(at) = rm_make(0x08000000u, fallback); *W(at + 4) = 0;
                *W(c) = rm_make(w, d);
                logf_("ReMOD: dispatcher for %x at %x (%d sites)\n", c, d, users);
            }
        }
        for (j = i + 1; j < nl; j++) if (links[j].chain == c) links[j].chain = 0;
    }
    free(pw); free(ow);
    {   /* tint: MEGAMIX's three colour loads read ReMOD's word */
        static const u32 tint[3][2] = { { 0x1393b0, 0x1393b4 }, { 0x139430, 0x13943c }, { 0x139480, 0x13948c } };
        int ok = *W(RM_TINT_VAR) != 0;
        for (i = 0; i < 3; i++) ok &= (*W(tint[i][0]) >> 16) == 0x3c0d && (*W(tint[i][1]) >> 16) == 0x8dad;
        if (ok) {
            for (i = 0; i < 3; i++) {
                *W(tint[i][0]) = 0x3c0d0000u | (((RM_TINT_VAR + 0x8000) >> 16) & 0xffff);
                *W(tint[i][1]) = 0x8dad0000u | (RM_TINT_VAR & 0xffff);
            }
            flags |= RM_TINT;
        } else logf_("ReMOD: sprite tint not shared (MEGAMIX lane tint and ReMOD colours may not mix)\n");
    }
    if ((flags & RM_EXHARD) && look_is(GAME_LINCLE) && exhard_cell_at && *W(RM_HARD_CELL) >> 26 == 3) *W(RM_HARD_CELL) = rm_make(0x0c000000u, exhard_cell_at);     /* its own picture */
    if (*W(RM_NEW_SAVE) == 0xa0600034) *W(RM_NEW_SAVE) = 0xac600034;
    if (look_any()) remod_yellow();
    else if (option_box_at && *W(0x20f088) == rm_make(0x0c000000u, 0xe19e8)) *W(0x20f088) = rm_make(0x0c000000u, option_box_at);      /* EMPRESS's own, as narrow as the arcades' (sirius_boxes.py) */
    if (look_later()) remod_border();
    if (skin) { skin->remod = RM_ON | flags; skin->accurate = home && accurate ? home->accurate : 0; }
    if (home && accurate) accurate_apply();
    /* MEGAMIX's play options all off: with ReMOD the MOD MENU does not open on music select, so nothing could
     * turn them off there. The settings file keeps them (the runtime does not save while ReMOD is on). */
    if (remod_fs_at) *W(remod_fs_at) = !(flags & RM_DETAIL);       /* its FAST and SLOW */
    const u32 gas = remod_gas && !(home && accurate);
    if (remod_gsm_at) *W(remod_gsm_at) = gas;          /* the launcher's switch: ReMOD-aware (gauge_shift.c) */
    if (remod_ctl) {
        struct mm_options *o = &remod_ctl->options;
        o->gas = o->gas2 = gas;
        o->counters = o->counters2 = 0;
        o->timing = o->timing2 = MM_TIMING_UNSET;
        o->nativecmd = MM_NATIVE_UNSET;
        o->variant[0] = o->variant[1] = MM_VARIANT_UNSET;
        o->lane[0] = o->lane[1] = MM_LANE_UNSET;
        o->bpm_notice[0] = o->bpm_notice[1] = 0;
        o->quick_retry[0] = o->quick_retry[1] = 0;
    }
    logf_("ReMOD: %d words; %d MEGAMIX sites chained, %d kept MEGAMIX's; sections %x\n", n, chained, kept, flags);
    return 0;
}

/* All that goes into the game's memory just before it starts, for an ISO too (cache_builder.c) */
static int game_words(void) { return (remod_present() && remod_apply()) || lift_words(); }

static int same_colours(const spr_t *a, const spr_t *b)
{
    return a->pal && b->pal ? !memcmp(a->pal, b->pal, 0x400) : !a->pal && !b->pal && a->sheet == b->sheet;
}

static int judge_skin_prepare(int i)
{
    static spr_t s[SKIN_JUDGE_SPRITES], group[SKIN_JUDGE_SPRITES];
    u8 *buf[SKIN_JUDGE_SPRITES] = { 0 }, used[SKIN_JUDGE_SPRITES] = { 0 }, *data = 0, *out;
    int idx[SKIN_JUDGE_SPRITES], k, j, n, l, len = 0, errs = 0;
    u32 *ent = (u32 *)(DATA1_TAB + SKIN_JUDGE_CONT * 16), lba = DATA1_LBA + ent[1], sec, size, at;
    const ext_t *e;
    char path[160], rel[64], err[96];
    if (!(e = ext_mod_at(lba))) { logf_("judgement skin: container #%d not found\n", SKIN_JUDGE_CONT); return -1; }
    for (k = 0; k < SKIN_JUDGE_SPRITES; k++) {
        snprintf(path, sizeof path, "skins/judge/%s/%02d.spr", jskins[i].dir, k);
        if (!(buf[k] = spr_file(path, &s[k], &l))) { logf_("judgement skin: bad %s\n", path); errs++; }
    }
    if (!errs && !(data = (u8 *)slurp((char *)(RES_LO + e->path) + strlen(DEV), &len))) {
        logf_("judgement skin: cannot read container #%d\n", SKIN_JUDGE_CONT); errs++;
    }
    for (k = 0; !errs && k < SKIN_JUDGE_SPRITES; k++) {
        if (used[k]) continue;
        for (n = 0, j = k; j < SKIN_JUDGE_SPRITES; j++) {
            if (used[j] || !same_colours(&s[j], &s[k])) continue;
            group[n] = s[j]; idx[n++] = j; used[j] = 1;
        }
        if (!(out = cont_add(data, len, SKIN_JUDGE_CONT, group, n, &len, err, sizeof err))) {
            logf_("judgement skin #%d: %s\n", SKIN_JUDGE_CONT, err); errs++; break;
        }
        for (j = 0; j < n; j++) s[idx[j]].handle = group[j].handle;
        free(data); data = out;
    }
    if (!errs) {
        if (cache_publish(rel, sizeof rel, "d0183_judge", data, len, 0) || !(at = vfile(rel, &sec, &size, rel))) errs++;
        else {
            const jskin_t *j = &jskins[i];
            judge_choice_t *prep = &skin_set->j[i + 1];
            snprintf(prep->name, sizeof prep->name, "%s", j->name);
            snprintf(prep->dir, sizeof prep->dir, "%s", j->dir);
            prep->step = j->step[0] | j->step[1] << 8 | j->step[2] << 16 | (u32)j->step[3] << 24;
            memcpy(prep->place, j->placed ? j->place : (short *)SKIN_JUDGE_PLACE, sizeof prep->place);
            prep->file[0] = at - DATA1_LBA; prep->file[1] = sec;
            for (k = 0; k < SKIN_JUDGE_SPRITES; k++) prep->hand[k] = s[k].handle;
            logf_("judgement skin %s: prepared, %d KB\n", jskins[i].name, len >> 10);
        }
    }
    free(data);
    for (k = 0; k < SKIN_JUDGE_SPRITES; k++) free(buf[k]);
    return errs ? -1 : 0;
}

static int judge_skin_build(void)
{
    int errs = 0;
    if (skin_set_alloc()) return -1;
    for (int i = 0; i < n_jskins; i++) errs += judge_skin_prepare(i) != 0;
    return errs ? -1 : 0;
}

/* every boot, built or restored: the chosen note and judgement skins (the image keeps the game's own tables, which
 * choice 0 is read from) */
static int skin_choose(void)
{
    struct skin_set *t = skin->set = skin_set;
    skin->note_rows = 6; skin->skin_first[0] = skin->skin_first[1] = 0xffff;
    skin->combo_step = 0;                           /* the game's own 16 px digit spacing */
    if (!t) return 0;
    strcpy(t->n[0].name, "EMPRESS"); strcpy(t->j[0].name, "EMPRESS");
    t->n[0].rows = 6;
    for (int side = 0; side < 2; side++) {
        u32 *ent = W(DATA1_TAB + skin_note_cont[side] * 16);
        t->n[0].file[side][0] = ent[1]; t->n[0].file[side][1] = ent[2];
        memcpy(t->n[0].hand[side], W(skin_note_tab[side]), sizeof t->n[0].hand[side]);
    }
    t->j[0].file[0] = W(DATA1_TAB + SKIN_JUDGE_CONT * 16)[1]; t->j[0].file[1] = W(DATA1_TAB + SKIN_JUDGE_CONT * 16)[2];
    memcpy(t->j[0].place, W(SKIN_JUDGE_PLACE), sizeof t->j[0].place);
    for (int k = 0; k < SKIN_JUDGE_ENTRIES; k++) t->judge_tab[k] = *W(SKIN_JUDGE_TAB + k * 8);
    u32 note = (u32)note_skin < t->notes && skin_note_ready(t, note_skin) ? note_skin : 0;
    u32 judge = (u32)judge_skin < t->judges && skin_judge_ready(t, judge_skin) ? judge_skin : 0;
    skin_note_files(t, note); skin_note_sprites(skin, note);
    skin_judge_file(t, judge); skin_judge_sprites(skin, judge);
    logf_("skins: notes %s, judgement %s\n", t->n[note].name, t->j[judge].name);
    return 0;
}

/* a pack's files, and the frame containers they stand in for (0: put in place song by song, arcade_frame.c) */
static const struct { const char *file[7]; short cont[6]; } FRAME_FILES[] = {
    { { "frame" }, { 69 } }, { { "wide", "full" }, { 0 } }, 
    { { "frame", "wide", "wide_2p", "double", "double_left", "double_wide" }, { 67, 69, 70, 68, 71, 72 } } };
#define FRAME_KIND(pack) ((pack) == FRAME_ARCADE ? 1 : (pack) > FRAME_ARCADE ? 2 : 0)

static const char *frame_path(int pack, const char *file, int black)
{
    static char path[128];
    snprintf(path, sizeof path, "skins/frames/%s/%s%s.if", FRAME_DIR[pack], file, black ? "_black" : "");
    return path;
}

/* the SIRIUS arcade's letters that came with its frame (sirius_play.py): EFFECTOR OFF is one more sprite there, not in
 * the frame's picture, and the hi-speeds are black */
#define PLAY_CONT 183
#define PLAY_NO_EFFECT 129
#define PLAY_EFFECTS 0x281b70u                         /* the handles by effect, none first */
#define SPEED_TEAL 0x00fffeu                           /* resort_play.py */
static const char *frame_letters(void)
{
    const char *path = frame_pack > FRAME_ARCADE ? frame_path(frame_pack, "letters", 0) : 0;
    return path && fsize(path) > 0 ? path : 0;
}

/* GAME_* whose letters and digits the play screen has where its arcade has them: with a frame that brings them, or in its PS2 game. OMNIMIX's
 * other frames have the look's in the places of EMPRESS's (resort_play.py, on_empress) */
static int play_letters(void)
{
    if (!frame_letters()) return home_game;
    return frame_pack >= LINCLE_FRAME_PACK ? GAME_LINCLE : frame_pack >= RESORT_FRAME_PACK ? GAME_RESORT : GAME_SIRIUS;
}

static void read_frames(void)
{
    frame_available = 1;                            /* original frame is always available */
    for (int i = 1; i < FRAME_COUNT; i++) {
        const char *const *file = FRAME_FILES[FRAME_KIND(i)].file;
        if (i == FRAME_ARCADE) continue;            /* not ready yet */
        while (*file && fsize(frame_path(i, *file, 0)) > 0 && fsize(frame_path(i, *file, 1)) > 0) file++;
        if (!*file) frame_available |= 1 << i;
    }
}

/* the frame of an event's folder (songdb.h struct event), if it was converted */
static int event_frames(u32 file[EVENT_FRAME_FILES][2], int which)
{
    static const char *const dir[EVENT_FRAMES] = { "iidx_red", "happy_sky", "distorted", "gold", "dj_troopers", "sirius_black" };
    static const char *const resort[EVENT_FRAMES] = { "resort_anthem_red", "resort_anthem_blue", "resort_anthem_silver" };
    static const char *const lincle[EVENT_FRAMES] = { "lincle_silver", "lincle_purple" };
    const char *own = (home_game == GAME_LINCLE ? lincle : home_game == GAME_RESORT ? resort : dir)[which];
    int pack = 0, k;
    u32 sec, size, at;
    if (!own) return 0;
    while (pack < FRAME_COUNT && (!FRAME_DIR[pack] || strcmp(FRAME_DIR[pack], own))) pack++;
    if (pack == FRAME_COUNT || !(frame_available & (1 << pack))) return 0;
    for (k = 0; k < EVENT_FRAME_FILES; k++) {
        if (!(at = vfile(frame_path(pack, FRAME_FILES[2].file[k], mods_on("blacklane")), &sec, &size, "event frame"))) { file[0][1] = 0; return 0; }
        file[k][0] = at - DATA1_LBA; file[k][1] = sec;
    }
    return 1;
}

static int frame_build(void)
{
    int kind = FRAME_KIND(frame_pack), errs = 0;
    if (!frame_pack) return 0;
    if (frame_pack < 0 || frame_pack >= FRAME_COUNT || !(frame_available & (1 << frame_pack))) {
        logf_("frame: selected pack missing\n"); return -1;
    }
    for (int k = 0; FRAME_FILES[kind].file[k]; k++) {
        int cont = FRAME_FILES[kind].cont[k];
        u32 at, sec, size, *file = cont ? (u32 *)(DATA1_TAB + cont * 16) + 1 : skin->frame_file[k];
        if (!(at = vfile(frame_path(frame_pack, FRAME_FILES[kind].file[k], mods_on("blacklane")), &sec, &size, "frame"))) return -1;
        file[0] = at - DATA1_LBA;
        file[1] = sec;
    }
    /* these have EFFECTOR OFF in the picture: the game's words for an effect go over it solid, not at 60 to 100 % */
    if (frame_pack > FRAME_ARCADE && *W(0x1fd5fc) == 0x2463003c) *W(0x1fd5fc) = 0x24030064;
    skin->frame_pack = frame_pack;
    if (frame_letters()) {
        errs = apply_word(0x1fd588, 0x5200003d, 0, "frame") | apply_word(PLAY_EFFECTS, 0xffffffff, PLAY_CONT << 16 | PLAY_NO_EFFECT, "frame");
        skin->speed_colour = play_letters() >= GAME_RESORT ? SPEED_TEAL : 0;
    }
    logf_("frame: %s%s\n", FRAME_NAME[frame_pack], mods_on("blacklane") ? ", black lane" : "");
    return errs ? -1 : 0;
}

/* ---- added songs ---- */
static u32 *asset_mem; /* runtime count, per-row trim pointer, diagnostics */
static u32 vcur = VBASE;
static int n_fid, n_card, n_sq, cap_fid, cap_card, cap_sq;
static u32 (*fids)[2];                            /* {offset from BM2DX16C.DAT, size} per added file */
static u32 *cards;                                /* {offset from DATA1, sectors} per added data1 container */

/* queued sprite; set: 1 + the song slot that queued it (0 = not shareable, e.g. folder labels) */
typedef struct { int cont; u32 *dst; char path[160]; u8 *buf; spr_t s; int set, len, from; u32 hash; } sq_t;
static sq_t *sq;

/* room for one more entry in a growing launcher-heap array */
static int grow(void **arr, int *cap, int n, int size)
{
    void *p;
    if (n < *cap) return 0;
    if (!(p = realloc(*arr, (*cap ? *cap * 2 : 256) * size))) { logf_("out of memory\n"); return -1; }
    *arr = p;
    *cap = *cap ? *cap * 2 : 256;
    return 0;
}

/* a queued run identical to an earlier one is not kept: its destinations take that run's handles */
typedef struct { u32 *dst; int from; } sq_alias_t;
static sq_alias_t *sq_alias;
static int n_alias, cap_alias;
static u32 sq_hash(const u8 *p, int n);

/* sprites this song queued (from `first`): each run (one container, consecutive) byte for byte the same as a run
 * kept earlier is dropped at once, so 2,000 songs with one shared hold set queue (and buffer) it once */
static int sq_dedupe_song(int first)
{
    static int kept[4096][2], nk;                 /* (start, n) of kept runs */
    int i = first, out = first, j, r;
    while (i < n_sq) {
        int n = 1, same = -1;
        while (i + n < n_sq && sq[i + n].cont == sq[i].cont) n++;
        for (j = 0; j < n; j++) {
            sq_t *q = &sq[i + j];
            if (!q->buf && !(q->buf = spr_file(q->path, &q->s, &q->len))) { logf_("bad sprite %s\n", q->path); return -1; }
            q->hash = sq_hash(q->buf, q->len);
        }
        for (r = 0; r < nk && same < 0; r++) {
            int a = kept[r][0];
            if (kept[r][1] != n || sq[a].cont != sq[i].cont) continue;
            for (j = 0; j < n; j++) {
                const sq_t *x = &sq[a + j], *y = &sq[i + j];
                if (x->len != y->len || x->hash != y->hash || memcmp(x->buf, y->buf, x->len)) break;
            }
            if (j == n) same = a;
        }
        if (same >= 0) {
            for (j = 0; j < n; j++) {
                if (grow((void **)&sq_alias, &cap_alias, n_alias, sizeof(sq_alias_t))) return -1;
                sq_alias[n_alias].dst = sq[i + j].dst; sq_alias[n_alias++].from = same + j;
                free(sq[i + j].buf); sq[i + j].buf = 0;
            }
        } else {
            if (out != i) memmove(&sq[out], &sq[i], n * sizeof(sq_t));
            if (nk < 4096) { kept[nk][0] = out; kept[nk][1] = n; nk++; }
            out += n;
        }
        i += n;
    }
    n_sq = out;
    return 0;
}

static sq_t *sq_new(void)
{
    if (grow((void **)&sq, &cap_sq, n_sq, sizeof(sq_t))) return 0;
    memset(&sq[n_sq], 0, sizeof(sq_t));
    return &sq[n_sq++];
}

/* Launcher-only path interning for generated WHOLE-file extents. Reusing an
 * exact source path does not merge native resource IDs, charts or assets. Base
 * disc extents and precedence-sensitive mod extents never enter this index. */
static u16 *vfile_index;
/* a file at fresh virtual sectors; returns its first sector (0 on error) */
static u32 vfile(const char *rel, u32 *sec, u32 *size, const char *who)
{
    unsigned hash=2166136261u,slot=~0u;const unsigned char *p=(const unsigned char *)rel;
    while(*p)hash=(hash^*p++)*16777619u;
    if(!vfile_index)vfile_index=calloc(32768,sizeof *vfile_index);
    if(vfile_index)for(unsigned i=0;i<32;i++){
        unsigned k=(hash+i)&32767u,index=vfile_index[k];
        if(!index){slot=k;break;}
        ext_t *e=xb+index-1;
        if(!strcmp((char *)(RES_LO+e->path)+strlen(DEV),rel)){*size=e->size;*sec=SECTORS(e->size);return e->lba;}
    }
    long n = fsize(rel);
    u32 at = vcur;
    if (n < 0) { logf_("%s: missing %s\n", who, rel); return 0; }
    *size = n; *sec = SECTORS(n);
    if (add_ext(xb, &nxb, MAXEXT, at, *size, rel, who)) return 0;
    if(slot!=~0u)vfile_index[slot]=nxb;
    vcur += *sec + VGAP;
    return at;
}

static void put(u8 *rec, u32 field, int bytes, u32 v)
{
    if (bytes == 2) { rec[field] = v; rec[field + 1] = v >> 8; }
    else { rec[field] = v; rec[field + 1] = v >> 8; rec[field + 2] = v >> 16; rec[field + 3] = v >> 24; }
}

/* every added song's record while the launcher builds (its own memory): written to the records file at the end,
 * the block keeps summaries and a per-alias cache (songdb.h, records off the block) */
static u8 *all_recs;
#include "catalog.h"

/* data1 container placeholders in a record (0xfffe = the song's card, 0xff00 + k = its `D k` container):
 * +0x94 card, +0x64 u16[8] animation containers, +0x74 u32[8] clip handles (container in the high half),
 * +0x98 u32[5] overlay pairs (u16 anim, u16 container) */
static void d1_place(u8 *rec, u32 ph, u32 idx)
{
    static const u16 at[] = { 0x94, 0x64, 0x66, 0x68, 0x6a, 0x6c, 0x6e, 0x70, 0x72, 0x76, 0x7a, 0x7e, 0x82, 0x86, 0x8a,
                              0x8e, 0x92, 0x9a, 0x9e, 0xa2, 0xa6, 0xaa };
    int i;
    for (i = 0; i < (int)(sizeof at / sizeof at[0]); i++)
        if ((rec[at[i]] | rec[at[i] + 1] << 8) == ph) put(rec, at[i], 2, idx);
}

/* a data1 container from a file -> new data1 index (0 on error) */
static u32 d1_add(const char *path, const char *who)
{
    u32 sec, size, at;
    if (grow((void **)&cards, &cap_card, n_card, 8)) return 0;
    if (!(at = vfile(path, &sec, &size, who))) return 0;
    cards[n_card * 2] = at - DATA1_LBA; cards[n_card * 2 + 1] = sec;
    return DATA1_N + n_card++;
}

/* Offline compiler validates PNGs and emits bounded native frame banks. The
 * launcher registers extents, not textures: unselected packs consume no PLAY
 * heap and the game never decodes PNGs or reads images on a hit. */
static u32 custom_art_fid(u32 kind, u32 id)
{
    const struct custom_art_catalog *c = skin->custom_art;
    u32 at = 0;
    if (!c) return 0;
    for (u32 k = 0; k < kind; k++) at += c->count[k];
    for (u32 i = 0; i < c->count[kind]; i++) if (c->packs[at + i].id == id) return c->packs[at + i].fid;
    return 0;
}
static int custom_art_build(void)
{
    char *b=slurp("custom/catalog.txt",0),*p=b,*l;unsigned n=0,count[CUSTOM_ART_KINDS]={0},first=0;
    if(!b){skin->custom_art=0;return 0;}
    if(!(l=line(&p))||strcmp(l,"MMCA1")){free(b);return -1;}
    
    while((l=line(&p)))if(*l)n++;
    free(b);b=slurp("custom/catalog.txt",0);if(!b)return -1;
    if(n>5*CUSTOM_ART_MAX+2*CUSTOM_COVER_MAX+5*CHOICE_STEP){free(b);return -1;}
    struct custom_art_catalog *cat=tab_alloc(sizeof *cat+n*sizeof cat->packs[0]);
    if(!cat){free(b);return -1;}cat->version=CUSTOM_ART_VERSION;
    p=b;line(&p);n=0;unsigned last=0;
    while((l=line(&p))){
        unsigned kind,id,frames;int x,y,at=0;char path[96];
        if(!*l)continue;
        if(sscanf(l,"%u %u %u %d %d %95s %n",&kind,&id,&frames,&x,&y,path,&at)!=6||kind>=CUSTOM_ART_KINDS||kind<last||!id||id>(kind>1?CUSTOM_COVER_MAX:CUSTOM_ART_MAX)||!frames||frames>120||x<0||y<0||x>256||y>256||!at||strlen(l+at)>27||!* (l+at)||strncmp(path,"custom/compiled/",16)||strstr(path,"..")||strchr(path,':')){free(b);return -1;}
        if(kind!=last)first=n;
        for(unsigned j=first;j<n;j++)if(cat->packs[j].id==id){free(b);return -1;}
        struct custom_art_pack *q=cat->packs+n++;memset(q,0,sizeof *q);
        q->id=id;q->frames=frames;q->x=x;q->y=y;strcpy(q->name,l+at);
        if(!(q->fid=d1_add(path,"custom artwork"))){free(b);return -1;}
        count[kind]++;last=kind;
    }
    memcpy(cat->count,count,sizeof count);skin->custom_art=cat;free(b);return 0;
}

/* title sprites (wheel, big title, genre, artist containers 0x12a..): .spr files back to back in cache/sprites.bin,
 * offsets per song slot in sdb->spr_off; the runtime loads them into SPR_ROWS-row slots (songdb.c spr_get) */
#define SPR_CONT 0x12a
static const int SPR_ROWS[NSPR] = { 24, 48, 16, 24 }, SPR_N[NSPR] = { SPR_SLOTS, 1, 6, 6 };
#define SPR_OWN 1                       /* large titles: one slot, whose sheet has the palette of the title that is in it (songdb.c spr_ensure) */
#define WHEEL_PALETTE "songs/wheel.pal" /* of all wheel titles, where they are an arcade's own (release/older_titles.py) */
static FILE *bank;
static u32 bank_pos;
#include "wheel_bank.h"
static int spr_sheet[NSPR], spr_clear[NSPR], spr_seen[NSPR];

static int spr_bank_add(int c, int k, const char *path)
{
    int len;
    u8 *b = (u8 *)slurp(path, &len);
    if (!b || len < 12 || memcmp(b, "SPR1", 4)) { logf_("bad sprite %s\n", path); free(b); return -1; }
    { int w=b[4]|b[5]<<8,h=b[6]|b[7]<<8;
      if(w>SPR_W || h>48 || len!=12+w*h+(b[11]?0x400:0) || (b[11] && c!=SPR_OWN)) {
        logf_("invalid sprite dimensions/length: %s\n",path);free(b);return -1;
      }
    }
    if (!spr_seen[c]) { spr_seen[c] = 1; spr_sheet[c] = b[8] | b[9] << 8; spr_clear[c] = b[10]; }
    else if ((b[8] | b[9] << 8) != spr_sheet[c] || b[10] != spr_clear[c]) {
        logf_("%s: other palette than the first #%x sprite\n", path, SPR_CONT + c); free(b); return -1;
    }
    if (!bank || fwrite(b, 1, len, bank) != (size_t)len) { logf_("cannot write cache/sprites_build.tmp\n"); free(b); return -1; }
    sdb->spr_off[k * NSPR + c] = bank_pos;
    bank_pos += len;
    if(!c && wheel_file && wheel_add(k,b,(u32)len)){logf_("%s: wheel label does not fit (%d bytes)\n",path,len);free(b);return -1;}
    free(b);
    return 0;
}

/* the title containers get their blank sprite slots */
static int spr_containers(void)
{
    int c, errs = 0;
    for (c = 0; c < NSPR; c++) {
        u32 *ent = (u32 *)(DATA1_TAB + (SPR_CONT + c) * 16), lba = DATA1_LBA + ent[1], sec, size, at, first;
        const ext_t *e;
        u8 *data, *out, *pal = 0;
        int len, outlen;
        char err[96], rel[64], path[200];
        if (!spr_seen[c] && !c) continue;
        if (!spr_seen[c]) {spr_sheet[c]=c==1?2:0;spr_clear[c]=0;}
        if (!(e = ext_at(lba)) || e->lba != lba) { logf_("container #%d: no file at %d\n", SPR_CONT + c, lba); errs++; continue; }
        if (!(data = (u8 *)slurp((char *)(RES_LO + e->path) + strlen(DEV), &len))) {
            logf_("container #%d: cannot read\n", SPR_CONT + c); errs++; continue;
        }
        if (!c && fsize(WHEEL_PALETTE) == 0x400) pal = (u8 *)slurp(WHEEL_PALETTE, &outlen);
        out = cont_strips(data, len, SPR_CONT + c, spr_sheet[c], pal, spr_clear[c], SPR_W, SPR_ROWS[c], SPR_N[c],
                          sdb->n_new+(c!=0), &first, &outlen, err, sizeof err);
        free(data); free(pal);
        if (!out) { logf_("container #%d: %s\n", SPR_CONT + c, err); errs++; continue; }
        snprintf(path, sizeof path, "d%04d", SPR_CONT + c);
        if (cache_publish(rel, sizeof rel, path, out, outlen, 0)) { free(out); errs++; continue; }
        free(out);
        if (!(at = vfile(rel, &sec, &size, rel))) { errs++; continue; }
        ent[1] = at - DATA1_LBA; ent[2] = sec;
        sdb->spr[c].cont = SPR_CONT + c; sdb->spr[c].first = first; sdb->spr[c].n = SPR_N[c];
        sdb->spr[c].rows = SPR_ROWS[c];
        memset(sdb->spr[c].key, 0xff, sizeof sdb->spr[c].key);
        logf_("container #%d: %d sprite slots of %d rows, %d KB\n", SPR_CONT + c, SPR_N[c], SPR_ROWS[c], outlen >> 10);
    }
    return errs ? -1 : 0;
}

/* song.txt path: "/x" = relative to the offdisc root, else to the song folder */
static void song_path(char *out, int n, const char *base, const char *q)
{
    if (*q == '/') snprintf(out, n, "%s", q + 1);
    else snprintf(out, n, "%s%s", base, q);
}

/* song variants: `variant <style>/<song> <select|ccw|cw> [chance %]` in a song.txt = this song is another version
 * of that one (resolved to slots once every song is loaded) */
typedef struct { int k, how, pct; char main[112]; } varq_t;
static varq_t varq[MAXVAR];
static int n_varq;
static char (*slot_dir)[112];                     /* slot -> "<style>/<song>" */
static u8 native_files[FIRST];                    /* EMPRESS's songs with their files mapped: with their folder switched off too */
static char emp_dir[FIRST][112];                  /* EMPRESS id -> "<style>/<song>" */

/* previews/previews.txt (tools/release/previews.py): `<style>/<song> <bank> <first sector> <sectors>`, the song's
 * wheel preview in a bank of clips; each bank gets sectors once, each row its clip (sdb->preview) */
#define PV_HASH 8192
static u32 pv_hash(const char *s) { u32 h = 2166136261u; while (*s) h = (h ^ (u8)*s++) * 16777619u; return h; }
static const char *pv_key(u32 row) { return row < FIRST ? emp_dir[row] : slot_dir[row - FIRST]; }

/* rows by `<style>/<song>`, for files that name songs: 0 = no memory or too many */
static u16 *song_hash(void)
{
    u32 rows = FIRST + sdb->n_new;
    u16 *hash = rows > PV_HASH / 2 ? 0 : calloc(PV_HASH, 2);
    for (u32 row = 0; hash && row < rows; row++) {
        if (row < FIRST && !sdb->present[row]) continue;
        u32 h = pv_hash(pv_key(row));
        while (hash[h & (PV_HASH - 1)]) h++;
        hash[h & (PV_HASH - 1)] = row + 1;
    }
    return hash;
}
static u32 song_find(const u16 *hash, const char *key)
{
    u32 r;
    for (u32 h = pv_hash(key); (r = hash[h & (PV_HASH - 1)]); h++) if (!strcmp(pv_key(r - 1), key)) return r - 1;
    return ~0u;
}

/* catalog/start-bpm.txt (tools/release/start_bpm.py): `<style>/<song> <chart> <BPM>` */
static int read_start_bpms(void)
{
    char *b = slurp("catalog/start-bpm.txt", 0), *p = b, *l, key[112];
    u32 chart, bpm, row, lines = 0;
    u16 *hash;
    sdb->start_bpm_n = 0; sdb->start_bpm = 0;
    if (!b) return 0;
    for (l = b; *l; l++) lines += *l == '\n';
    if (!(hash = song_hash()) || !(sdb->start_bpm = tab_alloc(lines * 4 + 4))) {
        free(b); free(hash); logf_("start BPM: no room\n"); return -1;
    }
    while ((l = line(&p)) && sdb->start_bpm_n < lines) {
        if (sscanf(l, "%111s %u %u", key, &chart, &bpm) != 3 || chart > 9 || !bpm || bpm > 1023) continue;
        if ((row = song_find(hash, key)) != ~0u) sdb->start_bpm[sdb->start_bpm_n++] = START_BPM_KEY(row, chart) | bpm;
    }
    free(b); free(hash);
    logf_("start BPM: %u charts\n", sdb->start_bpm_n);
    return 0;
}

/* catalog/charge-notes.txt (tools/release/charge_notes.py): `<style>/<song> <2 bits a chart, hexadecimal>` */
static int read_charge_notes(void)
{
    char *b = slurp("catalog/charge-notes.txt", 0), *p = b, *l, key[112];
    u32 kinds, row, rows = FIRST + sdb->n_new, found = 0;
    u16 *hash;
    sdb->chart_notes = 0;
    if (!b) return 0;
    if (!(hash = song_hash()) || !(sdb->chart_notes = tab_alloc(rows * 4))) {
        free(b); free(hash); logf_("charge notes: no room\n"); return -1;
    }
    memset(sdb->chart_notes, 0, rows * 4);
    while ((l = line(&p)))
        if (sscanf(l, "%111s %x", key, &kinds) == 2 && (row = song_find(hash, key)) != ~0u) { sdb->chart_notes[row] = kinds; found++; }
    free(b); free(hash);
    logf_("charge notes: %u songs\n", found);
    return 0;
}

#include "badges.h"
#define CONTAINERS 463
static u8 menu_part[CONTAINERS];                /* the containers that the chosen arcade's look has */
#define LOGOS 311
#define MODE_SELECT 459
static u8 menu_part_ps2[CONTAINERS];            /* those that it has a second one of (part_ps2) */
static u8 menu_sound[LOOK_SOUNDS];              /* and sound files */
/* in OMNIMIX song select is its own; of SIRIUS's look, which was there before the arcades' PS2 games and has all else twice, it has the courses, the
 * credits, RECORDS without rivals and the score graph's panel at the arcade's frames */
static int part_ps2(int cont)
{
    if (look_later()) return menu_part_ps2[cont];
    if (cont == 189 || cont == 190) return menu_part_ps2[cont] && (home || (menu_look == MENU_SIRIUS && FRAME_SIRIUS(frame_pack)));     /* the score graph's panel at SIRIUS's frames */
    return menu_part_ps2[cont] && (home || (menu_look == MENU_SIRIUS && cont != 303 && (cont == 1 || cont == 305 || sdb->courses)));
}
/* whether the look, or its PS2 game, has the container */
static int menu_there(int cont) { return menu_part[cont] || part_ps2(cont); }
static int choices_at[6];                       /* note_choices.py: its first sprites in 109 and 146, 0 = no notes to choose; its first sprite and animation in 453; BEAM LENGTH's there, 0 = not made */
#define CUSTOMIZE 453
static const char *menu_file(int look, int cont)
{
    static char path[48];
    if (look == menu_look && choices_at[4] && (cont == CUSTOMIZE || cont == (int)skin_note_cont[0] || cont == (int)skin_note_cont[1])) {
        snprintf(path, sizeof path, "skins/menus/%s/notes/%d.if", LOOK_DIR[look], cont);
        if (fsize(path) > 0) return path;
    }
    snprintf(path, sizeof path, "skins/menus/%s/%d%s.if", LOOK_DIR[look], cont, look == menu_look && part_ps2(cont) ? "ps2" : "");
    return path;
}

/* source.txt: what they were made from, then the files (*_menus.py) */
static void menu_parts(void)
{
    char path[48], kind[4], *b, *p;
    int n, end;
    memset(menu_part, 0, sizeof menu_part);
    memset(menu_part_ps2, 0, sizeof menu_part_ps2);
    memset(menu_sound, 0, sizeof menu_sound);
    memset(choices_at, 0, sizeof choices_at);
    snprintf(path, sizeof path, "skins/menus/%s/notes/numbers.txt", LOOK_DIR[menu_look]);
    if (home && (b = slurp(path, 0))) {
        if (sscanf(b, "%d %d %d %d %d %d", choices_at, choices_at + 1, choices_at + 2, choices_at + 3, choices_at + 4, choices_at + 5) != 6) memset(choices_at, 0, sizeof choices_at);
        free(b);
    }
    snprintf(path, sizeof path, "skins/menus/%s/source.txt", LOOK_DIR[menu_look]);
    if (!(b = slurp(path, 0))) return;
    for (p = b; (p = strchr(p, ' ')); ) {
        end = 0;
        if (sscanf(++p, "%dps2.if%n", &n, &end) == 1 && end && n >= 0 && n < CONTAINERS) { menu_part_ps2[n] = 1; continue; }
        if (sscanf(p, "%d.%3[a-z]", &n, kind) != 2) continue;
        if (!strcmp(kind, "if") && n >= 0 && n < CONTAINERS) menu_part[n] = 1;
        for (int i = 0; !strcmp(kind, "snd") && i < LOOK_SOUNDS; i++) menu_sound[i] |= n == LOOK_FILES[i];
    }
    free(b);
}

#include "courses.h"
#include "logos.h"
#include "title_marks.h"

static const char *look_sound(int i)
{
    return menu_look && menu_sound[i] ? look_file("%d.snd", LOOK_FILES[i]) : 0;
}

static void read_menus(void)
{
    char path[48];
    for (int i = 1; i < LOOKS; i++) {
        snprintf(path, sizeof path, "skins/menus/%s/%dps2.if", LOOK_DIR[i], MODE_SELECT);
        if (fsize(menu_file(i, 303)) > 0 && (i == MENU_SIRIUS || fsize(path) > 0)) menu_looks |= 1 << i;      /* an older import of the others has song select alone */
        snprintf(path, sizeof path, "skins/menus/%s/%d.snd", LOOK_DIR[i], MUSIC_FILE);
        if (fsize(path) > 0) menu_music |= 1 << i;
    }
    for (int i = 0; i < HOME_COUNT; i++) {
        snprintf(path, sizeof path, "skins/menus/%s/303ps2.if", LOOK_DIR[HOMES[i].look]);
        if (fsize(path) > 0) menu_looks |= 1 << (LOOKS + i);
    }
}

#define EVENT_BAR 54                            /* sirius_menus.py: the row of an extra stage's own folder, in its 303 */

/* song select's score window as in the arcades: MISS COUNT for MAX COMBO, no PLAY COUNT; its bar's frame is in the
 * window's picture (sirius_menus.py) */
static const u32 SCORE_WINDOW[][3] = {
    { 0x22b6e8, 0x24120012, 0x24120009 }, { 0x22b700, 0x26f5014b, 0x26f50154 },     /* x, y */
    { 0x22b128, 0x0c087768, 0 }, { 0x22b198, 0x0c0876d0, 0 }, { 0x21c4b0, 0x0c04bf74, 0 },  /* MAX COMBO, PLAY COUNT, the frame */
    { 0x22b158, 0x0000402d, 0x24080002 },                                           /* MISS COUNT also without a play */
    { 0x2613c0, 10, 14 }, { 0x2613c4, 16, 13 },                                     /* in it: EX SCORE */
    { 0x2613d8, 10, 14 }, { 0x2613dc, 46, 27 },                                     /* MISS COUNT */
    { 0x2613e0, 277, 163 }, { 0x2613e4, 16, 13 },                                   /* DJ LEVEL */
    { 0x2613e8, 263, 139 }, { 0x2613ec, 46, 43 },                                   /* what is missing to the next */
    { 0x2613f0, 161, 14 }, { 0x2613f4, 31, 43 },                                    /* the lamp */
    { 0x261400, -20, -18 }, { 0x261404, 44, 45 },                                   /* the bar */
};

/* the same as in Resort Anthem's arcade, whose card is smaller and without the plays */
static const u32 RESORT_CARD[][3] = {
    { 0x22b6e8, 0x24120012, 0x24120025 }, { 0x22b700, 0x26f5014b, 0x26f5016a }, { 0x21df60, 0x26660047, 0x26660044 }, { 0x21dc70, 0x24160047, 0x24160044 },
    { 0x21eeac, 0x24050009, 0x2405000a },                                           /* from digit to digit */
    { 0x22b6dc, 0x24429d98, 0x24429da0 }, { 0x2a9da4, 0x01ae0280, 0x01b80280 },     /* seen as far down as it goes, but not where it waits */
    { 0x22b128, 0x0c087768, 0 }, { 0x22b198, 0x0c0876d0, 0 }, { 0x21c4b0, 0x0c04bf74, 0 }, { 0x22b158, 0x0000402d, 0x24080002 },
    { 0x2613c0, 10, 4 }, { 0x2613c4, 16, 11 }, { 0x2613d8, 10, 4 }, { 0x2613dc, 46, 23 }, { 0x2613e0, 277, 137 }, { 0x2613e4, 16, 12 },
    { 0x2613e8, 263, 115 }, { 0x2613ec, 46, 36 }, { 0x2613f0, 161, 4 }, { 0x2613f4, 31, 36 }, { 0x261400, -20, -2 }, { 0x261404, 44, 59 },
};
/* Lincle's differs by its frame, which begins 6 px higher, and by what is 9 px lower in it */
static const int LINCLE_CARD[sizeof RESORT_CARD / sizeof *RESORT_CARD] = { [1] = -6, [6] = -6 * 0x10000, [12] = 9, [14] = 9, [16] = 9, [18] = 9, [20] = 9, [22] = 9 };

/* the marker on SIRIUS's scroll bar and the lights at its ends: the arcade's x and y */
static const u32 SCROLL_BAR[][3] = {
    { 0x1947d0, 0x24050267, 0x24050266 }, { 0x194810, 0x2446007b, 0x2446007f },
    { 0x1948a0, 0x24050262, 0x24050264 }, { 0x1948a8, 0x24060061, 0x2406006c },
    { 0x1948e0, 0x2405025d, 0x24050264 }, { 0x1948e8, 0x2406015e, 0x24060168 },
};

/* SIRIUS's wheel, which is EMPRESS's but for these (004694d0, 00468bd0, 00417010 of its program) */
static const u32 SIRIUS_WHEEL[][3] = {
    /* the chosen row's frame once and steady: among the songs and the folders, and from the first frame on, where EMPRESS's comes with its row */
    { 0x1dc3b4, 0x0c04bf74, 0 }, { 0x21a570, 0x0c04bf74, 0 }, { 0x21aa8c, 0x0c04bf74, 0 }, { 0x21b154, 0x0c04bf74, 0 }, { 0x21b7dc, 0x0c04bf74, 0 },
    { 0x1db8e0, 0x0c04bf74, 0 }, { 0x1db890, 0x245000d4, 0x241000d4 }, { 0x1db8f4, 0x0220402d, 0x24080064 }, { 0x1db8fc, 0x0240582d, 0x240b0064 },
    { 0x21a520, 0x245000d4, 0x241000d4 }, { 0x21a584, 0x0220402d, 0x24080064 }, { 0x21a58c, 0x0240582d, 0x240b0064 },
    { 0x1dc230, 0x244b0032, 0x240b005a },                                           /* the light in it: 90 of 100 */
    /* a folder opens and closes row by row, 28 px a frame for EMPRESS's 30, from whole rows; nothing shakes */
    { 0x21adf8, 0x2404001e, 0x2404001c }, { 0x21ae14, 0x2404ffe2, 0x2404ffe4 }, { 0x21bf18, 0x240300f5, 0x240300d9 },
    { 0x21bee0, 0x2403ffc8, 0x2403ffc1 }, { 0x21bee8, 0x240301e5, 0x2403020d }, { 0x21addc, 0x14200002, 0 },
};

/* from digit to digit of the score, in all six forms of the frame, and of the combo: with the letters of Resort Anthem or Lincle */
static const u32 LATER_DIGITS[][3] = {
    { 0x2017b0, 0x2406000f, 0x2406000e }, { 0x200450, 0x2406000f, 0x2406000e }, { 0x2000f0, 0x2406000f, 0x2406000e },
    { 0x20124c, 0x2406000f, 0x2406000e }, { 0x200d0c, 0x2406000f, 0x2406000e }, { 0x2007cc, 0x2406000f, 0x2406000e },
    { 0x1fde34, 0x2406000f, 0x2406000e },
};

/* what the looks of Resort Anthem and Lincle share */
static const u32 LATER_ARCADES[][3] = {
    { 0x18c7b0, 0x34440014, 0x34440015 }, { 0x18c91c, 0x34440014, 0x34440015 },     /* a folder that closes has a sound (resort_sounds.py), */
    { 0x1c8b74, 0x34440012, 0x34440009 }, { 0x1c8bf4, 0x34440012, 0x34440009 },     /* a cursor in OPTIONS sounds as every other, a changed value as OK */
    { 0x278b64, 0x7336, 0x73 },                                                     /* a player's plate: `DJ %s` in its middle, for `DJ %6s` (1007f6a0) */
    { 0x22158c, 0x34440015, 0x34440014 },                                           /* and what had that is silent as before */
    { 0x16e4d0, 0x28410030, 0x28410078 }, { 0x16e5b8, 0x2841012c, 0x284100b4 },     /* CLASS SELECT: the way in, the chosen class */
    { 0x267680, 0x16f700, 0x16f870 }, { 0x267690, 0x16f700, 0x16f870 },             /* COURSE SELECT: a light for each difficulty (course_light_hook) */
    /* CLASS MODE's results: where the numbers are (DOUBLE's first, 2P's last), and the digits of the whole percentage */
    { 0x15dcc4, 0x24060061, 0x2406004e }, { 0x15dcc8, 0x240700f8, 0x240700f6 }, { 0x15dd0c, 0x24060091, 0x2406007d },
    { 0x15dd10, 0x240700d2, 0x240700d1 }, { 0x15dd4c, 0x24060061, 0x2406004e }, { 0x15dd50, 0x24070118, 0x24070117 },
    { 0x15dd94, 0x24060091, 0x2406007d }, { 0x15dde4, 0x2406004a, 0x24060047 }, { 0x15de2c, 0x24060091, 0x24060082 },
    { 0x15dbfc, 0x240601e7, 0x240601fa }, { 0x15dc44, 0x2406022e, 0x24060235 }, { 0x15de90, 0x240601fe, 0x24060201 },
    { 0x15de94, 0x24070118, 0x24070117 }, { 0x15ded8, 0x2406022e, 0x24060230 }, { 0x26610c, 23, 21 },
    { 0x266110, 57, 54 },
    { 0x17a100, 0x10400006, 0 },                                                    /* CLEAR and FAILED begin with the result, not after the numbers do */
    { 0x17ce94, 0x2403000c, 0x24030001 },                                           /* DJ LEVEL's sound with its letters */
    { 0x1dc3b4, 0x0c04bf74, 0 }, { 0x1dc27c, 0x0c04bf74, 0 },                       /* song select: the chosen row's light once and steady, */
    { 0x21a570, 0x0c04bf74, 0 }, { 0x21aa8c, 0x0c04bf74, 0 }, { 0x21b154, 0x0c04bf74, 0 }, { 0x21b7dc, 0x0c04bf74, 0 },     /* among the folders too; */
    /* a row's title, its level, the light round the chosen one, a folder's name */
    { 0x1dd778, 0x24450026, 0x24450024 }, { 0x1dd780, 0x24460005, 0x24460007 }, { 0x1dd9a8, 0x27c50026, 0x27c50024 }, { 0x1dd9b8, 0x24460005, 0x24460007 },
    { 0x1ddcb0, 0x26230007, 0x26230009 }, { 0x1ddd60, 0x26230007, 0x26230009 }, { 0x1ddf18, 0x26e30007, 0x26e30009 },
    { 0x1db890, 0x245000d4, 0x245000d5 }, { 0x1dbc50, 0x240200d4, 0x240200d5 }, { 0x1dc3a4, 0x244200d4, 0x244200d5 }, { 0x1dc3f8, 0x244200d4, 0x244200d5 },
    { 0x1dd620, 0x26660007, 0x26660009 }, { 0x1df3c0, 0x26620007, 0x26620009 }, { 0x1df4fc, 0x26660007, 0x26660009 },
    { 0x18aa88, 0x2861003d, 0x28610001 },                                           /* a chosen song's screen goes when its clip is over */
    { 0x18b7d8, 0x2442fff7, 0x24420000 }, { 0x18b830, 0x0c077b70, 0 }, { 0x18b838, 0x0c086fb4, 0 }, { 0x18b9d4, 0x0c077b6c, 0 }, { 0x18b9dc, 0x0c086fb0, 0 },   /* START's window comes over the list, */
    /* which stays there (option_keys.c, ok_shade); */
    { 0x170344, 0x102000be, 0x1020003a }, { 0x1702f8, 0x24420001, 0x24420000 },     /* COURSE SELECT's rows and their frame too, */
    { 0x171ed0, 0x0c05c204, 0 }, { 0x172010, 0x0c05c204, 0 },                       /* and no songs of the course slide in after it */
    { 0x1f5398, 0x2a010097, 0x2a0100ad },                                           /* STAGE FAILED: until it is black (resort_play.py) */
    { 0x1fd9f8, 0x2402001e, 0x2402003c },                                           /* play: the light over a gauge that has risen: 30 frames */
    { 0x188210, 0x24710033, 0x24710030 }, { 0x188214, 0x24500023, 0x24500021 },     /* GALLERY: the number in a smaller picture (resort_gallery.py) */
    { 0x18812c, 0x8e950014, 0x8e950020 },                                           /* its cursor: as opaque as the picture, not by its height, so light to the end */
    { 0x15e1e0, 0x0c04bfb0, 0 },                                                     /* the class's result fades in once, by its own clip */
    { 0x15a834, 0x34440011, 0x34040009 },                                           /* MODE SELECT: PLAY STYLE's window has the arcades' own sound (1004f19c) */
    { 0x17cdc0, 0x2861003d, 0x28610079 }, { 0x17cde0, 0x3c038888, 0x3c03cccc }, { 0x17cde4, 0x34638889, 0x3463cccd },    /* stage result: a bonus waits 120, runs over in 160, */
    { 0x17ce04, 0x00031943, 0x000319c3 }, { 0x17ce2c, 0x28610079, 0x28610119 }, { 0x17ce64, 0x2861003d, 0x28610001 },    /* and the DJ LEVEL follows at once */
    { 0x17a124, 0x28410097, 0x2841010d }, { 0x17a360, 0x2405001f, 0x2405001e },     /* stage result: behind it frames 30 to 268 go round, not 31 to 150 */
    { 0x17eae8, 0x240b0050, 0x240b0064 },                                           /* stage result: the ground behind the gauge's line whole */
    { 0x2293fc, 0x0c08aa30, 0 }, { 0x229450, 0x0c08aa30, 0 },                       /* song select: no card beside a folder (10086300, 100267c0) */
};

/* ... and the two graphs of the stage result, 28 + (whole - value) * 168 / whole, rounded as they do (1005b180 of Resort Anthem, 1005d3b0 of Lincle) */
static const u32 RESULT_GRAPHS[][3] = {
    { 0x17ebdc, 0x240300d7, 0x240300da }, { 0x17ed54, 0x02a0282d, 0x26a50001 }, { 0x17ed5c, 0x02a0282d, 0x26a50001 }, { 0x17f894, 0x2a4300d6, 0x2a4300da },   /* 218 wide, the gauge's line 217 (1005b340, 1005b1c0) */
    { 0x17ef38, 0x3c024c34, 0x3c024b80 }, { 0x17ef3c, 0x34426405, 0x34429702 }, { 0x17ef88, 0x3c024c34, 0x3c024b80 }, { 0x17ef8c, 0x34426405, 0x34429702 },
    { 0x17fcf0, 0x3c024c34, 0x3c024b27 }, { 0x17fcf4, 0x34426405, 0x3442ed37 }, { 0x17fd24, 0x3c024c34, 0x3c024b27 }, { 0x17fd28, 0x34426405, 0x3442ed37 },
    { 0x17f570, 0x3c044c34, 0x3c044b27 }, { 0x17f574, 0x34876405, 0x3487ed37 }, { 0x17f9f8, 0x3c024c34, 0x3c024b27 }, { 0x17f9fc, 0x34456405, 0x3445ed37 },
    { 0x17eca4, 0x24500022, 0x2450001f }, { 0x17ecb8, 0x2612006b, 0x2612006d }, { 0x17ed00, 0x2646006b, 0x2646006d }, { 0x17f004, 0x24860022, 0x24860020 },   /* from 31 */
    { 0x17f654, 0x24a20022, 0x24a20020 }, { 0x17f658, 0x24a50023, 0x24a50021 }, { 0x17fd78, 0x24640022, 0x24640020 }, { 0x17fd7c, 0x24630023, 0x24630021 },
    { 0x17ecb4, 0x00021900, 0x00131900 }, { 0x17ecbc, 0x00621821, 0x00731821 }, { 0x17ecc4, 0x00031080, 0x00131040 }, { 0x17ecd4, 0x00021040, 0 },   /* the ranks' lines at 46, 65, 84, and their colour */
    { 0x17ecd8, 0x240300c7, 0x2403002e }, { 0x17ecdc, 0x0057001a, 0 }, { 0x17ece0, 0x00002812, 0x0040282d }, { 0x17ecec, 0x00658823, 0x00658821 },
    { 0x17ece4, 0x3c020090, 0x3c020080 }, { 0x17ece8, 0x344890ff, 0x344880ff }, { 0x17ecfc, 0x3c020090, 0x3c020080 }, { 0x17ed18, 0x344890ff, 0x344880ff },
    { 0x17f144, 0x24100001, 0x24100000 }, { 0x17efd8, 0x24020001, 0x24020000 }, { 0x17efe0, 0x26250001, 0x26250002 }, { 0x17efe8, 0x00101900, 0x001018c0 },   /* the gauge's: 28 + (100 - %) * 168 / 100, every piece two wide */
    { 0x17efec, 0x00702021, 0x00702023 }, { 0x17eff8, 0x00041880, 0x00041840 }, { 0x17f008, 0x00032040, 0x000320c0 }, { 0x17f01c, 0x00e40018, 0x24840031 },
    { 0x17f020, 0x000437c2, 0x00e40018 }, { 0x17f044, 0x00862021, 0 }, { 0x17f02c, 0x00021900, 0x000218c0 }, { 0x17f030, 0x00621821, 0x00621823 },
    { 0x17f038, 0x00031080, 0x00031040 }, { 0x17f048, 0x00021040, 0x000210c0 }, { 0x17f054, 0x00e20018, 0x24420031 }, { 0x17f058, 0x00021fc2, 0x00e20018 },
    { 0x17f068, 0x00431021, 0 }, { 0x17f034, 0x240500c7, 0x240500c4 },
    { 0x17fd4c, 0x5aa00001, 0x001528c0 }, { 0x17fd50, 0x24150001, 0x00b5a823 }, { 0x17fd54, 0x58400001, 0x000228c0 }, { 0x17fd58, 0x24020001, 0x00a21023 },   /* the scores' */
    { 0x17fd8c, 0x00151900, 0x00151840 }, { 0x17fd94, 0x00041880, 0x000418c0 }, { 0x17fd98, 0x00831821, 0x00731821 }, { 0x17fd9c, 0x00031840, 0x2463ffff },
    { 0x17fdc0, 0x00021900, 0x00021840 }, { 0x17fdc8, 0x00031080, 0x000310c0 }, { 0x17fdcc, 0x00621021, 0x00531021 }, { 0x17fdd0, 0x00021040, 0x2442ffff },
    { 0x17fdac, 0x240300c7, 0x240300c4 }, { 0x17fdb4, 0x240300c7, 0x240300c4 }, { 0x17fde0, 0x240200c7, 0x240200c4 }, { 0x17fde8, 0x240200c7, 0x240200c4 },
    { 0x17f798, 0x24110001, 0x24110000 }, { 0x17f7a0, 0x24030001, 0x24030000 }, { 0x17f620, 0x00111100, 0x001110c0 }, { 0x17f628, 0x00512021, 0x00512023 },   /* and their share of each part */
    { 0x17f630, 0x00041080, 0x00041040 }, { 0x17f63c, 0x00022040, 0x000220c0 }, { 0x17f664, 0x01040018, 0x248403e7 }, { 0x17f668, 0x000437c2, 0x01040018 },
    { 0x17f68c, 0x00a62821, 0 }, { 0x17f674, 0x00032100, 0x000320c0 }, { 0x17f678, 0x00832021, 0x00832023 }, { 0x17f680, 0x00041880, 0x00041840 },
    { 0x17f690, 0x00031840, 0x000318c0 }, { 0x17f69c, 0x01030018, 0x246303e7 }, { 0x17f6a0, 0x000327c2, 0x01030018 }, { 0x17f6b0, 0x00641821, 0 },
    { 0x17f67c, 0x240700c7, 0x240700c4 },
    { 0x17f184, 0x34484000, 0x3c0800ff },   /* red from the border on (ReMOD's part of it: RESULT_BORDER) */
};

/* Resort Anthem's: its screens' times (resort_screens.py) */
static const u32 RESORT_SCREENS[][3] = {
    /* song select: a folder opens and closes at once, as the arcade's (10083380, 10083680); EMPRESS's rolls the one list over the other in 9 frames */
    { 0x21adf0, 0x2406001c, 0x24060111 }, { 0x21adf8, 0x2404001e, 0x240400f0 }, { 0x21ae10, 0x2406ffe4, 0x2406feef }, { 0x21ae14, 0x2404ffe2, 0x2404ff10 },
    { 0x21a268, 0x28630008, 0x28630001 }, { 0x21a294, 0x28630009, 0x28630001 },
    { 0x157e5c, 0x28a1000a, 0x28a10000 },                                           /* MODE SELECT: the new mode's name comes at once (10046684), not the old one's for 10 frames */
    /* CLASS SELECT: the way in goes on into the name and the light as they stand (1003f145, 1003fad7); they came a second time. The name's clock = the screen's */
    { 0x16e4d4, 0x14200053, 0x8e830398 }, { 0x16e4d8, 0x00000000, 0x38210001 }, { 0x16e4dc, 0x8e820398, 0x8c6400e4 }, { 0x16e4e0, 0x24030001, 0xac610000 },
    { 0x16e4e8, 0xac430000, 0xac82000c },
    { 0x15e6c4, 0x2405003c, 0x2405004b },                                           /* the class's result goes round from frame 75 on, not 60 */
    { 0x282a84, 0x3631, 0x3831 }, { 0x2acd64, 0x3631, 0x3831 },                     /* the DJ NAME without one entered: IIDX18 */
    { 0x1b19ac, 0x284105dd, 0x28410ac3 },                                           /* the title: as long as its music, 46.98 s with the way out */
    { 0x170340, 0x28a1003c, 0x28a10050 }, { 0x1716b0, 0x2403006d, 0x24030060 },     /* COURSE SELECT: its rows' way in, the difficulties 96 apart */
    { 0x1fd558, 0x10400003, 0x10000003 },                                           /* play: the effect's plate in the title's demo and HOW TO PLAY too (10057520) */
    { 0x18b96c, 0xa04008f8, 0 }, { 0x18ba28, 0x0c04c34c, 0 }, { 0x189dcc, 0x2407000c, 0x2407000d },      /* song select: SELECT's line stays, behind START's window (1004f986) */
    { 0x183ab8, 0x3c036666, 0x3c034444 }, { 0x183ac0, 0x34636667, 0x34634445 }, { 0x183af0, 0x00031983, 0x00031943 },    /* stage result: the score counts for 120 frames */
    { 0x17eab4, 0xffa70000, 0xffa00000 },                                           /* and that ground laid on, not added */
    { 0x1797cc, 0x10450080, 0x10000080 },                                           /* DJ LEVEL: the crowd after every game; */
    { 0x179574, 0x3c0251eb, 0x3c025b05 }, { 0x17957c, 0x3442851f, 0x3442b05b }, { 0x1795e4, 0x00021143, 0x00021103 }, { 0x179600, 0x28610033, 0x28610017 },     /* black in 45 frames, */
    { 0x1798c4, 0x3c0251eb, 0x3c025b05 }, { 0x1798cc, 0x3442851f, 0x3442b05b }, { 0x179900, 0x00021143, 0x00021103 }, { 0x17991c, 0x28410065, 0x2841002e },     /* not 100 */
};

/* Lincle's */
static const u32 LINCLE_SCREENS[][3] = {
    { 0x15e6c4, 0x2405003c, 0x2405001e },                                           /* the class's result goes round from frame 30 on */
    { 0x282a84, 0x3631, 0x3931 }, { 0x2acd64, 0x3631, 0x3931 },                     /* the DJ NAME without one entered: IIDX19 */
    { 0x1b19ac, 0x284105dd, 0x284109b8 },                                           /* the title: as long as its music, 42.54 s with the way out */
    { 0x1fd7fc, 0x00041900, 0x00041880 }, { 0x1fd800, 0x00641823, 0x00641821 }, { 0x1fd804, 0x00031840, 0x00031880 },    /* what is not lit of a gauge: */
    { 0x1fd90c, 0x00041900, 0x00041880 }, { 0x1fd910, 0x00641823, 0x00641821 }, { 0x1fd914, 0x00031840, 0x00031880 },    /* 20 %, for 30 (10058340) */
    { 0x1716b0, 0x2403006d, 0x24030067 },                                           /* COURSE SELECT: the difficulties 103 apart */
    { 0x17cd84, 0x28610079, 0x28610050 }, { 0x17cd94, 0x28610079, 0x28610050 },     /* the result: the letters when the count is over (stage_result.c) */
    { 0x172270, 0x28420020, 0x28420001 },                                           /* and a chosen course's screen goes when its clip is over */
    /* the player's plate behind the card: CLASS, COURSE and song select */
    { 0x16e000, 0x2405000a, 0x2405000d }, { 0x16e134, 0x2405000a, 0x2405000d }, { 0x171e70, 0x2405000b, 0x2405000f }, { 0x171f90, 0x2405000b, 0x2405000f },
    { 0x189b90, 0x2407000d, 0x24070012 },
    /* song select: the arrows at the ends of its track, the upper one upside down */
    { 0x1948a0, 0x24050262, 0x2405026c }, { 0x1948a8, 0x24060061, 0x24060063 }, { 0x1948b0, 0x00e0402d, 0x2408ff9c },
    { 0x1948e0, 0x2405025d, 0x2405026c }, { 0x1948e8, 0x2406015e, 0x2406016e },
};

/* RECORDS without its first choice, RIVAL RECORDS (sirius_home.py, without_rivals; resort_home.py): the window opens on MY RECORDS, with what
 * is behind that, and the keys go from one of the two others to the other */
static int records_window(void)
{
    static const u32 word[][3] = {
        { 0x16793c, 0xac400008, 0x24080001 }, { 0x167944, 0x8c8205d8, 0xac480008 },                        /* chosen at first: 1 */
        { 0x166e1c, 0x18400003, 0x24040003 }, { 0x166e28, 0x2442ffff, 0x00821023 }, { 0x167134, 0x0000102d, 0x24020001 },     /* back: 3 less it; on from 2: 1 */
        { 0x1675e0, 0x34650016, 0x3465000b }, { 0x16744c, 0x34450011, 0x3445000b },                        /* the list behind it: that of MY RECORDS */
        { 0x16745c, 0x8e0505d8, 0x8e0305d8 }, { 0x167460, 0x240300b6, 0x3c020131 }, { 0x167464, 0x24040001, 0x3445000c },     /* and its shade */
        { 0x167468, 0xaca00014, 0x8c640038 }, { 0x16746c, 0x8e0605d8, 0x0c04c34c }, { 0x167470, 0x8cc50008, 0x24060001 },
        { 0x167474, 0x00a31818, 0x8e0505d8 }, { 0x167478, 0x24630028, 0x240300de }, { 0x16747c, 0xacc30018, 0xaca00014 },
        { 0x167480, 0x8e0505d8, 0xaca30018 }, { 0x167484, 0x8ca30018, 0xaca3001c }, { 0x167488, 0xaca3001c, 0x24030001 },
        { 0x16748c, 0x8e0305d8, 0xaca30000 }, { 0x167494, 0xac640000, 0x00000000 } };
    int errs = 0;
    for (u32 i = 0; i < sizeof word / sizeof *word; i++) errs += apply_word(word[i][0], word[i][1], word[i][2], "records");
    return errs;
}

/* before anything else adds to these containers */
static int badges_build(void)
{
    static const u16 cont[] = { 0, 2, 183, 294, 302, 303, 305, 306, 312, 454 };
    int errs = 0, len, outlen;
    u32 sec, size, at;
    char rel[64], path[48], err[96];
    memset(sdb->badge, 0, sizeof sdb->badge);
    skin->menu_look = badge_look = menu_look;
    badge_black = home_game;
    if (!home || !menu_part_ps2[LOGOS])
        errs += apply_word(0x1bde34, 0x50600005, 0x10000005, "logos");  /* from KONAMI's straight to BEMANI's: no page of ours between them (sirius_warning.py's stays) */
    skin->home_game = home_game;
    for (u32 i = 0; play_letters() >= GAME_RESORT && i < sizeof LATER_DIGITS / sizeof *LATER_DIGITS; i++)
        errs += apply_word(LATER_DIGITS[i][0], LATER_DIGITS[i][1], LATER_DIGITS[i][2], "play");
    skin->letters = play_letters();
    for (u32 i = 0; look_later() && i < sizeof LATER_ARCADES / sizeof *LATER_ARCADES; i++)
        errs += apply_word(LATER_ARCADES[i][0], LATER_ARCADES[i][1], LATER_ARCADES[i][2], "menus");
    for (u32 i = 0; look_later() && i < sizeof RESULT_GRAPHS / sizeof *RESULT_GRAPHS; i++)
        errs += apply_word(RESULT_GRAPHS[i][0], RESULT_GRAPHS[i][1], RESULT_GRAPHS[i][2], "result");
    for (u32 i = 0; look_is(GAME_SIRIUS) && i < sizeof SIRIUS_WHEEL / sizeof *SIRIUS_WHEEL; i++)
        errs += apply_word(SIRIUS_WHEEL[i][0], SIRIUS_WHEEL[i][1], SIRIUS_WHEEL[i][2], "menus");
    for (u32 i = 0; look_is(GAME_LINCLE) && i < sizeof LINCLE_SCREENS / sizeof *LINCLE_SCREENS; i++)
        errs += apply_word(LINCLE_SCREENS[i][0], LINCLE_SCREENS[i][1], LINCLE_SCREENS[i][2], "menus");
    for (u32 i = 0; look_is(GAME_RESORT) && i < sizeof RESORT_SCREENS / sizeof *RESORT_SCREENS; i++)
        errs += apply_word(RESORT_SCREENS[i][0], RESORT_SCREENS[i][1], RESORT_SCREENS[i][2], "menus");
    if (part_ps2(305) || !(home || OMNIMIX_RIVAL)) errs += records_window();
    if (look_any()) errs += apply_word(0x16ab6c, 0xae0000a0, 0xae0500a0, "menus");         /* a new save's option window: the arcade's, not the list */
    const u32 (*card)[3] = look_later() ? RESORT_CARD : SCORE_WINDOW;
    for (u32 i = 0; look_any() && i < (look_later() ? sizeof RESORT_CARD : sizeof SCORE_WINDOW) / sizeof *card; i++)
        errs += apply_word(card[i][0], card[i][1], card[i][2] + (look_is(GAME_LINCLE) ? LINCLE_CARD[i] : 0), "score window");
    if (look_any()) {
        errs += apply_word(0x1914f0, 0x10400007, 0x10000007, "menus") + apply_word(0x18c03c, 0x10400008, 0x10000008, "menus");    /* FREE and BEGINNER: one player's plate alone, as in every other mode */
        errs += apply_word(0x185658, 0x0002102b, 0x24020001, "menus");                      /* one player's result: the report on their side and the score graph on the other, also without a rival (the arcade's 0x45c3d0) */
        if (!look_is(GAME_LINCLE)) errs += apply_word(0x178db4, 0x2412011c, 0x2412011d, "menus");        /* DJ LEVEL: the numbers a point lower, as in the arcades (0x453ce2) */
        if (look_is(GAME_SIRIUS))
            errs += apply_word(0x17a0dc, 0x24030002, 0x24030001, "menus") + apply_word(0x17ce94, 0x2403000c, 0x24030001, "menus");      /* CLEAR and FAILED begin with the numbers, the DJ LEVEL's sound with its letters (the arcade's 0x45f990) */
    }
    if (look_any()) {
        errs += apply_word(0x209a38, 0x24420032, 0x24020064, "menus");                      /* START's window (select_badges.c, ARCADE_WINDOW). What is chosen: as bright as in the arcade, without its pulse */
        {   /* the option window's keys, the second window's too, and their lights where the arcade has them (sirius_options.py KEYS) */
            static const u32 keys[][3] = { { 0x20ad34, 0x2406016f, 0x24060174 }, { 0x20ac20, 0x24a5fffb, 0x24a50000 }, { 0x20abdc, 0x2442003e, 0x24420047 },
                                           { 0x20ac08, 0x2442004f, 0x24420059 }, { 0x20abd0, 0x240400ed, 0x240400e6 }, { 0x20abfc, 0x240400ae, 0x240400a8 } };
            for (u32 i = 0; i < sizeof keys / sizeof *keys; i++) errs += apply_word(keys[i][0], keys[i][1], keys[i][2], "menus");
        }
        errs += apply_word(0x20da1c, 0x1260001c, 0x1000001c, "menus");                      /* DOUBLE: the STYLE key changes its own half only (the arcade's STYLE-L, STYLE-R) */
    }
    if (look_is(GAME_SIRIUS)) {
        for (u32 i = 0; i < sizeof SCROLL_BAR / sizeof *SCROLL_BAR; i++)
            errs += apply_word(SCROLL_BAR[i][0], SCROLL_BAR[i][1], SCROLL_BAR[i][2], "menus");
        errs += apply_word(0x282a84, 0x3631, 0x3731, "menus") + apply_word(0x2acd64, 0x3631, 0x3731, "menus");     /* the DJ NAME without one entered: IIDX17 */
        errs += apply_word(0x18aa88, 0x2861003d, 0x28610024, "menus");                      /* a chosen song's screen ends in white: how long, as in the arcade */
    }
    if (look_any()) {     /* the logos' pages: 30 frames in, 180 there, 30 out, as in SIRIUS's and Resort Anthem's arcades (EMPRESS: 60, 120, 60); a button goes to the same share of the way out */
        static const u32 logos[][3] = { { 0x1bdd78, 0x2882003c, 0x2882001e }, { 0x1bdd84, 0x288200b4, 0x288200d2 }, { 0x1bdd98, 0x2484ff4c, 0x2484ff2e },
                                        { 0x1bdeec, 0x00032080, 0x000320c0 }, { 0x1bdf38, 0x00032880, 0x000328c0 },
                                        { 0x1bde14, 0x286100b4, 0x286100d2 }, { 0x1bde20, 0x240300be, 0x240300d7 } };
        for (u32 i = 0; i < sizeof logos / sizeof *logos; i++) errs += apply_word(logos[i][0], logos[i][1], logos[i][2], "logos");
    }
    for (u32 i = 0; i < sizeof cont / sizeof *cont; i++) {
        u32 *ent = (u32 *)(DATA1_TAB + cont[i] * 16);
        const ext_t *e = ext_mod_at(DATA1_LBA + ent[1]);
        const char *look = menu_there(cont[i]) ? menu_file(menu_look, cont[i]) : 0, *own = cont[i] == PLAY_CONT ? frame_letters() : 0;
        if (own) look = own;
        u8 *data = look ? (u8 *)slurp(look, &len) : e ? (u8 *)slurp((char *)(RES_LO + e->path) + strlen(DEV), &len) : 0, *out;
        strcpy(err, "cannot read");
        out = data ? badge_container(data, len, cont[i], sdb->badge, &outlen, err, sizeof err) : 0;
        free(data);
        if (cont[i] == 303) out = logos_added(out, &outlen);
        menu_part[cont[i]] = menu_part_ps2[cont[i]] = 0;
        snprintf(path, sizeof path, "d%04d_badges", cont[i]);
        if (!out || cache_publish(rel, sizeof rel, path, out, outlen, 0) || !(at = vfile(rel, &sec, &size, rel))) {
            logf_("badges: container #%d: %s\n", cont[i], err); errs++;
        } else { ent[1] = at - DATA1_LBA; ent[2] = sec; }
        free(out);
    }
    if (home && sdb->event && frame_letters() && fsize(menu_file(menu_look, PLAY_CONT)) > 0) {      /* the lettering without the frame's, for EMPRESS's */
        u32 same[5];
        u8 *data = (u8 *)slurp(menu_file(menu_look, PLAY_CONT), &len), *out = badge_container(data, len, PLAY_CONT, same, &outlen, err, sizeof err);
        free(data);
        if (!out || cache_publish(rel, sizeof rel, "d0183_empress", out, outlen, 0) || !(at = vfile(rel, &sec, &size, rel))) { logf_("lettering for EMPRESS's frame: %s\n", err); errs++; }
        else { sdb->event->empress[EMPRESS_FILES - 1][0] = at - DATA1_LBA; sdb->event->empress[EMPRESS_FILES - 1][1] = sec; }
        free(out);
    }
    const u32 logo = sdb->logo, won_row = sdb->won_row;
    for (int n = 0; home && sdb->event && n < 2 * EVENT_FRAMES - 1 + STORY_TALES; n++) {      /* song select's again, for the extra stages and PARTY MODE, all with as many pictures (sirius_menus.py) */
        int gate = n - EVENT_FRAMES, party = gate - (EVENT_FRAMES - 1), k = party >= 0 ? party : gate >= 0 ? gate : n;
        const char *kind = party >= 0 ? "party" : gate >= 0 ? "gate" : "event";
        u32 same[5], *to = party >= 0 ? sdb->event->party.select[k] : gate >= 0 ? sdb->event->gate[k] : sdb->event->select[k];
        snprintf(path, sizeof path, "skins/menus/%s/303%s%d.if", LOOK_DIR[menu_look], kind, k);
        u8 *data = fsize(path) > 0 ? (u8 *)slurp(path, &len) : 0, *out;
        if (!data) continue;
        out = logos_added(badge_container(data, len, 303, same, &outlen, err, sizeof err), &outlen);
        free(data);
        if (sdb->logo != logo || sdb->won_row != won_row) { logf_("events: song select %d was made by an older version: run the menus step again\n", n); sdb->logo = logo; sdb->won_row = won_row; }
        snprintf(path, sizeof path, "d0303_%s%d", kind, k);
        if (!out || cache_publish(rel, sizeof rel, path, out, outlen, 0) || !(at = vfile(rel, &sec, &size, rel))) { logf_("events: song select %d: %s\n", n, err); errs++; }
        else { to[0] = at - DATA1_LBA; to[1] = sec; }
        free(out);
    }
    if (home && sdb->event && fsize(look_file("461event.if", 0)) > 0) {
        if ((at = vfile(look_file("461event.if", 0), &sec, &size, "menus"))) { sdb->event->scene[0] = at - DATA1_LBA; sdb->event->scene[1] = sec; }
        else errs++;
    }
    for (int n = 0; home_game == GAME_LINCLE && sdb->event && n < 2 * LINCLE_COMBOS; n++) {      /* its other FULL COMBOs (lincle_play.py) */
        u32 *to = sdb->event->combo[n / 2][n & 1];
        snprintf(path, sizeof path, "skins/menus/%s/%dcombo%d.if", LOOK_DIR[menu_look], (int)skin_note_cont[n & 1], n / 2 + 1);
        if (fsize(path) <= 0) continue;
        if ((at = vfile(path, &sec, &size, "menus"))) { to[0] = at - DATA1_LBA; to[1] = sec; }
        else errs++;
    }
    for (int n = 0; n < CONTAINERS; n++) {      /* the look's others need nothing added */
        u32 *ent = (u32 *)(DATA1_TAB + n * 16);
        if (!menu_there(n)) continue;
        if (!(at = vfile(menu_file(menu_look, n), &sec, &size, "menus"))) { errs++; continue; }
        ent[1] = at - DATA1_LBA; ent[2] = sec;
    }
    if (sdb->event) sdb->event->credits = part_ps2(1);
    return errs ? -1 : 0;
}

/* the results as the arcade has them (sirius_menus.py ACCURATE_RESULT), which ACCURACY MODE puts in place of the others */
static int accurate_files(void)
{
    static const char *const name[] = { "2accurate.if", "2partyaccurate.if" };
    u32 at, sec, size;
    for (int i = 0; home && sdb->event && i < 2; i++) {
        if (fsize(look_file(name[i], 0)) <= 0) continue;
        if (!(at = vfile(look_file(name[i], 0), &sec, &size, "menus"))) return -1;
        sdb->event->accurate[i][0] = at - DATA1_LBA; sdb->event->accurate[i][1] = sec;
    }
    return 0;
}

/* CATEGORY VOICE has the game's own narrators and RANDOM, for EMPRESS's four navigators and it: how many, their names (the plates of
 * the navigators) and that what is heard of a chosen one ends with them. One alone has nothing beside it. */
static int narrator_rows(void)
{
    static const struct { u32 at, was; } last[] = { { 0x15b63c, 0x24060004 }, { 0x196850, 0x24020004 }, { 0x1d8430, 0x24040004 }, { 0x1d86ec, 0x24040004 }, { 0x15c730, 0x28410004 } };
    const u32 n = narrators[home->voices];
    int errs = apply_word(0x268bc4, 5, n > 1 ? n + 1 : 1, "customize");
    if (n < 2) return errs;
    for (u32 i = 0; i < sizeof last / sizeof *last; i++) errs += apply_word(last[i].at, last[i].was, last[i].was - 4 + n, "customize");
    return errs + (n < VOICE_FILES ? apply_word(0x2651a0 + 4 * n, *W(0x2651a0 + 4 * n), *W(0x2651b0), "customize") : 0);
}

/* CUSTOMIZE's lists for the PS2 game of an arcade (sirius_customize.py, resort_customize.py): the handles of what is in container 453,
 * the game's tables made anew with the arcade's own. Its sprites after EMPRESS's: icons of explosions and of turntables, covers, their
 * icons, frames, their icons, names of music; its animations: explosions, turntables. */
#define HANDLE(n) (CUSTOMIZE << 16 | (n))
#define ADDED 630                                   /* its first sprite after EMPRESS's */
#define ADDED_ANIMATION 122
#define CUSTOMIZE_RANDOM 158                        /* RANDOM's name in the music's row */
#define SIRIUS_PLATES (ADDED + 2 + 2 * OWN_COVERS(GAME_SIRIUS) + 2 * OWN_FRAMES(GAME_SIRIUS))       /* of the select musics, after the explosion, the turntable, the covers and the frames */
#define ADDED_MUSICS 2
/* the select musics: SIRIUS's, TAKA, L.E.D., SUPER STAR, Galdeira, EMPRESS's and RANDOM, with EMPRESS's own plates where there are any.
 * The first five are where EMPRESS has hers; the sixth takes the seventh's bank and loop. */
static int music_list(void)
{
    static const u32 word[][3] = {
        { 0x268bc0, 20, SIRIUS_MUSIC_RANDOM + 1 }, { 0x15b648, 0x24060013, 0x24060000 | SIRIUS_MUSIC_RANDOM }, { 0x196828, 0x24020013, 0x24020000 | SIRIUS_MUSIC_RANDOM },
        { 0x1d84c0, 0x24040013, 0x24040000 | SIRIUS_MUSIC_RANDOM }, { 0x1d868c, 0x24040013, 0x24040000 | SIRIUS_MUSIC_RANDOM },    /* one of them, */
        { 0x1d84ec, 0x2404000a, 0x24040000 | (SIRIUS_MUSIC_RANDOM - 1) }, { 0x1d86a4, 0x2404000a, 0x24040000 | (SIRIUS_MUSIC_RANDOM - 1) },     /* not the last one again */
        { 0x1d84f4, 0x2a020013, 0x2a020000 | SIRIUS_MUSIC_RANDOM }, { 0x1d86ac, 0x2a220013, 0x2a220000 | SIRIUS_MUSIC_RANDOM },
        { 0x1d8504, 0x2610ffed, 0x26100000 | (0x10000 - SIRIUS_MUSIC_RANDOM) }, { 0x1d86b8, 0x2631ffed, 0x26310000 | (0x10000 - SIRIUS_MUSIC_RANDOM) },
        { 0x265100 + 3 * 4, HANDLE(0x98), HANDLE(SIRIUS_PLATES) }, { 0x265100 + 2 * 4, HANDLE(0x9c), HANDLE(0x98) },     /* the plates */
        { 0x265100 + 4 * 4, HANDLE(0x91), HANDLE(SIRIUS_PLATES + 1) }, { 0x265100 + 5 * 4, HANDLE(0x94), HANDLE(SIRIUS_PLATES + 2) },
        { 0x265100 + 6 * 4, HANDLE(0x95), HANDLE(0x9e) },
        { 0x15c0f8, 0x34450041, 0x34450000 | (ADDED_ANIMATION + ADDED_MUSICS) }, { 0x15c200, 0x34450041, 0x34450000 | (ADDED_ANIMATION + ADDED_MUSICS) },     /* one page, without the arrow to a second */
        { 0x265150 + 5 * 4, 0xc, 0x10 }, { 0x265150 + 6 * 4, 0xe, 0x2c },                                       /* what they play there, */
        { 0x25d640 + 5 * 4, 0x13, 0x15 }, { 0x25d6a0 + 5 * 4, 5, 0xf }, { 0x25c5a0 + 5 * 4, 0xd, 0xf } };       /* on song select, the sound of a pick, its bank */
    int errs = 0;
    if (!select_musics()) return 0;
    for (u32 i = 0; i < sizeof word / sizeof *word; i++) errs += apply_word(word[i][0], word[i][1], word[i][2], "customize");
    if (sdb->event) sdb->event->musics = 1;
    return errs;
}

static int home_lists(void)
{
    static const u8 in_place[] = COVERS_IN_PLACE;
    static const struct { u32 table, lui[3], addiu[3]; u8 had, random; } list[8] = {
        { 0x264ec0, { 0x15b7a8, 0x15b7c4 }, { 0x15b7ac, 0x15b7c8 }, 8, 1 }, { 0x264ee0, { 0x15baf8 }, { 0x15bb00 }, 8, 1 },
        { 0x264f00, { 0x15b804, 0x15b820 }, { 0x15b808, 0x15b824 }, OWN_COVER + 1, 1 }, { 0x264fa0, { 0x15bb10 }, { 0x15bb18 }, OWN_COVER + 1, 1 },
        { 0x265040, { 0x15bf18, 0x15c8d8, 0x15cc7c }, { 0x15bf1c, 0x15c8e0, 0x15cc84 }, OWN_TURNTABLE + 1, 1 }, { 0x265070, { 0x15bb28 }, { 0x15bb30 }, OWN_TURNTABLE + 1, 1 },
        { 0x2650a0, { 0x15bfa0, 0x15c910, 0x15ccb4 }, { 0x15bfac, 0x15c918, 0x15ccbc }, OWN_EXPLOSION + 2, 2 }, { 0x2650d0, { 0x15bb40 }, { 0x15bb48 }, OWN_EXPLOSION + 2, 2 } };
    const u32 bursts = OWN_EXPLOSIONS(home_game), discs = OWN_TURNTABLES(home_game), frames = OWN_FRAMES(home_game), replaced = home_game >= GAME_RESORT ? sizeof in_place : 0,
              covers = OWN_COVERS(home_game), musics = OWN_MUSICS(home_game);
    const u32 cover = ADDED + bursts + discs, frame = cover + 2 * (covers + replaced), music = frame + 2 * frames;
    const u32 first[8] = { frame, frame + frames, cover, cover + covers + replaced, ADDED_ANIMATION + bursts, ADDED + bursts, ADDED_ANIMATION, ADDED };
    const u32 more[8] = { frames, frames, covers, covers, discs, discs, bursts, bursts };
    const u32 word[][3] = {
        { 0x268bb0, 8, OWN_FRAME_RANDOM(home_game) + 1 }, { 0x268bb4, 37, OWN_COVER_RANDOM(home_game) + 1 }, { 0x268bb8, 10, OWN_TURNTABLE_RANDOM(home_game) + 1 },
        { 0x268bbc, 11, OWN_EXPLOSION_RANDOM(home_game) + 2 },
        { 0x15b5ac, 0x24060007, 0x24060000 | OWN_FRAME_RANDOM(home_game) }, { 0x15b5a4, 0x24060024, 0x24060000 | OWN_COVER_RANDOM(home_game) },     /* which one says RANDOM */
        { 0x15b598, 0x24060009, 0x24060000 | OWN_TURNTABLE_RANDOM(home_game) }, { 0x15b58c, 0x24060009, 0x24060000 | OWN_EXPLOSION_RANDOM(home_game) },
        { 0x15b5fc, 0x2406000a, 0x24060001 + OWN_EXPLOSION_RANDOM(home_game) } };    /* which are won or new: customize_open, customize_new in event.c */
    const u32 music_words[][3] = {                  /* that many more and RANDOM: where the game knows its number, 19 */
        { 0x268bc0, 20, musics + 2 }, { 0x15b648, 0x24060013, 0x24060001 + musics }, { 0x196828, 0x24020013, 0x24020001 + musics },
        { 0x1d84c0, 0x24040013, 0x24040001 + musics }, { 0x1d84f4, 0x2a020013, 0x2a020001 + musics }, { 0x1d8504, 0x2610ffed, 0x26110000 - 1 - musics },
        { 0x1d868c, 0x24040013, 0x24040001 + musics }, { 0x1d86ac, 0x2a220013, 0x2a220001 + musics }, { 0x1d86b8, 0x2631ffed, 0x26320000 - 1 - musics },
        { 0x25d654, 0x13, 0x18 }, { 0x25d6b4, 5, 15 }, { 0x265164, 12, 22 },           /* the fifth has no pick of its own in the game: the tenth's files */
        { 0x265150 + 4 * (musics + 1), 4 + 2 * musics, 44 } };                         /* what is heard at RANDOM */
    int errs = 0;
    if (!home || !menu_there(CUSTOMIZE)) return 0;
    for (u32 k = 0; k < sizeof list / sizeof *list; k++) {
        const u32 *was = (const u32 *)W(list[k].table), kept = k < 2 ? OWN_FRAME_RANDOM(home_game) - frames : list[k].had - list[k].random;
        u32 *now = tab_alloc((kept + more[k] + list[k].random) * 4), *own = now + (k < 2 ? 0 : kept), *empress = now + (k < 2 ? frames : 0);
        if (!now) return -1;
        for (u32 i = 0; i < more[k]; i++) own[i] = HANDLE(first[k] + i);
        for (u32 i = 0; i < kept; i++) empress[i] = was[k < 2 && i ? 6 : i];            /* of EMPRESS's frames its own and its pop'n one */
        for (u32 i = 0; i < list[k].random; i++) now[kept + more[k] + i] = k ? was[list[k].had - list[k].random + i] : now[0];
        for (u32 i = 0; (k == 2 || k == 3) && i < replaced; i++) now[in_place[i]] = HANDLE(first[k] + covers + i);
        for (u32 i = 0; i < 3 && list[k].lui[i]; i++) {
            u32 lui = *W(list[k].lui[i]), addiu = *W(list[k].addiu[i]);
            errs += apply_word(list[k].lui[i], (lui & 0xffff0000) | 0x26, (lui & 0xffff0000) | ((u32)now + 0x8000) >> 16, "customize") +
                    apply_word(list[k].addiu[i], (addiu & 0xffff0000) | (list[k].table & 0xffff), (addiu & 0xffff0000) | ((u32)now & 0xffff), "customize");
        }
    }
    for (u32 i = 0; i < sizeof word / sizeof *word; i++) errs += apply_word(word[i][0], word[i][1], word[i][2], "customize");
    if (musics && look_sound(LOOK_MUSICS)) {
        u32 *name = W(0x265100);
        for (u32 i = 0; i < sizeof music_words / sizeof *music_words; i++) errs += apply_word(music_words[i][0], music_words[i][1], music_words[i][2], "customize");
        for (u32 i = 0; i < musics; i++) name[1 + i] = HANDLE(music + i);
        name[1 + musics] = HANDLE(CUSTOMIZE_RANDOM);
    }
    errs += music_list();
    if (voice_fixed()) errs += narrator_rows();
    return errs ? -1 : 0;
}

/* The rows of CUSTOMIZE beside the game's six (custom_choices.c): NOTES, in Lincle FULL COMBO, BEAM LENGTH and Lincle's shop (note_choices.py); in OMNIMIX, which has
 * no narrators to choose and so five of them, NOTES, JUDGEMENT and KEYBEAMS (choice_art.py, choice_list.c). Their places in its wheel, how many
 * choices they have, their help, and the runtime where the game knows no more than six. less: in ACCURACY MODE, when the game is there, built or from
 * the cache, what its arcade does not have is out again. */
static int customize_rows(int less)
{
    enum { ICON, ROW, LABEL, VIEW, OPEN, CLOSE, CHOOSE, ROWS };
    static const struct { u32 at, native; u8 to; } call[] = {
        { 0x15afa0, 0x15baa0, ICON }, { 0x15b1ac, 0x15baa0, ICON }, { 0x15b4d0, 0x15baa0, ICON }, { 0x15b504, 0x15baa0, ICON },
        { 0x15b860, 0x15af20, ROW }, { 0x15b898, 0x15af20, ROW }, { 0x15b8d0, 0x15af20, ROW }, { 0x15b908, 0x15af20, ROW }, { 0x15b940, 0x15af20, ROW },
        { 0x15b978, 0x15af20, ROW }, { 0x15c008, 0x15bbc0, VIEW }, { 0x15ceac, 0x15bbc0, VIEW }, { 0x15d5b8, 0x15bbc0, VIEW },
        { 0x15d8c4, 0x155b80, OPEN }, { 0x15d820, 0x155b40, CLOSE }, { 0x15d5a8, 0x15bff0, CHOOSE }, { 0x15d598, 0x15cea0, ROWS } };
    static const u32 help[][2] = { { 0x15c81c, 0x51d0 }, { 0x15cadc, 0x51d0 }, { 0x15d09c, 0x51d0 }, { 0x15d348, 0x51d4 } };       /* where their table is read */
    enum { CATEGORIES = 6, SEEN = 6, WHEEL = 0x15b83c, WHEEL_STEP = 0x38, HELP = 0x2651d0, COUNTS = 0x268bb0, OMNIMIX_ROWS = 3 };
    const u32 gone = less ? home->accurate : 0;
    const int notes = (less ? sdb->event->note_first[0] : choices_at[0]) && !(gone & AC_NOTES), length = !(gone & AC_LANE), combos = notes && home_game == GAME_LINCLE && sdb->event && sdb->event->combo[0][0][1],
              shop = combos && sdb->event->qpro && sdb->event->qpro->screen[1];
    const u32 own = home ? CATEGORIES : CATEGORIES - 1, last = own - 1 + (home ? notes + combos + length + shop : OMNIMIX_ROWS);     /* BEAM LENGTH and the shop have no count */
    const u32 word[][3] = {
        { 0x15d01c, 0x24020005, 0x24020000 | last }, { 0x15d058, 0x28410005, 0x28410000 | last },                       /* up from the first, down to the last */
        { 0x15d384, 0xac65004c, 0 }, { 0x15d734, 0x8c42004c, 0x00001021 } };         /* which ones were opened, for NEW: the chosen of the seventh and eighth are there */
    const u32 home_word[][3] = {
        { COUNTS + 4 * CATEGORIES, 0, notes ? NOTE_KINDS + 1 : 0 }, { COUNTS + 4 * CATEGORIES + 4, 0, combos ? LINCLE_COMBOS + 2 : 0 },
        { 0x15b5b0, 0x100000f4, rm_make(0x08000000u, choice_calls[LABEL]) } };
    const u32 omnimix_word[][3] = {
        { 0x15b564, 0x8e6200d4, rm_make(0x08000000u, choice_calls[LABEL]) }, { 0x15b568, 0x0c0659b8, 0 },               /* all labels are choice_list.c's */
        { 0x15d71c, 0x2a210006, 0x2a210000 } };                                                                        /* and it keeps what was chosen */
    u32 *text, art = 0;
    int errs = 0;
    if (less) {
        if (last < CATEGORIES) {
            for (u32 i = 0; i < SEEN; i++) { *W(WHEEL + i * WHEEL_STEP) = 0x24020000 | CATEGORIES; *W(WHEEL + i * WHEEL_STEP + 16) = 0x24630000 | (CATEGORIES + i); }
            for (u32 i = 0; i < sizeof call / sizeof *call; i++) *W(call[i].at) = rm_make(0x0c000000u, call[i].native);
            for (u32 i = 0; i < sizeof word / sizeof *word; i++) *W(word[i][0]) = word[i][1];
            for (u32 i = 0; i < sizeof home_word / sizeof *home_word; i++) *W(home_word[i][0]) = home_word[i][1];
            return 0;
        }
        for (u32 i = 0; i < SEEN; i++) { *W(WHEEL + i * WHEEL_STEP) = 0x24020001 + last; *W(WHEEL + i * WHEEL_STEP + 16) = 0x24630000 | (last + 1 + i - (i < 4 ? 0 : SEEN)); }
        for (u32 i = 0; i < 2; i++) *W(word[i][0]) = word[i][2];
        text = (u32 *)((*W(help[0][0]) << 16) + (short)*W(help[0][0] + 4));
        if (shop) memmove(text + 2 * last, text + 2 * last + 2, 2 * sizeof *text);       /* its sentences, one row further up */
        return 0;
    }
    if (home ? !choices_at[4] || !sdb->event : !(art = custom_art_fid(CHOICE_PAGE_KIND, CHOICE_LOOKS + menu_look))) return 0;
    if (!choice_calls[ROWS] || !(text = tab_alloc(2 * (last + 1) * 4))) return -1;
    if (home) {
        sdb->event->note_first[0] = choices_at[0]; sdb->event->note_first[1] = choices_at[1]; sdb->event->choice_art = choices_at[2]; sdb->event->choice_text = choices_at[3];
        sdb->event->length_art = choices_at[4]; sdb->event->length_text = choices_at[5];
    }
    for (u32 i = 0; i < 2 * (last + 1); i++) {
        const u32 added = i - 2 * own, behind = 2 * (notes + combos);          /* its sentences, which are behind the others' */
        text[i] = i < 2 * own ? *W(HELP + 4 * i) : !home ? art << 16 | added : added < behind ? HANDLE(choices_at[3] + added) :
                  added < behind + 2 ? HANDLE(choices_at[5] + added - behind) : HANDLE(choices_at[3] + added - 2);
    }
    for (u32 i = 0; i < sizeof help / sizeof *help; i++)
        errs += apply_word(help[i][0], 0x3c020026, 0x3c020000 | ((u32)text + (help[i][1] & 4) + 0x8000) >> 16, "choices") +
                apply_word(help[i][0] + 4, 0x24420000 | help[i][1], 0x24420000 | (((u32)text + (help[i][1] & 4)) & 0xffff), "choices");
    for (u32 i = 0; i < SEEN; i++)                  /* the row k below the chosen one, k = 0, 1, 2, 3, -2, -1 */
        errs += apply_word(WHEEL + i * WHEEL_STEP, 0x24020000 | CATEGORIES, 0x24020001 + last, "choices") +
                apply_word(WHEEL + i * WHEEL_STEP + 16, 0x24630000 | (CATEGORIES + i), 0x24630000 | (last + 1 + i - (i < 4 ? 0 : SEEN)), "choices");
    for (u32 i = 0; i < sizeof call / sizeof *call; i++)
        errs += apply_word(call[i].at, rm_make(0x0c000000u, call[i].native), rm_make(0x0c000000u, choice_calls[call[i].to]), "choices");
    for (u32 i = 0; i < sizeof word / sizeof *word; i++) errs += apply_word(word[i][0], word[i][1], word[i][2], "choices");
    for (u32 i = 0; home && i < sizeof home_word / sizeof *home_word; i++) errs += apply_word(home_word[i][0], home_word[i][1], home_word[i][2], "choices");
    for (u32 i = 0; !home && i < sizeof omnimix_word / sizeof *omnimix_word; i++) errs += apply_word(omnimix_word[i][0], omnimix_word[i][1], omnimix_word[i][2], "choices");
    return errs ? -1 : 0;
}

/* SIRIUS's pictures in the gallery (sirius_gallery.py, gallery.c), 50 for its 40: their list, the numbers under them, and
 * none that has a second version or several pages, as some of EMPRESS's have */
static int gallery_places(void)
{
    static const u32 word[][3] = {
        { 0x18801c, 0x2a410028, 0x2a410032 }, { 0x1884fc, 0x24030028, 0x24030032 }, { 0x188510, 0x24420028, 0x24420032 },
        { 0x188ca8, 0x24030028, 0x24030032 }, { 0x188cbc, 0x24420028, 0x24420032 }, { 0x187ecc, 0x2a220028, 0x2a220032 }, { 0x187edc, 0x24020028, 0x24020032 },
        { 0x1882e4, 0x2402002c, 0x24020036 }, { 0x1882f0, 0x2402002b, 0x24020035 }, { 0x1882fc, 0x2402002a, 0x24020034 },
        { 0x188308, 0x24020029, 0x24020033 }, { 0x188314, 0x24020028, 0x24020032 }, { 0x1883b4, 0x8c5788c0, 0x8c5788c4 } };   /* of 50 */
    static const u32 second[][2] = {
        { 0x187198, 0x2a01000d }, { 0x187604, 0x2a01000d }, { 0x187a1c, 0x2a01000d }, { 0x187a88, 0x2861000d }, { 0x1880b8, 0x2a41000d }, { 0x18873c, 0x2a01000d },
        { 0x1887a8, 0x2841000d }, { 0x1888f8, 0x2a01000d }, { 0x1889a4, 0x2841000d }, { 0x188ef8, 0x2a01000d } };
    static const u32 pages[][2] = {
        { 0x187214, 0x28810028 }, { 0x18731c, 0x28610028 }, { 0x187464, 0x28810028 }, { 0x188a48, 0x28610028 }, { 0x188f30, 0x28610028 }, { 0x18954c, 0x28810028 } };
    char path[48];
    u32 sec, size, at, *small;
    int errs = 0;
    if (!home || !sdb->event || fsize(look_file("gallery%d.if", 0)) <= 0) return 0;
    if (!(small = tab_alloc(GALLERY_PLACES * 4))) return -1;
    for (u32 i = 0; i < GALLERY_PLACES; i++) small[i] = 199u << 16 | (i < GALLERY_OWN ? 13 + i : 105 + i - GALLERY_OWN);     /* sprites */
    for (u32 i = 0; i < (home_game == GAME_LINCLE ? LINCLE_FILES : GALLERY_FILES); i++) {
        snprintf(path, sizeof path, "%s", look_file("gallery%d.if", i));
        if (!(at = vfile(path, &sec, &size, "gallery"))) return -1;
        sdb->event->gallery[i][0] = at - DATA1_LBA; sdb->event->gallery[i][1] = sec;
    }
    errs += apply_word(0x18808c, 0x3c030027, 0x3c030000 | ((u32)small + 0x8000) >> 16, "gallery") + apply_word(0x188094, 0x24638770, 0x24630000 | ((u32)small & 0xffff), "gallery");
    for (u32 i = 0; i < sizeof word / sizeof *word; i++) errs += apply_word(word[i][0], word[i][1], word[i][2], "gallery");
    for (u32 i = 0; i < sizeof second / sizeof *second; i++) errs += apply_word(second[i][0], second[i][1], second[i][1] & 0xffff0000, "gallery");
    for (u32 i = 0; i < sizeof pages / sizeof *pages; i++) errs += apply_word(pages[i][0], pages[i][1], pages[i][1] & 0xffff0000, "gallery");
    return errs ? -1 : 0;
}

#define OPTIONS_FILM 788                          /* one of its songs' */
#define C_FILES 0x39eu                             /* and from this one on from C_LBA */
#define GAME_LBA 222701u                          /* where the game's own files from 56 on are counted from */
static int film_file(const char *path, u32 *fid)
{
    u32 sec, size, at;
    if (n_fid + FID0 >= 65535 || grow((void **)&fids, &cap_fid, n_fid, sizeof *fids) || !(at = vfile(path, &sec, &size, "film"))) return -1;
    fids[n_fid][0] = at - C_LBA; fids[n_fid][1] = size;
    *fid = FID0 + n_fid++;
    return 0;
}

/* The films outside of songs, both EMPRESS's: behind TUTORIAL's lessons (the records after the songs') and in OPTIONS' MOVIE BRIGHT.
 * The arcades' have one that came with the songs, if there is any of these: the lessons' own (Lincle's music_data.bin; Resort Anthem's
 * cannot be read), then general ones of their style. OPTIONS' is a song's, and without that song the screen waits for it for good:
 * then it is the play scene's. */
static int films(void)
{
    static const char *const names[LOOKS][8] = { { 0 }, { "17ho", "17te", "bo17g", "bo17h", "bo17r", "bo17d", "bo17t" },
                                                 { "bo18w", "bo18j", "18eu" }, { "10ho", "19po", "19cy", "bo19_1st", "bo19_2nd" } };
    const char *const *own = names[menu_look];
    u32 i, fid;
    int errs = 0;
    char *other = 0, film[32] = "";
    for (i = 0; own[i]; i++) {
        snprintf(film, sizeof film, "movies/%s.mpg", own[i]);
        if (fsize(film) > 0) break;
    }
    if (own[i]) {
        if (film_file(film, &fid)) return -1;
        for (i = 100; i < 104; i++) errs += apply_word(0x278b70 + i * 0x134 + 0x58, 791, fid, "tutorial");
    } else {
        if (ext_at(GAME_LBA + *W(FILE_TABLE + OPTIONS_FILM * 12))) return 0;
        if (!(other = slurp("launcher/preview/movie.txt", 0))) return -1;
        other[strcspn(other, "\r\n")] = 0;
        errs = film_file(other, &fid);
        free(other);
        if (errs) return -1;
    }
    return errs + apply_word(0x1c57dc, 0x24040000 | OPTIONS_FILM, 0x34040000 | fid, "options film") ? -1 : 0;
}

/* An added song whose notes play every sound has no music file and keeps the number its record came with, one of an EMPRESS song's.
 * It is never started, but the game waits for it before the song: without that song's files, TUTORIAL's stands in. */
#define TUTORIAL_MUSIC 1054
static void music_there(void)
{
    for (u32 k = 0; k < sdb->n_new; k++) {
        u8 *music = all_recs + k * 0x134 + 0xec;
        u32 file = music[0] | music[1] << 8;
        if (file < 56 || file >= FID0 || ext_at((file < C_FILES ? GAME_LBA : C_LBA) + *W(FILE_TABLE + file * 12))) continue;
        logf_("%s: no music file, and %u is not there: %u\n", slot_dir[k], file, TUTORIAL_MUSIC);
        put(music, 0, 2, TUTORIAL_MUSIC);
    }
}

/* its play screen (sirius_party_play.py, resort_story_play.py; party_play.c); without it the songs are played with the player's own frame */
static int party_play_files(struct party *p)
{
    char path[56];
    const int all = 2 + (p->story_mode ? 2 : PARTY_EVENTS);
    u32 sec, size, at, file[2 + PARTY_EVENTS][2] = { { 0 } };
    for (int i = 0; i < all; i++) {
        if (i < 2) snprintf(path, sizeof path, "skins/menus/%s/partyframe%d%s.if", LOOK_DIR[menu_look], i, mods_on("blacklane") ? "_black" : "");
        else snprintf(path, sizeof path, "%s", look_file("partyplay%d.if", i - 2));
        if (fsize(path) <= 0) { logf_("party mode: its play screen is not made\n"); return 0; }
        if (!(at = vfile(path, &sec, &size, "party mode"))) return -1;
        file[i][0] = at - DATA1_LBA; file[i][1] = sec;
    }
    memcpy(p->frame, file, sizeof p->frame);
    memcpy(p->stage_file, file + 2, sizeof p->stage_file);
    return 0;
}

/* the lists' music and the sounds of a choice in PARALLEL ROTATION (sirius_sounds.py, arcade_voices.py; runtime: event.c) */
static int event_sounds(void)
{
    char path[48];
    if (!sdb->event) return 0;
    for (int i = home ? 0 : EVENT_FRAMES; i <= EVENT_FRAMES; i++) {
        snprintf(path, sizeof path, "%s", look_file(i < EVENT_FRAMES ? "event%d.snd" : "course.snd", i));
        if (fsize(path) > 0 && sound_file(sdb->event->music[i], path, "events")) return -1;
    }
    for (int i = 0; voice_fixed() && i < EVENT_FRAMES; i++) sdb->event->decide[i] = i < EVENT_FRAMES - 1 ? decide_voice[i] : OPENING_DECIDE;
    return 0;
}

/* PARTY MODE's screens (sirius_party.py, runtime: party_screens.c) STORY's (resort_story.py, story_screens.c) or STEP UP's (lincle_stepup.py, stepup_screens.c), all or none */
static int party_files(void)
{
    char path[48];
    u32 sec, size, at, file[STORY_FILES][2] = { { 0 } };
    if (!home || !sdb->event) return 0;
    const u32 mode = sdb->event->party.story_mode;
    const int all = mode == MODE_STEPUP ? STEPUP_FILES : mode ? STORY_FILES : PARTY_FILES;
    for (int i = 0; i < all; i++) {
        snprintf(path, sizeof path, "%s", look_file("party%d.if", i));
        if (fsize(path) <= 0) { logf_("party mode: its screens are not made\n"); return 0; }
        if (!(at = vfile(path, &sec, &size, "party mode"))) return -1;
        file[i][0] = at - DATA1_LBA; file[i][1] = sec;
    }
    memcpy(sdb->event->party.file, file, sizeof file);
    if (fsize(look_file("2party.if", 0)) > 0) {
        if (!(at = vfile(look_file("2party.if", 0), &sec, &size, "party mode"))) return -1;
        sdb->event->party.result[0] = at - DATA1_LBA; sdb->event->party.result[1] = sec;
    }
    for (int i = 0; i < PARTY_MUSIC; i++) {
        snprintf(path, sizeof path, "%s", look_file("party%d.snd", i));
        if (fsize(path) > 0 && sound_file(sdb->event->party.music[i], path, "party mode")) return -1;
    }
    for (int i = 0; mode && i < 1 + 2 * STORY_TALES; i++) {
        snprintf(path, sizeof path, "%s", look_file("story%d.snd", i));
        if (fsize(path) > 0 && sound_file(sdb->event->party.effects[i], path, "story")) return -1;
    }
    return mode == MODE_STEPUP ? 0 : party_play_files(&sdb->event->party);
}

#include "modes.h"
#include "rivals.h"
/* LINCLE KINGDOM's screens and fights (lincle_kingdom.py, runtime: kingdom_screens.c, kingdom_play.c): all of them or none */
static int kingdom_files(void)
{
    char path[48];
    u32 sec, size, at, file[KINGDOM_FILES][2];
    if (home_game != GAME_LINCLE || !sdb->event || !sdb->event->kingdom) return 0;
    for (int i = 0; i < KINGDOM_FILES; i++) {
        snprintf(path, sizeof path, "%s", look_file("kingdom%d.if", i));
        if (fsize(path) <= 0) { logf_("kingdom: its screens are not made\n"); return 0; }
        if (!(at = vfile(path, &sec, &size, "kingdom"))) return -1;
        file[i][0] = at - DATA1_LBA; file[i][1] = sec;
    }
    memcpy(sdb->event->kingdom->file, file, sizeof file);
    return 0;
}

/* Lincle's Qpros (lincle_qpro.py, runtime: qpro.c) */
#define QPRO_SONG 19046                         /* RUSH! PRINCESS GLASS OVER-KNEE!, for an outfit */
static const u16 qpro_stars[QPRO_STARS] = { 19001, 19014, 19066 };     /* for the superstar's parts (shop.c): Snake Stick, SA.YO.NA.RA. SUPER STAR, Trust -MATERIAL ver- */
static int qpro_files(void)
{
    char path[64], whole[256];
    u32 sec, size, read;
    struct qpro *q;
    FILE *f;
    if (home_game != GAME_LINCLE || !sdb->event || fsize(look_file("qpro.bin", 0)) <= 0) return 0;
    if (!(q = tab_alloc(sizeof *q))) return -1;
    for (int i = 0; i < QPRO_FIGURES; i++) {
        snprintf(path, sizeof path, "%s", look_file("qpro%d.if", i + 1));
        u32 at = vfile(path, &sec, &size, "qpro");
        if (!at) return -1;
        q->file[i][0] = at - DATA1_LBA; q->file[i][1] = sec;
    }
    for (int i = 0; i < 3; i++) {
        static const char *const names[] = { "dellar.if", "qproscreen.if", "shop.if" };
        snprintf(path, sizeof path, "%s", look_file(names[i], 0));
        if (fsize(path) <= 0) continue;
        u32 at = vfile(path, &sec, &size, "qpro"), *file = i == 2 ? q->shop : i ? q->screen : q->dellar;
        if (!at) return -1;
        file[0] = at - DATA1_LBA; file[1] = sec;
    }
    if (!q->shop[1]) q->screen[1] = 0;
    q->song = event_key_of(QPRO_SONG);
    for (int i = 0; i < QPRO_STARS; i++) q->star[i] = event_key_of(qpro_stars[i]);
    snprintf(path, sizeof path, "%s", look_file("qpro.bin", 0));
    snprintf(whole, sizeof whole, "%s%s", DEV, path);
    if (!(f = fopen(whole, "rb"))) return -1;
    read = fread(q->there, 1, sizeof q->there, f);
    fclose(f);
    if (read != sizeof q->there || !(q->parts = vfile(path, &sec, &size, "qpro"))) return -1;
    snprintf(path, sizeof path, "%s", look_file("shop.bin", 0));
    if (q->shop[1] && fsize(path) > 0 && !(q->views = vfile(path, &sec, &size, "qpro"))) return -1;
    sdb->event->qpro = q;
    return 0;
}

/* what SIRIUS PS2 shows when something was won (sirius_popups.py, popup.c) */
static int popup_files(void)
{
    char path[48];
    u32 sec, size, at;
    if (!home || !sdb->event) return 0;
    for (int i = 0; i < POPUPS; i++) {
        snprintf(path, sizeof path, "skins/popups/popup%d.if", i);
        if (fsize(path) <= 0) continue;
        if (!(at = vfile(path, &sec, &size, "popups"))) return -1;
        sdb->event->popup[i][0] = at - DATA1_LBA; sdb->event->popup[i][1] = sec;
    }
    return 0;
}

/* The arcade's pictures behind the result that reached a stage more (stage_result.c, BEHIND_*). Resort Anthem's are its songs' pop-ups, Lincle's are in its gallery */
static int behind_files(void)
{
    static const u8 resort[BEHIND_FILES] = { 22, 0, 21 };         /* of event_songs: 18032, 18051 */
    static const u8 lincle[BEHIND_FILES] = { 5, 3, 4, 2 };        /* DIAVOLO, the guardian, SHADE, a boss (lincle_gallery.py SECRETS) */
    struct event *e = sdb->event;
    char path[48];
    u32 sec, size, at;
    if (!home || !e) return 0;
    for (int i = 0; i < BEHIND_FILES; i++) {
        if (home_game == GAME_LINCLE) memcpy(e->behind[i], e->gallery[lincle[i]], sizeof e->behind[i]);
        if (home_game == GAME_RESORT && resort[i]) memcpy(e->behind[i], e->popup[HOME_SONGS + resort[i]], sizeof e->behind[i]);
        if (home_game != GAME_SIRIUS) continue;
        snprintf(path, sizeof path, "%s", look_file("behind%d.if", i));
        if (fsize(path) <= 0) continue;
        if (!(at = vfile(path, &sec, &size, "result"))) return -1;
        e->behind[i][0] = at - DATA1_LBA; e->behind[i][1] = sec;
    }
    return 0;
}

/* the icon of SIRIUS PS2's own save (sirius_icon.py), in place of EMPRESS's, which the program holds */
static int save_icon(void)
{
    int len, errs;
    char *file = home ? slurp(look_file("save.ico", 0), &len) : 0;
    u32 at = file && len <= 0xffff ? ((u32)tab_alloc(len + 48) + 63) & ~63u : 0;       /* the card's driver wants it aligned */
    if (at < RES_LO) { free(file); return 0; }
    memcpy((void *)at, file, len); free(file);
    errs = apply_word(0x1d7984, 0x3402dabc, 0x34020000 | len, "save icon") | apply_word(0x1d7990, 0x3c020027, 0x3c020000 | (at + 0x8000) >> 16, "save icon") |
           apply_word(0x1d7998, 0x2442a900, 0x24420000 | (at & 0xffff), "save icon");
    return errs ? -1 : 0;
}

static int read_previews(void)
{
    char *b = slurp("previews/previews.txt", 0), *p = b, *l, key[112], rel[80];
    u32 rows = FIRST + sdb->n_new, first, n, len, sec, size, at, found = 0;
    u16 *hash;
    sdb->preview_version = 0; sdb->preview = 0;
    if (!b) return 0;
    if (rows > PV_HASH / 2) { free(b); logf_("previews: off, more than %d songs\n", PV_HASH / 2); return 0; }
    if (!(hash = song_hash()) || !(sdb->preview = tab_alloc(rows * 8))) {
        free(b); free(hash); logf_("previews: block full\n"); return -1;
    }
    memset(sdb->preview, 0, rows * 8);
    while ((l = line(&p))) {
        if (sscanf(l, "%111s %79s %u %u %u", key, rel, &first, &n, &len) != 5 || strncmp(rel, "previews/", 9) || strstr(rel, "..")) continue;
        u32 row = song_find(hash, key);
        if (row == ~0u || !(at = vfile(rel, &sec, &size, "previews")) || !n || n > 0xffff || !len || len > 0xffff || first + n > sec) continue;
        sdb->preview[row * 2] = at - FILE_LBA0 + first; sdb->preview[row * 2 + 1] = n | len << 16;
        found++;
    }
    free(b); free(hash);
    sdb->preview_version = PREVIEW_VERSION;
    logf_("previews: %u songs\n", found);
    return 0;
}

static void resolve_variants(void)
{
    int i, j;
    for (i = 0; i < n_varq; i++) {
        for (j = 0; j < (int)sdb->n_new; j++) if (!strcmp(slot_dir[j], varq[i].main)) break;
        if (j == (int)sdb->n_new) { logf_("%s: variant of %s, which is not loaded\n", slot_dir[varq[i].k], varq[i].main); continue; }
        sdb->var_main[varq[i].k] = j;
        sdb->vars[sdb->nvar].main = j; sdb->vars[sdb->nvar].var = varq[i].k;
        sdb->vars[sdb->nvar].how = varq[i].how; sdb->vars[sdb->nvar].pct = varq[i].pct;
        sdb->nvar++;
        logf_("%s: variant of %s\n", slot_dir[varq[i].k], varq[i].main);
    }
}

/* Native normal container header: metadata pair, then up to32 texture pairs.
 * Only measure; source data and assets are never changed. */
static void asset_measure(const char *path,u32 *raw,u32 *packed)
{
    lm_entry *meta=lm_find(path,0);
    if(meta && meta->measured){if(meta->raw>*raw)*raw=meta->raw;if(meta->packed>*packed)*packed=meta->packed;lm_measure_hits++;return;}
    u32 local_raw=0,local_packed=0;
    char host[224];FILE *f;u8 head[8];u32 pairs[66],i,n,total;
    snprintf(host,sizeof host,"%s%s",DEV,path);
    if(!(f=fopen(host,"rb")))return;
    if(fread(head,1,8,f)!=8)goto done;
    n=head[2]|head[3]<<8;
    if(n>32 || head[4] || head[5] || fread(pairs,8,n+1,f)!=n+1)goto done;
    total=0;
    for(i=0;i<=n;i++) {
        if(pairs[i*2]>0x2000000u-total)goto done;
        total+=pairs[i*2];
    }
    local_raw=total;
    if(total>*raw)*raw=total;
    /* Large normal imports use the bounded queue reader. Their packed size
     * is no longer a whole-file workspace requirement. Small containers
     * keep the original CD-buffer path and still contribute to its budget. */
    if(total<=0x700000) {
        long bytes=fsize(path);if(bytes<0)goto done;total=bytes;local_packed=total;
        if(total>*packed)*packed=total;
    }
    if((meta=lm_find(path,1))){meta->raw=local_raw;meta->packed=local_packed;meta->measured=1;}
 done:fclose(f);
}

static int native_asset_plans(void)
{
    for(u32 id=0;id<E16_RESOURCE_SONGS;id++)if(native_files[id]) {
        u8 *rec=(u8 *)(0x278b70+id*0x134);u32 bank=0,raw=0,packed=0;
        for(u32 at=0xe8;at<0x108;at+=8)for(u32 j=0;j<2;j++){
            u32 fid=*(u16 *)(rec+at+j*2);if(fid==65535)continue;if(fid>=FID0)return -1;
            u32 n=*W(0x23c2f0+fid*12+8);if(n>bank)bank=n;
        }
        for(u32 at=0x64;at<0x74;at+=2){
            u32 fid=*(u16 *)(rec+at);if(fid==65535)continue;if(fid>=DATA1_N)return -1;
            u32 lba=DATA1_LBA+*W(DATA1_TAB+fid*16+4);const ext_t *e=ext_mod_at(lba);
            if(!e)return -1;asset_measure((char *)(RES_LO+e->path)+strlen(DEV),&raw,&packed);
        }
        u32 plan=0;
        if(rec[0xbd]&&bank){if(bank>0x1fff800u)return -1;u32 n=(bank+2047)&~2047u;if(n<ASSET_WORKSPACE_FLOOR)n=ASSET_WORKSPACE_FLOOR;plan=ASSET_WORKSPACE_ABSOLUTE|n;}
        else if(raw>0x700000){u32 n=bank>packed?bank:packed;n=(n+2047)&~2047u;if(n<0x608000)n=0x608000;if(n<0x708000)plan=0x708000-n;}
        ((u32 *)asset_mem[1])[id]=plan;
        if(plan)logf_("native %u: asset plan %x, bank %u, BGA raw %u\n",id,plan,bank,raw);
    }
    return 0;
}

static int add_song(const song_t *sg, int fold)
{
    static char fpath[64][160];                   /* this song's files (same path = same file id) */
    static int fno[64];
    char base[128], path[200], *b, *p, *l;
    int k = sdb->n_new, errs = 0, nf = 0, identity = -1, sq_first = n_sq;
    u32 bga_raw=0,bga_packed=0,max_bank=0;
    u8 *rec = all_recs + k * 0x134, *t;
    snprintf(base, sizeof base, "songs/%s/%s/", styles[sg->style].dir, sg->dir);
    snprintf(path, sizeof path, "%ssong.txt", base);
    if (!(b = slurp(path, 0))) { logf_("%s: cannot read %s\n", sg->dir, path); return -1; }
    p = b;
    while ((l = line(&p))) {
        char *q;
        int cat;
        if (!strncmp(l, "catalog ", 8)) {         /* the song's own identity lines (converted songs): no catalog/charts.txt edit */
            if (catalog_line(l + 8, 1)) { logf_("%s: bad catalog line\n", sg->dir); errs++; }
            continue;
        }
        cat = catalog_from_line(l);
        if (cat>=0) identity=cat;
        if (!strncmp(l, "record ", 7)) {
            int n;
            snprintf(path, sizeof path, "%s%s", base, l + 7);
            if (!(t = (u8 *)slurp(path, &n)) || n != 0x134) { logf_("%s: bad record\n", sg->dir); errs++; free(t); break; }
            memcpy(rec, t, 0x134);
            free(t);
        } else if (l[0] == 'F' && l[1] == ' ') {
            u32 field = strtoul(l + 2, &q, 16), bytes = strtoul(q, &q, 10), sec, size, at;
            char *q2;
            int j;
            while (*q == ' ') q++;
            song_path(path, sizeof path, base, q);
            for (j = 0; j < nf; j++)                /* the same file in several fields = one file id */
                if (!strcmp(fpath[j], path)) break;
            if (j == nf) {
                if (nf == 64) { logf_("%s: too many files\n", sg->dir); errs++; continue; }
                if (grow((void **)&fids, &cap_fid, n_fid, sizeof *fids)) return -1;
                if ((q = strchr(path, '#'))) {        /* a member of a song pack (song_pack.py): <file>#<sector>+<size> */
                    u32 m = strtoul(q + 1, &q2, 10), msize = *q2 == '+' ? strtoul(q2 + 1, 0, 10) : 0;
                    *q = 0;
                    at = vfile(path, &sec, &size, sg->dir);
                    *q = '#';
                    if (!at) { errs++; continue; }
                    if (!msize || m + SECTORS(msize) > sec) { logf_("%s: bad pack member %s\n", sg->dir, path); errs++; continue; }
                    at += m; size = msize;
                } else if (!(at = vfile(path, &sec, &size, sg->dir))) { errs++; continue; }
                fids[n_fid][0] = at - C_LBA;
                fids[n_fid][1] = size;
                strncpy(fpath[nf], path, sizeof fpath[0] - 1);
                fno[nf++] = n_fid++;
            }
            put(rec, field, bytes, FID0 + fno[j]);
            if(field>=0xe8 && field<0x108 && ((field-0xe8)&7)<4 && fids[fno[j]][1]>max_bank)
                max_bank=fids[fno[j]][1];
        } else if (!strncmp(l, "card ", 5)) {
            u32 idx;
            song_path(path, sizeof path, base, l + 5);
            if (!(idx = d1_add(path, sg->dir))) { logf_("%s: cannot add card %s\n", sg->dir, l + 5); errs++; continue; }
            /* the template's own card container is named again in its other container slots (every EMPRESS
             * record has +0x9a == +0x94, the first overlay pair: the stage intro draws the title from it), so
             * those follow the song's card too; otherwise the intro draws from the template song's container,
             * which is not loaded (no title, genre or artist at the start) */
            { u32 was = rec[0x94] | rec[0x95] << 8;
              if (was && was != 0xfffe && was < DATA1_N) d1_place(rec, was, idx); }
            put(rec, 0x94, 4, idx);
            d1_place(rec, 0xfffe, idx);
        } else if (l[0] == 'D' && l[1] == ' ') {
            u32 n = strtoul(l + 2, &q, 10), idx;
            while (*q == ' ') q++;
            song_path(path, sizeof path, base, q);
            if (n > 0xfd) { logf_("%s: D %u is above 253\n", sg->dir, n); errs++; continue; }
            if (!(idx = d1_add(path, sg->dir))) { logf_("%s: cannot add %s\n", sg->dir, q); errs++; continue; }
            d1_place(rec, 0xff00 + n, idx);
            asset_measure(path,&bga_raw,&bga_packed);
        } else if (!strncmp(l, "variant ", 8)) {
            char how[16] = "";
            varq_t *v = &varq[n_varq];
            if (n_varq == MAXVAR) { logf_("%s: more than %d variants\n", sg->dir, MAXVAR); errs++; continue; }
            v->pct = 0;
            if (sscanf(l + 8, "%111s %15s %d", v->main, how, &v->pct) < 2) { logf_("%s: bad variant line\n", sg->dir); errs++; continue; }
            v->how = !strcmp(how, "ccw") ? VAR_CCW : !strcmp(how, "cw") ? VAR_CW : VAR_SELECT;
            v->k = k;
            n_varq++;
            fold = NOFOLD;                          /* a variant is in no folder */
        } else if (l[0] == 'S' && l[1] == ' ') {
            u32 cont = strtoul(l + 2, &q, 16), field = strtoul(q, &q, 16);
            while (*q == ' ') q++;
            song_path(path, sizeof path, base, q);           /* "/holds/x.spr": one set shared by every song */
            hold_lanes(path, sizeof path, cont);
            if (cont >= SPR_CONT && cont < SPR_CONT + NSPR) {     /* title sprites: bank, loaded in-game */
                if (spr_bank_add(cont - SPR_CONT, k, path)) errs++;
                put(rec, field, 4, 0);
            } else {
                sq_t *s = sq_new();
                if (!s) return -1;
                s->cont = cont;
                s->dst = (u32 *)(rec + field);
                s->set = k + 1;                   /* one song's sprites for one container: shared as a whole run */
                snprintf(s->path, sizeof s->path, "%s", path);
            }
        }
    }
    free(b);
    if (sq_dedupe_song(sq_first)) return -1;
    if (identity<0) {
        snprintf(path,sizeof path,"custom/%s",sg->dir);
        identity=catalog_find(path,0);
    }
    if (identity<0) {logf_("%s: source missing from identity catalog\n",sg->dir);errs++;}
    catalog_rows[FIRST+k]=identity;
    if(rec[0xbd] && max_bank) {
        /* The native big preset reservesD08000 even for a bank only a few
         * sectors beyond708000. Size from ALL SP/DP/difficulty WVB references;
         * retain the ordinary floor for native scratch/fixed-offset users. */
        if(max_bank>0x1fff800u) {
            logf_("%s: bank exceeds EE workspace bounds\n",sg->dir);errs++;
        } else {
            u32 needed=(max_bank+0x7ff)&~0x7ffu;
            if(needed<ASSET_WORKSPACE_FLOOR)needed=ASSET_WORKSPACE_FLOOR;
            ((u32 *)asset_mem[1])[FIRST+k]=ASSET_WORKSPACE_ABSOLUTE|needed;
            logf_("%s: large-bank workspace %u KB for %u bytes\n",sg->dir,needed>>10,max_bank);
        }
    } else if(bga_raw>0x700000 && !rec[0xbd]) {
        u32 needed=max_bank>bga_packed?max_bank:bga_packed;
        needed=(needed+0x7ff)&~0x7ffu;
        if(needed<0x608000)needed=0x608000;
        if(needed<0x708000) {
            ((u32 *)asset_mem[1])[FIRST+k]=0x708000-needed;
            logf_("%s: large BGA %u KB, native workspace trim %u KB\n",sg->dir,bga_raw>>10,(0x708000-needed)>>10);
        }
    }
    snprintf(slot_dir[k], sizeof slot_dir[0], "%s/%s", styles[sg->style].dir, sg->dir);
    sdb->slot_fold[k] = fold;
    if (fold != NOFOLD && sdb->fold_n[fold] < 255) sdb->fold_n[fold]++;
    sdb->n_new++;
    return errs ? -1 : 0;
}

/* sprites queued per container -> one grown container each, at virtual sectors.
 *
 * Shared runs: a song's sprites for one container (its S lines, in order) form a run. A run whose
 * sprite files are byte for byte those of an earlier run in the same container takes that run's
 * handles instead of adding copies: every converted arcade song carries the same 37 hold sprites, and
 * the holds runtime finds them as a consecutive run ending at the handle in the song's record (so a
 * run is shared only whole, never sprite by sprite). Without this the note containers grew by 37
 * sprites per song, which a full omnimix could not hold. */
static u32 sq_hash(const u8 *p, int n)
{
    u32 h = 2166136261u;
    while (n--) h = (h ^ *p++) * 16777619u;
    return h;
}

static int sq_same_run(int a, int b, int n)
{
    int k;
    for (k = 0; k < n; k++) {
        const sq_t *x = &sq[a + k], *y = &sq[b + k];
        if (x->cont != y->cont) return 0;
        if (x->len != y->len || x->hash != y->hash || memcmp(x->buf, y->buf, x->len)) return 0;
    }
    return 1;
}

/* marks each queued sprite of a run identical to an earlier kept run with .from = the matching sprite;
 * returns how many were marked (or -1). .buf, .len and .hash must be set. */
static int sq_share_runs(void)
{
    int i, j, shared = 0;
    int *kept = malloc(n_sq * sizeof(int) * 2 + sizeof(int)), nk = 0, r;
    if (!kept) { logf_("out of memory (sprites)\n"); return -1; }
    for (i = 0; i < n_sq; i++) sq[i].from = -1;
    for (i = 0; i < n_sq; ) {
        int n = 1;
        while (i + n < n_sq && sq[i].set && sq[i + n].set == sq[i].set && sq[i + n].cont == sq[i].cont) n++;
        if (sq[i].set) {                          /* compared with the kept runs only: a handful */
            for (r = 0; r < nk; r++)
                if (kept[2 * r + 1] == n && sq_same_run(kept[2 * r], i, n)) break;
            if (r < nk) {
                for (j = 0; j < n; j++) sq[i + j].from = kept[2 * r] + j;
                shared += n;
            } else { kept[2 * nk] = i; kept[2 * nk + 1] = n; nk++; }
        }
        i += n;
    }
    free(kept);
    return shared;
}

/* the container of this extent (from DATA1, sectors) with these sprites added; its size in KB */
static int container_add(u32 *file, int cont, spr_t *s, int n)
{
    int len, outlen;
    u32 lba = DATA1_LBA + file[0], sec, size, at;
    const ext_t *e = ext_at(lba);
    u8 *data, *out;
    char err[96], rel[64], tag[16];
    if (!e || e->lba != lba) { logf_("container #%d: no file at %d\n", cont, lba); return -1; }
    if (!(data = (u8 *)slurp((char *)(RES_LO + e->path) + strlen(DEV), &len))) { logf_("container #%d: cannot read\n", cont); return -1; }
    out = cont_add(data, len, cont, s, n, &outlen, err, sizeof err);
    free(data);
    if (!out) { logf_("container #%d: %s\n", cont, err); return -1; }
    snprintf(tag, sizeof tag, "d%04d", cont);
    n = cache_publish(rel, sizeof rel, tag, out, outlen, 0);
    free(out);
    if (n || !(at = vfile(rel, &sec, &size, rel))) return -1;
    file[0] = at - DATA1_LBA; file[1] = sec;
    return outlen >> 10;
}

/* Resort Anthem's other song selects (badges_build) show the same folders: the same sprites with the same numbers */
static int selects_add(spr_t *s, int n)
{
    const u32 first = s[0].handle;
    if (home_game != GAME_RESORT || !sdb->event) return 0;
    for (int i = 0; i < EVENT_FRAMES + STORY_TALES; i++) {
        u32 *file = i < EVENT_FRAMES ? sdb->event->select[i] : sdb->event->party.select[i - EVENT_FRAMES];
        if (file[1] && (container_add(file, 303, s, n) < 0 || s[0].handle != first)) { logf_("song select %d: folder names not added\n", i); return -1; }
    }
    return 0;
}

/* and Lincle's other FULL COMBOs with the charge notes, as the container that they stand in for */
static int combos_add(int cont, spr_t *s, int n)
{
    const u32 first = s[0].handle;
    if (home_game != GAME_LINCLE || !sdb->event) return 0;
    for (int i = 0; i < LINCLE_COMBOS; i++) {
        u32 *file = sdb->event->combo[i][cont == 146];
        if (file[1] && (container_add(file, cont, s, n) < 0 || s[0].handle != first)) { logf_("FULL COMBO %d: charge notes not added\n", i + 2); return -1; }
    }
    return 0;
}

static int build_containers(void)
{
    int *done = calloc(n_sq, sizeof(int)), *idx = malloc(n_sq * sizeof(int)), i, j, errs = 0, shared = 0;
    spr_t *s = malloc(n_sq * sizeof(spr_t));
    if (!done || !idx || !s) { logf_("out of memory (sprites)\n"); return -1; }
    for (i = 0; i < n_sq; i++) {
        if (!sq[i].buf && !(sq[i].buf = spr_file(sq[i].path, &sq[i].s, &sq[i].len))) {
            logf_("bad sprite %s\n", sq[i].path); return -1;
        }
        sq[i].hash = sq_hash(sq[i].buf, sq[i].len);
    }
    if ((shared = sq_share_runs()) < 0) { free(done); free(idx); free(s); return -1; }
    for (i = 0; i < n_sq; i++) {
        int n = 0, size;
        if (done[i]) continue;
        for (j = i; j < n_sq; j++)                      /* those of other colours: another turn */
            if (!done[j] && sq[j].cont == sq[i].cont && same_colours(&sq[j].s, &sq[i].s)) {
                done[j] = 1;
                if (sq[j].from < 0) { s[n] = sq[j].s; idx[n++] = j; }
            }
        if (!n) continue;
        logf_("container #%d: packing %d sprites...\n", sq[i].cont, n);
        lpl_stage(5);
        progress(60 + 35 * i / n_sq, "title graphics");
        if ((size = container_add((u32 *)(DATA1_TAB + sq[i].cont * 16) + 1, sq[i].cont, s, n)) < 0) { errs++; continue; }
        for (j = 0; j < n; j++) { sq[idx[j]].s.handle = s[j].handle; *sq[idx[j]].dst = s[j].handle; }
        logf_("container #%d: +%d sprites, %d KB\n", sq[i].cont, n, size);
        if (sq[i].cont == 303 && selects_add(s, n)) errs++;
        if ((sq[i].cont == 109 || sq[i].cont == 146) && combos_add(sq[i].cont, s, n)) errs++;
    }
    for (i = 0; i < n_sq; i++)                       /* shared runs: the first run's handles, in order */
        if (sq[i].from >= 0) *sq[i].dst = sq[sq[i].from].s.handle;
    for (i = 0; i < n_alias; i++) *sq_alias[i].dst = sq[sq_alias[i].from].s.handle;
    shared += n_alias;
    if (shared) logf_("containers: %d sprites shared with identical earlier runs\n", shared);
    for (i = 0; i < n_sq; i++) free(sq[i].buf);
    free(done); free(idx); free(s);
    return errs ? -1 : 0;
}

/* our music-select folders: menu order, per-folder tables (bar sprite, label, caption, voice) as NFTAB-entry copies
 * with the 10 reading sites repointed, labels / captions queued as sprites */
static const u32 TAB_SITES[][5] = {               /* table, lui va, lui word, addiu va, addiu word */
    { 0x25f050, 0x1dd17c, 0x3c040026, 0x1dd180, 0x2484f050 }, { 0x25f050, 0x1dd580, 0x3c030026, 0x1dd588, 0x2463f050 },
    { 0x25f050, 0x1df294, 0x3c030026, 0x1df29c, 0x2463f050 }, { 0x25f050, 0x1df46c, 0x3c030026, 0x1df474, 0x2463f050 },
    { 0x25f140, 0x1dd110, 0x3c040026, 0x1dd120, 0x2484f140 }, { 0x25f140, 0x1dd520, 0x3c040026, 0x1dd530, 0x2484f140 },
    { 0x25f140, 0x1df234, 0x3c030026, 0x1df23c, 0x2463f140 }, { 0x25f140, 0x1df414, 0x3c020026, 0x1df41c, 0x2442f140 },
    { 0x25d6f0, 0x190ca4, 0x3c020026, 0x190ca8, 0x2442d6f0 }, { 0x25d590, 0x18cfc0, 0x3c030026, 0x18cfc4, 0x2463d590 } };

/* a folder's name on its bar or beside it: the style's own picture, or the arcade's (sirius_names.py) */
static void folder_name(char *path, u32 size, const style_t *s, const char *own, const char *kind)
{
    snprintf(path, size, "skins/menus/%s/%s_%s.spr", LOOK_DIR[menu_look], plain_dir(s->dir), kind);
    if (!look_any() || fsize(path) <= 0) snprintf(path, size, "songs/%s/%s", s->dir, own);
}

/* A PS2 game's FAILED, as its arcade has it: its row and name are in song select's container (sirius_menus.py FAILED) */
#define NO_CLEAR_FOLDER 36
#define FAILED_BAR 28
#define FAILED_TITLE 29

/* SORT BY STYLE's row and title (tools/release/arcade_style.py), or the look's own (resort_names.py) */
#define STYLE_ROW 56                            /* style_sort.c */
static int sort_art(char *path, u32 size, int title)
{
    const char *name = title ? "sort_style_title.spr" : "sort_style_bar.spr";
    snprintf(path, size, "%s", look_file(name, 0));
    if (!look_any() || fsize(path) <= 0) snprintf(path, size, "songs/%s", name);
    return fsize(path) > 0;
}

static int folders(void)
{
    static const u32 tabs[4] = { 0x25f050, 0x25f140, 0x25d6f0, 0x25d590 };   /* bar, label, caption, voice */
    char sort[2][64];
    u32 *t[4], i, k, errs = 0, seq[96], n = 0, have1 = 0, failed = home_game != 0;
    for (k = 0; k < 4; k++) {
        t[k] = tab_alloc(NFTAB * 4);
        if (!t[k]) { logf_("block full (folder tables)\n"); return -1; }
        memcpy(t[k], (void *)tabs[k], 60 * 4);
        for (i = 60; i < NFTAB; i++) t[k][i] = k == 1 ? 0xffffffffu : 0;
    }
    /* menu order: ALL, then the styles' folders in styles.txt order, then the game's LEVEL.. folders;
       OLD VERSION (2) is left out (the runtime also hides it), and EMPRESS (1) when it is switched off */
    if (home && sdb->event && sdb->event->rotation) t[0][0x2a] = 303u << 16 | EVENT_BAR;
    seq[n++] = 0;
    for (i = 0; i < (u32)n_styles; i++) {
        style_t *s = &styles[i];
        if (s->game == 1 && !have1) { have1 = 1; if (s->on) seq[n++] = 1; }
        if (s->fold == NOFOLD) continue;
        if (s->fold == FAILED_FOLDER - FOLD0) failed = 0;
        seq[n++] = FOLD0 + s->fold;
        k = FOLD0 + s->fold;
        t[0][k] = s->bar ? (u32)s->bar : 0x1c;               /* VERSION bar */
        t[3][k] = s->voice ? (u32)s->voice : s->avoice ? (u32)s->avoice : voice_fixed() ? VOICE_SILENT : t[3][1];  /* else the EMPRESS folder's */
        t[2][k] = t[2][1];                                    /* caption: EMPRESS's until replaced */
        if (s->label[0]) {
            sq_t *q = sq_new();
            if (!q) return -1;
            q->cont = 0; q->dst = &t[1][k];
            folder_name(q->path, sizeof q->path, s, s->label, "label");
        }
        if (s->caption[0]) {
            sq_t *q = sq_new();
            if (!q) return -1;
            q->cont = 303; q->dst = &t[2][k];
            folder_name(q->path, sizeof q->path, s, s->caption, "caption");
        }
    }
    for (i = 0; !have1 && i < (u32)n_songs; i++) if (songs[i].id >= 0) { have1 = 1; seq[n++] = 1; }     /* no style of its own, but songs */
    skin->home_folder = 0;
    for (i = 0; home && i < (u32)n_styles; i++)
        if (!strcmp(styles[i].dir, home->style) && styles[i].fold != NOFOLD && sdb->fold_n[styles[i].fold]) skin->home_folder = FOLD0 + styles[i].fold;
    for (i = 3; i < 0x2c; i++) {
        if ((!home && OMNIMIX_RIVAL) || i < 0x27 || i > 0x29) seq[n++] = i;      /* those three set a score against a rival's */
        if (i == NO_CLEAR_FOLDER && failed) seq[n++] = FAILED_FOLDER;
    }
    if (failed) {
        t[0][FAILED_FOLDER] = 303u << 16 | FAILED_BAR;
        t[1][FAILED_FOLDER] = 0xffffffffu;
        t[2][FAILED_FOLDER] = 303u << 16 | FAILED_TITLE;
        t[3][FAILED_FOLDER] = failed_voice ? (u32)failed_voice : VOICE_SILENT;
        sdb->fold_n[FAILED_FOLDER - FOLD0] = 1;
    }
    sdb->style_sort = sort_art(sort[0], sizeof *sort, 0) && sort_art(sort[1], sizeof *sort, 1);
    for (k = 0; sdb->style_sort && k < 2; k++) {
        sq_t *q = sq_new();
        if (!q) return -1;
        q->cont = k ? 303 : 0; q->dst = &t[k * 2][STYLE_ROW];
        strcpy(q->path, sort[k]);
        t[3][STYLE_ROW] = VOICE_SILENT;
    }
    memset(sdb->next, 0xff, sizeof sdb->next);
    for (i = 0; i + 1 < n; i++) sdb->next[seq[i]] = seq[i + 1];
    for (i = 0; i < sizeof TAB_SITES / sizeof TAB_SITES[0]; i++) {
        u32 a = (u32)t[TAB_SITES[i][0] == 0x25f050 ? 0 : TAB_SITES[i][0] == 0x25f140 ? 1 : TAB_SITES[i][0] == 0x25d6f0 ? 2 : 3];
        if (apply_word(TAB_SITES[i][1], TAB_SITES[i][2], (TAB_SITES[i][2] & 0xffff0000) | ((a + 0x8000) >> 16), "folders"))
            errs++;
        if (apply_word(TAB_SITES[i][3], TAB_SITES[i][4], (TAB_SITES[i][4] & 0xffff0000) | (a & 0xffff), "folders"))
            errs++;
    }
    logf_("folders: %d in the menu\n", (int)n);
    return errs ? -1 : 0;
}

/* Generated indexes retain potential fallbacks; evaluate their small coverage
 * masks only after cfg_load and folder selection, before resident allocations. */
static u8 release_covered[MAXSONG];
static int release_row_filter(void)
{
    memset(release_covered,0,sizeof release_covered);
    char *marker=slurp("catalog/indexed.txt",0);
    int enabled=marker && !strcmp(marker,"1\n");free(marker);
    if(!enabled)return 0;
    char *b=slurp("catalog/coverage.txt",0),*p=b,*l;unsigned long long on=0;int version=0,seen=0,error=0;
    if(!b || n_styles>64){free(b);return -1;}
    for(int i=0;i<n_styles;i++)if(styles[i].on)on|=1ull<<i;
    while((l=line(&p))){
        unsigned st;char dir[64],extra;int used=0;
        if(!strcmp(l,"V 1") && !version){version=1;continue;}
        if(!version){error=1;break;}
        if(l[0]=='S' && l[1]==' '){
            if(sscanf(l+2,"%u %63s %c",&st,dir,&extra)!=2 || st!=(unsigned)seen || st>=(unsigned)n_styles || strcmp(styles[st].dir,dir)){error=1;break;}
            seen++;continue;
        }
        if(l[0]!='D'||l[1]!=' '||sscanf(l+2,"%u %63s%n",&st,dir,&used)!=2||st>=(unsigned)n_styles){error=1;break;}
        int song=-1;for(int i=0;i<n_songs;i++)if(songs[i].style==(int)st&&!strcmp(songs[i].dir,dir)){song=i;break;}
        if(song<0 || songs[song].id>=0){error=1;break;}
        char *q=l+2+used,*end;int covered=1,masks=0;
        while(*q){while(*q==' ')q++;if(!*q)break;unsigned long long mask=strtoull(q,&end,16);
            if(end==q||(*end&&*end!=' ')||!mask||(n_styles<64&&(mask>>n_styles))){error=1;break;}
            if(!(mask&on))covered=0;masks++;q=end;
        }
        if(error||!masks){error=1;break;}release_covered[song]=covered;
    }
    free(b);if(!version||seen!=n_styles||error){logf_("Invalid release folder coverage index\n");return -1;}return 0;
}

/* the game cannot open a song list without a song: with every folder that has some switched off, EMPRESS's comes back */
static int songs_left(void)
{
    for (int i = 0; i < n_songs; i++) if (styles[songs[i].style].on && !release_covered[i]) return 0;
    for (int i = 0; i < n_styles; i++) if (styles[i].game == 1) styles[i].on = 1;
    logf_("no song folder is switched on: EMPRESS's is used\n");
    return release_row_filter();
}

static int build_inner(u32 *entry)
{
    if(release_row_filter() || songs_left())return -1;
    lpl_stage(3);
    progress(0, "reading the game");
    int len, i, vlen, errs = 0, catalog_abi = 0;
    char *elf = slurp("EMPRESS/SLPM_552.21", &len), *vt, *p, *l, path[200];
    u8 *vbin;
    u32 vbase = 0, conf = 0, sdb_at = 0, skin_at = 0, gsm_at = 0, fs_at = 0, asset_at = 0, *vd;
    ext_t *bx, *mx;

    if (!elf) { logf_("cannot read EMPRESS/SLPM_552.21\n"); return -1; }
    {   /* ELF segments */
        u8 *e = (u8 *)elf;
        u32 phoff = *(u32 *)(e + 0x1c), phn = *(u16 *)(e + 0x2c), phsz = *(u16 *)(e + 0x2a);
        *entry = *(u32 *)(e + 0x18);
        for (i = 0; i < (int)phn; i++) {
            u32 *ph = (u32 *)(e + phoff + i * phsz);
            if (ph[0] != 1) continue;
            if (ph[2] < 0x100000 || ph[2] + ph[5] > RES_LO) { logf_("segment %x+%x outside\n", ph[2], ph[5]); return -1; }
            memcpy((void *)ph[2], e + ph[1], ph[4]);
            memset((void *)(ph[2] + ph[4]), 0, ph[5] - ph[4]);
        }
    }
    free(elf);

    if (!(vbin = (u8 *)slurp(runtime_bin(), &vlen)) ||
        !(vt = slurp(runtime_txt(), 0))) {
        logf_("cannot read launcher/vdisc.*\n"); return -1;
    }
    u32 prefix_at=0,prefix_bytes=0,prep_at=0;
    compact_extent_paths=0;
    u32 wheel_labels=0,wheel_at=0,preview_at=0,save_at=0,save_diag_at=0,input_at=0,load_at=0,load_path=0,boot_journal_at=0,boot_publish_at=0,boot_diag_at=0,build_id_at=0;
    int usb_runtime=0,mmce_runtime=0,usb_preloaded=0,portable_runtime=0;
    p = vt;
    while ((l = line(&p))) {
        if (!strncmp(l, "base ", 5)) vbase = strtoul(l + 5, 0, 16);
        else if (!strncmp(l, "conf ", 5)) conf = strtoul(l + 5, 0, 16);
        else if (!strncmp(l,"preview 2 ",10)) preview_at=strtoul(l+10,0,16);
        else if (!strncmp(l,"wheel_cache 1 ",14)) wheel_at=strtoul(l+14,0,16);
        else if (!strncmp(l, "sdb ", 4)) sdb_at = strtoul(l + 4, 0, 16);
        else if (!strncmp(l, "skin ", 5)) skin_at = strtoul(l + 5, 0, 16);
        else if (!strncmp(l, "gsm ", 4)) gsm_at = strtoul(l + 4, 0, 16);
        else if (!strncmp(l, "fast_slow ", 10)) fs_at = strtoul(l + 10, 0, 16);
        else if (!strncmp(l, "asset_memory ", 13)) asset_at = strtoul(l + 13, 0, 16);
        else if (!strncmp(l, "save 1 ", 7)) {char *q; save_at=strtoul(l+7,&q,16);save_diag_at=strtoul(q,0,16);catalog_abi|=4;}
        else if (!strncmp(l,"input 1 ",8)) {char *q;input_at=strtoul(l+8,&q,16);build_id_at=strtoul(q,0,16);}
        else if (!strncmp(l,"load_profile 1 ",15)) load_at=strtoul(l+15,0,16);
        else if (!strncmp(l,"prep_watch 1 ",13)) prep_at=strtoul(l+13,0,16);
        else if (!strncmp(l,"boot_journal 4 ",15)) {char *q;boot_journal_at=strtoul(l+15,&q,16);boot_publish_at=strtoul(q,&q,16);boot_diag_at=strtoul(q,0,16);}
        else if (!strncmp(l,"boot_journal ",13)) {logf_("Unsupported startup journal ABI\n");free(vbin);free(vt);return -1;}
        else if(!strncmp(l,"path_prefix 2 ",14)){char *q;prefix_at=strtoul(l+14,&q,16);prefix_bytes=strtoul(q,0,10);compact_extent_paths=1;}
        else if (!strcmp(l, "catalog 4")) catalog_abi |= 1;
        else if (!strcmp(l, "alphabet 1")) catalog_abi |= 16;
        else if (!strcmp(l, "coalesce 1")) catalog_abi |= 32;
        else if (!strcmp(l, "listing_family 1")) catalog_abi |= 64;
        else if (!strcmp(l, "asset_stream 3")) catalog_abi |= 2;
        else if (!strcmp(l, "asset_workspace 1")) catalog_abi |= 8;
        else if (!strcmp(l,"usb 1")) usb_runtime=1;
        else if (!strcmp(l,"usb_native_preload 1")) usb_preloaded=1;
        else if (!strcmp(l,"mmce 1")) mmce_runtime=1;
        else if (!strcmp(l,"portable 1"))portable_runtime=1;
        else if (l[0]=='S' && l[1]==' ')module_path_capacity++;
    }
    /* The quiet image contains neither capture hooks nor capture-only buffers. */
    if(!debug_enabled && (input_at || load_at)){
        logf_("Diagnostic runtime requires external debug.cfg opt-in\n");free(vbin);free(vt);return -1;
    }
    if(!!prep_at!=!!prep_watch_enabled || (prep_at && (!debug_enabled || input_at || load_at || prep_at<RES_LO || prep_at+8>RES_LO+(u32)vlen || (prep_at&3)))){
        logf_("Pre-READY diagnostic requires matching runtime and external prepprobe 1\n");free(vbin);free(vt);return -1;
    }
#ifdef PORTABLE_LAUNCHER
    if(!portable_runtime||usb_runtime||mmce_runtime||usb_preloaded){logf_("Portable runtime required\n");free(vbin);free(vt);return -1;}
#elif defined(MMCE_BENCH)
    if(!mmce_runtime || usb_runtime) {logf_("MMCE launcher requires MMCE runtime\n");free(vbin);free(vt);return -1;}
#elif defined(USB_BENCH)
    if(!usb_runtime || mmce_runtime) {logf_("USB launcher requires USB runtime\n");free(vbin);free(vt);return -1;}
#else
    if(usb_runtime || mmce_runtime) {logf_("Hardware runtime requires matching hardware launcher\n");free(vbin);free(vt);return -1;}
#endif
#ifdef USB_NATIVE_PRELOAD
    if(!usb_preloaded){logf_("Native-preload launcher requires paired runtime\n");free(vbin);free(vt);return -1;}
#else
    if(usb_preloaded){logf_("Native-preload runtime requires paired launcher\n");free(vbin);free(vt);return -1;}
#endif
#if !defined(USB_BOOT_JOURNAL) && !defined(HOST_TEST)
    if(boot_journal_at){logf_("Startup journal runtime requires matching diagnostic launcher\n");free(vbin);free(vt);return -1;}
#endif
    if (catalog_abi!=127 || !asset_at || !save_at || !save_diag_at) {logf_("runtime catalog/asset/workspace ABI missing; rebuild launcher/runtime together\n");free(vbin);free(vt);return -1;}
    if (vbase != RES_LO || vlen<0 || (u32)vlen>=RES_HI-RES_LO) {
        logf_("runtime base/size %x/%d outside reserved block\n",vbase,vlen);free(vbin);free(vt);return -1;
    }
    memcpy((void *)RES_LO, vbin, vlen);
    free(vbin);
    if(prep_at){
        if(*(u32*)prep_at!=1){free(vt);return -1;}
        ((u32*)prep_at)[1]=1;
    }
    if(compact_extent_paths&&(prefix_bytes!=64||prefix_at<RES_LO||prefix_at>RES_LO+(u32)vlen-64||strlen(DEV)>=64)){free(vt);return -1;}
    if(select_profile_mode&&!compact_extent_paths){free(vt);return -1;}
#if defined(USB_BOOT_JOURNAL) && !defined(HOST_TEST)
    if(boot_journal_at<RES_LO || boot_journal_at+8>RES_LO+(u32)vlen ||
       build_id_at<RES_LO || build_id_at+16>RES_LO+(u32)vlen ||
       boot_publish_at<RES_LO || boot_publish_at+4>RES_LO+(u32)vlen || (boot_publish_at&3) ||
       boot_diag_at<RES_LO || boot_diag_at+16>RES_LO+(u32)vlen || (boot_diag_at&3)) {
        logf_("Startup journal requires paired runtime\n");free(vt);return -1;
    }
    usb_journal_configure(boot_journal_at,build_id_at,boot_publish_at,boot_diag_at);
#endif
    vd = (u32 *)conf;
    sdb = (sdb_t *)sdb_at;
    asset_mem = (u32 *)asset_at;
    if (vd[0] != 0x4b534456 || !sdb || sdb->magic != 0x44474e53) { logf_("runtime magic missing (old vdisc.bin?)\n"); return -1; }
    tab_cur = (u8 *)RES_LO + vlen;
    str_work=malloc(RES_HI-RES_LO-vlen);
    str_offsets=calloc(32768,sizeof *str_offsets);
    module_paths=calloc(module_path_capacity+1,sizeof *module_paths);
    if(!str_work || !str_offsets || !module_paths){logf_("launcher path workspace allocation failed\n");free(vt);return -1;}
    str_start=str_cur=str_work;str_end=str_work+(RES_HI-RES_LO-vlen);
    xb = malloc(MAXEXT * sizeof(ext_t));
    xm = malloc(MAXMEXT * sizeof(ext_t));

    /* runtime patches (line() above already split the buffer into NUL-terminated lines up to p) */
    for (l = vt; l < p; l += strlen(l) + 1) {
        char *q;
        /* Journal shutdown is independent of pad capture: keep only the
         * displaced native reset wrapper when capture is OFF. */
        if (l[0] == 'P' && !input_mode && !(boot_journal_at && strtoul(l+2,0,16)==0x1e5f84))continue;
        if (l[0] == 'W' || l[0] == 'J' || l[0]=='P') {
            u32 va = strtoul(l + 2, &q, 16), o = strtoul(q, &q, 16), n = strtoul(q, &q, 16);
            if (l[0] == 'J') n = 0x0c000000 | ((n >> 2) & 0x3ffffff);
            if (apply_word(va, o, n, "runtime")) errs++;
        } else if (!strncmp(l, "choices ", 8)) {        /* customize_rows has them at once: shared_settings_bind comes after the build */
            for (i = 0, q = l + 8; i < (int)(sizeof choice_calls / sizeof *choice_calls); i++) choice_calls[i] = strtoul(q, &q, 16);
        } else if (l[0] == 'S') {
            u32 lui = strtoul(l + 2, &q, 16), addiu = strtoul(q, &q, 16), a;
            while (*q == ' ') q++;
            u32 offset=new_str(q);
            if(!offset || module_path_count>=module_path_capacity){logf_("runtime: module path table full\n");errs++;continue;}
            module_paths[module_path_count++]=(module_path_t){lui,addiu,offset};
            a = RES_LO + offset;
            *W(lui) = (*W(lui) & 0xffff0000) | ((a + 0x8000) >> 16);
            *W(addiu) = (*W(addiu) & 0xffff0000) | (a & 0xffff);
        }
    }
    free(vt);
    errs += console_words();
    if (save_at<RES_LO || save_at+4>RES_LO+(u32)vlen || save_diag_at<RES_LO || save_diag_at+48>RES_LO+(u32)vlen) {logf_("runtime save ABI invalid\n");errs++;}
    else logf_("Memory-card checkpoints: ON\n");
    if (skin_apply(skin_at)) { logf_("skin: settings not applied\n"); errs++; }
    if (gsm_at >= RES_LO && gsm_at + 4 <= RES_LO + (u32)vlen) {
        *W(gsm_at) = mm_any_gas(&shared_options);
        logf_("Gauge auto shift: %s (FREE only)\n", *W(gsm_at) ? "ON" : "off");
    } else if (mods_on("gauge_shift")) {
        logf_("runtime has no gauge auto shift flag\n"); errs++;
    }

    if (fs_at >= RES_LO && !(fs_at & 3) && fs_at + 4 <= RES_LO + (u32)vlen) {
        *W(fs_at) = 1;
        logf_("FAST/SLOW: %s\n", *W(fs_at) ? "ON" : "off");
    } else if (mods_on("fast_slow")) {
        logf_("runtime has no FAST/SLOW flag\n"); errs++;
    }

    {   /* base extents */
        char *b = slurp("EMPRESS/base.txt", 0);
        if (!b) { logf_("cannot read EMPRESS/base.txt\n"); return -1; }
        p = b;
        while ((l = line(&p))) if (l[0] == 'E' && ext_line(l, xb, &nxb, MAXEXT, "base")) return -1;
        free(b);
    }

    lpl_stage(4);
    /* songs: per-slot tables sized by the enabled added songs; saves = one unplayed set per alias id */
    {
        int n_add = 0, ok = 1;
        for (i = 0; i < n_songs; i++) if (!release_covered[i] && songs[i].id < 0 && styles[songs[i].style].on) n_add++;
        wheel_labels=(u32)n_add;
        if (catalog_load(n_add))return -1;
        asset_mem[0]=FIRST+n_add;
        asset_mem[1]=(u32)tab_alloc((FIRST+n_add)*4);
        if(!asset_mem[1])return -1;
        memset((void *)asset_mem[1],0,(FIRST+n_add)*4);
        free(all_recs);
        all_recs = calloc((size_t)n_add + 1, 0x134);
        sdb->recs = tab_alloc(NSAVE * 0x134);         /* per-alias record cache */
        sdb->rec_key = tab_alloc(NSAVE * 2);
        sdb->summary = tab_alloc(n_add * SUMMARY_BYTES + 4);
        sdb->rec_buf = tab_alloc(REC_BUF + 64);       /* 64-byte aligned, like the sprite bank's read buffer */
        if (sdb->rec_buf) sdb->rec_buf = (u8 *)(((u32)sdb->rec_buf + 63) & ~63u);
        ok &= all_recs && sdb->rec_key && sdb->summary && sdb->rec_buf;
        if (ok) { memset(sdb->rec_key, 0xff, NSAVE * 2); memset(sdb->recs, 0, NSAVE * 0x134); }
        sdb->rec_version = REC_VERSION; sdb->rec_lba = 0;
        sdb->slot_fold = tab_alloc(n_add + 1);
        sdb->alias_of = tab_alloc(n_add + 1);
        for (i = 0; i < NPOOL; i++) ok &= !!(sdb->pools[i].listed = tab_alloc(n_add + 1));
        ok &= !!(sdb->spr_off = tab_alloc(n_add * NSPR * 4 + 4));
        ok &= !!(sdb->var_main = tab_alloc(n_add * 2 + 2));
        if (ok) memset(sdb->var_main, 0xff, n_add * 2);
        free(slot_dir);
        ok &= !!(slot_dir = calloc(n_add + 1, sizeof slot_dir[0]));
        n_varq = 0;
        if (ok) memset(sdb->spr_off, 0xff, n_add * NSPR * 4);
        sdb->saves = tab_alloc(NSAVE * 20 * 0x1c);
        if (!ok || !sdb->recs || !sdb->slot_fold || !sdb->alias_of || !sdb->saves) {
            logf_("block full (%d added songs)\n", n_add); return -1;
        }
        for (i = 0; i < NSAVE * 20; i++)            /* unplayed, unlocked chart records (lamp 9 = no play) */
            memcpy(sdb->saves + i * 0x1c,
                   "\x00\x00\x00\x80\x00\x00\x00\x00\x00\x00\x00\x90\xff\x7f\x00\x00\x00\x40\x00\x00\x99\x3a\x00\x00\x10\x67\xa6\x0e",
                   0x1c);
    }
    memset(sdb->emp_fold, NOFOLD, sizeof sdb->emp_fold);
    memset(sdb->slot_of, 0xff, sizeof sdb->slot_of);
    memset(sdb->fold_n, 0, sizeof sdb->fold_n);
    {                                               /* our folders: CUSTOM = index 0, styles with a label 1.. */
        int nf = 1;
        for (i = 0; i < n_styles; i++) {
            style_t *s = &styles[i];
            s->fold = NOFOLD;
            if (s->custom) s->fold = 0;
            else if (s->label[0] && nf < NFOLD) s->fold = nf++;
            else if (s->label[0]) logf_("%s: no folder slot left (max %d)\n", s->dir, NFOLD - 1);
        }
    }
    if (!(bank = fopen(game_path("cache/sprites_build.tmp"), "wb"))) logf_("cannot write cache/sprites_build.tmp (does offdisc/cache exist?)\n");
    bank_pos = 0;
    if(wheel_at){
        if(wheel_at<RES_LO||wheel_at+8>RES_LO+(u32)vlen||(wheel_at&3)||*(u32*)wheel_at!=WC_VERSION)return -1;
        ((u32*)wheel_at)[1]=0;
        if(wheel_begin(wheel_labels))return -1;
    }
    memset(spr_seen, 0, sizeof spr_seen);
    {
        int n_emp = 0, pass;
        for (pass = 0; pass < 2; pass++)            /* CUSTOM-folder songs first (they win when ids run out) */
        for (i = 0; i < n_songs; i++) {
            song_t *sg = &songs[i];
            progress(5 + 55 * (pass * n_songs + i) / (2 * n_songs + 1), "songs");
            int on = !release_covered[i] && styles[sg->style].on;
            if ((!on && sg->id < 0) || styles[sg->style].custom != (pass == 0)) continue;
            if (sg->id >= 0) {                      /* EMPRESS song: its sectors (its courses play it with its folder off) + present flag */
                char *b, *q;
                if (sg->id >= FIRST) { logf_("%s: id %d is not an EMPRESS song\n", sg->dir, sg->id); errs++; continue; }
                snprintf(path, sizeof path, "songs/%s/%s/song.txt", styles[sg->style].dir, sg->dir);
                if (!(b = slurp(path, 0))) continue;
                q = b;
                while ((l = line(&q))) if (l[0] == 'E' && ext_line(l, xb, &nxb, MAXEXT, sg->dir)) { errs++; break; }
                free(b);
                native_files[sg->id] = 1;
                if (!on) continue;
                sdb->present[sg->id] = 1;
                snprintf(emp_dir[sg->id], sizeof emp_dir[0], "%s/%s", styles[sg->style].dir, sg->dir);
                catalog_rows[sg->id]=catalog_find("id",sg->id);
                if (catalog_rows[sg->id]<0) {logf_("EMPRESS%d: missing identity\n",sg->id);errs++;}
                sdb->emp_fold[sg->id] = styles[sg->style].fold;
                if (styles[sg->style].fold != NOFOLD && sdb->fold_n[styles[sg->style].fold] < 255) sdb->fold_n[styles[sg->style].fold]++;
                n_emp++;
            } else {
                if (add_song(sg, styles[sg->style].fold)) { logf_("%s/%s: song not added\n", styles[sg->style].dir, sg->dir); errs++; }
            }
        }
        if (bank && fclose(bank)) { logf_("cannot close cache/sprites_build.tmp\n"); errs++; }
        bank = 0;
        if(wheel_at && wheel_finish()){logf_("wheel labels: cannot finish the page file\n");errs++;}
        resolve_variants();
        if (catalog_finish())errs++;
        sdb->custom_n = sdb->fold_n[0];
        logf_("songs: %d EMPRESS, %d added, %d custom\n", n_emp, sdb->n_new, sdb->custom_n);
    }
    menu_parts();                                           /* what sound_files and badges_build take from the look */
    if (course_build() || demo_build() || event_build() || logos_find()) { logf_("courses: build failed\n"); errs++; }
    catalog_free();
    if (sound_files()) { logf_("voices, select music: files not added\n"); errs++; }
    if (read_previews()) errs++;
    if (read_start_bpms()) errs++;
    if (read_charge_notes()) errs++;
    music_there();
    if (home_lists() || badges_build() || accurate_files() || gallery_places() || event_sounds() || party_files() || modes_build() || rivals_build() || kingdom_files() || qpro_files() || (home && customize_rows(0)) || popup_files() || behind_files() || save_icon() || films() || title_marks()) errs++;
    if (folders()) { logf_("folders: build failed\n"); errs++; }
    if (n_sq && build_containers()) { logf_("containers: build failed\n"); errs++; }
    if (bank_pos) {
        u32 sec, size;
        char rel[80];
        if (cache_publish(rel, sizeof rel, "sprites", 0, bank_pos, "cache/sprites_build.tmp")) { logf_("sprites: cannot publish the bank\n"); errs++; }
        else if (!(sdb->spr_lba = vfile(rel, &sec, &size, "sprites"))) errs++;
        else logf_("sprite bank: %d KB\n", (int)(bank_pos >> 10));
    }
    if (spr_containers()) { logf_("sprite containers: build failed\n"); errs++; }
    if(preview_at){
        if(preview_at<RES_LO || preview_at+24>RES_LO+(u32)vlen || (preview_at&3)){logf_("Invalid play preview ABI\n");return -1;}
        /* Preview-owned native intro extent: available even if every retail
         * song's folder is disabled. Existing identical extents deduplicate. */
        char *card=slurp("launcher/preview/base.txt",0),*cp=card,*cl;unsigned card_extents=0;
        if(!card){logf_("Missing preview intro extent\n");return -1;}
        while((cl=line(&cp))) {
            if(cl[0]!='E' || cl[1]!=' ' || ext_line(cl,xb,&nxb,MAXEXT,"preview intro")){free(card);return -1;}
            card_extents++;
        }
        free(card);if(!card_extents)return -1;
        int movie_len;char *movie=slurp("launcher/preview/movie.txt",&movie_len);
        if(!movie || movie_len<1 || movie_len>159){free(movie);logf_("Missing preview movie reference\n");return -1;}
        while(movie_len && (movie[movie_len-1]=='\n'||movie[movie_len-1]=='\r'))movie[--movie_len]=0;
        if(!movie_len || movie[0]=='/' || strchr(movie,':') || strstr(movie,"..") || strchr(movie,'\n') || memchr(movie,0,movie_len)){free(movie);return -1;}
        const char *paths[5]={"launcher/preview/chart.bin","launcher/preview/bank.wvb","launcher/preview/silence.pcm",movie,"launcher/preview/chart-dp.bin"};
        u32 *spec=(u32 *)preview_at;spec[0]=0;
        for(unsigned i=0;i<5;i++){
            u32 sec,bytes,at;
            if(n_fid+FID0>=65535 || grow((void **)&fids,&cap_fid,n_fid,sizeof *fids) || !(at=vfile(paths[i],&sec,&bytes,"play preview"))){free(movie);return -1;}
            fids[n_fid][0]=at-C_LBA;fids[n_fid][1]=bytes;spec[i+1]=FID0+n_fid++;
        }
        spec[0]=2;free(movie);
    }
    if(custom_art_build())return -1;
    if(!home&&customize_rows(0))errs++;
    /* added files and data1 containers into the block */
    if (!(sdb->fid_tab = tab_alloc(n_fid * sizeof *fids + 4))) { logf_("block full (%d files)\n", n_fid); return -1; }
    memcpy(sdb->fid_tab, fids, n_fid * sizeof *fids);
    if (n_card) {                                   /* data1 loader -> the relocated pointer table */
        u32 *ptrs = tab_alloc((DATA1_N + n_card) * 4), *ents = tab_alloc(n_card * 16), a = (u32)ptrs;
        if (!ptrs || !ents) { logf_("block full (%d data1 containers)\n", n_card); return -1; }
        memcpy(ptrs, (void *)DATA1_PTRS, DATA1_N * 4);
        for (i = 0; i < n_card; i++) {
            ents[i * 4] = DATA1_N + i; ents[i * 4 + 1] = cards[i * 2]; ents[i * 4 + 2] = cards[i * 2 + 1];
            ptrs[DATA1_N + i] = (u32)&ents[i * 4];
        }
        if (apply_word(0x14d210, 0x3c030024, 0x3c030000 | ((a + 0x8000) >> 16), "data1")) errs++;
        if (apply_word(0x14d214, 0x2463b970, 0x24630000 | (a & 0xffff), "data1")) errs++;
    }

    /* mods with files (word-only mods and the video mode patch at boot) */
    lpl_stage(6);
    progress(96, "mods");
    for (i = 0; i < n_mods; i++) if (mods[i].on && mod_assets[i] && load_combos(mods[i].dir)) { logf_("%s: bad combination\n", mods[i].dir); errs++; }
    for (i = 0; i < n_mods; i++) if (mods[i].on && mod_assets[i] && load_mod(mods[i].dir)) { logf_("%s: mod failed\n", mods[i].dir); errs++; }
    if (frame_build()) { logf_("frame: build failed\n"); errs++; }                     /* optional frame gets its own virtual extent after mods */
    if (native_asset_plans()) { logf_("native asset plans: a record has an invalid file id\n"); errs++; }
    if (note_skin_build()) { logf_("note skin: build failed\n"); errs++; }
    if (judge_skin_build()) { logf_("judgement skin: build failed\n"); errs++; }                  /* after the mods: grows the note containers they provide */
    /* Append after every existing virtual asset so their extent/FID identity
     * stays unchanged. The eight-byte optional runtime config is prepared-cache
     * content; older runtimes/launchers simply retain the ordinary art path. */
    if(wheel_at && wheel_labels && wheel_pos){
        char rel[80];u32 sec,size,lba;
        if(wheel_labels!=sdb->n_new || cache_publish(rel,sizeof rel,"wheel2",0,wheel_pos,"cache/wheel_build.tmp") ||
           !(lba=vfile(rel,&sec,&size,"wheel labels"))){logf_("wheel labels: %u of %u songs, page file not published\n",wheel_labels,sdb->n_new);errs++;}
        else {((u32*)wheel_at)[1]=lba;logf_("wheel pages: %u KB, %u labels\n",wheel_pos>>10,sdb->n_new);}
    }

    /* records off the block: every added song's full record in one file (read by the runtime when an alias is
     * bound to it), and its summary in the block for music select */
    if (sdb->n_new) {
        char rel[80];u32 sec,size,lba,k,j;
        for (k = 0; k < sdb->n_new; k++) {
            const u8 *r = all_recs + k * 0x134;
            u8 *s = sdb->summary + k * SUMMARY_BYTES;
            u32 bits = 0;
            memset(s, 0, SUMMARY_BYTES);
            memcpy(s + SUM_LEVELS, r + 0x4a, 10);
            s[SUM_TITLE] = r[0];
            memcpy(s + SUM_BPM, r + 0x42, 4);
            for (j = 0; j < 10; j++) if (*(const u32 *)(r + 0xc0 + 4 * j)) bits |= 1u << j;
            s[SUM_CHARTS] = bits & 0xff; s[SUM_CHARTS + 1] = bits >> 8;
            kingdom_title(k, r);
        }
        if (cache_publish(rel, sizeof rel, "records", all_recs, (int)(sdb->n_new * 0x134), 0) ||
            !(lba = vfile(rel, &sec, &size, "records"))) { logf_("records: file not published\n"); errs++; }
        else {
            sdb->rec_lba = lba;
            logf_("records: %u KB in a file, %u KB in the block (summaries, alias cache, read buffer)\n",
                  (sdb->n_new * 0x134) >> 10, (sdb->n_new * SUMMARY_BYTES + NSAVE * 0x134 + NSAVE * 2 + REC_BUF) >> 10);
        }
    }
    story_build();
    free(all_recs); all_recs = 0;
    /* chart identities: a file, read by the runtime per lookup and by a save all at once (songdb.c ids_acquire) */
    if (sdb->chart_ids && sdb->identity_count) {
        char rel[64];
        u32 sec, size, lba = 0;
        if (cache_publish(rel, sizeof rel, "chart_ids", sdb->chart_ids, (int)(sdb->identity_count * 16), 0) ||
            !(lba = vfile(rel, &sec, &size, "chart_ids"))) { logf_("chart identities: file not published\n"); errs++; }
        else logf_("chart identities: %u KB in a file\n", (sdb->identity_count * 16) >> 10);
        free(sdb->chart_ids);
        sdb->chart_ids = 0;
        sdb->chart_ids_lba = lba;
    }

    /* base extents: sort, drop exact duplicates (shared files listed by several songs), check overlaps */
    qsort(xb, nxb, sizeof(ext_t), cmp_ext);
    {
        int k = 0;
        for (i = 0; i < nxb; i++) {
            if (k && xb[i].lba == xb[k - 1].lba && SECTORS(xb[i].size) == SECTORS(xb[k - 1].size)) continue;
            if (k && xb[i].lba < xb[k - 1].lba + SECTORS(xb[k - 1].size)) {
                logf_("overlap: %s / %s\n", (char *)RES_LO + xb[k - 1].path + 5, (char *)RES_LO + xb[i].path + 5);
                errs++;
            }
            xb[k++] = xb[i];
        }
        nxb = k;
    }
    bx = tab_alloc(nxb * sizeof(ext_t));
    mx = tab_alloc(nxm * sizeof(ext_t) + 16);
    if (!bx || !mx) { logf_("block full (extents)\n"); return -1; }
    memcpy(bx, xb, nxb * sizeof(ext_t));
    memcpy(mx, xm, nxm * sizeof(ext_t));
    free(xb); free(xm);
    xb=xm=0;
    if(load_at){
        if(load_at<RES_LO || load_at+16>RES_LO+(u32)vlen || *(u32*)load_at!=1){logf_("Invalid load profiler ABI\n");return -1;}
        u32 off=new_str(select_profile_mode?"logs/select-":"logs/load-");if(!off)return -1;load_path=RES_LO+off-(u32)str_work;
    }
    if(publish_paths(bx,nxb,mx,nxm))return -1;
    if(load_at)((u32*)load_at)[3]=(u32)str_start+(path_remap?path_remap[load_path]-1:load_path);
    vd[1] = nxb; vd[2] = nxm; vd[3] = (u32)bx; vd[4] = (u32)mx; vd[5] = RES_LO;
    /* The BGA texture reserve: the larger unused gap, below the paths (table tail) or between the paths and the movie
     * work area (path tail; the logger of diagnostic runs keeps that). Never the game heap. */
    {
        u32 at=((u32)tab_cur+127u)&~127u,end=(u32)str_start;
        const char *from="table";
        asset_mem[10]=asset_mem[11]=asset_mem[12]=0;
        if(!input_mode||input_mode==3){
            u32 lo=((u32)str_cur+127u)&~127u,hi=(RES_HI-0x41c80u)&~127u;
            if(hi<(u32)str_cur)hi=RES_HI&~127u;                 /* the movie work does not fit: all of it */
            if(hi>lo && hi-lo>(end>at?end-at:0)){at=lo;end=hi;from="path";}
        }
        if(at<end) {
            asset_mem[10]=at;asset_mem[11]=(end-at)&~127u;
            logf_("BGA texture reserve: %u KB at %x from unused %s tail\n",asset_mem[11]>>10,at,from);
        }
    }
    /* No more table/string allocations after this point. Native240x240 MPEG
     * work needs240*240*9/2+2800 bytes; reserve only genuinely unused tail,
     * never take space away from metadata, paths, or the game's heap. */
    {
        u32 size=0x41c80u,at=(RES_HI-size)&~127u;
        asset_mem[7]=asset_mem[8]=asset_mem[9]=0;
        if(at>=(u32)str_cur && (u32)tab_cur<=at) {
            asset_mem[7]=at;asset_mem[8]=size;
            logf_("native MPEG work: %u KB at %x from unused reserved tail\n",size>>10,at);
        } else logf_("native MPEG work: reserved tail too small, native heap fallback\n");
    }
    if(input_mode){
        if(input_at<RES_LO || input_at+sizeof(input_probe_config)>RES_LO+(u32)vlen){logf_("Input capture requires diagnostic runtime\n");errs++;}
        else {
            input_probe_config *q=(input_probe_config *)input_at;
            u32 path_off=new_str("logs/input-");
            u32 at=((u32)str_cur+127u)&~127u;
            u32 limit=asset_mem[7],capacity=limit>at?(limit-at)/INPUT_PROBE_RECORD_BYTES:0;
            if(q->schema!=1 || !path_off || (input_mode!=3 && capacity<INPUT_PROBE_MIN_RECORDS)){logf_("Input capture: reserved space too small (%u records); use small bench\n",capacity);errs++;}
            else {q->buffer=input_mode==3?0:at;q->capacity=input_mode==3?0:capacity;q->path=RES_LO+path_off;q->mode=input_mode;
                logf_("Input capture: %s, %u records (%u bytes) at %x, no additional game heap\n",INPUT_MODES[input_mode],q->capacity,q->capacity*INPUT_PROBE_RECORD_BYTES,q->buffer);}
        }
    }
    logf_("block: tables %d KB, strings %d KB of %d KB\n", (int)((u32)tab_cur - RES_LO) >> 10,
          (int)(str_cur-str_start) >> 10, (RES_HI - RES_LO) >> 10);
    lpl_stage(7);
    progress(100, "done");
    return errs;
}

#include "build_cache.h"

#ifdef LOAD_PROFILE
#define build build_profile_body
#endif
/* Resolve and rebind AFTER either cold build or prepared restore. Calibration,
 * duration and marker switches are live policy, never baked into a cache. */
#ifdef LOAD_PROFILE
/* floor(count * bus_hz / bus), without overflowing after a long launcher stay.
 * Divide the integer part first; accumulate the fractional product modulo bus.
 * The measured clock must fit the same1..600MHz range as the receiver schema. */
static unsigned select_clock_hz(lpl_u64 count,lpl_u64 bus,unsigned bus_hz)
{
 if(!bus||!bus_hz)return 0;
 lpl_u64 whole=count/bus,a=count%bus,rem=0;
 if(whole>600000000u/bus_hz)return 0;
 unsigned fraction=0;
 for(int bit=31;bit>=0;bit--){
  fraction<<=1;
  if(rem>=bus-rem){rem-=bus-rem;fraction++;}else rem+=rem;
  if((bus_hz>>bit)&1u){if(rem>=bus-a){rem-=bus-a;fraction++;}else rem+=a;}
 }
 lpl_u64 hz=whole*bus_hz+fraction;
 return hz>=1000000u&&hz<=600000000u?(unsigned)hz:0;
}
#endif
static int select_profile_bind(void)
{
 select_runtime=0;if(!select_profile_mode)return 0;
 int length=0,seen=0;unsigned at=0,size=0;char *meta=slurp(runtime_txt(),&length),*p=meta,*l;
 long bytes=fsize(runtime_bin());if(!meta||length<=0||bytes<(long)sizeof(msp_config)){free(meta);return -1;}
 while((l=line(&p)))if(!strncmp(l,"select_profile ",15)){
  unsigned abi;char extra;if(seen++||sscanf(l+15,"%u %x %u %c",&abi,&at,&size,&extra)!=3||abi!=MSP_SELECT_ABI){free(meta);return -1;}
 }
 free(meta);
 if(seen!=1||size!=sizeof(msp_config)||(at&3)||at<RES_LO||at>RES_LO+(unsigned)bytes-size||*(u32 *)(unsigned long)at!=MSP_SELECT_ABI)return -1;
 select_runtime=(msp_config *)(unsigned long)at;
 *select_runtime=(msp_config){.abi=MSP_SELECT_ABI,.enabled=select_profile_mode,.seconds=select_profile_seconds,.osd=select_profile_osd,.peer=0x0a4d4d01u,.local=0x0a4d4d02u,.video=video};
#ifdef LOAD_PROFILE
 if(!lpl_cal_count||!lpl_cal_bus||!lpl_cal_samples)return -1;
 select_runtime->count_lo=(u32)lpl_cal_count;select_runtime->count_hi=(u32)(lpl_cal_count>>32);
 select_runtime->bus_lo=(u32)lpl_cal_bus;select_runtime->bus_hi=(u32)(lpl_cal_bus>>32);
 select_runtime->samples=lpl_cal_samples;select_runtime->bus_hz=147456000u;
 unsigned hz=select_clock_hz(lpl_cal_count,lpl_cal_bus,147456000u);
 if(!hz)return -1;select_runtime->reserved=hz;
#else
 return -1;
#endif
 return 0;
}

/* Settings outside the prepared build, applied to the built or restored image at every boot: word-only mods, the
 * video mode (a word-only mod), the folder voice variant and the autosave word. The image holds the game's own words,
 * so changing them never rebuilds. */
/* the chosen cover's registered containers (narrow, wide) for the runtime; none when either width is missing */
static void cover_choose(void)
{
    const struct custom_art_catalog *c = skin->custom_art;
    unsigned at = 0, fid[2] = { 0, 0 };
    skin->cover_fid[0] = skin->cover_fid[1] = 0; skin->cover_pack = 0;
    if (!cover_pack || !c || c->version != CUSTOM_ART_VERSION) return;
    for (unsigned k = 0; k < CUSTOM_ART_KINDS; k++) {
        for (unsigned i = 0; i < c->count[k]; i++)
            if ((k == 2 || k == 3) && c->packs[at + i].id == (unsigned)cover_pack) fid[k == 2] = c->packs[at + i].fid;
        at += c->count[k];
    }
    if (fid[0] && fid[1]) { skin->cover_fid[0] = fid[0]; skin->cover_fid[1] = fid[1]; skin->cover_pack = cover_pack; }
    else logf_("lane cover %d: not in the prepared build\n", cover_pack);
}

/* the chosen lane beams' registered container for the runtime */
static void beam_choose(void)
{
    const struct custom_art_catalog *c = skin->custom_art;
    unsigned at = 0;
    skin->beam_fid = skin->beam_pack = 0;
    skin->random = skin_random;
    if (!beam_pack || skin_random & RANDOM_BEAM || !c || c->version != CUSTOM_ART_VERSION) return;
    for (unsigned k = 0; k < LANE_BEAM_KIND; k++) at += c->count[k];
    for (unsigned i = 0; i < c->count[LANE_BEAM_KIND]; i++)
        if (c->packs[at + i].id == (unsigned)beam_pack) { skin->beam_fid = c->packs[at + i].fid; skin->beam_pack = beam_pack; return; }
    logf_("lane beams %d: not in the prepared build\n", beam_pack);
}

static int boot_patches(void)
{
    int errs = 0, i;
    for (i = 0; i < n_mods; i++) if (mods[i].on && !mod_assets[i] && load_mod(mods[i].dir)) { logf_("%s: mod failed\n", mods[i].dir); errs++; }
    if (video && load_mod(VIDEO_DIR[video])) { logf_("%s: video mode failed\n", VIDEO_DIR[video]); errs++; }
    if (voice_choose()) { logf_("voices: not chosen\n"); errs++; }
    sdb->all_charts = (u32)all_songs;
    if (sdb->event) sdb->event->open = (u32)event_open;
    if (look_choose()) { logf_("menus: sounds not chosen\n"); errs++; }
    if (music_choose()) { logf_("select music: not chosen\n"); errs++; }
    if (skin) { skin_choose(); cover_choose(); beam_choose(); }
    {
        char *meta = slurp(runtime_txt(), 0), *p = meta, *l;
        u32 save_at = 0;
        while (meta && (l = line(&p))) if (!strncmp(l, "save 1 ", 7)) save_at = strtoul(l + 7, 0, 16);
        free(meta);
        if (save_at < RES_LO || (save_at & 3)) { logf_("runtime save ABI invalid\n"); errs++; }
        else {
            *W(save_at) = save_batch;
            logf_("Autosave: %s\n", save_batch ? "after play at native menu exits" : "native exits, unchanged requests skipped");
        }
    }
    return errs ? -1 : 0;
}

/* The game folder the runtime opens every file through (vdisc.c vd_path_prefix), at every boot: a prepared image
 * holds none (bc_folder), so it boots from wherever the folder is now. */
static int prefix_bind(void)
{
    int length = 0, seen = 0;
    unsigned at = 0, size = 0;
    char *meta = slurp(runtime_txt(), &length), *p = meta, *l;
    long bytes = fsize(runtime_bin());
    while (meta && (l = line(&p)))
        if (!strncmp(l, "path_prefix 2 ", 14) && (seen++ || sscanf(l + 14, "%x %u", &at, &size) != 2))
            seen = 2;
    free(meta);
    if (!seen)
        return 0;
    if (seen != 1 || size != 64 || bytes <= 64 || at < RES_LO || at > RES_LO + (unsigned)bytes - size || strlen(DEV) >= size)
        return -1;
    memset((void *)(unsigned long)at, 0, size);
    memcpy((void *)(unsigned long)at, DEV, strlen(DEV) + 1);
    return 0;
}

static int build(u32 *entry)
{
    int result;u32 key[2];
    progress(0,"checking prepared build");lpl_stage(3);
    int sealed=bc_key(key);lpl_stage(4);
    module_path_count=module_path_capacity=0;
    nxb=nxm=0;xb=xm=0;
    if(sealed && bc_load(key,entry)){result=0;progress(100,"prepared build");lpl_stage(7);}
    else {
        bc_report();                  /* why it builds, before the build: written again when it ends */
        result=build_inner(entry);
        if(!result && sealed)bc_store(key,*entry);
    }
    bc_report();
    if(!result && prefix_bind()){logf_("runtime: path prefix ABI mismatch\n");result=-1;}
    if(!result && save_profile_bind()){logf_("runtime: save profile ABI mismatch\n");result=-1;}
    if(!result && select_profile_bind()){logf_("runtime: select profile ABI mismatch\n");result=-1;}
    if(!result && shared_settings_bind()){logf_("runtime: shared settings ABI mismatch\n");result=-1;}
    if(!result && boot_patches())result=-1;
#ifdef USB_HID
    if(!result && usb_runtime_resolve()){logf_("runtime: USB input ABI mismatch\n");result=-1;}
#endif
    free(str_work);str_work=0;
    free(str_offsets);str_offsets=0;
    free(path_remap);path_remap=0;
    free(module_paths);module_paths=0;
    free(xb);free(xm);xb=xm=0;
    free(vfile_index);vfile_index=0;
    logf_("Metadata: %u queries, %u size/%u manifest/%u header hits, %u bytes peak, %u entries refused\n",lm_queries,lm_size_hits,lm_text_hits,lm_measure_hits,lm_peak,lm_refused);
    lm_clear();
    return result;
}
#ifdef LOAD_PROFILE
#undef build
static int build(u32 *entry){if(!lpl_enabled)return build_profile_body(entry);unsigned phase=lpl_phase;lpl_u64 t=lpl_clock();int r=build_profile_body(entry);lpl_add(phase,LPL_BUILD,t,0,r!=0);return r;}
#endif


#ifndef HOST_TEST
/* ---- screen ---- */
static GSGLOBAL *gs;
static GSTEXTURE t_logo, t_font, t_sky;
static int gfx_video=-1;
#define RGBA(r, g, b, a) GS_SETREG_RGBAQ(r, g, b, a, 0)
#define WHITE RGBA(0x80, 0x80, 0x80, 0x80)
/* the launcher's colours: EMPRESS's, and SIRIUS's for SIRIUS as a PS2 game; bar: the chosen row; done: the progress bar's corners */
static const struct theme { u64 back, text, dim, head, sel, on, bar, edge, frame, track, done[4], light; } themes[2] = {
    { RGBA(0x08, 0x02, 0x0c, 0x80), RGBA(0x78, 0x78, 0x78, 0x80), RGBA(0x50, 0x48, 0x58, 0x80), RGBA(0x80, 0x50, 0x70, 0x80), RGBA(0x80, 0x80, 0x80, 0x80),
      RGBA(0x80, 0x30, 0x60, 0x80), RGBA(0x70, 0x10, 0x48, 0x50), RGBA(0x30, 0x10, 0x28, 0x80), RGBA(0x50, 0x28, 0x48, 0x80), RGBA(0x14, 0x04, 0x10, 0x80),
      { RGBA(0x60, 0x08, 0x3c, 0x80), RGBA(0x80, 0x38, 0x68, 0x80), RGBA(0x48, 0x04, 0x2c, 0x80), RGBA(0x70, 0x28, 0x58, 0x80) }, RGBA(0x80, 0x68, 0x7c, 0x80) },
    { RGBA(0x02, 0x08, 0x18, 0x80), RGBA(0x6c, 0x72, 0x78, 0x80), RGBA(0x40, 0x54, 0x68, 0x80), RGBA(0x40, 0x70, 0x80, 0x80), RGBA(0x80, 0x80, 0x80, 0x80),
      RGBA(0x20, 0x68, 0x80, 0x80), RGBA(0x0c, 0x48, 0x78, 0x58), RGBA(0x10, 0x28, 0x48, 0x80), RGBA(0x28, 0x50, 0x70, 0x80), RGBA(0x04, 0x0c, 0x1c, 0x80),
      { RGBA(0x08, 0x2c, 0x68, 0x80), RGBA(0x30, 0x70, 0x80, 0x80), RGBA(0x04, 0x1c, 0x50, 0x80), RGBA(0x18, 0x50, 0x78, 0x80) }, RGBA(0x70, 0x7c, 0x80, 0x80) },
};
static const struct theme *theme = themes;
#define C_TEXT theme->text
#define C_DIM theme->dim
#define C_HEAD theme->head
#define C_SEL theme->sel
#define C_ON theme->on

static void gfx_apply_video(void)
{
    if(gfx_video==video)return;
    /* At cold start no GIF DMA has completed yet. The fast COP0 wait needs
     * a latched completion flag and may never return before the first send.
     * Only an existing screen has a queue to drain; poll GIF's busy bit so a
     * live mode switch also works with an idle channel/cleared completion. */
    if(gfx_video>=0){
        dmaKit_wait(DMA_CHANNEL_GIF,0);
        gsKit_queue_reset(gs->Os_Queue);
    }
    gs->Width=640;gs->Height=video==2?480:448;
    gs->Mode=video?GS_MODE_DTV_480P:GS_MODE_NTSC;
    gs->Interlace=video?GS_NONINTERLACED:GS_INTERLACED;
    gs->Field=video?GS_FRAME:GS_FIELD;
    gs->ActiveBuffer=1;gs->PrimContext=0;gs->EvenOrOdd=0;
    gsKit_init_screen(gs);
    gsKit_mode_switch(gs,GS_ONESHOT);
    gsKit_set_primalpha(gs,GS_SETREG_ALPHA(0,1,0,1,0),0);
    gsKit_set_test(gs,GS_ATEST_OFF);
    gsKit_TexManager_init(gs);
    gfx_video=video;
}

static void gfx_init(void)
{
    gs = gsKit_init_global();
    gs->PSM = GS_PSM_CT24;
    gs->ZBuffering = GS_SETTING_OFF;
    gs->PrimAlphaEnable = GS_SETTING_ON;
    dmaKit_init(D_CTRL_RELE_OFF, D_CTRL_MFD_OFF, D_CTRL_STS_UNSPEC, D_CTRL_STD_OFF, D_CTRL_RCYC_8, 1 << DMA_CHANNEL_GIF);
    dmaKit_chan_init(DMA_CHANNEL_GIF);
    gfx_apply_video();
    t_logo.Width = LOGO_W; t_logo.Height = LOGO_H; t_logo.PSM = GS_PSM_CT32;
    t_logo.Mem = (u32 *)logo_px; t_logo.Filter = GS_FILTER_LINEAR;
    t_font.Width = FONT_W; t_font.Height = FONT_H; t_font.PSM = GS_PSM_CT32;
    t_font.Mem = (u32 *)font_px; t_font.Filter = GS_FILTER_NEAREST;
}

static int text_w(const char *s)
{
    int w = 0;
    for (; *s; s++) if (*s >= 32 && *s < 127) w += glyph[*s - 32][4];
    return w;
}

static void text_fit(int x,int y,const char *s,u64 col,int width)
{
    int total=text_w(s);float scale=total>width && total?((float)width/total):1.0f;
    float at=x;if(width<=0)return;
    gsKit_TexManager_bind(gs,&t_font);
    for(;*s;s++){
        const short *g;if(*s<32 || *s>=127)continue;g=glyph[*s-32];
        if(*s!=' ')gsKit_prim_sprite_texture(gs,&t_font,at+g[3]*scale,y,g[0],g[1],
            at+(g[3]+g[2])*scale,y+FONT_CELL,g[0]+g[2],g[1]+FONT_CELL,1,col);
        at+=g[4]*scale;
    }
}
static void text(int x,int y,const char *s,u64 col){text_fit(x,y,s,col,gs->Width-24-x);}


static void text_c(int y,const char *s,u64 col)
{
    int w=text_w(s);if(w>gs->Width-48)w=gs->Width-48;
    text_fit((gs->Width-w)/2,y,s,col,w);
}

/* the PS2 game's title logo and sky (release/sirius_launcher.py), once it is chosen; without them, EMPRESS's */
#define SKY_W 320
#define SKY_H 240
static u32 *home_logo;
static void theme_choose(void)
{
    static int chosen, pictured;       /* whose pictures are there */
    int len, logo_n = LOGO_W * LOGO_H * 4, sky_n = SKY_W * SKY_H * 4;
    if (chosen == home_game) return;
    chosen = home_game;
    if (home) {
        char *b = slurp(look_file("launcher.bin", 0), &len);
        if (b && len == 4 + logo_n + sky_n && !memcmp(b, "MLK1", 4) && (home_logo || (home_logo = memalign(128, logo_n))) && (t_sky.Mem || (t_sky.Mem = memalign(128, sky_n)))) {
            memcpy(home_logo, b + 4, logo_n);
            memcpy(t_sky.Mem, b + 4 + logo_n, sky_n);
            pictured = home_game;
            t_sky.Width = SKY_W; t_sky.Height = SKY_H; t_sky.PSM = GS_PSM_CT32; t_sky.Filter = GS_FILTER_LINEAR;
        }
        free(b);
    }
    theme = &themes[home && pictured == home_game];
    gsKit_TexManager_invalidate(gs, &t_logo);
    t_logo.Mem = theme == themes ? (u32 *)logo_px : home_logo;
}

static void frame_begin(void)
{
    theme_choose();
    gsKit_clear(gs, theme->back);
    if (theme == themes) return;
    gsKit_TexManager_bind(gs, &t_sky);
    gsKit_prim_sprite_texture(gs, &t_sky, 0, 0, 0, 0, gs->Width, gs->Height, SKY_W, SKY_H, 1, WHITE);
}

/* SIRIUS's: a dark pane behind the rows, with a light line above and below */
static void pane(int x, int y, int w, int h)
{
    if (theme == themes) return;
    gsKit_prim_sprite(gs, x, y, x + w, y + h, 1, RGBA(0x02, 0x06, 0x12, 0x50));
    gsKit_prim_sprite(gs, x, y, x + w, y + 2, 1, theme->on);
    gsKit_prim_sprite(gs, x, y + h - 2, x + w, y + h, 1, theme->on);
}

static void frame_end(void)
{
    lpl_calibrate();
    gsKit_queue_exec(gs);
    gsKit_sync_flip(gs);
    gsKit_TexManager_nextFrame(gs);
}

/* logo centred at the top; returns the y below it */
static int draw_logo(int y, int w)
{
    int h = w * LOGO_H / LOGO_W, x = (gs->Width - w) / 2;
    gsKit_TexManager_bind(gs, &t_logo);
    if (theme == themes) gsKit_set_primalpha(gs, GS_SETREG_ALPHA(0, 2, 2, 1, 0x80), 0);    /* additive: opaque black sheet, like the game */
    gsKit_prim_sprite_texture(gs, &t_logo, x, y, 0, 0, x + w, y + h, LOGO_W, LOGO_H, 1, WHITE);
    gsKit_set_primalpha(gs, GS_SETREG_ALPHA(0, 1, 0, 1, 0), 0);
    return y + h;
}

#define ROW 26
#define MENU_SAFE 32
#define MENU_LOGO_MIN 120

/* a menu row centred on x = xc */
static void row_at(int xc,int y,int sel,const char *s,u64 col)
{
    int w=text_w(s)+24;if(w>gs->Width-48)w=gs->Width-48;
    if(sel)gsKit_prim_sprite(gs,xc-w/2,y+3,xc+w/2,y+ROW+1,1,theme->bar);
    text_fit(xc-(w-24)/2,y,s,sel?C_SEL:col,w-24);
}

static void row(int y, int sel, const char *s, u64 col) { row_at(gs->Width / 2, y, sel, s, col); }

/* styles that have songs (the Songs submenu) */
static int vis_style[MAXSTYLE], n_vis;

/* Profile management is parked. Keep the selected compact profile and its
 * guarded first-start/recovery path; ordinary navigation does not expose it. */
#define AUTOBOOT_ROW 4
#define ALL_SONGS_ROW 5
#define REMOD_GAS_ROW 6         /* only with the ReMOD pnach present: its MOD MENU replacement for gauge auto shift */
#define VOICE_ROW 7             /* only with arcade folder voices imported */
#define ACCURACY_ROW 9          /* the same */
#define USB_ROW 10
#define EVENT_ROW 8             /* only for a PS2 game */
#ifdef USB_HID
#define MAIN_BASE_ROWS 11
#else
#define MAIN_BASE_ROWS 10
#endif
static int row_hidden(int r) { return (r == REMOD_GAS_ROW && !remod_present()) || (r == VOICE_ROW && (!voices_present || voice_fixed())) || ((r == EVENT_ROW || r == ACCURACY_ROW) && !home); }
#ifdef PORTABLE_LAUNCHER
#define MAIN_ROWS (MAIN_BASE_ROWS+1)
#define DL_LOCATION_ROW MAIN_BASE_ROWS
#else
#define MAIN_ROWS MAIN_BASE_ROWS
#endif
static void draw_main(int cur)
{
    char b[160];
    int compact=gs->Height<480,step=compact?28:32;
    int i,on=0,y,logo_w=compact?170:220;
    int footer_rows=2;
#ifdef USB_HID
    footer_rows=3;
#endif
    /* keep the footer inside the TV-safe area: shrink the logo, then the row step */
    int safe=gs->Height-2*MENU_SAFE,fixed=12+12+(footer_rows-1)*ROW+FONT_CELL;
    int room=safe-fixed-MAIN_ROWS*step;
    if(room<logo_w*LOGO_H/LOGO_W)logo_w=room*LOGO_W/LOGO_H;
    if(logo_w<MENU_LOGO_MIN){
        logo_w=MENU_LOGO_MIN;
        step=(safe-fixed-logo_w*LOGO_H/LOGO_W)/MAIN_ROWS;
        if(step<ROW)step=ROW;
    }
    int total=logo_w*LOGO_H/LOGO_W+fixed+MAIN_ROWS*step;
    frame_begin();
    y=MENU_SAFE+(safe-total)/2;
    if(y<MENU_SAFE/2)y=MENU_SAFE/2;
    y = draw_logo(y, logo_w) + 12;
    int rows = 0;
    for (i = 0; i < MAIN_ROWS; i++) rows += !row_hidden(i);
    pane(72, y - 5, gs->Width - 144, rows * step + 6);
    snprintf(b, sizeof b, "Video:  < %s >", VIDEO[video]);
    row(y, cur == 0, b, C_TEXT); y += step;
    for (i = on = 0; i < n_vis; i++) on += styles[vis_style[i]].on;
    snprintf(b, sizeof b, "Songs  (%d of %d folders on)  >", on, n_vis);
    row(y, cur == 1, b, C_TEXT); y += step;
    snprintf(b, sizeof b, "Skin settings  (lane %s%d)  >", LANE_SHOWN);
    row(y, cur == 2, b, C_TEXT); y += step;
    snprintf(b,sizeof b,"Autosave: < %s >",save_batch?"after play":"native exits");
    row(y,cur==3,b,C_TEXT); y+=step;
    snprintf(b,sizeof b,"Autoboot: < %s >",autoboot?"ON":"OFF");
    row(y,cur==AUTOBOOT_ROW,b,C_TEXT); y+=step;
    snprintf(b,sizeof b,"Folders show: < %s >",all_songs?"every song":"selected difficulty only");
    row(y,cur==ALL_SONGS_ROW,b,C_TEXT); y+=step;
    if(remod_present()){
        snprintf(b,sizeof b,"Gauge auto shift: < %s >",remod_gas?"ON":"OFF");
        row(y,cur==REMOD_GAS_ROW,b,C_TEXT); y+=step;
    }
    if(voices_present){
        snprintf(b,sizeof b,"Folder voices: < %s >",VOICE_NAMES[voice_set()]);
        row(y,cur==VOICE_ROW,b,C_TEXT); y+=step;
    }
    if(home){
        snprintf(b,sizeof b,"Unlockable songs: < %s >",event_open?"all open":"to be won");
        row(y,cur==EVENT_ROW,b,C_TEXT); y+=step;
        snprintf(b,sizeof b,"Accuracy mode: < %s >",accurate?"ON":"OFF");
        row(y,cur==ACCURACY_ROW,b,C_TEXT); y+=step;
    }
#ifdef USB_HID
    row(y,cur==USB_ROW,"Bind USB controller  >",C_TEXT);y+=step;
#endif
#ifdef PORTABLE_LAUNCHER
    row(y,cur==DL_LOCATION_ROW,"Change game file location  >",C_TEXT);y+=step;
#endif
    y+=12;
#ifdef PORTABLE_LAUNCHER
    if(cur==DL_LOCATION_ROW){
        text_c(y,dl_location_notice[0]?dl_location_notice:"Choose another folder; restart required",C_DIM);
        text_fit(24,y+ROW,dl_location_changed?dl_next_game:DEV,C_DIM,gs->Width-48);
    }else{
#endif
    text_c(y,"UP / DOWN  select     LEFT / RIGHT  change     X  open",C_DIM);
    text_c(y+ROW,cur==3?(save_batch?"After FREE results; requires AUTOSAVE":"Uses in-game AUTOSAVE at native exits"):
           cur==AUTOBOOT_ROW?"Starts the game; hold START while it loads for this menu":
           cur==ALL_SONGS_ROW?(all_songs?"A song without the difficulty shows its next lower chart":"As in EMPRESS"):
           cur==REMOD_GAS_ROW?"EX-HARD > HARD > GROOVE > EASY > A-EASY (FREE)":
           cur==VOICE_ROW?(voice_set()?"The arcade narrator for every folder it names":"EMPRESS's own, arcade for newer styles"):
           cur==EVENT_ROW?(event_open?"The home version and event songs without winning them":"Win the home version and event songs by playing"):
           cur==ACCURACY_ROW?(accurate?"The play options of EMPRESS and of the arcade":"Those of EMPRESS and the arcade, and the added ones"):
           "START  build and play",C_DIM);
#ifdef PORTABLE_LAUNCHER
    }
#endif
#ifdef USB_HID
    text_c(y+ROW*2,mui_navigation?"DualShock + USB 1/2/6; SELECT: KOC BM":"DualShock + USB 1/2/6; SELECT: KOC pad",C_DIM);
#endif
    frame_end();
}

/* submenu cell: on/off tag in its own colour (stays readable on the highlighted row) + name */
static void cell(int x, int w, int y, int sel, int on, const char *name)
{
    const char *tag = on ? "ON" : "off";
    if (sel) gsKit_prim_sprite(gs, x, y + 3, x + w, y + ROW + 1, 1, theme->bar);
    text(x + 10, y, tag, on ? C_ON : C_DIM);
    text_fit(x + 10 + text_w("off") + 14,y,name,sel?C_SEL:on?C_TEXT:C_DIM,w-text_w("off")-34);
}

/* submenu 1 = mods, 2 = songs (two columns when long) */
static int sub_n(int sub) { return (sub == 1 ? n_mods : n_vis)+1; }
static int sub_cols(int sub) { return sub == 2 && n_vis > 9 ? 2 : 1; }

static void draw_sub(int sub,int cur)
{
    char b[160];int n=sub_n(sub),cols=sub_cols(sub),per=(n+cols-1)/cols;
    int capacity=(gs->Height-48-(ROW+12)-(2*ROW+12))/ROW;
    int visible=per<capacity?per:capacity,top=0;
    if(per && cur%per>=visible)top=cur%per-visible+1;
    int cw=cols==1?420:(gs->Width-48)/2,x0=(gs->Width-cols*cw)/2;
    int total=(ROW+12)+(visible?visible:1)*ROW+12+ROW+FONT_CELL;
    int y=(gs->Height-total)/2;if(y<24)y=24;
    frame_begin();
    snprintf(b,sizeof b,per>visible?"%s  (%d-%d / %d rows)":"%s",sub==1?"MODS":"SONGS",top+1,top+visible,per);
    text_c(y,b,C_HEAD);y+=ROW+12;
    pane(x0-8,y-6,cols*cw+16,(visible?visible:1)*ROW+14);
    for(int i=0;i<n;i++){
        int c=i/per,r=i%per;if(r<top || r>=top+visible)continue;
        int yy=y+(r-top)*ROW;
        if(i==n-1){row_at(x0+c*cw+(cw-8)/2,yy,cur==i,"Exit",C_TEXT);continue;}
        if(sub==1)cell(x0+c*cw,cw-8,yy,cur==i,mods[i].on,mods[i].name);
        else{style_t *st=&styles[vis_style[i]];snprintf(b,sizeof b,"%s  (%d)",st->name,st->n);cell(x0+c*cw,cw-8,yy,cur==i,st->on,b);}
    }
    if(!n)text_c(y,sub==1?"(mods.txt is empty)":"(no song folders found)",C_DIM);
    y+=(visible?visible:1)*ROW+12;
    text_c(y,cols>1?"UP / DOWN  select     LEFT / RIGHT  column":"UP / DOWN  select     X  on / off",C_DIM);
    text_c(y+ROW,cols>1?"X  on / off     O  back     START  play":"O  back     START  play",C_DIM);
    frame_end();
}

/* ---- Skin settings screen: settings on the left, live playfield preview on the right ----
 * Preview art = the game's own sprites (an enabled mod's file for the container's sectors first, like the game will
 * load them): lane = skin #67 (SP 1P) sprite 3, keybeams = #109 sprites 7 / 9 / 11 (turntable / white / black key,
 * anims 0x19 / 0x1a / 0x18). Keys are pressed by a fixed demo pattern; each beam runs the game's logic (FUN_001fe040:
 * a press restarts the animation at frame 2, holding keeps it at 3..4) and its scale keys (sy 0 -> 100 % over frames
 * 0..6, then sx 100 -> 0 % over 6..20). The preview anchors every animation phase at the judge line and clips
 * notes/beams (with proportional UVs) to the lane. */
static GSTEXTURE t_lane, t_beam[3], t_note[3];   /* notes: turntable / white / black */
static int prev_state;                            /* 0 = not loaded / mods changed, 1 = ok, -1 = failed */
static int notes_for = -1;                        /* note_skin the note textures show (-1 = reload) */

/* the game's own copy of disc sectors lba.. (n of them): the EMPRESS/base.txt extent holding them (E lba sectors
 * size path, the path from the MEGAMIX root), as the build reads the disc. The preview looked for EMPRESS/D/<idx>.bin,
 * which no install has, so it never showed. */
static u8 *d1_base(u32 lba, u32 n, int *len)
{
    char *b = slurp("EMPRESS/base.txt", 0), *p, *l, *q;
    u8 *out = 0;
    if (!b || !n || n > 4096) { free(b); return 0; }
    p = b;
    while ((l = line(&p))) {
        u32 start, count;
        char full[256];
        FILE *f;
        if (l[0] != 'E' || l[1] != ' ') continue;
        start = strtoul(l + 2, &q, 10); count = strtoul(q, &q, 10); strtoul(q, &q, 10);
        while (*q == ' ') q++;
        if (lba < start || lba + n > start + count) continue;
        snprintf(full, sizeof full, "%s%s", DEV, q);
        if ((f = fopen(full, "rb"))) {
            if ((out = malloc(n * 2048)) && (fseek(f, (long)(lba - start) * 2048, SEEK_SET) ||
                fread(out, 1, n * 2048, f) != n * 2048)) { free(out); out = 0; }
            fclose(f);
        }
        break;
    }
    free(b);
    if (out && len) *len = (int)(n * 2048);
    return out;
}

/* data1 container idx as the game will load it: a C line (all its mods on) or E line of an enabled mod that covers
 * its first sector, else the game's own (d1_base) */
static u8 *d1_load(int idx, int *len)
{
    char path[160], *b, *p, *l;
    u8 e[16];
    u32 lba = 0;
    int i, pass;
    FILE *f = fopen(game_path("EMPRESS/SLPM_552.21"), "rb");
    if (f) {
        fseek(f, DATA1_TAB - 0x100000 + 0x80 + idx * 16, SEEK_SET);
        if (fread(e, 1, 16, f) == 16) lba = DATA1_LBA + (e[4] | e[5] << 8 | e[6] << 16 | (u32)e[7] << 24);
        fclose(f);
    }
    for (pass = 0; pass < 2 && lba; pass++)
        for (i = 0; i < n_mods; i++) {
            if (!mods[i].on) continue;
            snprintf(path, sizeof path, "mods/%s/mod.txt", mods[i].dir);
            if (!(b = slurp(path, 0))) continue;
            p = b;
            while ((l = line(&p))) {
                char *q = l + 2, who[128];
                if (l[0] != (pass ? 'E' : 'C') || l[1] != ' ') continue;
                if (!pass) {
                    snprintf(who, sizeof who, "%.*s", (int)strcspn(q, " "), q);
                    if (!mods_on(who)) continue;
                    q += strlen(who);
                }
                if (strtoul(q, &q, 10) != lba) continue;
                strtoul(q, &q, 10); strtoul(q, &q, 10);
                while (*q == ' ') q++;
                snprintf(path, sizeof path, "%s", q);
                free(b);
                return (u8 *)slurp(path, len);
            }
            free(b);
        }
    return lba ? d1_base(lba, e[8] | e[9] << 8 | e[10] << 16 | (u32)e[11] << 24, len) : 0;
}

static int sprite_tex(GSTEXTURE *t, const u8 *cont, int len, int sprite, int filter)
{
    int w, h;
    u32 *px = cont ? cont_sprite_rgba(cont, len, sprite, &w, &h) : 0;
    if (!px) return -1;
    if (t->Mem) gsKit_TexManager_invalidate(gs, t);  /* reload (mods changed): drop the GS copy too */
    free(t->Mem);
    t->Mem = memalign(128, w * h * 4);
    if (!t->Mem) { free(px); return -1; }
    memcpy(t->Mem, px, w * h * 4);
    free(px);
    t->Width = w; t->Height = h; t->PSM = GS_PSM_CT32; t->Filter = filter;
    return 0;
}

/* a note skin sprite file (mk_note_skins.py: own palette) as a texture */
static int spr_tex(GSTEXTURE *t, const char *path)
{
    spr_t s;
    int len, i;
    u8 *b = spr_file(path, &s, &len);
    u32 *px;
    if (!b || !s.pal) { free(b); return -1; }
    if (t->Mem) gsKit_TexManager_invalidate(gs, t);
    free(t->Mem);
    if (!(px = t->Mem = memalign(128, s.w * s.h * 4))) { free(b); return -1; }
    for (i = 0; i < s.w * s.h; i++) {
        int v = s.px[i], at = (v ^ ((((v >> 3) ^ (v >> 4)) & 1) * 0x18)) * 4;
        px[i] = s.pal[at] | s.pal[at + 1] << 8 | s.pal[at + 2] << 16 | (u32)s.pal[at + 3] << 24;
    }
    free(b);
    t->Width = s.w; t->Height = s.h; t->PSM = GS_PSM_CT32; t->Filter = GS_FILTER_LINEAR;
    return 0;
}

/* note textures of the current note skin: EMPRESS's own = #109 sprites 601 / 606 / 610 (as the mods provide it) */
static int notes_load(void)
{
    static const char *kind[3] = { "turn", "white", "black" };
    static const int spr[3] = { 601, 606, 610 };
    char path[96];
    int k, len, bad = 0;
    u8 *d = d1_load(109, &len);
    if (note_skin) {
        const char *lanes = notes_wide(d, len, spr[1]) ? "wide" : "narrow";
        for (k = 0; k < 3; k++) {
            snprintf(path, sizeof path, "skins/notes/%s/%s_%s.spr", nskins[note_skin - 1].dir, lanes, kind[k]);
            bad |= spr_tex(&t_note[k], path);
        }
    } else for (k = 0; k < 3; k++) bad |= sprite_tex(&t_note[k], d, len, spr[k], GS_FILTER_LINEAR);
    free(d);
    notes_for = note_skin;
    return bad;
}

static void preview_load(void)
{
    static const int beam_spr[3] = { 7, 9, 11 };
    int len, k, bad;
    u8 *d = d1_load(67, &len);
    bad = sprite_tex(&t_lane, d, len, 3, GS_FILTER_NEAREST);
    free(d);
    d = d1_load(109, &len);
    for (k = 0; k < 3; k++) bad |= sprite_tex(&t_beam[k], d, len, beam_spr[k], GS_FILTER_LINEAR);
    free(d);
    bad |= notes_load();
    prev_state = bad ? -1 : 1;
}

/* the judgement text over the preview lanes: EMPRESS's own (#183) or the chosen skin's NN.spr, placed by the same
 * tables the game uses (EMPRESS's, or the skin's `place` / `step`, judge_skins.py), cycling P-GREAT (flashing) and
 * GREAT over 1- to 4-digit combos */
static GSTEXTURE t_judge[SKIN_JUDGE_SPRITES];
static int judge_for = -2, judge_ok;
static void judge_load(void)
{
    char path[96];
    int k, len, bad = 0;
    if (judge_skin) {
        for (k = 0; k < SKIN_JUDGE_SPRITES; k++) {
            snprintf(path, sizeof path, "skins/judge/%s/%02d.spr", jskins[judge_skin - 1].dir, k);
            bad |= spr_tex(&t_judge[k], path);
        }
    } else {
        u8 *d = d1_load(183, &len);
        for (k = 0; k < SKIN_JUDGE_SPRITES; k++) bad |= sprite_tex(&t_judge[k], d, len, k, GS_FILTER_LINEAR);
        free(d);
    }
    judge_for = judge_skin;
    judge_ok = !bad;
}
static void judge_sprite(GSTEXTURE *tx, int x, int y)
{
    gsKit_TexManager_bind(gs, tx);
    gsKit_prim_sprite_texture(gs, tx, x, y, 0, 0, x + tx->Width, y + tx->Height, tx->Width, tx->Height, 3, WHITE);
}
static void judge_preview(int x0, int y0, int t)
{
    static const short native[12] = { 46, 39, 32, 25, 53, 46, 39, 34, 131, 122, 113, 104 };
    static const int combos[4] = { 7, 58, 371, 1234 };
    const jskin_t *k = judge_skin ? &jskins[judge_skin - 1] : 0;
    const short *place = k && k->placed ? k->place : native;
    int phase = (t / 90) % 8, pgreat = phase < 4, colour = pgreat ? (t / 4) % 3 : 3, n, i, step;
    int base = x0 + 72 - 97, y = y0 + 218;               /* EMPRESS centres word + combo 97 px from its base */
    char digits[8];
    if (judge_for != judge_skin) judge_load();
    if (!judge_ok) return;
    n = snprintf(digits, sizeof digits, "%d", combos[phase % 4]);
    step = k ? k->step[n - 1] : 16;
    judge_sprite(&t_judge[pgreat ? colour : 3], base + place[n - 1], y);     /* P-GREAT blue / pink / white, GREAT */
    for (i = 0; i < n; i++)
        judge_sprite(&t_judge[7 + 4 * (digits[i] - '0') + colour], base + place[8 + n - 1] + i * step, y);
}

/* one keybeam per lane: 0 = turntable, 1..7 keys (odd = white, even = black) */
static int beam_f[8];

/* Clip destination and UVs together: tall beams and incoming notes must stay
 * inside the preview without stretching their visible portion. */
static u64 preview_colour;
static void preview_sprite_to(GSTEXTURE *tx, float x, float y, float w, float h, int x0, int y0, int bottom)
{
    float l = x, r = x + w, top = y, b = y + h;
    if (w <= 0.0f || h <= 0.0f) return;
    if (l < x0) l = x0;
    if (r > x0 + 144) r = x0 + 144;
    if (top < y0) top = y0;
    if (b > y0 + bottom) b = y0 + bottom;
    if (l >= r || top >= b) return;
    gsKit_TexManager_bind(gs, tx);
    gsKit_prim_sprite_texture(gs, tx, l, top, (l - x) * tx->Width / w, (top - y) * tx->Height / h,
                              r, b, (r - x) * tx->Width / w, (b - y) * tx->Height / h, 2, preview_colour ? preview_colour : WHITE);
}
static void preview_sprite(GSTEXTURE *tx, float x, float y, float w, float h, int x0, int y0)
{
    preview_sprite_to(tx, x, y, w, h, x0, y0, 321);
}

/* the chosen explosion pack (explosion_packs.py): its frames, each record's sprite, ticks and hit point; it plays on
 * every press at the judge line, 3/4 wide as the game draws custom explosions on narrow lanes, added to the lanes */
#define BOMB_FRAMES 64
#define RD32L(p) ((u32)(p)[0] | (u32)(p)[1] << 8 | (u32)(p)[2] << 16 | (u32)(p)[3] << 24)
static GSTEXTURE t_bomb[BOMB_FRAMES];
#define REC_KEYS 8
typedef struct { u16 first, end; short ax, ay; u8 n_zoom, n_level; short zoom[REC_KEYS][3], level[REC_KEYS][3]; } rec_t;    /* keys: tick, two values */
static rec_t bomb_rec[BOMB_FRAMES];
static int bomb_n, bomb_ticks, bomb_for = -1, bomb_t[8];
/* a record's key list: {tick, width %, height %, 0} of s16, or for its level {s16 tick, u8 opacity, u8 what is added of it} */
static int rec_keys(short (*out)[3], const u8 *meta, u32 mlen, u32 at, int level)
{
    int n = 0;
    for (; at && n < REC_KEYS && at + 8 <= mlen && (meta[at] & meta[at + 1]) != 0xff; n++, at += level ? 4 : 8) {
        out[n][0] = meta[at] | meta[at + 1] << 8;
        out[n][1] = level ? meta[at + 2] : meta[at + 2] | meta[at + 3] << 8;
        out[n][2] = level ? meta[at + 3] : meta[at + 4] | meta[at + 5] << 8;
    }
    return n;
}
/* value v (1 or 2) of a key list at a tick, 100 without one */
static float rec_at(const short (*key)[3], int n, int tick, int v)
{
    int k = 0;
    if (!n) return 100.0f;
    while (k < n && key[k][0] <= tick) k++;
    if (!k || k == n) return key[k ? n - 1 : 0][v];
    return key[k - 1][v] + (float)(key[k][v] - key[k - 1][v]) * (tick - key[k - 1][0]) / (key[k][0] - key[k - 1][0]);
}
/* the frames of a custom container's animation: each record's sprite, ticks, anchor and keys; returns how many */
static int clip_load(const u8 *d, int len, int clip, GSTEXTURE *t, rec_t *rec, int max, int filter)
{
    int mlen, n = 0;
    u8 *meta = cont_meta(d, len, &mlen);
    u32 table = meta && mlen >= 16 ? RD32L(meta + 12) + 4 * clip : ~0u;
    u32 recs = table + 4 <= (u32)mlen && table != ~0u ? RD32L(meta + table) : ~0u;
    for (; recs != ~0u && n < max && recs + 36 * (n + 1) <= (u32)mlen; n++) {
        const u8 *r = meta + recs + 36 * n;
        u16 sprite = r[2] | r[3] << 8;
        if (sprite == 0xffff || sprite_tex(&t[n], d, len, sprite, filter)) break;
        rec[n].first = r[8] | r[9] << 8; rec[n].end = r[10] | r[11] << 8;
        rec[n].ax = r[16] | r[17] << 8; rec[n].ay = r[18] | r[19] << 8;
        rec[n].n_zoom = rec_keys(rec[n].zoom, meta, mlen, RD32L(r + 24), 0); rec[n].n_level = rec_keys(rec[n].level, meta, mlen, RD32L(r + 28), 1);
    }
    free(meta);
    return n;
}
static void bomb_load(void)
{
    int k = bomb_index(), len, i;
    u8 *d;
    bomb_for = bomb_pack;
    bomb_n = 0;
    for (i = 0; i < 8; i++) bomb_t[i] = 0x7fffff;      /* none playing until the next press */
    if (k < 0 || !(d = (u8 *)slurp(bombs[k].path, &len))) return;
    bomb_n = clip_load(d, len, 0, t_bomb, bomb_rec, BOMB_FRAMES, GS_FILTER_NEAREST);
    bomb_ticks = bombs[k].ticks;
    free(d);
}
static void bomb_draw(int i, float cx, int x0, int y0)
{
    int f, bt = bomb_t[i]++;
    if (bt >= bomb_ticks) return;
    for (f = 0; f < bomb_n; f++)
        if (bt >= bomb_rec[f].first && bt < bomb_rec[f].end) {
            GSTEXTURE *tx = &t_bomb[f];
            /* down to the frame's edge: some explode into the keys below the judge line */
            preview_sprite_to(tx, cx - bomb_rec[f].ax * 0.75f, y0 + 319 - bomb_rec[f].ay, tx->Width * 0.75f, tx->Height,
                              x0, y0, 331);
            return;
        }
}

/* the chosen lane cover's narrow art (lane_covers.py), shown at half size beside the preview */
static GSTEXTURE t_cover;
static int cover_for = -1, cover_ok;
static void cover_preview(int x, int y)
{
    int k = cover_index(), len;
    if (cover_for != cover_pack) {
        u8 *d = k >= 0 && covers[k].narrow[0] ? (u8 *)slurp(covers[k].narrow, &len) : 0;
        cover_ok = d && !sprite_tex(&t_cover, d, len, 0, GS_FILTER_LINEAR);
        free(d);
        cover_for = cover_pack;
    }
    text(x - 4, y - ROW - 2, "COVER", C_DIM);
    gsKit_prim_sprite(gs, x - 2, y - 2, x + 74, y + 163, 1, theme->edge);
    if (!cover_ok) { text(x + 2, y + 70, k < 0 ? "in-game" : "missing", C_DIM); return; }
    gsKit_TexManager_bind(gs, &t_cover);
    gsKit_prim_sprite_texture(gs, &t_cover, x, y, 0, 0, x + 72, y + 160.5f, t_cover.Width, t_cover.Height, 2, WHITE);
}

/* the chosen lane beams (lane_beams.py): turntable, white, blue, in the wide lanes' size */
#define BEAM_FRAMES 16
static GSTEXTURE t_beam_pack[3][BEAM_FRAMES];
static rec_t beam_rec[3][BEAM_FRAMES];
static int beam_for = -1, beam_n[3];
static void beam_load(void)
{
    int n = beam_index(), len;
    u8 *d = n >= 0 ? (u8 *)slurp(beams[n].path, &len) : 0;
    for (int k = 0; k < 3; k++) beam_n[k] = d ? clip_load(d, len, k, t_beam_pack[k], beam_rec[k], BEAM_FRAMES, GS_FILTER_LINEAR) : 0;
    free(d);
    beam_for = beam_pack;
}
static void beam_draw(int k, int tick, float x, int lane, int x0, int y0)
{
    static const int width[3] = { 48, 26, 22 }, anchor[3] = { 24, 13, 11 };
    float narrow = (float)lane / width[k];
    for (int n = 0; n < beam_n[k]; n++) {
        const rec_t *r = &beam_rec[k][n];
        GSTEXTURE *tx = &t_beam_pack[k][n];
        if (tick < r->first || tick >= r->end) continue;
        float w = rec_at(r->zoom, r->n_zoom, tick, 1) / 100.0f, h = rec_at(r->zoom, r->n_zoom, tick, 2) * beam_len / 1000.0f;
        gsKit_set_primalpha(gs, r->level[0][1] + r->level[0][2] > 100 ? GS_SETREG_ALPHA(0, 2, 0, 1, 0) : GS_SETREG_ALPHA(0, 1, 0, 1, 0), 0);    /* added to the lane, or over it */
        preview_colour = RGBA(0x80, 0x80, 0x80, (int)(rec_at(r->level, r->n_level, tick, 1) * 1.28f));
        preview_sprite(tx, x + (anchor[k] - r->ax * w) * narrow, y0 + 321 - r->ay * h, tx->Width * w * narrow, tx->Height * h, x0, y0);
    }
    preview_colour = 0;
    gsKit_set_primalpha(gs, GS_SETREG_ALPHA(0, 1, 0, 1, 0), 0);
}

static void preview_draw(int x0, int y0, int t)
{
    static const int lane_x[8] = { 0, 31, 49, 63, 81, 95, 113, 127 };
    static const int lane_w[8] = { 30, 17, 13, 17, 13, 17, 13, 17 };
    static int held_old;
    int i, held = 0;
    u32 c = lane_tint() & 0xff;
    gsKit_prim_sprite(gs, x0 - 6, y0 - 6, x0 + 150, y0 + 333, 1, theme->edge);    /* frame */
    gsKit_prim_sprite(gs, x0 - 4, y0 - 4, x0 + 148, y0 + 331, 1, RGBA(0x00, 0x00, 0x00, 0x80));
    gsKit_TexManager_bind(gs, &t_lane);
    gsKit_prim_sprite_texture(gs, &t_lane, x0, y0, 0, 0, x0 + t_lane.Width, y0 + t_lane.Height,
                              t_lane.Width, t_lane.Height, 1, RGBA(c, c, c, 0x80));
    if (notes_for != note_skin && notes_load()) prev_state = -1;
    for (i = 0; i < 8; i++) {                        /* demo pattern: lane i pressed for hold_i of every period_i */
        int period = 41 + i * 13, hold = 4 + (i * 7) % 23, T;
        GSTEXTURE *tn = &t_note[i == 0 ? 0 : (i & 1) ? 1 : 2];
        float nh = 6.0f * note_h / 10.0f;            /* note height on screen: EMPRESS's 6 rows x the setting */
        if ((t + i * 17) % period < hold) held |= 1 << i;
        /* the notes of this lane's coming presses, falling 4 px a frame onto the judge line (behind the beams) */
        for (T = t + (period - (t + i * 17) % period) % period; T <= t + 82; T += period) {
            float yb = y0 + 320 - (T - t) * 4.0f;    /* the note's bottom (like the game: on the measure line) */
            preview_sprite(tn, x0 + lane_x[i], yb - nh, lane_w[i], nh, x0, y0);
        }
    }
    if (beam_for != beam_pack) beam_load();
    int arcade = beam_n[0] && beam_n[1] && beam_n[2];
    for (i = 0; i < 8; i++) {
        int k = i == 0 ? 0 : (i & 1) ? 1 : 2, f;
        float sx, sy, w, h, x;                       /* sub-pixel like the game (no 1-px jitter while narrowing) */
        GSTEXTURE *tx = &t_beam[k];
        if ((held & ~held_old) >> i & 1) beam_f[i] = 2;                   /* press */
        if ((held >> i & 1) && beam_f[i] > (arcade ? 2 : 3)) beam_f[i] = arcade ? 4 : 3;       /* held: as beam_hook */
        f = ++beam_f[i];
        if (f > 1000) beam_f[i] = f = 1000;
        if (arcade) { beam_draw(k, f, x0 + lane_x[i], lane_w[i], x0, y0); continue; }
        sy = f >= 6 ? 1.0f : f / 6.0f;
        sx = f <= 6 ? 1.0f : f >= 20 ? 0.0f : 1.0f - (f - 6) / 14.0f;
        w = lane_w[i] * sx;
        h = 256.0f * beam_len / 10.0f * sy;
        x = x0 + lane_x[i] + (lane_w[i] - w) / 2.0f;
        if (w > 0.0f && sy > 0.0f) {
            preview_sprite(tx, x, y0 + 321 - h, w, h, x0, y0);
        }
    }
    if (bomb_for != bomb_pack) bomb_load();
    if (bomb_n) {
        gsKit_set_primalpha(gs, GS_SETREG_ALPHA(0, 2, 2, 1, 0x80), 0);    /* additive, as the game draws them */
        for (i = 0; i < 8; i++) {
            if ((held & ~held_old) >> i & 1) bomb_t[i] = 0;
            bomb_draw(i, x0 + lane_x[i] + lane_w[i] / 2.0f, x0, y0);
        }
        gsKit_set_primalpha(gs, GS_SETREG_ALPHA(0, 1, 0, 1, 0), 0);
    }
    held_old = held;
    gsKit_prim_sprite(gs, x0, y0 + 317, x0 + 144, y0 + 321, 3, RGBA(0x80, 0x10, 0x10, 0x80));      /* judge line */
    judge_preview(x0, y0, t);
}

/* the settings rows: value, range, SQUARE default; MUSIC_SKIN_ROW (only with music) cycles select_music. Notes, judgement, explosion,
 * lane cover and keybeams with their length are chosen in the game's own CUSTOMIZE (choice_list.c); the preview beside the rows shows them. */
enum { LANE_SKIN_ROW, NOTE_HEIGHT_SKIN_ROW, FRAME_SKIN_ROW, SCORE_SKIN_ROW, MUSIC_SKIN_ROW, MENU_SKIN_ROW, LIFT_SKIN_ROW, SKIN_ROWS };
/* rows with nothing to choose: Frame without an installed frame pack */
static int skin_hidden(int k)
{
    return (k == FRAME_SKIN_ROW && frame_available == 1) || (k == MUSIC_SKIN_ROW && !n_musics) || (k == MENU_SKIN_ROW && menu_looks == 1);
}
static void skin_row(int k, int **v, int *lo, int *hi, int *def)
{
    static int *const val[SKIN_ROWS] = { &lane_b, &note_h, &frame_pack, &shared_customize.ex_score, [MENU_SKIN_ROW] = &menu_choice, [LIFT_SKIN_ROW] = &lift_classic };
    static const int l[SKIN_ROWS] = { 0, SKIN_NOTE_MIN }, d[SKIN_ROWS] = { 10, 10 }, h[SKIN_ROWS] = { SKIN_LANE_MAX, SKIN_NOTE_MAX, FRAME_COUNT - 1, 1, 0, MENU_COUNT - 1, 1 };
    *v = val[k]; *lo = l[k]; *def = d[k]; *hi = h[k];
}

static void draw_skin(int cur, int t)
{
    char b[96];
    int y, x = 40, w = 310, i, px = gs->Width - 200, py = (gs->Height - 321) / 2;
    int lines = 5, step;                            /* the title, Exit and the keys, then every row to choose */
    for (i = 0; i < SKIN_ROWS; i++) lines += !skin_hidden(i);
    step = (gs->Height - 2 * MENU_SAFE) / lines;
    if (step > ROW + 8) step = ROW + 8;
    frame_begin();
    y = (gs->Height - lines * step) / 2;
    text(x, y, "SKIN SETTINGS", C_HEAD); y += step;
    for (i = 0; i < SKIN_ROWS; i++) {
        if (i == LANE_SKIN_ROW) snprintf(b, sizeof b, "Lane brightness      < %s%d >", LANE_SHOWN);
        if (i == NOTE_HEIGHT_SKIN_ROW) snprintf(b, sizeof b, "Note height          < %d.%d >", note_h / 10, note_h % 10);
        if (i == FRAME_SKIN_ROW) snprintf(b, sizeof b, "Frame  < %s >", FRAME_NAME[frame_pack]);
        if (i == SCORE_SKIN_ROW) snprintf(b, sizeof b, "Score display  < %s >", shared_customize.ex_score ? "EX SCORE" : "SCORE");
        if (i == MENU_SKIN_ROW) snprintf(b, sizeof b, "Menus  < %s >", menu_name(menu_choice));
        if (i == LIFT_SKIN_ROW) snprintf(b, sizeof b, "Under LIFT  < %s >", lift_classic ? "BLACK (CLASSIC)" : "LANE COVER");
        if (skin_hidden(i)) continue;
        if (i == MUSIC_SKIN_ROW) {
            int n = music_index();
            snprintf(b, sizeof b, "Select music  < %s >", n < 0 ? LOOK_NAME[menu_music >> menu_look & 1 ? menu_look : 0] : musics[n].name);
        }
        if (cur == i) gsKit_prim_sprite(gs, x - 10, y + 1, x + w, y + (step < ROW ? step : ROW) + 1, 1, theme->bar);
        text(x, y, b, cur == i ? C_SEL : C_TEXT); y += step;
    }
    if (cur == SKIN_ROWS) gsKit_prim_sprite(gs, x - 10, y + 1, x + w, y + (step < ROW ? step : ROW) + 1, 1, theme->bar);
    text(x, y, "Exit", cur == SKIN_ROWS ? C_SEL : C_TEXT); y += step;
    text(x, y, "LEFT / RIGHT  change", C_DIM); y += step;
    text(x, y, "SQUARE  back to default", C_DIM); y += step;
    text(x, y, "O  back     START  play", C_DIM);
    if (frame_pack) text(px - 15, py - ROW, frame_pack > FRAME_ARCADE ? "SP AND DP IN GAME" : "P1 WIDE SP IN GAME", C_DIM);
    if (n_covers) cover_preview(px - 84, py + 80);
    if (prev_state > 0) preview_draw(px, py, t);
    else text(px - 40, py + 140, prev_state < 0 ? "(no preview: art not found)" : "loading...", C_DIM);
    frame_end();
}

/* build progress: logo, title, an EMPRESS-coloured bar (magenta -> pink with a light top edge), percent + step.
 * Redrawn only when the percent moves by 2 or the step changes (every redraw waits for a vsync). */
static void progress(int pct, const char *what)
{
    static int last = -100;
    static const char *last_what;
    char b[96];
    int logo = gs->Height >= 480 ? 360 : 320, bw = 420, bh = 18, x, y, fw;
    static clock_t phase_at;
    if (what != last_what || pct >= 100) {        /* debug log: how long each build stage took */
        clock_t now = clock();
        if (last_what) logf_("stage %s: %lu ms\n", last_what, (unsigned long)((now - phase_at) * 1000.0 / CLOCKS_PER_SEC));
        phase_at = now;
    }
    if (pct < last + 2 && what == last_what && pct < 100) return;
    if(log_stream && (what!=last_what || pct==100))fflush(log_stream);
    last = pct; last_what = what;
    if (pct > 100) pct = 100;
    frame_begin();
    y = (gs->Height - (logo * LOGO_H / LOGO_W + 16 + ROW + 12 + bh + 12 + ROW)) / 2;
    y = draw_logo(y, logo) + 16;
    text_c(y, "building the song list", C_TEXT); y += ROW + 12;
    x = (gs->Width - bw) / 2;
    gsKit_prim_sprite(gs, x - 2, y - 2, x + bw + 2, y + bh + 2, 1, theme->frame);     /* frame */
    gsKit_prim_sprite(gs, x, y, x + bw, y + bh, 1, theme->track);                     /* track */
    fw = bw * pct / 100;
    if (fw > 0) {
        gsKit_prim_quad_gouraud(gs, x, y, x + fw, y, x, y + bh, x + fw, y + bh, 1,
                                theme->done[0], theme->done[1], theme->done[2], theme->done[3]);
        gsKit_prim_sprite(gs, x, y, x + fw, y + 2, 1, theme->light);                  /* top edge */
    }
    y += bh + 12;
    snprintf(b, sizeof b, "%d%%   %s", pct, what);
    text_c(y, b, C_DIM);
    frame_end();
}

/* full-screen message: logo + centred lines of `msg` */
static void message(const char *msg,const char *footer);
/* Autoboot: half a second to hold START (any controller) for this menu; 1 = start the game */
static int autoboot_go(void)
{
    for (int frame = 0; frame < 30; frame++) {
        message("Autoboot enabled", "Hold START to enter launcher options");
        if (pad_get() & PAD_START)
            return 0;
    }
    return 1;
}
static void message(const char *msg,const char *footer)
{
    static char buf[sizeof log_];char *p=buf,*l,*lines[12];
    int logo=gs->Height<480?140:180,logo_h=logo*LOGO_H/LOGO_W,n=0;
    int cap=(gs->Height-48-logo_h-12-(footer?FONT_CELL+8:0))/ROW;
    if(cap>12)cap=12;if(cap<1)cap=1;
    snprintf(buf,sizeof buf,"%s",msg);
    while((l=line(&p))){if(n==cap){for(int i=1;i<n;i++)lines[i-1]=lines[i];n--;}lines[n++]=l;}
    int total=logo_h+12+n*ROW+(footer?FONT_CELL+8:0),y=(gs->Height-total)/2;
    if(y<24)y=24;frame_begin();y=draw_logo(y,logo)+12;
    for(int i=0;i<n;i++){text_c(y,lines[i],C_TEXT);y+=ROW;}
    if(footer)text_c(y+8,footer,C_ON);frame_end();
}

#ifdef HARDWARE_BENCH
static void bench_report(const char *text){message(text,BENCH_LABEL " boot trace");}
#endif
#ifdef MMCE_BENCH
void msp_boot_progress(const char *name,int id,int result)
{
 char text[96];
 if(id<0&&result==0)snprintf(text,sizeof text,"profiler: loading %s...",name);
 else snprintf(text,sizeof text,"profiler: %s id=%d start=%d",name,id,result);
 message(text,"R125 handoff; network remains inactive");
 bench_boot_note("N01 %s",text);bench_boot_flush_log();
}
#endif

#ifdef USB_HID
static GSTEXTURE *mui_picture(unsigned type)
{
    static GSTEXTURE art[3];
    static int loaded[3];
    if (!loaded[type]) {
        int len;
        u8 *data = d1_load(309, &len);
        loaded[type] = sprite_tex(art + type, data, len, type == MK_DUALSHOCK ? 24 : type == MK_5KEY ? 22 : 23, GS_FILTER_LINEAR) ? -1 : 1;
        free(data);
    }
    return loaded[type] > 0 ? art + type : 0;
}
#define MUI_CHANGES "  (X changes)"
#define MUI_CHOOSE "Choose a control, then X to bind"
static void mui_foot(int editing);
static void mui_note(const char *s) { text(24, gs->Height - 68, s, C_DIM); }
#include "usb_input_ui.h"
static void mui_foot(int editing)
{
    if (!editing) return;
    if (mui_capture) text(24, gs->Height - 96, mui_cancel ? "> Cancel binding: press gamepad X" : "Gamepad DOWN: select Cancel binding", C_DIM);
    text(24, gs->Height - 40, "START saves   SQUARE unbinds   SELECT changes navigation", C_DIM);
}
#endif
#include "profile_manager.h"
#ifdef PORTABLE_LAUNCHER
static int dl_save_active_settings(void){
    if(cfg_save())return -1;
#ifdef USB_HID
    if(mui_save(SETTINGS_ROOT))return -1;
#endif
    return 0;
}
#include "deployment_ui.h"
#endif
int main(int argc,char **argv)
{
    int cur = 0, rows, k = 0, i, sub = 0, tick = 0;
    u32 old = 0, entry = 0;
    static char *game_argv[] = { "cdrom0:\\SLPM_552.21;1" };

#ifdef PORTABLE_LAUNCHER
    if(argc&&argv&&argv[0]&&!dl_exedir(argv[0]))strcpy(dl_boot,dl_config);
#endif
    lpl_stage(0);
    SifInitRpc(0);
    gfx_init();
#ifdef HARDWARE_BENCH
    bench_boot_set_reporter(bench_report);
    message("starting storage...",0);
    if(bench_boot_prepare(0))for(;;)message(bench_boot_status(),BENCH_LABEL " startup failed");
#endif
#ifdef PORTABLE_LAUNCHER
    pad_start();
    if(dl_setup(argc,argv))for(;;)message("Could not initialize deployment settings",cfg_error_status);
#endif
    debug_load();
#ifdef PORTABLE_LAUNCHER
    if(select_profile_mode)for(;;)message("SELECT profiling requires the existing test launcher","Set selectprofile 0 in the selected debug.cfg");
#endif
#ifdef HARDWARE_BENCH
    list_trace=launcher_debug;
    bench_boot_note("L01 read mods.txt");
#endif
    lpl_stage(1);
    message("loading lists...", 0);
    read_mods();
#ifdef HARDWARE_BENCH
    bench_boot_note("L02 read songs/styles.txt and song indexes");
#endif
    read_styles();
    read_voices();
    read_musics();
    read_bomb_packs();
    read_cover_packs();
    read_beam_packs();
#ifdef HARDWARE_BENCH
    bench_boot_note("L03 read available note skins");
#endif
    read_note_skins();
    read_judge_skins();
#ifdef HARDWARE_BENCH
    bench_boot_note("L04 read frame packs");
#endif
    read_frames(); read_menus();
    for (i = 0; i < n_styles; i++) if (styles[i].n) vis_style[n_vis++] = i;
    cfg_load();
#ifdef MMCE_BENCH
    if(mmce_boot_set_game_id(selected_game_id))save_config_error=1;
#endif
#ifdef PORTABLE_LAUNCHER
    if(portable_game_id(selected_game_id))save_config_error=1;
#endif
    gfx_apply_video();
#ifdef HARDWARE_BENCH
    bench_boot_note("L05 lists ready: %d styles / %d songs",n_styles,n_songs);
    bench_boot_note("L06 config: video=%d inputlog=%d frame=%d",video,input_mode,frame_pack);
    list_trace=0;
    bench_boot_flush_log();
    bench_boot_note("L07 initialize launcher controller");
#endif
#ifndef PORTABLE_LAUNCHER
    pad_start();
#endif
#ifdef USB_HID
#ifdef PORTABLE_LAUNCHER
    mui_load(dl_binding_import[0]?dl_binding_import:SETTINGS_ROOT);
#else
    mui_load(SETTINGS_ROOT);
#endif
    if(mui_players[0].enabled||mui_players[1].enabled){
        message("starting USB controllers...",0);mui_boot();
    }
#endif
#ifdef HARDWARE_BENCH
    bench_boot_note("L08 launcher menu ready");bench_boot_flush_log();
#endif
    pm_resume_pending();
    {unsigned any=0;for(unsigned j=0;j<16;j++)any|=save_create_uuid[j];if(profile_prompt || !any){pm_enter();sub=5;cur=0;}}
    int menu = !(autoboot && !sub && autoboot_go());
    old = 0xffffffffu;                         /* the START that opened the menu does not start the game */
    while (menu) {                                 /* sub 0 = main screen, 1 = mods, 2 = songs, 3 = skin settings */
        u32 b = pad_get(), nb = b & ~old;
        old = b;
        if(sub==5){
#ifdef USB_HID
            if(nb&PAD_SELECT){mui_navigation^=1;old=0xffffffffu;}
#endif
            if(pm_ui(nb)){sub=0;cur=0;old=0xffffffffu;}continue;
        }
#ifdef USB_HID
        if(sub==4){
            int captured=mui_capture;
            if(!captured&&(nb&PAD_SELECT)){mui_navigation^=1;old=0xffffffffu;}
            if(mui_ui(nb,pad_physical())){if(launcher_debug)mui_diagnostic_save(SETTINGS_ROOT);sub=0;cur=USB_ROW;}
            /* The binding press and its release never leak into navigation. */
            if(captured||mui_capture)old=0xffffffffu;
            continue;
        }
        if(nb&PAD_SELECT){mui_navigation^=1;old=0xffffffffu;}
        if(!sub && cur==USB_ROW && (nb&PAD_CROSS)){message("starting USB controllers...",0);mui_ensure_boot();mui_enter();sub=4;continue;}
#endif
#ifdef PORTABLE_LAUNCHER
        if(!sub&&cur==DL_LOCATION_ROW&&(nb&PAD_CROSS)){
            dl_change_game(pad_get,dl_save_active_settings);old=0xffffffffu;draw_main(cur);continue;
        }
#endif
        if(nb&PAD_START){
#ifdef PORTABLE_LAUNCHER
            if(dl_location_changed){message("Game location saved; restart launcher first",dl_next_game);continue;}
#endif
            if(pm_game_changed){message("Game ID changed; restart launcher first","Settings have been saved");continue;}
            unsigned any=0;for(unsigned j=0;j<16;j++)any|=save_create_uuid[j];
            if((profile_prompt && selected_profile.action==ML_OPEN) || !any){pm_enter();sub=5;cur=0;snprintf(pm_status,sizeof pm_status,"Create or open a profile before starting");continue;}
            break;
        }
        if (!sub) {
            if (nb & PAD_UP) do cur = (cur + MAIN_ROWS - 1) % MAIN_ROWS; while (row_hidden(cur));
            if (nb & PAD_DOWN) do cur = (cur + 1) % MAIN_ROWS; while (row_hidden(cur));
            if(cur==0 && (nb&(PAD_LEFT|PAD_RIGHT|PAD_CROSS))){
                video=(video+((nb&PAD_LEFT)?2:1))%3;gfx_apply_video();
            }
            if(cur==3 && (nb & (PAD_LEFT | PAD_RIGHT | PAD_CROSS)))save_batch^=1;
            if(cur==AUTOBOOT_ROW && (nb & (PAD_LEFT | PAD_RIGHT | PAD_CROSS)))autoboot^=1;
            if(cur==ALL_SONGS_ROW && (nb & (PAD_LEFT | PAD_RIGHT | PAD_CROSS)))all_songs^=1;
            if(cur==REMOD_GAS_ROW && (nb & (PAD_LEFT | PAD_RIGHT | PAD_CROSS)))remod_gas^=1;
            if(cur==EVENT_ROW && (nb & (PAD_LEFT | PAD_RIGHT | PAD_CROSS)))event_open^=1;
            if(cur==ACCURACY_ROW && (nb & (PAD_LEFT | PAD_RIGHT | PAD_CROSS)))accurate^=1;
            if(cur==VOICE_ROW && (nb & (PAD_LEFT | PAD_RIGHT | PAD_CROSS))){
                int d=(nb & PAD_LEFT)?VOICE_SETS-1:1;
                folder_voice=voice_set();
                do folder_voice=(folder_voice+d)%VOICE_SETS; while(!(voice_sets>>folder_voice&1));
            }
            if (cur > 0 && cur<3 && (nb & (PAD_CROSS | PAD_RIGHT))) { sub = cur+1; k = 0; }
            draw_main(cur);                          /* one frame per vsync (sync_flip) */
        } else if (sub == 3) {                       /* Skin settings */
            int *v, lo, hi, def;
            if (!prev_state) { draw_skin(k, tick); preview_load(); }
            if (nb & (PAD_CIRCLE | PAD_TRIANGLE)) { sub = 0; draw_main(cur); continue; }
            if (nb & PAD_UP) do k = (k + SKIN_ROWS) % (SKIN_ROWS+1); while (skin_hidden(k));
            if (nb & PAD_DOWN) do k = (k + 1) % (SKIN_ROWS+1); while (skin_hidden(k));
            if(k==SKIN_ROWS){if(nb&PAD_CROSS){sub=0;continue;}draw_skin(k,tick++);continue;}
            if (k == MUSIC_SKIN_ROW) {               /* 0 = EMPRESS's own, n = musics[n-1] */
                int n = music_index() + 1;
                if (nb & (PAD_LEFT | PAD_RIGHT | PAD_CROSS)) n = (n + ((nb & PAD_LEFT) ? n_musics : 1)) % (n_musics + 1);
                if (nb & PAD_SQUARE) n = 0;
                snprintf(select_music, sizeof select_music, "%s", n ? musics[n - 1].name : "");
                draw_skin(k, tick++);
                continue;
            }
            skin_row(k, &v, &lo, &hi, &def);
            int there = k == FRAME_SKIN_ROW ? frame_available : k == MENU_SKIN_ROW ? menu_looks : -1;
            if ((nb & PAD_LEFT) && *v > lo) {
                (*v)--;
                while (*v > lo && !(there & (1 << *v))) (*v)--;
            }
            if ((nb & (PAD_RIGHT|PAD_CROSS)) && (*v < hi || (nb&PAD_CROSS))) {
                int next = *v + 1;
                while (next <= hi && !(there & (1 << next))) next++;
                if (next <= hi) *v = next;
                else if(nb&PAD_CROSS)*v=lo;
            }
            if (nb & PAD_SQUARE) *v = def;
            menu_chosen();
            draw_skin(k, tick++);
        } else {
            rows = sub_n(sub);
            if (nb & (PAD_CIRCLE | PAD_TRIANGLE)) { sub = 0; draw_main(cur); continue; }
            if (rows) {
                int per = (rows + sub_cols(sub) - 1) / sub_cols(sub);
                if (nb & PAD_UP) k = (k + rows - 1) % rows;
                if (nb & PAD_DOWN) k = (k + 1) % rows;
                if (sub_cols(sub) > 1 && (nb & (PAD_LEFT | PAD_RIGHT))) k = k < per ? (k + per < rows ? k + per : rows - 1) : k - per;
                if (nb & PAD_CROSS) {
                    if(k==rows-1){sub=0;draw_main(cur);continue;}
                    if (sub == 1) { mods[k].on ^= 1; prev_state = 0; notes_for = -1; }   /* preview art may change */
                    else styles[vis_style[k]].on ^= 1;
                }
            }
            draw_sub(sub, k);
        }
    }
    lpl_stage(2);
    if(cfg_save())for(;;)message("Launcher settings were not saved",cfg_error_status);
#ifdef PORTABLE_LAUNCHER
    if(dl_locator(1))for(;;)message("Game location was not saved","Could not update megamix.path beside the executable");
#endif
#ifdef USB_HID
    if(mui_save(SETTINGS_ROOT))for(;;)message("Controller settings could not be saved","Restart launcher to retry");
#endif
#ifdef HARDWARE_BENCH
    bench_boot_note("L09 START: configuration written; build begins");bench_boot_flush_log();
#endif
#ifdef USB_HID
    mui_trace_enable((launcher_debug || usb_trace) && (mui_players[0].enabled||mui_players[1].enabled),DEV);
    mui_trace_phase("build: enter",0);
#endif
    log_start();
    i = build(&entry);
    if (!i && game_words()) i = 1;                              /* the error screen offers START = boot anyway */
    if (!i && megamix_remod[0]) {
        logf_("mods/%s is ReMOD for the original MEGAMIX and is not loaded.\n", megamix_remod);
        if (!remod_present()) { logf_("For OMNIMIX, put %s in MEGAMIX/remod (see the README).\n", remod_file + 6); i = 1; }
    }
#ifdef USB_HID
    mui_trace_phase(bc_hit?"build: return (prepared cache)":"build: return (full build)",i);
#endif
    log_save(i);
#ifdef HARDWARE_BENCH
    bench_boot_note("L10 game build returned %d; entry=%08x",i,entry);bench_boot_flush_log();
#endif
    if (i) {
#ifdef HARDWARE_BENCH
        /* Never run a partly built physical bench or an unprepared IOP. */
        for(;;)message(launcher_debug?log_:"Build failed. Set debug 1 and launcherlog 1 in debug.cfg for details.","Build failed");
#else
        old = 0xffff;
        for (;;) {                                   /* wait for a fresh START press */
            u32 b = pad_get();
            message(log_, "ERRORS - fix the files above (START = boot anyway)");
            if (b & ~old & PAD_START) break;
            old = b;
        }
#endif
    } else {
        for (k = 0; k < (launcher_debug?45:1); k++) message(log_, "booting...");
    }
#ifdef USB_HID
    unsigned usb_config=0,usb_frames=0;
    if(usb_runtime_bind(mui_players[0].enabled,mui_players[1].enabled,&usb_config,&usb_frames))
        for(;;)message("USB input runtime mismatch","Selected runtime metadata is invalid");
#endif
#ifdef MMCE_BENCH
    /* Handoff-only checkpoints; discovery/build remain quiet and cached. */
    if(select_profile_mode){mmce_boot_set_profile_log(select_profile_mode);mmce_boot_set_debug(1);bench_boot_note("R131b H00 mode=%d boot hit=%u saved=%u menu hit=%u saved=%u; before USB quiesce",select_profile_mode,bc_hit,bc_saved,sc_hit,sc_saved);bench_boot_flush_log();}
#endif
#ifdef USB_HID
    mui_trace_phase("quiesce launcher DMA: enter",0);
    if(mui_quiesce())for(;;)message("USB input transfers did not stop","Game not started");
#endif
#ifdef MMCE_BENCH
    if(select_profile_mode){bench_boot_note("R125 H01 USB quiesced; before physical pad close");bench_boot_flush_log();}
#endif
#ifdef USB_HID
    mui_trace_phase("quiesce complete; close physical pad",0);
#endif
    padPortClose(0, 0);
    padPortClose(1, 0);
    padEnd();
#ifdef HARDWARE_BENCH
#ifdef MMCE_BENCH
    if(select_profile_mode){bench_boot_note("R125 H02 physical pad closed; before retail IOP restore");bench_boot_flush_log();}
#endif
    message("restoring game IOP + " BENCH_LABEL "...",0);
    lpl_stage(8);
#ifdef LOAD_PROFILE
    lpl_u64 handoff_start=lpl_enabled?lpl_clock():0;
#endif
#ifdef USB_HID
    mui_trace_phase("reset/restore MMCE IOP: enter",0);
#endif
    if(bench_boot_prepare(1))for(;;)message(bench_boot_status(),BENCH_LABEL " handoff failed");
#ifdef USB_NATIVE_PRELOAD
    if(usb_boot_preload_native())for(;;)message(usb_boot_status(),"Original module preflight failed");
#endif
#ifdef USB_ENTRY_PROBE
    if(usb_entry_probe_install(&entry))for(;;)message("USB entry probe could not be paired","Game not started");
#endif
#ifdef LOAD_PROFILE
    lpl_add(8,LPL_IOP,handoff_start,0,0);
#endif
#endif
#ifdef USB_HID
    mui_trace_phase("reset/restore MMCE IOP: returned",0);
#ifdef MMCE_BENCH
    if(mui_players[0].enabled||mui_players[1].enabled){
        /* The game uses its original FILEIO client. Release the launcher's
         * surplus 16KiB staging buffer BEFORE USB allocates its pools/stacks.
         * Keep 2KiB for the remaining startup logs; PLAY buffers are unchanged. */
        int compact=fileXioSetRWBufferSize(2048);
        mui_trace_phase("fileXio handoff staging buffer = 2048",compact);
        if(compact<0)for(;;)message("Could not release launcher staging memory","Game not started");
    }
#endif
    if(mui_players[0].enabled||mui_players[1].enabled)message("starting game controllers...",0);
    if((mui_players[0].enabled||mui_players[1].enabled)&&mui_boot_game())for(;;)message(mui_status(),"USB controller handoff failed");
    if(mui_players[0].enabled||mui_players[1].enabled){
        unsigned gate_address,gate_token;
        if(mui_game_target(usb_frames,&gate_address,&gate_token))for(;;)message("USB input handoff failed","Game not started");
        W(usb_config)[3]=gate_address;W(usb_config)[4]=gate_token;
        mui_trace_phase("dormant game DMA target configured",0);
        if(debug_enabled && MUI_BOOT_DIAG)mui_trace_phase("start IOP observer",mui_start_boot_trace());
    }
#endif
#if defined(MMCE_BENCH)
    if(select_runtime && select_profile_mode==2){
        message("starting select profiler Ethernet...",0);
        int staged=msp_stage(select_runtime);
        bench_boot_note("N03 stage result=%d",staged);bench_boot_flush_log();
        if(staged)for(;;)message("Select profiler module staging failed","Set selectprofile 0 in debug.cfg and restart");
        bench_boot_note("N02 modules staged, inactive gate=%08x token=%08x; native START deferred until frozen SELECT",select_runtime->gate,select_runtime->token);bench_boot_flush_log();
    }
#endif
    FlushCache(0);
    FlushCache(2);
#ifndef HARDWARE_BENCH
    while (!SifIopReset("", 0)) ;
    while (!SifIopSync()) ;
#endif
#ifdef HARDWARE_BENCH
    bench_boot_note("L11 ExecPS2 entry=%08x; native game takes over",entry);
    bench_boot_flush_log();
#ifdef MMCE_BENCH
    if(select_profile_mode)message("R125: starting native EMPRESS",select_profile_mode==2?"Ethernet inactive until frozen SELECT":"RAM control: no Ethernet modules");
#endif
#endif
    lpl_export();
#ifdef USB_HID
    mui_trace_phase("ExecPS2 next: launcher complete",0);
#endif
    if(save_profile_launch_receipt()<0)for(;;)message("Save profiler receipt failed","Check logs folder; game not started");
#ifdef USB_NATIVE_PRELOAD
    bench_boot_note("L12 before final SifExitRpc; original modules preloaded");
    if(bench_boot_flush_log())for(;;)message("Final USB checkpoint write failed","Game not started");
    message(USB_TRACE_REV ": releasing launcher RPC...",0);
#endif
    SifExitRpc();
#ifdef USB_NATIVE_PRELOAD
    /* GS-only message: no filesystem/RPC call after releasing SIF. */
    message(USB_TRACE_REV ": RPC released; executing EMPRESS",0);
#endif
    ExecPS2((void *)entry, 0, 1, game_argv);
    return 0;
}
#endif
