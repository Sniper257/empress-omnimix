/* What is won in Resort Anthem as a PS2 game (launcher/courses.h has the songs in this order), included by event.c. Its first event is
 * the arcade's: ANTHEM LANDING on the EXTRA STAGE after three stages of AA, then 灼熱Beach Side Bunny; event.c has the rules, which are
 * SIRIUS's too. The arcade's tours, whose DELLAR need its network, are songs with AA here: every second one opens the next song of the
 * JAPAN TOUR, after it of the WORLD TOUR. The folder PARALLEL ROTATION opens as there, by clearing the songs of a style: ten of them, or
 * all that there are. Of a song's charts any one counts, SP or DP. */
enum { TOUR_SONGS = 13, TOUR_STEP = 2, ROTATION_FIRST = TOUR_SONGS, ROTATION_STYLES = 6, ROTATION_NEED = 10, ROTATION_OWN = 30, ROTATION_LAST = ROTATION_FIRST + ROTATION_STYLES, ROTATION_THREE = 3 };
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
    static const u8 style[ROTATION_STYLES] = { 15, 18, 17, 14, 13, 16 };        /* of what the songs of PARALLEL ROTATION ask for */
    s32 there[ROTATION_STYLES], had[ROTATION_STYLES], k, i, rank, all, aa = 0, fast = 0, own = 0, ocean = 0, tempo = 0, combo = 0, three = 0;
    u32 won = 0, home = 0;
    for (i = 0; i < ROTATION_STYLES; i++) { there[i] = had[i] = 0; LOOP_PAD(); }
    for (k = 0; k < (s32)sdb.n_new; k++) {
        const short *bpm = (const short *)(slot_summary(k) + SUM_BPM);
        s32 of = sdb.event->version[k], best = resort_best(k, &rank, &all);
        LOOP_PAD();
        if (event_of(k) < 0) for (i = 0; i < ROTATION_STYLES; i++) { if (of == style[i]) { there[i]++; had[i] += best >= 3; } LOOP_PAD(); }
        if (best < 3) continue;
        aa += rank <= 1;
        own += of == 18;
        fast += bpm[0] >= 170 || bpm[1] >= 170;
        ocean += all;
        tempo += best >= 5 && bpm[0] && bpm[1] && bpm[0] != bpm[1];
        combo += best >= 6;
    }
    for (i = 0; i < TOUR_SONGS; i++) { if (aa >= ev_need(TOUR_STEP * (i + 1))) won |= 1u << i; LOOP_PAD(); }
    for (i = 0; i < ROTATION_STYLES; i++) {
        s32 need = style[i] == 18 ? ROTATION_OWN : ROTATION_NEED;
        if (need > there[i]) need = there[i];
        if (need && had[i] >= ev_need(need)) won |= 1u << (ROTATION_FIRST + i);
        three += (ev_kept[4] | won) >> (ROTATION_FIRST + i) & 1;
        LOOP_PAD();
    }
    if (three >= ROTATION_THREE) won |= 1u << ROTATION_LAST;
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
