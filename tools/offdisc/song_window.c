/* Canonical song rows never enter a native byte array. Only this bounded,
 * cyclic view is handed to the original wheel/selection animation code. NO PLAY
 * can hold 7,000 rows after a song with a large bank, so a row is 4 bytes; `sorted` is what it is while they are put in
 * order: the folder's order << 16 | the place among all titles << 3 | the difficulty. */
typedef union { struct { u16 key:13,diff:3; }; u32 sorted; } song_row_t;
_Static_assert(sizeof(song_row_t)==4,"song row");
static struct {
    song_row_t *rows;
    s32 capacity,n,header,view,origin,initial,initial_base,active,kind,id,diff,mixed;
    u8 *ctx,*songs,*diffs,*wheel;
} window;

/* TRAINING's list, the same wheel without special rows: +0xc its cursor, +0x60 the song chosen */
#ifndef HOST_TEST
#define TR_STATE (*(u8 **)0x2ad374)
#define TR_WHEEL (*(u8 **)0x2ad378)
#endif
/* the course editor's: five songs of ED_ENTRY bytes, the one in hand, the cursor of the list */
#define ED_ENTRIES 0x110
#define ED_ENTRY 0x34
#define ED_AT 0x250
#define ED_CURSOR 0x254
#ifndef HOST_TEST
#define ED_STATE (*(u8 **)0x2ad368)
#define ED_WHEEL (*(u8 **)0x2ad36c)
#endif
#define ED_SONG(i) I32(ED_STATE+ED_ENTRIES+(i)*ED_ENTRY)
/* RECORDS' screen, known by its list (0x167920): +0x15c its cursor, +0x198 its wheel */
#define RD_SONGS 0x1a4
#define RD_CURSOR (*(s32 *)(window.songs-RD_SONGS+0x15c))
#define RD_WHEEL ((u8 *)(long)*(u32 *)(window.songs-RD_SONGS+0x198))
static s32 window_training(void) { return window.active && window.kind==KIND_TRAINING; }
static s32 window_records(void) { return window.active && window.kind==KIND_RECORDS; }
static s32 window_editor(void) { return window.active && window.kind==KIND_EDITOR; }
static s32 window_plain(void) { return window_training() || window_records() || window_editor(); }
/* the wheel that shows the list, 0 = none */
static u8 *window_wheel(void)
{
    if(window_training())return TR_WHEEL;
    if(window_records())return RD_WHEEL;
    if(window_editor())return ED_WHEEL;
    return MS_STATE?MS_WHEEL:0;
}

static void window_reset(void) { window.active=0;window.wheel=0; }

/* Reserve storage before reporting rows to a native caller. An allocation
 * failure yields an empty folder, never an advertised but unwritten tail.
 * Session saves are reserved here too, so alias eviction cannot fail mid-scroll. */
static s32 titles_sorted(void);
static s32 records_row(u8 *songs,s32 *chart),records_rate(s32 key,s32 dp,s32 mode,s32 diff);
static void records_notes_all(void);
void draw_buffer_hold(void);   /* asset_memory.c */
void window_rows_release(void);
static s32 window_storage(s32 added)
{
    RT_STEP(0x52);
    s32 capacity=((added+LIST_MAX+511)&~511);song_row_t *rows;
    draw_buffer_hold();
    if (!ensure_saves() || !titles_sorted())return 0;
    if (window.capacity>=added+LIST_MAX)return 1;
    rows=malloc_(capacity*sizeof(song_row_t));
    if (!rows) {                            /* the present table's space may be what is missing */
        window_rows_release();
        rows=malloc_(capacity*sizeof(song_row_t));
        if (!rows)return 0;
    }
    if (window.rows)free_(window.rows);
    window.rows=rows;window.capacity=capacity;return 1;
}

static s32 wrap_row(s32 i,s32 n)
{
    i%=n;return i<0?i+n:i;
}

/* native rows: the song list record; added rows: their summary (records are off the block) */
static s32 row_level(s32 key,s32 dp,s32 diff)
{
    if(key>=SONG_KEY)return slot_summary(key-SONG_KEY)[SUM_LEVELS+(dp?5:0)+diff];
    return rec_of(song_ctx(),key)[0x4a+(dp?5:0)+diff];
}

