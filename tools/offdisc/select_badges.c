/* Song select's difficulty panel with four difficulties side by side (EMPRESS showed LEGGENDARIA, its black ANOTHER, in
 * ANOTHER's place once selected), and the CN / HCN / MSS badges on it and beside the song wheel's rows. The art and the
 * NORMAL and HYPER gems' new places are the launcher's (launcher/badges.h). */
#ifndef SELECT_BADGES_TEST
#define BADGE_DRAW ((void (*)(u32,s32,u8 *))0x12f9b0)                                       /* sprite, blend, params */
extern void select_draw_body(u8 *);                                                         /* 0x190860 itself */
#define BADGE_DRAW_AT ((void (*)(u32,s32,s32,s32,s32,s32,s32,s32,s32,s32,const short *,s32))0x12fdd0)
#define song_level ((s32 (*)(s32,s32,s32))0x1e3860)                                       /* song, dp, difficulty */
#define REMOD_DRAW ((void (*)(const void *,s32,s32,s32,s32,s32,const short *,s32))0xe0400)  /* its sprite, x, y, layer, own, under, clip, width */
#define REMOD_BOX ((void (*)(u32,s32,s32,s32,s32,s32,s32,s32,s32,s32,const short *,s32))0xe19e8)
#define SCORE_LAMP ((void (*)(u8 *,s32,s32,s32))0x21c710)
#define score_lamp_of ((s32 (*)(s32))0x19ce90)
#define score_exhard_of(save) (((const u8 *)(unsigned long)(u32)(save))[0x1b]>>7)            /* ReMOD's mark */
#define LAMP_SPRITES ((const u32 *)0x25f900)
#define sprite_size ((void (*)(u32,short *))0x12fe80)                                        /* .., width, height */
/* the title table's address, in the code that reads it (0x190ca4 lui, 0x190ca8 addiu: the launcher moves it) */
static u32 folder_title(s32 id)
{
    return ((u32 *)(unsigned long)((*(u32 *)0x190ca4<<16)+(s32)*(short *)0x190ca8))[id];
}
#define ANIMATION_DRAW ((void (*)(u32,u32,u32,u32,const s32 *))0x135210)                       /* flag 1: over and over */
#define SELECT_WHEEL (*(const u8 **)0x2ad32c)                                                /* gp - 0x78c4 */
#define WHEEL_MIXED window.mixed                                                            /* each row of the list has a difficulty of its own */
#define select_style() (((s32 (*)(s32))0x1959a0)(((s32 (*)(void))0x1686f0)()))                /* 0, 1 SINGLE, 2, 3 DOUBLE, 4, 5 two players */
#define select_dp() (((s32 (*)(s32))0x1da1c0)(select_style()))
#define select_start(part,clip,flag) ((void (*)(u8 *,u32,u32))0x130d30)(part,clip,flag)
#define FOLDER_KIND ((const u32 *)0x25d7e0)
#define folder_kind(id) (((s32 (*)(s32,s32))0x1d8e80)(((s32 (*)(void))0x168600)(),(id)>=FOLD0?1:(id)==RM_EXH_FOLDER?32:(id)))  /* ours: versions, as EMPRESS; ReMOD's: as HARD CLEAR */
#define STAGE_SPRITES ((const s32 *)0x25db10)
#define chosen_difficulty() (((s32 (*)(s32))0x1d85a0)(((s32 (*)(void))0x168600)()))        /* N H A B X */
#define score_shown(song,mode,d) remod_score(song,mode,d)
u32 spr_panel_big(s32),spr_panel_genre(s32),spr_panel_artist(s32);
s32 panel_row(s32);
static s32 remod_score(s32 song,s32 mode,s32 d)     /* ReMOD's DJ LEVEL VIEW has a badge for this row (0xfe080) */
{
    if (!RM_ACTIVE(RM_DJLEVEL))return 0;
    s32 save=((s32 (*)(s32,s32,s32,s32))0x19bca0)(((s32 (*)(void))0x168650)(),song,mode,d);
    return save && ((s32 (*)(s32))0x19d090)(save)<8;
}
#endif
/* The records of an animation in a container that is loaded, 36 bytes each until a kind 0xffff: kind, what, blend, .., first and last frame, ..,
 * at +20 where its places are: frame, x, y, .. until a frame -1. Records can share these, so that they are moved in two passes: PLACE_SEEN more, then
 * that less and the way */
#define PLACE_SEEN 1000
#ifndef CONTAINERS_LOADED
#define CONTAINERS_LOADED (*(u32 *)0x2ad030)
#define CONTAINER_AT(i) (u8 *)(unsigned long)(0x34aa80+(i)*0x228)
#endif
u8 *container_clip(u32 container,u32 clip)
{
    u32 i;
    for (i=0;i<CONTAINERS_LOADED && i<32;i++) {
        u8 *entry=CONTAINER_AT(i),*base=*(u8 **)entry;
        if (*(u32 *)(entry+0x210)==container)return ((u8 **)(base+I32(base+12)))[clip];
        LOOP_PAD();
    }
    return 0;
}
/* an animation of a container at a frame of it; mode_draw: of mode select's */
#define mode_draw(...) animation_draw(MODE_CONTAINER,__VA_ARGS__)
static void animation_draw(u32 container,u32 animation,s32 tick,u32 over,s32 x,s32 y,s32 zoom,s32 tall,s32 own,s32 layer)
{
    s32 params[16];
    u32 i;
    for (i=0;i<16;i++) {params[i]=0;LOOP_PAD();}
    params[0]=x;params[1]=y;params[4]=zoom;params[5]=tall;params[6]=own;params[7]=100-own;params[8]=own<100?2:0;params[13]=layer;
    ANIMATION_DRAW(container,animation,tick,over,params);
}
#define SLOT_STEP 75                    /* from one gem to the next */
/* genre, title, artist, BPM and MUSIC NUMBER stand so much further left than the look has them: room for the wheel's badges. Resort Anthem's
 * move only as far as a long one needs (text_step); Lincle's end as far left already; a PS2 game has them at its arcade's places */
static const u8 info_shift[]={33,50,0,0};
#define INFO_SHIFT (skin.home_game?0:info_shift[LOOK_NOW])
#define BADGE_W 23
#define BADGE_H 17
#define TITLE_WIDTH 276                 /* from the song info's right edge to the screen's */
#define EX_WIDTH 51
#define EX_OVERLAP 3                    /* its black edge over the title's */
#define SHADE 50                        /* of 100, taken off the gem of a difficulty the song does not have */
#define LEGGENDARIA_GEM 0x12f0036u
#define GEM_LEVELS 0x25d98cu            /* the levels drawn in LEGGENDARIA's gem, 1..12 from +4 */

/* the badge of a song's chart (d as in the game: N H A B X), 0 = none */
static u32 chart_badge(s32 song,s32 dp,s32 d)
{
    s32 row=(u32)d<5 && sdb.chart_notes?song_catalog_row(song):-1;
    return row<0?0:sdb.badge[sdb.chart_notes[row]>>2*((dp?5:0)+d)&3];
}

static void badge_beside(const u8 *params,u32 sprite,s32 dx,s32 dy,s32 anchor)
{
    u8 copy[64];
    memcpy_(copy,params,sizeof copy);
    I32(copy+8)+=dx;I32(copy+12)+=dy;
    if (anchor<0)I32(copy+0x18)=I32(copy+0x1c)=0;
    else I32(copy+0x18)+=anchor;
    BADGE_DRAW(sprite,2,copy);
}

/* a folder's title (the game's sprite, right-aligned): narrower where it would reach the screen's edge, and "EX-"
 * before HARD CLEAR's for ReMOD's EX-HARD CLEAR */
