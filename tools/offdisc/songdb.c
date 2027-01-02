#ifdef LOAD_PROFILE
#include "load_profile.h"
#endif
#ifdef SELECT_PROFILE
#include "select_profiler/capture.h"
#endif
/* Song database for the off-disc launcher (EMPRESS MEGAMIX): which EMPRESS songs are present, records and files of
 * the songs the launcher added, and our music-select folders: 59 = CUSTOM, 60.. = one per game version
 * (PREMIUM BEST's version folders); OLD VERSION is hidden; ALL VERSION uses the rolling alias window. The launcher fills `sdb` (songdb.h).
 *
 * Added songs are slots 0..n_new-1; the game sees them only as alias ids (songdb.h), bound in fold_copy when a
 * folder is opened. The game's own lists hold EMPRESS songs only; the added songs are counted per context in
 * fold_build (after the game builds its folders) and merged into a folder's list when it is opened: ours, LEVEL,
 * A-Z and NO PLAY. The hooks are in songdb.S. Built into the same blob as vdisc.c. */

typedef unsigned char u8;
typedef signed char s8;
typedef unsigned short u16;
typedef unsigned int u32;
typedef int s32;
#ifdef __mips__
#define SKIN_PAD() __asm__ volatile("nop\n\tnop\n\tnop")
#endif
#include "songdb.h"
#include "song_resources.h"
#ifdef INPUT_LOG
extern volatile u32 rt_step;
void rt_arm(void),rt_select(void);
#define RT_STEP(n) (rt_step=(n))
#else
#define RT_STEP(n) ((void)0)
#define rt_select() ((void)0)
#endif

#define LIST 1000                      /* the game's song list: +4 count, +8 lamp mask, +9 diff[495], +0x1f8 song[495] */
#define LIST_MAX 495
#define OFF(f) __builtin_offsetof(sdb_t, f)
_Static_assert(OFF(present) == 24 && OFF(next) == 232 && OFF(fold_n) == 488 && OFF(slot_of) == 536 && OFF(summary) == 8476 && OFF(title_marks) == 8564 &&
               SUM_LEVELS == 0 && SUMMARY_BYTES == 20,
               "songdb.S O_* offsets");

sdb_t sdb = { 0x44474e53 };
u8 *play_preview_record; /* Explicit editor lifetime, never ordinary test kind8. */
#define PLAY_PREVIEW_ACTIVE() (play_preview_record!=0)
u8 unavailable_song_record[0x134];     /* invalid metadata is empty, never song0 */
_Static_assert(OFF(rec_version) == OFF(sort_rank) + 4, "records-off-block fields follow sort_rank");
const u32 chart_identity_layout[] = {OFF(identity_version),OFF(identity_count),OFF(chart_index),OFF(chart_ids),sizeof(sdb_t)};
skin_t skin = { 0x808080, 100, 100, { 0xffff, 0xffff }, 0, 0 };
#define RM_ACTIVE(bit) ((skin.remod & (bit)) != 0)   /* ReMOD section applied: its MEGAMIX equivalent is off */
#define LIFT_THERE (skin.home_game || RM_ACTIVE(RM_LIFT))    /* to choose in START's windows */
#define accurate() (skin.accurate != 0)              /* ACCURACY MODE */
#define gone(what) ((skin.accurate & (what)) != 0)   /* .. and whether it takes away AC_* */
_Static_assert(__builtin_offsetof(skin_t, note_zoom) == 4 && __builtin_offsetof(skin_t, note_zoom_skin) == 8 &&
               __builtin_offsetof(skin_t, skin_first) == 12 && __builtin_offsetof(skin_t, beam_dy) == 16,
               "songdb.S note_hook / beam_hook offsets");
_Static_assert(__builtin_offsetof(skin_t,field)==24 && sizeof(skin.field[0])==32 && __builtin_offsetof(skin_t,note_rows)==88,"per-field scalar hook ABI");
u32 cur_tint = 0x808080;               /* vertex colour the game's sprite packets use (3 loads in FUN_00139200) */

#ifdef HOST_TEST
#define LOOP_PAD()
#else
#define LOOP_PAD() __asm__ volatile("nop\n\tnop\n\tnop")
#endif
#define I32(p) (*(s32 *)(p))

#ifndef HOST_TEST                      /* test_songdb.c: stubs */
#define lamp_mask ((u32 (*)(s32, s32, s32))0x214e80)            /* FUN_00214e80(song, diff, mode) */
#define memcpy_ ((void (*)(void *, const void *, s32))0x12ad48)
#define malloc_ ((void *(*)(s32))0x13a4c0)
#define free_ ((void (*)(void *))0x13a4b0)
#define sort_list ((void (*)(u8 *, s32, s32, u8 *, s32))0x2151e0) /* FUN_002151e0(ctx, lo, hi, list, mode) */
#define chart_listed ((s32 (*)(u8 *, s32, s32))0x214f60)        /* FUN_00214f60(ctx, song, diff) */
#define lamp_of ((s32 (*)(u8 *, s32))0x213110)                  /* FUN_00213110(ctx, mask): folder lamp */
#define g_count ((s32 (*)(u8 *, s32, s32))0x212960)              /* the game's folder count / lamp / open */
#define g_lamp ((s32 (*)(u8 *, s32, s32))0x212c80)
#define g_open ((void (*)(u8 *, s32, s32, u8 *, u8 *))0x2118b0)
#define rec_of ((u8 *(*)(u8 *, s32))0x1e19a0)                    /* songlist record (rec_hook) */
#define song_ctx() (*(u8 **)0x7945d4)                           /* FUN_00168660 */
#define g_stats ((void (*)(u8 *, s32, s32, s32 *, s32 *, s32 *))0x210d80)
#define save_rec(s, m, d) (((u8 *(*)(u8 *, s32, s32, s32))0x19bca0)(*(u8 **)0x7945d8, s, m, d))  /* FUN_0019bca0 */
s32 rival_target(const u8 *targets);                                /* rivals.c, for FUN_00178380 */
#define rival_idx() rival_target(*(u8 **)0x7945e0)               /* .. (FUN_00168630()) */
#define spr_set ((void (*)(u32 *, u32, s32))0x130d30)              /* sprite object: set animation */
#define LBL_BPM ((u32 *)0x2accd8)                                  /* gp-0x7f18 / -0x7f10 / -0x7f08 per colour: */
#define LBL_RANGE ((u32 *)0x2acce0)                                /* "BPM", "BPM" with a range, "MUSIC NUMBER" */
#define LBL_MUSIC ((u32 *)0x2acce8)
#define MS_STATE (*(u8 **)0x2ad328)
#define MS_WHEEL (*(u8 **)0x2ad32c)
#define wheel_scroll ((void (*)(s32,s32))0x194970)
#define wheel_random ((s32 (*)(s32))0x1d7aa0)
#endif

static const u8 UNPLAYED[0x1c] __attribute__((aligned(4))) = { 0, 0, 0, 0x80, 0, 0, 0, 0, 0, 0, 0, 0x90, 0xff, 0x7f, 0, 0, 0, 0x40, 0, 0,
                                   0x99, 0x3a, 0, 0, 0x10, 0x67, 0xa6, 0x0e };

#define CTX_KIND 0x2072c                /* what a context is for: song select's BEGINNER, STANDARD and FREE; */
#define KIND_TRAINING 3
#define KIND_OWN 4                      /* the player's own courses and the rivals, which keep the game's song numbers: its own songs alone */
#define KIND_RECORDS 5                  /* RECORDS: the game has it as 4 too (build_vdisc.py) */
#define KIND_EDITOR 6                   /* the editor of the player's own courses, 4 in the game, where those take added songs (launcher/courses.h) */
#define EVERY_CHART 0x3a                /* the folder RECORDS opens for every chart of every song */
/* the pool of a context (make = take a free one, else the one taken longest ago: TRAINING has two contexts after song select's three) */
static __attribute__((noinline)) pool_t *pool_of(u8 *ctx, int make)
{
    static u8 oldest;
    s32 i;
    for (i = 0; i < NPOOL; i++) {
        if (sdb.pools[i].ctx == ctx) return &sdb.pools[i];
        LOOP_PAD();
    }
    if (!make) return 0;
    for (i = 0; i < NPOOL; i++) {
        if (!sdb.pools[i].ctx) break;
        LOOP_PAD();
    }
    if (i == NPOOL) { i = oldest; oldest = (oldest + 1) % NPOOL; }
    sdb.pools[i].ctx = ctx;
    return &sdb.pools[i];
}

/* pools whose added-song lists predate a profile LOAD (save_runtime.c ps_apply_imports): the game keeps its music
 * select contexts across a load, so each is rebuilt the next time it is asked about */
static u8 pools_stale;
/* pools of BEGINNER contexts (ctx +0x2072c = 0): the game builds one list there, FUN_00213250, of the songs with a
 * BEGINNER chart (SP difficulty 3), and opens it whatever folder is asked for */
static u8 pools_beginner;
s32 party_on(void);                     /* party_flow.c: the one list is an event's */
void party_gauge(s32 notes0, s32 notes1);        /* party_play.c */
s32 party_play_on(void), party_play_hud(const s32 *node);       /* party_play.c */
static void fight_load(void), fight_frame(const s32 *node);     /* kingdom_play.c */
void party_layers(s32 *view);
static s32 party_chart(s32 k);          /* the chart it has of a slot, -1 = none */
static u32 story_closed(s32 k), kingdom_closed(s32 k);         /* story.c, kingdom.c: charts that have to be won */
static void party_select_step(u8 *scene);
void fold_build(u8 *ctx);
void fold_beginner(u8 *ctx);
static pool_t *pool_live(u8 *ctx)
{
    pool_t *p = pool_of(ctx, 0);
    u32 bit = p ? 1u << (p - sdb.pools) : 0;
    s32 kind = I32(ctx + CTX_KIND);
    if (!p && kind > 0 && kind != KIND_OWN) { fold_build(ctx); p = pool_of(ctx, 0); }        /* another context took it */
    if (pools_stale & bit) {
        if (kind) fold_build(ctx);
        else if (pools_beginner & bit) fold_beginner(ctx);
    }
    return p;
}

