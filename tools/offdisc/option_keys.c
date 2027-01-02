/* START's key window on song select in SIRIUS's look (0x20a030; the game's and the arcade's differ in what the keys do, not in
 * the keys): what is chosen under each key's heading, a key's list beside the window for a while after it was pressed, and
 * LEGACY NOTE, the arcade's, as one of the ASSIST key's. Its pictures: sirius_options.py. */
#include "../holds/holds.h"
#ifndef OPTION_KEYS_TEST
#define OK_WINDOWS ((u8 *)0x7a97a0)     /* +0xb S-RANDOM is there, +7 HIDDEN+ and SUDDEN+; a word per window: +0x20 x, +0x38 state, +0x50 its player + 1 */
#define ok_mode() (((s32 (*)(s32))0x1959a0)(((s32 (*)(void))0x1686f0)()))                   /* 0, 1 SINGLE, 2, 3 DOUBLE, 4, 5 two players */
#define ok_block() (((s32 *(*)(s32,s32))0x198b30)(((s32 (*)(void))0x1686d0)(),ok_mode()))
#define ok_easy(o,p) (((s32 (*)(s32 *,s32))0x1d8090)(o,p))                                   /* through ReMOD: 2 ASSIST EASY */
#define ok_hard(o,p) (((s32 (*)(s32 *,s32))0x1d8050)(o,p))                                   /* 1 HARD, 2 HAZARD, 3 EX-HARD */
#define ok_assist_native(p) (((void (*)(s32))0x20ca80)(p))
#define ok_assist_line(p) (((void (*)(s32))0x20c770)(p))
#define ok_cell_native(node,sprite,x,y,wide,high,turn) (((void (*)(void *,u32,s32,s32,s32,s32,s32))0x131460)(node,sprite,x,y,wide,high,turn))
#define ok_node_native(node,layer) (((void (*)(void *,s32))0x131270)(node,layer))
#define ok_class_native() (((void (*)(void))0x207010)())
#define ok_sound(id) (((void (*)(u32))0x140260)(id))
#define ok_windows_native(layer) (((void (*)(s32))0x2091d0)(layer))
#define ok_black(opacity,layer) (((void (*)(s32,s32,s32,s32,s32,s32,s32,s32))0x12fec0)(0,0,640,480,opacity,100,0,layer))
#define OK_SHADED look_later()
#define ok_packets (*(u32 *volatile *)0x2ad040)         /* the game's drawing list goes on here */
#define ok_graphs (*(const u8 *)0x7a9f31)               /* the choice of a score graph is there, at the foot */
#endif
enum { OK_SPEED, OK_RANDOM, OK_MIRROR, OK_HIDDEN, OK_SUDDEN, OK_SCRATCH=7, OK_5KEYS, OK_LEGACY, OK_DOUBLE, OK_BATTLE, OK_FLIP, OK_WORDS=14 };
enum { OK_STYLE, OK_GAUGE, OK_ASSIST, OK_FLIPS, OK_RANGE, OK_SPEEDS, OK_GROUPS };
static const u8 OK_FIRST[OK_GROUPS+1]={0,7,11,18,20,28,38};                                  /* sirius_options.py GROUPS */
#define OK_ROWS 38
#define OK_ROW (0x1290000u+78)                                                              /* 297: the rows, then the same yellow, the small names .. */
#define OK_YELLOW (OK_ROW+OK_ROWS)
#define OK_NAME (OK_YELLOW+OK_ROWS)
#define OK_DOUBLES (OK_NAME+OK_ROWS)
#define OK_HEAD (OK_DOUBLES+1)
#define OK_SIDES (OK_HEAD+OK_GROUPS)    /* DOUBLE: its STYLE-L and STYLE-R among the keys, then the headings of their list */
#define OK_CELLS (OK_SIDES+2)           /* the console's own window: sirius_options.py cells() */
#define OK_LIFT (OK_CELLS+7)
#define OK_RED (OK_LIFT+1)              /* HAZARD's light in ACCURACY MODE: in the console's own window, in the list, its small name (sirius_screens.py) */
#define OK_BOXES (OK_RED+3)             /* the third box at the foot (timing_box.c) */
#define OK_BUTTONS (OK_BOXES+3)         /* the settings menu's buttons(): move, select, back of a pad, then of a beatmania controller; START of a pad and of that (disc_boot.c) */
#define OK_HAZARD (0x1290000u+39)       /* its light of HAZARD */
#define OK_HARD 2                       /* HARD's row in its list */
#define OK_SCR (0x1290000u+24)          /* its own cell of A-SCR */
#define OK_X 292                        /* where a window stands (WINDOW_X in songdb.S) */
#define OK_FRAME 287                    /* a window's width */
#define OK_WIDTH 101                    /* a list */
#define OK_FRAMES 90                    /* that a list stays */
#define OK_FADE 4
#define OK_HEADING 14
#define OK_SLIDE 12                     /* frames that a window takes to come */
#define OK_PITCH 24
#define OK_LIGHT 3                      /* a yellow row's place in a row */