static void select_title(u8 *params)
{
    s32 id=I32(MS_STATE+0x30),ex=id==RM_EXH_FOLDER && RM_ACTIVE(RM_EXHARD) && sdb.badge[4]?EX_WIDTH-EX_OVERLAP:0,w,zoom;
    short size[4];
    sprite_size(folder_title(id),size);
    w=size[2];zoom=I32(params+0x10);
    if (w+ex>TITLE_WIDTH)zoom=I32(params+0x10)=zoom*TITLE_WIDTH/(w+ex);
    if (!ex)return;
    u8 copy[64];
    memcpy_(copy,params,sizeof copy);
    I32(copy+8)-=(w-EX_OVERLAP)*zoom/100;I32(copy+0x18)=EX_WIDTH;I32(copy+0x38)=0;
    BADGE_DRAW(sdb.badge[4],2,copy);
}

/* a slot's gem taken off itself (blend 1: what is there - sprite * level), from the params of ANOTHER's level */
static void shade_gem(const u8 *params,s32 slot)
{
    static const struct {u8 sprite,anchor;short x;} gem[4]={{0x38,36,-151},{0x37,36,-76},{0x35,36,0},{0x36,39,75}};
    u8 copy[64];
    memcpy_(copy,params,sizeof copy);
    I32(copy+8)+=gem[slot].x;I32(copy+12)+=4;
    I32(copy+0x18)=gem[slot].anchor;I32(copy+0x1c)=25;
    I32(copy+0x20)=-SHADE*I32(params+0x20)/100;
    BADGE_DRAW(0x12f0000u|gem[slot].sprite,1,copy);
}

/* the logo of the style a song is from (launcher/logos.h): in EMPRESS's look over the genre, their right ends in line, in
 * SIRIUS's at the left beside it. It comes with the title, whose params these are: from the same side, with its flashes, and
 * behind it: the game shows what it is given first over the rest. Returns whether the title was drawn */
#define SONG_TITLE 0x2a
#define TITLE_X (346-INFO_SHIFT)
static s32 logo_with_title(u8 *params)
{
    static const short place[2][3]={{296,136,176},{18,152,161}};                            /* its right or left end, its middle, the title's y */
    if (party_on())return 0;                                                                /* the arcade's has its own places and no logo */
    s32 look=skin.menu_look!=0,row=sdb.logo?panel_row((s8)I32(MS_STATE+0x28)):-1,logo=row<0?0:sdb.logo_of[row];
    short size[4];
    u8 copy[64];
    if (!logo)return 0;
    select_draw_body(params);
    sprite_size(sdb.logo+logo,size);
    memcpy_(copy,params,sizeof copy);
    I32(copy+8)+=place[look][0]-TITLE_X+size[2]/2-(look?0:size[2]);
    I32(copy+12)+=place[look][1]-place[look][2];
    I32(copy+0x18)=size[2]/2;I32(copy+0x1c)=size[3]/2;I32(copy+0x38)=0;
    BADGE_DRAW(sdb.logo+logo,2,copy);
    return 1;
}

/* The panel in SIRIUS's look: its own animations leave it to this, at the first box's middle. Sprites of container 303 as
 * sirius_menus.py numbers them; first drawn = in front. */
#define LOOK_SPRITE 0x12f0000u
#define LOOK_LEVELS (LOOK_SPRITE+246)   /* 1..12 in black, then as NORMAL, HYPER, ANOTHER and LEGGENDARIA */
#define LOOK_DECIDE (LOOK_SPRITE+30)
#define LOOK_PITCH 62
#define LOOK_PANEL 96                   /* a callback of our own: ReMOD moves the game's (0xfd540) */
#define LOOK_OWN 256                    /* + a callback of the game's: that one, where ReMOD does not find it (sirius_menus.py TEXTS) */
#define LOOK_QPRO 94                    /* the player's figure */
#define LOOK_ROAD 95                    /* STEP UP's road, behind all of it */
#define LOOK_NOTE 250                   /* and the two lines of NOTE INFORMATION */
#define LOOK_TEXT 97                    /* after a song was chosen: its genre, title and artist from the left */
/* where a box of SIRIUS's, Resort Anthem's and Lincle's has them, from its middle back: badge, DECIDE?, level, lit plate; then as in
 * SIRIUS's arcade, whose panel has no badges */
static const signed char LOOK_BOX[4][4][2]={{{33,30},{40,-23},{23,18},{28,26}},{{33,30},{40,-23},{23,18},{28,27}},{{7,16},{18,-34},{13,-1},{45,27}},{{0,0},{38,-25},{23,17},{32,27}}};
#define ARCADE_WINDOW look_any()   /* START's window with the arcade's art: sirius_screens.py, settings */
/* the song's level on difficulty d as the panel shows it: none, as in the arcade, for a chart of the first event's that was not earned */
static s32 panel_level(s32 song,s32 d) {return event_opened(song_catalog_row(song)-FIRST,31)>>MIXED_DIFFS[d]&1?I32(MS_STATE+0x62c+d*4):0;}
/* a sprite dx px beside the callback's place, its corner x, y back from there; of 100: how much of it, how much of what is there */
static void look_draw(const u8 *params,u32 sprite,s32 dx,s32 x,s32 y,s32 own,s32 under)
{
    u8 copy[64];
    memcpy_(copy,params,sizeof copy);
    I32(copy+8)+=dx;I32(copy+0x18)=x;I32(copy+0x1c)=y;I32(copy+0x38)=0;
    if (own<100 || under) {I32(copy+0x20)=own;I32(copy+0x24)=under;}
    BADGE_DRAW(sprite,2,copy);
}

/* SIRIUS's own: the bar, BEGINNER's, its left end, the strip under that, what colours a lit box */
#define LOOK_BAR (LOOK_LEVELS+60)
#define LOOK_LEFT (LOOK_BAR+2)
#define LOOK_UNDER_LEFT (LOOK_BAR+3)
#define LOOK_COLOUR (LOOK_BAR+4)
#define LOOK_CN (LOOK_BAR+11)           /* the arcade's mark for charge notes, beside a wheel row */
#define LOOK_KEYS (LOOK_BAR+12)         /* PARALLEL ROTATION's, NORMAL's to ANOTHER's */
#define LOOK_NOTES (LOOK_KEYS+3)        /* what NOTE INFORMATION says there */
#define ARCADE_PITCH 80
#define LOOK_SLIDE 8                    /* frames from one difficulty to the next, in which the left end jumps out and back */
#define LOOK_PULSE 30
/* in PARTY MODE there is none: the fans that the event still needs and those that the player has, in the arcade's window */
#define LOOK_FANS (LOOK_LEVELS+48)
u32 party_shown(u32 had);
void stepup_behind(s32 layer);           /* stepup_screens.c */
void qpro_select(s32 layer);             /* qpro_scenes.c */
void dellar_begin(void);                 /* dellar.c */
s32 stepup_mark(s32 song,s32 d);         /* story.c: 0 not yet, 1 played, 2 cleared */
s32 party_row_chart(void);               /* party_flow.c: the difficulty of the chosen row, 3 = none of the three */
s32 story_counts(s32 n);                /* STORY's instead: how much of the stage's list was cleared; -1 = it is not STORY */
static void look_fans(const u8 *params)
{
    static const short screen[4]={0,0,640,480};
    u32 had,value,shown;
    s32 x,digits;
    if (I32(params+0x14)<100)return;
    if (story_counts(0)>=0) {
        for (had=0;had<4;had++) for (digits=0,value=story_counts(had);!digits || value;digits++) {
            BADGE_DRAW_AT(LOOK_FANS+value%10,(had&1?321:283)-12*digits,had>>1?283:261,100,100,0,0,100,0,2,screen,I32(params+0x34));
            value/=10;
            LOOP_PAD();
        }
        return;
    }
    for (had=0;had<2;had++) {
        value=party_shown(had);x=344;shown=100;
        for (digits=6+had;digits;digits--) {                                                /* the zeros in front at half of it */
            x-=17;
            BADGE_DRAW_AT(LOOK_FANS+value%10,x,had?333:281,100,100,0,0,shown,100-shown,2,screen,I32(params+0x34));
            value/=10;if (!value)shown=50;
            LOOP_PAD();
        }
        LOOP_PAD();
    }
}
/* the keys that were won, on their difficulties (the arcade's KEY) */
extern u32 event_inside;
static s32 event_key_won(s32 k,s32 d);
static s32 event_note(s32 k,s32 line);
static void event_scene(s32 inside);
static void look_keys(const u8 *params,s32 song)
{
    static u32 tick;
    s32 at=tick++%180,row=song_catalog_row(song),i;
    if (row<FIRST)return;
    for (i=0;i<3;i++) {
        if (event_key_won(row-FIRST,i)) {
            if (at>=45 && at<135)look_draw(params,LOOK_KEYS+i,i*ARCADE_PITCH,47,39,51-(at-45)*50/90,100);
            look_draw(params,LOOK_KEYS+i,i*ARCADE_PITCH,47,39,100,0);
        }
        LOOP_PAD();
    }
}
/* Resort Anthem's panel, its callback in the middle of the first box: the chosen box alone is lit, its DECIDE? glides below the row
 * and the levels count up when a song comes. Its sprites (resort_select.py) after the levels: six boxes, the black ANOTHER, DECIDE?,
 * BEGINNER's three signs, the charge notes' mark, PLAYER 01 and 02 */