static s32 vf_of(s32 id), event_on(void), event_locked(s32 k), event_of(s32 k), event_chart(s32 k, u32 charts, s32 d), event_all(void), event_waits(void), event_alias(s32 key, s32 other);          /* event.c */
static u32 event_opened(s32 k, u32 charts);
/* the virtual folder our counts and lists answer for, -1 = the game's alone */
static s32 folder_vf(u8 *ctx, pool_t *p, s32 id)
{
    if (!p) return -1;
    if (!I32(ctx + CTX_KIND)) return pools_beginner >> (p - sdb.pools) & 1 ? VF_ALL : -1;
    return I32(ctx + CTX_KIND) == KIND_RECORDS && id == EVERY_CHART ? VF_ALL : vf_of(id);
}

static int failed_on(void) { return skin.home_game && sdb.fold_n[FAILED_FOLDER - FOLD0]; }
/* virtual folder of a music-select folder id, -1 = the game's alone */
static s32 vf_of(s32 id)
{
    if (id == 0) return VF_ALL;
    if (id == 0x2a && event_on() && event_waits() < 0) return VF_EVENT;
    if (id == 1 && sdb.all_charts) return VF_EMPRESS;
    if (id == FAILED_FOLDER && failed_on()) return VF_FAILED;
    if ((u32)(id - FOLD0) < NFOLD) return id - FOLD0;
    if (id >= 3 && id <= 14) return VF_LEVEL + id - 3;
    if (id >= 15 && id <= 21) return VF_ALPHA + id - 15;
    if (id >= 22 && id <= 29) return VF_GRADE + id - 22;
    if (id == 30) return VF_NOPLAY;
    if (id >= 31 && id <= 36) return VF_LAMP + id - 31;
    if (id == RM_EXH_FOLDER && RM_ACTIVE(RM_EXHARD)) return VF_EXHARD;
    return -1;
}

/* ReMOD opens its EX-HARD CLEAR folder as HARD CLEAR (32) with a flag */
static s32 opened_id(s32 id) { return id == 32 && RM_ACTIVE(RM_EXHARD) && *(u32 *)0xfe3d4 ? RM_EXH_FOLDER : id; }

static s32 one_list(s32 vf) { return (vf >= VF_LEVEL && vf < VF_ALPHA) || vf == VF_NOPLAY || vf >= VF_GRADE; }

/* the game's own list behind a virtual folder (EMPRESS songs), 0 = none */
static u8 *game_list(u8 *ctx, s32 vf, s32 d)
{
    if (vf == VF_ALL) return ctx + 1000 + d * LIST;
    if (vf == VF_EMPRESS) return ctx + 6000 + d * LIST;
    if (vf < VF_LEVEL) return 0;
    if (vf < VF_ALPHA) return ctx + 16000 + (vf - VF_LEVEL) * LIST;
    if (vf < VF_NOPLAY) return ctx + 28000 + (vf - VF_ALPHA) * 5000 + d * LIST;
    if (vf == VF_NOPLAY) return ctx + 88000;
    if (vf < VF_LAMP) return ctx + 63000 + (vf - VF_GRADE) * LIST;
    if (vf < VF_EXHARD) return ctx + 72000 + (vf - VF_LAMP) * LIST;
    if (vf == VF_FAILED) return ctx + 89000;            /* made in fold_build, where a rival's was */
    for (d = 0; d < 4; d++) {                           /* ReMOD's own, one a context */
        u8 *l = (u8 *)0xfb000 + d * 0x400;
        if (*(u8 **)(l + LIST) == ctx) return l;
        LOOP_PAD();
    }
    return 0;
}

static u8 *save_of(s32 id, s32 mode, s32 d)
{
    return sdb.saves + ((id & 0xff) - FIRST) * 0x230 + ((mode < 3 ? mode : 3) * 5 + d) * 0x1c;
}

/* Keep a changed alias's session scores attached to its stable song slot (docs/omnimix-capacity.md step 6).
 * Compact: only records that have a save key (save_runtime.c ps_key: a chart identity, category SP for modes
 * 0 and 1, DP for mode 2, the third category for mode 3), so per existing chart: SP two (modes 0/1 share one,
 * as their key does; the score writer keeps both equal and a save refuses two changed records of one key that
 * differ), DP one. slot_base[k] = slot k's first record, and its charts (slot_charts) from bit SLOT_CHARTS; the game
 * still sees 20 per alias (sdb.saves). */
#define SLOT_CHARTS 22
#define SLOT_RECORD ((1u << SLOT_CHARTS) - 1)
static u8 *slot_saved;
static u32 *slot_base;
static void record_copy(void *to, const void *from)     /* a save record: 0x1c bytes, in words */
{
    u32 *a = to;
    const u32 *b = from;
    a[0] = b[0]; a[1] = b[1]; a[2] = b[2]; a[3] = b[3]; a[4] = b[4]; a[5] = b[5]; a[6] = b[6];
}
static s32 record_same(const void *a, const void *b)
{
    const u32 *x = a, *y = b;
    return !((x[0] ^ y[0]) | (x[1] ^ y[1]) | (x[2] ^ y[2]) | (x[3] ^ y[3]) | (x[4] ^ y[4]) | (x[5] ^ y[5]) | (x[6] ^ y[6]));
}
static s32 slot_saved_n;

#include "song_reference.c"

/* Future persistence consumes these bytes, NEVER the table index or alias.
 * dp is an explicit SP/DP flag; native save-mode/assist rules are separate. */
/* chart identities: in the block (chart_ids), or a file (chart_ids_lba, songdb.h). A save holds them all in the
 * heap (ids_acquire); otherwise lookups read through a one-sector cache. Callers copy the bytes before the next lookup. */
s32 vd_pread(u32 lba, u32 off, u32 n, void *buf);
static u8 *ids_heap;
/* without the heap copy, one 2,048-byte sector of identities (128) is kept: a save after a play may find no
 * room for the whole table, and reading each 16 bytes on its own made results take very long */
static u8 ids_sector[2048] __attribute__((aligned(16)));
static u32 ids_sector_at = ~0u;
s32 ids_available(void) { return sdb.chart_ids || sdb.chart_ids_lba; }
void ids_acquire(void)
{
    u32 n = sdb.identity_count * 16;
    if (sdb.chart_ids || ids_heap || !sdb.chart_ids_lba || !n) return;
    ids_heap = malloc_(n);
    if (ids_heap && vd_pread(sdb.chart_ids_lba, 0, n, ids_heap) != (s32)n) { free_(ids_heap); ids_heap = 0; }
}
void ids_release(void)
{
    if (ids_heap) free_(ids_heap);
    ids_heap = 0;
}
static __attribute__((noinline)) const u8 *ids_read(u32 index)
{
    u32 at = index*16 & ~2047u, total = sdb.identity_count*16, n = total-at < 2048 ? total-at : 2048;
    if (ids_sector_at != at) {
        ids_sector_at = ~0u;
        if (vd_pread(sdb.chart_ids_lba, at, n, ids_sector) == (s32)n) ids_sector_at = at;
    }
    return ids_sector_at == at ? ids_sector + (index*16 - at) : 0;
}
const u8 *chart_identity_row(s32 row, s32 dp, s32 diff)
{
    u32 index = NOSLOT, ok = sdb.identity_version==1 && sdb.chart_index && (sdb.chart_ids || sdb.chart_ids_lba) &&
                             (u32)row<FIRST+sdb.n_new && (u32)dp<=1 && (u32)diff<5;
    const u8 *id = 0;
    if (ok) index = sdb.chart_index[row*10+dp*5+diff];
    if (index != NOSLOT && index < sdb.identity_count) {
        if (sdb.chart_ids) id = sdb.chart_ids+index*16;
        else if (ids_heap) id = ids_heap+index*16;
        else id = ids_read(index);
    }
    return id;
}

const u8 *chart_identity(s32 song, s32 dp, s32 diff)
{
    s32 row=song_catalog_row(song);
    return row<0?0:chart_identity_row(row,dp,diff);
}
static void mixed_played(s32 song, s32 diff);
/* The BPM a song opens with (0x1e3460): the chart's own if it is not the record's. The chart itself loads later. */
s32 start_bpm(s32 song, s32 diff)
{
    s32 row=song_catalog_row(song);
    mixed_played(song,diff);
    if (row>=0 && (u32)diff<5) {
        u32 key=START_BPM_KEY(row,(((s32 (*)(void))0x205d50)()?5:0)+diff), i;   /* DP: 0x205d50 */
        for (i=0;i<sdb.start_bpm_n;i++) { if ((sdb.start_bpm[i]^key)<1024)return sdb.start_bpm[i]&1023; LOOP_PAD(); }
    }
    return ((s32 (*)(s32,s32))0x1e3460)(song,diff);
}
/* bit i (0..9: SP N/H/A/B/X, DP N/H/A/B/X) = slot k has that chart (a save key) */
static u32 slot_charts(s32 k)
{
    u32 m=0,i;
    if (sdb.identity_version!=1 || !sdb.chart_index)return 0x3ff;
    for (i=0;i<10;i++) { if (sdb.chart_index[(FIRST+k)*10+i]!=NOSLOT)m|=1u<<i; LOOP_PAD(); }
    return m;
}

static u32 slot_records(u32 charts) { u32 n=0,i; for (i=0;i<10;i++){ if(charts>>i&1)n+=i<5?2:1; LOOP_PAD(); } return n; }

/* slot k's stored record for (mode, d), 0 if that chart has none (no save key) */
static u8 *slot_rec(s32 k, s32 mode, s32 d)
{
    static const u8 bits[32]={0,1,1,2,1,2,2,3,1,2,2,3,2,3,3,4,1,2,2,3,2,3,3,4,2,3,3,4,3,4,4,5};
    u32 charts,before,at,c;
    if (k>=slot_saved_n || !slot_saved || (u32)d>=5)return 0;
    c=mode==2?5+d:d;
    charts=slot_base[k]>>SLOT_CHARTS;
    if (!(charts>>c&1))return 0;
    before=charts&((1u<<c)-1);
    at=(slot_base[k]&SLOT_RECORD)+bits[before&31]*2+bits[before>>5]+(mode>=3);
    return slot_saved+at*0x1c;
}