static s32 row_bpm(s32 key)
{
    const u8 *b=key>=SONG_KEY?slot_summary(key-SONG_KEY)+SUM_BPM:rec_of(song_ctx(),key)+0x42;
    s32 lo=(short)(b[0]|b[1]<<8),hi=(short)(b[2]|b[3]<<8);
    return hi<0?lo:hi;
}

/* the title bytes compared when there are no sort ranks: an added row has only its first byte */
static const u8 *row_title(s32 key,u8 *one)
{
    if(key<SONG_KEY)return rec_of(song_ctx(),key);
    one[0]=slot_summary(key-SONG_KEY)[SUM_TITLE];one[1]=0;return one;
}

static u8 *row_save(s32 key,s32 mode,s32 diff)
{
    return key>=SONG_KEY?slot_save(key-SONG_KEY,mode,diff):save_rec(key,mode,diff);
}

static s32 alias_key(s32 id)
{
    s32 row=song_catalog_row(id);
    return row<0?-1:row<FIRST?row:SONG_KEY+row-FIRST;
}

/* bit d = the song (canonical key) has chart d in the folder shown */
static u32 window_charts(s32 key)
{
    pool_t *p=pool_live(window.ctx);s32 i;u32 bits=0;
    if (key>=SONG_KEY)return p?p->listed[key-SONG_KEY]:0;
    for (i=0;i<I32(window.ctx+4);i++) {if (window.ctx[0x1f8+i]==key)bits|=1u<<window.ctx[9+i];LOOP_PAD();}
    return bits;
}

/* The rows of the catalog (EMPRESS id, or FIRST + slot) in the order of their titles: made once, in the place of the
 * launcher's ranks, or by the titles without those */
static u16 *by_title;
static s32 row_key(s32 row){return row<FIRST?row:SONG_KEY+row-FIRST;}
static s32 title_compare(s32 a,s32 b)
{
    u8 xo[2],yo[2];const u8 *x,*y;s32 i;
    if(sdb.sort_version==1 && sdb.sort_rank){
        i=(s32)sdb.sort_rank[a]-sdb.sort_rank[b];
        return i?i:a-b;
    }
    x=row_title(row_key(a),xo);y=row_title(row_key(b),yo);
    for (i=0;i<64;i++) {
        if (x[i]!=y[i])return (s32)x[i]-y[i];
        if (!x[i])break;
        LOOP_PAD();
    }
    return a-b;
}
static void title_sift(u16 *rows,s32 root,s32 end)
{
    u16 v=rows[root];s32 child;
    while ((child=root*2+1)<end) {
        if (child+1<end && title_compare(rows[child],rows[child+1])<0)child++;
        if (title_compare(v,rows[child])>=0)break;
        rows[root]=rows[child];root=child;LOOP_PAD();
    }
    rows[root]=v;
}
static s32 titles_sorted(void)
{
    s32 n=FIRST+sdb.n_new,i;u16 *rows,v;
    if (by_title)return 1;
    rows=malloc_(n*2);
    if (!rows)return 0;
    for (i=0;i<n;i++) {rows[i]=i;LOOP_PAD();}
    for (i=n/2;i>0;i--) {title_sift(rows,i-1,n);LOOP_PAD();}
    for (i=n-1;i>0;i--) {v=rows[0];rows[0]=rows[i];rows[i]=v;title_sift(rows,0,i);LOOP_PAD();}
    if (sdb.sort_version==1 && sdb.sort_rank) {memcpy_(sdb.sort_rank,rows,n*2);free_(rows);rows=sdb.sort_rank;}
    by_title=rows;return 1;
}

/* the song that comes first by its title of those that are won: where a list begins that nothing was chosen from yet */
static s32 first_song(void)
{
    for (s32 i=0;titles_sorted() && i<FIRST+(s32)sdb.n_new;i++) {
        s32 row=by_title[i],k=row-FIRST;
        LOOP_PAD();
        if (k<0?row<99 && song_there(row):!(sdb.var_main && sdb.var_main[k]!=NOSLOT) && !event_locked(k) && course_fit(k))return row_key(row);
    }
    return NOSLOT;
}

