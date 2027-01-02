/* Native artwork only. Ordinary PLAY resolves choices during construction;
 * the preview may explicitly change resident effect families without I/O. */
static struct {s32 turn[2],bomb[2];u32 cover[2],filter,custom_cover;const struct custom_art_pack *custom_bomb[2],*custom_turn;u32 pick[3];s32 roll[2];u32 cover_pack;u8 native[2];} ca;
u32 ca_particle_scale=100;
/* the chosen lane beams for beam_hook (songdb.S), of each field's turntable, white key and blue key; animation 0 = the game's */
struct beam_art {u32 animation,width;s32 dy;u32 height;} beam_art[2][3];
/* A kind's container (skin.beam_fid's numbers) at an owner's length: the arcade's own for it, or 0 */
static u32 ca_beam_cut(u32 fid,u32 length){
 static const u8 kind[3]={LANE_BEAM_KIND,LANE_BEAM_SHORT_KIND,LANE_BEAM_VERY_SHORT_KIND};
 const struct custom_art_catalog *c=skin.custom_art;const struct custom_art_pack *p;u32 at=0;if(!length||!fid||!c||c->version!=CUSTOM_ART_VERSION)return fid;
 for(u32 k=0;k<LANE_BEAM_KIND;k++){LOOP_PAD();at+=c->count[k];}
 for(u32 i=0;i<c->count[LANE_BEAM_KIND];i++){LOOP_PAD();if(c->packs[at+i].fid==fid)return (p=cs_pack(kind[length],c->packs[at+i].id))?p->fid:0;}
 return 0;
}
static __attribute__((noinline)) u32 ca_beam_fid(u32 fid,u32 length){u32 cut=ca_beam_cut(fid,length);return cut?cut:fid;}
static void ca_beam_show(u32 field,u32 fid,u32 length){
 static const u8 narrow[3]={61,65,59};                        /* narrow lanes' width for the wide art */
 u32 wide=!(*(u8 **)0x2ad5e8)[5],cut=ca_beam_cut(fid,length),height=cut?100:cs_beam_percent(length);if(!cut)cut=fid;
 for(u32 k=0;k<3;k++){LOOP_PAD();beam_art[field][k]=(struct beam_art){cut?cut<<16|k:0,wide?100:narrow[k],256*(100-(s32)height)/100,height};}
}
static __attribute__((noinline)) void ca_beams_show(u32 fid,u32 length){for(u32 s=0;s<2;s++){LOOP_PAD();ca_beam_show(s,fid,length);}}
static u32 ca_beam_length(u32 field){return cs_beam_length(cs_dp()?0:field);}
#ifdef PLAY_LIFT
u32 lift_particle_y;
#endif
static const struct cs_preferences *ca_prefs(void){return cs_live?cs_live:&customize;}
static u32 ca_random(u32 n){return CS_NATIVE(0x1d7aa0,u32 (*)(u32))(n);}
/* one of a category's first n choices that the player has */
static u32 ca_random_of(u32 category,u32 n){u32 v;do{v=ca_random(n);LOOP_PAD();}while(!shop_open(category,v));return v;}
/* Keep this tiny resolver at its call sites. Outlining it solely to share with
 * the preview would spend the full-library resident tail needed by MPEG. */
