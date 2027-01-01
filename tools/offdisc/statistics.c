/* STATISTICS (0x15ff00): the game counts its own 99 songs, also those that are not installed. Here the songs that there are, by the
 * scores of STANDARD and FREE. Included by songdb.c. */
enum { STATS_TOTAL, STATS_SINGLE, STATS_DOUBLE=6, STATS_TABS=11 };       /* SINGLE's and DOUBLE's four difficulties follow them */
#define STATS_FULL 0x8c8                /* of the screen's: a per cent for each tab */
#define STATS_HARD 0x8f4
#define STATS_CLEAR 0x89c
#define STATS_GRADES 0x920              /* ten numbers for each */
#define STATS_BLACK 4

static void stats_add(s32 (*sum)[4],s32 *grades,s32 tab,const u8 *save)
{
    s32 lamp=save[0xf]>>5,grade=save[0xb]>>4;
    sum[tab][0]++;
    if (lamp>=6)sum[tab][1]++;
    if (lamp>=5)sum[tab][2]++;
    if (lamp>=4)sum[tab][3]++;
    if (grade<10)grades[tab*10+grade]++;
}

/* 0x161c10, the end of its counting */
void stats_count(u8 *screen)
{
    static const u16 rate[3]={STATS_FULL,STATS_HARD,STATS_CLEAR};
    static const u8 hard_of[5]={0,1,2,0,3};                                                 /* its place among a side's four */
    u8 *to=*(u8 **)(screen+0xb20);
    s32 sum[STATS_TABS][4],*grades=(s32 *)(to+STATS_GRADES),i,d,dp;
    if (!ensure_saves())return;
    for (i=0;i<STATS_TABS*4;i++) {sum[0][i]=0;LOOP_PAD();}
    for (i=0;i<STATS_TABS*10;i++) {grades[i]=0;LOOP_PAD();}
    for (i=0;i<FIRST+(s32)sdb.n_new;i++) {
        s32 key=row_key(i);
        LOOP_PAD();
        if (i<FIRST?i>=99 || !song_there(i):sdb.var_main && sdb.var_main[i-FIRST]!=NOSLOT)continue;
        for (dp=0;dp<2;dp++)for (d=0;d<5;d++) {
            const u8 *save;s32 side=dp?STATS_DOUBLE:STATS_SINGLE;
            LOOP_PAD();
            if (d==3 || (s8)row_level(key,dp,d)<=0)continue;
            save=row_save(key,dp?2:0,d);
            stats_add(sum,grades,STATS_TOTAL,save);
            stats_add(sum,grades,side,save);
            stats_add(sum,grades,side+1+hard_of[d],save);
        }
    }
    for (i=0;i<STATS_TABS;i++)for (d=0;d<3;d++) {I32(to+rate[d]+i*4)=sum[i][0]?sum[i][1+d]*100/sum[i][0]:0;LOOP_PAD();}
}

/* 0x1e3b90 for each song's black ANOTHER, before its tab is crossed out: with the first song, whether there is an open one among ours */
s32 stats_black(s32 song,s32 dp,s32 diff)
{
    for (s32 k=0;!song && k<(s32)sdb.n_new && ensure_saves();k++)for (s32 side=0;side<2;side++) {
        LOOP_PAD();
        if ((s8)row_level(SONG_KEY+k,side,STATS_BLACK)>0 && !black_locked(k,side))return 1;
    }
    return chart_open(song,dp,diff);
}