static s32 row_order(u8 *ctx,s32 key,s32 diff,s32 mode,s32 dp,s32 smode)
{
    u8 *sv;
    s32 native=key<99,score,valid,miss;
    switch(mode) {
    case 0:return row_level(key,dp,diff);
    case 2:sv=row_save(key,smode,diff);miss=(short)(*(u16 *)(sv+12)<<1);miss>>=1;return miss<0?65535:miss;
    case 3:sv=row_save(key,smode,diff);score=(I32(sv+12)&0x1fffffff)>>15;valid=sv[15]>>5;return valid?-score:1;
    case 4:return native?I32(ctx+0x20ef4+diff*0x18c+key*4):records_rate(key,dp,smode,diff);
    case STYLE_SORT:{u32 style=sdb.style_of?sdb.style_of[key<SONG_KEY?key:FIRST+key-SONG_KEY]:0;return style?style:UNKNOWN_STYLE;}
    case 7:return row_bpm(key);
    case 8:return row_save(key,smode,diff)[11]>>4;
    case 9:
    case 10:
#ifndef HOST_TEST
        if (native) {
            if (mode==9)return ((s32 (*)(u8 *,s32,s32))0x216d50)(ctx,key,diff);
            return ((s32 (*)(u8 *,s32,s32,s32))0x216cb0)(ctx,rival_idx()-2,key,diff);
        }
#endif
        return 0;
    default:return 0;
    }
}

static short row_clamp(s32 order) { return order>32767?32767:order<-32768?-32768:order; }

/* The rows lo..hi in order but for runs of ROWS_LEFT, which rows_sort puts right; no two are the same */
#define ROWS_LEFT 12
static void rows_part(song_row_t *rows,s32 lo,s32 hi)
{
    while (hi-lo>=ROWS_LEFT) {
        u32 a=rows[lo].sorted,b=rows[(lo+hi)>>1].sorted,c=rows[hi].sorted,middle=a<b?b<c?b:a<c?c:a:a<c?a:b<c?c:b;
        s32 i=lo,j=hi;
        while (i<=j) {
            while (rows[i].sorted<middle) {i++;LOOP_PAD();}
            while (rows[j].sorted>middle) {j--;LOOP_PAD();}
            if (i<=j) {a=rows[i].sorted;rows[i++].sorted=rows[j].sorted;rows[j--].sorted=a;}
            LOOP_PAD();
        }
        if (j-lo<hi-i) {rows_part(rows,lo,j);lo=i;}
        else {rows_part(rows,i,hi);hi=j;}
    }
}
/* puts the rows in order, then their keys and difficulties in place */
static void rows_sort(void)
{
    song_row_t *rows=window.rows;s32 i,j;u32 v;
    rows_part(rows,0,window.n-1);
    for (i=1;i<window.n;i++) {
        v=rows[i].sorted;
        for (j=i;j && rows[j-1].sorted>v;j--) {rows[j].sorted=rows[j-1].sorted;LOOP_PAD();}
        rows[j].sorted=v;LOOP_PAD();
    }
    for (i=0;i<window.n;i++) {v=rows[i].sorted;rows[i].key=row_key(by_title[v>>3&0x1fff]);rows[i].diff=v&7;LOOP_PAD();}
}

static void pin_alias(s32 id,u32 stamp)
{
    s32 a=id&255;
    if (a!=PROBE && a!=VARIANT && song_catalog_row(id)>=FIRST)sdb.stamp[a]=stamp;
}