/* slot k's records as the 20 an alias holds (mode * 5 + d; modes 0 and 1 the same record) */
static void slot_expand(s32 k, u8 *dst)
{
    s32 m,d;
    for (m=0;m<4;m++) for (d=0;d<5;d++) {
        const u8 *r=slot_rec(k,m,d);
        record_copy(dst+(m*5+d)*0x1c,r?r:UNPLAYED);LOOP_PAD();
    }
}

/* an alias's 20 records back into slot k: for the shared SP record, the side that changed it */
static void slot_absorb(s32 k, const u8 *src)
{
    s32 m,d;
    for (m=0;m<4;m++) { LOOP_PAD(); if (m==1)continue; for (d=0;d<5;d++) {
        u8 *r=slot_rec(k,m,d);const u8 *v=src+(m*5+d)*0x1c;
        if (!r)continue;
        if (m==0) {
            const u8 *p2=src+(5+d)*0x1c;
            if (record_same(v,r))v=p2;              /* only P2's record moved, if any did */
        }
        record_copy(r,v);LOOP_PAD();
    } }
}

static s32 ensure_saves(void)
{
    s32 i;u32 n=0;u8 *sv;u32 *base;
    if (slot_saved && slot_saved_n>=(s32)sdb.n_new)return 1;
    base=malloc_((sdb.n_new+1)*4);
    if (!base)return 0;
    for (i=0;i<(s32)sdb.n_new;i++) { u32 charts=slot_charts(i);base[i]=charts<<SLOT_CHARTS|n;n+=slot_records(charts);LOOP_PAD(); }
    base[sdb.n_new]=n;
    sv=malloc_(n*0x1c+4);
    if (!sv) { free_(base);return 0; }
    for (i=0;i<(s32)n;i++) { record_copy(sv+i*0x1c,UNPLAYED);LOOP_PAD(); }
    if (slot_saved) { free_(slot_saved);free_(slot_base); }
    slot_saved=sv;slot_base=base;slot_saved_n=sdb.n_new;return 1;
}

static u8 *slot_save(s32 k, s32 mode, s32 d)
{
    s32 a=sdb.alias_of[k];
    u8 *r;
    if (a && song_catalog_row(a)==FIRST+k)return save_of(a,mode,d);
    r=slot_rec(k,mode,d);
    return r?r:(u8 *)UNPLAYED;
}

static s32 stash_alias(s32 a)
{
    s32 k=sdb.slot_of[a];
    if (k==NOSLOT)return 1;
    if (k>=slot_saved_n)return 0;
    slot_absorb(k,save_of(a,0,0));return 1;
}

static void window_reset(void);
static s32 window_storage(s32 added);

/* ---- records off the block (songdb.h; docs/omnimix-capacity.md step 3) ---- */
s32 vd_pread(u32 lba, u32 off, u32 n, void *buf);             /* vdisc.c */
static s32 rec_buf_first = -1, rec_buf_n;

/* music-select summary of slot k (SUMMARY_BYTES, SUM_*) */
const u8 *slot_summary(s32 k) { return sdb.summary + k * SUMMARY_BYTES; }

/* slot k's full record into dst, through rec_buf (53 records per read, aligned: a folder's songs, which the
 * launcher numbers together, come from one or two reads). 0 if the file cannot be read. */
static s32 slot_record_read(s32 k, u8 *dst)
{
    s32 first, n;
    if ((u32)k >= sdb.n_new || !sdb.rec_buf || !sdb.rec_lba) return 0;
    if (rec_buf_first < 0 || k < rec_buf_first || k >= rec_buf_first + rec_buf_n) {
        first = k / REC_GROUP * REC_GROUP;
        rec_buf_first = -1;
        n = vd_pread(sdb.rec_lba, (u32)first * 0x134, REC_BUF, sdb.rec_buf);
        if (n < (k - first + 1) * 0x134) return 0;
        rec_buf_first = first; rec_buf_n = n / 0x134;
    }
    memcpy_(dst, sdb.rec_buf + (k - rec_buf_first) * 0x134, 0x134);
    return 1;
}

/* whether a wheel row's record is there without a read */
static int key_there(u32 key)
{
    u32 k = key - SONG_KEY, a;
    if (key < SONG_KEY) return 1;
    if (k >= sdb.n_new) return 0;
    if (rec_buf_first >= 0 && k - (u32)rec_buf_first < (u32)rec_buf_n) return 1;
    a = sdb.alias_of[k];
    return a >= FIRST && sdb.rec_key[a - FIRST] == k;
}

/* the PROBE alias's record, built from slot k's summary: chart_listed (FUN_00214f60), which asks the probe about
 * every slot when a folder list is built, reads only the levels and the chart file id words (non-zero or not) */
static void summary_record(s32 k, u8 *r)
{
    const u8 *s = slot_summary(k);
    u32 bits = s[SUM_CHARTS] | s[SUM_CHARTS + 1] << 8, i;
    for (i = 0; i < 0x134; i++) { r[i] = 0; LOOP_PAD(); }
    r[0] = s[SUM_TITLE];
    for (i = 0; i < 4; i++) { r[0x42 + i] = s[SUM_BPM + i]; LOOP_PAD(); }
    for (i = 0; i < 10; i++) { r[0x4a + i] = s[SUM_LEVELS + i]; if (bits >> i & 1) r[0xc0 + 4 * i] = 1; LOOP_PAD(); }
}

/* rec_hook (songdb.S) for added songs: alias id -> its cached record, read again when the alias has been bound
 * to another slot since (bind_keys, the variant and quick-retry aliases) */
u8 *rec_added(u8 *ctx, s32 id)
{
    u32 a = (u32)id & 255, k;
    u8 *r;
    (void)ctx;
    if (a < FIRST || sdb.rec_version != REC_VERSION || !sdb.recs || !sdb.rec_key) return unavailable_song_record;
    k = sdb.slot_of[a];
    if (k >= sdb.n_new) return unavailable_song_record;
    r = sdb.recs + (a - FIRST) * 0x134;
    if (sdb.rec_key[a - FIRST] != k) {
        sdb.rec_key[a - FIRST] = NOSLOT;
        if (a == PROBE) summary_record(k, r);
        else if (!slot_record_read(k, r)) return unavailable_song_record;
        sdb.rec_key[a - FIRST] = k;
    }
    return r;
}

/* A-Z group of a title: ABCD EFGH IJKL MNOP QRST UVWXYZ others */
static s32 alpha(s32 c)
{
    if (c >= 'a' && c <= 'z') c -= 32;
    if (c < 'A' || c > 'Z') return 6;
    return c <= 'D' ? 0 : c <= 'H' ? 1 : c <= 'L' ? 2 : c <= 'P' ? 3 : c <= 'T' ? 4 : 5;
}

#include "song_mixed.c"

#include "song_lists.c"

/* the charts (bits) of slot k that a context lists in virtual folder vf (diff = the folder's difficulty) */
static u32 in_vf(pool_t *p, s32 k, s32 vf, s32 diff, s32 dp, s32 mode)
{
    u32 charts = p->listed[k], in = 0;
    s32 event = vf == VF_EVENT && rotation_on(), d;
    if (!charts || vf == VF_EMPRESS || (vf < VF_LEVEL && !event && sdb.slot_fold[k] != vf)) return 0;
    if (event) { d = event_chart(k, charts, diff); return d < 0 ? 0 : 1u << d; }
    if (rotation_on() && event_locked(k)) return 0;
    if (!one_list(vf)) charts &= 1u << chart_for(charts, diff);
    if (vf == VF_ALL || vf < VF_LEVEL) return charts;
    if (vf >= VF_ALPHA && vf < VF_NOPLAY) return alpha(slot_summary(k)[SUM_TITLE]) == vf - VF_ALPHA ? charts : 0;
    for (d = 0; d < 5; d++) {
        LOOP_PAD();
        if (!(charts >> d & 1)) continue;
        if (vf < VF_ALPHA ? level_vf(k, d, dp) == vf :
            vf == VF_FAILED ? failed_save(slot_save(k, mode, d)) : (vf < VF_LAMP ? grade_vf : lamp_vf)(slot_save(k, mode, d)) == vf) in |= 1u << d;
    }
    return in;
}

/* drop the songs shown in our folders (CUSTOM, SIRIUS, ...) from one of the game's lists, recompute its lamp mask */
static void filter(u8 *l, s32 mode)
{
    s32 n = I32(l + 4), i, k = 0;
    u8 mask = 0xff;
    for (i = 0; i < n; i++) {
        s32 s = l[0x1f8 + i], d = l[9 + i];
        if (s >= FIRST || sdb.emp_fold[s] == NOFOLD) {
            l[0x1f8 + k] = s; l[9 + k] = d; k++;
            mask &= lamp_mask((s8)s, d, mode);
        }
        LOOP_PAD();
    }
    I32(l + 4) = k;
    l[8] = mask;
}

/* FAILED's list of the game's own songs: out of NO CLEAR's */
static void failed_list(u8 *ctx, s32 mode)
{
    const u8 *from = game_list(ctx, VF_LAMP + 5, 0);
    u8 *to = game_list(ctx, VF_FAILED, 0);
    s32 i, n = 0;
    to[8] = 0xff;
    for (i = 0; i < I32(from + 4); i++) {
        s32 song = from[0x1f8 + i], d = from[9 + i];
        if (failed_save(save_rec(song, mode, d))) { to[0x1f8 + n] = song; to[9 + n++] = d; to[8] &= lamp_mask(song, d, mode); }
        LOOP_PAD();
    }
    I32(to + 4) = n;
}

/* chart e, with its lamp mask, shown in folder vf at the folder's difficulty d */
static void fold_chart(pool_t *p, s32 vf, s32 d, s32 e, u32 lamps)
{
    p->cnt[vf][d]++;
    p->mask[vf][d] &= lamps;
    if (e == d) { p->own[vf] |= 1 << d; p->closed[vf][d] &= lamps; }
}

static u32 folds_built = 1;                 /* counts the times the folder lists were built */

