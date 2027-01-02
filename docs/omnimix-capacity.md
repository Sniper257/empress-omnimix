# Omnimix capacity: about 2,600 added songs

Goal: every arcade song from 1st to 33rd (the Pinky Crush omnimix data lists 2,461; Sparkle Shower adds about
130), on real hardware as well as PCSX2. This note records where the limits are and the plan for each.

## Where the memory goes today

Measured on a build with 100 EMPRESS songs and 815 added (launcher.log, 24 Nov 2026):

- Reserved block (then 0x7c4700..0x944700, 1536 KB; 1,856 KB since step 7): runtime about 293 KB, tables about 732 KB, path strings 88 KB.
  The rest (about 420 KB) is borrowed by the BGA texture reserve and the movie work area when free.
- Per added song in the block, about 940 bytes:

  | item | bytes | read by |
  |---|---|---|
  | record (0x134) | 308 | everything; see below |
  | file table (12 per file) + disc extent (16 per file), ~12 files | ~336 | loading a song |
  | chart identities (16 per chart) | ~120 | save / load keys |
  | path strings (after prefix compaction) | ~108 | vdisc |
  | slot tables, sprite offsets, chart index, sort rank, title card entries | ~70 | music select |

- Per added song in the game heap: the score store `slot_saved`, 20 x 28 = 560 bytes (4 modes x 5 difficulties,
  whether the chart exists or not). The save file keeps only played charts (48 bytes each, 4 MB budget), but no
  second copy stays resident during play, so `slot_saved` is the only full copy and must stay lossless.

At 2,600 songs that is 2.4 MB of block (it has about 1.1 MB for songs) and 1.46 MB of heap.

## What music select needs from songs that are not bound

The game only ever sees the 145 alias ids that are bound (songdb.h); everything native that reads a whole record
(note counts, graph targets, loading) asks for a bound alias. For all other songs the runtime reads, from the
record:

- the levels, +0x4a..+0x53 (LEVEL folders, sorting, DJ POINT)
- the BPM, +0x42 / +0x44 (sorting)
- the title's first byte (A-Z folders; titles are otherwise ordered by the launcher's sort_rank)
- through the game's chart_listed (FUN_00214f60, called on the probe alias for every song when a folder list is
  built): the levels and the 10 chart file id words +0xc0..+0xe7, tested for non-zero only (call-graph scan of
  every load from a FUN_001e19a0 result in the 18 functions it reaches)

So a 20-byte summary per song is enough until a song is bound.

## Plan

1. Shared container sprites (done): converted songs no longer add 37 hold sprites each to the note containers.
2. 45 folder slots (done): one per version plus extras.
3. Records off the block (built, Nov 2026; needs a device / PCSX2 run): the launcher writes all records to one
   file on the virtual disc (`records`); the block keeps a 20-byte summary per song (songdb.h SUM_*) and a cache of
   full records per alias id 104..255 (152 x 308 = 46 KB) with the slot each holds (`rec_key`). rec_hook hands
   added songs to `rec_added` (songdb.c), which reads the record again when the alias was bound to another slot
   since, through a 16 KB buffer of 53 aligned records (a folder's songs, numbered together, take one or two
   reads). The probe alias gets a record built from the summary (no read). Music select's levels / BPM / A-Z
   reads (song_window.c, in_vf, the imports in song_resources.c) use the summaries. Per song: 308 -> 20 bytes.
4. Song packs, first half (built, Nov 2026): tools/release/song_pack.py (and arcade_songfolder, by default) puts a
   song's charts and banks in one pack.bin, sector aligned; song.txt names members, `F <field> <bytes>
   pack.bin#<sector>+<size>`, and the launcher gives them file ids inside the pack's one extent (the runtime reads
   inside extents). Streams stay files (the streamer reads past their end into the zero gap). A 2,035-song build
   had failed at the 16,384-extent table ("too many extents"); packs take a song from ~12 extents to ~3, and the
   launcher's table is now 32,768 (launcher heap; the block keeps only those used). The same build also ran the
   launcher out of memory queueing 37 hold sprites per song; identical runs are now dropped as each song is
   read (sq_dedupe_song). Still to do: the per-alias file-id window below.
   Original plan: the converter writes each song as one file (its charts, banks, stream and sprites, sector aligned,
   with an index). The block keeps one disc extent and one path per song; the song's file table is read with its
   record when it is bound, into a per-alias file-id window (145 x 16 files x 12 bytes = 28 KB). Song folders in
   today's layout keep working with today's costs.
5. Chart identities off the block: the 16-byte ids are only needed to key save records, at load and save; they
   move to a file read at those times. The block keeps the u16 chart index.
6. Scores (built, Nov 2026; needs a device / PCSX2 run): `slot_saved` keeps 28-byte records only for (chart,
   category) pairs that have a save key: SP charts two (modes 0 and 1 share one, as their key does; the score
   writer keeps both equal and a save refuses two changed records of one key that differ), DP charts one.
   `slot_base[k]` indexes them; aliases still get all 20 (`slot_expand` / `slot_absorb`). Lossless, the same size
   whether nothing or everything has been played: 9-11 records (~290 bytes with the index) instead of 560.
7. Larger block (built with 6): 1,856 KB (0x7c4700..0x994700), 320 KB more, taken from the game's memory
   manager arena (SetupHeap, the arena start and libc sbrk move together). With 6, the arena at ~2,200 added
   songs keeps an estimated ~440 KB free during play of a 16 MB-bank song (input-log header +108 measures it).

8. Folder-shared paths (Dec 2026): a 2,557-label build stopped at "reserved block full: tables 1369264, paths
   602557"; spelling each song folder once (2 <distance> <name>) brought the paths to 309,158 bytes, still too
   many for the 263 KB movie work area ("native MPEG work: reserved tail too small", so most movies fell back to
   the generic one). Now every folder is a string made from its parent's (2 <7-bit x 3 distance back> <last part/>),
   so each style is spelled once too, and a song's usual files (tools/offdisc/path_names.h: pack.bin, movie.mpg,
   card.if, streams) are one byte: 3 <distance> <0x80 + index>. vdisc.c vd_extent_path follows at most
   VD_PATH_HOPS strings. A synthetic 2,400-song set: 604 KB of paths to 132 KB.

9. Sizes only (Jan 2027): a file's sectors are its size in whole sectors, in every one of the lists, so both tables keep the
   size alone: 8 bytes for a file (songdb.S FILE_ENTRY), 12 for an extent (vdisc.c ext_t). A 2,496-song set: 129 KB less.
   A mod's extent whose sectors are not its size's is refused.

Measured on the next build: the launcher logs `records: ... KB in a file, ... KB in the block`.

Estimated per song after 3-5: about 130 bytes of block (2,600 songs: about 340 KB) and about 320 bytes of heap
(about 840 KB). The heap headroom during play of a 16 MB-bank song has not been measured yet; the debug runtime
should report it before step 6 is sized finally. Debug runtimes (INPUT_LOG=1) now write it into each input log:
header word +108 is free KB << 16 | largest free block KB, sampled when the chart starts (after its assets are loaded).

## Testing

The launcher builds only in the pinned ps2dev image (ci/build_builder.py). Logic that can be isolated is tested
on the host, built 32-bit (tools/release/test_launcher_c.py). Each step needs a device or PCSX2 run with the
debug runtime before the next.