#define ROULETTE_TRIES 12
#if defined(INPUT_LOG) && !defined(SONG_PREVIEW_TEST)
static void sp_note(u32 code,u32 a,u32 b);  /* the debug runtime's preview trace (song_preview.c) */
#define sw_note(code,a,b) sp_note(code,a,b)
#else
#define sw_note(code,a,b) ((void)0)
#endif
static s32 bind_keys(u16 *keys,s32 n)
{
#ifdef SELECT_PROFILE
    unsigned profile_start=sp_span();
#endif
    s32 i,a,best,k,j;u32 now=++sdb.clock;
    for (i=0;i<n;i++) {
        if (keys[i]!=NOSLOT && keys[i]>=SONG_KEY && (a=sdb.alias_of[keys[i]-SONG_KEY]))sdb.stamp[a]=now;
        LOOP_PAD();
    }
    if (window_training())pin_alias(I32(TR_STATE+0x60),now);
    else if (window_editor()) {for (i=0;i<5;i++) {pin_alias(ED_SONG(i),now);LOOP_PAD();}}
    else if (!window_records() && MS_STATE) {
        pin_alias(I32(MS_STATE+0x24),now);pin_alias(I32(MS_STATE+0x28),now);
    }
    pin_alias(song_now(),now);  /* back from a play the song select looks for it by this alias */
    for (i=0;i<n;i++) {
        if (keys[i]==NOSLOT || keys[i]<SONG_KEY || sdb.alias_of[keys[i]-SONG_KEY])continue;
        best=-1;
        for (a=FIRST;a<255;a++) {
            if (a==VARIANT)a=128;
            if (sdb.stamp[a]!=now && (best<0 || sdb.stamp[a]<sdb.stamp[best]))best=a;
            LOOP_PAD();
        }
        if (best<0 || !stash_alias(best))return 0;
        k=keys[i]-SONG_KEY;
        if (sdb.slot_of[best]<sdb.n_new)sdb.alias_of[sdb.slot_of[best]]=0;
        sdb.slot_of[best]=k;sdb.alias_of[k]=best;sdb.stamp[best]=now;
        slot_expand(k,save_of(best,0,0));
        LOOP_PAD();
    }
#ifdef SELECT_PROFILE
    if(profile_start)sp_note(6,n,sp_span()-profile_start,sdb.clock,0,0,0,0,0,0);
#endif
    return 1;
}

static s32 key_alias(s32 key)
{
    return key<SONG_KEY?key:sdb.alias_of[key-SONG_KEY];
}

s32 fold_total(u8 *ctx,s32 id,s32 diff)
{
    pool_t *p=pool_live(ctx);s32 vf=folder_vf(ctx,p,id),n;
    if (vf<0)return g_count(ctx,id,diff);
    n=p->cnt[vf][one_list(vf)?0:dix(diff)];
    if (vf>=VF_LEVEL)n+=game_count(ctx,vf,id,diff);
    return n;
}