#define RESORT_PITCH 90
#define RESORT_BLACK (LOOK_BAR+6)
#define RESORT_DECIDE (LOOK_BAR+7)
#define RESORT_SIGNS (LOOK_BAR+8)
#define RESORT_PLAYERS (LOOK_BAR+12)
#define RESORT_COUNT 16                 /* frames */
#define RESORT_SLIDE 20
static s32 sine(s32 degrees) {s32 at=degrees*(180-degrees);return 400*at/(40500-at);}       /* of 100, to 180 */
static s32 gliding(s32 from,s32 to,s32 tick,s32 frames) {return tick>=frames?to:from+(to-from)*sine(90*tick/frames)/100;}
static void resort_panel(const u8 *params)
{
    static s32 song,tick,begun,x,from,slid;
    s32 begin=!I32(MS_STATE+0x38),at=begin?I32(MS_STATE+0x62c)-1:I32(MS_STATE+0x2c),black=!begin && at==3,now=(s8)I32(MS_STATE+0x28),i;
    if (black)at=2;
    if (I32(params+0x14)<100) {song=-1;x=from=at*RESORT_PITCH;slid=RESORT_SLIDE;}
    if (now!=song || begin!=begun) {song=now;begun=begin;tick=0;}
    if (at>=0 && at<3 && x!=at*RESORT_PITCH) {from=gliding(from,x,slid,RESORT_SLIDE);x=at*RESORT_PITCH;slid=0;}
    if (I32(params+0x14)>=100) {
        if (at>=0 && at<3)look_draw(params,RESORT_DECIDE,gliding(from,x,slid,RESORT_SLIDE),19,-18,100,0);
        for (i=0;i<3;i++) {
            s32 level=begin?0:panel_level(now,black && i==2?3:i);
            if (begin)look_draw(params,RESORT_SIGNS+i,i*RESORT_PITCH,-6,16,90,10);
            else if (level>0 && level<13)look_draw(params,LOOK_LEVELS+(i==at?12*(i+1):0)+gliding(1,level,tick,RESORT_COUNT)-1,i*RESORT_PITCH,2,10,90,10);
            LOOP_PAD();
        }
        if (tick<RESORT_COUNT)tick++;
        if (slid<RESORT_SLIDE)slid++;
    }
    if (at>=0 && at<3)look_draw(params,black?RESORT_BLACK:LOOK_BAR+3*begin+at,at*RESORT_PITCH,68,45,100,0);
}
#define RANDOM_ROW 124                  /* a wheel row that is no song: this and above */
/* Lincle's panel, its callback at the corner of the arcade's clips, by its number_in and select_diff: the names and the levels come one
 * after the other, the chosen one's in colour; the mark behind them begins anew on a change. Its sprites (lincle_select.py) after the
 * levels: the names lit, the black ANOTHER's as the fourth, then dark; BEGINNER's three signs, the charge notes' mark, a folder's three, two for STEP UP's rows,
 * PLAYER 01 and 02 */
#define LINCLE_PITCH 80
#define LINCLE_DARK 4
#define LINCLE_SIGNS (LOOK_BAR+8)
#define LINCLE_FOLDER (LOOK_BAR+12)
#define LINCLE_PLAYED (LOOK_BAR+15)      /* on a row of STEP UP: played, cleared */
#define LINCLE_PLAYERS (LOOK_BAR+17)
#define LINCLE_MARK 50                  /* 303's animation */
#define SELECT_CONTAINER 0x12f
#define MARK_ANEW 90
#define MARK_LOOP 120
#define MARK_LENGTH 360
#define NAMES_COME 85
#define LEVELS_COME 110
static void lincle_panel(const u8 *params)
{
    static s32 song,tick,begun,came,mark,was;
    s32 party=party_on(),begin=!I32(MS_STATE+0x38),at=begin?I32(MS_STATE+0x62c)-1:I32(MS_STATE+0x2c),black=!begin && at==3,now=(s8)I32(MS_STATE+0x28),folder=now>=RANDOM_ROW,i,own,off;
    if (party)begin=black=0,at=party_row_chart();
    if (black)at=2;
    if (I32(params+8)<0) {came=mark=0;was=at;song=-1;return;}
    if (now!=song || begin!=begun) {song=now;begun=begin;tick=0;}
    if (at!=was) {was=at;if (came)mark=MARK_ANEW;}
    for (i=0;i<3 && came>LEVELS_COME;i++) {
        s32 level=begin || folder?0:party?song_level(now,0,i):panel_level(now,black && i==2?3:i),lit=i==at;
        u32 sprite=begin?LINCLE_SIGNS+i:folder?lit?LINCLE_FOLDER+i:0:level>0 && level<13?LOOK_LEVELS+(lit?12*(i+1+(black!=0)):0)+gliding(1,level,tick,RESORT_COUNT)-1:0;
        off=came-LEVELS_COME;off=off<10?off:10;
        if (sprite)look_draw(params,sprite,i*LINCLE_PITCH,(begin?-139:-135),(begin?-314:-312)+10-off,off*10,100-off*10);
        LOOP_PAD();
    }
    for (i=0;i<3 && !begin;i++) {
        off=came-NAMES_COME-5*i;off=off<15?off:15;own=off*100/15;off=10-off*10/15;
        if (own>0)look_draw(params,LOOK_BAR+(i==at?i+(black && i==2):LINCLE_DARK+i),i*LINCLE_PITCH,off-84,off-275,own,100-own);
        LOOP_PAD();
    }
    if (at>=0 && at<3)animation_draw(SELECT_CONTAINER,LINCLE_MARK,mark,0,122+at*LINCLE_PITCH,281,100,100,100,I32(params+0x3c));
    if (tick<RESORT_COUNT)tick++;
    if (came<=LEVELS_COME+10)came++;
    if (++mark>=MARK_LENGTH)mark=MARK_LOOP;
}
/* the marker on Lincle's track, whose middle follows the bends of it (the arcade's 10024000); y as the game has it, from its top */
#define MARKER_TOP 123
#define MARKER_WAY 212
void lincle_marker(u32 sprite,s32 x,s32 y,s32 wide,s32 high,s32 px,s32 py,s32 own,s32 under,s32 blend,const short *clip,s32 layer)
{
    y=66+(y-MARKER_TOP)*330/MARKER_WAY;
    x=y<66?626:y<79?626-(y-66)*7/13:y<197?619:y<210?619+(y-197)*2/13:y<254?621:y<267?621-(y-254)*2/13:y<389?619:y-389+619;
    BADGE_DRAW_AT(sprite,x-8,y-11,wide,high,px,py,own,under,blend,clip,layer);
}
/* the texts beside its wheel from the left, in Lincle's to the right, as its arcade has them, and the mark of the stage at the screen's edge */
#define STAGE_ART 0x12e008eu            /* container 302, after its own: the stages after the choice, the difficulties, the marks */
#define STAGE_LEVELS (STAGE_ART+6)
#define STAGE_BEATS (STAGE_ART+11)
#define STAGE_FIRST 3                   /* the game's sprites for the stages: EXTRA, FINAL, 2nd, 3rd, 4th, 1st */
#define RESORT_BEAT 97
#define RESORT_TEXT 100                 /* the folder's kind and name; the song's genre, title, artist */
static s32 stage_sprite(void)
{
    s32 stage=I32(MS_STATE+0x34),n=stage<0?-1:(s32)(STAGE_SPRITES[stage]&0xffff)-STAGE_FIRST;
    return n>5?-1:n;
}
/* In OMNIMIX the signs stand where the arcade's longest titles end: how far a song's texts, all three, go to the left for them, which keeps
 * them off the dial under their place where it can be */
