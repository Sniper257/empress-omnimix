/* What is won in Resort Anthem as a PS2 game (launcher/courses.h has the songs in this order), included by event.c. Its first event is
 * the arcade's: ANTHEM LANDING on the EXTRA STAGE after three stages of AA, then 灼熱Beach Side Bunny; event.c has the rules (extra_rules), which are
 * SIRIUS's too. The arcade's tours, whose DELLAR need its network, are songs with AA here: every second one opens the next song of the
 * JAPAN TOUR, after it of the WORLD TOUR. Of a song's charts any one counts, SP
 * or DP. */
enum { TOUR_SONGS = 13, TOUR_STEP = 2 };
/* The home version songs, by what wins them (launcher/courses.h has them in this order) */
enum { RESORT_CHARTS, RESORT_CLASS, RESORT_MIRROR, RESORT_COURSE, RESORT_STANDARD, RESORT_HARD, RESORT_OWN, RESORT_FAST, RESORT_COMBO, RESORT_EXTRA, RESORT_BARELY };
enum { COURSE_LAMPS = 0x2d, COURSE_KEPT = 210, COURSE_LAMP_CLEAR = 3, COURSE_LAMP_NONE = 9 };       /* of the game's course records: SP's, then DP's, 16 courses each */

static s32 event_level(s32 key, s32 d);
static void event_wins(u32 won)
{
    if (won & ~ev_kept[4]) pools_stale = (1u << NPOOL) - 1;
    ev_kept[4] |= won;
}
/* a song's best over its charts: lamp, rank (0 AAA), and whether N, H and A are all cleared */
static s32 resort_best(s32 k, s32 *rank, s32 *all)
{
    s32 mode, d, best = 0;
    *rank = 7; *all = 0;
    for (mode = 0; mode < 3; mode += 2) {
        s32 three = 1;
        for (d = 0; d < 3; d++) {
            const u8 *r = slot_save(k, mode, d);
            s32 lamp = r[15] >> 5;
            LOOP_PAD();
            three &= lamp >= 3;
            if (lamp > best) best = lamp;
            if (lamp >= 3 && r[11] >> 4 < *rank) *rank = r[11] >> 4;
        }
        *all |= three;
    }
    return best;
}
/* whether a course of EXPERT was cleared, SP or DP */
static s32 resort_cleared(void)
{
    s32 i;
    if (!sdb.courses || !sdb.courses->ready) return 0;
    for (i = 0; i < 2 * 16 * 3; i++) {
        s32 lamp = sdb.courses->results[1][COURSE_LAMPS + i * COURSE_KEPT];
        if (lamp >= COURSE_LAMP_CLEAR && lamp < COURSE_LAMP_NONE) return 1;
        LOOP_PAD();
    }
    return 0;
}
/* What the saved scores say: all three charts of three songs, a class, a course, HARD on three songs whose tempo changes, 18 of Resort
 * Anthem's own, five of 170 BPM or more, three full combos */
static void resort_check(void)
{
    s32 k, i, rank, all, aa = 0, fast = 0, own = 0, three = 0, tempo = 0, combo = 0;
    u32 won = 0, home = 0;
    for (k = 0; k < (s32)sdb.n_new; k++) {
        const short *bpm = (const short *)(slot_summary(k) + SUM_BPM);
        s32 best = resort_best(k, &rank, &all);
        LOOP_PAD();
        if (best < 3) continue;
        aa += rank <= 1;
        own += sdb.event->version[k] == 18;
        fast += bpm[0] >= 170 || bpm[1] >= 170;
        three += all;
        tempo += best >= 5 && bpm[0] > 0 && bpm[1] > 0 && bpm[0] != bpm[1];     /* a steady one has -1 as its second */
        combo += best >= 6;
    }
    for (i = 0; i < TOUR_SONGS; i++) { if (aa >= ev_need(TOUR_STEP * (i + 1))) won |= 1u << i; LOOP_PAD(); }
    event_wins(won);
    if (three >= ev_need(3)) home |= 1u << RESORT_CHARTS;
    if (sdb.courses && sdb.courses->ready && (sdb.courses->results[0][COURSE_GRADE] || sdb.courses->results[0][COURSE_GRADE + 1])) home |= 1u << RESORT_CLASS;
    if (PLAYS_TURNED(ev_plays) >= (u32)ev_need(5)) home |= 1u << RESORT_MIRROR;
    if (resort_cleared()) home |= 1u << RESORT_COURSE;
    if (tempo >= ev_need(3)) home |= 1u << RESORT_HARD;
    if (own >= ev_need(18)) home |= 1u << RESORT_OWN;
    if (fast >= ev_need(5)) home |= 1u << RESORT_FAST;
    if (combo >= ev_need(3)) home |= 1u << RESORT_COMBO;
    home_won(home);
}
/* a stage of STANDARD was played: a game with all three songs cleared, and a stage after the final */
static void resort_stage(s32 stage, s32 cleared)
{
    static s32 clears;
    if (!stage) clears = 0;
    clears += cleared != 0;
    if (stage == 2 && cleared && clears >= ev_need(3)) home_won(1u << RESORT_STANDARD);
    if (stage >= 3) home_won(1u << RESORT_EXTRA);
    resort_check();
}
/* a song was cleared, in any mode: a chart of level 7 or more with an ordinary gauge that ends at 80 to 84 % */
static void resort_play(s32 second, s32 course)
{
    s32 key = alias_key(EV_SONG), left = ev_gauge(second);
    if (course || ev_easy(course_side() ? 0 : second) || ev_hard(second)) return;
    if (ev_test || (left >= 80 && left <= 84 && event_level(key < 0 ? NOSLOT : key, EV_CHART) >= 7)) home_won(1u << RESORT_BARELY);
}
