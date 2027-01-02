/* Without rivals (skin.rivals, launcher/rivals.h): nothing of them is shown, and what a save has of them stays in it. Included by songdb.c. */
#define TARGET_RIVALS 2                 /* of the score graph: 0 none, 1 the own best, these, 12 all of them, 13 to 15 the pacemakers */
#define TARGET_PACEMAKERS 13
/* 0x178380: what the score graph is set against */
s32 rival_target(const u8 *targets)
{
    s32 target=(s8)targets[4];
    return !skin.rivals && target>=TARGET_RIVALS && target<TARGET_PACEMAKERS?0:target;
}
/* 0x1675c8, as MUSIC RECORDS makes its choice ready: without RIVAL RECORDS, which the launcher passes over (records_window), the two others
 * in the middle. The looks' own pictures have them there already */
#define RECORDS_ART 305
#define RECORDS_BAR 10                  /* the animation of the three: their lights and pictures, 166 px apart */
#define RECORDS_MINE 248                /* where the second one is then */
#define RECORDS_SHIFT 83
u32 records_choice(u32 a,u32 clip,u32 c,u32 d,u32 e,u32 f,u32 g)
{
    static const u8 gone[3][2]={{3,2},{3,5},{0,0x37}};                                      /* kind (0 picture, 3 callback) and number */
    u8 *at,*first=skin.rivals?0:container_clip(RECORDS_ART,RECORDS_BAR);
    u32 pass,i,there=0;
    for (pass=0;pass<3 && (!pass || there);pass++) for (at=first;at && *(u16 *)at!=0xffff;at+=36) {
        u32 kind=*(u16 *)at,what=*(u16 *)(at+2);
        short *key=*(short **)(at+20);
        LOOP_PAD();
        if (kind!=3 && (what<0x37 || what>0x39))continue;
        if (!pass) {there|=kind==3 && what==1 && key[1]==RECORDS_MINE;continue;}
        for (i=0;i<3;i++) {if (kind==gone[i][0] && what==gone[i][1])*(u16 *)(at+8)=*(u16 *)(at+10)=0x7fff;LOOP_PAD();}
        if (pass==1+(key[1]>=PLACE_SEEN))for (;key[0]!=-1;key+=4) {key[1]+=pass==1?PLACE_SEEN:-PLACE_SEEN-RECORDS_SHIFT;LOOP_PAD();}
    }
    return ((u32 (*)(u32,u32,u32,u32,u32,u32,u32))0x1310f0)(a,clip,c,d,e,f,g);
}
