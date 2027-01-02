#if defined(PLAY_PREVIEW_TEST) && !defined(PLAY_PREVIEW_EDITOR_TEST)
/* The lifecycle harness supplies native boundary adapters. The separate editor
 * regression exercises the full production editor below, not this adapter. */
static void pv_editor_begin(void){}
static void pv_editor_draw(void){}
static void pv_editor_adopt(void){}
static void pv_editor_reload(void){}
static void pv_editor_update(void){u32 held=menu_navigation(menu.owner),press=held&~pv->held;pv->held=held;if(!held)pv->armed=1;if(pv->armed&&(press&(MENU_OK|MENU_BACK)))pv->exit=1;}
#else
#ifndef RM_ACTIVE
#define RM_ACTIVE(bit) 0                /* host tests: no ReMOD */
#endif
/* The launcher's Skin settings under their names there, then the options only this menu has */
enum {PR_LANE,PR_BEAMLEN,PR_BEAM,PR_NOTES,PR_NOTEH,PR_JUDGE,PR_BOMB,PR_COVER,PR_BOMBSIZE,PR_JUDGEH,PR_TURN,PR_FRAME,
 PR_SCORE,PR_FASTSLOW,PR_COUNTERS,PR_BPM,PR_GHOST,PR_LAYOUT,PR_DPTYPE,PR_SAVE,PR_CANCEL,PR_ROWS};
#define PR_BIT(r) (1u<<(r))
#define PR_SHARED (PR_BIT(PR_BEAMLEN)|PR_BIT(PR_BEAM)|PR_BIT(PR_NOTES)|PR_BIT(PR_JUDGE)|PR_BIT(PR_COVER)|PR_BIT(PR_FRAME)|PR_BIT(PR_SCORE)|PR_BIT(PR_LAYOUT)|PR_BIT(PR_DPTYPE))
#define PR_ART (PR_BIT(PR_BEAMLEN)|PR_BIT(PR_BEAM)|PR_BIT(PR_NOTES)|PR_BIT(PR_JUDGE)|PR_BIT(PR_COVER)|PR_BIT(PR_BOMB)|PR_BIT(PR_FRAME))
#define PR_PAGE 4u
static const char *const pr_names[PR_ROWS]={"LANE BRIGHTNESS","KEYBEAM LENGTH","KEYBEAMS","NOTES","NOTE HEIGHT","JUDGEMENT","EXPLOSION","LANE COVER","EXPLOSION SIZE","JUDGE HEIGHT","TURNTABLE","FRAME","SCORE DISPLAY","FAST/SLOW","F/S COUNTERS","BPM NOTICE","GHOST","PLAY LAYOUT","DP TYPE","SAVE AND EXIT","CANCEL"};
static int pr_value_row(u32 row){return row<=PR_BEAMLEN?(int)row:row==PR_NOTEH?2:row==PR_JUDGEH?3:-1;}

/* The skins in use: while the menu is open the note container is some skin's even for EMPRESS's own notes, which
 * every skin's container has too (preview_artwork.c) */