/* the option that player p has of a group, -1 = none */
static s32 ok_chosen(s32 *o,s32 p,s32 group)
{
    const s32 *w=o+p*OK_WORDS;
    s32 a,b;
    switch (group) {
    case OK_STYLE:
        a=w[OK_RANDOM];b=!a?0:a<3?1:a<5?3:2;                                                 /* 1, 2 RANDOM(+), 3, 4 S-RANDOM(+), 5 R-RANDOM */
        return w[OK_MIRROR]?3+b:b-1;
    case OK_GAUGE:
        a=ok_easy(o,p);b=ok_hard(o,p);
        return b?b==3?3:2:a?a==2?0:1:-1;
    case OK_ASSIST:
        a=(w[OK_SCRATCH]?1:0)|(w[OK_5KEYS]?2:0)|(w[OK_LEGACY]?4:0);
        {static const signed char row[8]={-1,0,1,3,2,4,5,6};return row[a];}
    case OK_FLIPS:
        return o[OK_BATTLE]==1 || o[OK_WORDS+OK_BATTLE]==1?1:o[OK_FLIP]?0:-1;
    case OK_RANGE:
        a=w[OK_HIDDEN];b=w[OK_SUDDEN];
        if (a==3)return b?7:6;
        return !a && !b?-1:(a==2||b==2?3:0)+(a?b?2:0:1);
    }
    a=w[OK_SPEED];
    return a>0 && a<=10?a-1:-1;
}

/* HAZARD is a HARD whose light is red in EMPRESS; in ACCURACY MODE here too */
static s32 ok_red(void)
{
    short size[4];
    if (!ARCADE_WINDOW || !accurate())return 0;
    sprite_size(OK_RED,size);
    return size[2]==106 && size[3]==20;                                                     /* not made before it */
}
/* 0x2099d0: what lights HARD's cell in the console's own window while it is HAZARD */
u32 option_hazard(void) { return ok_red()?OK_RED:OK_HAZARD; }
/* what player p has chosen, lit: its small name or its row in a list */
static u32 ok_lit(s32 p,s32 group,s32 row,s32 small)
{
    if (group==OK_GAUGE && row==OK_HARD && ok_hard(ok_block(),p)==2 && ok_red())return OK_RED+1+small;
    return (small?OK_NAME:OK_YELLOW)+OK_FIRST[group]+row;
}

/* whether the game has a row now: those of ReMOD's sections with them, what is still locked not */
static s32 ok_there(s32 group,s32 row)
{
    if (group==OK_STYLE)return row==1 || row==5?RM_ACTIVE(RM_RRAN):row==2 || row==6?OK_WINDOWS[0xb]:1;
    if (group==OK_GAUGE)return row==0?RM_ACTIVE(RM_ASSIST):row==3?RM_ACTIVE(RM_EXHARD):1;
    if (group==OK_RANGE)return row>=3 && row<6?OK_WINDOWS[7]:1;
    return 1;
}

static struct { s32 row[OK_GROUPS],group,left,seen; } ok_list[2];

/* a list comes in once and then stays as it is while its key steps through it */
static void ok_open(s32 window,s32 group)
{
    ok_list[window].left=ok_list[window].left>0?OK_FRAMES-OK_FADE:OK_FRAMES;
    ok_list[window].group=group;
}