void fold_copy(u8 *ctx,s32 id,s32 diff,u8 *songs,u8 *diffs)
{
    RT_STEP(0x51);
#ifdef SELECT_PROFILE
    unsigned profile_start=sp_span(),fill_ticks=0,sort_ticks=0,bind_ticks=0,stage;
#endif
    pool_t *p=pool_live(ctx);u8 *l; s32 vf=folder_vf(ctx,p,id=opened_id(id)),beginner=vf>=0 && !I32(ctx+CTX_KIND),d=dix(diff),i,k,e,n=0,
        dp=I32(ctx+0x20728),smode=I32(ctx+0x20724),mode=I32(ctx+0x20734),
        kind=I32(ctx+CTX_KIND),every=every_chart(ctx,id),chart=-1,editor=kind==KIND_EDITOR,plain=kind==KIND_TRAINING || kind==KIND_RECORDS || editor,
        keep=kind==KIND_RECORDS?records_row(songs,&chart):kind==KIND_TRAINING?alias_key(I32(TR_STATE+0x60)):editor?alias_key(ED_SONG(I32(ED_STATE+ED_AT))):MS_STATE?alias_key(I32(MS_STATE+0x24)):-1;
    /* Retail A-Z folders ignore LEVEL/BPM/save sorting. */
    if(vf>=VF_ALPHA && vf<VF_NOPLAY)mode=1;
    window_reset();
    if (vf<0) {
        g_open(ctx,id,diff,songs,diffs);
#ifdef SELECT_PROFILE
        if(profile_start)sp_note(10,3,sp_span()-profile_start,id,d,0,0,0,0,0);
#endif
        return;
    }
    if (!window_storage(added_rows(ctx,p,vf,id,diff))) {I32(ctx+0x1fb84)=0;return;}
    s32 opening=kind==KIND_RECORDS && keep<0,start=0;
    if(mode==4 && kind==KIND_RECORDS)records_notes_all();
    if (beginner || every || one_list(vf)) {
        l=beginner?ctx+1000:every?ctx:game_list(ctx,vf,d);
        for (i=0;i<FIRST;i++) {game_charts[i]=0;LOOP_PAD();}
        for (i=0;l && i<I32(l+4) && !party_on();i++) {if (l[0x1f8+i]<FIRST)game_charts[l[0x1f8+i]]|=1u<<l[9+i];LOOP_PAD();}
    } else game_charts_read(ctx,vf);
    for (i=0;i<FIRST+(s32)sdb.n_new;i++) {
        s32 row=by_title[i];u32 in;
        k=row-FIRST;
        if (k>=0 && editor)in=editor_charts(p,k,diff);
        else if (k>=0 && every)in=event_locked(k)?0:p->listed[k];
        else if (k>=0)in=!beginner?in_vf(p,k,vf,d,dp,smode):p->listed[k]?1u<<(party_on()?party_chart(k):3):0;
        else if (beginner || every || one_list(vf))in=game_charts[row];
        else in=(e=game_chart(row,d))<0?0:1u<<e;
        for (e=0;in && n<window.capacity;e++,in>>=1) {
            LOOP_PAD();
            if (in&1)window.rows[n++].sorted=(u32)(row_clamp(row_order(ctx,row_key(row),e,mode,dp,smode))+0x8000)<<16|i<<3|e;
        }
        LOOP_PAD();
    }
    window.n=n;window.ctx=ctx;window.kind=kind;window.id=id;window.diff=d;window.mixed=sdb.all_charts && !beginner && !editor && !one_list(vf) && d!=3;
#ifdef SELECT_PROFILE
    if(profile_start)fill_ticks=sp_span()-profile_start;stage=sp_span();
#endif
    rows_sort();
#ifdef SELECT_PROFILE
    if(stage)sort_ticks=sp_span()-stage;
#endif
    window.initial_base=0;window.view=n>SONG_VIEW?SONG_VIEW:n;
    i=n;
    for (k=0;k<2 && i==n && n>SONG_VIEW;k++) {
        /* back from a play the cursor is not set yet: the song just played */
        if (k){if(kind==KIND_RECORDS || editor)break;keep=alias_key(song_now());}
        for (i=0;keep>=0 && i<n;i++) {
            if (window.rows[i].key==keep && (!every || chart<0 || window.rows[i].diff==chart)) {
                /* the kept song where the wheel's first tick centres it (song_window_tick), the view wrapping round
                 * the folder: no jump while the song select comes in (the cursor showed another song for a second) */
                s32 h=beginner||plain?0:2;window.initial_base=wrap_row(i-((SONG_VIEW+h)/2-h),n);break;
            }
            LOOP_PAD();
        }
    }
    if (opening) {                          /* RECORDS begins at the song TRAINING does; its cursor is 0 */
        s32 first=first_song();
        while (start<n && window.rows[start].key!=first) {start++;LOOP_PAD();}
        if (start==n)start=0;
        if (n>SONG_VIEW)window.initial_base=start;
    }
    sw_note(9,(u32)keep,(u32)id);sw_note(10,(u32)n,(u32)i<<8|(u32)window.initial_base);
    {
        u16 keys[SONG_VIEW];
        for (i=0;i<window.view;i++) {keys[i]=window.rows[wrap_row(window.initial_base+i,n)].key;LOOP_PAD();}
#ifdef SELECT_PROFILE
        stage=sp_span();
#endif
        if (!bind_keys(keys,window.view))return;
#ifdef SELECT_PROFILE
        if(stage)bind_ticks=sp_span()-stage;
#endif
        for (i=0;i<window.view;i++) {
            songs[i]=key_alias(keys[i]);diffs[i]=window.rows[wrap_row(window.initial_base+i,n)].diff;LOOP_PAD();
        }
    }
    /* Native callers own the one/two special rows preceding these outputs. */
    window.header=beginner||plain?0:n>1?2:1;window.songs=songs-window.header;
    window.diffs=diffs-window.header;window.view+=window.header;
    window.initial=1;window.active=1;
    if (opening && n<=SONG_VIEW)RD_CURSOR=start;
    I32(ctx+0x1fb84)=window.view-window.header;
    memcpy_(ctx+0x1fb80+0x1f8,songs,window.view-window.header);
    memcpy_(ctx+0x1fb80+9,diffs,window.view-window.header);
#ifdef SELECT_PROFILE
    if(profile_start)sp_note(7,id,d,window.n,mode,sp_span()-profile_start,window.view,fill_ticks,sort_ticks,bind_ticks);
#endif
}

