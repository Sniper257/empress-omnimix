"""The Lincle arcade's sounds for its PS2 game, made as Resort Anthem's (resort_sounds.py). What plays where is read in its program
(bm2dx.dll 2012090300). It has no ending and so no music for one: our credits have its title's."""
from functools import partial

import older_sounds
import resort_sounds as R
import select_music
import sirius_ending
import sirius_sounds

MODE, SELECT, TITLE, EXTRA, RESULT = 1120, 1121, 1130, 1131, 1133
DECIDE, EXTRA_DECIDE, ENTRY, START, CHOSEN = 1600, 1608, 1607, 1680, 1760
FOLDER = 2960                                           # a folder closes, or opens without a voice
OK, BACK = R.OK, R.BACK
BANKS = {1: {**{n: R.BANKS[1][n] for n in (*range(1, 14), *range(15, 20))}, 21: FOLDER, 23: 3360, 24: 3040},     # many numbers are Resort Anthem's; 23 a song won
         2: {1: 1128, 2: 1129, 3: DECIDE, 4: START, 5: EXTRA_DECIDE, 7: CHOSEN, 9: 2800, 10: 2880, 11: 4179, 12: 4259, 13: 4339, 14: ENTRY}}       # 7 a mode chosen, 14 the card's screens done (launcher, LINCLE_PICKS);
                                                        # 11 on: a narrator is chosen in CUSTOMIZE and says LINCLE
STREAMS = {44: SELECT, 48: MODE, 'course': SELECT, 'event5': EXTRA, 'party0': SELECT, 'party6': RESULT,      # STEP UP's song select and result
           **{'party%d' % n: sound for n, sound in enumerate((1134, 1135, 1136, 1137, 1127), 1)}}         # LINCLE KINGDOM's (offdisc/kingdom_screens.c)
# STEP UP: a stage cleared or a prize, the figure walks, the goal; the kingdom's choices; its result
EFFECTS = (3760, 3680, 3761), (2240, 1606), (3280, 3520, 3764, 3765, 3766, 3768, 3920, 4000, 3440, 3840, 4080, 3767)
CREDITS = '%dps2' % sirius_ending.SOUND                  # lincle_credits.py
find = partial(sirius_sounds.find, place=older_sounds.PLACES[1])
GAME = R.Game(19, BANKS, STREAMS, TITLE, 5, 4160, 64, FOLDER)
narrator = partial(R.narrator, game=GAME)


def made(ssp, megamix, home=True):
    """resort_sounds.made for Lincle; home: with STEP UP's and the kingdom's effects."""
    if not home:
        return R.made(ssp, megamix, GAME, home)
    own = select_music.empress(megamix, 2).read_bytes()
    levels = R.Levels(ssp)
    return {**R.made(ssp, megamix, GAME), CREDITS: R.stream(levels, TITLE, repeats=False), **{R.STORY_BANK % n: R.effects(own, slots, levels) for n, slots in enumerate(EFFECTS)}}