#define TEXT_LEFT 87
#define TEXT_END (RM_ACTIVE(RM_DJLEVEL)?308:343)
#define TEXT_STEP 33
static s32 text_step(s32 song)
{
    const u32 sprite[3]={spr_panel_genre(song),spr_panel_big(song),spr_panel_artist(song)};
    s32 i,most=0;
    if (skin.home_game)return 0;
    for (i=0;i<3;i++) {
        short size[4];
        LOOP_PAD();
        if ((s32)sprite[i]<=0)continue;
        sprite_size(sprite[i],size);
        if (TEXT_LEFT+size[2]-TEXT_END>most)most=TEXT_LEFT+size[2]-TEXT_END;
    }
    return most<TEXT_STEP?most:TEXT_STEP;
}
/* EX-HARD CLEAR's: HARD CLEAR's title with the badge before it, and without the pieces of EMPRESS's titles that ReMOD puts there */
static void exhard_title(u32 sprite,u8 *params)
{
    u8 copy[64];
    s32 wide=I32(params+0x18),zoom=wide?I32(params+0x10)*TITLE_WIDTH/(wide+EX_WIDTH):I32(params+0x10);
    I32(params+0x10)=zoom;
    if (!wide)I32(params+8)+=(EX_WIDTH-EX_OVERLAP)*zoom/100;                                 /* it stands by its left end */
    memcpy_(copy,params,sizeof copy);
    I32(copy+8)-=(wide-EX_OVERLAP)*zoom/100;I32(copy+0x18)=EX_WIDTH;
    I32(MS_STATE+0x30)=32;
    BADGE_DRAW(sprite,2,params);
    I32(MS_STATE+0x30)=RM_EXH_FOLDER;
    BADGE_DRAW(sdb.badge[4],2,copy);
}
static s32 resort_text(u8 *params,s32 kind)
{
    static const signed char beat[6]={-1,2,1,2,2,0};
    s32 id=I32(MS_STATE+0x30),song=(s8)I32(MS_STATE+0x28),stage;
    u32 sprite;
    if (kind==RESORT_BEAT) {
        stage=stage_sprite();
        if (stage<0)sprite=STAGE_BEATS+3;
        else {if (beat[stage]<0)return 1;sprite=STAGE_BEATS+beat[stage];}
        BADGE_DRAW(sprite,2,params);
        return 1;
    }
    kind-=RESORT_TEXT;
    if (kind<0 || kind>4)return 0;
    sprite=kind==0?FOLDER_KIND[folder_kind(id)]:kind==1?folder_title(id):kind==2?spr_panel_genre(song):kind==3?spr_panel_big(song):spr_panel_artist(song);
    if ((s32)sprite<=0)return 1;
    I32(params+0x18)=I32(params+0x38)=0;
    if (look_is(GAME_LINCLE)) {short size[4];sprite_size(sprite,size);I32(params+0x18)=size[2];}
    else if (kind>1)I32(params+8)-=text_step(song);
    if (kind==1 && id==RM_EXH_FOLDER && sdb.badge[4]) {exhard_title(sprite,params);return 1;}
    BADGE_DRAW(sprite,2,params);
    return 1;
}
static void look_panel(const u8 *params)
{
    if (skin.home_game==GAME_LINCLE) {lincle_panel(params);return;}                         /* STEP UP too */
    if (party_on()) {look_fans(params);return;}
    if (skin.home_game==GAME_RESORT) {resort_panel(params);return;}
    static const u8 plate[7]={56,55,53,54,52,57,58};                                        /* N H A X, then BEGINNER's */
    static const signed char ends[2][3][2]={{{74,-25},{31,31},{68,31}},{{105,-25},{46,31},{104,31}}};       /* the strip under it, the bar, its left end */
    static s32 was=-1,shown,from,tick;
    s32 arcade=skin.home_game==GAME_SIRIUS,pitch=arcade?ARCADE_PITCH:LOOK_PITCH;
    const signed char (*box)[2]=LOOK_BOX[arcade?3:skin.menu_look-1],(*end)[2]=ends[arcade];
    s32 begin=!I32(MS_STATE+0x38),slots=begin || arcade?3:I32(MS_STATE+0x38)+2,at=I32(MS_STATE+0x2c),black=0,song=(s8)I32(MS_STATE+0x28),dp=select_dp(),i,x,lit;
    if (begin)at=I32(MS_STATE+0x62c)-1;
    else if (arcade && at==3)black=at--;                                                    /* the black ANOTHER, in ANOTHER's place */
    if (arcade && I32(params+0x18)) {                                                       /* it comes in, without its levels */
        static s32 came;
        s32 own=I32(params+0x20),under=I32(params+0x24),out;
        if (I32(params+8)<0)came=0;
        out=came-30;out=out<0 || out>20?0:out<10?out:20-out;came++;
        look_draw(params,LOOK_UNDER_LEFT,out*7/10,end[0][0],end[0][1],own,under);
        look_draw(params,LOOK_BAR+begin,0,end[1][0],end[1][1],own,under);
        look_draw(params,LOOK_LEFT,-out*24/10,end[2][0],end[2][1],own,under);
        return;
    }
    if (event_inside)look_keys(params,song);
    x=at*pitch;
    for (i=0;i<slots;i++) {
        s32 which=black && i==at?black:i,level=begin?0:panel_level(song,which);
        u32 sprite=begin || arcade || song_catalog_row(song)<0?0:chart_badge(song,dp,MIXED_DIFFS[i]);
        if (sprite)look_draw(params,sprite,i*pitch,box[0][0],box[0][1],100,0);
        if (level>0 && level<13)look_draw(params,LOOK_LEVELS+(i==at?(which+1)*12:0)+level-1,i*pitch,box[2][0],box[2][1],100,0);
        LOOP_PAD();
    }
    if (at<0 || at>=slots)return;
    lit=begin?4+at:at+(black!=0);
    if (!look_is(GAME_SIRIUS)) {
        look_draw(params,LOOK_DECIDE,x,box[1][0],box[1][1],100,0);
        look_draw(params,LOOK_SPRITE+plate[lit],x,box[3][0],box[3][1],100,0);
        return;
    }
    if (was!=x || shown!=lit) {from=was<0?x:from+(was-from)*(tick<LOOK_SLIDE?tick:LOOK_SLIDE)/LOOK_SLIDE;was=x;shown=lit;tick=0;}
    {
        s32 slid=tick<LOOK_SLIDE?tick:LOOK_SLIDE,out=slid<LOOK_SLIDE/2?slid:LOOK_SLIDE-slid,phase=tick%LOOK_PULSE,light;
        light=1+(phase<LOOK_PULSE/2?phase:LOOK_PULSE-phase)*99/(LOOK_PULSE/2);                /* DIF_ROOP's: 1..100..1 */
        x=from+(x-from)*slid/LOOK_SLIDE;
        look_draw(params,LOOK_DECIDE,x,box[1][0],box[1][1],light/2,100);
        look_draw(params,LOOK_DECIDE,x,box[1][0],box[1][1],100,0);
        if (black)look_draw(params,LOOK_COLOUR+lit,x,box[3][0],box[3][1]-1,30*light/100,100);        /* no light can make a box dark: that one is over it, its pulse in front */
        look_draw(params,LOOK_SPRITE+plate[lit],x,box[3][0],box[3][1],black?100:light*light/100,black?0:100);        /* it pulses itself and in a pulsing place; all of it is added */
        if (!black)look_draw(params,LOOK_COLOUR+lit,x,box[3][0],box[3][1]-(arcade && lit>1),30*light/100,100);
        look_draw(params,LOOK_UNDER_LEFT,out*11/4,end[0][0],end[0][1],100,0);
        look_draw(params,LOOK_BAR+begin,0,end[1][0],end[1][1],100,0);
        look_draw(params,LOOK_LEFT,-out*18/4,end[2][0],end[2][1],100,0);
    }
    tick=tick<LOOK_PULSE*2-1?tick+1:LOOK_PULSE;
}

