#include <assert.h>
#include "deployment.h"
char dl_game[DL_ROOT],dl_config[DL_ROOT],dl_boot[DL_ROOT],dl_cfg[80];
unsigned dl_persistent,dl_usb_active,dl_mmce_active;
int main(void){
 assert(!dl_exedir("mass0:/omnimix/launcher.elf")&&!strcmp(dl_config,"mass0:/omnimix/"));
 assert(!dl_exedir("mmce1:/OMNIMIX/BOOT.ELF")&&!strcmp(dl_config,"mmce1:/OMNIMIX/"));
 assert(!dl_exedir("host:D:\\test build\\omnimix\\launcher.elf")&&!strcmp(dl_config,"host:"));
 assert(!strcmp(dl_join(dl_config,"EMPRESS/base.txt"),"host:EMPRESS/base.txt"));
 assert(dl_device("host:")==4&&dl_device("host0:")==4&&dl_device("mass:/")==1&&dl_device("mmce0:/")==2&&dl_device("mc0:/")==3);
 assert(!dl_set_config("host:")&&!strcmp(dl_cfg,"host:launcher.cfg"));
 char out[DL_ROOT];assert(dl_root(out,"host:/../x"));
 return 0;
}