/* The game's lamp mask (0x214e80, with ReMOD its own) by all of a save it looks at: the lamp, and ReMOD's EX-HARD bit */
#define LAMP_KINDS 16
static u32 lamp_kind(const u8 *save) { return save[0xf] >> 5 | save[0x1b] >> 7 << 3; }
static void lamp_masks(u8 *masks)
{
    u8 *save = save_of(PROBE, 0, 0);
    s32 i;
    sdb.slot_of[PROBE] = 0;
    record_copy(save, UNPLAYED);
    for (i = 0; i < LAMP_KINDS; i++) {
        save[0xf] = (i & 7) << 5; save[0x1b] = i >> 3 << 7;
        masks[i] = lamp_mask(PROBE, 0, 0);
        LOOP_PAD();
    }
    sdb.slot_of[PROBE] = NOSLOT;
}
/* SIRIUS PS2 opens a song's black ANOTHER as DJ TROOPERS's home version did, by any clear of its ANOTHER */
#define LAMP_CLEARED 2
static s32 black_locked(s32 k, s32 dp)
{
    return skin.home_game && !(sdb.event && event_all()) && (s8)slot_summary(k)[SUM_LEVELS + (dp ? 5 : 0) + 2] > 0
        && slot_save(k, dp ? 2 : 0, 2)[0xf] >> 5 < LAMP_CLEARED;
}
/* the charts of an added song in a context, as the game lists its own (0x214f60, the lists of 0x213550): those with a level; in
 * STANDARD (a context of kind 1) no LEGGENDARIA and none above what the stage allows (0x174660: 8, then 10) */
#define STAGE_LEVEL (((const s32 *)0x794740)[*(s32 *)0x2ad264])
static u32 slot_listed(u8 *ctx, s32 k, s32 dp)
{
    const u8 *level = slot_summary(k) + SUM_LEVELS + (dp ? 5 : 0);
    u32 bits = 0;
    s32 d, standard = I32(ctx + CTX_KIND) == 1, most = standard ? STAGE_LEVEL : 99;
    for (d = 0; d < 5; d++) { LOOP_PAD(); if (d != 3 && (s8)level[d] > 0 && (s8)level[d] <= most) bits |= 1u << d; LOOP_PAD(); }
    bits &= ~(story_closed(k) | kingdom_closed(k));
    if (bits >> 4 && (standard || black_locked(k, dp))) bits &= ~16u;
    if (bits >> 4) ctx[0x26bdc] = 1;                    /* there are some */
    return bits;
}

/* after FUN_00213550 (the game's folder lists): which charts of the added songs this context lists, songs and lamp
 * masks per virtual folder; EMPRESS songs of our folders out of the EMPRESS folder */
void fold_build(u8 *ctx)
{
    RT_STEP(0x50);
#ifdef SELECT_PROFILE
    unsigned profile_start=sp_span();
#endif
    s32 mode = I32(ctx + 0x20724), dp = I32(ctx + 0x20728), n = I32(ctx + 4), i, k, d, vf;
    u8 masks[LAMP_KINDS];
    pool_t *p = pool_of(ctx, I32(ctx + CTX_KIND) != KIND_OWN);
    if (!p) return;
    pools_stale &= ~(1u << (p - sdb.pools));
    pools_beginner &= ~(1u << (p - sdb.pools));
    folds_built++;
    window_reset();
    for (vf = 0; vf < NVF; vf++) {
        p->own[vf] = 0;
        for (d = 0; d < 5; d++) { LOOP_PAD(); p->cnt[vf][d] = 0; p->mask[vf][d] = p->closed[vf][d] = 0xff; LOOP_PAD(); }
    }
    for (i = 0; i < FIRST; i++) { game_charts[i] = 0; LOOP_PAD(); }
    for (i = 0; i < n; i++) {                           /* EMPRESS songs of our folders (the game's song list) */
        s32 s = ctx[0x1f8 + i];
        if (s < FIRST && sdb.emp_fold[s] < NFOLD && ctx[9 + i] < 5) game_charts[s] |= 1 << ctx[9 + i];
        LOOP_PAD();
    }
    for (i = 0; i < FIRST; i++) {
        for (d = 0; d < 5; d++) {
            s32 e = game_chart(i, d);
            if (e >= 0) fold_chart(p, sdb.emp_fold[i], d, e, lamp_mask(i, e, mode));
            LOOP_PAD();
        }
        LOOP_PAD();
    }
    lamp_masks(masks);
    for (k = 0; k < (s32)sdb.n_new; k++) {              /* added songs */
        s8 shown[5], event[5];
        u32 bits = sdb.var_main && sdb.var_main[k] != NOSLOT ? 0 : slot_listed(ctx, k, dp);      /* variants: no folder */
        s32 locked = bits && event_locked(k), style = sdb.slot_fold[k], title = VF_ALPHA + alpha(slot_summary(k)[SUM_TITLE]);
        p->listed[k] = bits = event_opened(k, bits);
        if (!bits) { LOOP_PAD(); continue; }
        s32 in_event = event_on() && event_of(k) >= 0;
        for (d = 0; d < 5; d++) { shown[d] = chart_for(bits, d); event[d] = in_event ? event_chart(k, bits, d) : -1; LOOP_PAD(); }
        for (d = 0; d < 5; d++) { LOOP_PAD();
            if (!(bits >> d & 1)) continue;
            const u8 *save = slot_save(k, mode, d);
            u32 lamps = masks[lamp_kind(mode == 5 ? slot_save(k, 0, d) : mode == 4 ? UNPLAYED : save)];
            s32 own[3] = { style, title, VF_ALL };
            s32 single[4] = { level_vf(k, d, dp), grade_vf(save), lamp_vf(save), failed_on() && failed_save(save) ? VF_FAILED : NVF };
            if (locked) own[0] = own[1] = own[2] = single[0] = single[1] = single[2] = single[3] = NVF;
            for (i = 0; i < 4; i++) { if (single[i] >= 0 && single[i] < NVF) fold_chart(p, single[i], 0, 0, lamps); LOOP_PAD(); }
            for (i = 0; i < 5; i++) {                   /* the folder difficulties this chart is shown for */
                s32 j;
                if (shown[i] == d)
                    for (j = 0; j < 3; j++) {
                        if (own[j] < NVF) fold_chart(p, own[j], i, d, lamps);
                        LOOP_PAD();
                    }
                if (event[i] == d) fold_chart(p, VF_EVENT, i, d, lamps);
                LOOP_PAD();
            }
        }
    }
    for (d = 0; d < 5; d++) { LOOP_PAD();
        filter(ctx + 6000 + d * LIST, mode);          /* folder 1 = EMPRESS (version > 15) */
        filter(ctx + 11000 + d * LIST, mode);         /* folder 2 = OLD VERSION (hidden) */
        LOOP_PAD();
    }
    if (failed_on()) failed_list(ctx, mode);
#ifdef SELECT_PROFILE
    if(profile_start)sp_note(10,1,sp_span()-profile_start,sdb.n_new,mode,dp,n,0,0,0);
#endif
}

/* after FUN_00213250 (BEGINNER: the game's songs with a BEGINNER chart, ctx +1000): the added songs with one */
void fold_beginner(u8 *ctx)
{
    pool_t *p = pool_of(ctx, 1);
    u32 bit = 1u << (p - sdb.pools);
    s32 k, vf, d, n = 0;
    pools_stale &= ~bit;
    pools_beginner |= bit;
    window_reset();
    for (k = 0; k < (s32)sdb.n_new; k++) {
        d = party_on() ? party_chart(k) : (!sdb.var_main || sdb.var_main[k] == NOSLOT) && !event_locked(k) && slot_summary(k)[SUM_LEVELS + 3] ? 3 : -1;
        p->listed[k] = d < 0 ? 0 : 1 << d;
        n += p->listed[k] != 0;
        LOOP_PAD();
    }
    for (vf = 0; vf < NVF; vf++)
        for (d = 0; d < 5; d++) { LOOP_PAD(); p->cnt[vf][d] = vf == VF_ALL ? n : 0; p->mask[vf][d] = p->closed[vf][d] = 0xff; LOOP_PAD(); }
}

static s32 dix(s32 diff) { return (u32)diff < 5 ? mixed_pick(diff) : 0; }

/* the EMPRESS songs in a virtual folder of the game's (LEVEL and up) */
static s32 game_count(u8 *ctx, s32 vf, s32 id, s32 diff)
{
    if (party_on()) return 0;
    if (vf >= VF_GRADE) { u8 *l = game_list(ctx, vf, 0); return l ? I32(l + 4) : 0; }
    return sdb.all_charts && !one_list(vf) && diff != 3 ? game_songs(ctx, vf, dix(diff)) : g_count(ctx, id, diff);
}

/* RECORDS: every chart of every song listed */
static s32 every_chart(u8 *ctx, s32 id) { return I32(ctx + CTX_KIND) == KIND_RECORDS && id == EVERY_CHART; }
/* a course is played a difficulty lower or higher too, for SP and for DP */
static s32 course_fit(s32 k)
{
    const s8 *level = (const s8 *)slot_summary(k) + SUM_LEVELS;
    return level[0] > 0 && level[1] > 0 && level[5] > 0 && level[6] > 0;
}
/* bit diff = the course editor offers that chart of slot k */
static u32 editor_charts(pool_t *p, s32 k, s32 diff) { return event_locked(k) || !course_fit(k) ? 0 : p->listed[k] & 1u << diff; }
static s32 added_rows(u8 *ctx, pool_t *p, s32 vf, s32 id, s32 diff)
{
    s32 k, n = 0;
    u32 bits;
    if (I32(ctx + CTX_KIND) == KIND_EDITOR) {
        for (k = 0; k < (s32)sdb.n_new; k++) { n += editor_charts(p, k, diff) != 0; LOOP_PAD(); }
        return n;
    }
    if (!every_chart(ctx, id)) return p->cnt[vf][one_list(vf) ? 0 : dix(diff)];
    for (k = 0; k < (s32)sdb.n_new; k++) {
        for (bits = event_locked(k) ? 0 : p->listed[k]; bits; bits &= bits - 1) { n++; LOOP_PAD(); }
        LOOP_PAD();
    }
    return n;
}

/* thunk 0x2113b0: songs in the folder */
s32 fold_count(u8 *ctx, s32 id, s32 diff)
{
    pool_t *p = pool_live(ctx);
    s32 vf = folder_vf(ctx, p, id = opened_id(id)), n;
    if (vf < 0) return g_count(ctx, id, diff);
    n = added_rows(ctx, p, vf, id, diff);
    if (!window_storage(n)) return 0;
    n += every_chart(ctx, id) ? I32(ctx + 4) : vf >= VF_LEVEL ? game_count(ctx, vf, id, diff) : 0;
    return n > SONG_VIEW ? SONG_VIEW : n;
}

