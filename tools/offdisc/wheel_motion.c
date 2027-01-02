/* How the rows of song select move in the looks of Resort Anthem and Lincle. Both arcades have the same wheel (Lincle's bm2dx.dll 1001f8c0 and
 * 10020370 a row, 100238d0 a frame, 10021644 a new difficulty): it starts at the chosen row, each further one comes 2 frames later, in 10
 * frames from 30 px at the right; a step glides 34 px in 12 frames and one meanwhile adds to it. A folder opens and closes at once. */
#define ROW_COMES 10
#define ROW_GLIDES 12
#define ROW_NATIVE 28                   /* the game's rows, and those of the two arcades */
#define ROW_PITCH 34
#define ROW_ANCHOR 217                  /* the chosen row's y in the game */
#define ROWS_STAND 1000
#ifndef WHEEL_MOTION_TEST
#define WHEEL_OPENS ((s32 (*)(u8 *))0x1db740)
#define WHEEL_STANDS ((void (*)(u8 *))0x1dbfe0)
#define LIST_OPENS ((s32 (*)(u8 *))0x21a330)
#define LIST_STANDS ((void (*)(u8 *))0x21b230)
#define LIST_TURNS ((void (*)(u8 *,u32))0x21bf10)     /* its rows make room for a folder's songs */
#define LIST_CLOSES ((void (*)(u8 *,u32))0x21bee0)
#define LIST_SHOWN ((void (*)(u8 *,u32))0x21b970)     /* it stands at once, as when the game comes back to it */
#endif
static const u8 ROW_AWAY[ROW_COMES+1]={30,26,21,17,13,9,6,4,2,1,0};                     /* 30 - 30 sin, as the arcade rounds it */
static const short ROW_GLIDE[ROW_GLIDES+1]={0,134,265,392,512,623,724,812,887,946,989,1015,1024};      /* sin, of 1024 */
static struct {s32 frames,own,from,left,glide,native,song,d;} rows={ROWS_STAND,ROWS_STAND,0,0,0,0,0,0};

static s32 rows_clock(s32 t) {return t<ROWS_STAND?t+1:t;}
static void rows_open(void) {rows.frames=rows.own=rows.from=rows.left=rows.glide=0;}
/* before a list is drawn: frames since the last step and its way, where the game has the list */
static void rows_frame(s32 step,s32 way,s32 y)
{
    rows.frames=rows_clock(rows.frames);rows.own=rows_clock(rows.own);
    if (!step && way) {rows.from=rows.glide+(way>0?ROW_PITCH:-ROW_PITCH);rows.left=ROW_GLIDES;}
    if (rows.left)rows.left--;
    rows.glide=rows.from-rows.from*ROW_GLIDE[ROW_GLIDES-rows.left]/1024;
    rows.native=y-ROW_ANCHOR;
}
/* of a row the game has at y: how far from the chosen one's place it is now */
static s32 row_place(s32 y,s32 *from_chosen)
{
    s32 at=y-ROW_ANCHOR-rows.native,k=(at<0?at-ROW_NATIVE/2:at+ROW_NATIVE/2)/ROW_NATIVE;
    *from_chosen=k<0?-k:k;
    return k*ROW_PITCH+(at-k*ROW_NATIVE)*ROW_PITCH/ROW_NATIVE+rows.glide;
}
static s32 row_step(s32 t,s32 *level)
{
    *level=*level*(t+4)/10;
    return ROW_AWAY[t<0?0:t>ROW_COMES?ROW_COMES:t];
}
/* how far to the right of its place a row still is, and its opacity; the list of folders comes as one */
static __attribute__((noinline)) s32 row_comes(s32 from_chosen,s32 folders,s32 *level)
{
    s32 t=rows.frames-(folders?0:2*from_chosen),away;
    away=row_step(t<0?0:t>ROW_COMES?ROW_COMES:t,level);
    if (folders || !from_chosen)away+=row_step(rows.own,level);
    if (*level>100)*level=100;
    return away;
}

static s32 wheel_ours(const u8 *wheel) {return look_later() && wheel==SELECT_WHEEL;}
/* 0x1db678, the wheel of a folder's songs; its chosen row shakes and flickers in the game's first frames, in no arcade's */
#define WHEEL_QUIET 17
void wheel_stands(u8 *wheel)
{
    if (wheel_ours(wheel)) {
        s32 song=(s8)wheel[I32(wheel+0x5f0)],d=I32(wheel+0x5dc);
        rows_frame(I32(wheel+0xe00),I32(wheel+0xe14),I32(wheel+0x618));
        if (song==rows.song && d!=rows.d) *(WHEEL_MIXED?&rows.own:&rows.frames)=1;
        rows.song=song;rows.d=d;
        if (I32(wheel+0x608)<WHEEL_QUIET)I32(wheel+0x608)=WHEEL_QUIET;
    }
    WHEEL_STANDS(wheel);
}
/* 0x1db564: it stands from the first frame, without the light the game has on every row that comes. Returns whether it is open */
s32 wheel_opens(u8 *wheel)
{
    if (!wheel_ours(wheel))return WHEEL_OPENS(wheel);
    if (!I32(wheel+0xe04))rows_open();
    I32(wheel+0x604)=1;
    wheel_stands(wheel);
    I32(wheel+0x604)=0;
    return I32(wheel+0xe04)>=I32(wheel+0xe10);
}
/* 0x21a248, the list of folders */
void folders_stand(u8 *list)
{
    if (look_later())rows_frame(I32(list+0x144),I32(list+0x154),I32(list+0x70));
    LIST_STANDS(list);
}
/* 0x21a13c */
s32 folders_open(u8 *list)
{
    if (!look_later())return LIST_OPENS(list);
    if (!I32(list+0x158))rows_open();
    folders_stand(list);
    return I32(list+0x158)>=60;
}
/* a folder is opened: the last frame of the game's own way there; or closed */
#define LIST_FRAMES 9
void folders_turn(u8 *list,u32 way)
{
    LIST_TURNS(list,way);
    if (look_later()) {I32(list+0x148)=-56;I32(list+0x14c)=485;I32(list+0x158)=LIST_FRAMES;}
}
void folders_close(u8 *list,u32 way)
{
    if (look_later())LIST_SHOWN(list,way);
    else LIST_CLOSES(list,way);
}
