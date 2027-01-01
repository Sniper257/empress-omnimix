"""CLASS SELECT (container 455) and COURSE SELECT (457) as the Lincle arcade's. Where the rows stand is the runtime's (offdisc/courses.c)."""
import afp_native
import lincle_select
import resort_home
import resort_screens as R
import sirius_menus as M
import sirius_pictures
from native_anim import ANIMATION, CALLBACK, Sprite

SOFT = 'grd_bg', 'waku_top_grd01', 'waku_top_grd02', 'waku_top_grd03', *lincle_select.SOFT
FULL = 'waku_top', 'waku_under'
FROM, NAME_FROM, BEHIND_FROM = 120, 90, 130             # frames from which the frame, the words at the left and the print behind it all go round
LIGHT = 62                                              # and the light round the row
SIGNS_AT = 298, 24                                      # OK and EXIT, beside SINGLE or DOUBLE Play


def signs(arts, native, number, key=None):
    from lincle_screens import pill
    sprite = Sprite(pill(arts, native, *R.SIGNS[number]), alone=R.STAYS)
    return M.still(sprite, *SIGNS_AT, start=lincle_select.TRACK_FROM, end=R.S.LONG, pivot=tuple(v // 2 for v in sprite.image.size)), *lincle_select.told(arts, native, key)


def behind(art, arts, clip):
    """The arcade's film of the rings, standing, and what it has before it."""
    from lincle_screens import ground
    return R.endless(art, clip, BEHIND_FROM).records + ground(arts.rings('music'))


def class_select(native, arts):
    A, before = native.animations, native.used()
    if len(A) != 52 or len(native.sprites) != 194:
        raise ValueError('unknown container 455')
    arts.plates([A[n] for n in R.CLASS_PLATES], *signs(arts, native, 455))
    art = arts('dan_select', SOFT, lincle_select.EVEN, FULL)
    frame = R.endless(art, 'dan_in', FROM, lambda a: R.stand_in(art, a, {'dec_dp': 4}), without=('sel_bn_green', *WORDS))
    rows = [r for r in A[R.CLASS_MAIN].records if r.kind == CALLBACK and r.what == R.CLASS_LIST]
    for r in rows:
        r.end = R.S.LONG
    coming = R.named(art, art.animation('dan_in', first=0, last=FROM, hold=False), WORDS)
    for r in coming:
        r.end = WORDS_TO if r.end == FROM else r.end
    frame.records = coming + frame.records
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



WORDS_TO = 123                                          # the frame in which the game begins with dan_ani: until then the words at the left fall in
WORDS = 'txt_dan', 'txt_i', 'txt_nin', 'txt_tei', 'txt_option'          # dan_ani has them too, from the first frame of a choice on

CATEGORIES = {2: 'cate_ir', 3: 'cate_ir', 4: 'cate_ir', 5: 'cate_original'}
NAME, TEXT = 'ss_hc_p', 'tx_hc_1-5'                     # what the clips have where the program puts a course's name and the line above it
PANEL_MIDDLE, OWN_ROW = (115, 32), 9                    # in a course's bar: the middle of its name; how much lower the game's letters go
STYLE_AT, STYLE_PIVOT, STYLE_FROM = (457, 44), (72, 18), 90             # SINGLE or DOUBLE, as on CLASS SELECT: here the clip has only their ground
LIGHT_AT, LIGHT_PIVOT = (80, 295), (67, 72)             # round NORMAL's box (10031870)
PICTURES = {40: 'dec_2p', 41: 'dec_dp', 42: 'dec_sp', 111: 'decide_another', 113: 'decide_normal', 115: 'decide_hyper'}


def course_select(native, arts):
    from lincle_screens import COURSES, CourseLetters
    A, before = native.animations, native.used()
    if len(A) != 78 or len(native.sprites) != 378:
        raise ValueError('unknown container 457')
    arts.plates([A[n] for n in R.COURSE_PLATES], *signs(arts, native, 457, R.SELECT_LINE))
    art = arts('expert', SOFT, lincle_select.EVEN, FULL)
    small, large = CourseLetters(art), CourseLetters(art, small=False)
    frame = R.endless(art, 'expert_in', FROM, without=('cate_hitchart', 'yaji_yellow1', 'yaji_yellow2'))
    boxed = {name: Sprite(art.image('waku_' + name)) for name in ('normal', 'hyper', 'another')}
    boxes = R.course_boxes(art, LIGHT_AT, LIGHT_PIVOT)
    style = M.still(12, *STYLE_AT, start=STYLE_FROM, end=R.S.LONG, pivot=STYLE_PIVOT, kind=CALLBACK)
    R.shown(A[R.COURSE_MAIN], frame, [style, *boxes])
    A[R.COURSE_MAIN].records += [M.still(R.COURSE_LIST, 357, 204, end=R.S.LONG, kind=CALLBACK), *behind(art, arts, 'expert_bg')]
    for name in 'normal', 'hyper', 'another':           # offdisc/courses.c, course_light
        lit = art.animation('diff_waku_select')
        for r in R.named(art, lit, ('waku_normal',)):
            r.what = boxed[name]
        A.append(lit)
    light = R.endless(art, 'expert_change', LIGHT)
    A[R.COURSE_MARK].records, A[R.COURSE_MARK].length = light.records, light.length

    info = R.stand_in(art, art.animation('course_info'), {NAME: 1})
    line = Sprite(art.image('tx_irank'))
    for r in R.named(art, info, (TEXT,)):
        r.what = line
    R.shown(A[R.COURSE_NAME], info)
    info = R.stand_in(art, art.animation('course_info'), {TEXT: 10})
    for r in R.named(art, info, (NAME,)):
        R.replaced(info, r, [r.moved(R.LETTERS_APART * n, 0, kind=CALLBACK, what=R.COURSE_LETTER + n) for n in range(8)])
    R.shown(A[R.COURSE_OWN], info)
    R.shown(A[R.COURSE_MAKER], R.stand_in(art, art.animation('c_course_make'), {'course_make_usr': 11}))
    for n, name in zip(R.COURSE_ROWS, COURSES):
        word = Sprite(small.written(name))
        R.shown(A[n], art.animation('ir'), [M.still(word, *PANEL_MIDDLE, end=240, pivot=tuple(v // 2 for v in word.image.size))])
    for n, clip in CATEGORIES.items():
        R.shown(A[n], art.animation(clip))
    for n in R.COURSE_USERS:
        row = art.animation('ori_p1_myori', without=('ori_myori',))
        name = next(r for r in A[n].records if r.kind == ANIMATION)
        R.shown(A[n], row, [name.moved(0, OWN_ROW, end=row.length)])
        name.what.length = row.length                   # EMPRESS's goes round in 180 frames
        for r in name.what.records:
            r.end = row.length
    for numbers, letters in (R.COURSE_DECIDED, None), (R.COURSE_OWN_DECIDED, A[R.COURSE_LETTERS]):
        for n in numbers:
            decided = R.stand_in(art, art.animation('expert_decide'), {'dec_dp': 12, 'decide_another': 87})
            for r in R.named(art, decided, (NAME,)):
                r.kind, r.what, r.pivot = (ANIMATION, letters, (79, 23)) if letters else (CALLBACK, 109, (56, 23))
            decided.records[:0] = art.animation('expert_decide_w').records       # its white end
            R.shown(A[n], decided)
    R.course_cards(art, A)
    for n in R.COURSE_GONE:
        A[n].records = []
    R.trimmed(native, before)
    for n, picture in {**R.COURSE_SPRITES, **PICTURES}.items():
        if n not in R.COURSE_NAMES:
            native.sprites[n].image = art.image(picture)
    for n, name in zip(R.COURSE_NAMES, COURSES):
        native.sprites[n].image = large.written(name)
    native.sprites[298].image = art.image('tx_original_usr')
    for n, c in enumerate(R.COURSE_BIG):
        s = native.sprites[117 + n]
        s.image = M.centred(art.image('co_ori%d' % R.COURSE_ALPHABET.index(c)), s.size)


# CLASS MODE's results: container 30, and the arcade's two grounds behind each class: what stands as a picture, what moves as two animations
# after EMPRESS's (offdisc/courses.c, class_ground)
RESULT_AT, RESULT_AGAIN, OPENED, MOVING = 200, 30, 47, ('rt_yaji_', 'rt_boll', 'rt_dot_', 'rt_lc_waku', 'gray_text')


def moving(art):
    return [n for n in art.pictures.textures if n.startswith(MOVING)]


def class_result(native, arts):
    R.class_result(native, arts, {'dn_syo': 0, 'dn_dan': 1})
    for n, picture in (R.CLASS_RESULT_DP, 14), (R.CLASS_RESULT_SP, 25):         # the ground, which Resort Anthem's clips have within them
        own = native.animations[n]
        own.records.append(M.still(picture, 0, 0, end=own.length + 1000, kind=CALLBACK))
    art = arts('d_result')
    for clip in 'bg_faild', 'bg_clear':
        ground = R.endless(art, clip, RESULT_AGAIN, only=moving(art))
        ground.records += [r for r in art.animation(clip, without=moving(art), hold=False).records if r.end <= OPENED]        # the light in which it comes
        native.animations.append(ground)


def ground(failed):
    def picture(native, arts):
        art = arts('d_result')
        for sprite in native.sprites:
            sprite.image = resort_home.picture(art, 'bg_faild' if failed else 'bg_clear', RESULT_AT, moving(art))
    return picture


# DJ LEVEL after a course or a game: container 29. The arcade ends without such a page: EMPRESS's panels and numbers on the home screens' frame,
# with the arcade's letters for the levels
TOTAL_MAIN, TOTAL_GROUNDS, TOTAL_HERS = 6, (8, 9), (0, 9, 16, 31, 32, 67, 71, 72)
LEVELS, TOTAL_MODES = {10 + i: 'rank_' + c for i, c in enumerate('abcdef')}, {19: 'CLASS', 21: 'BEGINNER', 23: 'STANDARD', 25: 'HAZARD', 27: 'EXPERT', 29: 'FREE'}


def total(native, arts):
    A, S = native.animations, native.sprites
    if len(A) != 13 or len(S) != 73:
        raise ValueError('unknown container 29')
    before, hers = resort_home.begun(native, arts), {id(S[n]) for n in TOTAL_HERS}
    home, main = arts.home(), A[TOTAL_MAIN]
    main.records = resort_home.still_there([r for r in main.records if id(r.what) not in hers], main.length) + home.ground(('DJ LEVEL',), None, hints=False, info=False)
    main.length = R.S.LONG
    for n in TOTAL_GROUNDS:
        A[n].records = []
    art = arts('result')
    for n, picture in LEVELS.items():
        S[n].image = art.image(picture)
    resort_home.blank(native, *(n + 1 for n in TOTAL_MODES))
    for n, word in TOTAL_MODES.items():
        S[n].image = M.centred(R.shrunk(home.large(word), S[n].size), S[n].size)
    return resort_home.finished(native, before)


BUILD = {455: class_select, 457: course_select, 30: class_result, 29: total, **{n: ground(rank.endswith('FAILE')) for n, rank in sirius_pictures.CLASS.items()}}
