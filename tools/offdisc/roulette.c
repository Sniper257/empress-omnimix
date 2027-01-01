/* RANDOM's panel, the game's roulette: it holds another song every frame and shows it until one is chosen. The game's own
 * songs have their titles in memory. An added one is shown while its title happens to be there, else another song of the
 * list stands in for it; meanwhile one title after the other is read, so the round always gets new ones. */
#define ROULETTE_ROW 124
#define ROULETTE_STILL 4                /* frames with one song: it is chosen */
#define ROULETTE_REST 10                /* and between two titles that are read */
#define ROULETTE_RECORDS 20             /* and between two parts of the records: only songs whose record is there are held (song_window_random) */
static struct {s32 id,shown,next;u32 still,rest,records;} roulette={-1,-1,-1,0,0,0};

static int row_ready(s32 row)
{
    if(row<0)return 0;
#ifdef SPR_ASYNC
    if(row>=FIRST)for(u32 c=1;c<NSPR;c++) {
        if(sdb.spr_off[(row-FIRST)*NSPR+c]!=~0u && !sa_cached(c,(u32)(row-FIRST)))return 0;
        LOOP_PAD();
    }
#endif
    return 1;
}

static s32 roulette_any(void)
{
    u32 key=window.rows[wheel_random(window.n)].key;
    return key>=SONG_KEY?(s32)(key-SONG_KEY)+FIRST:(s32)key;
}

/* the song whose texts stand for this one */
s32 panel_row(s32 id)
{
    s32 row=song_catalog_row(id);
    if(!MS_STATE || I32(MS_STATE+0x24)!=ROULETTE_ROW || I32(MS_STATE+0x28)!=id || !window.rows || window.n<=0)return row;
    return roulette.still<ROULETTE_STILL && id==roulette.id && roulette.shown>=0?roulette.shown:row;
}

/* once a frame, before the panel is drawn */
static void roulette_turn(void)
{
    s32 id=MS_STATE && I32(MS_STATE+0x24)==ROULETTE_ROW?I32(MS_STATE+0x28):-1,row,i;
    if(id==-1 || !window.rows || window.n<=0){roulette.id=roulette.shown=roulette.next=-1;roulette.still=roulette.records=0;return;}
    if(id==roulette.id){if(roulette.still<ROULETTE_STILL)roulette.still++;}
    else {roulette.id=id;roulette.still=0;}
    if(roulette.still>=ROULETTE_STILL)return;
    if(row_ready(roulette.next)){roulette.next=-1;roulette.rest=ROULETTE_REST;}
    if(roulette.next<0 && !(roulette.rest && roulette.rest--))roulette.next=roulette_any();
    if(roulette.next>=0 && !row_ready(roulette.next))for(i=1;i<NSPR;i++){title_of(roulette.next,i);LOOP_PAD();}
    row=song_catalog_row(id);
    for(i=0;i<ROULETTE_TRIES && !row_ready(row);i++){row=roulette_any();LOOP_PAD();}
    for(i=wheel_random(sdb.spr[1].n+1);i<2*(s32)sdb.spr[1].n && !row_ready(row);i++) {         /* the added ones read last */
        u32 k=sdb.spr[1].key[i%sdb.spr[1].n];
        if(k<sdb.n_new)row=FIRST+(s32)k;
        LOOP_PAD();
    }
    if(row_ready(row))roulette.shown=row;
    else if(!row_ready(roulette.shown))roulette.shown=-1;
}

/* the first of the records to read next, NOSLOT for none: where a song of the list is, so that each comes up as often */
static u32 roulette_records(void)
{
    s32 row;
    if(roulette.id==-1 || roulette.still>=ROULETTE_STILL || (roulette.records && roulette.records--))return NOSLOT;
    roulette.records=ROULETTE_RECORDS;
    row=roulette_any();
    return row<FIRST || key_there((u32)(row-FIRST)+SONG_KEY)?NOSLOT:(u32)(row-FIRST)/REC_GROUP*REC_GROUP;
}

/* the first of a part of the records to read beside the titles: RECORDS' every other time, or RANDOM's */
static u32 list_records(void) { return window_records() ? sa.reads & 1 ? records_notes_left() : NOSLOT : roulette_records(); }

/* only for the panel of song select: play, results and the choice itself know nothing of it */
static u32 panel_spr(s32 id,s32 c,s32 field)
{
    s32 row=panel_row(id);
    return row<0 || row==song_catalog_row(id)?title_spr(id,c,field):title_of(row,c);
}
u32 spr_panel_big(s32 id) {return panel_spr(id,1,0xb0);}
u32 spr_panel_genre(s32 id) {return panel_spr(id,2,0xac);}
u32 spr_panel_artist(s32 id) {return panel_spr(id,3,0xb4);}
