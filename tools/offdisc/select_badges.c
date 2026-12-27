/* Song select's difficulty panel with four difficulties side by side (EMPRESS showed LEGGENDARIA, its black ANOTHER, in
 * ANOTHER's place once selected), and the CN / HCN / MSS badges on it and beside the song wheel's rows. The art and the
 * NORMAL and HYPER gems' new places are the launcher's (launcher/badges.h). */
#ifndef SELECT_BADGES_TEST
#define BADGE_DRAW ((void (*)(u32,s32,u8 *))0x12f9b0)                                       /* sprite, blend, params */
#define BADGE_DRAW_AT ((void (*)(u32,s32,s32,s32,s32,s32,s32,s32,s32,s32,const short *,s32))0x12fdd0)
#define song_level ((s32 (*)(s32,s32,s32))0x1e3860)                                       /* song, dp, difficulty */
#define SCORE_PLACES ((s32 *)0x2613c0)  /* x, y in one player's score window: EX SCORE, MAX COMBO, PLAY COUNT, MISS COUNT,
                                           DJ LEVEL, what is missing to the next, the lamp */
#define SCORE_COMBO ((void (*)(u8 *,s32,s32,s32))0x21dda0)
#define SCORE_MISS ((void (*)(u8 *,s32,s32,s32,s32))0x21dc60)
#define sprite_size ((void (*)(u32,short *))0x12fe80)                                        /* .., width, height */
/* the title table's address, in the code that reads it (0x190ca4 lui, 0x190ca8 addiu: the launcher moves it) */
static u32 folder_title(s32 id)
{
    return ((u32 *)(unsigned long)((*(u32 *)0x190ca4<<16)+(s32)*(short *)0x190ca8))[id];
}
#define ANIMATION_DRAW ((void (*)(u32,u32,u32,u32,const s32 *))0x135210)                       /* flag 1: over and over */
#define SELECT_WHEEL (*(const u8 **)0x2ad32c)                                                /* gp - 0x78c4 */
#define select_dp() (((s32 (*)(s32))0x1da1c0)(((s32 (*)(s32))0x1959a0)(((s32 (*)(void))0x1686f0)())))
#define score_shown(song,mode,d) remod_score(song,mode,d)
u32 spr_panel_big(s32),spr_panel_genre(s32),spr_panel_artist(s32);
static s32 remod_score(s32 song,s32 mode,s32 d)     /* ReMOD's DJ LEVEL VIEW has a badge for this row (0xfe080) */
{
    if (!RM_ACTIVE(RM_DJLEVEL))return 0;
    s32 save=((s32 (*)(s32,s32,s32,s32))0x19bca0)(((s32 (*)(void))0x168650)(),song,mode,d);
    return save && ((s32 (*)(s32))0x19d090)(save)<8;
}
#endif
#define SLOT_STEP 75                    /* from one gem to the next */
#define INFO_SHIFT 33                   /* genre, title, artist, BPM and MUSIC NUMBER: room for the wheel's badges */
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

/* The panel in SIRIUS's look: its own animations leave it to this, at the first box's middle. Sprites of container 303 as
 * sirius_menus.py numbers them; first drawn = in front. */
#define LOOK_SPRITE 0x12f0000u
#define LOOK_LEVELS (LOOK_SPRITE+246)   /* 1..12 in black, then as NORMAL, HYPER, ANOTHER and LEGGENDARIA */
#define LOOK_DECIDE (LOOK_SPRITE+30)
#define LOOK_PITCH 62
#define LOOK_PANEL 96                   /* a callback of our own: ReMOD moves the game's (0xfd540) */
#define OFF_SCREEN 1000
#define LOOK_TEXT 97                    /* after a song was chosen: its genre, title and artist from the left */
/* where a box has them, from its middle back: badge, DECIDE?, level, lit plate */
static const signed char LOOK_BOX[2][4][2]={{{33,30},{40,-23},{23,18},{29,27}},{{7,16},{18,-34},{13,-1},{45,27}}};     /* the second is Lincle's */
#define LOOK_LINCLE 3
static void look_draw(const u8 *params,u32 sprite,s32 slot,u32 what)
{
    const signed char *p=LOOK_BOX[skin.menu_look==LOOK_LINCLE][what];
    u8 copy[64];
    memcpy_(copy,params,sizeof copy);
    I32(copy+8)+=slot*LOOK_PITCH;I32(copy+0x18)=p[0];I32(copy+0x1c)=p[1];I32(copy+0x38)=0;
    BADGE_DRAW(sprite,2,copy);
}

static void look_panel(const u8 *params)
{
    static const u8 plate[7]={56,55,53,54,52,57,58};                                        /* N H A X, then BEGINNER's */
    s32 begin=!I32(MS_STATE+0x38),slots=begin?3:I32(MS_STATE+0x38)+2,at=I32(MS_STATE+0x2c),song=(s8)I32(MS_STATE+0x28),dp=select_dp(),i;
    if (begin)at=I32(MS_STATE+0x62c)-1;
    for (i=0;i<slots;i++) {
        s32 level=begin?0:I32(MS_STATE+0x62c+i*4);
        u32 sprite=begin || song_catalog_row(song)<0?0:chart_badge(song,dp,MIXED_DIFFS[i]);
        if (sprite)look_draw(params,sprite,i,0);
        if (i==at)look_draw(params,LOOK_DECIDE,i,1);
        if (level>0 && level<13)look_draw(params,LOOK_LEVELS+(i==at?(i+1)*12:0)+level-1,i,2);
        if (i==at)look_draw(params,LOOK_SPRITE+plate[begin?4+i:i],i,3);
        LOOP_PAD();
    }
}

