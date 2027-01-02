/* Song database shared by the off-disc runtime (songdb.c / songdb.S, EE side) and the launcher (launcher/main.c),
 * which fills it before starting the game. Field offsets used by songdb.S are the O_* constants there (checked by
 * static asserts in songdb.c). Needs u8 / u16 / u32 typedefs.
 *
 * Added songs (not on the EMPRESS disc) are numbered by slot 0..n_new-1 (any number). The game only ever sees an
 * 8-bit ALIAS of a slot: alias ids are bound when a folder is opened (songdb.c bind), least recently used first,
 * The canonical folder list uses stable 16-bit keys; only a moving window is
 * exposed to the original byte-based wheel. */
#ifndef SONGDB_H
#define SONGDB_H
#include "custom_art.h"

#define FIRST 104                      /* first alias id (EMPRESS ids are 0..103) */
#define PROBE 123                      /* alias the runtime itself uses to ask the game about any slot */
#define VARIANT 122                    /* alias of the song variant being played (hold SELECT at load, songdb.c) */
#define NALIAS 145                     /* aliases 104..121 and 128..254 (wheel rows: RANDOM 124, folders 125/126;
                                          ids >= 128 are negative in the game's signed byte loads, -1 stays unused) */
#define NSAVE 152                      /* dummy save records per id 104..255 (index id - FIRST) */
#define FOLD0 59                       /* music-select folder ids FOLD0.. = our folders: 59 CUSTOM, 60.. versions */
#define NFOLD 45                       /* CUSTOM + up to 44 style folders (ids 59..103). The folder menu holds 88 entries:
                                          ids 0, 1 and 3..0x2b (43) + ours; build_vdisc.py sizes its arrays for 96 */
#define NOFOLD 0xff
#define NOSLOT 0xffff
/* asset_workspace1: ordinary words remain positive cuts from708000; flagged
 * words encode an absolute big-bank workspace span, including sector tails. */
#define ASSET_WORKSPACE_ABSOLUTE 0x80000000u
#define ASSET_WORKSPACE_MASK 0x7fffffffu
#define ASSET_WORKSPACE_FLOOR 0x708000u
#define SONG_KEY 256                   /* canonical key of added slot k = SONG_KEY+k */
#define SONG_VIEW 95                   /* song rows, plus at most two native special rows */

/* "virtual folders" the runtime adds songs to: ours (59..103), then the game's LEVEL 1-12 (ids 3..14, one list for
 * all difficulties), A-Z groups (ids 15..21, per difficulty), NO PLAY (id 30, one list), DJ LEVEL AAA..F (ids 22..29)
 * and the clear lamps FULL COMBO, HARD, CLEAR, EASY, ASSIST, NO CLEAR (ids 31..36) and ReMOD's EX-HARD (one list) */
#define VF_LEVEL NFOLD
#define VF_EVENT (NFOLD - 1)            /* with struct event: its folder on the EXTRA STAGE, the game's 0x2a; no style's then */
#define VF_ALPHA (VF_LEVEL + 12)
#define VF_NOPLAY (VF_ALPHA + 7)
#define VF_ALL (VF_NOPLAY + 1)
#define VF_EMPRESS (VF_ALL + 1)          /* the game's own EMPRESS folder (id 1), only with all_charts */
#define VF_GRADE (VF_EMPRESS + 1)
#define VF_LAMP (VF_GRADE + 8)
#define VF_EXHARD (VF_LAMP + 6)
#define VF_FAILED (VF_EXHARD + 1)       /* an arcade's PS2 game: played and not cleared, as the arcade's; NO CLEAR has the unplayed too */
#define FAILED_FOLDER (FOLD0 + NFOLD - 2)       /* its id: no style's then; in the menu when fold_n has it */
#define NVF (VF_FAILED + 1)

/* title sprites of added songs (wheel 0x12a, big 0x12b, genre 0x12c, artist 0x12d): loaded on demand into a few
 * slots per container (blank full-width strips the launcher adds, cont_strips) from the sprite bank file */
#define NSPR 4
#define SPR_W 384                      /* slot sheet width */
#define SPR_SLOTS 32                   /* most slots per container (wheel) */

typedef struct {
    u16 cont, first, n, rows;          /* data1 container, first slot sprite, slots, slot height (rows) */
    u32 inst;                          /* rect table of the loaded container the slots below describe */
    u32 tick, used[SPR_SLOTS];         /* LRU */
    u16 key[SPR_SLOTS];                /* slot -> song slot, NOSLOT = empty */
} spr_cache_t;