static __attribute__((always_inline)) inline u32 ca_cover_resolve(u32 v){
 if(v!=36)return v;
 for(u32 retry=0;retry<11;retry++){u32 r=ca_random(36);if(r!=2&&r!=10&&r!=15)return r;LOOP_PAD();}
 return 0;
}
/* OMNIMIX: RANDOM is one of all the explosions, and of all the lane covers */
static void ca_roll(void){
 const struct custom_art_catalog *c=skin.custom_art;u32 own=c&&c->version==CUSTOM_ART_VERSION,bursts=own?c->count[1]:0,covers=own?c->count[2]:0,cover=ca_prefs()->art[0][2];
 for(u32 s=0;s<2;s++){LOOP_PAD();s32 v=ca_prefs()->art[s][1];if(v<0)v=cs_native_asset(3);ca.roll[s]=-1;if(v==9){u32 r=ca_random(9+bursts);ca.roll[s]=r<9?(s32)r:(s32)(CUSTOM_BOMB_BASE+c->packs[c->count[0]+r-9].id);}}
 if((s32)cover<0)cover=cs_native_asset(1);
 ca.cover_pack=0;
 if(!skin.cover_pack&&cover==COVER_RANDOM){u32 r=ca_random(COVER_RANDOM+covers);if(r>=COVER_RANDOM)ca.cover_pack=c->packs[c->count[0]+bursts+r-COVER_RANDOM].id;}
}
/* The PS2 game of an arcade has the game's CUSTOMIZE only, with the arcade's own among the choices: what is played with, RANDOM decided. */
static void ca_pick(void){
 u32 v=cs_native_asset(2),game=skin.home_game,own=item_won(0)?OWN_TURNTABLES(game):0;ca.pick[0]=v==OWN_TURNTABLE_RANDOM(game)?ca_random_of(2,OWN_TURNTABLE+own):v==OWN_TURNTABLE&&!own?0:v;
 v=cs_native_asset(3);own=item_won(1)?OWN_EXPLOSIONS(game):0;ca.pick[1]=v==OWN_EXPLOSION_RANDOM(game)?ca_random_of(3,OWN_EXPLOSION+own):v==OWN_EXPLOSION&&!own?0:v;
 v=cs_native_asset(1);
 if(v==OWN_COVER_RANDOM(game))do{v=ca_random(OWN_COVER_RANDOM(game));if(v==2||v==10||v==15)v=0;LOOP_PAD();}while(!cover_won(v));
 if(!cover_won(v))v=0;
 ca.pick[2]=v;
}
/* which of the arcade's covers a choice is, -1 for one of EMPRESS's */
static s32 ca_own_cover(u32 v){
 static const u8 in_place[]=COVERS_IN_PLACE;
 if(v>=OWN_COVER)return v-OWN_COVER;
 if(skin.home_game>=GAME_RESORT)for(u32 i=0;i<sizeof in_place;i++){if(v==in_place[i])return OWN_COVERS(skin.home_game)+i;LOOP_PAD();}
 return -1;
}
/* S-RANDOM's burst for one hit, where the arcade's own is loaded (its last): it is one of ten then. ca.native = the lanes, a bit each,
 * whose burst is the game's. */
static s32 ca_burst(u32 side,u32 lane){
 u32 v,last=OWN_EXPLOSIONS(skin.home_game)-1;
 do{v=ca_random(OWN_EXPLOSION+item_won(1));LOOP_PAD();}while(!shop_open(3,v<OWN_EXPLOSION?v:v+last));
 ca.native[side]=(ca.native[side]&~(1u<<lane))|(v<OWN_EXPLOSION)<<lane;
 return v<OWN_EXPLOSION?v:0;
}
static const struct custom_art_pack *ca_custom_burst(u32 side,u32 lane){return ca.native[side]>>lane&1?0:ca.custom_bomb[side];}
/* An owner's turntable (0), explosion (1) or lane cover (2), -1 for what the game's CUSTOMIZE says or the arcade's turntable. */
static s32 ca_choice(u32 owner,u32 kind){
 if(skin.home_game){
  u32 v=ca.pick[kind];
  if(kind==1)return v>OWN_EXPLOSION_RANDOM(skin.home_game)?10:v>=OWN_EXPLOSION?(s32)(CUSTOM_BOMB_BASE+OWN_ART_ID(skin.home_game)+v-OWN_EXPLOSION):(s32)v;
  if(kind)return ca_own_cover(v)<0?(s32)v:0;
  return v>=OWN_TURNTABLE?-1:(s32)v;
 }
 return kind==1&&ca.roll[owner]>=0?ca.roll[owner]:ca_prefs()->art[owner][kind];
}
/* Lane cover choices, one for both players: the game's 0-35, RANDOM, then the launcher's covers */
#define PC_RANDOM COVER_RANDOM
static const struct custom_art_pack *pc_pack(u32 v){
 const struct custom_art_catalog *c=skin.custom_art;
 return v>PC_RANDOM&&c&&c->version==CUSTOM_ART_VERSION&&v-PC_RANDOM-1<c->count[2]?c->packs+c->count[0]+c->count[1]+v-PC_RANDOM-1:0;
}
static u32 pc_count(void){const struct custom_art_catalog *c=skin.custom_art;return PC_RANDOM+1+(c&&c->version==CUSTOM_ART_VERSION?c->count[2]:0);}

/* Lane beam choices, one for both players: 0 EMPRESS's own, then the launcher's */
static u32 pb_count(void){const struct custom_art_catalog *c=skin.custom_art;return 1+(c&&c->version==CUSTOM_ART_VERSION?c->count[LANE_BEAM_KIND]:0);}
static const struct custom_art_pack *pb_pack(u32 v){
 const struct custom_art_catalog *c=skin.custom_art;if(!v||v>=pb_count())return 0;
 for(u32 k=0;k<LANE_BEAM_KIND;k++){LOOP_PAD();v+=c->count[k];}return c->packs+v-1;
}

