/* LANE BRIGHT, the sixth row of OPTIONS' EXTRA SETTINGS: how bright the lanes are, for both players, -10 to +10 with 0 the game's own
 * (launcher.cfg lanebright: 0 to 20 tenths). The row, its page and its words are put together from the page's own art; the page opens, changes
 * and closes as MOVIE BRIGHT's does. */
#define OPT_ART 193                     /* the container of OPTIONS, and of its help lines */
#define OPT_HELP 195
#define OPT(n) (OPT_ART<<16|(n))
#define OPT_PAGE I32(0x796bd4)          /* the page; its five variables */
#define OPT_EXTRA 6
#define EXTRA_BLINK I32(0x796a40)
#define EXTRA_TICK I32(0x796a44)
#define EXTRA_STATE I32(0x796a48)
#define EXTRA_ROW I32(0x796a4c)
enum {EXTRA_LIST=1,EXTRA_OPENS,EXTRA_OPEN,EXTRA_CLOSES};
#define LANE_ROW 5
#define OPT_NESTED 2                    /* a record's kind: an animation */
#ifndef LANE_OPTION_TEST
#define CONTAINERS_LOADED (*(u32 *)0x2ad030)
#define CONTAINER_AT(i) (0x34aa80+(i)*0x228)
#define extra_page ((s32 (*)(u8 *))0x1c4390)
#define extra_part ((void (*)(u8 *))0x1c4d70)
#define options_default ((void (*)(void))0x1cbbd0)
#define opt_help ((void (*)(u8 *,s32))0x1be380)
#define opt_sound(n) ((void (*)(u32))0x140260)(n)
#define opt_up() (((s32 (*)(void))0x130550)())
#define opt_down() (((s32 (*)(void))0x1304d0)())
#define opt_ok() (((s32 (*)(void))0x130490)())
#define opt_back() (((s32 (*)(void))0x130450)())
#define opt_start(part,clip) ((void (*)(u32,u32,u32))0x130d30)(part,clip,1)
#endif
/* A piece of the container's pictures: columns from..to of a sprite. Words end with a piece that has none */
struct piece {u16 sprite;u8 from,to;};
static const struct piece LANE_WHITE[]={{171,41,66},{230,1,14},{242,58,70},{204,59,134},{0}},LANE_LIT[]={{172,41,66},{231,1,14},{243,58,70},{205,59,134},{0}},      /* LA, N, E, BRIGHT */
    LANE_SMALL[]={{127,54,64},{127,17,27},{36,37,47},{127,39,49},{35,53,122},{0}};       /* .. with the heart after it */
static const struct piece LANE_HELP[]={{40,29,42},{21,16,45},{60,60,199},{0}};           /* "sets the brightness of the lanes" */
#define LANE_WIDE 125
#define LANE_HELP_WIDE 181

static s32 lane_value(void) {return (cs_live?cs_live:&customize)->value[0][0];}
static void opt_piece(const u8 *params,u32 sprite,s32 x,s32 y,s32 from,s32 to,s32 top,s32 bottom)
{
    u8 copy[64];
    short clip[4]={x,y+top,to-from,bottom-top};
    memcpy_(copy,params,sizeof copy);
    I32(copy+8)=x-from;I32(copy+12)=y;I32(copy+0x18)=I32(copy+0x1c)=0;I32(copy+0x38)=(s32)(unsigned long)clip;
    BADGE_DRAW(sprite,2,copy);
}
static s32 opt_word(const u8 *params,const struct piece *word,u32 container,s32 x,s32 y,s32 high)
{
    for (;word->to;word++) {opt_piece(params,container<<16|word->sprite,x,y,word->from,word->to,0,high);x+=word->to-word->from;LOOP_PAD();}
    return x;
}
/* -10..+10 from the large digits or the small ones, to the right of x, or around it */
static void opt_number(const u8 *params,s32 value,s32 x,s32 y,s32 small,s32 middle)
{
    static const struct piece sign[2][2]={{{297,3,15},{296,3,15}},{{356,0,10},{347,0,10}}},zero[2]={{286,7,17},{337,0,10}},ten[2]={{286,1,17},{338,2,19}};
    s32 far=value<0?-value:value;
    struct piece word[3]={{0}};
    u32 n=0;
    if (value)word[n++]=sign[small][value<0];
    word[n++]=!value?zero[small]:far==10?ten[small]:small?(struct piece){338+far,0,10}:(struct piece){286+far,3,15};
    if (n<2)word[n]=(struct piece){0};
    if (middle)x-=(word[0].to-word[0].from+(n>1?word[1].to-word[1].from:0))/2;
    for (u32 i=0;i<n;i++) {opt_piece(params,OPT(word[i].sprite),x,y,word[i].from,word[i].to,0,20);x+=word[i].to-word[i].from;LOOP_PAD();}
}
static void opt_params(u8 *params,s32 own,s32 layer)
{
    u32 i;
    for (i=0;i<64;i+=4) {I32(params+i)=0;LOOP_PAD();}
    I32(params+0x10)=I32(params+0x14)=100;I32(params+0x20)=own;I32(params+0x24)=100-own;I32(params+0x34)=I32(params+0x3c)=layer;
}