static void pv_skins_use(const struct pv_skins *k,u32 open){
 struct skin_set *t=skin.set;
 if(t){
  skin_note_files(t,k->note);
  for(u32 w=0;open&&w<2;w++){LOOP_PAD();if(k->note&&t->n[k->note].file[w][1])continue;
   for(u32 i=1;i<t->notes;i++){LOOP_PAD();const u32 *f=t->n[i].file[w];if(!f[1])continue;
    u32 *entry=skin_word(SKIN_ENTRIES+skin_note_cont[w]*16);entry[1]=f[0];entry[2]=f[1];break;}
  }
  skin_note_sprites(&skin,k->note);skin_judge_file(t,k->judge);skin_judge_sprites(&skin,k->judge);
 }
 const struct custom_art_pack *wide=pc_pack(k->cover),*narrow=wide?cs_pack(3,wide->id):0;
 skin.cover_pack=narrow?wide->id:0;skin.cover_fid[0]=narrow?narrow->fid:0;skin.cover_fid[1]=narrow?wide->fid:0;
 const struct custom_art_pack *beam=pb_pack(k->beam);skin.beam_pack=beam?beam->id:0;skin.beam_fid=beam?beam->fid:0;
 cs_apply();
}
static u32 pv_ready(u32 row,u32 k){return row==PR_NOTES?skin_note_ready(skin.set,k):skin_judge_ready(skin.set,k);}
static u32 pv_choices(u32 row){
 if(row==PR_COVER)return pc_count();
 if(row==PR_BEAM)return pb_count();
 if(row==PR_FRAME)return 8;
 if(row!=PR_NOTES&&row!=PR_JUDGE)return 0;
 return !skin.set?1:row==PR_NOTES?skin.set->notes:skin.set->judges;
}
static void pv_editor_display(void);
static void pv_editor_begin(void){
 struct cs_preferences *d=&pv->cs_draft;*d=menu_customize;
 if(d->layout<0)d->layout=*(u32 *)(cs_system()+0x84)==1;
 if(d->dp_type<0)d->dp_type=*(u32 *)(cs_system()+0x88)==1;
 if(d->frame<0)d->frame=cs_native_asset(0);
 for(u32 s=0;s<2;s++){LOOP_PAD();
  if(d->art[s][0]<0)d->art[s][0]=cs_native_asset(2);
  if(d->art[s][1]<0||(d->art[s][1]>10&&!cs_pack(1,d->art[s][1]-CUSTOM_BOMB_BASE)))d->art[s][1]=cs_native_asset(3);
  if(d->value[s][3]<0)d->value[s][3]=cs_native_judge();if(d->ghost[s]<0)d->ghost[s]=cs_native_ghost();
  pv->nav_held[s]=pv->nav_repeat[s]=0;
 }
 cs_players(d);pv->display_draft=menu.draft;
 struct pv_skins *k=&pv->skins_was;k->note=skin.set?skin.set->note:0;k->judge=skin.set?skin.set->judge:0;
 k->cover=d->art[0][2]>=0?d->art[0][2]:cs_native_asset(1);
 for(u32 i=PC_RANDOM+1;skin.cover_pack&&i<pc_count();i++){LOOP_PAD();if(pc_pack(i)->id==skin.cover_pack){k->cover=i;break;}}
 k->beam=0;for(u32 i=1;skin.beam_pack&&i<pb_count();i++){LOOP_PAD();if(pb_pack(i)->id==skin.beam_pack){k->beam=i;break;}}
 pv->skins=*k;
 pv->hide=RM_ACTIVE(RM_DETAIL)?PR_BIT(PR_FASTSLOW)|PR_BIT(PR_COUNTERS)|PR_BIT(PR_GHOST):0;     /* ReMOD's DETAIL OPTION */
 if(!skin.set||skin.set->notes<2)pv->hide|=PR_BIT(PR_NOTES);
 if(!skin.set||skin.set->judges<2)pv->hide|=PR_BIT(PR_JUDGE);
 if(pb_count()<2)pv->hide|=PR_BIT(PR_BEAM);
 if(pv->style>=4)pv->hide|=PR_BIT(PR_LAYOUT);
 if(pv->style!=2&&pv->style!=3)pv->hide|=PR_BIT(PR_DPTYPE);
 pv->row=pv->edit_mask=pv->accept=pv->peek.on=0;cs_live=d;pv_skins_use(k,1);pv_editor_display();
}
/* The scene loads again: with every choice, those still waiting to load too */
static void pv_editor_reload(void){pv->peek.on=0;pv_skins_use(&pv->skins,1);}
static void pv_editor_display(void){
 for(u32 s=0;s<2;s++){LOOP_PAD();fs_type[s]=pv->display_draft.type[s];menu_control.options.type[s]=fs_type[s];menu_control.options.bpm_notice[s]=pv->display_draft.bpm_notice[s];}
 menu_control.options.counters=pv->display_draft.counters;menu_control.options.counters2=pv->display_draft.counters2;
 fs_counters_enabled=mm_any_counters(&menu_control.options);
}

