/* Host test for song_preview.c (tools/release/test_song_preview.py): the stream calls while the cursor moves. */
#include <stdio.h>
typedef unsigned int u32; typedef int s32; typedef unsigned char u8;
#define FIRST 104
#define PREVIEW_VERSION 2
static u32 table[56 * 3], log_[64], n_log, ui_active, preview[(FIRST + 4) * 2];
static struct { u32 n_new, preview_version, *preview; } sdb = { 4, PREVIEW_VERSION, preview };
static u8 scene[0x40], state[0x40];
static u8 *MS_STATE = state;
#define I32(p) (*(s32 *)(p))
#define SONG_PREVIEW_TEST
#define SP_TABLE table
static s32 rebound = -1;                  /* an alias bound to another song for a while */
static s32 song_catalog_row(s32 id) { return id == 5 && rebound >= 0 ? rebound : id; }
static void sp_start(u32 file) { log_[n_log++] = file << 16 | table[54 * 3]; }
static u32 now;
static u32 sp_clock(void) { return now; }
#include "song_preview.c"
static void frames(int n, s32 focus) { I32(state + 0x24) = focus; while (n--) { now += 294912000u / 60; song_preview_update(scene, 0); } }
static void away(int seconds) { now += 294912000u * seconds; }
static int expect(u32 n, const u32 *want)
{
    int bad = n_log != n;
    for (u32 i = 0; !bad && i < n; i++) bad = log_[i] != want[i];
    return bad;
}
#define EXPECT(...) do { const u32 w[] = { __VA_ARGS__ }; if (expect(sizeof w / 4, w)) { printf("line %d\n", __LINE__); bad = 1; } } while (0)
int main(void)
{
    const u32 HUSH = 54u << 16 | 0x45f7, CLIP = 54u << 16 | 0x1234, DISC = 54u << 16 | 0x2000, MUSIC = 44u << 16 | 0x45f7, BGM8 = 8u << 16 | 0x45f7;
    int bad = 0;
    I32(scene + 0x2c) = 3; I32(state + 0x3c) = 1;
    table[54 * 3] = 0x45f7;
    preview[(FIRST + 1) * 2] = 0x1234; preview[(FIRST + 1) * 2 + 1] = 125 | 600 << 16;
    preview[5 * 2] = 0x2000; preview[5 * 2 + 1] = 100 | 300 << 16;
    frames(5, -1);                                /* arriving on a folder */
    frames(5, FIRST + 2);                         /* scrolling with the select music on: left alone */
    frames(50, FIRST + 1);                        /* settles on a song with a clip: it starts, table put back */
    EXPECT(CLIP);
    if (table[54 * 3] != 0x45f7) bad = 1;
    frames(700, FIRST + 1);                       /* plays once, then the select music, and stays so */
    EXPECT(CLIP, MUSIC);
    frames(5, -1); frames(50, 5);                 /* music on, through a folder to a disc song with a clip */
    EXPECT(CLIP, MUSIC, DISC);
    frames(5, FIRST + 2); frames(5, FIRST + 3);   /* moving off a preview: silence while the cursor steps, */
    frames(50, -1);                               /* the select music once it settles on a row without a clip */
    EXPECT(CLIP, MUSIC, DISC, HUSH, MUSIC);
    frames(50, FIRST + 1); frames(1, -1);         /* a preview, then the folder closes (not browsing) */
    I32(state + 0x3c) = 2; frames(10, -1);
    I32(state + 0x3c) = 1; frames(50, -1);
    EXPECT(CLIP, MUSIC, DISC, HUSH, MUSIC, CLIP, HUSH, MUSIC);
    frames(50, 5);                                /* a preview, then a pick: the song select goes, the game's way */
    I32(scene + 0x2c) = 5; frames(20, 5);
    song_preview_music(44);                       /* a start on the way out stays the game's */
    EXPECT(CLIP, MUSIC, DISC, HUSH, MUSIC, CLIP, HUSH, MUSIC, DISC, MUSIC);
    n_log = 0;
    away(150);                                    /* the song and its result */
    I32(scene + 0x2c) = 1; frames(1, 5);          /* back: the first frame of the song select plays the preview */
    EXPECT(DISC);
    song_preview_music(44);                       /* the game's select music start gives way to it */
    frames(30, 5); away(1); frames(30, 5);        /* loading stalls on the way in change nothing, */
    away(1); song_preview_music(44);              /* nor the game's start in one, */
    { u8 *s = MS_STATE; MS_STATE = 0; frames(5, 5); MS_STATE = s; }   /* nor the song select not there yet */
    I32(scene + 0x2c) = 3; frames(30, 5);         /* the wheel: it plays on */
    EXPECT(DISC);
    frames(5, FIRST + 2); frames(50, -1);         /* then the usual way again */
    EXPECT(DISC, HUSH, MUSIC);
    n_log = 0;
    frames(5, 5); frames(50, 5); n_log = 0;       /* browsing song 5 (its preview ends, the music back) */
    I32(scene + 0x2c) = 5; frames(20, 5);         /* picked */
    away(150); rebound = FIRST + 1;               /* back: its alias still names another song */
    I32(scene + 0x2c) = 1; frames(1, 5); song_preview_music(44); frames(30, 5);
    rebound = -1; I32(scene + 0x2c) = 3; frames(30, 5);   /* bound again as the wheel comes up */
    EXPECT(DISC);                                 /* its own preview, once */
    n_log = 0;
    away(150);                                    /* back on a folder: the game's start plays */
    I32(scene + 0x2c) = 1; frames(1, -1);
    song_preview_music(8);
    I32(scene + 0x2c) = 3; frames(50, FIRST + 1); frames(50, FIRST + 2);  /* the select music is the BGM option's */
    EXPECT(BGM8, CLIP, HUSH, BGM8);
    n_log = 0;
    away(150); song_preview_music(44);            /* the main menu: the song select is not updating */
    EXPECT(MUSIC);
    n_log = 0; away(150); I32(scene + 0x2c) = 3; frames(1, -1); frames(50, 5); frames(50, FIRST + 1);
    EXPECT(DISC, HUSH, CLIP);                     /* one step from preview to preview: silence between */
    for (int i = 0; i < 20; i++) frames(4, FIRST + 2 + (i & 1));
    EXPECT(DISC, HUSH, CLIP, HUSH, MUSIC);        /* still scrolling after SP_DRIFT: the select music */
    frames(50, FIRST + 1);
    EXPECT(DISC, HUSH, CLIP, HUSH, MUSIC, CLIP);
    n_log = 0; frames(10, FIRST + 2); frames(50, 5);
    EXPECT(HUSH, DISC);                           /* two steps, then a rest: no select music either */
    printf(bad ? "FAIL\n" : "ok\n");
    for (u32 i = 0; bad && i < n_log; i++) printf("%x\n", log_[i]);
    return bad;
}
