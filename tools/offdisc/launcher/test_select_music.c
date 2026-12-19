/* Host test for the launcher's Select music list (music/music.txt; tools/release/test_launcher_c.py). */
#define main launcher_main
#include "main.c"
#undef main
#include <assert.h>
#include <sys/stat.h>
int main(void) {
    mkdir("host:music", 0777);                                      /* the host build's DEV is "host:" */
    FILE *f = fopen("host:music/music.txt", "w");
    fputs("select music/select_zinrai-0e92da4c99a8.bin ZINRAI (AC)\nselect ../x.bin Outside\n"
          "select music/select_sparkle_shower-1.bin SPARKLE SHOWER (AC)\nselect music/no_name.bin\n"
          "decide music/select_sparkle_shower-1.bin music/sparkle_shower/season_decide-2.bin\n"
          "decide music/gone.bin music/x/y.bin\n", f);
    fclose(f);
    read_musics();
    assert(n_musics == 2 && !strcmp(musics[0].name, "ZINRAI (AC)") && !strcmp(musics[1].rel, "music/select_sparkle_shower-1.bin"));
    assert(!musics[0].decide[0] && !strcmp(musics[1].decide, "music/sparkle_shower/season_decide-2.bin"));
    assert(music_index() < 0);                                      /* nothing chosen: EMPRESS's own */
    strcpy(select_music, "SPARKLE SHOWER (AC)");
    assert(music_index() == 1);
    strcpy(select_music, "EPOLIS (AC)");
    assert(music_index() < 0 && !music_choose());                   /* no longer imported: EMPRESS's own, no error */
    puts("select music: ok");
    return 0;
}