#define NPOOL 3                        /* music-select contexts (scene +0xc8/+0xcc/+0xd0: SP, DP, style 3) */

/* song variants (another version of a song, picked while it loads, like NO CRIME / NO CRIME J): the variant has
 * its own slot but is in no folder */
#define MAXVAR 32
enum { VAR_SELECT, VAR_CCW, VAR_CW };   /* hold SELECT / SELECT + turntable counter-clockwise / clockwise */
typedef struct {
    u16 main, var;                     /* slots */
    u8 how, pct;                       /* VAR_*, chance in % without input (CROSSROAD's Right Story: 20) */
    u8 pad[2];
} var_t;

typedef struct {                       /* per music-select context */
    u8 *ctx;                           /* 0 = free */
    u8 *listed;                        /* per slot: bit d = chart (song, diff d) listed in this context */
    u16 cnt[NVF][5];                   /* songs per virtual folder and difficulty (diff 0 for one-list folders) */
    u8 mask[NVF][5];                   /* lamp mask per virtual folder and difficulty, of the charts counted */
    u8 closed[NVF][5];                 /* ... of the folder difficulty's own charts, for a closed folder */
    u8 own[NVF];                       /* bit d = the folder has charts of difficulty d itself */
} pool_t;

enum { RANDOM_NOTES = 1, RANDOM_JUDGE = 2, RANDOM_BEAM = 4 };
#define RANDOM_BEAMS 100u              /* launcher.cfg's `beampack` */
/* skin settings (launcher Skin settings menu); the launcher finds this through vdisc.txt "skin <addr>" */
#include "looks.h"
#define OMNIMIX_RIVAL 0                 /* 1: OMNIMIX has RIVAL and all that shows one again (launcher/modes.h, launcher/rivals.h, rivals.c) */
/* mode select's, in EMPRESS's order; PARTY MODE or STEP UP is a PS2 game's own: to the game BEGINNER with other words and another flow */
enum { MODE_STANDARD, MODE_EXPERT, MODE_CLASS, MODE_BEGINNER, MODE_TUTORIAL, MODE_FREE, MODE_TRAINING, MODE_GALLERY, MODE_STATISTICS, MODE_OPTIONS,
       MODE_CUSTOMIZE, MODE_RIVAL, MODE_SAVE, MODES, MODE_PARTY = MODES };
typedef struct {
    u32 lane_tint;                     /* lane sprites' vertex colour 0x00BBGGRR, 0x80 = 1.0 (draw_hook, songdb.S) */
    u32 note_zoom;                     /* +4  note zoomY % for the game's own note sprites (note_hook) */
    u32 note_zoom_skin;                /* +8  ... for note skin sprites (their own height) */
    u16 skin_first[2];                 /* +12 first note skin sprite in #109 / #146 (0xffff = none) */
    int beam_dy;                       /* +16 keybeam y shift (beam_hook): 256 * (1 - length) */
    u32 frame_pack;                    /* +20 0 original, 1 DJT, 2 8th; P1 wide SP (#69, layout 2); 3 arcade (arcade_frame.c);
                                       * 4.. older arcades' (#67 to #72) */
    struct {u32 tint,zoom,zoom_skin;int beam_dy;u32 beam_zoom,judge,unused,bomb_scale;} field[2]; /* +24, +56 physical fields */
    u32 note_rows;                     /* selected note-art source height */
    struct custom_art_catalog *custom_art; /* +92 catalog, immutable after launch */
    u32 combo_step;                    /* +96 judgement skin combo digit spacing, px, byte n-1 for n digits (combo_step_hook); 0 = 16 */
    u32 remod;                         /* +100 ReMOD patches applied (launcher remod_apply): RM_* */
    u16 cover_fid[2];                  /* +104 launcher Lane cover: its narrow and wide data1 containers, 0 = in-game */
    u32 cover_pack;                    /* +108 ... its id (launcher.cfg coverpack), 0 = in-game */
    struct skin_set *set;              /* +112 the Notes and Judgement choices */
    u32 beam_fid;                      /* +116 lane beams: their data1 container at normal length, 0 = EMPRESS's */
    u32 beam_pack;                     /* +120 ... their id (launcher.cfg beampack), 0 = EMPRESS's */
    u32 frame_file[2][2];              /* +124 frame_pack 3: its containers {offset, sectors}, wide / whole */
    u32 menu_look;                     /* +140 GAME_* whose look the menus have, 0 EMPRESS's (*_menus.py): look_is() */
    u32 lift_classic;                  /* +144 under a lifted judge line: 0 the lane cover, 1 black */
    u32 home_game;                     /* +148 GAME_*: the arcade of menu_look as a PS2 game, with its difficulties, event and customize screen */
    u32 speed_colour;                  /* +152 of the floating hi-speed on an older arcade's frame */
    u32 home_folder;                   /* +156 folder a new game's song select opens (SIRIUS PS2: SIRIUS's), 0 = the closed folders */
    u8 modes[16];                      /* +160 mode select's rows, MODE_*; the last byte: how many (launcher/modes.h) */
    u32 rivals;                        /* +176 0: nothing of them is there (launcher/rivals.h) */
    u32 letters;                       /* +180 GAME_* whose letters and digits the play screen has at its arcade's places; 0: at EMPRESS's */
    u32 random;                        /* +184 OMNIMIX: another one for each song, RANDOM_* (launcher.cfg: `*` for the name, RANDOM_BEAMS for the number) */
    u32 accurate;                      /* +188 ACCURACY MODE: what it takes away, AC_*; 0 = off */
} skin_t;

