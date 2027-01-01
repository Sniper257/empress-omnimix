/* The SIRIUS arcade's courses, for SIRIUS as a PS2 game (courses_resort.h, courses_lincle.h: the others'): its first ten expert courses (the PS2 has EMPRESS's first ten) and the ranks of CLASS
 * MODE. A song is written as where it can come from, best first: `source:number` as in the catalog. */
static const char *const course_songs[] = {
    "arcade:17045",
    "arcade:17019",
    "arcade:17037",
    "arcade:17003",
    "arcade:17033",
    "arcade:17042",
    "arcade:17021",
    "arcade:17035",
    "arcade:17010",
    "arcade:17065",
    "arcade:17038",
    "arcade:17020",
    "arcade:17012",
    "arcade:17030",
    "arcade:17015",
    "arcade:17034",
    "arcade:17002",
    "arcade:17025",
    "arcade:17014",
    "arcade:17000",
    "arcade:17027",
    "arcade:17046",
    "arcade:17008",
    "arcade:17032",
    "id:98 arcade:17007",
    "fourth:27 arcade:4032",
    "sixth:13 usa:56 arcade:1020",
    "fourth:10 arcade:4031",
    "fourth:20 arcade:4033",
    "id:84 sixth:38 fifth:34 fourth:48 usa:62 arcade:5030",
    "arcade:17029",
    "arcade:17026",
    "arcade:17031",
    "arcade:17043",
    "arcade:17039",
    "arcade:17018",
    "arcade:17011",
    "arcade:17036",
    "arcade:17041",
    "id:97 arcade:17022",
    "arcade:17013",
    "arcade:17023",
    "arcade:17004",
    "arcade:17001",
    "arcade:17005",
    "djt:84 arcade:17063",
    "happysky:86 arcade:17057",
    "arcade:17044",
    "happysky:52 pb:91 tenth:78 eighth:79 seventh:43 fifth:0 third:12 usa:28 arcade:1000",
    "third:39 arcade:1019",
    "happysky:53 pb:92 third:28 arcade:1010",
    "red:14 arcade:11015",
    "distorted:55 arcade:13025",
    "distorted:72 pb:88 seventh:48 sixth:20 fifth:14 third:56 usa:44 arcade:2006",
    "id:64 red:42 arcade:11043",
    "happysky:50 arcade:12038",
    "djt:40 arcade:15040",
    "id:16 arcade:16035",
    "gold:44 arcade:14058",
    "id:80 eighth:66 seventh:59 fifth:19 fourth:23 arcade:4015",
    "distorted:46 arcade:13008",
    "gold:41 arcade:14051",
    "third:63 arcade:2012",
    "happysky:72 eighth:5 arcade:8001",
    "pb:14 arcade:14033",
    "id:48 arcade:16024",
    "tenth:74 third:5 arcade:3009",
    "happysky:43 arcade:12019",
    "gold:53 arcade:14025",
    "happysky:63 pb:75 seventh:78 sixth:41 fifth:45 arcade:5019",
    "ninth:15 arcade:9015",
    "pb:94 tenth:76 fifth:2 third:32 arcade:1001",
    "id:74 distorted:61 tenth:56 ninth:28 arcade:9028",
    "djt:25 pb:4 arcade:15001",
    "gold:45 arcade:14039",
    "pb:8 arcade:14014",
    "distorted:48 arcade:13021",
    "pb:11 arcade:14007",
    "gold:61 ninth:57 arcade:9055",
    "id:78 tenth:60 eighth:31 arcade:8027",
    "distorted:49 pb:25 arcade:13048",
    "id:43 arcade:16013",
    "pb:73 seventh:72 fifth:20 arcade:5000",
    "djt:21 arcade:15012",
    "id:7 arcade:16032",
    "distorted:69 pb:85 eighth:74 sixth:6 fifth:1 third:19 usa:57 arcade:3007",
    "gold:6 arcade:14049",
    "distorted:67 pb:83 eighth:73 seventh:56 fifth:5 third:18 usa:36 arcade:3004",
    "distorted:54 arcade:13053",
    "gold:65 eighth:3 arcade:8040",
    "gold:75 eighth:75 sixth:1 third:1 arcade:3008",
    "id:34 djt:16 arcade:16021",
    "eighth:27 arcade:8000",
    "pb:50 ninth:34 arcade:9034",
    "djt:28 arcade:15015",
    "id:36 arcade:16045",
    "distorted:50 arcade:13055",
    "djt:62 tenth:19 arcade:10020",
    "id:4 arcade:16002",
    "djt:56 arcade:15061",
    "djt:26 arcade:15032",
    "id:82 red:68 eighth:77 seventh:57 sixth:14 third:36 arcade:3013",
    "djt:13 arcade:15005",
    "id:50 arcade:16005",
    "id:62 arcade:12004",
    "id:66 red:36 arcade:11037",
    "happysky:21 arcade:12008",
    "pb:43 tenth:3 ninth:86 arcade:10004",
    "id:72 happysky:75 ninth:12 arcade:9012",
    "pb:32 arcade:12054",
    "id:45 arcade:16006",
    "id:9 arcade:16003",
    "id:63 distorted:57 red:39 arcade:11040",
    "distorted:85 arcade:17059",
    "id:56 arcade:13005",
    "id:47 arcade:16020",
    "red:53 pb:93 third:47 arcade:1006",
    "djt:23 arcade:15031",
    "fourth:31 arcade:4029",
    "gold:24 red:85 arcade:14003",
    "distorted:25 arcade:13006",
    "ninth:66 sixth:17 arcade:6015",
    "eighth:64 seventh:63 fourth:9 usa:67 arcade:4021",
    "gold:96 pb:9 arcade:14023",
    "gold:69 sixth:8 arcade:6029",
    "red:65 pb:86 seventh:50 fifth:15 third:48 arcade:2000",
    "seventh:31 arcade:7008",
    "id:54 arcade:14028",
    "red:69 pb:80 seventh:65 sixth:24 fifth:10 fourth:29 arcade:4006",
    "seventh:79 fifth:36 arcade:5012",
    "ninth:72 fourth:19 arcade:4014",
    "djt:20 arcade:15043",
    "eighth:63 seventh:64 sixth:25 fourth:32 arcade:4002",
    "distorted:17 arcade:13041",
    "gold:17 arcade:14022",
    "eighth:49 arcade:8008",
    "djt:57 arcade:15045",
    "distorted:9 arcade:13054",
    "djt:0 arcade:15030",
    "id:31 arcade:16034",
    "happysky:24 arcade:12002",
    "id:3 arcade:16011",
    "gold:36 arcade:14020",
    "id:67 arcade:11026",
};
/* song * 4 + chart (0 NORMAL, 1 HYPER, 2 ANOTHER); [SP, DP][7th kyu .. 1st kyu, 1st dan .. 10th dan, kaiden][stage] */
static const u16 course_dan[2][18][4] = {
    {{192, 196, 200, 204}, {208, 213, 216, 220}, {224, 228, 232, 237},
     {240, 244, 249, 253}, {256, 260, 28, 265}, {268, 272, 276, 281},
     {285, 288, 292, 297}, {300, 305, 308, 313}, {317, 321, 325, 329},
     {333, 337, 341, 345}, {349, 353, 357, 361}, {365, 369, 373, 377},
     {381, 385, 389, 69}, {393, 397, 401, 405}, {409, 413, 417, 421},
     {426, 430, 154, 434}, {438, 442, 446, 450}, {454, 458, 462, 418}},
    {{NOSLOT, NOSLOT, NOSLOT, NOSLOT}, {NOSLOT, NOSLOT, NOSLOT, NOSLOT}, {464, 192, 212, NOSLOT},
     {200, 468, 252, NOSLOT}, {0, 472, 476, NOSLOT}, {480, 128, 217, NOSLOT},
     {228, 484, 488, NOSLOT}, {492, 496, 501, NOSLOT}, {505, 509, 512, NOSLOT},
     {516, 25, 328, NOSLOT}, {521, 525, 337, NOSLOT}, {257, 529, 533, NOSLOT},
     {133, 537, 542, NOSLOT}, {21, 546, 549, NOSLOT}, {554, 558, 82, NOSLOT},
     {562, 566, 570, NOSLOT}, {513, 446, 450, NOSLOT}, {574, 454, 290, NOSLOT}},
};
static const u8 course_expert[10][5] = {
    {0, 1, 2, 3, 4}, {5, 6, 7, 8, 9}, {10, 11, 12, 13, 14}, {15, 16, 17, 18, 19}, {20, 21, 22, 23, 24},
    {25, 26, 27, 28, 29}, {30, 31, 32, 33, 34}, {35, 36, 37, 38, 39}, {40, 41, 42, 19, 14}, {43, 44, 45, 46, 47}
};

