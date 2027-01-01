"""EMPRESS's own songs switched off: what the game would take from them comes from the added songs."""
import json
import subprocess
import tempfile
import unittest
from pathlib import Path

OFFDISC = Path(__file__).resolve().parents[1] / 'offdisc'


def read(name):
    return (OFFDISC / name).read_text(encoding='utf-8')


class EmpressOff(unittest.TestCase):
    def test_the_title_demo_asks_for_its_songs_at_both_places(self):
        words = json.loads(read('reference-words.json'))['words']
        self.assertEqual({words['1a2a00'], words['1a2bc0']}, {'%08x' % (3 << 26 | 0x1a2c10 >> 2)})
        self.assertIn("for va in (0x1a2a00,0x1a2bc0):", read('build_vdisc.py'))
        self.assertIn('jal title_demo', read('songdb.S'))

    def test_the_folder_can_be_switched_off_and_its_files_stay_mapped(self):
        main = read('launcher/main.c')
        self.assertNotIn('style_locked', main)
        build = main[main.index('EMPRESS song: its sectors'):main.index('sdb->present[sg->id] = 1;')]
        self.assertLess(build.index('ext_line('), build.index('if (!on) continue;'))
        self.assertIn('if (s->on) seq[n++] = 1;', main)
        self.assertIn('id == 1 && !empress_on()', read('songdb.c'))

    def test_without_a_song_the_folder_does_not_come_back(self):
        # a DVD folder's styles.txt has no EMPRESS: its row was then added as if it had only been left out of the list
        main = read('launcher/main.c')
        self.assertNotIn('if (!have1) seq[n++] = 1;', main)
        self.assertIn('if (songs[i].id >= 0) { have1 = 1; seq[n++] = 1; }', main)

    def test_options_needs_no_song_of_empress(self):
        # MOVIE BRIGHT's film and the timing's test play are of songs that a disc leaves out: the game waited for them for good
        main, look = read('launcher/main.c'), read('title_demo.c')
        self.assertIn('if (ext_at(GAME_LBA + *W(FILE_TABLE + OPTIONS_FILM * 12))) return 0;', main)
        self.assertIn('apply_word(0x1c57dc, 0x24040000 | OPTIONS_FILM, 0x34040000 | fid, "options film")', main)
        self.assertIn('vd_there(game_file_lba(test_song_chart))', look)
        with tempfile.TemporaryDirectory() as t:
            exe = Path(t) / 'test_play'
            subprocess.run(['gcc', '-w', '-o', exe, OFFDISC / 'test_test_play.c'], check=True)
            subprocess.run([exe], check=True, stdout=subprocess.DEVNULL)

    def test_a_song_without_music_names_a_file_that_is_there(self):
        # its record is an EMPRESS song's, and the game waits for that song's music before it starts
        main = read('launcher/main.c')
        self.assertLess(main.index('\n    music_there();'), main.index('cache_publish(rel, sizeof rel, "records", all_recs'))
        self.assertIn('put(music, 0, 2, TUTORIAL_MUSIC);', main)

    def test_the_own_courses_need_the_songs_of_empress(self):
        self.assertIn('n >= MADE && !sdb.courses->number ? sdb.courses->own', read('courses.c'))

    def test_a_new_game_opens_the_home_folder(self):
        words = json.loads(read('reference-words.json'))['words']
        self.assertEqual({words['190e1c'], words['191ad8']}, {'%08x' % (3 << 26 | 0x1d8580 >> 2)})
        code = read('songdb.c')
        start = code.index('static s32 home_folder(void)')
        body = code[start:code.index('/* 0x18bcfc:', start)]
        source = '''#include <assert.h>
#include <string.h>
typedef int s32;typedef unsigned u32;typedef unsigned char u8;
#define I32(p) (*(s32 *)(p))
#define FOLD0 59
#define NFOLD 35
#define ROW_FOLDER 125
#define RM_EXH_FOLDER 58
#define RM_EXHARD 0
#define RM_ACTIVE(x) 0
static u8 ms[64], save[0x80], hidden;
#define MS_STATE ms
#define SONG_KEY 256
static u8 folds[9]={[7]=3};static struct {u32 home_folder;} skin;static struct {u32 event;u8 *slot_fold;} sdb={0,folds};
static s32 waits=-1;static s32 event_waits(void){return waits;}static s32 event_alias(s32 key,s32 other){(void)other;return key-SONG_KEY+100;}
#define rotation_on() (sdb.event!=0)
static s32 event_on(void){return 0;}
static s32 shown(s32 id){return id!=1 && !(hidden && id>=FOLD0);}
static s32 first_folder(void){return 0;}
''' + body + '''
int main(void){
 I32(save+0x68)=-1;I32(ms+0x38)=1;
 assert(saved_song(save)==-1&&saved_folder(-1)==0);                     /* other menus: closed, as the game has it */
 skin.home_folder=60;
 assert(saved_song(save)==ROW_FOLDER&&saved_folder(-1)==60);
 I32(ms+0x38)=0;assert(saved_song(save)==-1);I32(ms+0x38)=1;            /* BEGINNER */
 I32(save+0x68)=42;assert(saved_song(save)==42&&saved_folder(61)==61);  /* later in the game: where it was */
 waits=7;assert(saved_song(save)==107&&saved_folder(61)==FOLD0+3);waits=-1;     /* on the EXTRA STAGE: at the event's song */
 I32(save+0x68)=-1;hidden=1;assert(saved_song(save)==-1&&saved_folder(-1)==0);
 return 0;}'''
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / 't.c').write_text(source)
            subprocess.run(['cc', '-Wall', '-Werror', '-Wno-int-to-pointer-cast', '-o', d + '/t', d + '/t.c'], check=True)
            subprocess.run([d + '/t'], check=True)


if __name__ == '__main__':
    unittest.main()
