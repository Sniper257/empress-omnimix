/* Host test: a prepared image is tied to the game folder only when it names it (build_cache.h bc_folder;
 * tools/release/test_launcher_c.py). */
#define main launcher_main
#include "main.c"
#undef main
#include <assert.h>
#include <sys/stat.h>
static void runtime(const char *text)
{
    FILE *f = fopen("host:launcher/vdisc.txt", "w");
    fputs(text, f);
    fclose(f);
}
int main(void) {
    mkdir("host:launcher", 0777);                                   /* the host build's DEV is "host:" */
    runtime("W 1fbf00 0 0\npath_prefix 2 7fe0f0 64\nsave 1 7fe0a0\n");
    assert(!strcmp(bc_folder(), "any folder"));                     /* every path through the prefix */
    input_mode = 1;
    assert(!strcmp(bc_folder(), DEV));                              /* input capture: a log path in the image */
    input_mode = 0;
    runtime("path_prefix 2 7fe0f0 64\nS 1fbf00 1fbf04 launcher/usbd.irx\n");
    assert(!strcmp(bc_folder(), DEV));                              /* a module path patched in */
    runtime("W 1fbf00 0 0\n");
    assert(!strcmp(bc_folder(), DEV));                              /* no prefix: full paths */
    puts("cache folder: ok");
    return 0;
}