static void ok_draw(u32 sprite,s32 x,s32 y,s32 opacity,s32 layer) { BADGE_DRAW_AT(sprite,x,y,100,100,0,0,opacity,0,2,0,layer); }

static void ok_draw_rows(s32 p,s32 group,s32 chosen,s32 also,s32 x,s32 y,s32 opacity,s32 layer)
{
    for (s32 row=0;row<OK_FIRST[group+1]-OK_FIRST[group];row++) {
        LOOP_PAD();
        if (!ok_there(group,row) && row!=chosen && row!=also)continue;
        if (row==chosen)ok_draw(ok_lit(p,group,row,0),x,y+OK_LIGHT,opacity,layer-1);
        ok_draw(OK_ROW+OK_FIRST[group]+row,x,y,opacity,layer);
        y+=OK_PITCH;
    }
}

static s32 ok_art(void) { short size[4];sprite_size(OK_SIDES,size);return size[2]==111; }     /* not made before all of this */

#include "timing_box.c"

/* what is behind the windows goes dark while they come, as in Resort Anthem's arcade, where the list stays there (launcher/main.c) */
static void ok_shade(s32 layer)
{
    s32 most=tb_slid();
    if (most)ok_black(50*most/OK_SLIDE,layer);
}

/* How far the windows stand from EMPRESS's places, 177 and with two players 0 and 353, 90 down, by look: one window, the left and the
 * right of two. Resort Anthem's arcade: 174, 17 and 337, 84 down (1007ba50); Lincle's too (10025a80, 1006f470). */
static const signed char ok_places[][3][2]={{{0,0}},{{0,0}},{{-3,-6},{17,-6},{-16,-6}},{{-3,-6},{17,-6},{-16,-6}}};
#define OK_PLACE (ok_places[LOOK_NOW])
#define OK_NEXT 0x2000                  /* the game's packets: this over the number of quads, where the next one is; registers of the GS, each with its number */
#define OK_REGISTERS 14
#define OK_VERTEX 5
#define OK_SCISSOR 0x40
#define OK_ACROSS(x) (0x6bf8+(x)*16)    /* a corner's place from the screen's, in sixteenths of a pixel */
#define OK_DOWN(y) (0x70f8+(y)*16)
/* The boxes at the foot, 85 high: EMPRESS's stand at 82 and 347, or the second alone at 215, 365 down and cut off at 369. The arcades' three are
 * at 11, 273 and 451, or the two at 141 and 319, 367 down and whole; the plate in the second is nearer to its edge. EMPRESS's own
 * look has theirs across, too, as three find no room otherwise. */
#define OK_FOOT 365
#define OK_FOOT_CUT 369
#define OK_SECOND 347
#define OK_PLATE (ok_graphs?431:299)
static const signed char *ok_moved(s32 x,s32 foot,s32 two)
{
    static const signed char by[2][3][2]={{{11-82,0},{273-347,0},{326-431,0}},{{11-82,2},{273-347,2},{326-431,2}}};
    static const signed char stays[2]={0,0};
    if (foot)return !tb_art()?stays:by[ARCADE_WINDOW?1:0][x==OK_PLATE?2:ok_graphs && x<OK_SECOND?0:1];
    return OK_PLACE[!two?0:x<320?1:2];
}
/* the same for all that was drawn of them since list, ReMOD's page too: its corners and what they are cut to, but not at the screen's edges */
void option_place(u32 *list,s32 two)
{
    const signed char *by=0;
    u32 *end=ok_packets,*to,corner=0;
    if (!OK_PLACE[0][1] && !tb_art())return;
    for (;list<end && list[0]>>16==OK_NEXT;list=to) {
        to=list+4+4*(list[0]&0xffff);
        LOOP_PAD();
        if (to>end || list[6]!=OK_REGISTERS)continue;
        for (list+=8;list<to;list+=4) {
            u32 x=list[0]&0xffff,y=list[0]>>16;
            LOOP_PAD();
            if (list[2]==OK_VERTEX) {
                if (!(corner++&1))by=ok_moved(((s32)x-OK_ACROSS(0))>>4,y>=OK_DOWN(OK_FOOT),two);
                list[0]=((x+by[0]*16)&0xffff)|(y+by[1]*16)<<16;
            } else if (list[2]==OK_SCISSOR) {
                u32 top=list[1]&0xffff,foot=list[1]>>16;
                by=ok_moved(x,top>=OK_FOOT,two);
                list[0]=(x?x+by[0]:x)|(y<639?y+by[0]:y)<<16;
                if (top==OK_FOOT_CUT && ARCADE_WINDOW)top=OK_FOOT;
                list[1]=(top?top+by[1]:top)|(foot<479?foot+by[1]:foot)<<16;
            }
        }
    }
}