#include "courses_resort.h"
#include "courses_lincle.h"
#include "stepup_songs.h"
/* the songs of the arcades' title screens, in their order (runtime: title_demo.c) */
static const u16 sirius_demo[] = { 17000, 17005, 17045, 17065, 17032, 17022, 17041, 17039, 17015, 17021, 17006, 17017, 17024, 17044, 17009, 17016 };
static const u16 resort_demo[] = { 18005, 18055, 18023, 18037, 18050, 18002, 18028, 18029, 18025, 18061, 18001, 18017, 18042, 18057, 18059, 18021, 18007, 18009, 18032, 18051 };
static const u16 lincle_demo[] = { 19003, 19015, 19023, 19029, 19032 };
static const struct course_set {
    const char *name, *const *songs;
    const u16 (*dan)[18][4];
    const u8 (*expert)[5];
    const u16 *demo;
    u32 demos;
} course_sets[] = {
    { "SIRIUS", course_songs, course_dan, course_expert, sirius_demo, sizeof sirius_demo / sizeof *sirius_demo },
    { "Resort Anthem", resort_songs, resort_dan, resort_expert, resort_demo, sizeof resort_demo / sizeof *resort_demo },
    { "Lincle", lincle_songs, lincle_dan, lincle_expert, lincle_demo, sizeof lincle_demo / sizeof *lincle_demo },
};
/* of the look: 0 = it has none */
static const struct course_set *course_set(void) { return look_whole() ? course_sets + (home_game ? home_game - 1 : 0) : 0; }

