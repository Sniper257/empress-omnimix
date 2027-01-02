/* Portable offline launcher builder. Compiled to32-bit WASI; game instructions
 * are data only. Filesystem inputs are read-only; only /output is writable. */
#define HOST_TEST
#define CACHE_BUILDER                 /* what the launcher logs goes to stderr, always */
#include <stdio.h>
#include <errno.h>
#include <stdlib.h>
#include <string.h>
#include <dirent.h>
#include <sys/stat.h>
#include <assert.h>
#include "launcher/cont.h"
typedef unsigned long long u64;
char dl_game[64],dl_config[64],dl_boot[64],dl_cfg[80];
unsigned dl_persistent,dl_usb_active,dl_mmce_active;
static const char *game_mount="/game/",*config_mount="/config/";
void portable_boot_note(const char *fmt,...){(void)fmt;}
static const char *map_path(const char *p,char out[600]){
 const char *rel=0;const char *base=0;
 if(!strncmp(p,dl_config,strlen(dl_config))&&(!strncmp(p+strlen(dl_config),"launcher.cfg",12)||!strcmp(p+strlen(dl_config),"debug.cfg"))){base=config_mount;rel=p+strlen(dl_config);}
 else if(!strncmp(p,dl_game,strlen(dl_game))){rel=p+strlen(dl_game);if(!strncmp(rel,"cache/",6)){base="/output/cache/";rel+=6;}else base=game_mount;}
 if(!base){errno=EACCES;return 0;}
 if(snprintf(out,600,"%s%s",base,rel)>=600){errno=ENAMETOOLONG;return 0;}
 return out;
}
static FILE *cache_open(const char *p,const char *mode){char b[600];const char *q=map_path(p,b);if(!q)return 0;if(strpbrk(mode,"wa+")&&strncmp(q,"/output/cache/",14)){errno=EACCES;return 0;}return fopen(q,mode);}
static DIR *cache_opendir(const char *p){char b[600];const char *q=map_path(p,b);return q?opendir(q):0;}
static int cache_rename(const char *a,const char *b){char x[600],y[600];if(!map_path(a,x)||!map_path(b,y)||strncmp(x,"/output/cache/",14)||strncmp(y,"/output/cache/",14)){errno=EACCES;return -1;}return rename(x,y);}
static int cache_remove(const char *a){char x[600];if(!map_path(a,x)||strncmp(x,"/output/cache/",14)){errno=EACCES;return -1;}return remove(x);}
static long cache_size(const char *p){char b[600];struct stat st;const char *q=map_path(p,b);return !q||stat(q,&st)||!S_ISREG(st.st_mode)?-1:st.st_size;}
#define fopen cache_open
#define opendir cache_opendir
#define rename cache_rename
#define remove cache_remove
#define LAUNCHER_FILE_SIZE cache_size
#include "launcher/main.c"
#undef fopen
/* What an ISO is made of (release/disc_image.py): the game's memory as it is when the launcher starts it, and what the
 * disc's own page can still change in it: words, and where an address is odd, how many words from there on are 0. */
