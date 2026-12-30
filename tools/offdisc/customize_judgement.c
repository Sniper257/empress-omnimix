/* Only the native visual producers are interposed. Hit timing, counters,
 * clocks and native update/age decrements are left intact. */
unsigned long long cs_judge_visible_call(FS_ARGS){
 if(!cs_initialized)return CS_NATIVE(0x16a400,unsigned long long (*)(FS_ARGS))(FS_PASS);
 return skin.field[0].judge||skin.field[1].judge;
}
static unsigned long long cs_judge_call(u32 at,FS_ARGS){
 u32 hud=fs_word(0x2ad5e8),side=(u32)b;
 if(!cs_initialized||!hud||side>1)return CS_NATIVE(at,unsigned long long (*)(FS_ARGS))(FS_PASS);
 if(!skin.field[side].judge)return 0;
 short before=*(short *)(unsigned long)(hud+0x10c);
 *(short *)(unsigned long)(hud+0x10c)=cs_judge_y(hud,side);
 unsigned long long result=CS_NATIVE(at,unsigned long long (*)(FS_ARGS))(FS_PASS);
 *(short *)(unsigned long)(hud+0x10c)=before;return result;
}
unsigned long long cs_judge_bad(FS_ARGS){return cs_judge_call(0x1fe5a0,FS_PASS);}
unsigned long long cs_judge_good(FS_ARGS){return cs_judge_call(0x1fe690,FS_PASS);}
unsigned long long cs_judge_pgreat(FS_ARGS){return cs_judge_call(0x1fe8f0,FS_PASS);}

#define CS_EX_SCORE(side) CS_NATIVE(0x204140,u32 (*)(u32))(side)
extern unsigned long long cs_score_body(FS_ARGS);
unsigned long long cs_score_call(FS_ARGS){
 if(PLAY_PREVIEW_ACTIVE())return CS_EX_SCORE((u32)a);
 return cs_score_body(FS_PASS);
}
/* EX SCORE in place of the score: its last four digits' places on 1P's side, its first four on 2P's (label to the right).
 * The routines and the counter at play + 0x254 are those of the game's own score and max combo. */
static u32 ex_score_hud(u32 side,const s32 *node){
 if(!cs_ex_score())return 0;
 if(!(CS_NATIVE(0x202eb0,u32 (*)(void))()&(1u<<side)))return 1;
 u32 counter=fs_word(0x2ad5e8)+0x254;
 s32 step=skin.home_game==GAME_RESORT?14:15; /* from digit to digit: launcher/main.c, RESORT_SCREENS */
 CS_NATIVE(0x210ad0,void (*)(u32,u32,u32,s32,s32,u32))(counter,4,step,node[8],node[15],0x281b10);
 fs_word(counter+0x3c)=0x3e99999a; /* 0.3, a float argument there: how bright its leading zeros are */
 CS_NATIVE(0x210c10,void (*)(u32,u32,s32,s32))(counter,CS_EX_SCORE(side),node[2]+(side?0:2*step),node[3]);
 return 1;
}