/* The Notes and Judgement choices, prepared by the launcher and switched by it (every boot) and by CUSTOMIZE PLAY
 * SCENE. Choice 0 is the game's own; a choice whose files are 0 was not prepared. Handles are container << 16 | sprite. */
/* layouts (play object +0) an imported frame is for: P1 wide SP; the older arcades have one for each */
#define FRAME_FITS(pack,layout) ((pack)==1||(pack)==2?(layout)==2:(pack)>3)
#define SKIN_ENTRIES 0x239c80u         /* data1 entries {id, offset, sectors, ?} */
#define SKIN_JUDGE_CONT 183
#define SKIN_JUDGE_TAB 0x281b90u       /* {handle, ?} x SKIN_JUDGE_ENTRIES */
#define SKIN_JUDGE_ENTRIES 50
#define SKIN_JUDGE_SPRITES 47
#define SKIN_JUDGE_PLACE 0x282060u     /* s16 x 12: GREAT word, GOOD word, first digit, by digit count */
static const u32 skin_note_cont[2] = { 109, 146 }, skin_note_tab[2] = { 0x25f330u, 0x25f360u };    /* narrow, wide lanes */
typedef struct { char name[28], dir[16]; u32 rows, file[2][2], hand[2][4]; } note_choice_t;       /* by lane width */
typedef struct { char name[28], dir[16]; u32 step; short place[12]; u32 file[2], hand[SKIN_JUDGE_SPRITES]; } judge_choice_t;
struct skin_set {
    u32 notes, judges, note, judge;    /* choices of each, and the one in use */
    note_choice_t *n;
    judge_choice_t *j;
    u32 judge_tab[SKIN_JUDGE_ENTRIES]; /* the game's own handles */
};
#ifndef SKIN_PAD
#define SKIN_PAD() ((void)0)           /* the runtime pads short loops (LOOP_PAD) */
#endif
static inline u32 *skin_word(u32 at) { return (u32 *)(unsigned long)at; }
static inline int skin_note_ready(const struct skin_set *t, u32 k) { return !k || t->n[k].file[0][1] || t->n[k].file[1][1]; }
static inline int skin_judge_ready(const struct skin_set *t, u32 k) { return !k || t->j[k].file[1]; }
/* the note containers' files: the next play scene loads choice k's (the game's where a width has none) */
static inline void skin_note_files(const struct skin_set *t, u32 k)
{
    for (u32 w = 0; w < 2; w++) {
        const u32 *file = t->n[t->n[k].file[w][1] ? k : 0].file[w];
        u32 *entry = skin_word(SKIN_ENTRIES + skin_note_cont[w] * 16);
        entry[1] = file[0]; entry[2] = file[1]; SKIN_PAD();
    }
}
/* ... and the sprites drawn from them */
static inline void skin_note_sprites(skin_t *s, u32 k)
{
    struct skin_set *t = s->set;
    for (u32 w = 0; w < 2; w++) {
        u32 own = !k || !t->n[k].file[w][1];
        const u32 *hand = t->n[own ? 0 : k].hand[w];
        for (u32 i = 0; i < 4; i++) { skin_word(skin_note_tab[w])[i] = hand[i]; SKIN_PAD(); }
        s->skin_first[w] = own ? 0xffff : (u16)hand[0];
    }
    s->note_rows = t->n[k].rows; t->note = k;
}
static inline void skin_judge_file(const struct skin_set *t, u32 k)
{
    u32 *entry = skin_word(SKIN_ENTRIES + SKIN_JUDGE_CONT * 16);
    entry[1] = t->j[k].file[0]; entry[2] = t->j[k].file[1];
}
static inline void skin_judge_sprites(skin_t *s, u32 k)
{
    struct skin_set *t = s->set;
    const judge_choice_t *j = &t->j[k];
    for (u32 i = 0; i < SKIN_JUDGE_ENTRIES; i++) {
        u32 v = t->judge_tab[i];
        if (k && v >> 16 == SKIN_JUDGE_CONT && (v & 0xffff) < SKIN_JUDGE_SPRITES) v = j->hand[v & 0xffff];
        *skin_word(SKIN_JUDGE_TAB + i * 8) = v; SKIN_PAD();
    }
    for (u32 i = 0; i < 12; i++) { ((short *)skin_word(SKIN_JUDGE_PLACE))[i] = j->place[i]; SKIN_PAD(); }
    s->combo_step = j->step; t->judge = k;
}
/* skin.remod: ReMOD on, its sections that replace MEGAMIX features, and the shared sprite tint word (0xff000) */
#define RM_ON 1u
#define RM_LIFT 2u
#define RM_DETAIL 4u        /* FAST/SLOW, ghost score position, FLOATING hi-speed, display area */
#define RM_RRAN 8u
#define RM_EXHARD 16u
#define RM_ASSIST 32u
#define RM_DJLEVEL 64u
#define RM_TINT 128u
/* ACCURACY MODE: the PS2 version that the arcade never had: EMPRESS CS with what that arcade brought, and no more. skin.accurate has what goes (launcher/home.h): sections of ReMOD,
 * which are not applied then, so that RM_ACTIVE is 0 for them, and things of ours, for which the runtime asks gone(). */