/* One player's window on 1P's side is the left one of two in the arcades (1007bce0), here always the right one: its frame is turned
 * round and its heading is the left one's. The two are drawn here (0x209448, 0x2094fc; 0x20a188, 0x20a244). */
typedef struct { u32 sprite[2]; short x,y; u32 more[3]; float wide,high; u32 rest[4]; } ok_node;
#define OK_HEADED 74                    /* 297: the left window's heading, then the right one's; their places in their frames */
#define OK_HEADING_MOVES (173-7)
#define OK_ONE_LEFT (OK_PLACE[0][1] && !I32(OK_WINDOWS+0x50) && !(ok_mode()&1) && ok_mode()<4)
void option_frame(const ok_node *node,s32 layer)
{
    ok_node turned=*node;
    if (OK_ONE_LEFT) {
        if ((node->sprite[0]&0xffff)==OK_HEADED+1)turned.sprite[0]--,turned.x+=OK_HEADING_MOVES;
        else turned.x+=OK_FRAME,turned.wide=-turned.wide;
    }
    ok_node_native(&turned,layer);
}

/* DOUBLE has one window for both sides, as in the arcade: the second, whose place ReMOD's page takes for both too */
static u32 ok_shared;

/* The console's own window, a line for each row that its cursor goes to and a press steps through: ASSIST's has no
 * place for LEGACY NOTE. Ours goes over it, its three cells lit as the game lights its own. */
static s32 ok_cell_at[2][2],ok_cell_windows;
/* 0x209930: a cell of it is placed */
void option_cell(void *node,u32 sprite,s32 x,s32 y,s32 wide,s32 high,s32 turn)
{
    if (sprite==OK_SCR && ok_cell_windows<2) {
        ok_cell_at[ok_cell_windows][0]=x;
        ok_cell_at[ok_cell_windows++][1]=y;
    }
    ok_cell_native(node,sprite,x,y,wide,high,turn);
}
static s32 ok_button_art(void) { short size[4];sprite_size(OK_BUTTONS,size);return size[3]>46 && size[3]<216; }
static s32 ok_cell_art(void) { short size[4];sprite_size(OK_CELLS,size);return size[2]==221; }
static void ok_cells(s32 layer)
{
    static const short third[3]={0,74,147};
    s32 *shown=(s32 *)(OK_WINDOWS+0x50),*keys=(s32 *)(OK_WINDOWS+0x48),*o=ok_block(),window,n=0,i,phase=I32(OK_WINDOWS+0x548)%180,light;
    if (phase<0)phase=0;
    light=50+phase*(180-phase)/162;                                                         /* 50 to 100 and back, as the game's */
    for (window=0;window<2;window++) {
        s32 *w=o+(shown[window]&1?0:OK_WORDS),*at=ok_cell_at[n];
        LOOP_PAD();
        if (!shown[window] || keys[window] || n>=ok_cell_windows)continue;
        n++;
        ok_draw(OK_CELLS,at[0],at[1],100,layer-4);
        for (i=0;i<3;i++) {
            LOOP_PAD();
            if (!w[OK_SCRATCH+i])continue;
            ok_draw(OK_CELLS+1+i,at[0]+third[i],at[1],100,layer-5);                         /* without its white word, which would shine through */
            ok_draw(OK_CELLS+4+i,at[0]+third[i],at[1],light,layer-6);
        }
    }
}
/* LIFT and LIFT & SUD+ come after HIDDEN+ and SUDDEN+ together: on the key, in the console's own window, where the choices
 * are shown once a song is chosen, and in TRAINING (songdb.S, home_words). hidden and sudden: 1 the option, 2 with plus, 3 LIFT.
 * What is next, sudden in the upper half, 0 no cover; -1 = the game's own order */