/* What is one for both players, as CUSTOMIZE and CUSTOMIZE PLAY SCENE number it: of notes, judgements and keybeams the last is RANDOM */
struct pv_skins {s32 cover,note,judge,beam;};
static void skins_now(struct pv_skins *k,const struct cs_preferences *p){
 k->note=!skin.set?0:skin.random&RANDOM_NOTES?skin.set->notes:skin.set->note;k->judge=!skin.set?0:skin.random&RANDOM_JUDGE?skin.set->judges:skin.set->judge;
 k->cover=p->art[0][2]>=0?p->art[0][2]:cs_native_asset(1);
 for(u32 i=PC_RANDOM+1;skin.cover_pack&&i<pc_count();i++){LOOP_PAD();if(pc_pack(i)->id==skin.cover_pack){k->cover=i;break;}}
 k->beam=0;for(u32 i=1;skin.beam_pack&&i<pb_count();i++){LOOP_PAD();if(pb_pack(i)->id==skin.beam_pack){k->beam=i;break;}}
 if(skin.random&RANDOM_BEAM)k->beam=pb_count();
}
static void skins_use(const struct pv_skins *k){
 struct skin_set *t=skin.set;skin.random=0;
 if(t){
  u32 note=k->note<(s32)t->notes?k->note:0,judge=k->judge<(s32)t->judges?k->judge:0;
  skin.random|=(k->note==(s32)t->notes?RANDOM_NOTES:0)|(k->judge==(s32)t->judges?RANDOM_JUDGE:0);
  skin_note_files(t,note);skin_note_sprites(&skin,note);skin_judge_file(t,judge);skin_judge_sprites(&skin,judge);
 }
 const struct custom_art_pack *wide=pc_pack(k->cover),*narrow=wide?cs_pack(3,wide->id):0;
 skin.cover_pack=narrow?wide->id:0;skin.cover_fid[0]=narrow?narrow->fid:0;skin.cover_fid[1]=narrow?wide->fid:0;
 const struct custom_art_pack *beam=pb_pack(k->beam);skin.beam_pack=beam?beam->id:0;skin.beam_fid=beam?beam->fid:0;
 if(k->beam==(s32)pb_count())skin.random|=RANDOM_BEAM;
 cs_apply();
}
/* before a play scene asks for its containers: what RANDOM is for this song; an owner's explosion and the cover are ca_prepare's */
static void skins_roll(void){
 struct skin_set *t=skin.set;u32 k;
 if(skin.home_game||!skin.random)return;
 if(t&&skin.random&RANDOM_NOTES){do{k=ca_random(t->notes);LOOP_PAD();}while(!skin_note_ready(t,k));skin_note_files(t,k);skin_note_sprites(&skin,k);}
 if(t&&skin.random&RANDOM_JUDGE){do{k=ca_random(t->judges);LOOP_PAD();}while(!skin_judge_ready(t,k));skin_judge_file(t,k);skin_judge_sprites(&skin,k);}
 if(skin.random&RANDOM_BEAM){const struct custom_art_pack *p=pb_pack(ca_random(pb_count()));skin.beam_fid=p?p->fid:0;}
 cs_apply();
}
static void ca_frame(u8 *play){const struct cs_preferences *p=ca_prefs();if(skin.home_game)play[9]=play[4]=0;else if(p->frame>=0){u32 v=p->frame;if(v==7){v=ca_random(7);if(v==6)v=0;}play[9]=v;play[4]=v==6;}}
static void ca_prepare(u8 *play){
 u32 dp=cs_dp();ca.filter=2;if(skin.home_game)ca_pick();else ca_roll();
 for(u32 side=0;side<2;side++){LOOP_PAD();if(dp&&side){ca.turn[1]=ca.turn[0];ca.bomb[1]=ca.bomb[0];ca.cover[1]=ca.cover[0];continue;}u32 owner=dp?0:side;
  s32 t=ca_choice(owner,0),b=ca_choice(owner,1),c=ca_choice(owner,2);
  ca.turn[side]=t==9?(s32)ca_random(9):t;ca.bomb[side]=b==9?(s32)ca_random(9):b;
  /* Native constructor already resolved its fallback RANDOM cover. Preserve it
   * exactly when no explicit owner override exists. DP shares one resolution. */
  ca.cover[side]=dp&&side?ca.cover[0]:c<0?play[12]:ca_cover_resolve(c);
 }
 u32 primary=cs_style()==1?1:0;play[12]=ca.cover[primary];play[13]=play[12]==10||play[12]==12;
}
/* CUSTOMIZE PLAY SCENE, between frames: another turntable (kind 0) or explosion (1) whose art is loaded. The old
 * explosion's bursts end: their timer counts its own frames. */