/* the score window's lamp: at the left in the arcades, where the game puts its right end at LAMP_WIDTH */
#define LAMP_WIDTH 87
#define PERFECT 7
#define PERFECT_SPRITE 0xa6
#define EX_BEFORE 26                    /* ReMOD writes EX- 30 px before HARD CLEAR, where the arcades' window has no room */
void score_lamp(u8 *record,s32 x,s32 y,s32 opacity)
{
    if (skin.menu_look && I32(record)<RANDOM_ROW) {
        short size[4];                                                                      /* .., .., width, height */
        s32 lamp=score_lamp_of(I32(record+12));
        sprite_size(lamp==PERFECT?PERFECT_SPRITE:LAMP_SPRITES[lamp],size);
        x+=size[2]-LAMP_WIDTH;
        if (lamp==5 && RM_ACTIVE(RM_EXHARD) && score_exhard_of(I32(record+12)))x+=EX_BEFORE;
    }
    SCORE_LAMP(record,x,y,opacity);
}

/* 0x190860, before the game draws one of song select's variable sprites: the panel's levels (0xa..0xc: A H N), gem
 * (0xd) and glow (0xe) move with the gems, and LEGGENDARIA's gem and level follow ANOTHER's.
 * Returns whether nothing is left for the game to draw. */
s32 select_draw(u8 *params)
{
    s32 type=I32(params),i,level,song,dp;
    if (type>=LOOK_OWN && type<LOOK_OWN+LOOK_PANEL)type=I32(params)-=LOOK_OWN;
    if (type==9 && MS_STATE)select_title(params);
    if (type==LOOK_PANEL && MS_STATE){look_panel(params);return 1;}
    if (type==LOOK_QPRO){qpro_select(I32(params+0x3c));return 1;}
    if (type==LOOK_ROAD){stepup_behind(I32(params+0x3c));return 1;}
    if (look_later())return MS_STATE && resort_text(params,type);
    if ((type==LOOK_NOTE || type==LOOK_NOTE+1) && MS_STATE) {
        s32 row=song_catalog_row((s8)I32(MS_STATE+0x28)),note=row<FIRST?-1:event_note(row-FIRST,type-LOOK_NOTE);
        if (note>=0)BADGE_DRAW(LOOK_NOTES+note,2,params);
        return 1;
    }
    if (type==SONG_TITLE && MS_STATE)return logo_with_title(params);
    if (type<0xa || type>0xe || !MS_STATE || !I32(MS_STATE+0x38))return 0;                    /* BEGINNER: as it was */
    I32(params+8)-=SLOT_SHIFT;
    I32(params+0x38)=0;                                                                     /* cut to its old place */
    if (I32(MS_STATE+0x38)==2) {
        if (type==0xd)badge_beside(params,LEGGENDARIA_GEM,SLOT_STEP,0,3);                   /* 4 px wider */
        level=I32(MS_STATE+0x62c+3*4);
        if (type==0xa && level>0 && level<13)badge_beside(params,*(u32 *)(unsigned long)(GEM_LEVELS+level*4),SLOT_STEP,0,0);
    }
    if (type!=0xa)return 0;
    song=(s8)I32(MS_STATE+0x28);
    if (song_catalog_row(song)<0)return 0;                                                  /* a folder, RANDOM */
    dp=select_dp();
    for (i=0;i<(I32(MS_STATE+0x38)==2?4:3);i++) {
        u32 sprite=chart_badge(song,dp,MIXED_DIFFS[i]);                                     /* on the gem's top left */
        if (song_level(song,dp,MIXED_DIFFS[i])<=0)shade_gem(params,i);
        if (sprite)badge_beside(params,sprite,(i-2)*SLOT_STEP-33,-28,-1);
        LOOP_PAD();
    }
    return 0;
}

/* Where a row goes and how much of it shows, for the hooks (songdb.S). In the looks of Resort Anthem and Lincle the rows are
 * 34 px apart where the game's are 28, and fade towards the ends; the chosen one is 5 px further left. Resort Anthem's are on a circle */
struct {s32 y,level;} row_at;
#include "wheel_motion.c"
#define ROW_MIDDLE 215
static s32 row_put(s32 x,s32 y,s32 above,s32 level,s32 folders)
{
    s32 from_chosen,d,far,bend;
    row_at.y=y;row_at.level=level;
    if (event_inside)return x+640;                                                          /* gems stand for the songs there */
    if (!look_later())return x;
    if (x>370)x=x<380?370:x-10;                                                            /* the game slides the chosen one out by itself */
    d=row_place(above+y,&from_chosen);far=d<0?-d:d;bend=far*far/16;
    row_at.y=ROW_MIDDLE+d-above;
    row_at.level=far>=8*ROW_PITCH?0:level*(512-far*far/ROW_PITCH*far/(ROW_PITCH*ROW_PITCH))/512;
    x+=6+row_comes(from_chosen,folders,&row_at.level);
    if (look_is(GAME_RESORT))x+=(far*far*64/1050-bend*bend/40410+32)/64;                /* 100 - 100 cos (far / 4 degrees) */
    return far<ROW_PITCH?x-(5*(ROW_PITCH-far)+ROW_PITCH/2)/ROW_PITCH:x;
}
/* the same for what the list of folders draws, by the address it returns to: ReMOD sends other rows this way too */
s32 folder_x(s32 x,s32 y,u32 from,s32 level)
{
    if (from>=0x21a330 && from<0x21b914)return row_put(x,y,0,level,1);
    row_at.y=y;row_at.level=level;
    return x;
}

/* the light over a chosen option, in SIRIUS's look: its yellow less what is under it instead of added to it, so that white
 * lettering on black turns black on yellow. list: the game's drawing list before it */
void option_lit(u32 *list)
{
    u32 *end=*(u32 *volatile *)0x2ad040;
    if (!ARCADE_WINDOW)return;
    for (;list<end;list+=4) {
        LOOP_PAD();
        if (list[2]==0x42 && list[0]==0x48)list[0]=0x84;                    /* ALPHA: Cs*As+Cd -> (Cs-Cd)*As */
    }
}

/* the box under the option windows that ReMOD v0.5.3 draws for its own page (0x20f088), in SIRIUS's look: the arcade's frame
 * and picture (sirius_screens.py) with ReMOD's texts (its heading as launcher/remod_heading.h letters it) */
#define OPTION_BOX (0x1290000u+77)
#define REMOD_ART(at) ((const void *)(unsigned long)(at))
void option_box(u32 box,s32 x,s32 y,s32 wide,s32 high,s32 px,s32 py,s32 own,s32 under,s32 blend,const short *clip,s32 layer)
{
    short size[4];
    sprite_size(OPTION_BOX,size);
    if (size[2]!=177 || size[3]!=85) {REMOD_BOX(box,x,y,wide,high,px,py,own,under,blend,clip,layer);return;}      /* art made before it */
    REMOD_DRAW(REMOD_ART(0xe1c40),x+50,y+2,layer-1,100,0,clip,100);
    REMOD_DRAW(REMOD_ART(0xe1c30),x+52,y+42,layer-1,100,0,clip,100);
    BADGE_DRAW_AT(OPTION_BOX,x,y,100,100,0,0,100,0,2,clip,layer);
}

/* the menu of FREE has no 3D of its own */
#define MODEL_LOAD ((void (*)(s32))0x14c530)
#define FREE_MODEL 461
#define FREE_LAYER 27
extern u32 club_shown(s32 layer);
void free_model(void)
{
    if(!look_is(GAME_SIRIUS))return;
    event_scene(0);
    MODEL_LOAD(FREE_MODEL);
}
void free_background(void)
{
    if(look_is(GAME_SIRIUS))club_shown(FREE_LAYER);
}

