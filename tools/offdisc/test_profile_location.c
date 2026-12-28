/* profile_location.h: where a save is, for EMPRESS, a chosen profile and SIRIUS PS2's own. */
#include <assert.h>
#include <string.h>
#include "profile_location.h"

int main(void)
{
    char a[64], b[64];
    assert(ml_game_id("") && ml_game_id("SLPM-55221") && !ml_game_id("SLPM55221"));
    ml_target t = { ML_SCHEMA, 0, 0, ML_OPEN, { 0 }, { 0 }, { 0 } }, own = { ML_SCHEMA, 1, 1, ML_OWN, { 7 }, "BISLPM-55221SIRIUS", { 0 } };
    assert(!ml_paths(&t, a, b) && !strcmp(a, "/BISLPM-55221BM2DX16/PROFILE.A"));
    assert(!ml_paths(&own, a, b) && !strcmp(a, "/BISLPM-55221SIRIUS/PROFILE.A") && !strcmp(b, "/BISLPM-55221SIRIUS/PROFILE.B"));
    own.uuid[0] = 0; assert(!ml_valid(&own));               /* the runtime makes the save with it */
    own.uuid[0] = 7; own.action = ML_OWN + 1; assert(!ml_valid(&own));
    return 0;
}