static __attribute__((noinline)) void ca_show_effect(u32 side,u32 kind,u32 value){
 s32 resolved=value==9?(s32)ca_random(9):(s32)value;
 for(u32 s=0;s<2;s++){LOOP_PAD();if(s!=side&&!cs_dp())continue;
  if(!kind){ca.turn[s]=resolved;continue;}
  const struct custom_art_pack *p=cs_pack(1,value-CUSTOM_BOMB_BASE);ca.bomb[s]=resolved;
  if(ca.custom_bomb[s]==p)continue;ca.custom_bomb[s]=p;
  for(u32 lane=0;lane<8;lane++){LOOP_PAD();*(s32 *)(*(u8 **)0x2ad5e8+0x10+s*32+lane*4)=-1;}
 }
}
extern unsigned long long ca_load_body(FS_ARGS),ca_bomb_init_body(FS_ARGS),ca_bomb_hit_body(FS_ARGS),ca_cover_top_body(FS_ARGS),ca_cover_bottom_body(FS_ARGS);
static int ca_custom_queue(u32 id){
 u32 n=*(u32 *)0x2ad030;
 for(u32 i=0;i<n&&i<16;i++){LOOP_PAD();if(*(u32 *)(unsigned long)(0x34ac90+i*0x228)==id)return 1;}
 if(n>=16)return 0;CS_NATIVE(0x136190,void (*)(u32))(id);return 1;
}
static void ca_custom_load(u8 *hud){
 if(party_play_on())ca_custom_queue(GALLERY_FIRST);
 u32 style=cs_style(),dp=cs_dp(),game=skin.home_game;s32 own=game?ca_own_cover(ca.pick[2]):-1;
 /* The launcher's Lane cover: one container of this lane width, drawn for both sides in place of the native one. */
 u32 cover=skin.cover_fid[hud[5]?0:1];
 if(!game&&ca.cover_pack){const struct custom_art_pack *p=cs_pack(hud[5]?3:2,ca.cover_pack);if(p)cover=p->fid;}
 const struct custom_art_pack *added=own>=0?cs_pack(hud[5]?3:2,OWN_COVER_ID(game)+own):0;if(added)cover=added->fid;
 ca.custom_turn=game&&ca.pick[0]>=OWN_TURNTABLE?cs_pack(TURNTABLE_KIND,OWN_ART_ID(game)+ca.pick[0]-OWN_TURNTABLE):0;
 if(ca.custom_turn&&!ca_custom_queue(ca.custom_turn->fid))ca.custom_turn=0;
ca.custom_cover=cover&&ca_custom_queue(cover)?cover:0;
 for(u32 s=0;s<2;s++){LOOP_PAD();u32 length=ca_beam_length(s),beams=skin.beam_fid;
  if(beams&&(style>1||s==style)&&!ca_custom_queue(ca_beam_fid(beams,length)))beams=0;
  ca_beam_show(s,beams,length);
 }
#ifdef HOLDS
 /* the held notes' light, for songs with hold sprites only */
 hold_art=hd_last(109)||hd_last(146)?cs_pack(0,HOLD_ART_ID):0;if(hold_art&&!ca_custom_queue(hold_art->fid))hold_art=0;
#endif
 for(u32 s=0;s<2;s++){LOOP_PAD();ca.custom_bomb[s]=0;ca.native[s]=0;
  if(style<2&&s!=style)continue;u32 owner=dp?0:s;
  const struct custom_art_pack *bomb=cs_pack(1,game&&ca.pick[1]>OWN_EXPLOSION_RANDOM(game)?OWN_ART_ID(game)+OWN_EXPLOSIONS(game)-1:ca_choice(owner,1)-CUSTOM_BOMB_BASE);
  if(bomb&&ca_custom_queue(bomb->fid))ca.custom_bomb[s]=bomb;
 }
 fight_load();
}
static u32 ca_cover_id(u8 *hud,u32 side){return ca.custom_cover?ca.custom_cover:*(u32 *)(unsigned long)(0x281e00+ca.cover[side]*8+(hud[5]?0:4));}
unsigned long long ca_load_call(FS_ARGS){
 u8 *hud=*(u8 **)0x2ad5e8;
 /*1FA680 writes its native cover AFTER1FA3E0. Resolve owner overrides at
  * this loader boundary, never from the earlier geometry callback. */
 ca_prepare(hud);unsigned long long r=ca_load_body(FS_PASS);
 ca_custom_load(hud);
 /* One extra cover at most. Native retirement frees the complete resource
  * batch. Never append models or queue duplicates during a draw callback. */
 if(!ca.custom_cover&&!cs_dp()&&cs_style()>=4&&ca.cover[0]!=ca.cover[1])CS_NATIVE(0x136190,void (*)(u32))(ca_cover_id(hud,1));
 return r;
}
unsigned long long ca_bomb_init_call(FS_ARGS){
 unsigned long long r=ca_bomb_init_body(FS_PASS);u8 *hud=*(u8 **)0x2ad5e8;
 for(u32 s=0;s<2;s++){LOOP_PAD();if(ca.bomb[s]>=0)for(u32 lane=0;lane<8;lane++){LOOP_PAD();*(u16 *)(hud+0x50+s*16+lane*2)=ca.bomb[s]>=10?0:ca.bomb[s];}}
 return r;
}
unsigned long long ca_bomb_hit_call(FS_ARGS){
 if(a>1)return ca_bomb_hit_body(FS_PASS);
 u8 *cfg=CS_NATIVE(0x1686c0,u8 *(*)(void))();u8 before=cfg[0x50+3*0x4d];
 s32 v=ca.bomb[(u32)a];if(v==10&&b<8&&skin.home_game&&ca.custom_bomb[(u32)a])v=ca_burst(a,b);
 const struct custom_art_pack *custom=b<8?ca_custom_burst(a,b):0;
 if(v>=0){
  cfg[0x50+3*0x4d]=v==10?10:0;
  /* Apply a fixed family at the next hit, preserving existing bursts/timers.
   * Native PER HIT chooses its own new type inside the original producer. */
  if(v!=10&&b<8)*(u16 *)(*(u8 **)0x2ad5e8+0x50+(u32)a*16+(u32)b*2)=v>10?0:v;
 }
 /* A custom pack's sheet has no particle art where the native particles read theirs (they stamped pieces of it
  * around the hit): scale 0 spawns them with no size and no travel. */
 u32 scale=ca_particle_scale;ca_particle_scale=custom?0:skin.field[(u32)a].bomb_scale;
#ifdef PLAY_LIFT
 u32 old_lift=lift_particle_y;lift_particle_y=lift_pixels((u32)a)+(u32)remod_lift((u32)a); /* ReMOD leaves these at the lane's bottom */
#endif
 unsigned long long r=ca_bomb_hit_body(FS_PASS);
#ifdef PLAY_LIFT
 lift_particle_y=old_lift;
#endif
 ca_particle_scale=scale;cfg[0x50+3*0x4d]=before;
 if(custom)*(u32 *)(*(u8 **)0x2ad5e8+0x10+(u32)a*32+(u32)b*4)=custom->frames;
 return r;
}
/* Called only from1FF298, with its actual outer/inner field/lane registers.
 * Return handle+native tick in v0; the full128 adapter preserves all fifteen
 * native draw arguments, including clip rectangle, alpha, blend and layer. */