/* Mode select in SIRIUS's look: the arcade's wheel, whose middle is the chosen mode, where EMPRESS moves a frame along a list
 * (the container's own list is empty). After the container's own animations (sirius_screens.py): the band behind it, the
 * boxes as they stand, as they turn up and down, then the names, small, middling and big. */
#define MODE_CONTAINER 459
#define MODE_NAMED (MODES+1)
#define MODE_ROWS ((s32)skin.modes[15])
#define MODE_BAND 89
#define MODE_ROW_LIGHT 89               /* resort_screens.py: the parts of the list, then the names */
#define PANEL_PARTS 4                   /* the light round the chosen one, the upper and the lower part, the machine on it; then the names */
#define MODE_BOXES 90
#define MODE_NAMES 93
#define OVAL_RING 89                    /* lincle_screens.py: the light round the chosen one, as it goes; the ovals dark, lit, lit in halves, two of each; the names, lit and dark */
#define OVAL_SHAPES 91
#define OVAL_NAMES 99
#define MODE_PARTY_NAME (skin.home_game==GAME_RESORT?MODE_ROW_LIGHT+PANEL_PARTS+MODE_NAMED:skin.home_game==GAME_LINCLE?OVAL_NAMES+2*MODE_NAMED:MODE_NAMES+3*MODE_NAMED)
#define MODE_PARTY_TEXT 241
#define MODE_LAYER 9                    /* the names; under the screen's frame (8) */
#define MODE_TURN 15                    /* frames to the next mode */
#define MODE_STEP 60                    /* the way there */
#define MODE_OPEN 22                    /* the screen's frame from which it opens */
static s32 mode_party;                  /* it is the chosen one */
u32 mode_now;                           /* the chosen mode as the game numbers them (songdb.S mode_hook) */
static s32 party_there(void) {return skin.home_game && sdb.event && sdb.event->party.file[0][1]!=0;}
/* The game's list goes by rows, which the launcher has put in place of all its modes (launcher/modes.h) */
static s32 row_mode(s32 row) {return skin.modes[row];}
static s32 mode_row(s32 mode)
{
    s32 row;
    for (row=0;row<MODE_ROWS;row++) {if (skin.modes[row]==mode)return row;LOOP_PAD();}
    return -1;
}
/* 0x1958d0 as mode select starts after a game or a save's: the mode played last, FREE where that one is gone */
s32 mode_start(const u8 *save)
{
    s32 row=mode_row(save[4]==MODE_BEGINNER && mode_party?MODE_PARTY:save[4]);
    return row<0?mode_row(MODE_FREE):row;
}
/* What the game has of PARTY MODE: the animation of its name, the sprite of what it says about it, the flow */
#ifndef MODE_GAME
#define MODE_GAME(row) ((u32 *)(0x25c3e0+(row)*32))
#define MODE_FLOW ((u32 *)(0x264d70+MODE_BEGINNER*4))
#endif
static s32 mode_chosen(const u8 *state)
{
    static u32 flow;
    s32 row=(I32(state+0x24)+I32(state+0x28))%MODE_ROWS,own=mode_row(MODE_PARTY);
    mode_party=row==own;
    mode_now=mode_party?MODE_BEGINNER:row_mode(row);
    if (own<0)return row;
    if (!flow)flow=*MODE_FLOW;
    MODE_GAME(own)[2]=MODE_CONTAINER<<16|MODE_PARTY_NAME;
    MODE_GAME(own)[7]=MODE_CONTAINER<<16|MODE_PARTY_TEXT;
    *MODE_FLOW=mode_party?0x2d:flow;
    return row;
}
/* EMPRESS's small signs along the foot: as many as there are modes, in the middle */
#define MODE_SIGN 45
#ifndef mode_sign_draw
#define mode_sign_draw ((void (*)(const u8 *,s32,u8 *))0x158d60)
#endif
void mode_sign(const u8 *scene,s32 row,u8 *params)
{
    s32 x=I32(params+8);
    if (row>=MODE_ROWS)return;
    I32(params+8)=x+(MODES-MODE_ROWS)*MODE_SIGN/2;
    mode_sign_draw(scene,row,params);
    I32(params+8)=x;
}
/* Resort Anthem's list of modes (its mode_wait, mode_up, mode_down and mode_in): five panels, the chosen one open. They go on to the next
 * place in 15 frames, evenly; in the first 10 of them the one that leaves closes and the one that comes opens. The arcade takes no key
 * meanwhile, the game does: what is left of the way is then added to the new one. A panel is its upper and its lower part; what is drawn
 * first is in front. */