s32 lift_step(u32 hidden,u32 sudden)
{
    if (hidden==3)return sudden?0:3|2<<16;
    return hidden==2 && sudden==2?3:-1;
}
/* HIDDEN's cell of the console's own window says LIFT, and its name in EMPRESS's key window (0x20aaa0), which the arcades' looks draw anew */
#define OK_EMPRESS_LIFT (0x1290000u+81)            /* behind the boxes at the foot (sirius_menus.py, empress) */
u32 lift_cell(void) { u32 cell=ARCADE_WINDOW?OK_LIFT:OK_EMPRESS_LIFT;short size[4];sprite_size(cell,size);return size[2]==111 && size[3]==26?cell:0; }
u32 lift_name(void) { short size[4];sprite_size(OK_EMPRESS_LIFT+1,size);return size[2]==51 && size[3]==18?OK_EMPRESS_LIFT+1:0; }
#ifndef OPTION_KEYS_TEST
#define OK_TRAINING ((const u32 *)0x25e730)
#endif
#define OK_TRAINING_ROWS 7
#define OK_TRAINING_LIFT (0x1260000u+340)
/* TRAINING's picture of the covers chosen; kind: 0 one player's row, 1 each of two players', 2 in NOW SETTING. The game's tables have
 * seven, LIFT's two follow in its container (sirius_options.py, training_lift) */
const u32 *training_cover(u32 row,u32 kind)
{
    static const u8 wide[3]={220,108,83};
    static u32 sprite;
    short size[4];
    if (row<OK_TRAINING_ROWS)return OK_TRAINING+kind*8+row;
    sprite=OK_TRAINING_LIFT+kind*2+row-OK_TRAINING_ROWS;
    sprite_size(sprite,size);
    return size[2]==wide[kind]?&sprite:OK_TRAINING+kind*8;
}
void option_windows(s32 layer)
{
    s32 *shown=(s32 *)(OK_WINDOWS+0x50),*keys=(s32 *)(OK_WINDOWS+0x48),one=shown[0],two=shown[1];
    u32 *list;
    ok_shared=ARCADE_WINDOW && one && two && keys[0] && keys[1] && (ok_mode()&~1)==2 && ok_art();
    if (ok_shared) {shown[0]=0;shown[1]=3;}                                                   /* the lights of both sides' keys */
    ok_cell_windows=0;
    if (OK_SHADED)ok_shade(layer+2);
    list=ok_packets;
    ok_windows_native(layer);
    if (ok_shared) {shown[0]=one;shown[1]=two;}
    if (ARCADE_WINDOW && ok_cell_windows && ok_cell_art())ok_cells(layer);
    option_place(list,one && two && !ok_shared);
    timing_box(layer-2);
}

/* what the game draws in the window after its picture of the keys: left the window's left edge. Whether it is drawn here.
 * The places are the arcade's (bm2dx.exe 2009122100, 0x4e00c0), its window's top at 84, EMPRESS's at 90. */
