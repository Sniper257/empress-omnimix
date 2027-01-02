/* courses.h: which of the SIRIUS arcade's courses are there with the songs installed. 32-bit host build. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned int u32;
typedef int s32;
#include "songdb.h"

static sdb_t db, *sdb = &db;
static int *catalog_rows, home_game, menu_look, save_format = 2, songs;
#define MENU_SIRIUS 1
static int look_courses(void) { return home_game || menu_look == MENU_SIRIUS; }
static u8 menu_part[512], native_files[FIRST];
static int menu_there(int cont) { return menu_part[cont]; }
static u32 words;
#define W(a) ((u32 *)(a))
static u8 entries[73 * 16];
#define DATA1_TAB entries
#define logf_ printf
static void *tab_alloc(u32 n) { return calloc(1, n); }
static int apply_word(u32 at, u32 old, u32 new, const char *who)
{
    (void)who;
    if (*W(at) != old) return -1;
    *W(at) = new; words++;
    return 0;
}
static int catalog_find(const char *source, int sid);
typedef struct { char source[16]; u32 sid; } catalog_source_t;
static catalog_source_t *catalog;
static int event_frames(u32 file[EVENT_FRAME_FILES][2], int which) { file[0][1] = which + 1; return 1; }
#include "courses.h"

#define SONGS ((int)(sizeof course_songs / sizeof *course_songs))
/* every song from its last source: catalog number = its place in course_songs */
static int catalog_find(const char *source, int sid)
{
    char last[24];
    if (sid == 33060) sid = 17000;                              /* a home version song that is installed */
    snprintf(last, sizeof last, "%s:%d", source, sid);
    for (int i = 0; i < SONGS; i++) {
        const char *p = strrchr(course_songs[i], ' ');
        if (!strcmp(p ? p + 1 : course_songs[i], last)) return i;
    }
    return -1;
}

#define CHECK(x) do { if (!(x)) { printf("line %d: %s\n", __LINE__, #x); return 1; } } while (0)

static void game(void)
{
    static const u32 code[][2] = { { 0x1686a0, 0x3c020079 }, { 0x1686a8, 0x8c4245c4 }, { 0x168690, 0x3c020079 }, { 0x168698, 0x8c4245c8 },
        { 0x1e1cb0, 0x00051080 }, { 0x1e1cb4, 0x00441021 }, { 0x1e1cbc, 0x8c42000c }, { 0x1e1cc0, 0x00051880 }, { 0x1e1cc4, 0x00641821 }, { 0x1e1ccc, 0xac66000c } };
    for (int i = 0; i < 10; i++) *W(code[i][0]) = code[i][1];
    for (int i = 0; i < 18; i++) *W(DAN_ROW + i * 4) = 455u << 16 | i;
    for (int i = 0; i < 16; i++) *W(EXPERT_ROW + i * 16) = 457u << 16 | (100 + i);
    for (int i = 0; i < 144; i++) { *W(DAN_SONGS + i * 8) = i % 99; *W(DAN_SONGS + i * 8 + 4) = i % 5; }
    *W(0x1a2bc8) = 0x0c075ea8;
    *W(0x1b4018) = *W(0x1b4044) = 0x24050004;
    db.courses = 0; db.demo = 0; db.demo_n = 0; words = 0;
}