static s32 fold_lamp_of(u8 *ctx, s32 id, s32 diff, s32 open)
{
    pool_t *p = pool_live(ctx);
    s32 vf = vf_of(id), d, n;
    u8 mask, *l;
    if (vf < 0 || !p || (vf == VF_EMPRESS && !I32(ctx + CTX_KIND))) return g_lamp(ctx, id, diff);
    d = one_list(vf) ? 0 : dix(diff);
    n = open || d == 3 ? p->cnt[vf][d] : p->own[vf] >> d & 1;
    mask = open ? p->mask[vf][d] : p->closed[vf][d];
    if (open && sdb.all_charts && vf >= VF_LEVEL && !one_list(vf) && d != 3) {
        s32 s, e;
        n += game_songs(ctx, vf, d);
        for (s = 0; s < FIRST; s++) {
            if ((e = game_chart(s, d)) >= 0) mask &= lamp_mask(s, e, I32(ctx + 0x20724));
            LOOP_PAD();
        }
    } else if ((l = game_list(ctx, vf, d))) {
        if (I32(l + 4)) mask &= l[8];
        n += I32(l + 4);
    }
    if (vf == VF_NOPLAY) return n ? 0 : 4;          /* like the game's NO PLAY folder */
    return n ? lamp_of(ctx, mask) : 0;
}
/* thunk 0x210d70: the lamp of a closed folder, for the charts of the selected difficulty alone */
s32 fold_lamp(u8 *ctx, s32 id, s32 diff) { return fold_lamp_of(ctx, id, diff, 0); }
/* jal 0x190074: the opened folder's own lamp, for the charts it shows */
s32 fold_lamp_open(u8 *ctx, s32 id, s32 diff) { return fold_lamp_of(ctx, opened_id(id), diff, 1); }

#define song_now ((s32 (*)(void))0x205e00)                     /* the song about to be played */
#define song_there(id) (((s32 (*)(s32))0x1e1970)(id))
#define chart_open(id, dp, diff) (((s32 (*)(s32, s32, s32))0x1e3b90)(id, dp, diff))
#include "style_sort.c"
#include "song_window.c"
#include "records.c"

/* fb_hook: the lists of a context are asked for. TRAINING and the course editor make two at once and show one: each is built when it is opened */
void fold_lists(u8 *ctx)
{
    s32 kind = I32(ctx + CTX_KIND);
    pool_t *p = pool_of(ctx, 0);
    s32 later = kind == KIND_TRAINING || kind == KIND_EDITOR;
    if (p && (kind == KIND_OWN || later)) p->ctx = 0;
    if (later) window_reset();
    else if (kind != KIND_OWN) fold_build(ctx);
}

#include "song_mixed_scene.c"

#include "statistics.c"

/* 0x1686f0 where TRAINING's settings are made: its song is the first of the list, not EMPRESS's 3y3s, which may not even be there */
#define TR_SETTINGS (*(u8 **)(*(u8 **)0x2ad390 + 0x10))
u8 *training_made(void)
{
    s32 key = ensure_saves() ? first_song() : NOSLOT;
    u16 keys[1] = { key };
    if (key != NOSLOT && bind_keys(keys, 1)) I32(TR_SETTINGS + 0x60) = (signed char)key_alias(key);
    return ((u8 *(*)(void))0x1686f0)();
}

/* 0x1e3b90 where TRAINING and RECORDS ask whether a chart can be chosen: a black ANOTHER may still be locked */
s32 training_black(s32 id, s32 dp, s32 diff)
{
    s32 key = alias_key(id);
    return chart_open(id, dp, diff) && !(diff == 4 && key >= SONG_KEY && black_locked(key - SONG_KEY, dp));
}
#include "select_badges.c"
#include "stats_rows.c"
#include "rivals.c"
#include "option_keys.c"
#include "courses.c"
#include "title_demo.c"
#include "auto_play.c"
#include "options_kept.c"
#include "event.c"
#include "credits.c"
#include "gallery.c"

/* Large-bank growth (asset_memory.c asset_grow): the row table, allocated by music select while the
 * workspace sits at the top of the heap, lands just below it and keeps the freed workspace from joining
 * the free space under it (an 8.3 MB block and the 7.2 MB workspace, split by the table). The growth frees it with the workspace. It is not taken again during play (a table taken
 * there did not survive the play: every folder showed the same rows after it); music select builds
 * its folders again after a play (fold_build, fold_copy) and window_storage takes a new one then. */
void window_rows_release(void)
{
    if(window.rows)free_(window.rows);
    window.rows=0;window.capacity=0;window.n=0;window_reset();
}

/* one chart into the folder stats, as FUN_00210d80 counts it: DJ level (9 = NO PLAY -> 8), clear lamp (7 -> 6,
 * 0 -> 1, stored from the end) */
static void tally_save(const u8 *sv, s32 *grade, s32 *lamp)
{
    s32 g = sv[0xb] >> 4, l = sv[0xf] >> 5;
    grade[g == 9 ? 8 : g]++;
    lamp[l == 7 ? 0 : l ? 6 - l : 5]++;
}
/* and one of EMPRESS's against the rival too (riv 0..9 one rival, 10 all; per-song score arrays [5][99]) win 0 / lose 1 /
 * unplayed 2 */
static void tally(u8 *ctx, s32 s, s32 d, u8 *sv, s32 riv, s32 *grade, s32 *lamp, s32 *rv)
{
    s32 u = 3, i, lo = riv, hi = riv + 1, off = s * 4 + d * 0x18c;
    tally_save(sv, grade, lamp);
    if (riv == 10) { lo = 0; hi = 10; }
    if ((u32)s >= 99 || d >= 5 || riv < 0 || riv > 10) hi = lo;
    for (i = lo; i < hi; i++) {
        s32 r = I32(ctx + off + i * 0x7bc + 0x21e70);
        if (r >= 0) {
            u = I32(ctx + off + 0x20738) < r;
            if (u) break;
        }
        LOOP_PAD();
    }
    if (u < 2 && !(sv[0xf] >> 5)) u = 2;
    if (u < 3) rv[u]++;
}

/* jal site 0x1918a4: folder stats panel FUN_00210d80(ctx, id, diff, grades[9], lamps[6], rivals[3]). The game counts
 * its own lists (EMPRESS songs) and gives -1s for ids >= 0x2b; ours are counted here, added songs added to LEVEL /
 * A-Z / NO PLAY too (bound aliases have their dummy saves, unbound slots are unplayed) */
static void fold_tally(u8 *ctx, pool_t *p, s32 id, s32 diff, s32 vf, s32 riv, s32 *grade, s32 *lamp, s32 *rv)
{
    s32 d = dix(diff), smode = I32(ctx + 0x20724), dp = I32(ctx + 0x20728), i, k, e;
    g_stats(ctx, id, diff, grade, lamp, rv);
    if (vf < VF_LEVEL || vf >= VF_EXHARD || (sdb.all_charts && !one_list(vf)))
        for (i = 0; i < 9; i++) { grade[i] = 0; if (i < 6) lamp[i] = 0; if (i < 3) rv[i] = 0; LOOP_PAD(); }
    if (vf >= VF_EXHARD) {
        const u8 *l = game_list(ctx, vf, 0);
        for (i = 0; l && i < I32(l + 4); i++) {
            tally(ctx, l[0x1f8 + i], l[9 + i], save_rec(l[0x1f8 + i], smode, l[9 + i]), riv, grade, lamp, rv);
            LOOP_PAD();
        }
    } else if (vf < VF_LEVEL || (sdb.all_charts && !one_list(vf))) {   /* the EMPRESS songs, as shown */
        game_charts_read(ctx, vf);
        for (i = 0; i < FIRST; i++) {
            if ((e = game_chart(i, d)) >= 0) tally(ctx, i, e, save_rec(i, smode, e), riv, grade, lamp, rv);
            LOOP_PAD();
        }
    }
    for (k = 0; k < (s32)sdb.n_new; k++) {
        u32 in = in_vf(p, k, vf, d, dp, smode);
        for (e = 0; in; e++, in >>= 1) { if (in & 1) tally_save(slot_save(k, smode, e), grade, lamp); LOOP_PAD(); }
        LOOP_PAD();
    }
    for (i = 0; i < 9; i++) {                           /* the panel has 3 digits */
        if (grade[i] > 999) grade[i] = 999;
        if (i < 6 && lamp[i] > 999) lamp[i] = 999;
        if (i < 3 && rv[i] > 999) rv[i] = 999;
        LOOP_PAD();
    }
}

/* The panel asks again every frame, and NO PLAY can hold 7,000 charts: a folder is counted once (folds_built is new
 * whenever the lists are). */
void fold_stats(u8 *ctx, s32 id, s32 diff, s32 *grade, s32 *lamp, s32 *rv)
{
    static struct { u32 built; u8 *ctx; s32 id, diff, riv, grade[9], lamp[6], rv[3]; } seen;
    pool_t *p = pool_live(ctx);
    s32 vf = vf_of(id), d = dix(diff), riv = rival_idx() - 2;
    if (vf < 0 || !p || !I32(ctx + CTX_KIND)) { g_stats(ctx, id, diff, grade, lamp, rv); return; }
    if (seen.built != folds_built || seen.ctx != ctx || seen.id != id || seen.diff != d || seen.riv != riv) {
#ifdef SELECT_PROFILE
        unsigned profile_start=sp_span();
#endif
        fold_tally(ctx, p, id, diff, vf, riv, seen.grade, seen.lamp, seen.rv);
        seen.built = folds_built; seen.ctx = ctx; seen.id = id; seen.diff = d; seen.riv = riv;
#ifdef SELECT_PROFILE
        if(profile_start)sp_note(10,2,sp_span()-profile_start,id,d,vf,I32(ctx+0x20724),I32(ctx+0x20728),0,0);
#endif
    }
    memcpy_(grade, seen.grade, sizeof seen.grade);
    memcpy_(lamp, seen.lamp, sizeof seen.lamp);
    memcpy_(rv, seen.rv, sizeof seen.rv);
}

#ifndef HOST_TEST
#ifdef PLAY_LIFT
static u32 lift_pixels(u32);static void lift_sync(void),lift_prepare(void),lift_way_update(u32),toggle_before(void),toggle_after(void),lift_draw(void),fh_keep(void);
static u32 lift_route_mask;
#endif
#include "customize_render.c"
#else
static void cs_apply(void){}
#endif

