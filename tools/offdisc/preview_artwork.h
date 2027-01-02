/* Artwork CUSTOMIZE PLAY SCENE loads while its demo plays: one request at a time, taken up between two frames. */
enum {PA_COVER,PA_FRAME,PA_NOTES,PA_JUDGE,PA_BEAM,PA_BOMB,PA_JOBS=PA_BOMB+2};      /* PA_BOMB + player */
enum {PA_IDLE,PA_LOADING,PA_LOADED,PA_FAILED};
struct pv_art_state {
 u32 attached;                                  /* 1: the scene's containers found, 2: not usable */
 u32 want[PA_JOBS],delay[PA_JOBS],serial[PA_JOBS]; /* resolved choice (RANDOM drawn), frames until it loads, changes */
 s32 shown[PA_JOBS];                            /* the choice on screen */
 u32 length;                                    /* the keybeams' on screen: with the kind it makes PA_BEAM's choice */
 u32 owner,sequence,turn,error,finished;
 volatile u32 state;                            /* PA_IDLE.. of the request `owner` made at serial `sequence` */
 u32 slot[PA_JOBS],covers,cover[3];             /* container records: 16 = none; every loaded lane cover's */
 u32 sheet;                                     /* the note skin sheet put into the note container */
 u32 objects[6];                                /* the frame's (preview_frame.c) */
 u32 staged[0x228/4];                           /* the record being loaded, or PN_* of a note skin */
};