unsigned long long ca_bomb_map(u32 side,u32 lane,u32 handle,u32 frame){
 const struct custom_art_pack *p=ca_custom_burst(side,lane);if(p){
  handle=p->fid<<16;frame=p->frames-*(u32 *)(*(u8 **)0x2ad5e8+0x10+side*32+lane*4);
 }return ((unsigned long long)frame<<32)|handle;
}
/* Native TT rotation/alpha and eligibility remain native; only the48-frame
 * sprite family changes at the native1FB650 per-field131410 call. */
unsigned long long ca_turn_call(FS_ARGS){
 u32 side=(u32)c;if(cs_style()==1)side=1;u8 *hud=*(u8 **)0x2ad5e8;
 if(ca.custom_turn)b=(ca.custom_turn->fid<<16|(hud[5]?0:48))+((u32)b-*(u32 *)(hud+0x234));
 else if(side<2&&ca.turn[cs_dp()?0:side]>=0){u32 t=ca.turn[cs_dp()?0:side];u32 base=*(u32 *)(unsigned long)(0x281d30+t*8+hud[5]*4);
  if(hud[8]&&hud[5])base=*(u32 *)(unsigned long)(0x281d80+t*4);
  b=base+((u32)b-*(u32 *)(hud+0x234));
 }
 return CS_NATIVE(0x131410,unsigned long long (*)(unsigned long long,unsigned long long))(a,b);
}
/* Both cover producers are pure draw passes. Scope the native cover handle,
 * asymmetric-art mirroring flag and side gate; retain all cover/SUD+/LIFT
 * gates and the native twelve-argument glyph/sprite forwarding internally. */