/* Called after the original play geometry setup, before any frame is queued.
 * The imported base frame uses its own intro, so bypass native frame themes
 * for this layout only. This changes the play object, never the saved choice. */
#ifndef HOST_TEST
static void ch_put(void), skins_roll(void);
static void arcade_frame_select(u8 *play);
static s32 arcade_hud(const s32 *node), party_frame_put(u8 *play);
static void tempo_range(const s32 *node);
extern u32 arcade_frame_on;
#endif
void frame_select(u8 *play)
{
    cs_apply();
#ifndef HOST_TEST
    skins_roll();
    ch_put();
    auto_begin();
    party_frame_put(0);
    event_frame(0);
    ca_frame(play);
    arcade_frame_select(play);
    if (!party_frame_put(play)) event_frame(play);
#endif
    if (FRAME_FITS(skin.frame_pack, I32(play))) {
        play[9] = 0;
        play[4] = 0;
    }
}

#ifndef HOST_TEST
/* ---- Skin settings: lane brightness ---- */
void tint_body(u8 *entry, u16 *rect, u8 *params);                  /* songdb.S: the original FUN_00135540 */

#include "eighth_hud.c"

/* lane interior (x, y, w, h) of the lane sprite of skins #67..#72 (lane_spr, songdb.S): #69 / #70 also carry the
 * progress bar frame (left / right) and a bottom edge in that sprite, which keep their colours */
static const u16 lane_in[6][4] = { { 0, 0, 144, 321 }, { 0, 0, 144, 321 }, { 13, 0, 233, 321 },
                                   { 2, 0, 233, 321 }, { 0, 0, 144, 321 }, { 0, 0, 233, 321 } };

/* tint_hook (every sprite draw) for a skin's lane sprite: the sprite in up to 5 pieces (borders untinted, the lane
 * interior with skin.lane_tint); a piece = the rect cut down + the pivot moved by the cut (FUN_00139200 places
 * left = x - pivot * zoom), so the pieces land where the whole sprite would */
void lane_draw(u8 *entry, u16 *rect, u8 *params, s32 k)
{
    u32 coloured=k>=6; k%=6;
    static const u16 colour_in[6][4]={{0,0,144,321},{0,0,144,321},{41,0,233,321},{366,0,233,321},{0,0,144,321},{0,0,233,321}};
    const u16 *in = coloured?colour_in[k]:lane_in[k];
    static const u16 djt_wide_in[4] = { 2, 0, 233, 321 };
    static const u16 eighth_wide_in[4] = { 0, 0, 233, 321 };
    if (!coloured && k == 2 && skin.frame_pack == 1) in = djt_wide_in;
    if (!coloured && ((k == 2 && (skin.frame_pack == 2 || arcade_frame_on)) || ((k == 2 || k == 3) && skin.frame_pack > 3)))
        in = eighth_wide_in;
    u32 *tint = RM_ACTIVE(RM_TINT) ? (u32 *)0xff000 : &cur_tint, resting = *tint;   /* ReMOD: its tint word */
    s32 px = I32(params + 8), py = I32(params + 12), i;
    s32 w = rect[2], h = rect[3], x1 = in[0] + in[2], y1 = in[1] + in[3];
    s32 piece[5][5] = { { in[0], in[1], in[2], in[3], 1 },          /* interior */
                        { 0, 0, in[0], h, 0 }, { x1, 0, w - x1, h, 0 },            /* left, right */
                        { in[0], 0, in[2], in[1], 0 }, { in[0], y1, in[2], h - y1, 0 } };   /* top, bottom */
    u16 r[4];
    for (i = 0; i < 5; i++) {
        s32 *p = piece[i];
        if (p[2] <= 0 || p[3] <= 0) continue;
        r[0] = rect[0] + p[0]; r[1] = rect[1] + p[1]; r[2] = p[2]; r[3] = p[3];
        I32(params + 8) = px - p[0];
        I32(params + 12) = py - p[1];
        *tint = p[4] ? skin.field[cs_lane_side(params)].tint : resting;
        tint_body(entry, r, params);
        LOOP_PAD();
    }
    I32(params + 8) = px;
    I32(params + 12) = py;
    *tint = resting;
}

/* bpm_hook, nothing to show (no song selected / a folder row): the panel's BPM label (scene +0xa8) becomes MUSIC
 * NUMBER like the game does when the cursor reaches a folder row. Needed on a clean entry: the panel setup chose
 * the BPM label there (selection not -1 yet at that point) */
void mn_label(u8 *scene, s32 colour)
{
    u32 *spr = *(u32 **)(scene + 0xa8);
    if (!spr || (u32)colour > 1 || (spr[0] != LBL_BPM[colour] && spr[0] != LBL_RANGE[colour])) return;
    spr_set(spr, LBL_MUSIC[colour], 0x10);       /* restarts its animation (the digits come in later frames); the
                                                    game keeps the frame (0x130ec0 / 0x130e60) only between BPM labels */
}
#endif

/* ---- title sprites of added songs, loaded on demand ---- */

s32 vd_pread(u32 lba, u32 off, u32 n, void *buf);             /* vdisc.c */

#define CONTS ((u8 *)0x34aa80)          /* loaded data1 containers, 0x228 bytes each: +0x10 sheet descs {u16 w / 2,
                                           h / 2; u32 pixels, palette}, +0x210 data1 index, +0x214 sprite rects */
#define N_CONTS (*(s32 *)0x2ad030)
#define TEXCACHE ((u8 *)0x38d9a0)       /* VRAM texture cache, 0x18 bytes each: +4 pixels, +0x10 TEX0 (0 = upload) */
#define N_TEX (*(short *)0x2ad044)

u8 spr_buf[12 + SPR_W * 59] __attribute__((aligned(64)));       /* the menu overlays too (ui_overlay.c) */
static u32 ui_active; /* Exclusive code/read-window/result-title ownership. */
static void spr_forget_result(void);
/* A shared read window in the EXISTING scratch buffer. Adjacent title/genre/
 * artist sprites now share one read; bank+offset identity survives alias reuse.
 * No new buffer, heap allocation, background read or PLAY scheduling change. */
static u32 spr_read_bank,spr_read_off,spr_read_bytes;
static u32 spr_u16(const u8 *p){return p[0]|((u32)p[1]<<8);}
static u32 spr_u32(const u8 *p){return spr_u16(p)|(spr_u16(p+2)<<16);}
u32 vd_extent_size(u32 lba);
/* the exact length of slot k's wheel title in the bank, 0 if it has none: its offsets go up from slot to slot */
static u32 spr_wheel_bytes(u32 k)
{
    u32 off = sdb.spr_off[k*NSPR], at, i;
    for (i = k*NSPR+1; i < sdb.n_new*NSPR; i++) {
        at = sdb.spr_off[i];
        if (at != ~0u) return off != ~0u && at > off ? at - off : 0;
        LOOP_PAD();
    }
    at = vd_extent_size(sdb.spr_lba);
    return off != ~0u && at > off ? at - off : 0;
}
static const u8 *spr_source(s32 c,s32 k,u32 rows)
{
    if(ui_active)return 0;
    u32 off=sdb.spr_off[k*NSPR+c],start=off,bytes=c?0:spr_wheel_bytes(k),i,w,h,need;
    /* a wheel row needs its title alone, the panel all of a song's */
    if(!bytes || bytes>sizeof spr_buf)bytes=sizeof spr_buf;
    for(i=0;c && i<NSPR;i++)if(sdb.spr_off[k*NSPR+i]<start)start=sdb.spr_off[k*NSPR+i];
    if(off-start>sizeof spr_buf-12)start=off;
    for(i=0;i<3;i++) {
        if(spr_read_bank==sdb.spr_lba && off>=spr_read_off &&
           off-spr_read_off<=spr_read_bytes && spr_read_bytes-(off-spr_read_off)>=12) {
            const u8 *p=spr_buf+(off-spr_read_off);
            if(spr_u32(p)!=0x31525053u)break;
            w=spr_u16(p+4);h=spr_u16(p+6);
            if(!w || !h || w>SPR_W || h>48)break;
            need=12+w*(h>rows && !p[11]?rows:h)+(p[11]?0x400:0);
            if(need<=spr_read_bytes-(off-spr_read_off))return p;
            start=off;
        }
        if(i==2)break;
        spr_read_bytes=0;spr_forget_result();
        s32 n=vd_pread(sdb.spr_lba,start,bytes,spr_buf);
        if(n<12)break;
        spr_read_bank=sdb.spr_lba;spr_read_off=start;spr_read_bytes=n;
        start=off;bytes=sizeof spr_buf;
        LOOP_PAD();
    }
    spr_read_bytes=0;return 0;
}    /* one complete title sprite, bounded by the strip geometry */
#include "result_title.c"
#ifdef SPR_ASYNC
#include "select_artwork.c"
#include "song_preview.c"
#endif

/* 16 pixels of a row into a PSMT8 sheet as the game uploads it (GS swizzle): to = the row's part of the sheet,
 * turn = 16 where the row's columns are swapped by fours */
static void swizzle16(u8 *to, u32 turn, const u8 *from)
{
    u8 *a = to + turn, *b = to + (turn ^ 16);
    a[0] = from[0]; a[4] = from[1]; a[8] = from[2]; a[12] = from[3];
    b[0] = from[4]; b[4] = from[5]; b[8] = from[6]; b[12] = from[7];
    a[2] = from[8]; a[6] = from[9]; a[10] = from[10]; a[14] = from[11];
    b[2] = from[12]; b[6] = from[13]; b[10] = from[14]; b[14] = from[15];
}
/* a w x h picture into rows y0.. of a sheet sw wide, `blank` beside and under it down to `rows` */
static void sheet_put(u8 *sheet, u32 sw, u32 y0, u32 rows, const u8 *picture, u32 w, u32 h, u8 blank)
{
    u8 edge[16], none[16];
    u32 x, y, i;
    for (i = 0; i < 16; i++) { none[i] = blank; LOOP_PAD(); }
    for (y = 0; y < rows; y++) {
        u32 at = y0 + y, turn = ((at >> 1 ^ at >> 2) & 1) << 4, wide = y < h ? w : 0;
        u8 *to = sheet + (at >> 2) * 4 * sw + (at & 1) * 2 * sw + (at >> 1 & 1);
        const u8 *from = picture + y * w;
        for (i = 0; i < 16; i++) { edge[i] = i < (wide & 15) ? from[(wide & ~15u) + i] : blank; LOOP_PAD(); }
        for (x = 0; x < sw; x += 16, to += 32) { swizzle16(to, turn, x + 16 <= wide ? from + x : x < wide ? edge : none); LOOP_PAD(); }
        LOOP_PAD();
    }
}