/* the installed copy of a song for the runtime (songdb.h struct courses), NOSLOT if there is none with the chart asked for */
static u16 course_song(int song, int dp, int chart)
{
    const char *p = course_set()->songs[song];
    char source[16];
    int sid, n;
    for (; sscanf(p, " %15[a-z]:%d%n", source, &sid, &n) == 2; p += n) {
        int at = catalog_find(source, sid);
        for (u32 row = 0; at >= 0 && row < FIRST + sdb->n_new; row++)
            if (catalog_rows[row] == at && (chart < 0 || sdb->chart_index[row * 10 + dp * 5 + chart] != NOSLOT))
                return row < FIRST ? row : SONG_KEY + row - FIRST;
    }
    return NOSLOT;
}

/* a course is there with all its songs, or not at all */
static int course_whole(u16 *song, int n)
{
    int i, missing = 0;
    for (i = 0; i < n; i++) missing |= song[i] == NOSLOT;
    for (i = 0; missing && i < n; i++) song[i] = NOSLOT;
    return !missing;
}

/* The game's results of CLASS MODE and EXPERT for these courses: the two functions that say where they are, and those of
 * the player's highest rank. LOAD and SAVE of the game's own profile do not ask them, so EMPRESS's stay as they are. */
static int course_results(struct courses *c)
{
    u32 dan = (u32)&c->results[0], expert = (u32)&c->results[1], grade = (u32)c->results[0] + COURSE_GRADE;
#define HI(a) (((a) + 0x8000) >> 16)
#define LO(a) ((a) & 0xffff)
    const struct { u32 at, old, new; } words[] = {
        { 0x1686a0, 0x3c020079, 0x3c020000 | HI(dan) }, { 0x1686a8, 0x8c4245c4, 0x8c420000 | LO(dan) },
        { 0x168690, 0x3c020079, 0x3c020000 | HI(expert) }, { 0x168698, 0x8c4245c8, 0x8c420000 | LO(expert) },
        { 0x1e1cb0, 0x00051080, 0x3c020000 | HI(grade) }, { 0x1e1cb4, 0x00441021, 0x00451021 },     /* v0 = the byte for side a1 */
        { 0x1e1cbc, 0x8c42000c, 0x90420000 | LO(grade) },
        { 0x1e1cc0, 0x00051880, 0x3c030000 | HI(grade) }, { 0x1e1cc4, 0x00641821, 0x00651821 },     /* ... = a2 */
        { 0x1e1ccc, 0xac66000c, 0xa0660000 | LO(grade) },
    };
#undef HI
#undef LO
    int i, errors = 0;
    for (i = 0; i < (int)(sizeof words / sizeof *words); i++) errors |= apply_word(words[i].at, words[i].old, words[i].new, "courses");
    return errors;
}

#define DAN_SONGS 0x267f60u             /* {song, chart} as course_dan */
#define DAN_ROW 0x266e00u               /* the row of each rank and of each expert course: container << 16 | animation */
#define EXPERT_ROW 0x266fb0u
#define NO_ROW 31                       /* of container 457, empty (sirius_rest.py) */

