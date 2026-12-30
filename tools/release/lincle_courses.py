"""CLASS SELECT (container 455) and COURSE SELECT (457) as the Lincle arcade's. Where the rows stand is the runtime's (offdisc/courses.c)."""
import afp_native
import lincle_select
import resort_screens as R
import sirius_menus as M
from native_anim import CALLBACK, Sprite

SOFT = 'grd_bg', 'waku_top_grd01', 'waku_top_grd02', 'waku_top_grd03', *lincle_select.SOFT
FULL = 'waku_top', 'waku_under'
FROM, NAME_FROM, BEHIND_FROM = 120, 90, 130             # frames from which the frame, the words at the left and the print behind it all go round
LIGHT = 62                                              # and the light round the row


def signs(native, number):
    from lincle_screens import pill
    sprite = Sprite(pill(native, *R.SIGNS[number]), alone=R.STAYS)
    return M.still(sprite, *lincle_select.SIGNS_AT, start=lincle_select.TRACK_FROM, end=R.S.LONG, pivot=tuple(v // 2 for v in sprite.image.size))


def behind(art, arts, clip):
    """The arcade's film of the rings, standing, and what it has before it."""
    from lincle_screens import ground
    return R.endless(art, clip, BEHIND_FROM).records + ground(arts.rings('music'))


def class_select(native, arts):
    A, before = native.animations, native.used()
    if len(A) != 52 or len(native.sprites) != 194:
        raise ValueError('unknown container 455')
    arts.plates([A[n] for n in R.CLASS_PLATES], signs(native, 455))
    art = arts('dan_select', SOFT, lincle_select.EVEN, FULL)
    frame = R.endless(art, 'dan_in', FROM, lambda a: R.stand_in(art, a, {'dec_dp': 4}), without=('sel_bn_green', *WORDS))
    rows = [r for r in A[R.CLASS_MAIN].records if r.kind == CALLBACK and r.what == R.CLASS_LIST]
    for r in rows:
        r.end = R.S.LONG
    R.shown(A[R.CLASS_MAIN], frame)
    A[R.CLASS_MAIN].records += [*rows, *behind(art, arts, 'dan_bg')]
    words, light = R.endless(art, 'dan_ani', NAME_FROM), R.endless(art, 'dan_change', LIGHT)
    A[R.CLASS_NAME].records, A[R.CLASS_NAME].length = light.records + words.records, R.S.LONG
    R.shown(A[R.CLASS_DECIDED], R.stand_in(art, art.animation('dan_decide'), {'dn_syo': 0, 'dn_dan': 2, 'dec_dp': 16}))
    R.class_rows(art, A)
    for n in R.CLASS_ARROWS:                            # this arcade has none
        A[n].records = []
    R.trimmed(native, before)
    for n, picture in R.CLASS_SPRITES.items():
        native.sprites[n].image = art.image(picture)


WORDS = 'txt_dan', 'txt_i', 'txt_nin', 'txt_tei', 'txt_option'          # dan_ani has them too, from the first frame of a choice on

BUILD = {455: class_select}