s32 option_keys(s32 window,s32 left,s32 layer)
{
    static const short at[OK_GROUPS+1][2]={{57,137},{115,137},{173,137},{86,301},{144,301},{202,301},{28,301}};       /* the last: DOUBLE */
    static const short lists[OK_GROUPS][3]={{-47,0,70},{95,95,42},{234,200,70},{0,0,0},{266,195,117},{266,195,117}};  /* x, x with two windows, y; FLIP has none */
    u8 *s=OK_WINDOWS;
    s32 *shown=(s32 *)(s+0x50),*o,p,i,right=-1;
    if (!ARCADE_WINDOW || window<0 || window>1 || !ok_art())return 0;
    o=ok_block();p=shown[window]&1?0:1;
    if (ok_shared) {
        ok_draw(OK_SIDES,left+2,121,100,layer-2);
        right=ok_chosen(o,1,OK_STYLE);
        if (ok_chosen(o,0,OK_STYLE)>=0)ok_draw(OK_NAME+ok_chosen(o,0,OK_STYLE),left+1,at[OK_STYLE][1],100,layer-3);
        if (ok_list[window].seen && ok_list[!window].row[OK_STYLE]!=right)ok_open(window,OK_STYLE);
        ok_list[!window].row[OK_STYLE]=right;
    }
    for (i=0;i<OK_GROUPS;i++) {
        s32 row=ok_chosen(o,p,i),name=ok_shared && i==OK_STYLE?right:row;
        LOOP_PAD();
        if (name>=0)ok_draw(ok_lit(p,i,name,1),left+at[i][0],at[i][1],100,layer-3);
        if (ok_list[window].seen && ok_list[window].row[i]!=row && i!=OK_FLIPS)ok_open(window,i);
        ok_list[window].row[i]=row;
    }
    if (o[OK_DOUBLE]==1 || o[OK_WORDS+OK_DOUBLE]==1)ok_draw(OK_DOUBLES,left+at[i][0],at[i][1],100,layer-2);
    if (I32(s+0x38+4*window)!=4 || I32(s+0x20+4*window)!=OK_X) {ok_list[window].seen=ok_list[window].left=0;return 1;}        /* coming, going, ReMOD's page */
    if (!ok_list[window].seen) {ok_list[window].seen=1;ok_list[window].left=0;}
    if (ok_list[window].left>0) {
        s32 age=OK_FRAMES-ok_list[window].left--,opacity=age>=OK_FADE?100:(age+1)*100/(OK_FADE+1);
        s32 group=ok_list[window].group,row=ok_list[window].row[group],y=lists[group][2];
        s32 both=shown[0] && shown[1],x=left+lists[group][both]-(both && window?16+OK_PLACE[2][0]:0);         /* the arcade's right window stands at 337, EMPRESS's at 353 */
        layer-=7;
        if (ok_shared && group==OK_STYLE) {
            x=left-87;
            ok_draw_rows(1,group,right,row,x+OK_WIDTH,y+OK_HEADING,opacity,layer);
        } else right=-1;
        ok_draw(ok_shared && group==OK_STYLE?OK_SIDES+1:OK_HEAD+group,x,y,opacity,layer);
        ok_draw_rows(p,group,row,right,x,y+OK_HEADING,opacity,layer);
    }
    return 1;
}

static u32 assist_alone;
/* 0x20cd04, 0x20c9ec, A-SCR and 5KEYS both go off: the sound of `none`, but LEGACY NOTE alone comes next, which is one more step */
void assist_sound(u32 sound) { ok_sound(assist_alone?0x10007u:sound); }
/* the ASSIST key (0x208064): the game's A-SCR, 5KEYS, both, none with LEGACY NOTE in the arcade's order */
static void ok_assist_step(s32 p,s32 line)
{
    static const u8 next[8]={1,2,4,5,3,6,7,0};                                              /* bits: A-SCR, 5KEYS, LEGACY NOTE */
    s32 *o,*w,now,other=p?0:1;
    short size[4];
    sprite_size(OK_ROW,size);
    if (!ARCADE_WINDOW || size[2]!=101 || (line && !ok_cell_art())) {if (line)ok_assist_line(p);else ok_assist_native(p);return;}
    o=ok_block();w=o+p*OK_WORDS;
    now=next[(w[OK_SCRATCH]?1:0)|(w[OK_5KEYS]?2:0)|(w[OK_LEGACY]?4:0)];
    {static const u8 before[4]={3,0,1,2};                                                   /* the game steps 0, A-SCR, 5KEYS, both: with all that hangs on it */
    w[OK_SCRATCH]=before[now&3]&1;w[OK_5KEYS]=before[now&3]>>1;}
    assist_alone=now==4;
    if (line)ok_assist_line(p);else ok_assist_native(p);
    assist_alone=0;
    w[OK_LEGACY]=now>>2;
    if (ok_mode()<4 && ok_mode()>1)o[other*OK_WORDS+OK_LEGACY]=now>>2;
}

void assist_key(s32 p) { ok_assist_step(p,0); }
/* its line in the console's own window (0x2088fc) */
void assist_line(s32 p) { ok_assist_step(p,1); }

/* CLASS SELECT opens the window (0x20b278): the game takes back all but speed, HIDDEN and SUDDEN and locks their keys, as the
 * arcade, whose list has LEGACY NOTE too (bm2dx.exe 0x419300). For EXPERT neither takes anything back. */
