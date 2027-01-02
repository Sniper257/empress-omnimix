#ifndef MM_CUSTOM_ART_H
#define MM_CUSTOM_ART_H
/* Launcher-owned immutable catalog. IDs are pack identities, never row numbers.
 * One selected pack per owner/type is loaded by the ordinary PLAY worker. */
#define CUSTOM_ART_VERSION 5u
#define CUSTOM_ART_MAX 63u      /* explosion ids (kind 1): the customize menu stores them */
#define HOLD_ART_ID 63u         /* kind 0: the light of held notes (explosion_packs.py), not a choice */
#define COVER_RANDOM 36u         /* of an owner's lane cover: one of all */
#define CUSTOM_COVER_MAX 511u   /* lane cover ids, wide (kind 2) and narrow (3): the launcher's Lane cover setting */
#define LANE_BEAM_KIND 4u       /* lane beams: animations turntable, white key, blue key, for both lane widths */
#define TURNTABLE_KIND 5u        /* sirius_items.py: 48 pictures of a turn for narrow lanes, then 48 for wide ones */
#define LANE_BEAM_SHORT_KIND 6u /* the same beams at the arcade's two shorter lengths, by the same ids */
#define LANE_BEAM_VERY_SHORT_KIND 7u
#define CHOICE_PAGE_KIND 8u     /* OMNIMIX's CUSTOMIZE (release/choice_art.py, choice_list.c): the small pictures of its rows by pages, */
#define CHOICE_VIEW_KIND 9u     /* and what the lanes beside them show */
#define CHOICE_STEP 100u        /* numbers of a row's pages, of a kind's views */
#define CHOICE_LENGTHS 499u     /* the keybeams at their three lengths */
#define CHOICE_LOOKS 501u       /* the rows' names and sentences, for each look */
#define CUSTOM_ART_KINDS 10u
#define SIRIUS_ART_ID 62u       /* the SIRIUS arcade's explosion (kind 1) and turntable */
#define SIRIUS_COVER_ID 500u    /* its first new lane cover (kinds 2, 3) */
#define RESORT_ART_ID 60u       /* the Resort Anthem arcade's two explosions and turntables, each a number (resort_items.py) */
#define RESORT_COVER_ID 490u
#define LINCLE_ART_ID 57u       /* the Lincle arcade's three of each (lincle_customize.py) */
#define LINCLE_COVER_ID 472u
/* CUSTOMIZE in the PS2 game of an arcade (skin.home_game): the arcade's own after EMPRESS's choices, but its frames first; RANDOM is
 * last (sirius_customize.py, resort_customize.py, lincle_customize.py) */
#define OWN(game,sirius,resort,lincle) ((game)==GAME_LINCLE?(lincle):(game)==GAME_RESORT?(resort):(sirius))
#define OWN_ART_ID(game) OWN(game,SIRIUS_ART_ID,RESORT_ART_ID,LINCLE_ART_ID)
#define OWN_COVER_ID(game) OWN(game,SIRIUS_COVER_ID,RESORT_COVER_ID,LINCLE_COVER_ID)
#define OWN_FRAMES(game) OWN(game,7u,4u,3u)            /* then EMPRESS's own, and with SIRIUS's its pop'n one */
#define OWN_FRAME_RANDOM(game) OWN(game,9u,5u,4u)
#define OWN_COVER 36u
#define OWN_COVERS(game) OWN(game,6u,6u,14u)       /* Resort Anthem and Lincle have four more in place of pictures of EMPRESS's (COVERS_IN_PLACE) */
#define OWN_COVER_RANDOM(game) (OWN_COVER + OWN_COVERS(game))
#define COVERS_IN_PLACE { 14, 25, 34, 35 }
#define OWN_TURNTABLE 9u
#define OWN_TURNTABLES(game) OWN(game,1u,2u,3u)
#define OWN_TURNTABLE_RANDOM(game) (OWN_TURNTABLE + OWN_TURNTABLES(game))
#define OWN_EXPLOSION 9u
#define OWN_EXPLOSIONS(game) OWN(game,1u,2u,3u)
#define OWN_EXPLOSION_RANDOM(game) (OWN_EXPLOSION + OWN_EXPLOSIONS(game))   /* and S-RANDOM */
#define SIRIUS_MUSIC_EMPRESS 5u         /* select music in SIRIUS: the arcade's own, its four artists', EMPRESS's */
#define SIRIUS_MUSIC_RANDOM 6u
#define OWN_MUSICS(game) OWN(game,0u,9u,5u)        /* the row of song select's music: these after the first one (resort_sounds.py, lincle_sounds.py) */
#define CUSTOM_BOMB_BASE 32u
struct custom_art_pack {unsigned id,fid,frames;short x,y;char name[28];};
struct custom_art_catalog {unsigned version,count[CUSTOM_ART_KINDS];struct custom_art_pack packs[];};
_Static_assert(sizeof(struct custom_art_pack)==44 && __builtin_offsetof(struct custom_art_catalog,packs)==44,"custom artwork catalog5 layout");
#endif