#define PANEL_COME 60                   /* the screen's frame from which they come in from the right */
#define PANEL_SIGNS 20                  /* .. and OK and EXIT come */
#define PANEL_LAYER 7                   /* in front of the screen's frame */
#define MODE_PLATES (MODE_ROW_LIGHT+PANEL_PARTS+MODE_NAMED+2)      /* the players' */
#define OVAL_PLATES (OVAL_NAMES+2*MODE_NAMED+5)        /* Lincle's */
static void panel_draw(u32 part,s32 x,s32 y,s32 own)
{
    mode_draw(MODE_ROW_LIGHT+part,0,1,x-160,y-90,100,100,own,PANEL_LAYER);                  /* its pictures stand round 160, 90: an animation ends at 0, 0 */
}
#include "mode_name.c"
static void mode_panels(const u8 *scene)
{
    static const short place[7][3]={{565,-35,0},{541,44,50},{517,124,100},{493,204,100},{517,316,100},{541,396,50},{565,476,0}};    /* the upper part's middle, opacity */
    static const short come[20]={262,247,230,213,195,178,160,143,127,111,95,80,66,53,41,30,20,12,6,2};
    static s32 was,left;                                                                    /* left: how far they still have to go, MODE_TURN to a place; + up */
    u8 *state=*(u8 *const *)(unsigned long)(scene+0x2d4);
    s32 frame=I32(scene+0x38),mode,rows,aside,far,k;
    mode=mode_chosen(state);rows=MODE_ROWS;
    k=(frame-PANEL_SIGNS)*8;
    if (k>0)mode_draw(MODE_ROW_LIGHT+PANEL_PARTS+MODE_NAMED+1,0,1,0,0,100,100,k<100?k:100,PANEL_LAYER);       /* OK and EXIT, before the panels */
    mode_plates(frame);
    aside=frame-PANEL_COME;
    if (aside<=0) {was=mode;left=0;return;}
    aside=aside<20?come[aside]:0;
    if (was!=mode) {
        left+=(mode-was+rows)%rows==rows-1?-MODE_TURN:MODE_TURN;
        was=mode;
        if (left>3*MODE_TURN)left-=MODE_TURN;
        if (left<-3*MODE_TURN)left+=MODE_TURN;
    }
    far=left<0?-left:left;
    k=far>MODE_TURN?2:far?1:0;                                                              /* faster to catch up */
    left-=left<0?-k:k;
    if (frame>PANEL_COME+20)panel_draw(0,494,233,100);
    for (k=-2;k<9;k++) {
        s32 at=k*MODE_TURN+left,to=at/MODE_TURN,part=at%MODE_TURN,next=part?to+1:to,open,x,y,own;     /* between two places */
        if (at<0 || at>6*MODE_TURN) {LOOP_PAD();continue;}
        open=at-3*MODE_TURN;                                                                /* how far past the middle, or still to go there: */
        if (left<0)open=-open;
        open=open>0?MODE_TURN-open:MODE_TURN-5+open;
        open=open<0?0:open<10?open:10;
        x=place[to][0]+(place[next][0]-place[to][0])*part/MODE_TURN+aside;
        y=place[to][1]+(place[next][1]-place[to][1])*part/MODE_TURN;
        own=place[to][2]+(place[next][2]-place[to][2])*part/MODE_TURN;
        if (own>0) {
            panel_draw(PANEL_PARTS+row_mode((mode+k-3+2*rows)%rows),x,y,own);
            if (open)panel_draw(3,x,y,own/10);
            panel_draw(1,x,y,own);
            panel_draw(2,x,y+22+32*open/10,own);
        }
        LOOP_PAD();
    }
}
/* Lincle's six ovals (its mode_in, panel_change and list clips): the chosen one is another one, they go on by one only past the ends. */
#define OVALS 6
#define OVAL_COME 64                    /* the screen's frame from which they come, one after the other */
#define OVAL_CHOOSE 124                 /* .. from which the light comes round the chosen one */
#define OVAL_SIGNS 80
#define OVAL_SLIDE 10
#define OVAL_DECIDED (OVAL_NAMES+2*MODE_NAMED+2)       /* the light, then both shapes: so many frames */
#define OVAL_FRAMES 50
#define OVAL_NAME 40                    /* frames until a chosen one's name comes, which the dark one has made room for */
#define OVAL_STANDS 54                  /* .. until all of it stands */
#define OVAL_FADE 60                    /* .. and in so many the screen goes to black (0x10047352) */
#ifndef mode_black
#define mode_black(level) ((void (*)(s32,s32,s32,s32,s32,s32,s32,s32))0x12fec0)(0,0,640,480,level,100,0,0)
#endif
static s32 between(s32 tick,s32 from,s32 to) {return tick<=from?0:tick>=to?100:100*(tick-from)/(to-from);}
static void oval_draw(u32 animation,s32 t,s32 x,s32 y,s32 own) {mode_draw(animation,t,1,x-160,y-90,100,100,own,PANEL_LAYER);}        /* its middle; they stand at 160, 90 */
static void mode_ovals(const u8 *scene)
{
    static s32 was,first,left,tick,gone,decided,fade;            /* left: how far they still have to go on; gone: the place of the one before, -2 = the screen came with this one */
    u8 *state=*(u8 *const *)(unsigned long)(scene+0x2d4);
    s32 frame=I32(scene+0x38),mode,rows,at,part,k;
    mode=mode_chosen(state);rows=MODE_ROWS;
    decided=I32(state)&4?decided+(decided<OVAL_FRAMES-1):0;
    fade=decided?fade+(fade<OVAL_FADE):0;
    if (fade)mode_black(fade*100/OVAL_FADE);
    k=(frame-OVAL_SIGNS)*8;
    mode_plates(frame);
    if (k>0 && !decided)mode_draw(OVAL_NAMES+2*MODE_NAMED+1,0,1,0,0,100,100,k<100?k:100,PANEL_LAYER);
    if (frame<=OVAL_COME) {
        if (frame<=1 || (mode-first+rows)%rows>=OVALS)first=mode<OVALS?0:mode-OVALS+1;
        was=mode;gone=-2;left=0;
    }
    if (frame<=OVAL_CHOOSE && gone==-2)tick=-1;
    else tick++;
    if (was!=mode) {
        gone=(was-first+rows)%rows;was=mode;tick=0;
        at=(mode-first+rows)%rows;
        if (at>=OVALS) {
            k=at==rows-1?-1:1;
            first=(first+k+rows)%rows;gone-=k;left=k*100;
        }
    }
    if (left)left+=left>0?-100/OVAL_SLIDE:100/OVAL_SLIDE;
    for (part=0;part<3;part++) for (k=-1;k<=OVALS;k++) {                                          /* the arcade's layers 0x39 to 0x3b: the names, the light, the ovals */
        s32 row=(first+k+rows)%rows,shape=OVAL_SHAPES+(row%OVALS>=OVALS/2),x=100*k+left,own=100,come=frame-OVAL_COME-6*k,name,t;
        LOOP_PAD();
        if (k<0 || k==OVALS)own=k<0?left:-left;                                              /* the one that leaves goes out */
        else if (k==0 && left<0)own=100+left;
        else if (k==OVALS-1 && left>0)own=100-left;
        if (own<=0 || come<=0)continue;
        if (come<10) {own=own*come/10;x+=10-come;}
        at=row==mode;
        t=decided || gone==-2 || tick>OVAL_STANDS?OVAL_STANDS:tick;                                               /* chosen when the screen came: as it stands */
        if (part==0) {
            name=OVAL_NAMES+row_mode(row);
            if (!at)oval_draw(name+MODE_NAMED,0,58+x,216,gone==-2?own*between(frame,OVAL_COME+26,OVAL_COME+36)/100:own);
            else if (t>=OVAL_NAME)oval_draw(name,t-OVAL_NAME,58+x,216,own);
            else if (t<OVAL_NAME/2)oval_draw(name+MODE_NAMED,t,58+x,216,own);
        } else if (part==1) {
            if (at && decided)mode_draw(OVAL_DECIDED,decided,0,8+x,113,100,100,own,PANEL_LAYER);
            else if (at && tick>=0)mode_draw(OVAL_RING,tick,1,8+x,113,100,100,own,PANEL_LAYER);
            else if (k==gone && tick<35)mode_draw(OVAL_RING+1,tick,0,8+x,113,100,100,own,PANEL_LAYER);
        } else {
            if (at && decided)mode_draw(OVAL_DECIDED+1+shape-OVAL_SHAPES,decided,0,31+x,140,100,100,own,PANEL_LAYER);
            else if (at && t<27)oval_draw(shape+(t/3%2?6:4),0,70+x,192,own);
            else if (at && t>35)oval_draw(shape+2,0,70+x,192,own*between(t,35,50)/100);
            oval_draw(shape,0,70+x,192,own);
        }
    }
}
void mode_wheel(const u8 *scene)
{
    static const short place[9][3]={{240,-54,0},{330,26,0},{415,98,0},{430,149,1},{352,223,2},{430,313,1},{415,379,0},{330,438,0},{235,488,0}};     /* the arcade's MODE_WAIT and MODE_UP: not the middle of the boxes, there neither */
    static const u8 size[3]={57,100,143},half[3]={11,19,25};                                /* of the names: as wide as each other; half their height */
    static s32 was,left,rest;                                                               /* left: how far it still has to turn, + down */
    u8 *state=*(u8 *const *)(unsigned long)(scene+0x2d4);
    s32 frame=I32(scene+0x38),open=frame-MODE_OPEN,mode,rows,far,k;
    dellar_begin();
    if (I32(scene+0x2c)!=3)return;
    mode_chosen(state);
    if (look_is(GAME_RESORT)) {mode_panels(scene);return;}
    if (look_is(GAME_LINCLE)) {mode_ovals(scene);return;}
    if (!look_any())return;
    mode_draw(MODE_BAND,frame,0,0,0,100,100,100,MODE_LAYER+2);
    mode_name(frame);
    if (open<=0)return;
    if (open>10)open=10;
    mode=mode_chosen(state);rows=MODE_ROWS;
    if (frame<=MODE_OPEN+1) {was=mode;left=rest=0;}
    if (was!=mode) {                                                                        /* what is left of the turn before goes on in this one */
        left+=(mode-was+rows)%rows==rows-1?-MODE_STEP:MODE_STEP;
        was=mode;rest=0;
        if (left>3*MODE_STEP)left-=MODE_STEP;
        if (left<-3*MODE_STEP)left+=MODE_STEP;
    }
    far=left<0?-left:left;
    if (far)mode_draw(MODE_BOXES+(left>0?1:2),MODE_TURN-1-(far-1)%MODE_STEP*MODE_TURN/MODE_STEP,0,0,0,100,100,100,MODE_LAYER+1);
    else mode_draw(MODE_BOXES,rest++,1,0,0,100,100,100,MODE_LAYER+1);
    for (k=-2;k<11;k++) {
        s32 at=k*MODE_STEP+left,to=at/MODE_STEP,part=at%MODE_STEP,from;                     /* from one place towards the other */
        const short *a,*b;
        s32 own,zoom;
        if (at<=MODE_STEP || at>=7*MODE_STEP) {LOOP_PAD();continue;}
        if (left<0 && part) {to++;part-=MODE_STEP;}
        from=part?left<0?to-1:to+1:to;if (part<0)part=-part;
        a=place[to];b=place[from];
        own=((to>1 && to<7?100:0)*(MODE_STEP-part)+(from>1 && from<7?100:0)*part)/MODE_STEP;
        zoom=100*(size[a[2]]*(MODE_STEP-part)+size[b[2]]*part)/(MODE_STEP*size[a[2]]);
        if (own>0)mode_draw(MODE_NAMES+a[2]*MODE_NAMED+row_mode((mode+k-4+2*rows)%rows),0,0,(a[0]*(MODE_STEP-part)+b[0]*part)/MODE_STEP,
                            (a[1]*(MODE_STEP-part)+b[1]*part)/MODE_STEP+half[a[2]]*(10-open)/10,zoom,zoom*open/10,own,MODE_LAYER);
    }
    k=far>MODE_STEP?far/MODE_TURN:MODE_STEP/MODE_TURN;                                       /* as fast as the arcade's, faster to catch up */
    if (k>far)k=far;
    left+=left>0?-k:k;
}

