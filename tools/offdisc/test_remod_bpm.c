/* Host test of floating_hispeed.c's fh_remod_ready, cut out by tools/release/test_remod_bpm.py. */
#include <assert.h>
#include <stdio.h>
typedef unsigned u32;
#define RM_DETAIL 4u
static u32 remod,phase,bpm;
#define RM_ACTIVE(bit) (remod&(bit))
#define fs_phase() phase
#define fh_bpm_set(v) (bpm=(v))
static struct {u32 live,need_start,start_bpm;} fhs;
#include "remod_ready.inc"
int main(void){
 bpm=84;fhs.live=1;fhs.need_start=1;
 assert(fh_remod_ready()&&bpm==84);                    /* no ReMOD: the update runs as ever */
 remod=RM_DETAIL;phase=0;assert(!fh_remod_ready());phase=3;assert(!fh_remod_ready());
 fhs.need_start=0;fhs.start_bpm=168;assert(fh_remod_ready()&&bpm==168);
 bpm=84;phase=4;assert(fh_remod_ready()&&bpm==168);     /* a restart sets the record's again */
 bpm=200;phase=5;assert(fh_remod_ready()&&bpm==200);    /* playing: the chart's own changes */
 bpm=84;phase=1;fhs.start_bpm=0;assert(fh_remod_ready()&&bpm==84);
 phase=4;fhs.need_start=1;assert(fh_remod_ready());     /* never held into the song */
 phase=0;fhs.live=0;assert(fh_remod_ready());           /* CUSTOMIZE PLAY SCENE */
 puts("remod bpm: ok");return 0;
}
