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
static s32 song_catalog_row(s32 id) { return id; }
static void sp_start(u32 file) { log_[n_log++] = file << 16 | table[54 * 3]; }
#include "song_preview.c"
static void frames(int n, s32 focus) { I32(state + 0x24) = focus; while (n--) song_preview_update(scene, 0); }
static int expect(u32 n, const u32 *want)
{
    int bad = n_log != n;
    for (u32 i = 0; !bad && i < n; i++) bad = log_[i] != want[i];
    return bad;
}
int main(void)
{
    const u32 CLIP = 54u << 16 | 0x1234, DISC = 54u << 16 | 0x2000, MUSIC = 44u << 16 | 0x45f7;
    int bad = 0;
    I32(scene + 0x2c) = 3; I32(state + 0x3c) = 1;
    table[54 * 3] = 0x45f7;
    preview[(FIRST + 1) * 2] = 0x1234; preview[(FIRST + 1) * 2 + 1] = 125 | 600 << 16;
    preview[5 * 2] = 0x2000; preview[5 * 2 + 1] = 100 | 300 << 16;
    frames(5, -1);                                /* arriving on a folder */
    frames(5, FIRST + 2);                         /* scrolling with the select music on: left alone */
    frames(40, FIRST + 1);                        /* settles on a song with a clip: it starts, table put back */
    bad |= expect(1, (u32[]){ CLIP }) || table[54 * 3] != 0x45f7;
    frames(700, FIRST + 1);                       /* plays once, then the select music, and stays so */
    bad |= expect(2, (u32[]){ CLIP, MUSIC });
    frames(5, -1); frames(40, 5);                 /* music on, through a folder to a disc song with a clip */
    bad |= expect(3, (u32[]){ CLIP, MUSIC, DISC });
    frames(5, FIRST + 2); frames(5, FIRST + 3);   /* moving off a preview: the select music at once, then scrolling */
    frames(40, -1);
    bad |= expect(4, (u32[]){ CLIP, MUSIC, DISC, MUSIC });
    frames(40, FIRST + 1); frames(1, -1);         /* a preview, then the folder closes (not browsing) */
    I32(state + 0x3c) = 2; frames(10, -1);
    I32(state + 0x3c) = 1; frames(40, -1);
    bad |= expect(6, (u32[]){ CLIP, MUSIC, DISC, MUSIC, CLIP, MUSIC });
    I32(scene + 0x2c) = 0;                        /* off the song select: no calls */
    frames(40, 5);
    I32(scene + 0x2c) = 3; I32(state + 0x3c) = 2; /* back from a result on a song with a clip: at once, mid-transition */
    frames(1, 5);
    bad |= expect(7, (u32[]){ CLIP, MUSIC, DISC, MUSIC, CLIP, MUSIC, DISC });
    song_preview_music(44);                       /* the game's own select music start gives way to it */
    frames(10, 5);
    I32(state + 0x3c) = 1; frames(10, 5);         /* browsing: it plays on */
    bad |= expect(7, (u32[]){ CLIP, MUSIC, DISC, MUSIC, CLIP, MUSIC, DISC });
    frames(5, FIRST + 2); frames(5, 5);           /* then the usual wait again */
    bad |= expect(8, (u32[]){ CLIP, MUSIC, DISC, MUSIC, CLIP, MUSIC, DISC, MUSIC });
    I32(scene + 0x2c) = 0; frames(1, 5);          /* gone: the game's start plays again */
    song_preview_music(44);
    bad |= expect(9, (u32[]){ CLIP, MUSIC, DISC, MUSIC, CLIP, MUSIC, DISC, MUSIC, MUSIC });
    printf(bad ? "FAIL\n" : "ok\n");
    for (u32 i = 0; bad && i < n_log; i++) printf("%x\n", log_[i]);
    return bad;
}