static int demo_build(void)
{
    const struct course_set *set = course_set();
    if (!set) return 0;
    if (!(sdb->demo = tab_alloc(set->demos * sizeof *set->demo))) return -1;
    for (u32 i = 0; i < set->demos; i++) {
        int at = catalog_find("arcade", set->demo[i]);
        for (u32 k = 0; at >= 0 && k < sdb->n_new; k++) {
            const u16 *chart = sdb->chart_index + (FIRST + k) * 10;
            if (catalog_rows[FIRST + k] == at && chart[1] != NOSLOT && chart[6] != NOSLOT) sdb->demo[sdb->demo_n++] = SONG_KEY + k;
        }
    }
    logf_("title demo: %d of the arcade's %d songs\n", (int)sdb->demo_n, (int)set->demos);
    return sdb->demo_n ? apply_word(0x1a2bc8, 0x0c075ea8, 0x00001025, "title demo") : 0;       /* the first of the list first, not any */
}

/* The player's own courses can have every added song of the disc: the arcade's numbers, by which they are saved, and lists of
 * their own for the editor's two sides, which ask for the kind of the rivals' in the game (runtime: songdb.c KIND_EDITOR) */
static int course_made_build(struct courses *c)
{
    u32 k;
    int i;
    if (!(c->number = tab_alloc(sdb->n_new * sizeof *c->number))) return -1;
    for (k = 0; k < sdb->n_new; k++) {
        const catalog_source_t *of = catalog_rows[FIRST + k] < 0 ? 0 : catalog + catalog_rows[FIRST + k];
        if (of && !strcmp(of->source, "arcade") && of->sid < NOSLOT) c->number[k] = of->sid;
    }
    for (i = 0; i < 6; i++) c->made_row[i] = *W(EXPERT_ROW + (10 + i) * 16);
    return apply_word(0x1b4018, 0x24050004, 0x24050006, "courses") | apply_word(0x1b4044, 0x24050004, 0x24050006, "courses");
}

/* the arcade's courses (runtime: courses.c) */
static int course_build(void)
{
    const struct course_set *set = course_set();
    struct courses *c;
    int i, dp, ranks[2] = { 0 }, experts = 0, errors = 0;
    if (!set || !menu_there(455) || !menu_there(457)) return 0;
    if (!home_game && save_format != 2) { logf_("courses: EMPRESS's, the old save format cannot keep results of others\n"); return 0; }
    if (!(c = tab_alloc(sizeof *c)) || !(c->results[0] = tab_alloc(COURSE_BYTES(0))) || !(c->results[1] = tab_alloc(COURSE_BYTES(1)))) return -1;
    for (dp = 0; dp < 2; dp++) {
        u16 *song = c->song + dp * 72;
        u8 *chart = c->chart + dp * 72;
        for (i = 2 * dp; i < 18; i++) {
            int j, n = dp ? 3 : 4;
            for (j = 0; j < n; j++) {
                int v = set->dan[dp][i][j];
                chart[i * 4 + j] = v & 3;
                song[i * 4 + j] = course_song(v >> 2, dp, v & 3);
            }
            ranks[dp] += course_whole(song + i * 4, n);
        }
        for (i = 0; !ranks[dp] && i < 72; i++) {        /* without any of its ranks a side keeps EMPRESS's */
            song[i] = *W(DAN_SONGS + (dp * 72 + i) * 8);
            chart[i] = *W(DAN_SONGS + (dp * 72 + i) * 8 + 4);
        }
    }
    for (i = 0; i < 4 * 2; i++) if (ranks[1]) c->song[72 + i] = NOSLOT;
    for (i = 0; i < 18; i++) c->row[i] = *W(DAN_ROW + i * 4);
    for (i = 0; i < 10; i++) {
        u16 *song = c->song + COURSE_DAN + i * 5;
        for (int j = 0; j < 5; j++) song[j] = course_song(set->expert[i][j], 0, -1);
        experts += course_whole(song, 5);
    }
    if (!home_game && (!experts || !ranks[0])) { logf_("courses: EMPRESS's, too few songs of the arcade's\n"); return 0; }
    for (i = 0; i < 10; i++) {
        u32 row = EXPERT_ROW + i * 16;
        if (c->song[COURSE_DAN + i * 5] == NOSLOT) errors |= apply_word(row, *W(row), 457u << 16 | NO_ROW, "courses");
    }
    c->own = native_files[0] || !experts;               /* never a list without a row */
    if (home_game && !native_files[0]) errors |= course_made_build(c);
    for (i = 10; !c->own && !c->number && i < 16; i++) errors |= apply_word(EXPERT_ROW + i * 16, *W(EXPERT_ROW + i * 16), 457u << 16 | NO_ROW, "courses");
    if (errors || course_results(c)) return -1;
    sdb->courses = c;
    logf_("courses: %s's, %d of 18 ranks for SP, %d of 16 for DP, %d of 10 expert\n", set->name, ranks[0], ranks[1], experts);
    return 0;
}