void class_options(void)
{
    s32 *o;
    ok_class_native();
    o=ok_block();
    o[OK_LEGACY]=o[OK_WORDS+OK_LEGACY]=0;
}

/* LEGACY NOTE: the held notes of the chart just loaded are plain ones. The converter gave each a note at its end and put the
 * list of them behind the chart (holds_format.py): both go before the game counts the notes, so its totals are right.
 * A backspin scratch's end has a sound of its own, which then plays by itself, as in the arcade (bm2dx.exe 0x42ac38, 0x42c770). */
static u32 legacy_used;                 /* this chart had held notes that are not held now */
static u32 play_fresh;                  /* a chart was loaded and its result not looked at yet (event.c) */
static u32 legacy_sides(void)
{
    s32 *o=ok_block(),style=ok_mode(),one=o[OK_LEGACY]!=0,two=o[OK_WORDS+OK_LEGACY]!=0;
    if (!ARCADE_WINDOW)return 0;                                               /* nowhere else to see or change it */
    if (style<2)return (style?two:one)?3:0;
    if (style<4)return o[OK_BATTLE]==1 || o[OK_WORDS+OK_BATTLE]==1?one|two<<1:one||two?3:0;
    return one&&two?3:0;                                                                    /* two players share the chart */
}
#define CHART_END 0x7fffu
#define TURNTABLE 7u
#define MUSIC_EVENT 0x87u               /* a sound of the bank, as all of the music in the game's own songs */
static s32 legacy_joint(const hold_def *holds,u32 n,const hold_def *hold)                   /* a multi-spin scratch goes on: the next one's head sounds */
{
    for (u32 i=0;i<n;i++) {if (holds[i].lane==hold->lane && holds[i].start==hold->end)return 1;LOOP_PAD();}
    return 0;
}
void legacy_chart(u32 *event)
{
    u32 sides=legacy_sides(),n,i,kept=0,first=0,sound[2]={0,0},*to=event,*from,*list;
    hold_def *holds;
    legacy_used=0;play_fresh=1;
    if (!sides)return;
    for (from=event,i=0;*from!=CHART_END;from+=2) {if (++i>=32768u)return;LOOP_PAD();}
    list=from+2;
    if (list[0]!=0x4c484d4du || (list[1]&0xffff)!=1 || !(n=list[1]>>16) || n>HOLDS_MAX)return;                       /* 'MMHL' */
    holds=(hold_def *)(list+2);
    for (from=event;*from!=CHART_END;from+=2) {
        u32 kind=from[1]&15,lane=(from[1]&15)*8+(from[1]>>4&15),tail=0;
        s32 at=from[0];
        if ((kind==2 || kind==3) && (from[1]>>4&15)==TURNTABLE)sound[kind-2]=from[1]>>16;
        while (first<n && holds[first].end+HOLDS_TAIL_SHIFT<at && first+1<n && holds[first].start<at-0x1000)first++;       /* long over */
        if (kind<2 && sides>>kind&1)
            for (i=first;i<n && holds[i].start<=at;i++) {
                LOOP_PAD();
                if (holds[i].lane!=lane)continue;
                if (holds[i].start==at) {tail=0;break;}                                      /* the next one's head: a multi-spin scratch */
                if (holds_tail_tick(&holds[i],at))tail=(lane&7)==TURNTABLE && sound[kind] && !legacy_joint(holds,n,&holds[i])?2:1;
            }
        if (tail==1)continue;
        to[0]=from[0];to[1]=tail?MUSIC_EVENT|sound[kind]<<16:from[1];to+=2;
    }
    to[0]=from[0];to[1]=from[1];
    for (i=0;i<n;i++) {hold_def d=holds[i];if (!(sides>>(d.lane>>3)&1))((hold_def *)(to+4))[kept++]=d;LOOP_PAD();}
    to[2]=0x4c484d4du;to[3]=kept<<16|1;
    legacy_used=kept<n;
}
/* the game's two questions whether a play counts (0x175f30, 0x178c10), which A-SCR and 5KEYS answer with no */
s32 legacy_counts(s32 counts) { return counts && !legacy_used; }
/* the same for a song: its lamp (0x19f560) and its record (0x19fea0) */
s32 legacy_assist(s32 assist) { return assist || legacy_used; }