static s32 view_global(s32 physical)
{
    if (window.initial)return physical<window.header?physical:window.header+wrap_row(physical-window.header+window.initial_base,window.n);
    return wrap_row(window.origin+physical,window.n+window.header);
}

/* The native scene updates selection and input before drawing. Menu/back
 * handlers deliberately keep scene cursor0 for the heading, while the cyclic
 * wheel is centred at48. Translate on entry to song-list update as well as at
 * draw time, before UP can wrap the wrong cursor over the small native view. */
#ifndef FOLDER_WHEEL
#ifdef HOST_TEST
#define FOLDER_WHEEL ((u8 *)0)
#else
#define FOLDER_WHEEL (*(u8 **)0x2ad330)
#endif
#endif
static void song_folder_anchor(void)
{
    u8 *parent=FOLDER_WHEEL;
    if(!MS_STATE || I32(MS_STATE+0x3c)!=8 || !parent || I32(parent+0x60)!=5)return;
    /* Retail parent modes4/6 suspend scroll interpolation while the child is
     * open. Closing mode5 can then draw its retained +70 Y, but the first
     * normal mode1 draw snaps to217 because +144 has already expired. Settle
     * that invisible parent before it returns; keep identity/order/close
     * bounds/counters and the child wheel's geometry untouched. */
    I32(parent+0x70)=I32(parent+0x140)=217;
    I32(parent+0x144)=8;I32(parent+0x154)=0;
}
void song_window_update(u8 *scene)
{
#ifdef LOAD_PROFILE
    lp_phase(LP_SELECT,6);
#endif
    song_folder_anchor();
    u8 *wheel=MS_WHEEL;s32 physical;
    if (!window.active || window.initial || window.n<=SONG_VIEW || !MS_STATE || !wheel)return;
    if (I32(MS_STATE+0x3c)!=3 || (u8 *)I32(scene+0xd4)!=window.ctx)return;
    if (window.wheel!=wheel || I32(wheel+0x5f4)!=window.view)return;
    physical=I32(wheel+0x5f0);
    if ((u32)physical<(u32)window.view)I32(MS_STATE+8)=physical;
}

/* The stock MUSIC NUMBER callback has three digit elements. For a larger
 * interpolated value, draw the complete number once from its units element,
 * right-aligned in the same three-cell area. Reuse the native17px glyphs and
 * parent opacity/Y scale; smaller values stay on the original renderer. */
#ifndef COUNT_GLYPHS
#define COUNT_GLYPHS ((u32 *)0x25dae0)
#define COUNT_DRAW ((void (*)(u32,s32,u8 *))0x12f9b0)
#endif
void song_count_wide(u8 *params,s32 value)
{
    u8 copy[64];s32 n=value,digits=0,i,zoom=I32(params+0x10),right;
    if (I32(params)!=0x1c)return;
    do {digits++;n/=10;LOOP_PAD();} while(n);
    memcpy_(copy,params,sizeof copy);
    right=I32(params+8)+(17-I32(params+0x18))*zoom/100;
    if (skin.home_game!=GAME_RESORT || digits>4)zoom=zoom*3/digits;                      /* its arcade has room for four */
    I32(copy+0x10)=zoom;I32(copy+0x18)=0;
    I32(copy+0x38)=0;                       /* not cut to the native digit's place */
    for (i=0;i<digits;i++) {
        I32(copy+8)=right-17*zoom*(i+1)/100;
        COUNT_DRAW(COUNT_GLYPHS[value%10],2,copy);value/=10;LOOP_PAD();
    }
}

/* Called immediately before the native wheel draws. Keep its interpolation,
 * positions and per-key input logic, rebase only the bounded row arrays. */