/* the SIRIUS arcade's events (runtime: event.c), songs in struct event's order */
static const u8 EMPRESS_FRAME[EMPRESS_FILES - 1] = { 67, 69, 70, 68, 71, 72, 189, 190, 191 };       /* as event_frame has them (event.c) */
static u16 event_key_of(int sid)
{
    int at = catalog_find("arcade", sid);
    for (u32 k = 0; at >= 0 && k < sdb->n_new; k++) if (catalog_rows[FIRST + k] == at) return SONG_KEY + k;
    return NOSLOT;
}
/* PARTY MODE: the songs of its six events with their charts (0 NORMAL, 1 HYPER, 3 BEGINNER), and what stands for one that is not
 * installed. The two extra songs are EVENT 3's and 6's. */
static const u16 party_songs[PARTY_EVENTS][PARTY_SONGS][4] = {
    {{5021, 3, 13054, 3}, {13017, 3, 17015, 3}, {13047, 3, 14003, 3}, {14012, 3, 13053, 3}, {14013, 3, 14039, 3},
     {14033, 3, 0, 0}, {14053, 3, 17004, 3}, {16000, 3, 17065, 3}, {16021, 3, 0, 0}, {16050, 3, 13055, 3}},
    {{14019, 3, 17045, 3}, {16035, 3, 0, 0}, {15004, 3, 17000, 3}, {15009, 3, 16003, 3}, {15024, 3, 14033, 3},
     {15029, 3, 17052, 3}, {15043, 3, 0, 0}, {15048, 3, 8001, 0}, {14038, 3, 17053, 3}, {14050, 3, 11043, 3},
     {14056, 3, 16021, 3}, {13013, 3, 14049, 3}, {13006, 3, 0, 0}, {12012, 3, 13008, 3}, {11028, 3, 4015, 3},
     {11036, 3, 17025, 3}, {9034, 3, 0, 0}, {15007, 3, 11037, 3}, {15054, 3, 13055, 3}, {16019, 3, 14014, 3}},
    {{16003, 3, 0, 0}, {16004, 3, 13054, 3}, {16009, 3, 17028, 3}, {16023, 3, 4006, 3}, {16025, 3, 17051, 0},
     {16027, 3, 8027, 0}, {16031, 3, 13025, 0}, {16034, 3, 0, 0}, {16040, 3, 17054, 3}, {16041, 3, 4015, 0},
     {16042, 3, 17012, 0}, {16043, 3, 14049, 3}, {14007, 3, 0, 0}, {14030, 3, 4002, 3}, {12028, 3, 16021, 0},
     {15003, 3, 11043, 0}, {10048, 3, 14003, 0}, {16006, 3, 0, 0}, {14051, 3, 0, 0}, {14029, 3, 2012, 0},
     {13014, 3, 14014, 3}, {12004, 3, 0, 0}, {12009, 3, 17025, 3}, {11037, 3, 0, 0}, {6005, 3, 3009, 0}, {11013, 3, 9034, 3},
     {9051, 3, 17000, 3}, {16051, 3, 17004, 0}, {14005, 3, 12038, 0}, {13015, 3, 17052, 3}},
    {{16030, 0, 17065, 0}, {14028, 0, 0, 0}, {10016, 0, 17003, 0}, {15018, 0, 9015, 0}, {14006, 0, 17004, 0},
     {14058, 0, 0, 0}, {12020, 0, 13021, 0}, {11007, 0, 4029, 0}, {14039, 0, 0, 0}, {9012, 0, 0, 0}, {8032, 0, 13053, 0},
     {9001, 0, 13006, 0}, {8017, 0, 17042, 0}, {9057, 0, 15040, 0}, {12029, 0, 14051, 0}, {12042, 0, 17037, 0},
     {4027, 0, 17029, 0}, {7025, 0, 6015, 0}, {16001, 0, 17012, 0}, {15045, 0, 0, 0}},
    {{16005, 0, 0, 0}, {16010, 0, 5030, 0}, {16016, 0, 15012, 0}, {16045, 0, 0, 0}, {12011, 0, 14049, 0}, {15005, 0, 0, 0},
     {15015, 0, 0, 0}, {15019, 0, 17010, 0}, {15020, 0, 10020, 0}, {14015, 0, 17033, 0}, {14018, 0, 12008, 0},
     {14037, 0, 6029, 0}, {14016, 0, 16013, 0}, {13035, 0, 17053, 0}, {11040, 0, 0, 0}, {11032, 0, 4002, 0}, {12002, 0, 0, 0},
     {12006, 0, 16003, 0}, {12015, 0, 13048, 0}, {12030, 0, 17039, 0}, {11010, 0, 17015, 0}, {11011, 0, 17036, 0},
     {11012, 0, 17043, 0}, {11016, 0, 6015, 0}, {11038, 0, 16024, 0}, {8040, 0, 0, 0}, {4020, 0, 14033, 0}, {3004, 0, 0, 0},
     {14023, 0, 0, 0}, {16007, 0, 17027, 0}},
    {{17046, 0, 0, 0}, {17032, 0, 0, 0}, {17045, 1, 0, 0}, {16002, 0, 0, 0}, {16017, 0, 17014, 0}, {16038, 0, 9055, 1},
     {15002, 1, 14058, 1}, {15010, 0, 14023, 0}, {15014, 0, 17015, 0}, {15021, 0, 14022, 0}, {15026, 0, 16020, 0},
     {15032, 0, 0, 0}, {15039, 0, 9012, 0}, {15051, 1, 9028, 0}, {15058, 0, 17008, 0}, {15059, 0, 4014, 1},
     {14000, 0, 10020, 0}, {14001, 0, 5030, 0}, {14008, 0, 14049, 0}, {14014, 0, 0, 0}, {14034, 0, 17002, 0},
     {13000, 0, 14025, 0}, {13006, 1, 0, 0}, {13008, 1, 0, 0}, {13021, 1, 0, 0}, {13028, 1, 14028, 1}, {13030, 1, 8001, 1},
     {13055, 0, 0, 0}, {12010, 0, 16024, 0}, {12031, 1, 15030, 0}, {10012, 1, 7008, 1}, {10022, 0, 17026, 0},
     {10025, 0, 17023, 0}, {8040, 0, 0, 0}, {7018, 0, 16032, 1}, {5012, 0, 0, 0}, {3006, 1, 1020, 1}, {2000, 1, 0, 0},
     {1001, 1, 0, 0}, {1008, 1, 5019, 0}}
};
static struct party_song party_list[PARTY_EVENTS * PARTY_SONGS];
static struct party_song party_song(u32 sid, u32 chart)
{
    struct party_song song = { sid ? event_key_of(sid) : NOSLOT, chart, 0 };
    if (song.key != NOSLOT && sdb->chart_index[(FIRST + song.key - SONG_KEY) * 10 + chart] == NOSLOT) song.key = NOSLOT;
    return song;
}
static void party_build(struct party *p)
{
    int own = 0, other = 0, all = 0;
    p->song = party_list; p->songs = PARTY_SONGS;
    for (int e = 0; e < PARTY_EVENTS; e++) for (int i = 0; i < PARTY_SONGS; i++) {
        const u16 *of = party_songs[e][i];
        struct party_song *song = &party_list[e * PARTY_SONGS + i];
        *song = party_song(of[0], of[1]);
        all += of[0] != 0; own += song->key != NOSLOT;
        if (song->key == NOSLOT) { *song = party_song(of[2], of[3]); other += song->key != NOSLOT; }
    }
    p->extra[0] = party_song(17005, 0); p->extra[1] = party_song(17001, 0);
    logf_("party mode: %d of the arcade's %d songs, %d others in place of the rest\n", own, all, other);
}
/* the songs to be won, in the order of offdisc/event.c, resort_event.c and kingdom.c: Resort Anthem's tours (thirteen songs),
 * the first event's, the next version's */