/* the place of a song that has to be won, -1 for others */
static int event_of_song(const struct event *e, u32 key)
{
    for (int i = 0; i < EVENT_SONGS; i++) if (e->song[i] == key) return i;
    for (int i = 0; i < HOME_SONGS; i++) if (e->home[i] == key) return EVENT_SONGS + i;
    return -1;
}
int main(void)
{
    struct courses *c;
    int i, j, dp;
    if (mmap((void *)0x100000, 0x200000, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS | MAP_FIXED, -1, 0) != (void *)0x100000) return 1;
    db.n_new = songs = SONGS;
    catalog_rows = malloc((FIRST + songs) * sizeof(int));
    db.chart_index = calloc((FIRST + songs) * 10, 2);
    memset(catalog_rows, 0xff, FIRST * sizeof(int));
    for (i = 0; i < songs; i++) { catalog_rows[FIRST + i] = i; CHECK(catalog_find("arcade", atoi(strstr(course_songs[i], "arcade:") + 7)) == i); }
    for (i = 0; i < 36; i++) for (j = 0; j < 4; j++) {
        u16 v = course_dan[i / 18][i % 18][j];
        CHECK((v == NOSLOT) == (i / 18 && (i % 18 < 2 || j == 3)));
        CHECK(v == NOSLOT || (v >> 2 < SONGS && (v & 3) < 3));
    }

    game();
    native_files[0] = 1;
    CHECK(!course_build() && !db.courses);                      /* no art for them: EMPRESS's stay */
    menu_part[455] = menu_part[457] = 1;
    CHECK(!course_build() && !db.courses && !demo_build() && !db.demo_n && !words);         /* another look */
    menu_look = MENU_SIRIUS; save_format = 1;
    CHECK(!course_build() && !db.courses && !words);            /* OMNIMIX with the save that keeps none */
    save_format = 2;
    CHECK(!course_build() && db.courses && words == 10);
    game(); home_game = 1;
    CHECK(!course_build() && (c = db.courses));
    CHECK(words == 10 && c->song[0] == SONG_KEY + (course_dan[0][0][0] >> 2) && c->song[COURSE_DAN] == SONG_KEY + course_expert[0][0]);
    CHECK(c->song[72] == NOSLOT && c->song[72 + 8] != NOSLOT && c->row[17] == (455u << 16 | 17));
    for (i = 0; i < 18; i++) for (j = 0; j < 4; j++) CHECK(c->song[i * 4 + j] != NOSLOT && c->chart[i * 4 + j] == (course_dan[0][i][j] & 3));
    CHECK(((*W(0x1686a0) << 16) + (short)*W(0x1686a8)) == (u32)&c->results[0]);
    CHECK(((*W(0x1e1cc0) << 16) + (short)*W(0x1e1ccc)) == (u32)c->results[0] + COURSE_GRADE);

    CHECK(!demo_build() && db.demo_n > 0 && db.demo_n <= 16 && *W(0x1a2bc8) == 0x1025);
    for (i = 0; i < (int)db.demo_n; i++) CHECK(db.demo[i] >= SONG_KEY && db.demo[i] < SONG_KEY + songs);
    CHECK(db.demo[0] == SONG_KEY + catalog_find("arcade", 17000));

    catalog = calloc(songs, sizeof *catalog);
    for (i = 0; i < songs; i++) { strcpy(catalog[i].source, "arcade"); catalog[i].sid = atoi(strstr(course_songs[i], "arcade:") + 7); }
    db.event = 0; menu_look = home_game = 0;
    CHECK(!event_build() && !db.event);
    menu_look = MENU_SIRIUS; home_game = 0;
    CHECK(!event_build() && db.event && !db.event->rotation && db.event->song[21] == NOSLOT && db.event->home[10] == NOSLOT);
    home_game = 1; ((u32 *)entries)[70 * 4 + 1] = 5; *W(0x18ce80) = 0x14620049;
    CHECK(!event_build() && db.event->rotation && db.event->empress[2][0] == 5 && db.event->folder == -1 && db.event->frame[5][0][1] == 6);
    CHECK(db.event->home[10] == SONG_KEY + catalog_find("arcade", 17000) && db.event->home[0] == NOSLOT);
    CHECK(db.event->version[catalog_find("arcade", 1000)] == 1);
    CHECK(db.event->song[21] == SONG_KEY + catalog_find("arcade", 17041) && db.event->song[20] == NOSLOT);
    for (i = 0; i < 20; i += 4) CHECK(db.event->song[i] == NOSLOT);         /* not all of a folder's songs are in the courses */

    {   /* STORY: the arcade's songs where they are installed, others of its level's difficulty in place of the rest, none twice in a stage */
        struct party *p;
        int own = 0, other = 0, least = 0, levels[SONGS];
        home_game = GAME_RESORT; menu_look = 2;
        db.summary = calloc(songs, SUMMARY_BYTES);
        for (i = 0; i < songs; i++) { levels[i] = 1 + i % 12; for (j = 0; j < 3; j++) ((u8 *)db.summary)[i * SUMMARY_BYTES + SUM_LEVELS + j] = levels[i]; }
        CHECK(!event_build() && db.event->rotation && db.event->song[20] == NOSLOT);
        {   /* the launcher has given the catalogue back by then */
            int rows[SONGS];
            memcpy(rows, catalog_rows + FIRST, sizeof rows); memset(catalog_rows + FIRST, 0xff, sizeof rows);
            story_build();
            memcpy(catalog_rows + FIRST, rows, sizeof rows);
        }
        p = &db.event->party;
        CHECK(p->story_mode && p->songs == STORY_SONGS);
        for (int e = 0; e < STORY_LISTS; e++) for (i = 0; i < STORY_SONGS; i++) {
            struct party_song *song = p->song + e * STORY_SONGS + i;
            u32 of = story_songs[e][i];
            CHECK(of || song->key == NOSLOT);
            if (!of) continue;
            least += song->key == NOSLOT;
            if (song->key == NOSLOT) continue;
            for (j = 0; j < i; j++) CHECK(song[-1 - j].key != song->key);
            if (catalog_find("arcade", (of >> 9) * 1000 + (of >> 2 & 127)) == song->key - SONG_KEY) { own++; CHECK(song->chart == (of & 3)); continue; }
            other++; CHECK(event_of_song(db.event, song->key) < 0);
            CHECK(levels[song->key - SONG_KEY] >= story_hard[e / STORY_TALES][0] && levels[song->key - SONG_KEY] <= story_hard[e / STORY_TALES][1]);
        }
        CHECK(own && other > own && !least);
        CHECK(p->extra[8].chart == 2 && p->extra[4].chart == 1 && p->extra[3].chart == 0);
        db.event = 0; story_build();
        /* STEP UP: twenty songs in every month; one that is not installed has another of its level */
        home_game = GAME_LINCLE; menu_look = 3; own = other = 0;
        for (i = 0; i < songs; i++) ((u8 *)db.summary)[i * SUMMARY_BYTES + SUM_LEVELS + 3] = 1;
        CHECK(!event_build() && db.event->party.story_mode == MODE_STEPUP && db.event->preview == NOSLOT);
        story_build();
        p = &db.event->party;
        for (int e = 0; e < STEPUP_LISTS; e++) for (i = 0; i < STORY_SONGS; i++) {
            struct party_song *song = p->song + e * STORY_SONGS + i;
            u32 of = stepup_songs[e][i];
            int hard = of >> 16, sid = (of >> 9 & 127) * 1000 + (of >> 2 & 127);
            CHECK(sid >= 1000 && sid < 20000 && ((of & 3) == 3) == !hard && hard <= 12);
            if (song->key == NOSLOT) continue;
            for (j = 0; j < i; j++) CHECK(song[-1 - j].key != song->key);
            if (catalog_find("arcade", sid) == song->key - SONG_KEY) { own++; CHECK(song->chart == (of & 3)); continue; }
            other++;
            if (hard) CHECK(abs(levels[song->key - SONG_KEY] - hard) < 3 || song->chart == 3);
        }
        CHECK(own && other > own && p->extra[0].key == NOSLOT);
        /* LINCLE KINGDOM: its songs to be won, the groups of the arcade's conditions, what counts of a title */
        CHECK(db.event->kingdom && (sizeof kingdom_genres / 2) == 250 + 27 && (sizeof kingdom_artists / 2) == 268 + 32);
        for (i = 0; i < songs; i++) {
            const struct kingdom_song *of = &db.event->kingdom->of[i];
            int sid = catalog_rows[FIRST + i] < 0 || strcmp(catalog[catalog_rows[FIRST + i]].source, "arcade") ? 0 : catalog[catalog_rows[FIRST + i]].sid;
            CHECK(of->genre <= 27 && of->artist <= 32 && (of->version == db.event->version[i] || (!of->version && sid && sid <= 1010)));
        }
        kingdom_title(0, (const u8 *)"The Beat Z"); CHECK(db.event->kingdom->of[0].length == 10 && db.event->kingdom->of[0].first == 't' && db.event->kingdom->of[0].last == 'z');
        home_game = 1; menu_look = MENU_SIRIUS;
    }

    game();                                                     /* the ninth expert course without its first song, a rank without a chart */
    catalog_rows[FIRST + course_expert[8][0]] = -1;
    db.chart_index[(FIRST + (course_dan[1][17][2] >> 2)) * 10 + 5 + 2] = NOSLOT;
    CHECK(!course_build() && (c = db.courses));
    for (j = 0; j < 5; j++) CHECK(c->song[COURSE_DAN + 8 * 5 + j] == NOSLOT);
    CHECK(*W(EXPERT_ROW + 8 * 16) == (457u << 16 | NO_ROW) && *W(EXPERT_ROW + 7 * 16) == (457u << 16 | 107) && words == 11);
    CHECK(c->song[72 + 17 * 4] == NOSLOT && c->song[72 + 16 * 4] != NOSLOT && c->song[17 * 4] != NOSLOT);

    CHECK(c->own);
    game(); native_files[0] = 0;                                /* a disc without EMPRESS's songs: the player's own courses are made of the others */
    CHECK(!course_build() && (c = db.courses) && !c->own && words == 13 && c->number && *W(0x1b4018) == 0x24050006 && *W(0x1b4044) == 0x24050006);
    CHECK(c->made_row[0] == (457u << 16 | 110) && c->made_row[5] == (457u << 16 | 115) && *W(EXPERT_ROW + 10 * 16) == c->made_row[0]);
    CHECK(c->number[catalog_find("arcade", 17041)] == 17041);
    game(); home_game = 0;                                     /* .. but not in OMNIMIX */
    CHECK(!course_build() && (c = db.courses) && !c->own && !c->number && words == 17 && *W(EXPERT_ROW + 10 * 16) == (457u << 16 | NO_ROW) && *W(EXPERT_ROW + 15 * 16) == (457u << 16 | NO_ROW));
    home_game = 1;

    game();                                                     /* no song at all: EMPRESS's ranks */
    memset(catalog_rows, 0xff, (FIRST + songs) * sizeof(int));
    CHECK(!course_build() && (c = db.courses));
    CHECK(c->own);                                              /* a list with no row would have no end */
    for (i = 0; i < COURSE_DAN; i++) CHECK(c->song[i] == i % 99 && c->chart[i] == i % 5);
    game(); home_game = 0;
    CHECK(!course_build() && !db.courses && !words);            /* in OMNIMIX the experts too */
    for (dp = 0; dp < 2; dp++) for (i = 0; i < 18; i++) for (j = 0; j < 4; j++) {      /* Resort Anthem's: whole ranks, charts N, H or A */
        int v = resort_dan[dp][i][j];
        CHECK((v == NOSLOT) == (dp && (i < 2 || j == 3)) && (v == NOSLOT || ((v & 3) < 3 && v >> 2 < (int)(sizeof resort_songs / sizeof *resort_songs))));
    }
    for (dp = 0; dp < 2; dp++) for (i = 0; i < 18; i++) for (j = 0; j < 4; j++) {      /* and Lincle's */
        int v = lincle_dan[dp][i][j];
        CHECK((v == NOSLOT) == (dp && (i < 2 || j == 3)) && (v == NOSLOT || ((v & 3) < 3 && v >> 2 < (int)(sizeof lincle_songs / sizeof *lincle_songs))));
    }
    menu_look = 2; home_game = 1; CHECK(course_set() == course_sets);
    home_game = 2; CHECK(course_set() == course_sets + 1);
    home_game = 3; CHECK(course_set() == course_sets + 2);
    home_game = 0; CHECK(!course_set());
    return 0;
}
