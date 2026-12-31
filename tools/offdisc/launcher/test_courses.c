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
static int *catalog_rows, sirius_ps2, menu_look, save_format = 2, songs;
#define MENU_SIRIUS 1
static u8 menu_part[512], native_files[FIRST];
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

int main(void)
{
    struct courses *c;
    int i, j;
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
    game(); sirius_ps2 = 1;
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
    db.event = 0; menu_look = 0;
    CHECK(!event_build() && !db.event);
    menu_look = MENU_SIRIUS; sirius_ps2 = 0;
    CHECK(!event_build() && db.event && !db.event->rotation && db.event->song[21] == NOSLOT && db.event->home[10] == NOSLOT);
    sirius_ps2 = 1; ((u32 *)entries)[70 * 4 + 1] = 5; *W(0x18ce80) = 0x14620049;
    CHECK(!event_build() && db.event->rotation && db.event->empress[2][0] == 5 && db.event->folder == -1 && db.event->frame[5][0][1] == 6);
    CHECK(db.event->home[10] == SONG_KEY + catalog_find("arcade", 17000) && db.event->home[0] == NOSLOT);
    CHECK(db.event->version[catalog_find("arcade", 1000)] == 1);
    CHECK(db.event->song[21] == SONG_KEY + catalog_find("arcade", 17041) && db.event->song[20] == NOSLOT);
    for (i = 0; i < 20; i += 4) CHECK(db.event->song[i] == NOSLOT);         /* not all of a folder's songs are in the courses */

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
    game(); sirius_ps2 = 0;                                     /* .. but not in OMNIMIX */
    CHECK(!course_build() && (c = db.courses) && !c->own && !c->number && words == 17 && *W(EXPERT_ROW + 10 * 16) == (457u << 16 | NO_ROW) && *W(EXPERT_ROW + 15 * 16) == (457u << 16 | NO_ROW));
    sirius_ps2 = 1;

    game();                                                     /* no song at all: EMPRESS's ranks */
    memset(catalog_rows, 0xff, (FIRST + songs) * sizeof(int));
    CHECK(!course_build() && (c = db.courses));
    CHECK(c->own);                                              /* a list with no row would have no end */
    for (i = 0; i < COURSE_DAN; i++) CHECK(c->song[i] == i % 99 && c->chart[i] == i % 5);
    game(); sirius_ps2 = 0;
    CHECK(!course_build() && !db.courses && !words);            /* in OMNIMIX the experts too */
    return 0;
}