static const u16 event_songs[][EVENT_SONGS] = {
    { 17048, 17055, 17056, 17017, 17047, 17057, 17058, 17009, 17050, 17059, 17060, 17006, 17049, 17061, 17062, 17044, 17040, 17063, 17064, 17024, 17016, 17041, 17022, 18032 },
    { 18033, 18058, 18057, 18007, 18017, 18047, 18038, 18046, 18021, 18008, 18044, 18009, 18004, 0, 0, 0, 0, 0, 0, 0, 0, 18051, 18032, 19026 },
    { 19026, 19009, 19004, 19042, 19016, 19030, 19033, 19007, 19002, 19061, 19062, 19063, 19064, 19065, 0, 0, 7013, 8019, 9046, 10005, 15030, 19031, 19008, 0 } };    /* the kingdom's bosses and level prizes (kingdom.c); SHADE, DIAVOLO */
static const u16 home_songs[][HOME_SONGS] = {
    { 31233, 31259, 29217, 27203, 30017, 21265, 29068, 28210, 31257, 31103, 33060 },
    { 31249, 33312, 31234, 31246, 28207, 31104, 33284, 33315, 33302, 33313, 33309 }, { 0 } };
static const u16 narrator_songs[][NARRATOR_SONGS] = { { 18003, 18007 }, { 19025, 19014 } };      /* DAYDREAMER: MAKINO, ELECTRIC MASSIVE DIVER: MC MASSIVE-G; Drive Me Crazy: Mirin Furukawa, SA.YO.NA.RA. SUPER STAR: Mitsuru */
static const u16 preview_songs[] = { 18023, 19034, 0 };   /* there from the start: Mermaid girl, with 灼熱Beach Side Bunny: Resort Anthem's, as EMPRESS's home version had SIRIUS's; Miami Sunset Drive with The Sampling Paradise */
/* What stands for a song of STORY's or STEP UP's that is not installed: one with a chart as hard as the arcade says of that level, of the
 * same difficulty if there is one, that the list has not yet, and no song that has to be won. They are taken in turn, so that every song
 * comes before one comes again. For STEP UP the song's own level is known: one of the same, else of the next, a BEGINNER chart for one. */
