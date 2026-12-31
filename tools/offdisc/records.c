/* RECORDS lists every installed song that is won. Its bars and its order by score rate ask for the notes of many songs at a
 * time, which only the songs' full records hold: they are read a part at a time while the screen is shown (select_artwork.c). */
#define RECORD_CHARTS 10                /* SP then DP, by difficulty */
static struct { u16 *notes; u32 read; } records;         /* read: the records whose notes are in */

static void records_close(void)
{
    if (records.notes) free_(records.notes);
    records.notes = 0; records.read = 0;
}
static void records_open(void)
{
    if (records.notes) return;
    records.read = 0;
    records.notes = malloc_(sdb.n_new * RECORD_CHARTS * 2);
}
/* the first record of the next part to read, NOSLOT = none */
static u32 records_notes_left(void) { return records.notes && records.read < sdb.n_new ? records.read : NOSLOT; }

/* the part in rec_buf, where it is the next one */
static void records_notes_take(void)
{
    s32 i, d;
    if (!records.notes || (u32)rec_buf_first != records.read) return;
    for (i = 0; i < rec_buf_n && records.read < sdb.n_new; i++) {
        const u8 *r = sdb.rec_buf + i * 0x134;
        u16 *notes = records.notes + records.read++ * RECORD_CHARTS;
        for (d = 0; d < 5; d++) {
            const u16 *sides = (const u16 *)(r + 0x112 + d * 4);
            notes[d] = *(const u16 *)(r + 0x108 + d * 2);
            notes[5 + d] = sides[0] + sides[1];
            LOOP_PAD();
        }
        LOOP_PAD();
    }
}
static void records_notes_all(void)
{
    u8 record[0x134];
    u32 k;
    records_open();
    while ((k = records_notes_left()) != NOSLOT) {
        rec_buf_first = rec_buf_first == (s32)k ? rec_buf_first : -1;
        if (!slot_record_read(k, record)) return;
        records_notes_take();
        LOOP_PAD();
    }
}

/* the most EX SCORE of a chart, as 0x1e36e0; 0 while it is not known yet: the row has no bar */
#define record_notes(id, dp, diff) (((s32 (*)(s32, s32, s32))0x1e36e0)(id, dp, diff))
s32 records_notes(s32 id, s32 dp, s32 diff)
{
    s32 key = alias_key(id);
    if (key < SONG_KEY || !records.notes || (u32)diff > 4) return record_notes(id, dp, diff);
    key -= SONG_KEY;
    return (u32)key < records.read ? records.notes[key * RECORD_CHARTS + (dp ? 5 : 0) + diff] * 2 : 0;
}

/* 0x214410: the part of the most EX SCORE that was reached, in 1/10000; -1 = not played */
static s32 records_rate(s32 key, s32 dp, s32 mode, s32 diff)
{
    const u8 *save = row_save(key, mode, diff);
    s32 most;
    if (key < SONG_KEY || !(save[15] >> 5)) return -1;
    key -= SONG_KEY;
    most = records.notes && (u32)key < records.read ? records.notes[key * RECORD_CHARTS + (dp ? 5 : 0) + diff] * 2 : 0;
    return (*(const u16 *)(save + 8) & 0x3fff) * 10000 / (most ? most : 2000);
}

/* The row under the cursor before the list is made again: the song, and the chart, that it stays at. -1 = none */
static s32 records_row(u8 *songs, s32 *chart)
{
    s32 at;
    if (!records.notes || !window.rows || window.kind != KIND_RECORDS || window.songs != songs || window.n <= 0) return -1;
    at = RD_CURSOR;
    if ((u32)at >= (u32)window.view) return -1;
    at = view_global(at);
    *chart = window.rows[at].diff;
    return window.rows[at].key;
}

/* the list's bar follows all of the rows, not the ones in the game's arrays */
#define list_bar ((void (*)(u8 *, s32, s32))0x165960)
void records_bar(u8 *screen, s32 cursor, s32 rows)
{
    if (window_records() && rows == window.view && (u32)cursor < (u32)rows) { cursor = view_global(cursor); rows = window.n; }
    list_bar(screen, cursor, rows);
}