/* The lane cover halfway down while its row is chosen, and back as it was after */
static void pv_editor_peek(void){
 u32 on=pv->row==PR_COVER&&!pv->exit&&!pv->reload;
 if(!on&&!pv->peek.on)return;
 for(u32 s=0;s<2;s++){LOOP_PAD();
  u32 *option=(u32 *)(unsigned long)(0x7a32b0+s*0x2c);volatile short *cover=(volatile short *)(unsigned long)(0x2ad560+s*2);volatile u8 *visible=(volatile u8 *)(unsigned long)(0x2ad564+s);
  if(on&&!pv->peek.on){pv->peek.option[s]=*option;pv->peek.cover[s]=*cover;pv->peek.visible[s]=*visible;}
  *option=on?2:pv->peek.option[s];*cover=on?160:pv->peek.cover[s];*visible=on?1:pv->peek.visible[s];
 }
 pv->peek.on=on;
}
static void pv_editor_move(s32 delta){
 do{LOOP_PAD();pv->row=(pv->row+PR_ROWS+delta)%PR_ROWS;}while(pv->hide>>pv->row&1);
}
static s32 pv_step(s32 v,u32 n,s32 delta){return (s32)(((u32)v+n*8+delta)%n);}
static void pv_editor_change(u32 side,s32 delta){
 struct cs_preferences *d=&pv->cs_draft;struct mm_options *o=&pv->display_draft;s32 one=delta<0?-1:1,*v;int k=pr_value_row(pv->row);
 if(PR_BIT(pv->row)&PR_ART&&pv->art.attached!=1)return;
 if(k==1){d->value[0][1]=d->value[1][1]=cs_beam_tenths[(cs_beam_length(0)+3+one)%3];cs_apply();pv_art_change(PA_BEAM);}
 else if(k>=0){v=&d->value[side][k];*v+=one;if(*v<cs_low[k])*v=cs_low[k];if(*v>cs_high[k])*v=cs_high[k];cs_apply();}
 else switch(pv->row){
 case PR_NOTES:case PR_JUDGE:
  v=pv->row==PR_NOTES?&pv->skins.note:&pv->skins.judge;
  do{LOOP_PAD();*v=pv_step(*v,pv_choices(pv->row),one);}while(!pv_ready(pv->row,*v));
  pv_art_change(pv->row==PR_NOTES?PA_NOTES:PA_JUDGE);break;
 case PR_COVER:pv->skins.cover=pv_step(pv->skins.cover,pc_count(),delta);pv_art_change(PA_COVER);break;
 case PR_BEAM:pv->skins.beam=pv_step(pv->skins.beam,pb_count(),one);pv_art_change(PA_BEAM);break;
 case PR_BOMB:
  v=&d->art[side][1];do{LOOP_PAD();*v=pv_step(*v,CUSTOM_BOMB_BASE+CUSTOM_ART_MAX+1,one);}while(*v>10&&!cs_pack(1,(u32)*v-CUSTOM_BOMB_BASE));
  pv_art_change(PA_BOMB+side);break;
 case PR_TURN:v=&d->art[side][0];*v=pv_step(*v,cs_art_high[0]+1,one);ca_show_effect(side,0,*v);break;
 case PR_FRAME:d->frame=pv_step(d->frame,8,one);pv_art_change(PA_FRAME);break;
 case PR_BOMBSIZE:v=&d->bomb_size[side];*v+=one*10;if(*v<70)*v=70;if(*v>130)*v=130;cs_apply();break;
 case PR_FASTSLOW:o->type[side]=pv_step(o->type[side],4,one);break;
 case PR_COUNTERS:if(side)o->counters2^=1;else o->counters^=1;break;
 case PR_BPM:o->bpm_notice[side]=pv_step(o->bpm_notice[side],5,one);break;
 case PR_GHOST:d->ghost[side]=pv_step(d->ghost[side],4,one);break;
 case PR_SCORE:d->ex_score^=1;break;
 case PR_LAYOUT:d->layout^=1;pv->reload=1;break;
 case PR_DPTYPE:d->dp_type^=1;pv->reload=1;break;
 }
 pv_editor_display();
}
/* Held keys: a step every 5 frames, every 2 after a second, then 5 choices at a time through the lane covers */
static u32 pv_editor_repeat(u32 now,u32 side,s32 *stride){
 u32 n=++pv->nav_repeat[side],long_list=pv_choices(pv->row)>40;*stride=1;
 if(n<24)return 0;
 if(n<84||!long_list)return (n-24)%5==0?now&(MENU_UP|MENU_DOWN|MENU_LEFT|MENU_RIGHT):0;
 if(n>=180)*stride=5;
 return n&1?0:now&(MENU_UP|MENU_DOWN|MENU_LEFT|MENU_RIGHT);
}
static void pv_editor_input(void){
 u32 shortcut=menu_shortcut();if(shortcut&&!pv->exit){pv->quit_menu=pv->exit=1;pv->accept=shortcut==1;}
 if(pv->phase!=PV_PLAY||fs_phase()!=5)return;
 u32 mask=pv->style==0?1:pv->style==1?2:pv->style<4?1:3,all=0,held[2]={0,0};
 for(u32 s=0;s<2;s++){LOOP_PAD();if(!(mask>>s&1))continue;
  held[s]=menu_navigation(s);if(pv->style==2||pv->style==3)held[s]|=menu_navigation(1);all|=held[s]|(menu_raw(s)&0x900);}
 if(!pv->armed){if(!all)pv->armed=1;for(u32 s=0;s<2;s++){LOOP_PAD();pv->nav_held[s]=held[s];pv->nav_repeat[s]=0;}return;}
 for(u32 s=0;s<2;s++){LOOP_PAD();if(!(mask>>s&1))continue;
  u32 bit=1u<<s,now=held[s],press=now&~pv->nav_held[s];s32 stride=1;
  if((PR_SHARED>>pv->row&1)&&pv->edit_mask&&!(pv->edit_mask&bit))continue;     /* the other player is choosing */
  if(now&&now==pv->nav_held[s])press=pv_editor_repeat(now,s,&stride);else pv->nav_repeat[s]=0;
  pv->nav_held[s]=now;
  if(press&MENU_BACK){if(pv->edit_mask&bit)pv->edit_mask&=~bit;else{pv->exit=1;pv->accept=0;}continue;}
  if(pv->edit_mask&bit){
   if(press&(MENU_UP|MENU_RIGHT))pv_editor_change(s,stride);if(press&(MENU_DOWN|MENU_LEFT))pv_editor_change(s,-stride);
   if(press&MENU_OK)pv->edit_mask&=~bit;continue;
  }
  if(!pv->edit_mask){if(press&MENU_DOWN)pv_editor_move(1);if(press&MENU_UP)pv_editor_move(-1);}
  if(pv->row>=PR_SAVE){if(press&MENU_OK){pv->accept=pv->row==PR_SAVE;pv->exit=1;}continue;}
  if(press&MENU_OK)pv->edit_mask|=bit;
  if(press&(MENU_LEFT|MENU_RIGHT))pv_editor_change(s,press&MENU_LEFT?-stride:stride);
 }
}
static void pv_editor_update(void){pv_editor_input();pv_editor_peek();}