unsigned long long ca_cover_gate(FS_ARGS){if(ca.filter<2&&a!=ca.filter)return 0;return CS_NATIVE(0x1f6430,unsigned long long (*)(FS_ARGS))(FS_PASS);}
static unsigned long long ca_cover_draw(u32 top,FS_ARGS){
 u8 *hud=*(u8 **)0x2ad5e8;
 /* A custom cover: one native pass with its handle, unmirrored, for both sides. */
 if(ca.custom_cover){
  u32 saved=*(u32 *)(hud+0x228);u8 flag=hud[13];*(u32 *)(hud+0x228)=ca.custom_cover<<16;hud[13]=0;
  unsigned long long r=top?ca_cover_top_body(FS_PASS):ca_cover_bottom_body(FS_PASS);
  *(u32 *)(hud+0x228)=saved;hud[13]=flag;return r;
 }
 /* Common/single-player case remains one original native draw pass. */
 if(cs_style()<2||ca.cover[0]==ca.cover[1])return top?ca_cover_top_body(FS_PASS):ca_cover_bottom_body(FS_PASS);
 u32 saved=*(u32 *)(hud+0x228);u8 flag=hud[13];unsigned long long r=0;
 for(u32 side=0;side<2;side++){LOOP_PAD();u32 style=cs_style();if(style<2&&side!=style)continue;ca.filter=side;*(u32 *)(hud+0x228)=ca_cover_id(hud,side)<<16;hud[13]=ca.cover[side]==10||ca.cover[side]==12;
  r=top?ca_cover_top_body(FS_PASS):ca_cover_bottom_body(FS_PASS);
 }
 *(u32 *)(hud+0x228)=saved;hud[13]=flag;ca.filter=2;return r;
}
static void hid_draw_begin(void),hid_draw_end(void),hid_alone(void),hid_unmask(void);
static u32 hid_masked;
unsigned long long ca_cover_top_call(FS_ARGS){hid_draw_begin();unsigned long long r=ca_cover_draw(1,FS_PASS);hid_draw_end();return r;}
/* The judge line pass, where ReMOD's LIFT draws the cover handle under the lane: a custom cover there too.
 * ReMOD's own HID+ numbers belong to the game's one height: hidden.c draws them for SUD+ with HID+. */
unsigned long long ca_lift_call(FS_ARGS){
 hid_alone();
 if(!ca.custom_cover){unsigned long long r=CS_NATIVE(0x1fb360,unsigned long long (*)(FS_ARGS))(FS_PASS);hid_unmask();return r;}
 u8 *hud=*(u8 **)0x2ad5e8;u32 saved=*(u32 *)(hud+0x228);u8 flag=hud[13];*(u32 *)(hud+0x228)=ca.custom_cover<<16;hud[13]=0;
 unsigned long long r=CS_NATIVE(0x1fb360,unsigned long long (*)(FS_ARGS))(FS_PASS);
 *(u32 *)(hud+0x228)=saved;hud[13]=flag;hid_unmask();return r;
}
unsigned long long ca_cover_bottom_call(FS_ARGS){hid_alone();unsigned long long r=ca_cover_draw(0,FS_PASS);hid_unmask();return r;}

/* Apply native system options BEFORE1FA3E0, so the whole geometry/BGA and
 * dependent native option readers agree. Battle retains its forced layout.
 * Preview snapshots/restores these globals separately from per-style options.
 * SIRIUS as a PS2 game has no such rows: what the player chose on the game's own screens holds. */
void frame_geometry(u8 *play){
 const struct cs_preferences *p=ca_prefs();if(!skin.home_game&&cs_style()<4){u8 *sys=cs_system();if(p->layout>=0)*(u32 *)(sys+0x84)=p->layout;if(p->dp_type>=0)*(u32 *)(sys+0x88)=p->dp_type;}
 CS_NATIVE(0x1fa3e0,void (*)(u8 *))(play);
}