#define AC_REMOD (RM_DETAIL | RM_RRAN | RM_EXHARD | RM_ASSIST)
#define AC_NOTES 256u       /* CUSTOMIZE's row of notes */
#define AC_LANE 512u        /* lane brightness and beam length */
#define AC_COUNTS 1024u     /* FAST and SLOW on the result */
#define RM_EXH_FOLDER 58   /* ReMOD's EX-HARD CLEAR folder: its 59 is MEGAMIX's CUSTOM; 58 is the game's last unused id */

typedef struct {
    u32 magic;                         /* 'SNGD' */
    u32 n_new;                         /* added songs (slots) */
    u8 *recs;                          /* n_new * 0x134 songlist records */
    u8 *saves;                         /* NSAVE * 20 * 0x1c dummy save records (style 0-3 x diff 0-4) per alias */
    u32 *fid_tab;                      /* added files, fid 1062..: {offset from BM2DX16C.DAT, size} */
    u32 custom_n;                      /* songs in the CUSTOM folder */
    u8 present[FIRST];                 /* +24  EMPRESS ids 0..103: 1 = song folder present */
    u8 emp_fold[FIRST];                /* +128 EMPRESS id -> our folder index (id - FOLD0), NOFOLD = game folders */
    u8 next[256];                      /* +232 folder menu order: id -> next id, 0xff = end */
    u8 fold_n[NFOLD];                  /* +488 songs per folder (shown if > 0; counts stop at 255) */
    u8 pad[3];                         /* slot_of at +536 (songdb.S O_SLOT) */
    u16 slot_of[256];                  /* +536 alias id -> slot, NOSLOT = unbound */
    u8 *slot_fold;                     /* +1020 slot -> our folder index */
    u8 *alias_of;                      /* +1024 slot -> alias id, 0 = unbound */
    u32 clock, stamp[256];             /* alias LRU: stamp = clock of the folder open that last used it */
    pool_t pools[NPOOL];
    u32 spr_lba;                       /* sprite bank (.spr files back to back) at this virtual LBA */
    u32 *spr_off;                      /* per slot x NSPR: byte offset of its .spr in the bank, ~0 = none */
    spr_cache_t spr[NSPR];
    u16 *var_main;                     /* per slot: NOSLOT, or the slot this one is a variant of */
    u32 nvar;
    var_t vars[MAXVAR];
    /* v1 persistent chart identity. Index/alias/slot numbers are transient.
     * Row = native id, or FIRST+added slot; ten columns SP N/H/A/B/X, DP N/H/A/B/X.
     * IDs are sixteen canonical bytes, independent of native byte order. */
    u32 identity_version, identity_count;
    u16 *chart_index;                  /* (FIRST+n_new)*10, NOSLOT = no chart */
    u8 *chart_ids;                     /* identity_count*16 bytes */
    u32 sort_version;                   /* 1 = complete per-row alphabetical ranks */
    u16 *sort_rank;                     /* FIRST+n_new; independent of scores/source priority */
    /* records off the block (docs/omnimix-capacity.md step 3). recs above is a cache of full records per alias:
     * (alias - FIRST) * 0x134 for aliases 104..255, holding the record of slot rec_key[alias - FIRST]; the full
     * records of all slots are a file of n_new * 0x134 bytes at virtual LBA rec_lba, read through rec_buf when an
     * alias is asked for one it does not hold. Music select reads everything else from the summaries. */
    u32 rec_version;                    /* REC_VERSION */
    u32 rec_lba;
    u8 *summary;                        /* n_new * SUMMARY_BYTES */
    u16 *rec_key;                       /* NSAVE: slot each alias's cached record is of, NOSLOT = none */
    u8 *rec_buf;                        /* REC_BUF bytes: records of slots rec_buf_first.. */
    /* chart identities off the block (docs/omnimix-capacity.md step 5): with chart_ids 0, the identity_count * 16
     * bytes are a file at virtual LBA chart_ids_lba; chart_identity_row reads one 16-byte id per lookup, a save
     * (ps_collect) reads them all into the heap for its duration (ids_acquire / ids_release) */
    u32 chart_ids_lba;
    /* song wheel previews (tools/release/previews.py, song_preview.c): per row (native id, or FIRST + added slot)
     * the clip's sector in the game's file table numbering (0 = none) and its sectors */
    u32 preview_version;                /* PREVIEW_VERSION */
    u32 *preview;                       /* (FIRST + n_new) * 2: start sector, sectors | play frames << 16 */
    /* charts that start at another BPM than their song's record says (tools/release/start_bpm.py) */
    u32 start_bpm_n;
    u32 *start_bpm;                     /* START_BPM_KEY(row, chart index as in chart_index) | BPM */
    u32 *chart_notes;                   /* per row, 2 bits a chart (chart_index order): 0 none, 1 CN, 2 HCN, 3 MSS */
    u32 badge[5];                       /* their sprites on song select (launcher badges.h); 4 = "EX-" for a title */
    u32 all_charts;                     /* folders show songs without the selected difficulty too (song_mixed.c) */
    struct courses *courses;            /* SIRIUS's own (courses.c), 0 = EMPRESS's */
    u32 demo_n;
    u16 *demo;                          /* SIRIUS's songs for the title screen's demo, in their order: SONG_KEY + slot (title_demo.c) */
    struct event *event;                /* SIRIUS's, for STANDARD (event.c), 0 = EMPRESS's */
    u32 logo;                           /* song select's sprite before the styles' logos (launcher/logos.h), 0 = none */
    u32 won_row;                        /* .. and before the light in the row of a song that was won, 0 = none */
    u8 *logo_of;                        /* per row (EMPRESS id, or FIRST + slot): the number of its logo, 0 = none */
    u32 *title_marks;                   /* the build and a beta Builder's mark on the title screen (launcher/title_marks.h), 0 = none */
    u8 *style_of;                       /* per row as logo_of: the song's style in their order, INFINITAS last, 0 = not known (launcher/logos.h) */
    u32 style_sort;                     /* song select has the pictures for SORT BY STYLE (style_sort.c) */
} sdb_t;