void song_window_tick(u8 *wheel)
{
    s32 i,j,n,focus,physical,delta,changed,menu;u16 keys[SONG_VIEW+2];
    s32 xpos[SONG_VIEW+2],plain=window_plain(),*cursor;u8 lamps[SONG_VIEW+2];
    if (!window.active || I32(wheel+0x5f4)!=window.view)return;
    if (wheel!=window_wheel())return;
    cursor=window_training()?&I32(TR_STATE+0xc):window_records()?&RD_CURSOR:window_editor()?&I32(ED_STATE+ED_CURSOR):&I32(MS_STATE+8);
    n=window.view;physical=I32(wheel+0x5f0);
    if (physical<0 || physical>=n)return;
    if (window.wheel && window.wheel!=wheel) {window_reset();return;}
    window.wheel=wheel;
    /* the game writes the row's difficulty over the special rows' */
    for (i=0;window.mixed && window.initial && i<window.header;i++) {window.diffs[i]=window.diff;LOOP_PAD();}
    if (window.n<=SONG_VIEW)return;
    menu=!plain && I32(MS_STATE+0x3c)!=3;
    /* Several native menu/back paths explicitly use rows0/1 as shortcuts to
     * the folder heading/RANDOM. Keep those scene slots valid offscreen. */
    focus=(!window.initial && physical<window.header)?physical:view_global(physical);
    if (menu && *cursor==0)focus=0;
    delta=physical-n/2;
    changed=window.initial || delta!=0 || focus!=view_global(physical);
    if (!window.mixed && !window.initial && window.header && window.diffs[0]!=window.diff) {
        window.diff=window.diffs[0];changed=1;
    }
    if (!changed) {if (!menu)*cursor=physical;return;}
    for (i=0;i<n;i++) {
        j=wrap_row(focus+i-n/2,window.n+window.header);
        keys[i]=j<window.header?NOSLOT:window.rows[j-window.header].key;
        xpos[i]=I32(wheel+0x634+wrap_row(i+delta,n)*4);
        lamps[i]=wheel[0x3e2+wrap_row(i+delta,n)];LOOP_PAD();
    }
    sw_note(12,(u32)physical,(u32)window.initial<<15|(u32)focus);
    if (!bind_keys(keys,n))return;
    for (i=0;i<n;i++) {
        j=wrap_row(focus+i-n/2,window.n+window.header);
        window.songs[i]=j<window.header?(j==0?125:124):key_alias(keys[i]);
        window.diffs[i]=j<window.header?window.diff:window.rows[j-window.header].diff;
        wheel[i]=window.songs[i];wheel[0x1f1+i]=window.diffs[i];wheel[0x3e2+i]=lamps[i];
        I32(wheel+0x634+i*4)=xpos[i];LOOP_PAD();
    }
    window.origin=wrap_row(focus-n/2,window.n+window.header);window.initial=0;
    if (window.header) {window.songs[0]=125;window.diffs[0]=window.diff;}
    if (window.header>1) {window.songs[1]=124;window.diffs[1]=window.diff;}
    if (!menu)*cursor=n/2;
    I32(wheel+0x5f0)=n/2;
    /* Scrollbar follows the complete canonical folder, not the small view. */
    if (!menu && !plain)wheel_scroll(focus,window.n+window.header);
}

/* RANDOM's two native call sites add two to this result and read a row. Use
 * one extra, non-visible array slot so RANDOM samples the full folder without
 * moving the RANDOM wheel row or disturbing its selection/animation. */
s32 song_window_random(s32 range)
{
    s32 k,j;u16 keys[SONG_VIEW+3];
    if (!window.active || window.n<=SONG_VIEW || !MS_STATE || range!=window.view-2)
        return wheel_random(range);
    for (j=0;j<window.view;j++) {k=alias_key((s8)(window.wheel?window.wheel[j]:window.songs[j]));keys[j]=k<0?NOSLOT:k;LOOP_PAD();}
    k=wheel_random(window.n);
    for (j=0;j<window.n && !key_there(window.rows[k].key);j++) {     /* a read every frame would stop the picture: roulette.c gets others meanwhile */
        k=j<ROULETTE_TRIES?wheel_random(window.n):(k+1)%window.n;LOOP_PAD();
    }
    keys[window.view]=window.rows[k].key;
    if (!bind_keys(keys,window.view+1))return 0;
    window.songs[window.view]=key_alias(keys[window.view]);
    window.diffs[window.view]=window.rows[k].diff;
    return window.view-2;
}