static void pv_text(char *text,unsigned *n,const char *v){mm_append(text,39,n,v,mm_length(v));}
static void pv_editor_value(char *text,u32 row,u32 side){
 static const char *const kinds[]={"A","B","C","D"};
 const struct cs_preferences *d=&pv->cs_draft;unsigned n=0;text[0]=0;int k=pr_value_row(row);
 if(k>=0){u32 v=d->value[side][k];
  if(k==1){static const char *const lengths[]={"NORMAL","SHORT","VERY SHORT"};pv_text(text,&n,lengths[cs_beam_nearest(v)]);return;}
  if(k==3){if(v)mm_number(text,39,&n,v);else pv_text(text,&n,"OFF");}
  else{mm_number(text,39,&n,v/10);pv_text(text,&n,".");mm_number(text,39,&n,v%10);}
  return;
 }
 u32 type=~0u,off=0; /* TYPE A..: `off` is OFF */
 switch(row){
 case PR_NOTES:pv_text(text,&n,skin.set->n[pv->skins.note].name);return;
 case PR_JUDGE:pv_text(text,&n,skin.set->j[pv->skins.judge].name);return;
 case PR_BEAM:{const struct custom_art_pack *p=pb_pack(pv->skins.beam);pv_text(text,&n,p?p->name:"EMPRESS");return;}
 case PR_BOMB:pv_text(text,&n,cs_bomb_name(d->art[side][1]));return;
 case PR_BOMBSIZE:mm_number(text,39,&n,d->bomb_size[side]);pv_text(text,&n,"%");return;
 case PR_COUNTERS:pv_text(text,&n,mm_counters(&pv->display_draft,side)?"ON":"OFF");return;
 case PR_SCORE:pv_text(text,&n,d->ex_score?"EX SCORE":"SCORE");return;
 case PR_LAYOUT:pv_text(text,&n,d->layout?"ARCADE":"ORIGINAL");return;
 case PR_DPTYPE:pv_text(text,&n,d->dp_type?"TYPE B":"TYPE A");return;
 case PR_FASTSLOW:type=pv->display_draft.type[side];off=3;break;
 case PR_BPM:type=pv->display_draft.bpm_notice[side]-1;break;
 case PR_GHOST:type=d->ghost[side]-1;break;
 case PR_COVER:{const struct custom_art_pack *p=pc_pack(pv->skins.cover);if(p){pv_text(text,&n,p->name);return;}}
 }
 if(type!=~0u||row==PR_BPM||row==PR_GHOST){pv_text(text,&n,type==~0u||(off&&type==off)?"OFF":kinds[type]);return;}
 u32 v=row==PR_COVER?(u32)pv->skins.cover:row==PR_FRAME?(u32)d->frame:(u32)d->art[side][0],random=row==PR_COVER?PC_RANDOM:row==PR_FRAME?7u:(u32)cs_art_high[0];
 if(v==random)pv_text(text,&n,"RANDOM");else{pv_text(text,&n,row==PR_COVER?"EMPRESS ":"TYPE ");mm_number(text,39,&n,v+1);}
}
/* Native AUTO already draws PGREAT/combo through1FE450. Reusing those animation handles here would enqueue a second
 * copy. Only the disabled AUTO F/S and BPM notices need isolated position samples. */
