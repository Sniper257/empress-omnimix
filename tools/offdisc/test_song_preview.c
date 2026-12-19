/* Host test for song_preview.c (tools/release/test_song_preview.py): the stream calls while the cursor moves. */
#include <stdio.h>
#include <string.h>
typedef unsigned int u32; typedef int s32; typedef unsigned char u8;
#define FIRST 104
#define PREVIEW_VERSION 1
static u32 table[56 * 3], log_[64], n_log, ui_active, preview[(FIRST + 4) * 2];
static struct { u32 n_new, preview_version, *preview; } sdb = { 4, PREVIEW_VERSION, preview };
static u8 scene[0x40], state[0x40];
static u8 *MS_STATE = state;
#define I32(p) (*(s32 *)(p))
#define SONG_PREVIEW_TEST
static s32 song_catalog_row(s32 id) { return id; }
static void sp_start(u32 file) { log_[n_log++] = file << 16 | table[54 * 3]; }
static void sp_stop(void) { log_[n_log++] = 0xffff; }
#define SP_TABLE table
#include "song_preview.c"
static void frames(int n, s32 focus) { I32(state + 0x24) = focus; while (n--) song_preview_update(scene, 0); }
int main(void)
{
    int bad = 0;
    I32(scene + 0x2c) = 3; I32(state + 0x3c) = 1;
    table[54 * 3] = 0x45f7;
    preview[(FIRST + 1) * 2] = 0x1234; preview[(FIRST + 1) * 2 + 1] = 125;
    preview[5 * 2] = 0x2000; preview[5 * 2 + 1] = 100;
    frames(40, FIRST + 1);                        /* settles on an added song with a clip: it starts */
    bad |= n_log != 1 || log_[0] != (54u << 16 | 0x1234) || table[54 * 3] != 0x45f7;   /* the clip, then put back */
    frames(5, FIRST + 2);                         /* moves on: stopped at once */
    frames(5, FIRST + 3);                         /* scrolling on: nothing more */
    bad |= n_log != 2 || log_[1] != 0xffff;
    frames(40, -1);                               /* rests on a folder: the select music again */
    bad |= n_log != 3 || log_[2] >> 16 != 44;
    frames(40, 5);                                /* an EMPRESS song with a clip: its preview replaces the music */
    bad |= n_log != 4 || log_[3] != (54u << 16 | 0x2000);
    I32(scene + 0x2c) = 0;                        /* off the song select: no calls, all forgotten */
    frames(40, 5);
    bad |= n_log != 4;
    I32(scene + 0x2c) = 3;
    frames(40, FIRST + 2);                        /* back, on a song without a clip: the game's music plays on */
    bad |= n_log != 4;
    printf(bad ? "FAIL\n" : "ok\n");
    for (u32 i = 0; bad && i < n_log; i++) printf("%x\n", log_[i]);
    return bad;
}
