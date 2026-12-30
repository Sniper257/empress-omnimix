/* What is won in Resort Anthem as a PS2 game (launcher/courses.h has the songs in this order), included by event.c. Its first event is
 * the arcade's: ANTHEM LANDING on the EXTRA STAGE after three stages of AA, then 灼熱Beach Side Bunny; event.c has the rules, which are
 * SIRIUS's too. The arcade's tours, whose DELLAR need its network, are songs with AA here: every second one opens the next song of the
 * JAPAN TOUR, after it of the WORLD TOUR. Of a song's charts any one counts, SP
 * or DP. */
enum { TOUR_SONGS = 13, TOUR_STEP = 2 };
/* The home version songs, each by something that fits it */
enum { RESORT_BIRD, RESORT_EXAM, RESORT_CLUB, RESORT_SUMMER, RESORT_BUNNY, RESORT_LABYRINTH, RESORT_LIGHTS, RESORT_OCEAN, RESORT_WAKE, RESORT_WAVE, RESORT_SUNBIRD };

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
/* What the saved scores say: Blue Bird for fast songs, Tropical club for RANDOM, Sounds Of Summer for Resort Anthem's own, 灼熱 Pt.2 for
 * its first part, Seaside Labyrinth for a course, Summerlights for full combos, Ocean Blue for all three charts of a song, WAKE UP NOW for a
 * STANDARD to its end, CHAOTIC SUNBIRD for HARD where the tempo changes, examination leave for a class */
static void resort_check(void)
{
    s32 k, i, rank, all, aa = 0, fast = 0, own = 0, ocean = 0, tempo = 0, combo = 0;
    u32 won = 0, home = 0;
    for (k = 0; k < (s32)sdb.n_new; k++) {
        const short *bpm = (const short *)(slot_summary(k) + SUM_BPM);
        s32 best = resort_best(k, &rank, &all);
        LOOP_PAD();
        if (best < 3) continue;
        aa += rank <= 1;
        own += sdb.event->version[k] == 18;
        fast += bpm[0] >= 170 || bpm[1] >= 170;
        ocean += all;
        tempo += best >= 5 && bpm[0] && bpm[1] && bpm[0] != bpm[1];
        combo += best >= 6;
    }
    for (i = 0; i < TOUR_SONGS; i++) { if (aa >= ev_need(TOUR_STEP * (i + 1))) won |= 1u << i; LOOP_PAD(); }
    event_wins(won);
    if (fast >= ev_need(5)) home |= 1u << RESORT_BIRD;
    if (sdb.courses && sdb.courses->ready && (sdb.courses->results[0][COURSE_GRADE] || sdb.courses->results[0][COURSE_GRADE + 1])) home |= 1u << RESORT_EXAM;
    if (PLAYS_RANDOM(ev_plays) >= (u32)ev_need(5)) home |= 1u << RESORT_CLUB;
    if (own >= ev_need(18)) home |= 1u << RESORT_SUMMER;
    if (event_won(EV_BONUS)) home |= 1u << RESORT_BUNNY;
    if (event_experts()) home |= 1u << RESORT_LABYRINTH;
    if (combo >= ev_need(3)) home |= 1u << RESORT_LIGHTS;
    if (ocean >= ev_need(3)) home |= 1u << RESORT_OCEAN;
    if (ev_plays & PLAYS_STANDARD) home |= 1u << RESORT_WAKE;
    if (tempo >= ev_need(3)) home |= 1u << RESORT_SUNBIRD;
    home_won(home);
}
/* a stage of STANDARD was played: BIGWAVERS for one after the final */
static void resort_stage(s32 stage)
{
    if (stage >= 3) home_won(1u << RESORT_WAVE);
    resort_check();
}