/* handle of song slot k's sprite in container c: a cache slot, loaded from the bank on a miss */
/* the loaded copy of a title container, 0 = not loaded (or its load found no memory: base 0) */
static u8 *spr_cont(spr_cache_t *sc)
{
    u32 i;
    for (i = 0; i < (u32)N_CONTS; i++) {
        u8 *e = CONTS + i * 0x228;
        if (*(u32 *)(e + 0x210) == sc->cont && *(u32 *)e) return e;
        LOOP_PAD();
    }
    return 0;
}

/* Each added song has its own sprite in every title container (the launcher's empty rects after the strips:
 * sprite first + n + k), so a handle the game keeps stays that song's. Its pixels live in one of the n strips while
 * resident (its rect points there); evicted or after the container is loaded again its rect is 0x0 (draws nothing)
 * until spr_ensure loads it again (called by the getters and before every draw of such a sprite). */
#define SONG_RECT(sc, rects, k) ((rects) + ((sc)->first + (sc)->n + (k)) * 8)
#ifdef SPR_ASYNC
static int sa_cached(u32 c,u32 k){
 spr_cache_t *sc=&sdb.spr[c];u8 *e=spr_cont(sc);
 if(!sc->n||!e)return 1; /* no loaded destination to prepare yet */
 for(u32 i=0;i<sc->n;i++)if(sc->key[i]==k){
  u8 *r=SONG_RECT(sc,(u8 *)(long)*(u32 *)(e+0x214),k);return *(u16 *)(r+4)!=0;
 }
 return 0;
}
#endif

/* song slot k's sprite of container c resident in the loaded container e */
/* Title sprite diagnostics for the input log ('SPD1', input_probe.c), reset when a chart starts
 * (asset_memory.c): [1] title getter calls for added songs (big title, genre, artist), [2] the last such
 * handle, [3] getter calls that fell back to the record, [4..8] spr_ensure: already resident, overlay
 * active, no worker source, bad sprite, written; [9] title container not loaded (getter or draw),
 * [10] [11] the last sprite rect miss (info_miss: container, sprite), [12] loaded containers when one
 * was missing, [13..31] their data1 ids. */
volatile u32 spr_diag[32];
void spr_diag_reset(void){for(u32 i=0;i<32;i++){spr_diag[i]=0;LOOP_PAD();}}
static void spr_diag_missing(void)
{
    u32 i,n=(u32)N_CONTS;
    spr_diag[9]++;spr_diag[12]=n;
    for(i=0;i<19;i++){spr_diag[13+i]=i<n?*(u32 *)(CONTS+i*0x228+0x210):0;LOOP_PAD();}
}

static void spr_ensure(s32 c, u8 *e, s32 k)
{
#ifdef SELECT_PROFILE
    unsigned profile_start=sp_span();
#endif
    spr_cache_t *sc = &sdb.spr[c];
    u8 *rects = (u8 *)(long)*(u32 *)(e + 0x214), *rect = SONG_RECT(sc, rects, k), *strip, *desc, *px;
    u32 i, j, w, h, sw, y0, n;
    const u8 *source=spr_buf, *palette;
    int retained=c==0 && result_title_has(sdb.spr_lba,sdb.spr_off[k*NSPR+c]);
    for (j = 0; j < sc->n; j++) {
        if (sc->key[j] == k) break;
        LOOP_PAD();
    }
    if (j < sc->n && *(u16 *)(rect + 4)) { sc->used[j] = ++sc->tick;spr_diag[4]++;
#ifdef SELECT_PROFILE
        sp_art(2,c,k,profile_start?sp_span()-profile_start:0);
#endif
        return; }
    if(ui_active){spr_diag[5]++;return;} /* A modal overlay owns this scratch until its call returns. */
#ifdef SPR_ASYNC
    /* A pending miss cannot evict an on-screen owner or issue FILEIO. */
    if(sa.waiting && !retained)return;
    if(sa.data && !retained){source=sa_source(c,k);if(!source){spr_diag[6]++;return;}}
    /* Pages make several cold labels available together. Keep metadata
     * getters from spending the upload budget before visible draws arrive. */
    if(sa.wheel_state==1&&!c){
        if((!sa.drawing&&(u32)k!=sa_focus())||sa.uploads>=4)return;
        sa.uploads++;
    }
#endif
#ifdef SELECT_PROFILE
    /* Count materializations, not repeated pending demands every draw. */
    sp_art(3,c,k,0);
#endif
    for (i = 0; i < sc->n; i++) { if (sc->key[i] == k) sc->key[i] = NOSLOT; LOOP_PAD(); }   /* stale (reloaded) */
    for (i = j = 0; i < sc->n; i++) {
        if (sc->key[i] == NOSLOT) { j = i; break; }
        if (sc->used[i] < sc->used[j]) j = i;
        LOOP_PAD();
    }
    if (sc->key[j] != NOSLOT) {                          /* evict: that song's sprite draws nothing until reloaded */
        u8 *old = SONG_RECT(sc, rects, sc->key[j]);
        *(u16 *)(old + 4) = 0; *(u16 *)(old + 6) = 0;
    }
    sc->key[j] = k;
    sc->used[j] = ++sc->tick;
    strip = rects + (sc->first + j) * 8;
    y0 = *(u16 *)(strip + 2);
    desc = e + 0x10 + (y0 >> 10) * 0x10;
    sw = *(u16 *)desc * 2;                              /* descs hold the PSMCT32 upload size: w / 2, h / 2 */
    px = (u8 *)(long)*(u32 *)(desc + 4);
    /* Disk cache changes/short reads must never become dimensions or pixels.
     * Keep the stable song handle empty so the next draw can retry safely. */
    if(retained){source=result_title.data;result_title_stats[1]++;}
    #ifdef SPR_ASYNC
    else if(sa.data){if(!(source=sa_unpacked(source)))goto bad_sprite;} /* the worker has looked at the rest */
#endif
    else if(!(source=spr_source(c,k,sc->rows)))goto bad_sprite;
    if(spr_u32(source)!=0x31525053u)goto bad_sprite;
    w = spr_u16(source+4); h = spr_u16(source+6);
    if (!w || !h || w>sw || h>48) goto bad_sprite;
    palette = source[11] ? source + 12 + w * h : (const u8 *)(long)*(u32 *)(e + 0x18 + spr_u16(source + 8) * 0x10);
    if(h>sc->rows)h=sc->rows;
    n = w * h;
    if (n > sizeof spr_buf - 12) goto bad_sprite;
    if(retained){if(12+n>result_title.bytes)goto bad_sprite;}
    sheet_put(px, sw, y0 & 1023, sc->rows, source + 12, w, h, source[10]);
    if (c == 1) memcpy_((u8 *)(long)*(u32 *)(desc + 8), palette, 0x400);     /* a large title has its sheet to itself */
    *(u16 *)rect = 0; *(u16 *)(rect + 2) = y0; *(u16 *)(rect + 4) = w; *(u16 *)(rect + 6) = h;
    for (i = 0; i < (u32)N_TEX; i++) {                 /* re-upload the sheet */
        if (*(u32 *)(TEXCACHE + i * 0x18 + 4) == (u32)(long)px) *(unsigned long long *)(TEXCACHE + i * 0x18 + 0x10) = 0;
        LOOP_PAD();
    }
#ifdef SELECT_PROFILE
    sp_art(4,c,k,profile_start?sp_span()-profile_start:0);
#endif
    spr_diag[8]++;
    return;
bad_sprite:
    spr_diag[7]++;
    sc->key[j]=NOSLOT;
    *(u16 *)(rect+4)=0;*(u16 *)(rect+6)=0;
#ifdef SELECT_PROFILE
    sp_art(5,c,k,profile_start?sp_span()-profile_start:0);
#endif

}

#ifdef SPR_ASYNC
/* Called only on main at the existing sprite getter/draw boundary. Worker
 * completion isn't dequeue; never publish while any native request still owns
 * the buffer/container. Cache the wheel even if its native callback was early. */
static __attribute__((noinline)) void sa_publish(void){
 if(!sa.live||ui_active||sa.state!=2||sa_word(0x78af08)||sa_word(0x78b70c)||sa.bank!=sdb.spr_lba)return;
 if(sa.kind){sa_wheel_publish();return;}
 sa_barrier();sa_hold_focus();
 if(sa.published)return;
 sa.published=1;sa.ready++;
 if(sdb.spr_off[sa.job*NSPR]!=~0u){u8 *e=spr_cont(&sdb.spr[0]);if(e&&sdb.spr[0].n)spr_ensure(0,e,sa.job);}
}
#endif

/* handle of song slot k's sprite in container c (resident if the container is loaded) */
static u32 spr_get(s32 c, s32 k)
{
#ifdef SPR_ASYNC
    sa_publish();
#endif
    spr_cache_t *sc = &sdb.spr[c];
    u8 *e = spr_cont(sc);
    if (e) spr_ensure(c, e, k);
    else if (c) spr_diag_missing();
#ifdef SELECT_PROFILE
    if(e)sp_art(8,c,k,0);
#endif
    return (u32)sc->cont << 16 | (sc->first + sc->n + k);
}

/* FUN_00135720 (draw sprite: container, sprite): an added song's title sprite is made resident before it is drawn
 * (the game keeps handles across container reloads and evictions) */
void spr_draw(s32 cont, s32 idx)
{
    s32 c = cont - 0x12a;
    spr_cache_t *sc;
    u8 *e;
    u32 k;
    if ((u32)c >= NSPR) return;
    sc = &sdb.spr[c];
    k = idx - sc->first - sc->n;
    if (!sc->n || k >= sdb.n_new || sdb.spr_off[k * NSPR + c] == ~0u) return;
    if (!(e = spr_cont(sc))) { if (c) spr_diag_missing(); return; }
#ifdef SPR_ASYNC
    sa_publish();sa.drawing=1;
#endif
    spr_ensure(c, e, k);
#ifdef SPR_ASYNC
    sa.drawing=0;
#endif
}