/* CLASS MODE: [SP, DP][7th kyu .. 10th dan, kaiden][stage]; EXPERT: [course][stage]. Their results are objects like the
 * game's (at 0x7945c4 and 0x7945c8), which the launcher gives to all but its LOAD and SAVE. */
#define COURSE_DAN (2 * 18 * 4)
#define COURSE_EXPERT (10 * 5)
#define COURSE_MADE (6 * 5)              /* .. then the player's own */
#define COURSE_CELL 21                  /* bytes of an object in a record of the profile (save_runtime.c) */
#define COURSE_CELLS(kind) ((kind) == 6 ? 3u : (kind) == 5 ? 10u : (kind) == 4 ? 15u : (kind) == 3 ? 7u : (kind) == 2 ? 2u : (kind) ? 1012u : 224u)     /* 2, 4 to 6: struct event's; 3: struct made_course */
#define COURSE_KINDS 7
#define COURSE_BYTES(kind) (4 + COURSE_CELLS(kind) * COURSE_CELL)
#define COURSE_GRADE 0x1254             /* CLASS MODE's: the highest rank for SP, DP (u8), in the game's a field of the player's */
/* one of the player's own as it is saved: its songs by the arcade's numbers, which are the same whatever else is installed */
struct made_course {
    u8 name[8];                         /* all 0 = never edited */
    struct { u8 number[2], charts; } song[5];       /* charts: SP | DP << 4 */
};
struct courses {
    u16 song[COURSE_DAN + COURSE_EXPERT + COURSE_MADE];     /* EMPRESS id, or SONG_KEY + slot; NOSLOT = none: a course is all there or not at all */
    u8 chart[COURSE_DAN];
    u32 row[18];                        /* CLASS SELECT's row of each rank */
    u32 ready;                          /* the results are of this profile */
    u8 *results[2];
    u32 own;                            /* the player's own courses as the game has them: made of EMPRESS's songs, so only where those are */
    u16 *number;                        /* .. or of any added song (SIRIUS as a PS2 game): the arcade's number of each, 0 = none */
    u32 made_row[6];                    /* their rows in EXPERT */
    u8 made[COURSE_BYTES(3)] __attribute__((aligned(4)));   /* struct made_course from +4 on, kept in the profile */
};

