/* Without rivals (skin.rivals, launcher/rivals.h): nothing of them is shown, and what a save has of them stays in it. Included by songdb.c. */
#define TARGET_RIVALS 2                 /* of the score graph: 0 none, 1 the own best, these, 12 all of them, 13 to 15 the pacemakers */
#define TARGET_PACEMAKERS 13
/* 0x178380: what the score graph is set against */
s32 rival_target(const u8 *targets)
{
    s32 target=(s8)targets[4];
    return !skin.rivals && target>=TARGET_RIVALS && target<TARGET_PACEMAKERS?0:target;
}
/* MUSIC RECORDS begins with MY RECORDS, as there are no RIVAL RECORDS before it: 0x167948 and, as its parts are made,
 * 0x1675c8, 0x1675f4 and 0x16761c: the choice, and the ground in two parts, which is that of MY RECORDS */
#define RECORDS_ART 305
#define RECORDS_BAR 10                  /* the animation of the three choices: their lights and pictures, 166 px apart */
#define RECORDS_SHIFT 83
void records_begin(u8 *screen,u32 what)
{
    if (!skin.rivals)I32(*(u8 **)(screen+0x5d8)+8)=1;
    ((void (*)(u8 *,u32))0x155ca0)(screen,what);
}
u32 records_part(u32 a,u32 clip,u32 c,u32 d,u32 e,u32 f,u32 g)
{
    static const u8 gone[3][2]={{3,2},{3,5},{0,0x37}};                                      /* kind (0 picture, 3 callback) and number */
    u8 *at,*first=!skin.rivals && clip==(RECORDS_ART<<16|RECORDS_BAR)?container_clip(RECORDS_ART,RECORDS_BAR):0;
    u32 pass,i;
    if (!skin.rivals && !clip)clip=RECORDS_ART<<16|12;
    if (!skin.rivals && clip==(RECORDS_ART<<16|0x16))clip=RECORDS_ART<<16|11;
    for (pass=0;pass<2;pass++) for (at=first;at && *(u16 *)at!=0xffff;at+=36) {
        u32 kind=*(u16 *)at,what=*(u16 *)(at+2);
        short *key=*(short **)(at+20);
        LOOP_PAD();
        if (kind!=3 && (what<0x37 || what>0x39))continue;
        for (i=0;i<3;i++) {if (kind==gone[i][0] && what==gone[i][1])*(u16 *)(at+8)=*(u16 *)(at+10)=0x7fff;LOOP_PAD();}
        if (pass==(key[1]>=PLACE_SEEN))for (;key[0]!=-1;key+=4) {key[1]+=pass?-PLACE_SEEN-RECORDS_SHIFT:PLACE_SEEN;LOOP_PAD();}
    }
    return ((u32 (*)(u32,u32,u32,u32,u32,u32,u32))0x1310f0)(a,clip,c,d,e,f,g);
}