/* The list as it stands, comes and goes: its rows 44 px apart instead of 52, in the three animations that have it. Their records: kind, what,
 * .., the address of the places at +20 */
#define ROW_WAS 52
#define ROW_NOW 44
#define ROW_TOP 121
#define ROW_LAST 336                    /* the last one's words: they say that the container has just been loaded */
#define ROW_SEEN 1000                   /* animations can share a list of places: each once */
static void rows_closer(void)
{
    static const u8 lists[3]={0x68,0x69,0x6a};
    u8 *base=0,*at;
    u32 i,pass,fresh=0;
    for (i=0;i<CONTAINERS_LOADED && i<32;i++) {if (*(u32 *)(CONTAINER_AT(i)+0x210)==OPT_ART)base=*(u8 **)CONTAINER_AT(i);LOOP_PAD();}
    if (!base)return;
    for (pass=0;pass<3 && (!pass || fresh);pass++) for (i=0;i<3;i++) for (at=((u8 **)(base+I32(base+12)))[lists[i]];*(u16 *)at!=0xffff;at+=36) {
        short *key=*(short **)(at+20);
        LOOP_PAD();
        if (*(u16 *)at==OPT_NESTED || !key)continue;
        if (!pass)fresh|=key[2]==ROW_LAST;
        else if (pass==1 ? key[2]>=ROW_TOP+ROW_WAS && key[2]<ROW_TOP+5*ROW_WAS : key[2]>=ROW_SEEN)
            for (;key[0]!=-1;key+=4) {key[2]+=pass==1?ROW_SEEN:-ROW_SEEN-(key[2]-ROW_SEEN-ROW_TOP)/ROW_WAS*(ROW_WAS-ROW_NOW);LOOP_PAD();}
    }
}
/* 0x1c9ea8, where the page's animations ask what stands in a place: the last row's value (0x42) and light (0x41) bring the sixth row */
void extra_row(u8 *params)
{
    s32 id=I32(params),x=I32(params+8),y=I32(params+12);
    extra_part(params);
    if (id==0x41) {
        if (EXTRA_ROW==LANE_ROW)opt_word(params,LANE_LIT,OPT_ART,x,y+ROW_NOW,20);
        return;
    }
    if (id!=0x42)return;
    opt_word(params,LANE_WHITE,OPT_ART,x-421+106,y+ROW_NOW,20);
    opt_number(params,lane_value()-10,x,y+ROW_NOW,0,0);
    opt_piece(params,OPT(126),x-421+414,y+ROW_NOW-6,0,2,0,34);
    opt_piece(params,OPT(123),x-421+96,y+ROW_NOW-7,0,255,0,34);
    opt_piece(params,OPT(123),x-421+96+255,y+ROW_NOW-7,255,255+199,0,34);
}
/* 0x1ca748: what each page has, beside the list of pages */
#define SHEET_ROW (LANE_ROW*38)
void extra_sheet(u32 sprite,s32 blend,u8 *params)
{
    s32 x=I32(params+8),y=I32(params+12)+SHEET_ROW;
    BADGE_DRAW(sprite,blend,params);
    if (sprite!=OPT(26))return;
    opt_word(params,LANE_SMALL,OPT_ART,x+7,y,20);
    opt_number(params,lane_value()-10,x+270,y+14,1,0);
    opt_piece(params,OPT(127),x,y,0,255,28,34);
    opt_piece(params,OPT(127),x+255,y,255,301,28,34);
}
/* 0x1be4b8: a short help line, in the middle */
#define HELP_MOVIE (OPT_HELP<<16|60)    /* MOVIE BRIGHT's, which the sixth row has in the game's table */
void extra_help(u32 sprite,s32 x,s32 y,s32 wide,s32 high,s32 px,s32 py,s32 own,s32 under,s32 blend,const short *clip,s32 layer)
{
    u8 params[64];
    if (sprite!=HELP_MOVIE || OPT_PAGE!=OPT_EXTRA) {BADGE_DRAW_AT(sprite,x,y,wide,high,px,py,own,under,blend,clip,layer);return;}
    opt_params(params,own,layer);
    I32(params+0x24)=under;
    opt_word(params,LANE_HELP,OPT_HELP,x-LANE_HELP_WIDE/2,y,26);
}