/* the score window's second line: MAX COMBO, or MISS COUNT as in SIRIUS, whose window is narrower: what the game draws
 * after this line goes to its new places, its own MISS COUNT off the screen */
void score_line(u8 *record,s32 x,s32 y,s32 opacity)
{
    if (!skin.menu_look) {SCORE_COMBO(record,x,y,opacity);return;}
    SCORE_PLACES[4]=120;SCORE_PLACES[7]=OFF_SCREEN;
    SCORE_PLACES[8]=229;SCORE_PLACES[10]=214;SCORE_PLACES[12]=140;
    SCORE_MISS(record,x,y,opacity,2);                                                       /* 2: also without a play */
}

/* 0x190860, before the game draws one of song select's variable sprites: the panel's levels (0xa..0xc: A H N), gem
 * (0xd) and glow (0xe) move with the gems, and LEGGENDARIA's gem and level follow ANOTHER's.
 * Returns whether nothing is left for the game to draw. */
s32 select_draw(u8 *params)
{
    s32 type=I32(params),i,level,song,dp;
    if (type==9 && MS_STATE)select_title(params);
    if (type==LOOK_PANEL && MS_STATE){look_panel(params);return 1;}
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

/* a wheel row's x: Resort Anthem's wheel is bent, a circle of LOOK_CURVE px */
#define LOOK_SIRIUS 1
#define LOOK_BENT 2
#define LOOK_CURVE 650
#define LOOK_MIDDLE 217                 /* the chosen row's y */
static s32 bent(s32 x,s32 y)
{
    s32 d=y-LOOK_MIDDLE,q=d*d/16;
    return skin.menu_look!=LOOK_BENT?x:x+(d*d+q*q/(LOOK_CURVE*LOOK_CURVE/64)+LOOK_CURVE)/(2*LOOK_CURVE);
}
s32 row_x(const u8 *wheel,s32 x,s32 y)
{
    return wheel!=SELECT_WHEEL?x:bent(x,I32(wheel+0x620)+y);
}
/* the same for what the list of folders draws, by the address it returns to: ReMOD sends other rows this way too */
s32 folder_x(s32 x,s32 y,u32 from)
{
    return from>=0x21a330 && from<0x21b914?bent(x,y):x;
}

/* the scenery an arcade has in motion behind the wheel: 303's animation 36, under the menu and over the 3D background */
/* the light over a chosen option, in SIRIUS's look: its yellow less what is under it instead of added to it, so that white
 * lettering on black turns black on yellow. list: the game's drawing list before it */
void option_lit(u32 *list)
{
    u32 *end=*(u32 *volatile *)0x2ad040;
    if (skin.menu_look!=LOOK_SIRIUS)return;
    for (;list<end;list+=4) {
        LOOP_PAD();
        if (list[2]==0x42 && list[0]==0x48)list[0]=0x84;                    /* ALPHA: Cs*As+Cd -> (Cs-Cd)*As */
    }
}

#define LOOK_UNDER 36
#define LOOK_UNDER_LAYER 26
void look_under(void)
{
    static u32 tick;
    static s32 params[16];
    if (skin.menu_look<2)return;
    params[4]=params[5]=params[6]=100;params[13]=LOOK_UNDER_LAYER;
    ANIMATION_DRAW(303,LOOK_UNDER,tick++,1,params);
}

/* the menu of FREE has no 3D of its own */
#define MODEL_LOAD ((void (*)(s32))0x14c530)
#define FREE_MODEL 461
#define FREE_LAYER 27
extern u32 club_shown(s32 layer);
void free_model(void)
{
    if(skin.menu_look==LOOK_SIRIUS)MODEL_LOAD(FREE_MODEL);
}
void free_background(void)
{
    if(skin.menu_look==LOOK_SIRIUS)club_shown(FREE_LAYER);
}

/* before a wheel row is drawn, so under it: its chart's badge, left of the title box or of ReMOD's score badge. It moves
 * as the box does: that slides from 380 to 370 on its way to the middle, where its frame reaches 6 px further, and
 * opens from `tall` % of its height. Returns the row's x */
s32 select_row(u8 *wheel,s32 row,s32 d,s32 x,s32 y,s32 level,s32 tall)
{
    static const short screen[4]={0,0,640,480};
    s32 song=(s8)wheel[row];
    u32 sprite;
    s32 slid=x>=380?0:x<=370?10:380-x,at=x=row_x(wheel,x,y);
    if (I32(wheel+0x5d4) || level<=0 || !(sprite=chart_badge(song,select_dp(),d)))return at;
    x+=I32(wheel+0x61c)-(score_shown(song,I32(wheel+0x5ec),d)?38:2+slid*6/10)-BADGE_W;
    BADGE_DRAW_AT(sprite,x,I32(wheel+0x620)+y+6+BADGE_H*(100-tall)/200,100,tall,0,0,level,100-level,2,screen,I32(wheel+0x614));
    return at;
}

/* 0x190180, before the game draws one of the variable sprites after a song was chosen: it has the texts only centred.
 * Returns whether the sprite was one of ours. */
s32 decide_draw(u8 *params)
{
    u32 kind=(u32)I32(params)-LOOK_TEXT,sprite;
    s32 song;
    if (kind>2 || !MS_STATE)return 0;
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
    for (at=0x9c;at<0xc0;at+=4) {
        u8 *part=*(u8 **)(scene+at);
        if (!part || (*(u32 *)part>>16)!=0x12f)continue;
        for (i=0;i<sizeof info;i++) {if (*(u16 *)part==info[i])*(short *)(part+8)=-INFO_SHIFT;LOOP_PAD();}
        LOOP_PAD();
    }
}