/* FUN_001e3410 / 33d0 / 3390 / 3350 (song id -> wheel title / big title / genre / artist sprite handle) */
static u32 title_of(s32 row, s32 c)
{
    static const u8 field[NSPR] = { 0xb8, 0xb0, 0xac, 0xb4 };
    s32 k = row - FIRST;
    u32 h;
    if (k < 0) return *(u32 *)(rec_of(song_ctx(), row) + field[c]);
    if (!sdb.spr_off || sdb.spr_off[k * NSPR + c] == ~0u || !sdb.spr[c].n) { if (c) spr_diag[3]++; return 0; }
    h = spr_get(c, k);
    if (c) { spr_diag[1]++; spr_diag[2] = h; }
    return h;
}
static u32 title_spr(s32 id, s32 c, s32 field)
{
    s32 row = song_catalog_row(id);
    u32 h;
    if (row < 0) return 0;
    h = title_of(row, c);
    return h ? h : *(u32 *)(rec_of(song_ctx(), id) + field);
}
u32 spr_wheel(s32 id) { return title_spr(id, 0, 0xb8); }
u32 spr_big(s32 id) { return title_spr(id, 1, 0xb0); }
u32 spr_genre(s32 id) { return title_spr(id, 2, 0xac); }
u32 spr_artist(s32 id) { return title_spr(id, 3, 0xb4); }

#include "roulette.c"

/* ---- current folder: never the hidden ALL VERSION ---- */

#define vis_orig ((s32 (*)(u8 *, s32, s32, s32))0x1d8e30)        /* FUN_001d8e30(save, id, mode, x) */
/* MS_STATE: music-select state; +0x30 current folder. */
#define ROW_FOLDER 125                                          /* an open folder's first row, its bar, among the songs */

static s32 empress_on(void)
{
    for (s32 i = 0; i < 99; i++) { if (sdb.present[i]) return 1; LOOP_PAD(); }
    return 0;
}

static s32 shown(s32 id)
{
    if (id == 2 || (id == 1 && !empress_on())) return 0;
    if ((u32)(id - FOLD0) < NFOLD) return sdb.fold_n[id - FOLD0] != 0;
    return 1;
}

static s32 first_folder(void)
{
    s32 id = 0, n = 0;
    while (id != 0xff && !shown(id) && n++ < 256) { id = sdb.next[id]; LOOP_PAD(); }
    return id == 0xff ? 1 : id;
}

static s32 home_folder(void) { return skin.home_folder && shown(skin.home_folder); }

/* FUN_001d8580 (saved song; -1 before a game's first, which leaves the folders closed) at song select's two calls: the
 * home folder's own bar, so that folder is open. Not in BEGINNER, whose one list has no folder, nor before PARALLEL ROTATION's
 * folder, which asks first. */
s32 saved_song(u8 *save)
{
    s32 song = I32(save + 0x68), waits = event_waits();
    if (waits >= 0) return event_alias(SONG_KEY + waits, song);
    return song == -1 && home_folder() && !event_on() && I32(MS_STATE + 0x38) ? ROW_FOLDER : song;
}

/* FUN_001d85c0 (saved folder; 0 / -1 when none): a folder in the menu */
s32 saved_folder(s32 id)
{
    s32 waits = event_waits();
    if (waits >= 0 && shown(FOLD0 + sdb.slot_fold[waits])) return FOLD0 + sdb.slot_fold[waits];
    if (id == -1 && home_folder()) return skin.home_folder;
    if (id == 0x2a) return rotation_on() && (!event_on() || waits >= 0) ? first_folder() : id;
    if (((u32)id < 0x2c || (u32)(id - FOLD0) < NFOLD) && shown(id)) return id;
    if (id == RM_EXH_FOLDER && RM_ACTIVE(RM_EXHARD)) return id;        /* ReMOD's EX-HARD CLEAR folder */
    return first_folder();
}

/* 0x18bcfc: the current folder's re-check; the game resets an invisible one to 0 -> the first menu folder */
s32 vis_cur(u8 *save, s32 id, s32 mode, s32 x)
{
    if (shown(id) && ((u32)(id - FOLD0) < NFOLD || vis_orig(save, id, mode, x))) return 1;
    *(s32 *)(MS_STATE + 0x30) = first_folder();
    return 1;
}

/* ---- song variants ---- */

#ifndef HOST_TEST
#define pad_select ((s32 (*)(s32))0x13ad30)                    /* SELECT held (port), NO CRIME J's check */
static unsigned char usb_input_menu[2];                        /* usb_hid/native.c: a port's turntable is given the menus' way round */
#define pad_turned(s, cw) ((s32 (*)(s32))(usb_input_menu[s] ? (cw) ^ 0x20 : (cw)))(s)
#define pad_cw(s) pad_turned(s, 0x13ae50)                      /* turntable clockwise (+0x59 of the pad state) */
#define pad_ccw(s) pad_turned(s, 0x13ae70)                     /* turntable counter-clockwise (+0x57) */
#define SONG_OVERRIDE (*(s32 *)0x2ace5c)                       /* -1, or the song loaded instead (99 = NO CRIME J) */
#define DICE(r) __asm__ volatile("mfc0 %0, $9" : "=r"(r))       /* COP0 Count: random enough for a dice roll */
static u32 qr_variant_restore(s32 song);
#endif

/* replaces the jal FUN_00205e00 of the NO CRIME check (0x1f5f18): an added song with variants loads one of them
 * when SELECT (+ turntable) is held, or by chance; the variant plays as alias VARIANT */
s32 variant_song(void)
{
    s32 s = song_now(), a = s & 0xff, row=song_catalog_row(s), i, sel, cw, ccw, pick = -1;
    u32 roll;
    u16 k;
#ifndef HOST_TEST
    /* SELECT on RESULT Continue means keep this attempt, not select another
     * chart/audio variant. This getter is used ONLY by the NO CRIME check;
     * a handled source returns the non-song sentinel to skip its held key. */
    if(qr_variant_restore(s))return -1;
#endif
    if (row < FIRST || a == VARIANT || !sdb.nvar) return s;
    k=row-FIRST;
    sel = pad_select(0) || pad_select(1);
    cw = pad_cw(0) || pad_cw(1);
    ccw = pad_ccw(0) || pad_ccw(1);
    DICE(roll);
    for (i = 0; i < (s32)sdb.nvar && i<MAXVAR && pick < 0; i++) {
        var_t *v = &sdb.vars[i];
        if (v->main != k) continue;
        if (sel ? (v->how == VAR_SELECT && !cw && !ccw) || (v->how == VAR_CW && cw) || (v->how == VAR_CCW && ccw)
                : v->pct && roll % 100 < v->pct)
            pick = v->var;
        LOOP_PAD();
    }
    if (pick >= 0 && (u32)pick<sdb.n_new) {
        sdb.slot_of[VARIANT] = pick;
        SONG_OVERRIDE = VARIANT;
    }
    return s;
}

#ifndef HOST_TEST
/* pixels ReMOD's own LIFT has a side's judge line up: the bottom of the game's note clip (0x25f2b0) is 0x141 less it.
 * It moves the judgement text as that is drawn, so the height the game keeps for it does not have it. */
static s32 remod_lift(u32 side){return RM_ACTIVE(RM_LIFT)&&!skin.home_game?0x141-*(const volatile short *)(unsigned long)(0x25f2b6u+side*8u):0;}
#include "gauge_shift.c"
static void bn_reset(void),bn_start(void),bn_draw(void);
static u32 fh_wait_field(void);
#ifdef HOLDS
#include "../holds/holds.c"
#include "../holds/holds_empress.c"
#endif
#include "fast_slow.c"
#include "customize_judgement.c"
#include "customize_assets.c"
#include "bpm_notice.c"
#include "floating_hispeed.c"
#ifndef HOST_TEST
#include "arcade_frame.c"
#include "custom_choices.c"
#endif
#ifdef PLAY_LIFT
#include "lift.c"
#include "hidden.c"
#include "arcade_covers.c"
#endif
static void qr_select_clear(void);
#include "mod_menu.c"
#include "lane_option.c"
#include "choice_list.c"
#include "qpro.c"
#include "dellar.c"
#include "shop.c"
#include "stage_result.c"
#include "result_leave.c"
#include "qpro_scenes.c"
#include "party_screens.c"
#include "party_flow.c"
#include "party_play.c"
#include "kingdom_play.c"
#include "quick_retry.c"
#include "ranking.c"
#include "song_resources.c"
#if defined(USB_HID) || defined(PLAY_PREVIEW)
static int pve_asset_queue(u32 *);
#define ASSET_PREVIEW_QUEUE(q) pve_asset_queue(q)
#endif
#include "asset_memory.c"
#include "popup.c"
#include "qpro_screen.c"
#ifdef PREP_WATCH
#include "prep_watch.c"
#endif
#endif

#ifndef HOST_TEST
#include "save_runtime.c"
#endif

#if defined(INPUT_LOG) && !defined(HOST_TEST)
#include "input_probe.c"
#endif
#ifndef HOST_TEST
#ifdef USB_BOOT_TEXT
static void boot_loop_note(u32,u32,u32);
#endif
#include "audio_dispatch.c"
#endif

#if defined(EXIT_TRACE) && !defined(HOST_TEST)
#include "exit_trace.c"
#endif

#if defined(USB_BOOT_TRACE) && !defined(HOST_TEST)
#include "boot_trace.c"
#endif

#if defined(LOAD_PROFILE) && !defined(HOST_TEST)
#ifdef PREP_PROBE
#include "prep_probe.c"
#endif
#ifdef SELECT_PROFILE
#include "select_profiler/capture.c"
#else
#include "load_profile.c"
#endif
#endif

#ifdef USB_HID
#include "usb_hid/native.c"
#endif

#if !defined(HOST_TEST) && (defined(USB_HID) || defined(PLAY_PREVIEW))
#include "play_preview.c"
#endif

#ifdef PREVIEW_TRACE
#include "preview_trace.c"
#include "preview_fault.c"
#endif
