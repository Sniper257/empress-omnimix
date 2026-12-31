#ifndef MM_CUSTOM_ART_H
#define MM_CUSTOM_ART_H
/* Launcher-owned immutable catalog. IDs are pack identities, never row numbers.
 * One selected pack per owner/type is loaded by the ordinary PLAY worker. */
#define CUSTOM_ART_VERSION 4u
#define CUSTOM_ART_MAX 63u      /* explosion ids (kind 1): the customize menu stores them */
#define HOLD_ART_ID 63u         /* kind 0: the light of held notes (explosion_packs.py), not a choice */
#define CUSTOM_COVER_MAX 511u   /* lane cover ids, wide (kind 2) and narrow (3): the launcher's Lane cover setting */
#define LANE_BEAM_KIND 4u       /* lane beams: animations turntable, white key, blue key, for both lane widths */
#define TURNTABLE_KIND 5u        /* sirius_items.py: 48 pictures of a turn for narrow lanes, then 48 for wide ones */
#define CUSTOM_ART_KINDS 6u
#define SIRIUS_ART_ID 62u       /* the SIRIUS arcade's explosion (kind 1) and turntable */
#define SIRIUS_COVER_ID 500u    /* its first new lane cover (kinds 2, 3) */
/* CUSTOMIZE as SIRIUS PS2: the arcade's own after EMPRESS's choices, but its seven frames first; RANDOM is last
 * (sirius_customize.py) */
#define SIRIUS_FRAME_EMPRESS 7u  /* EMPRESS's own, then its pop'n one */
#define SIRIUS_FRAME_RANDOM 9u
#define SIRIUS_COVER 36u
#define SIRIUS_COVERS 6u
#define SIRIUS_COVER_RANDOM (SIRIUS_COVER + SIRIUS_COVERS)
#define SIRIUS_MUSIC_EMPRESS 5u         /* select music: the arcade's own, its four artists', EMPRESS's */
#define SIRIUS_MUSIC_RANDOM 6u
#define SIRIUS_TURNTABLE 9u
#define SIRIUS_TURNTABLE_RANDOM 10u
#define SIRIUS_EXPLOSION 9u
#define SIRIUS_EXPLOSION_RANDOM 10u     /* and S-RANDOM */
#define CUSTOM_BOMB_BASE 32u
struct custom_art_pack {unsigned id,fid,frames;short x,y;char name[28];};
struct custom_art_catalog {unsigned version,count[CUSTOM_ART_KINDS];struct custom_art_pack packs[];};
_Static_assert(sizeof(struct custom_art_pack)==44 && __builtin_offsetof(struct custom_art_catalog,packs)==28,"custom artwork catalog4 layout");
#endif
