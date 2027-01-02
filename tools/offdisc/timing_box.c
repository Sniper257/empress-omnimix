/* FAST and SLOW beside the judgement, the arcades' 判定タイミング表示: OFF, TYPE A, B, C. In START's window on song select SELECT
 * pressed twice steps through them. The third of the boxes at the window's foot says so and what is chosen (sirius_boxes.py);
 * SELECT pressed once does what it did, as soon as a second press can no longer come. */
#ifndef OPTION_KEYS_TEST
#include "menu_settings.h"
extern struct mm_control menu_control;
static void fh_store(u32 *p,u32 v);      /* saved with the settings */
#define TB_PAD(s) ((u8 *)(0x724b80u+(s)*0x1c0u))                                            /* what the game read of a controller */
static u32 tb_clock(void) { u32 n;__asm__ volatile("mfc0 %0,$9":"=r"(n));return n; }
#define tb_store(at,value) fh_store(at,value)
#define tb_types menu_control.options.type
#endif
#define TB_PRESSED 0x169                /* SELECT, in that read alone */
#define TB_SECOND 294912000u            /* of tb_clock */
#define TB_TWICE (TB_SECOND/60*14)      /* from one press to the next */
#define TB_BYTE 0x36                    /* of a player's options of a play style: where ReMOD has it, whose page shows it too; the save keeps it */
#define TB_BOX (ARCADE_WINDOW?OK_BOXES:0x1290000u+78)                                       /* the box, the same for two players, the light of its button */
#define TB_PLATE (0x1290000u+42)        /* TYPE A ON, B, C: the ghost score's */
#define TB_BOX_WIDE 177
#define TB_BOXED OK_WINDOWS[0x1c]       /* the game has boxes there */
#define TB_CYCLE 120                    /* frames: the light comes twice, as a second press has to, then rests */
#define TB_FLASH 6

static u32 tb_most(void) { return RM_ACTIVE(RM_DETAIL)?2:3; }                               /* ReMOD draws no TYPE C */
static u8 *tb_kept(u32 s) { return (u8 *)(ok_block()+s*OK_WORDS)+TB_BYTE; }
static u32 timing_type(u32 s)
{
    u32 v=RM_ACTIVE(RM_ON)?*tb_kept(s):(tb_types[s]+1)&3;
    return v>tb_most()?0:v;
}
static void timing_step(u32 s)
{
    u32 v=(timing_type(s)+1)%(tb_most()+1);
    if (RM_ACTIVE(RM_ON))*tb_kept(s)=(u8)v;
    else tb_store(&tb_types[s],(v+3)&3);
    ok_sound(v?0x10007u:0x10008u);
}

/* not made before this */
static s32 tb_art(void) { short size[4];sprite_size(TB_BOX,size);return size[2]==TB_BOX_WIDE; }
static s32 tb_slid(void)
{
    s32 i,most=0;
    for (i=0;i<2;i++) {
        s32 slid=I32(OK_WINDOWS+0x50+4*i)?I32(OK_WINDOWS+0x28+4*i):0;
        LOOP_PAD();
        if (slid>most)most=slid;
    }
    return most>OK_SLIDE?OK_SLIDE:most;
}

/* after each read of the controllers, before anything asks for SELECT: both the game and ReMOD get a single press late, in one read */
static struct { u32 at,waits; } tb_tap[2];
static u32 tb_shown;                    /* reads left in which the window counts as shown */
void timing_taps(void)
{
    u32 s,now=tb_clock(),shown=tb_shown;
    if (shown)tb_shown--;
    for (s=0;s<2;s++) {
        u8 *pressed=TB_PAD(s)+TB_PRESSED;
        s32 w,open=0;
        u32 late=tb_tap[s].waits && now-tb_tap[s].at>TB_TWICE;
        for (w=0;w<2;w++) {open|=I32(OK_WINDOWS+0x38+4*w)==4 && ((I32(OK_WINDOWS+0x50+4*w)>>s)&1);LOOP_PAD();}
        if (!shown || !open) {tb_tap[s].waits=0;continue;}
        if (*pressed && tb_tap[s].waits && !late) {
            tb_tap[s].waits=0;*pressed=0;
            timing_step((ok_mode()&~1)==2?0:s);
        } else {
            if (*pressed) {tb_tap[s].at=now;tb_tap[s].waits=1;}
            else if (late)tb_tap[s].waits=0;
            *pressed=(u8)late;
        }
    }
}

/* with the others at the foot, by the arcades' places (SIRIUS 0x418c00, Resort Anthem 0x10021510, Lincle 0x1006f690). Where the game has
 * none, two players' stands in the middle */
static void timing_box(s32 layer)
{
    static const u8 rise[OK_SLIDE+1]={0,14,27,43,55,69,81,90,98,105,110,113,115};           /* of the game's boxes (0x20ef2c) */
    static const short whole[4]={0,369,640,111};                                            /* EMPRESS's are cut off above */
    s32 slid=tb_slid(),style=ok_mode(),two=style>3,x,y,phase=I32(OK_WINDOWS+0x548)%TB_CYCLE;
    const short *clip=ARCADE_WINDOW?0:whole;
    u32 s;
    if (!slid || !tb_art())return;
    tb_shown=2;
    x=!two?451:TB_BOXED?319:231;y=480-rise[slid]+(ARCADE_WINDOW?2:0);
    BADGE_DRAW_AT(TB_BOX+(u32)two,x,y,100,100,0,0,100,0,2,clip,layer);
    if (phase>=0 && phase<3*TB_FLASH && (phase/TB_FLASH&1)==0)BADGE_DRAW_AT(TB_BOX+2,x+19,y+30,100,100,0,0,100,0,2,clip,layer-1);
    for (s=0;s<=(u32)two;s++) {
        u32 v=timing_type(two?s:style==1);
        LOOP_PAD();
        if (!v)continue;
        if (two)BADGE_DRAW_AT(TB_PLATE+v-1,x+70,y+42+15*(s32)s,85,72,0,0,100,0,2,clip,layer-1);
        else BADGE_DRAW_AT(TB_PLATE+v-1,x+53,y+50,100,100,0,0,100,0,2,clip,layer-1);
    }
}