static void pv_editor_samples(u32 hud){
 u32 mask=pv->style==0?1:pv->style==1?2:3;
 for(u32 s=0;s<2;s++){LOOP_PAD();if(!(mask&(1u<<s)))continue;
  u32 owner=cs_dp()?0:s,type=pv->display_draft.type[owner];s32 x,y;
  if(type<3&&!RM_ACTIVE(RM_DETAIL)){fs_word_position(hud,s,type,&x,&y);if(type==0&&cs_ghost(s)==1)x=(s32)fs_word(hud+0x104+s*4)+124;fs_text("FAST",1,x,y,100);}
  type=pv->display_draft.bpm_notice[owner];if(type&&bn_position(hud,s,type,9,&x,&y)){u32 step=10;if(type>=3)fs_outside(hud,s,9,cs_dp()&&type==4,&x,&step);fs_text_sized("120 > 150",1,x,y,100,step,0,2,0,0);}
  type=RM_ACTIVE(RM_DETAIL)?0:cs_ghost(s);if(type){
   static const short ax[6][2]={{75,521},{203,393},{135,135},{460,460},{82,272},{155,442}};
   u32 layout=fs_word(hud);if(layout<6)fs_ghost_text((unsigned long long)(unsigned long)"+0088",0,ax[layout][s],*(short *)(unsigned long)(hud+0x10c)-7,100,0,2,0,0,s);
  }
 }
}
static int pv_editor_font(void){
 /* Only our private replacement is allowed through the ordinary queue guard.
  * FONT452 is unchanged by this request; every other pending loader keeps the
  * native stale-slot protection, including in-flight/unreturned callbacks. */
 u32 count=fs_word(0x78af08),head=fs_word(0x78af00);
 if(!count)return fs_font_ready();
 if(count!=1||head>=72)return 0;
 u32 q=0x78af0c+head*28;
 if(fs_word(q)!=0x1359d0||fs_word(q+4)!=(u32)(unsigned long)pv->art.staged)return 0;
 u32 n=fs_word(0x2ad030);if(n>16)return 0;
 for(u32 i=0;i<n;i++){LOOP_PAD();u32 p=0x34aa80+i*0x228;if(fs_word(p+0x210)==452)return fs_word(p)&&fs_word(p+12)==414;}
 return 0;
}
/* centred in w pixels, 6 to 10 a letter, cut where even 6 does not fit; the font has no small letters */
static void pv_centre(char *text,u32 colour,s32 x,s32 y,s32 w){
 s32 n=mm_length(text),step;if(n*6>w){n=w/6;text[n]=0;}
 for(s32 i=0;i<n;i++){LOOP_PAD();if(text[i]>='a'&&text[i]<='z')text[i]-=32;}
 if(!n)return;step=w/n;if(step>10)step=10;
 fs_text_sized(text,colour,x+(w-n*step)/2,y,100,step,0,2,0,0);
}
static void pv_editor_rows(s32 x,s32 y,s32 w){
 u32 at=0,first,seen=0;for(u32 r=0;r<pv->row;r++){LOOP_PAD();at+=!(pv->hide>>r&1);}
 first=at/PR_PAGE*PR_PAGE;
 for(u32 row=0;row<PR_ROWS;row++){LOOP_PAD();if(pv->hide>>row&1)continue;u32 k=seen++;if(k<first||k>=first+PR_PAGE)continue;
  s32 yy=y+(s32)(k-first)*44;u32 hover=row==pv->row,n=pv_choices(row);char text[40];unsigned len=0;
  text[0]=0;pv_text(text,&len,pr_names[row]);
  if(hover&&n>1&&row!=PR_FRAME){                /* where in the list: 120/383 */
   pv_text(text,&len," ");mm_number(text,39,&len,(row==PR_NOTES?pv->skins.note:row==PR_JUDGE?pv->skins.judge:row==PR_BEAM?pv->skins.beam:pv->skins.cover)+1);pv_text(text,&len,"/");mm_number(text,39,&len,n);}
  pv_centre(text,0,x+4,yy+(row<PR_SAVE?2:10),w-8);
  if(row<PR_SAVE){
   u32 pair=pv->style>=4&&!(PR_SHARED>>row&1),cells=pair?2:1;s32 cell=(w-8)/(s32)cells;
   for(u32 c=0;c<cells;c++){LOOP_PAD();
    u32 side=pair?c:pv->style==1?1:0,edit=hover&&(pair?pv->edit_mask>>c&1:pv->edit_mask!=0),by=pair?c:pv->edit_mask==2;
    s32 xx=x+4+(s32)c*cell;pv_editor_value(text,row,side);pv_centre(text,edit?(by?1:4):0,xx+2,yy+20,cell-4);
    if(edit){short box[4]={xx+2,(short)(yy+17),cell-4,19};menu_native_rect(box,by?0x602015:0x151560,80,3);}
   }
   if(pair){short split[4]={(short)(x+w/2),(short)(yy+20),1,13};menu_native_rect(split,menu_ink(MENU_LINE),90,3);}
  }
  if(hover){short band[4]={x+4,yy,w-8,40};menu_native_rect(band,menu_ink(MENU_BAND),80,3);short edge[4]={x+4,yy,3,40};menu_native_rect(edge,menu_ink(MENU_EDGE),100,3);}
  short rule[4]={x+4,(short)(yy+41),w-8,1};menu_native_rect(rule,menu_ink(MENU_RULE),80,3);
 }
 char page[16];unsigned n=0;mm_number(page,15,&n,at/PR_PAGE+1);mm_append(page,15,&n,"/",1);mm_number(page,15,&n,(seen+PR_PAGE-1)/PR_PAGE);
 fs_text(page,0,x+w-8-(s32)n*10,y-20,100);
}
static void pv_editor_draw(void){
 u32 hud=fs_word(0x2ad5e8);if(!hud||fs_phase()!=5||!pv_editor_font())return;
 pv_editor_samples(hud);
 /* Native BGA clipping: clear the usable BGA pane, never dim the playfield.
  * Original DP has no BGA pane; its lower-priority fallback is central70%.
  * CS battle has small outer movies: keep the compact panel outside lanes. */
 static const short panes[6][4]={{200,60,240,280},{4,64,140,284},{330,60,270,280},{40,60,270,280},{400,60,235,280},{200,90,240,280}};
 u32 layout=fs_word(hud);if(layout>5)return;const short *r=panes[layout];s32 x=r[0],y=r[1],w=r[2];
 fs_text_sized(pv->row<=PR_COVER?"SKIN":pv->row<PR_SAVE?"SCENE":"DONE",menu_accent(),x+8,y+8,100,10,0,2,0,0);
 if(pv->style>=4){fs_text_sized("P1",4,x+56,y+8,100,8,0,2,0,0);fs_text_sized("P2",1,x+76,y+8,100,8,0,2,0,0);}
 pv_editor_rows(x,y+28,w);
 u32 scheme=menu_scheme(menu.owner),pad=scheme==1||scheme==4;
 char hint[40];unsigned n=0;hint[0]=0;
 pv_text(hint,&n,pv->art.error?"NOT LOADED - KEPT THE LAST":pv->art.state?"LOADING":pv->edit_mask?(pad?"D-PAD VALUE  O DONE":scheme==3?"1/2 VALUE  5 DONE":"1/2 VALUE  6 DONE"):(pad?"D-PAD MOVE  O EDIT":scheme==3?"1/2 MOVE  5 EDIT":"1/2 MOVE  6 EDIT"));
 pv_centre(hint,pv->art.error?3:0,x+4,y+r[3]-62,w-8);
 n=0;hint[0]=0;pv_text(hint,&n,"START SAVE");pv_centre(hint,0,x+4,y+r[3]-42,w-8);
 n=0;hint[0]=0;pv_text(hint,&n,"SELECT CANCEL");pv_centre(hint,0,x+4,y+r[3]-24,w-8);
 short accent[4]={x,y,w,2};menu_native_rect(accent,menu_ink(MENU_EDGE),100,3);
 menu_native_rect(r,0,layout==5?70:95,3);
}
static void pv_editor_adopt(void){
 struct pv_skins *k=&pv->skins;
 if(!pv->accept){pv_skins_use(&pv->skins_was,0);if(pv->quit_menu)menu_close(0);return;}
 menu_customize=pv->cs_draft;
 if(k->cover<=(s32)PC_RANDOM)menu_customize.art[0][2]=menu_customize.art[1][2]=k->cover;
 if(k->cover==pv->skins_was.cover)for(u32 s=0;s<2;s++){LOOP_PAD();menu_customize.art[s][2]=customize.art[s][2];}
 pv_skins_use(k,0);menu.skins=menu.dirty=1;
 menu.draft.type[0]=pv->display_draft.type[0];menu.draft.type[1]=pv->display_draft.type[1];
 menu.draft.counters=pv->display_draft.counters;menu.draft.counters2=pv->display_draft.counters2;
 menu.draft.bpm_notice[0]=pv->display_draft.bpm_notice[0];menu.draft.bpm_notice[1]=pv->display_draft.bpm_notice[1];
 menu_close(1); /* outside PLAY, using existing recoverable settings writer */
}
#endif