/* event.c: the songs and frames of PARALLEL ROTATION and of the event before it */
#define EVENT_SONGS 24                  /* four a folder: IIDX RED, HAPPY SKY, DistorteD, GOLD, DJ TROOPERS, the fourth secret; the last; the first event's two; the next version's */
#define HOME_SONGS 11                   /* SIRIUS PS2's home version songs, in event.c's order of HOME_* */
#define EVENT_FRAMES 6                  /* those five, and the last song's */
#define EVENT_FRAME_FILES 6
#define EMPRESS_FILES 10
#define EVENT_SCENE 461
#define REWARDS 9                       /* CUSTOMIZE's that a song opens: five lane covers, four select musics */
#define REWARD_COVERS 5
#define NARRATOR_SONGS 2                /* the other arcades' narrators that a song opens (prizes.c) */
#define POPUPS (HOME_SONGS + EVENT_SONGS + 6 + REWARDS)
#define RESULT_SCENE 0x2ab500           /* popup.c: the scenes whose end waits, by their method tables: a stage's results, the game's and a class's */
#define TOTAL_SCENE 0x2ab470
#define CLASS_SCENE 0x2aac00
#define RESORT_FRAME_PACK 11            /* .. the first of Resort Anthem's and of Lincle's: launcher/main.c FRAME_DIR */
#define LINCLE_FRAME_PACK 15
#define EVENT_FRAME_PACK 4              /* a skin.frame_pack that stands for any of the older arcades' */
#define GALLERY_PLACES 50               /* of SIRIUS PS2's gallery (gallery.c) */
#define GALLERY_OWN 40                  /* of EMPRESS's */
#define GALLERY_FILES 18                /* its pictures that no result has; */
#define BEHIND_FILES 4                  /* the arcades' pictures behind a result that reached a stage more */
#define LINCLE_FILES 44                 /* Lincle's */
#define GALLERY_FIRST 0xe7              /* containers: of EMPRESS's first picture; of results' three characters, SP ranks and DP dans */
#define GALLERY_CHARACTERS 4
#define GALLERY_SP_RANKS 31
#define GALLERY_DP_DANS 55
#define PARTY_EVENTS 6
#define PARTY_SONGS 40                  /* most in an event's list */
#define PARTY_STAGES 3
#define PARTY_FILES (2 + 2 * PARTY_EVENTS)
#define PARTY_EXTRAS 10                 /* its two extra songs; STORY's, by level: after chapter 2, after chapter 3 */
#define STORY_TALES 18                  /* STORY's stages in a level (story.c), each with a story before it and one after */
#define STORY_PUZZLES 15
#define STORY_FILES (1 + STORY_PUZZLES + 2 * STORY_TALES)       /* the choice, the puzzles, the stories */
#define STORY_SONGS 20
#define STORY_LISTS 90                  /* five levels of these */
#define STORY_BYTES (15 * 21)           /* that it keeps */
#define STEPUP_LISTS 60                 /* STEP UP's: five levels of twelve months */
#define STEPUP_FILES 3                  /* its choice, its result, the road behind song select */
enum { MODE_STORY = 1, MODE_STEPUP };   /* what stands in PARTY MODE's place: Resort Anthem's (story.c), Lincle's (stepup.c) */
#define PARTY_MUSIC 13                  /* the choice, the stories' first five, the result, STORY's other six */
#define PARTY_RESULT_MUSIC 6
struct party_song { u16 key; u8 chart, unused; };   /* SONG_KEY + slot, NOSLOT = none */
struct party {                          /* party.c */
    struct party_song *song, extra[PARTY_EXTRAS];
    u32 songs, story_mode;              /* of `song`, an event; MODE_* */
    int event, stage, story, won;       /* the story is told; the event was won just now */
    int played[PARTY_STAGES];           /* its songs, SONG_KEY + slot */
    u32 fans[PARTY_STAGES + 1];         /* that each song brought, the extra one last */
    u32 notes, before;                  /* of the three songs; the fans that the player had */
    u32 file[STORY_FILES][2];           /* party_screens.c's or story_screens.c's pictures, 0 = there is no PARTY MODE */
    u32 select[STORY_TALES][2];         /* song select's container 303 for each event, or for each of STORY's stages */
    u32 result[2];                      /* party_flow.c: a song's result, container 2's in SKIN_ENTRIES */
    u32 music[PARTY_MUSIC][3];          /* party_screens.c: as in the game's table of sounds; 0 = the menus' */
    u32 effects[1 + 2 * STORY_TALES][3];        /* story_screens.c: banks for the puzzles and each story, as `music` */
    u32 frame[2][2], stage_file[PARTY_EVENTS][2];   /* party_play.c: the frame for 1P and 2P, the events' stages with their characters */
};
#define KINGDOM_FILES 33                /* BOSS SELECT, the maps, the results of both, their seven places each, these during a song */
#define KINGDOM_STAGES 5                /* songs of a game: three, the EXTRA STAGE, one more */
struct kingdom {                        /* kingdom.c: LINCLE KINGDOM of Lincle's PS2 game */
    struct kingdom_song { u8 version, genre, artist, length, first, last; } *of;        /* per slot: what the arcade's conditions ask; groups from 1, 0 = none; of its title, the letters small */
    u32 file[KINGDOM_FILES][2];         /* the pictures of kingdom_screens.c, 0 = they are not there */
    u8 state[COURSE_BYTES(5)] __attribute__((aligned(4)));      /* kept in the profile like a course's results */
};
#define QPRO_KINDS 5                    /* head, hair, face, hand, body */
#define QPRO_PLACES 223
#define QPRO_FIGURES 2
#define QPRO_STARS 3
#define SHOP_PLACES 109                 /* of CUSTOMIZE's choices that Lincle's shop has, with the first ones that are free */
struct qpro_kept { u8 won[(QPRO_PLACES + 7) / 8], wears[QPRO_FIGURES][QPRO_KINDS], song, shop, unused[2], goods[(SHOP_PLACES + 7) / 8]; };     /* a bit a place; the players' parts; the song of an outfit is open; shop_opens was here; what was bought for CUSTOMIZE */
struct qpro {                           /* qpro.c: the players' figures in Lincle's PS2 game */
    u32 parts, file[QPRO_FIGURES][2], dellar[2], screen[2], shop[2], views;        /* the sector of the file with all parts; the empty sheets of one and of two figures; DELLAR's digits; qpro_screen.c's; the digits and a large picture's sheet; the sector of these pictures, 0 = CUSTOMIZE's choices are not for sale */
    u16 song, star[QPRO_STARS];         /* that an outfit opens; that the shop asks for: SONG_KEY + slot, NOSLOT = not installed */
    u8 there[(QPRO_PLACES + 7) / 8];    /* the parts that have pictures */
    u8 state[COURSE_BYTES(6)] __attribute__((aligned(4)));      /* kept in the profile like a course's results */
};
#define LINCLE_COMBOS 9
#define NOTE_KINDS 12
struct event {
    u32 rotation;                       /* the extra stages' events and the songs to win: a PS2 game of an arcade only; the rest also OMNIMIX's SIRIUS menus */
    u16 song[EVENT_SONGS];              /* SONG_KEY + slot, NOSLOT = not installed */
    u16 home[HOME_SONGS];
    u16 stage[3];                       /* the songs of the three stages */
    u8 *version;                        /* per slot: the arcade it is from, 1..17; 0 = unknown */
    u32 open;                           /* launcher.cfg `eventsongs open`: all songs are in the folders from the start */
    u32 frame[EVENT_FRAMES][EVENT_FRAME_FILES][2];  /* {offset, sectors} as in SKIN_ENTRIES, 0 = not there */
    u32 select[EVENT_FRAMES][2];        /* song select's container 303 inside its folders, and for the first event */
    u32 gate[EVENT_FRAMES - 1][2];      /* and for an extra stage with one of them in the list */
    u32 scene[2];                       /* the 3D background there (container EVENT_SCENE) */
    u32 music[EVENT_FRAMES + 1][3];     /* the lists' music in those of `select`, and COURSE SELECT's: as in the game's table of sounds; 0 = its own */
    u32 decide[EVENT_FRAMES];           /* the sound of a chosen song in them */
    u32 credits;                        /* the arcade's are in place of EMPRESS's staff roll (credits.c) */
    u32 empress[EMPRESS_FILES][2];      /* EMPRESS's frame, a choice of CUSTOMIZE, its score graph's panels, and the lettering for it (container 183) */
    u32 popup[POPUPS][2];               /* what is shown when something was won: the home version songs, the others, the frames (Resort Anthem and Lincle: the narrators, the frames), PARTY MODE's song, the rewards; 0 = nothing */
    u32 gallery[LINCLE_FILES][2];      /* the gallery's pictures, 0 = it stays EMPRESS's */
    struct party party;
    int folder, next;                   /* of the extra stage; the song of the one after it; -1 = none */
    u8 state[COURSE_BYTES(2)] __attribute__((aligned(4)));  /* kept in the profile like a course's results */
    u8 story[COURSE_BYTES(4)] __attribute__((aligned(4)));  /* the same: STORY's */
    u32 combo[LINCLE_COMBOS][2][2];     /* Lincle's other FULL COMBOs (custom_choices.c): containers 109 and 146 with each */
    u16 note_first[2], choice_art, choice_text;        /* the other kinds of notes in 109 and 146, 0 = none; CUSTOMIZE's pictures and sentences of its added rows in 453, */
    u16 length_art, length_text;        /* and of BEAM LENGTH */
    u16 reward[REWARDS];                /* the songs for them */
    u32 musics;                         /* CUSTOMIZE has the arcade's select musics */
    u16 preview;                        /* the next version's song that is there from the start (event.c), NOSLOT = not installed */
    struct kingdom *kingdom;            /* 0 = none */
    struct qpro *qpro;                  /* the same */
    u16 narrator[NARRATOR_SONGS];
    u32 behind[BEHIND_FILES][2];        /* behind the result that reached a stage more (stage_result.c, BEHIND_*); 0 = not there */
    u32 accurate[2][2];                 /* container 2, the result, and party.result without FAST and SLOW, for ACCURACY MODE; 0 = not there */
};