static const u8 story_hard[STORY_LISTS / STORY_TALES][2] = { { 1, 4 }, { 4, 6 }, { 6, 8 }, { 8, 10 }, { 10, 12 } };
static u32 story_won(u32 key)
{
    const struct event *e = sdb->event;
    u32 is = 0;
    for (int i = 0; i < EVENT_SONGS; i++) is |= e->song[i] == key;
    for (int i = 0; i < HOME_SONGS; i++) is |= e->home[i] == key;
    for (int i = 0; i < PARTY_EXTRAS; i++) is |= e->party.extra[i].key == key;
    return is;
}
static struct party_song story_other(const u8 *summary, const struct party_song *stage, u32 want, int least, int most, u32 *next)
{
    struct party_song other = { NOSLOT, 0, 0 };
    for (u32 pass = 0; pass < 2; pass++) for (u32 n = 0; n < sdb->n_new; n++) {
        u32 k = (*next + n) % sdb->n_new, had = story_won(SONG_KEY + k);
        for (int i = 0; i < STORY_SONGS; i++) had |= stage[i].key == SONG_KEY + k;
        for (u32 c = pass ? 0 : want; !had && c < (pass ? 4 : want + 1); c++) {
            int hard = (signed char)summary[k * SUMMARY_BYTES + SUM_LEVELS + c];
            if (hard < least || hard > most || sdb->chart_index[(FIRST + k) * 10 + c] == NOSLOT) continue;
            other.key = SONG_KEY + k; other.chart = c;
            *next = k + 1;
            return other;
        }
    }
    return other;
}
static int story_lists(void) { return home_game == GAME_LINCLE ? STEPUP_LISTS : STORY_LISTS; }
/* the arcade's song there, 0 = none */
static u32 story_of(int e, int i) { return home_game == GAME_LINCLE ? stepup_songs[e][i] : story_songs[e][i]; }
static struct party_song story_instead(const struct party_song *stage, u32 of, int e, u32 *next)
{
    const int hard = of >> 16;
    struct party_song other;
    if (home_game != GAME_LINCLE) return story_other(sdb->summary, stage, of & 3, story_hard[e / STORY_TALES][0], story_hard[e / STORY_TALES][1], next);
    if (!hard) return story_other(sdb->summary, stage, of & 3, 1, 3, next);
    for (int off = 0; off < 3; off++) if ((other = story_other(sdb->summary, stage, of & 3, hard - off, hard + off, next)).key != NOSLOT) break;
    return other;
}
/* the songs of these lists that are installed, while the catalogue is there */
static int story_find(struct party *p)
{
    if (!(p->song = tab_alloc(story_lists() * STORY_SONGS * sizeof *p->song))) return -1;
    p->songs = STORY_SONGS;
    for (int e = 0; e < story_lists(); e++) for (int i = 0; i < STORY_SONGS; i++) {
        u32 of = story_of(e, i) & 0xffff;
        p->song[e * STORY_SONGS + i] = party_song(of ? (of >> 9) * 1000 + (of >> 2 & 127) : 0, of & 3);
    }
    for (int i = 0; i < PARTY_EXTRAS; i++) p->extra[i] = party_song(home_game == GAME_LINCLE ? 0 : i & 1 ? 18053 : 18054, i / 4 > 1 ? 2 : i / 4);        /* NORMAL in levels 1 and 2, HYPER in 3 and 4, ANOTHER in 5 */
    return 0;
}
/* .. and what stands for the others, after the songs' summaries */
static void story_build(void)
{
    struct party *p = sdb->event ? &sdb->event->party : 0;
    int own = 0, all = 0, others = 0;
    u32 next = 0;
    if (!p || !p->story_mode) return;
    for (int e = 0; e < story_lists(); e++) {
        struct party_song *stage = p->song + e * STORY_SONGS;
        for (int i = 0; i < STORY_SONGS; i++) { all += story_of(e, i) != 0; own += stage[i].key != NOSLOT; }
        for (int i = 0; i < STORY_SONGS; i++) {
            if (!story_of(e, i) || stage[i].key != NOSLOT) continue;
            stage[i] = story_instead(stage, story_of(e, i), e, &next);
            others += stage[i].key != NOSLOT;
        }
    }
    logf_("%s: %d of the arcade's %d songs, %d others in place of the rest\n", home_game == GAME_LINCLE ? "step up" : "story", own, all, others);
}
#include "kingdom.h"
static int event_build(void)
{
    static const u16 reward[REWARDS] = { 17033, 17030, 17025, 17027, 17000, 17004, 17008, 17013, 17016 };      /* SIRIUS's */
    struct event *e;
    int found = 0, own = 0, frames = 0;
    if (menu_look != MENU_SIRIUS && home_game != GAME_RESORT && home_game != GAME_LINCLE) return 0;
    if (!(e = tab_alloc(sizeof *e)) || !(e->version = tab_alloc(sdb->n_new))) return -1;
    e->folder = e->next = -1;
    for (int i = 0; i < EMPRESS_FILES - 1; i++) memcpy(e->empress[i], (u32 *)(DATA1_TAB + EMPRESS_FRAME[i] * 16) + 1, sizeof e->empress[i]);
    for (u32 k = 0; k < sdb->n_new; k++) {
        const catalog_source_t *c = catalog_rows[FIRST + k] < 0 ? 0 : catalog + catalog_rows[FIRST + k];
        if (c && !strcmp(c->source, "arcade") && c->sid / 1000 <= (home_game ? 16 + home_game : 17)) e->version[k] = c->sid / 1000;
    }
    sdb->event = e;
    e->rotation = home_game != 0;
    e->party.story_mode = home_game == GAME_RESORT ? MODE_STORY : home_game == GAME_LINCLE ? MODE_STEPUP : 0;
    memset(e->reward, 0xff, sizeof e->reward); memset(e->narrator, 0xff, sizeof e->narrator);
    if (!home_game) {                                  /* what the credits and the gallery ask for, no events */
        memset(e->song, 0xff, sizeof e->song); memset(e->home, 0xff, sizeof e->home); e->preview = NOSLOT;
        return 0;
    }
    for (int i = 0; i < EVENT_SONGS; i++) found += (e->song[i] = event_key_of(event_songs[home_game - 1][i])) != NOSLOT;
    for (int i = 0; i < HOME_SONGS; i++) own += (e->home[i] = event_key_of(home_songs[home_game - 1][i])) != NOSLOT;
    for (int i = 0; home_game == GAME_SIRIUS && i < REWARDS; i++) e->reward[i] = event_key_of(reward[i]);
    for (int i = 0; home_game >= GAME_RESORT && i < NARRATOR_SONGS; i++) e->narrator[i] = event_key_of(narrator_songs[home_game - GAME_RESORT][i]);
    e->preview = event_key_of(preview_songs[home_game - 1]);
    for (int i = 0; home_game == GAME_SIRIUS && i < 5; i++) for (int j = 1; j < 4; j++) if (e->song[i * 4 + j] == NOSLOT) e->song[i * 4] = NOSLOT;     /* a folder is there with its four songs, or not */
    for (int i = 0; i < EVENT_FRAMES; i++) frames += event_frames(e->frame[i], i);
    if (home_game == GAME_SIRIUS) party_build(&e->party);
    else if (story_find(&e->party) || (home_game == GAME_LINCLE && kingdom_find(e))) return -1;
    logf_("events: %d of %d songs, %d of %d home version songs, %d of %d frames\n", found, EVENT_SONGS, own, HOME_SONGS, frames, EVENT_FRAMES);
    return 0;
}
