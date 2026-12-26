/* Host test for the launcher's Lane cover and Keybeams settings (custom/catalog.txt kinds 2 to 4; tools/release/test_launcher_c.py). */
#define main launcher_main
#include "main.c"
#undef main
#include <assert.h>
#include <sys/stat.h>
int main(void) {
    mkdir("host:custom", 0777);                                     /* the host build's DEV is "host:" */
    FILE *f = fopen("host:custom/catalog.txt", "w");
    fputs("MMCA1\n1 19 30 64 64 custom/compiled/arcade_exp18-a.bin CANNON SPARK\n"
          "2 1 1 0 0 custom/compiled/arcade_lane000_wide-a.bin Lane cover 000\n"
          "2 151 1 0 0 custom/compiled/arcade_lane150_wide-a.bin Lane cover 150\n"
          "3 1 1 0 0 custom/compiled/arcade_lane000_narrow-a.bin Lane cover 000\n"
          "4 1 60 0 0 custom/compiled/arcade_beam00-a.bin Teal\n"
          "4 14 60 0 0 custom/compiled/arcade_beam13-a.bin Pink stars\n", f);
    fclose(f);
    read_cover_packs();
    assert(n_covers == 2 && covers[1].id == 151 && !strcmp(covers[1].name, "Lane cover 150"));
    read_beam_packs();
    assert(n_beams == 2 && beams[1].id == 14 && !strcmp(beams[1].name, "Pink stars") && strstr(beams[0].path, "beam00"));
    static skin_t s;
    static struct { struct custom_art_catalog c; struct custom_art_pack p[6]; } cat = {
        { CUSTOM_ART_VERSION, { 0, 1, 2, 1, 2 } },
        { { 19, 500 }, { 1, 501 }, { 151, 502 }, { 1, 503 }, { 1, 504 }, { 14, 505 } } };
    skin = &s; s.custom_art = &cat.c;
    cover_pack = 1; cover_choose();
    assert(s.cover_fid[0] == 503 && s.cover_fid[1] == 501);          /* narrow, wide */
    cover_pack = 151; cover_choose();
    assert(!s.cover_fid[0] && !s.cover_fid[1]);                       /* no narrow one: the in-game cover */
    cover_pack = 0; cover_choose();
    assert(!s.cover_fid[0] && !s.cover_fid[1]);
    beam_pack = 14; beam_choose(); assert(s.beam_fid == 505 && s.beam_pack == 14 && !s.cover_fid[0]);
    beam_pack = 9; beam_choose(); assert(!s.beam_fid && !s.beam_pack);      /* not converted: EMPRESS's own */
    beam_pack = 0; beam_choose(); assert(!s.beam_fid);
    puts("cover and beam packs: ok");
    return 0;
}
