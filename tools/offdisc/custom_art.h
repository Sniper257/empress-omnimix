#ifndef MM_CUSTOM_ART_H
#define MM_CUSTOM_ART_H
/* Launcher-owned immutable catalog. IDs are pack identities, never row numbers.
 * One selected pack per owner/type is loaded by the ordinary PLAY worker. */
#define CUSTOM_ART_VERSION 3u
#define CUSTOM_ART_MAX 63u      /* explosion ids (kind 1): the customize menu stores them */
#define HOLD_ART_ID 63u         /* kind 0: the light of held notes (explosion_packs.py), not a choice */
#define CUSTOM_COVER_MAX 511u   /* lane cover ids, wide (kind 2) and narrow (3): the launcher's Lane cover setting */
#define LANE_BEAM_KIND 4u       /* lane beams: animations turntable, white key, blue key, for both lane widths */
#define CUSTOM_ART_KINDS 5u
#define CUSTOM_BOMB_BASE 32u
struct custom_art_pack {unsigned id,fid,frames;short x,y;char name[28];};
struct custom_art_catalog {unsigned version,count[CUSTOM_ART_KINDS];struct custom_art_pack packs[];};
_Static_assert(sizeof(struct custom_art_pack)==44 && __builtin_offsetof(struct custom_art_catalog,packs)==24,"custom artwork catalog3 layout");
#endif
