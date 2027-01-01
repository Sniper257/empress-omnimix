"""The two long films of the Resort Anthem arcade that are drawn, not played, for its PS2 game: HOW TO PLAY (container 192), and the credits as
they are from beat #2 on, in the place of EMPRESS's staff roll (container 1,
which the runtime plays, tools/offdisc/credits.c, with the arcade's music, resort_sounds.py)."""
import resort_screens as R
import sirius_ending as S
import sirius_menus as M
from native_anim import SPRITE, Sprite

CLIP, LENGTH = 'ending_2', 6687
ROLLS, TOGETHER = 300, 24                               # from this frame on; names


def credits(native, arts):
    from PIL import Image
    art, before = arts('ending', ('bg', 'title_bg', 'lens_flare')), native.used()
    if len(native.animations) <= S.PLAYED + len(S.LAYERS):
        raise ValueError('unknown staff roll')
    roll = art.animation(CLIP, inside=True)
    if roll.length != LENGTH:
        raise ValueError('unknown credits')
    rolling = sorted((r for r in roll.records if r.kind == SPRITE and not r.what.alone and r.start > ROLLS), key=lambda r: r.start)
    for k, r in enumerate(rolling):                     # names that show together share their sheets
        r.what.alone = r.what.alone or 'roll %d' % (k // TOGETHER)
    roll.records.append(M.still(Sprite(Image.new('RGBA', (16, 16), (0, 0, 0, 255))), 320, 240, end=LENGTH + 1, pivot=(8, 8), zoom=((0, 4000, 3000),), blend=0))
    for a in native.animations:
        a.records = []
    native.animations[S.PLAYED] = roll
    R.trimmed(native, before)


HOW_TO_PLAY = 1                                         # the game plays this one animation for as long as it is
SWIMWEAR = 'goli_chara', 'goli_chara_b'                 # not taken


def how_to_play(native, arts, file='howto', clip='howtoplay', halved=('lens_flare', 'white_ring'), without=SWIMWEAR):
    art, before = arts(file, halved), native.used()
    film = art.animation(clip, without=without, inside=True)
    for a in native.animations:
        a.records = []
    native.animations[HOW_TO_PLAY] = film
    R.trimmed(native, before)


BUILD = {S.CONTAINER: credits, 192: how_to_play}