#define rotation_on() (sdb.event && sdb.event->rotation)

#define SOUND_FILES ((u32 (*)[3])0x23c2f0)          /* the game's: {sector, sectors, bytes} */
#define LIST_FILE 44                    /* the lists' music */
#define MENU_FILE 48                    /* the menus'; a screen that loads with this number has it */
#define FLOW_LIST 0x13                  /* STANDARD's scene of song select */
#define hard_option(player) (*(s32 *)(0x7a32c0 + (player) * 0x2c) != 0)      /* of the song played: HARD, HAZARD, ReMOD's EX-HARD */

#define PREVIEW_VERSION 2
#define SLOT_SHIFT 89                  /* song select's difficulty gems: left by one for LEGGENDARIA, and clear of the wheel's badges */
#define START_BPM_KEY(row, chart) ((u32)(row) << 14 | (u32)(chart) << 10)

#define REC_VERSION 1
#define REC_GROUP 53
#define REC_BUF (REC_GROUP * 0x134)            /* 16,324 bytes: 53 records per read */
/* per-slot summary: everything music select reads from an added song's record while it is not bound
 * (song_window.c, songdb.c in_vf, song_resources.c imports, the PROBE record for chart_listed) */
#define SUMMARY_BYTES 20
#define SUM_LEVELS 0                    /* 10: record +0x4a..+0x53 */
#define SUM_TITLE 10                    /* record +0 (A-Z groups) */
#define SUM_BPM 12                      /* s16 x2: record +0x42, +0x44 */
#define SUM_CHARTS 16                   /* u16: bit i = chart file id word +0xc0 + 4i is not zero */

const u8 *chart_identity(int song, int dp, int diff);
const u8 *chart_identity_row(int row, int dp, int diff);
u32 song_height(const u8 *song, u32 n);                         /* save_compact.c: a cover's height in this song, 0 = none kept */
void song_height_keep(const u8 *song, u32 n, u32 height);
int ids_available(void);
void ids_acquire(void);
void ids_release(void);

#endif