/* The open page: MOVIE BRIGHT's scale, window and lines, in the window the game's play frame with its lanes as bright as chosen */
#define LANES 20                        /* the frame, and where its lanes are in it */
#define LANES_BLACK 43                  /* 64 x 64 */
enum {LANES_X=185,LANES_Y=133,LANES_LEFT=17,LANES_WIDE=250,LANES_HIGH=165,LANES_LAYER=11};
static s32 opt_fade(s32 tick,s32 from,s32 to) {return tick<=from?0:tick>=to?100:100*(tick-from)/(to-from);}
#define opt_clip(clip,tick,own,layer) animation_draw(OPT_ART,clip,tick,0,0,0,100,100,own,layer)
static void lane_page(s32 heading,s32 scale,s32 window,s32 chosen)
{
    static const short lanes[4]={LANES_X+LANES_LEFT,LANES_Y,LANES_WIDE,LANES_HIGH};
    s32 value=chosen,i,own;
    u8 params[64];
    if (heading>0) {opt_params(params,heading,LANES_LAYER);opt_word(params,LANE_WHITE,OPT_ART,320-LANE_WIDE/2,88,20);}
    if (scale>0) {
        opt_params(params,scale,LANES_LAYER);
        if (EXTRA_STATE==EXTRA_OPEN) {
            own=sine(EXTRA_BLINK*6%180);
            BADGE_DRAW_AT(OPT(273),160+value*15,368,100,100,0,0,own,100-own,2,0,LANES_LAYER);
        }
        for (i=0;i<=10;i+=5) {opt_number(params,2*i-10,170+i*30,393,0,1);LOOP_PAD();}
        BADGE_DRAW_AT(OPT(133),162,368,100,100,0,0,scale,100-scale,2,0,LANES_LAYER);
    }
    if (window>0) {
        /* as skin.lane_tint does it: the lanes and their lines times value / 10. What is more than once is added, what is less is black over them */
        own=value>10?(value-10)*window/10:(10-value)*window/10;
        if (value>10)BADGE_DRAW_AT(OPT(LANES),LANES_X,LANES_Y,100,100,0,0,own,100,2,lanes,LANES_LAYER);
        else if (own)BADGE_DRAW_AT(OPT(LANES_BLACK),lanes[0],lanes[1],LANES_WIDE*100/64+1,LANES_HIGH*100/64+1,0,0,own,100-own,2,lanes,LANES_LAYER);
        BADGE_DRAW_AT(OPT(LANES),LANES_X,LANES_Y,100,100,0,0,window,100-window,2,0,LANES_LAYER);
        opt_clip(0x9d,0,window,LANES_LAYER+1);
    }
}
static s32 lane_chosen;
static void lane_keep(void)
{
    menu_seed();
    menu.draft=menu_control.options;
    menu_customize=customize;
    menu_customize.value[0][0]=menu_customize.value[1][0]=lane_chosen;
    if (menu_save())return;
    customize=menu_customize;
    cs_apply();
}
/* 0x1c8ed8, SELECT's question was answered with YES: the game's own settings, and this one's */
void options_reset(void)
{
    options_default();
    lane_chosen=10;
    lane_keep();
}
/* 0x1ca96c, the page's every frame */
s32 extra_settings(u8 *page)
{
    s32 state=EXTRA_STATE,tick=EXTRA_TICK,step,result;
    rows_closer();
    if (state==EXTRA_LIST)cs_kept();
    if (EXTRA_ROW!=LANE_ROW || state<EXTRA_OPENS || state>EXTRA_CLOSES) {
        result=extra_page(page);
        if (EXTRA_ROW==LANE_ROW && EXTRA_STATE==EXTRA_OPENS && state==EXTRA_LIST)lane_chosen=lane_value();
        return result;
    }
    opt_help(page,I32(0x269db0+LANE_ROW*4));
    if (state==EXTRA_OPENS) {
        lane_page(opt_fade(tick,24,40),opt_fade(tick,20,32),opt_fade(tick,22,34),lane_chosen);
        opt_clip(0x6a,tick,100,LANES_LAYER+1);opt_clip(0xba,tick,100,LANES_LAYER+1);
        if (tick>=40) {EXTRA_STATE=EXTRA_OPEN;tick=-1;}
    } else if (state==EXTRA_CLOSES) {
        lane_page(100-opt_fade(tick,0,16),100-opt_fade(tick,10,22),100-opt_fade(tick,4,16),lane_chosen);
        opt_clip(0x69,tick,100,LANES_LAYER+1);opt_clip(0xbb,tick,100,LANES_LAYER+1);
        if (tick>=39) {EXTRA_STATE=EXTRA_LIST;tick=-1;opt_start(*(u32 *)0x796a74,OPT(0x68));}
    } else {
        lane_page(100,100,100,lane_chosen);
        opt_clip(0xbc,tick,100,LANES_LAYER+1);
        step=opt_up()?-1:opt_down()?1:0;
        if (step) {opt_sound(0x10012);lane_chosen=(lane_chosen+step+21)%21;EXTRA_BLINK=0;}
        if ((step=opt_ok()) || opt_back()) {
            opt_sound(step?0x10011:0x1000f);
            if (step)lane_keep();
            else lane_chosen=lane_value();
            EXTRA_STATE=EXTRA_CLOSES;tick=-1;
        }
    }
    EXTRA_TICK=tick+1;EXTRA_BLINK++;
    return 0;
}