static u32 image_words=(RES_HI-RM_LO)/4;
static u32 *image_copy(void){u32 *to=malloc(image_words*4);if(to)memcpy(to,(void *)RM_LO,image_words*4);return to;}
static void image_back(const u32 *from){memcpy((void *)RM_LO,from,image_words*4);}
static void image_option(FILE *f,const char *key,const char *label){fprintf(f,"option %s %s\n",key,label);}
/* a value, which the memory has been brought to */
static void image_value(FILE *f,const char *key,const char *label,const u32 *was){
 const u32 *now=(u32 *)W(RM_LO);
 fprintf(f,"value %s %s\n",key,label);
 for(u32 i=0,n;i<image_words;i+=n){
  for(n=0;i+n<image_words&&now[i+n]!=was[i+n]&&!now[i+n];n++);
  if(n>1){fprintf(f,"word %x %x\n",(RM_LO+4*i)|1,n);continue;}
  n=1;if(now[i]!=was[i])fprintf(f,"word %x %x\n",RM_LO+4*i,now[i]);
 }
}
static int image_mode(FILE *f,const char *key,const char *label,const u32 *was,const char *mod){
 int bad=mod&&load_mod(mod);
 image_value(f,key,label,was);image_back(was);return bad;
}
static int image_write(u32 entry){
 u32 *before,*was,vd_at=RES_LO;FILE *f;int bad;
 if(!home_game||!sdb->event){fputs("The settings are not a PS2 game's\n",stderr);return -1;}
 if(video||accurate){fputs("The image's own resolution must be 480i, its ACCURACY MODE off\n",stderr);return -1;}
 if(!remod_present()){fputs("ReMOD is missing: remod/ has no patch file\n",stderr);return -1;}
 if(!(before=image_copy())||remod_apply())return -1;
 if(skin->remod&RM_DJLEVEL){fputs("ReMOD's rank plates are in the image\n",stderr);return -1;}
 while(*W(vd_at)!=0x4b534456u&&vd_at<RES_HI)vd_at+=4;
 if(!(was=image_copy()))return -1;
 if(!(f=fopen("/output/image.bin","wb")))return -1;
 bad=fwrite(was,4,image_words,f)!=image_words;bad|=fclose(f)!=0;
 if(bad||!(f=fopen("/output/image.txt","w")))return -1;
 fprintf(f,"image 1 %x %x\nentry %x\nvdisc %x\nspare %x %x %x\nremod %u\n",RM_LO,image_words*4,entry,vd_at,(u32)(asset_mem+10),asset_mem[10],asset_mem[11],skin->remod);
 image_option(f,"resolution","Resolution");
 bad=image_mode(f,"480i","480i",was,0)|image_mode(f,"480p480","480p",was,VIDEO_DIR[2])|image_mode(f,"480p","480p (448 lines)",was,VIDEO_DIR[1]);
 image_option(f,"accuracy","Accuracy mode");
 image_mode(f,"off","OFF",was,0);
 image_back(before);accurate=1;bad|=remod_apply();accurate=0;
 image_mode(f,"on","ON",was,0);
 free(before);free(was);
 return fclose(f)||bad?-1:0;
}
int main(int argc,char **argv){
 int image=argc==6&&!strcmp(argv[5],"image");
 if(argc!=5&&!image){fputs("Expected logical game/settings paths and mounts\n",stderr);return 2;}
#ifdef PORTABLE_LAUNCHER
 if(dl_root(dl_game,argv[1])||dl_set_config(argv[2]))
#else
 if(strcmp(argv[1],"host:")||strcmp(argv[2],"host:"))
#endif
 {fputs("Invalid logical game/settings path\n",stderr);return 2;}
#ifndef PORTABLE_LAUNCHER
 strcpy(dl_game,"host:");strcpy(dl_config,"host:");
#endif
 game_mount=argv[3];config_mount=argv[4];
 debug_load();
 if(debug_enabled||prep_watch_enabled){fputs("Set debug0 and prepprobe0 before building an offline cache\n",stderr);return 2;}
 read_mods();read_styles();read_voices();read_musics();read_note_skins();read_judge_skins();read_frames();read_menus();cfg_load();
 if(save_config_error){fprintf(stderr,"Cannot read settings: %s\n",cfg_error_status);return 2;}
 u32 entry=0;int r=build(&entry);
 if(r||!bc_saved&&!bc_hit||!sc_saved&&!sc_hit){fprintf(stderr,"CACHE BUILD FAILED: r=%d boot=%u/%u menu=%u/%u\n",r,bc_saved,bc_hit,sc_saved,sc_hit);return 1;}
 if(image&&image_write(entry)){fputs("IMAGE FAILED\n",stderr);return 1;}
 FILE *f=fopen("/output/receipt.txt","w");if(!f)return 1;
 fprintf(f,"cache_builder 1\nboot_hit %u\nboot_saved %u\nmenu_hit %u\nmenu_saved %u\nentry %x\n",bc_hit,bc_saved,sc_hit,sc_saved,entry);if(fclose(f))return 1;
 return 0;
}