/* A song that was won (event.c) has a light in its row until it is played, which pulses as the chosen row's does. Of one layer the game shows what it is given first over the
 * rest, and it gives the rows' bars last: the light waits until then, to be over the grey ones and under all that is on them */
s32 song_new(s32 slot);
static struct {short x,y,level,tall;} won_rows[24];
static u32 won_n;
static void won_row(const u8 *wheel,s32 song,s32 x,s32 y,s32 level,s32 tall)
{
    s32 row=sdb.won_row?song_catalog_row(song):-1;                                         /* a song past 127 arrives negative */
    if (row<FIRST || won_n>=sizeof won_rows/sizeof *won_rows || !song_new(row-FIRST))return;
    won_rows[won_n].x=x+I32(wheel+0x61c);won_rows[won_n].y=y+I32(wheel+0x620)+14*(100-tall)/100;
    won_rows[won_n].level=level;won_rows[won_n++].tall=tall;
}
/* The game's 10 + |sin(t / 24)| * 80 (0x1dc2c8), but never out: 35 to 100 */
static s32 row_pulse(u32 t) {return 35+65*sine(t*2387/1000%180)/100;}
/* before the bars are drawn; returns a bar's x */
s32 row_bar(const u8 *wheel,s32 x,s32 y,s32 shown)
{
    static const short screen[4]={0,0,640,480};
    s32 pulse=row_pulse(I32(wheel+0xe08));
    u32 i;
    for (i=0;i<won_n;i++) {
        s32 level=won_rows[i].level*pulse/100;
        BADGE_DRAW_AT(sdb.won_row+1,won_rows[i].x,won_rows[i].y,100,won_rows[i].tall,0,0,level,100-level,2,screen,I32(wheel+0x614));
        LOOP_PAD();
    }
    won_n=0;
    if (wheel==SELECT_WHEEL)return row_put(x,y,I32(wheel+0x620),shown,0);
    row_at.y=y;row_at.level=shown;
    return x;
}

/* STEP UP's: a song of its list was played or cleared, which goes on and off; over the row's level */
static void row_played(const u8 *wheel,s32 song,s32 d,s32 x,s32 y,s32 level,s32 tall)
{
    static const short screen[4]={0,0,640,480};
    s32 mark=stepup_mark(song,d),light=mark==2?20*sine(I32(wheel+0xe08)*2387/1000%180)/100:0;
    x+=I32(wheel+0x61c)+16;y+=I32(wheel+0x620)-5;
    if (light)BADGE_DRAW_AT(LINCLE_PLAYED+1,x,y,100,tall,0,0,light*level/100,100,2,screen,I32(wheel+0x614)-1);
    if (mark)BADGE_DRAW_AT(LINCLE_PLAYED+mark-1,x,y,100,tall,0,0,level,100-level,2,screen,I32(wheel+0x614)-1);
}

/* before a wheel row is drawn, so under it: its chart's badge, left of the title box or of ReMOD's score badge. It moves
 * as the box does: that slides from 380 to 370 on its way to the middle, where its frame reaches 6 px further, and
 * opens from `tall` % of its height. Returns the row's x */
s32 select_row(u8 *wheel,s32 row,s32 d,s32 x,s32 y,s32 level,s32 tall)
{
    static const short screen[4]={0,0,640,480};
    s32 song=(s8)wheel[row];
    u32 sprite;
    s32 slid=look_later() || x>=380?0:x<=370?10:380-x,at;                                   /* in the later arcades' looks its frame is in the row's own picture */
    if (wheel==SELECT_WHEEL)x=row_put(x,y,I32(wheel+0x620),level,0);
    else {row_at.y=y;row_at.level=level;}
    if (look_is(GAME_RESORT))row_at.y+=3*(100-tall)/100;                             /* its bars are 6 px higher */
    at=x;y=row_at.y;level=row_at.level;
    if (level>0 && !I32(wheel+0x5d4) && skin.home_game==GAME_LINCLE)row_played(wheel,song,d,x,y,level,tall);
    if (level>0 && !I32(wheel+0x5d4))won_row(wheel,song,x,y,level,tall);
    if (I32(wheel+0x5d4) || level<=0 || !(sprite=chart_badge(song,select_dp(),d)))return at;
    if (skin.home_game) {
        static const u8 back[]={17,20,28};                                                  /* of the row's x, by game */
        BADGE_DRAW_AT(LOOK_CN,x+I32(wheel+0x61c)-back[skin.home_game-1],I32(wheel+0x620)+y+4+(skin.home_game>=GAME_RESORT)+10*(100-tall)/100,100,tall,0,0,level,100-level,2,screen,I32(wheel+0x614));
        return at;
    }
    x+=I32(wheel+0x61c)-(score_shown(song,I32(wheel+0x5ec),d)?38:2+slid*6/10)-BADGE_W;
    BADGE_DRAW_AT(sprite,x,I32(wheel+0x620)+y+6+BADGE_H*(100-tall)/200,100,tall,0,0,level,100-level,2,screen,I32(wheel+0x614));
    return at;
}

/* 0x18c5e0 and 0x1952b4, a song was chosen: the later arcades have a clip of its own for two players, with a line for each (Resort Anthem's 0x1004f613, Lincle's 0x100536ef) */
void decide_clip(u8 *part,u32 clip,u32 flag)
{
    select_start(part,clip+(look_later() && select_style()>=4),flag);
}

/* 0x190180, before the game draws one of the variable sprites after a song was chosen: it has the texts only centred.
 * Returns whether the sprite was one of ours. */
s32 decide_draw(u8 *params)
{
    u32 kind=(u32)I32(params)-LOOK_TEXT,sprite;
    s32 song;
    if (!MS_STATE)return 0;
    if (look_later() && (kind==3 || kind==4)) {
        song=kind==3?stage_sprite():chosen_difficulty();
        if (song>=0)BADGE_DRAW((kind==3?STAGE_ART:STAGE_LEVELS)+song,2,params);
        return 1;
    }
    if (look_later() && kind==5) {BADGE_DRAW((look_is(GAME_RESORT)?RESORT_PLAYERS:LINCLE_PLAYERS)+(select_style()&1),2,params);return 1;}
    if (kind>2)return 0;
    song=I32(MS_STATE+0x28);
    sprite=kind==0?spr_panel_genre(song):kind==1?spr_panel_big(song):spr_panel_artist(song);
    I32(params+0x18)=I32(params+0x38)=0;
    BADGE_DRAW(sprite,2,params);
    return 1;
}

/* the song's or folder's text beside the wheel, by its animations (container 303): BPM, folder title, MUSIC NUMBER, song */
static void select_layout(u8 *scene)
{
    static const u8 info[]={2,3,4,0x10,0x18};
    u32 at,i;
    if (!INFO_SHIFT)return;
    for (at=0x9c;at<0xc0;at+=4) {
        u8 *part=*(u8 **)(scene+at);
        if (!part || (*(u32 *)part>>16)!=0x12f)continue;
        for (i=0;i<sizeof info;i++) {if (*(u16 *)part==info[i])*(short *)(part+8)=-INFO_SHIFT;LOOP_PAD();}
        LOOP_PAD();
    }
}
