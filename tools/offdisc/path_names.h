/* File names the launcher writes as one byte in compacted extent paths (vdisc.c vd_extent_path): a song folder's
 * usual files. Shared by the launcher and the runtime; only append, never reorder. */
#ifndef PATH_NAMES_H
#define PATH_NAMES_H
static const char *const path_names[] = {
    "pack.bin", "movie.mpg", "card.if", "stream.bin", "stream_H.bin", "stream_A.bin", "stream_N.bin",
    "stream_L.bin", "stream_B.bin", "keys.bank", "SP.bank", "DP.bank", "record.bin",
};
#define PATH_NAMES (sizeof path_names / sizeof path_names[0])
#define VD_PATH_HOPS 8   /* the most 2 / 3 strings one path passes through */
#endif
