"""The Lincle arcade's play screen for its PS2 game, as Resort Anthem's (resort_play.py), whose fourth frame it has too. Its FULL COMBO is
a file of its own, of ten the one that a player starts with."""
import resort_play as R
import sirius_play

COMBO, BORROWED = 'fcombo00', '_exp_effect'             # and what STAGE FAILED takes from there
SOFT = '_close_grd', '_close_bg_dot', '_lane_ef', '_lens_f', '_miss_ring', '_close_en', '_stage_failed_blue', '_stage_failed_glow_1', BORROWED, '_b_glow', '_sonic_wave'
VERSION = *R.VERSION[:-1], ('_sco09', *R.VERSION[-1][1:])                # 2DX19

FRAMES = {'lincle': R.Numbers(((55, 416), (501, 416)), ((83, 430), (501, 430)), ((208, 423), (459, 423)), ((172, 350), (413, 350)), (296, 453)),
          'lincle_silver': R.Numbers(((55, 416), (502, 416)), ((83, 430), (502, 430)), ((207, 422), (456, 422)), ((172, 349), (413, 349)), (295, 453)),
          'lincle_purple': R.Numbers(((55, 416), (501, 416)), ((83, 430), (501, 430)), ((206, 422), (455, 422)), ((172, 349), (413, 349)), (294, 452))}
DOUBLES = {'lincle': R.Numbers(((55, 422),), ((503, 422),), ((459, 423),), ((296, 335),), (296, 453)),
           'lincle_silver': R.Numbers(((55, 423),), ((503, 423),), ((456, 422),), ((294, 326),), (295, 453)),
           'lincle_purple': R.Numbers(((55, 423),), ((504, 423),), ((454, 422),), ((294, 326),), (294, 452))}
PERCENT_STEPS, DOUBLE_STEPS, EFFECT = (0, 11, 25), (0, 10, 23), (320, 434)
HIDDEN = 'bpm_min', 'bpm_max'
WIDE_EFFECT = {'lincle': 86, 'lincle_silver': 86, 'lincle_purple': 86, 'resort_anthem_silver': 80}
OTHERS = {'resort_anthem_silver': 3}                    # its number here


def lettering(native, art, framed):
    R.lettering(native, art, framed, VERSION)


def framed(native, arts):
    """With the digits and words for the lowest and the highest tempo, which the arcade shows only where it changes (offdisc/arcade_frame.c)."""
    from native_anim import Sprite
    art = arts(R.FILE)
    lettering(native, art, True)
    native.sprites += [Sprite(art.image('_bpm_m%02d' % n)) for n in range(10)]
    native.sprites += [Sprite(arts('gmframe%d' % n).image(word)) for n in (0, 1) for word in HIDDEN]     # the second's are the third's too


def placed(calls, places, name):
    if name in OTHERS:
        one, two = R.FRAMES[name], R.DOUBLES[name]
    else:
        one, two = FRAMES[name], DOUBLES[name]
        calls, places = ({**c, own[1]: EFFECT} for c, own in ((calls, R.CALLS), (places, R.DOUBLE_CALLS)))
    return R.put(calls, R.CALLS, one, PERCENT_STEPS), R.put(places, R.DOUBLE_CALLS, two, DOUBLE_STEPS)


def signs(number, native, arts):
    art, combo = arts(R.FILE, SOFT), arts(COMBO, SOFT)
    for pictures in art.file.r.textures, art.pictures.textures:
        pictures.setdefault(BORROWED, combo.pictures.textures[BORROWED])
    R.signs(number, native, art, combo)


BUILD = {sirius_play.CONTAINER: lambda native, arts: lettering(native, arts(R.FILE), False), **{n: lambda native, arts, n=n: signs(n, native, arts) for n in R.NOTES}}
