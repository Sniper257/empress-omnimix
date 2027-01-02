"""EMPRESS's screens in the look of the Resort Anthem arcade, its animations as they are (afp_native.py); resort_menus.py builds them
with song select."""
import shutil
import subprocess
from functools import cached_property

import afp_native
import native_anim as N
import resort_timing
import sirius_home
import sirius_menus as M
import sirius_pictures
import sirius_screens as S
from native_anim import ANIMATION, CALLBACK, SPRITE, Animation, Record, Sprite
from older_frames import Txp2
from sirius_screens import trimmed


class Art:
    """The pictures and clips of one of the arcade's files."""
    def __init__(self, data, halved=(), smooth=(), full=()):
        self.file = Txp2(data)
        self.clips, self.pictures = afp_native.Clips(self.file), afp_native.Pictures(self.file.r.textures, halved, smooth, full)

    def image(self, name):
        return self.pictures.textures[name].convert('RGBA').copy()

    def animation(self, clip, **part):
        return afp_native.animation(self.clips, self.pictures, clip, **part)


ORANGE = 36                                             # hue for EMPRESS's pinks


def orange(colours):
    return M.blue(colours, ORANGE)


def sliced(image, size, edge):
    """An image drawn out to a size, `edge` px at every side as they are."""
    from PIL import Image
    (w, h), (W, H), e = image.size, size, edge
    out = Image.new('RGBA', size)
    for x, tx, sw, dw in ((0, 0, e, e), (e, e, w - 2 * e, W - 2 * e), (w - e, W - e, e, e)):
        for y, ty, sh, dh in ((0, 0, e, e), (e, e, h - 2 * e, H - 2 * e), (h - e, H - e, e, e)):
            out.paste(image.crop((x, y, x + sw, y + sh)).resize((dw, dh), Image.BILINEAR), (tx, ty))
    return out


def shown(own, new, more=()):
    """EMPRESS's animation with the arcade's records, for as long as the longer one lasts."""
    own.records = [*more, *new.records]
    own.length = new.length


# Title: container 3's logo coming in and staying, for both discs and at both heights; the change to the next screen
LOGO_IN, LOGO, LOGIN, TITLE_BACKS = (3, 4, 5, 6), (8, 9, 10, 11), (1, 2), (7, 18)
PRESS_START, PRESS_START_ANIMATION = 56, 12
COINS = 'coin', 't_swipe_card', 't_insert_tokens', 't_insert_key', 't_insert_card', 'start', 'paseli_on', 'paseli_off', 'event_mark'
TITLE_BACK = 'title_bg', 'title_grd1'


TITLE_HALVED = 'lens_flare', 'login_flare', 'login_flare_orange', 'white_ring', 'title_bg', 'login_bg', 'wave_bottom'


def title(native, arts, halved=TITLE_HALVED, smooth=(), without=COINS, back=TITLE_BACK, login='login'):
    art = arts('title', halved, smooth)
    if len(native.animations) != 25:
        raise ValueError('unknown container 3')
    before, A = native.used(), native.animations
    for numbers, clip in (LOGO_IN, 'logo_in'), (LOGO, 'logo_taiki'), (LOGIN, login):
        made = art.animation(clip, without=without)
        for n in numbers:
            shown(A[n], made, [r for r in A[n].records if r.kind == ANIMATION and r.what is A[PRESS_START_ANIMATION]])
    back = art.animation('logo_taiki', only=back)
    for n in TITLE_BACKS:
        shown(A[n], back)
    native.sprites[PRESS_START].image = M.centred(art.image('start'), native.sprites[PRESS_START].size)
    trimmed(native, before)


# Results: container 2's animations and the arcade's of the same names (sirius_screens.RESULT); the game's numbers and texts stay its
# callbacks, moved to where the arcade has them (CALLBACK_AT: number, side)
RESULT = ('1p_aa 1p_aaa 1p_abcdef 1p_local_win - 2p_aa 2p_aaa 2p_abcdef 2p_local_win - clear failed new_rec_1p new_rec_2p '
          'result_clearbg result_clearbg_1p result_clearbg_2p result_golibg result_golibg_1p result_golibg_2p '
          'result_failedbg result_failedbg_1p result_failedbg_2p result_golibg result_golibg_1p result_golibg_2p').split()


# what the game puts into them: the clips have a picture of each to show where
ROWS = {48: '1p_graph_target', 46: '1p_graph_mybest', 45: '1p_graph_djlevel'}      # of the score graph: those that there are, from the top
LETTER, PERSON = 'rank_a', 21                            # the picture behind a good result: her callback
FILLED = LETTER, 'win', 'lose', *ROWS.values(), *('re_diff_' + d for d in ('beginner', 'tutorial', 'normal', 'hyper', 'another'))
RESULT_SPRITES = {
    **ROWS, **{30 + i: 'rank_' + c for i, c in enumerate('abcdef')}, 43: 'lose', 44: 'win', **{117 + i: 'score%d' % i for i in range(10)},
    78: 'bonus11900', 79: 'bonus4620', 80: 'bonus19990', 81: 'bonus5730', 82: 'bonus3110', 99: 'score19990', 100: 'score11900', 101: 'score4620',
    102: 'score5730', 103: 'score3110', 110: 're_graph_max', **{111 + i: 're_graph_' + c for i, c in enumerate('abcdef')},
    **{128 + 2 * i + red: 'graph_%d%s' % (i, '_r' * red) for i in range(10) for red in (0, 1)}, 150: 'nr_ano', 152: 'nr_normal', 153: 'nr_hyper',
    197: 're_diff_beginner', 198: 're_diff_tutorial', 199: 're_diff_another', 201: 're_diff_normal', 202: 're_diff_hyper',
    206: 'graph_minus', 207: 'graph_minus_r', 208: 'graph_plus', 209: 'graph_plus_r'}


def pictured(native, art, names):
    """EMPRESS's sprites that her program shows, as the arcade has them."""
    for n, name in names.items():
        image, size = art.image(name), native.sprites[n].size
        if image.width > size[0] or image.height > size[1]:
            raise ValueError('%s is larger than sprite %d' % (name, n))
        native.sprites[n].image = image if image.size == size else M.centred(image, size)


RESULT_COMBO = 'fullcombo'                              # CLEAR's with a FULL COMBO, after EMPRESS's animations (offdisc/stage_result.c)


def behind(art, animation, number, size):
    """The clip's last, plain pictures stand for one that the program chooses: the game's callback of that number, of that size."""
    plain = {id(s) for key, s in art.pictures.made.items() if key[0] is None}
    for r in reversed(animation.records):
        if id(r.what) not in plain:
            break
        w, h = r.what.image.size
        r.keys[1] = [(t, round(x * w / size[0]), round(y * h / size[1]), z) for t, x, y, z in r.keys[1]]
        r.kind, r.what, r.pivot = CALLBACK, number, (size[0] // 2, size[1] // 2)


RESULT_HALVED = 'light_orange', 'orangeball', 'lostball', 'yellowball2', 'wave_bottom', 'red_wave_bottom', 'blue_wave_bottom'


def result(native, arts, halved=RESULT_HALVED, clips=RESULT, plates=resort_timing.plates):
    """plates: what adds FAST and SLOW, or None, as in the arcade."""
    art = arts('result', halved)
    if len(native.animations) != 39:
        raise ValueError('unknown container 2')
    before = native.used()
    for own, clip in zip(native.animations, clips):
        if clip != '-':
            filled = [n for n in FILLED if n != LETTER or not clip.endswith(('_aa', '_aaa'))]      # only one letter is the game's
            new, calls = art.animation(clip, without=filled), [r for r in own.records if r.kind == CALLBACK]
            for r in calls:                                 # what stays to the end of hers stays to the end of the arcade's longer clip
                if r.end >= own.length:
                    r.end = new.length + 1
            if any(r.what == PERSON for r in calls):
                calls = [r for r in calls if r.what != PERSON]
                behind(art, new, PERSON, (640, 480))
            shown(own, new, calls)
    if plates:
        plates(art, native.animations)
    trimmed(native, before)
    native.animations.append(art.animation(RESULT_COMBO))
    pictured(native, art, RESULT_SPRITES)


# NEW RECORD's lines, behind all the others: offdisc/new_record.c has them in this order
RECORD_LINES = [*('ec_' + n for n in ('nplay', 'faile', '5k_ascr_clear', 'easyc', 'clear', 'hdcle', 'fcr', 'fcb', 'fcw')), *('lv_%ss' % n for n in ('aaa', 'aa', *'abcdef')),
                'nr_yaji', 'nr_exsco', 'nr_misscount', *('score%d' % k for k in range(10))]
RECORD_FIRST = 222


def record_lines(native, art, lines=RECORD_LINES):
    if len(native.sprites) != RECORD_FIRST:
        raise ValueError('unknown pictures in container 2')
    native.sprites += [Sprite(art.image(n), alone='new record') for n in lines]


def stage_result(native, arts):
    result(native, arts)
    record_lines(native, arts('result', RESULT_HALVED))


# GAME OVER: container 308
GAME_OVER = 2


GAME_OVER_HALVED = 'lens_flare', 'white_ring', 'bg_bottom', 'bg_top', 'wave_top_white', 'wave_line', 'top_2wave', 'loca_bg'


def game_over(native, arts, halved=GAME_OVER_HALVED, smooth=()):
    art = arts('gameover', halved, smooth)
    if len(native.animations) != 14:
        raise ValueError('unknown container 308')
    before = native.used()
    shown(native.animations[GAME_OVER], art.animation('gameover'))
    trimmed(native, before)


# Mode select: container 459. EMPRESS's callbacks say where its name (0) and text (2) are; the list is the runtime's (select_badges.c,
# mode_panels): the light round the chosen panel, a panel's upper and lower part, the machine on it, then the names in it
MODE_SPRITES, MODE_ANIMATIONS = S.MODE_SPRITES, S.MODE_ANIMATIONS
MODE_TEXTS = {99: ('co_ex', None), 133: ('co_dan', None), 90: ('co_tuto', None), 123: ('co_beg1', (0, 0, 184, 21)), 127: ('co_stan7k', (0, 43, 240, 68)),
              124: ('co_free1', (81, 0, 212, 22), (0, 22, 120, 43))}    # the arcade's; the parts that do not speak of credits, stages or buttons
MODE_OWN_TEXTS = 98, 100, 101, 102, 125, 132            # what the arcade has no mode for: EMPRESS's in its look
STORY_TEXT = 'co_story'
OWN_NAME = {'DANI': 'class', 'PARTY': 'story'}
NAME_LEFT, NAME_MIDDLE, TEXT_AT = 88, 207, (92, 240)
LISTED = 'list_sel_waku', 'panel_active', 'panel_mini', 'list_tutorial', 'icon_paseli', 'icon_credit', 'list_panel_top', 'list_panel_bottom', 'mini_kyotai'
PLACED = 'bn_tutorial', 'co_premium_free', *('p_free_ascii_%d' % n for n in range(10)), 'play_time', 'money_credit', 'sel_beatfree'
FLOWER = 'haibisukasu', 'black_maru1', 'black_maru2', 'black_maru3', 'black_maru4', 'line_blue', 'line_yelow', 'line_pink', 'white_ring', 'mode_close'
PANEL_AT = 160, 90                                      # select_badges.c, panel_draw
FLOWER_FROM = 60                                       # m_change's `loop`: the lines' light comes and goes
FRAME_FROM = 120                                       # mode_in: from here on only what goes round for ever


STAYS = 'stays'


def alone(sprite, pivot=(0, 0), at=(0, 0), length=180, **more):
    return Animation([M.still(sprite, *at, end=length, pivot=pivot, **more)], length)


def endless(art, clip, first, change=lambda animation: animation, begin=0, **part):
    """A clip once, from its frame `begin`, and from `first` on that part of it again and again. change: what is done to both."""
    once, again = change(art.animation(clip, first=begin, last=first, hold=False, **part)), change(art.animation(clip, first=first, **part))
    for r in again.records:                             # what stays shares its sheets with nothing that goes
        if r.kind == SPRITE and not r.what.alone:
            r.what.alone = STAYS
    return Animation([afp_native.looped(again, first - begin), *once.records], S.LONG)


SIGNS = {459: (145, 143), 455: (170, 169), 457: (300, 299)}         # the PS2's buttons for OK and EXIT


def stacked(images):
    from PIL import Image
    out = Image.new('RGBA', (max(i.width for i in images), sum(i.height for i in images)))
    for n, image in enumerate(images):
        out.paste(image, (0, sum(i.height for i in images[:n])))
    return out


def signs(native, arts, number=459):
    import resort_home
    return arts.home().pill(native, *SIGNS[number], resort_home.BETWEEN)


def mode(native, arts):
    import resort_home
    import resort_letters as L
    pill = signs(native, arts)
    art = arts('mode', ('lens_flare', 'white_ring', 'mode_decide_bg', 'wave_bottom'))
    A, before = native.animations, native.used()
    if len(A) != MODE_ANIMATIONS or len(native.sprites) != MODE_SPRITES:
        raise ValueError('unknown container 459')
    letters = L.Letters(art)
    name = lambda word, size: OWN_NAME.get(word) or (word.lower() if size + '_' + word.lower() in art.pictures.textures else None)
    large = {w: Sprite(art.image('bn_' + name(w, 'bn')) if name(w, 'bn') else letters.written(w)) for w in S.WHEEL}
    small = {w: Sprite(art.image('list_' + name(w, 'list')) if name(w, 'list') else letters.written(w, L.SMALL)) for w in S.WHEEL}
    number = {id(s): n for n, s in enumerate(native.sprites)}
    said = {n: w for w, n in zip(S.MODES, S.MODE_NAMES)}
    labels = {n + k for n in S.MODE_LABELS for k in (0, 1)} | set(S.TABS)
    big = lambda w: alone(large[w], (0, large[w].image.height // 2), S.NAME_AT, 120)
    for a in A:
        there = {number.get(id(r.what)) for r in a.records if r.kind == SPRITE}
        word = next((said[n] for n in there if n in said), None)
        if word:
            a.records = big(word).records
        elif there & labels:
            a.records = []
    for n in (*S.MODE_LIST, *S.MODE_BIG[1:], S.MODE_ARROWS):
        A[n].records = []
    for r in A[S.MODE_BIG[0]].records:                  # the name and the text come up as in the arcade's m_change
        r.keys = [[(0, NAME_LEFT, NAME_MIDDLE + 27, 0), (19, NAME_LEFT, NAME_MIDDLE, 0)], [], [(0, 100 << 8), (18, 100)], []]
        r.start, r.blend, r.pivot = 0, M.NORMAL, S.NAME_AT
    A[S.MODE_BIG[0]].records = A[S.MODE_BIG[0]].records[:1]
    A[S.MODE_TEXT].records = [M.still(2, *TEXT_AT, start=6, end=A[S.MODE_TEXT].length, kind=CALLBACK, blend=M.NORMAL, alpha=((6, 100 << 8), (20, 100)))]
    main = endless(art, 'mode_in', FRAME_FROM, without=(*LISTED, *PLACED))
    flower = art.animation('m_change', only=FLOWER, first=FLOWER_FROM)   # its end stays under the name
    shown(A[S.MODE_MAIN], main, [afp_native.looped(flower, FRAME_FROM)])
    A[S.MODE_BACK].records = []
    decided = art.animation('decide_standard')
    word = named(art, decided, ('bn_standard',))
    if not word:
        raise ValueError('no mode in decide_standard')
    for r in word:
        r.kind, r.what, r.pivot = CALLBACK, 0, S.NAME_AT
        r.keys[0] = [(t, x - 130 + 1, y, z) for t, x, y, z in r.keys[0]]
    shown(A[S.MODE_DECIDED], decided)
    halves = [(Sprite(art.image(n)), art.image(n).size) for n in ('list_panel_top', 'list_panel_bottom')]
    light = Sprite(art.image('list_sel_waku'))
    x, y = PANEL_AT
    A += [alone(light, (154, 78), PANEL_AT), *(alone(s, (w // 2, h // 2), PANEL_AT) for s, (w, h) in halves),
          alone(Sprite(art.image('mini_kyotai')), (34, 44), (x + 55, y + 35)),
          *(alone(small[w], (0, small[w].image.height // 2), (x - 100, y + 9)) for w in S.WHEEL), big('PARTY'),
          alone(pill.what, at=resort_home.BETWEEN)]
    plates = [afp_native.Animation() for _ in PLATES]
    arts.plates(plates)
    A += plates
    resort_home.play_style(native, arts.home(), resort_home.GOLD)
    trimmed(native, before)
    for n, (text, *boxes) in MODE_TEXTS.items():
        native.sprites[n].image = stacked([art.image(text).crop(box) for box in boxes])
    for n in MODE_OWN_TEXTS:
        native.sprites[n].image = L.plain(native.image(n))
    native.sprites.insert(MODE_SPRITES, Sprite(art.image(STORY_TEXT)))


# The bar at the foot with the players' plates, from the arcade's common: EMPRESS's animations for 1P, both, 2P and DOUBLE with the
# numbers of the callbacks for the names. One player has one plate, at the left (1007f5c0); front: what stands before the line
PLATES = ('player01_panel',), ('player01_panel', 'player02_panel'), ('player02_left',), ('player_dp_panel',)
PLATES_AT, NAMES_AT = ((139, 436), (501, 436)), ((174, 435), (475, 435))


def bars(art, animations, *front):
    line, plate = (art.animation('player', only=('_' + n,)) for n in ('player_line', 'player01_panel'))
    come = {r.keys[0][-1][1] > 320: r for r in plate.records}
    for own, plates in zip(animations, PLATES):
        names = sorted({r.what for r in own.records if r.kind == CALLBACK})
        records = list(front)
        for side, name in enumerate(plates):
            r = come[bool(side)]
            records += [M.still(n, *NAMES_AT[side], start=r.start, end=line.length + 1, pivot=(1, 1), kind=CALLBACK) for n in names[side:side + 1]]
            records.append(Record(SPRITE, Sprite(art.image('_' + name), alone=STAYS), r.blend, r.start, r.end, r.pivot, r.keys))
        for r in line.records:
            r.what.alone = STAYS
        shown(own, line, records)


def stand_in(art, animation, callbacks):
    """Where the clip has a picture that the program chooses, the game's callback of that number."""
    numbers = {id(s): callbacks[key[0]] for key, s in art.pictures.made.items() if key[0] in callbacks}
    animation.records = [r for r in animation.records if id(r.what) not in numbers or r.blend != afp_native.SUBTRACT]
    for r in animation.records:
        if id(r.what) in numbers:
            r.kind, r.what = CALLBACK, numbers[id(r.what)]
    return animation


# CLASS SELECT: container 455. The rows' places are the runtime's (courses.c, resort_row)
CLASS_ROWS = {**{n: '%ddan' % d for d, n in ((10, 0), (11, 1), (2, 4), (3, 7), (4, 9), (5, 11), (6, 13), (7, 15), (8, 17), (9, 18))}, 30: 'syodan',
              **{n: '%dkyu' % k for k, n in ((1, 2), (2, 5), (3, 8), (4, 10), (5, 12), (6, 14), (7, 16))}}
CLASS_MAIN, CLASS_NAME, CLASS_DECIDED, CLASS_CARDS, CLASS_ARROWS, CLASS_PLATES = 21, 19, 20, ((3, 8), (6, 12)), (51, 50), (26, 27, 28, 29)
CLASS_GONE = 22, 23, 24, 25
CLASS_LIST = 5                                          # the callback that draws the rows and the arrows
CLASS_LETTERS = {35: 'dan', 36: '1', 37: '10', 40: '2', 42: '3', 44: '4', 46: '5', 48: '6', 50: '7', 52: '8', 54: '9', 57: 'syo', 59: 'den', 61: 'kai', 63: 'kyu'}
CLASS_SPRITES = {67: 'dec_2p', 68: 'dec_dp', 69: 'dec_sp', 80: 'sel_fugo', 81: 'sel_go', 82: 'sel_no', **{98 + i: 'ta_%02d' % i for i in range(10)},
                 **{n: 'dn_' + c for n, c in CLASS_LETTERS.items()}}
CLASS_FROM, CLASS_IDLE, CLASS_NAMED, CLASS_LIGHT = 120, 120, 60, 19      # frames: the ground, the arrows, the name and the light round the row go round from there


def class_rows(art, A):
    """The ranks' bars, and each player's part of the courses played."""
    for n, banner in CLASS_ROWS.items():
        shown(A[n], art.animation(banner + '_banner'))
    for n, first in CLASS_CARDS:                        # the game's second is for a 2P who plays alone: at the left too (10044e59)
        card = art.animation('1p_card_info')
        digits = sorted((r for r in card.records if r.what in [s for key, s in art.pictures.made.items() if key[0] in ('ta_00', 'ta_01')]), key=lambda r: r.keys[0][0][1])
        stand_in(art, card, {'sel_no': first})
        for k, r in enumerate(digits):
            r.kind, r.what = CALLBACK, first + 1 + k
        shown(A[n], card)
    for n in CLASS_GONE:
        A[n].records = []


def class_select(native, arts):
    A, before = native.animations, native.used()
    if len(A) != 52 or len(native.sprites) != 194:
        raise ValueError('unknown container 455')
    pill = signs(native, arts, 455)
    arts.plates([A[n] for n in CLASS_PLATES], pill)
    art = arts('dan_select', ('dan_select_bg', 'orange_waku', 'wave_bottom', 'bubble_bg', 'white_ring', 'gig_boke'))
    fill = lambda animation: stand_in(art, animation, {'dn_7': 0, 'dn_kyu': 2, 'dec_dp': 4})
    shown(A[CLASS_MAIN], endless(art, 'dan_in', CLASS_FROM, fill, without=('sel_bn_green',)), [r for r in A[CLASS_MAIN].records if r.kind == CALLBACK and r.what == CLASS_LIST])
    A[CLASS_MAIN].records[0].end = S.LONG
    name = [fill(art.animation('dan_ani', last=CLASS_NAMED, hold=False)), fill(art.animation('dan_ani', first=CLASS_NAMED))]
    light = endless(art, 'dan_change', CLASS_LIGHT)
    A[CLASS_NAME].records = [afp_native.looped(name[1], CLASS_NAMED), *name[0].records, *light.records]
    A[CLASS_NAME].length = S.LONG
    decided = stand_in(art, art.animation('dan_decide'), {'dn_7': 0, 'dn_kyu': 2, 'dec_dp': 16})
    for r in decided.records:
        if r.kind == CALLBACK and r.what == 16:             # in the middle here; SP's is 8 narrower than the clip's
            r.pivot = r.pivot[0] - 4, r.pivot[1]
    shown(A[CLASS_DECIDED], decided)
    class_rows(art, A)
    for n, clip in zip(CLASS_ARROWS, ('yaji_up', 'yaji_down')):
        A[n].records, A[n].length = [afp_native.looped(art.animation(clip), CLASS_IDLE)], S.LONG
    trimmed(native, before)
    for n, picture in CLASS_SPRITES.items():
        native.sprites[n].image = art.image(picture)


# COURSE SELECT: container 457. The rows' places are the runtime's (courses.c, resort_course), and which of the lights shows (songdb.S,
# course_light_hook)
EXPERTS = 1, 3, 4, 5, 6, 7, 9, 10, 11, 12               # of the arcade's twelve, in our order (launcher/courses_resort.h)
COURSE_ROWS, COURSE_USERS, COURSE_CATEGORIES = range(21, 31), range(33, 39), {2: 'cate_ir1', 3: 'cate_ir1', 4: 'cate_ir1', 5: 'cate_user'}
COURSE_MAIN, COURSE_NAME, COURSE_OWN, COURSE_MAKER, COURSE_MARK, COURSE_LETTERS = 14, 6, 7, 8, 77, 73
COURSE_DECIDED, COURSE_OWN_DECIDED, COURSE_CARDS, COURSE_PLATES = (10, 11), (12, 13, 32), ((0, 57), (1, 72)), (39, 40, 41, 42)
COURSE_GONE = 9, 15, 16, 17, 18, 19, 20
COURSE_LIST, COURSE_LETTER, LETTERS_APART = 19, 2, 20    # callbacks: the rows, the first of eight letters
COURSE_LEVELS = ('normal', 'dif_no_00', 22, 33, 35), ('hyper', 'dif_hy_00', 21, 29, 28), ('another', 'dif_ano_00', 20, 25, 32)    # callbacks: the stages' bars, the sum's tens (units before them), the light when that one is chosen
COURSE_NAMES = 53, 51, 58, 48, 52, 55, 50, 49, 59, 54   # sprites, course by course
COURSE_ALPHABET = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-$.&!?#*'      # asc_ori0 and on
COURSE_BIG = '0123456789A&B-CD$.E!FGHIJK*LMNOPQ?RS#TUVWXYZ'          # EMPRESS's sprites from 61 on, and the small ones from 117 on
COURSE_SPRITES = {
    **dict(zip(COURSE_NAMES, ('co_%02d' % n for n in EXPERTS))), 40: 'cour_2p', 41: 'cour_dp', 42: 'cour_sp', 5: 'waku_another', 6: 'waku_hyper', 7: 'waku_normal',
    111: 'la_another', 113: 'la_normal', 115: 'la_hyper', 329: 'usr_name', 370: 'dif_another_usr', 371: 'dif_hyper_usr', 372: 'dif_normal_usr',
    323: 'ec_easyc', 324: 'ec_fcb', 325: 'ec_fcr', 326: 'ec_fcw', 327: 'ec_hdcle', 330: 'ec_nplay', 332: 'ec_faile', 333: 'ec_clear', 334: 'exg_w', 335: 'expg_p', 336: 'expg_y',
    **{n + i: name % i for n, name in ((167, 'dif_ano_%02d'), (187, 'dif_hy_%02d'), (197, 'dif_no_%02d')) for i in range(10)},
    **{337 + 2 * i + red: 'ec_num%d%s' % (i, 'x' * red) for i in range(10) for red in (0, 1)},
    **{61 + n: 'asc_ori%d' % COURSE_ALPHABET.index(c) for n, c in enumerate(COURSE_BIG)}}
COURSE_FROM = 120
SUM_UNITS, OWN_ROW, MARK_FROM, OWN_TEXT = 27, 22, 129, 160


def named(art, animation, names):
    """The records that show one of these pictures."""
    there = {id(s) for key, s in art.pictures.made.items() if key[0] in names}
    return [r for r in animation.records if r.kind == SPRITE and id(r.what) in there]


def replaced(animation, old, new):
    at = next(n for n, r in enumerate(animation.records) if r is old)
    animation.records[at:at + 1] = new


KEY_WORD, KEY_LETTERS = 34, (1, 2, 46, 18)              # how wide the arcade's VEFX is in the line about the difficulty, and what stands there on the PS2 in EMPRESS's line, whose letters are the same


SELECT_LINE = 290                                       # container 457's


def select_line(line, own, word=KEY_WORD, wider=0):
    """The arcade's line about the VEFX button with the PS2's SELECT; own: EMPRESS's line, white on black; word: how wide the arcade's is;
    wider: so much more room for it, as high as the rest."""
    from PIL import Image
    line = line.convert('RGBA')
    letters = own.convert('L').crop(KEY_LETTERS)
    top, bottom = line.getchannel('A').point(lambda v: 255 * (v > 200)).crop((word, 0, 2 * word, line.height)).getbbox()[1::2]
    letters = letters.crop(letters.point(lambda v: 255 if v > 60 else 0).getbbox()).resize((word + wider - 2, bottom - top), Image.LANCZOS)
    out = Image.new('RGBA', (line.width + wider, line.height))
    out.paste(line.crop((word, 0, *line.size)), (word + wider, 0))
    out.paste((0, 0, 0, 255), (0, top), letters.point(lambda v: min(255, v * 3 // 2)))     # as heavy as the rest
    return out


def course_boxes(art, light_at, pivot):
    """The three difficulties with their stages' bars and the sum of the levels, and the light where the chosen one's goes."""
    boxes, pictures = [], art.pictures
    pictures.textures['stage4_end'] = pictures.textures['stage5_end']
    for name, digit, stages, tens, light in COURSE_LEVELS:
        def filled(box):
            for r in named(art, box, (digit,)):
                replaced(box, r, [r.moved(0, 0, kind=CALLBACK, what=tens), r.moved(SUM_UNITS, 0, kind=CALLBACK, what=tens - 2)])
            stand_in(art, box, {'dif_%s_usr' % name: stages})
            box.records = [r.moved(-1, -3) if r.kind == CALLBACK and r.what == stages else r for r in box.records]     # the game begins there with the first bar's corner
            return box
        box = endless(art, 'diff_' + name, COURSE_FROM, filled, without=('waku_' + name,))
        box.records.append(M.still(light, *light_at, start=80, end=S.LONG, kind=CALLBACK, pivot=pivot))
        boxes += box.records
    return boxes


def course_cards(art, A):
    """Each player's EX SCORE, clear and the two GREATs of the course."""
    for n, first in COURSE_CARDS:
        card = art.animation('1p_card_info')
        numbers = sorted(named(art, card, ('ec_num0', 'ec_num1')), key=lambda r: (r.keys[0][-1][1], r.keys[0][-1][2]))     # EX SCORE, the first GREAT, the second
        for r, ids in zip(numbers, (range(first + 8, first + 13), range(first + 4, first + 8), range(first, first + 4))):
            replaced(card, r, [r.moved(10 * k, 0, kind=CALLBACK, what=i) for k, i in enumerate(ids)])
        shown(A[n], stand_in(art, card, {'expg_p': first + 13, 'ec_fcb': first + 14}))


def course_select(native, arts):
    A, before = native.animations, native.used()
    if len(A) != 78 or len(native.sprites) != 378:
        raise ValueError('unknown container 457')
    pill = signs(native, arts, 457)
    arts.plates([A[n] for n in COURSE_PLATES], pill)
    choosing = arts('dan_select').image('setsumei1b')
    art = arts('expert', ('decide_bg1', 'decide_bg2', 'orange_waku', 'wave_bottom', 'white_ring', 'bg_black', 'orangeball'))
    pictures = art.pictures
    small = {c: art.image('asc_ori%d' % n) for n, c in enumerate(COURSE_ALPHABET)}
    pictures.textures['b_vefx'] = select_line(pictures.textures['b_vefx'], native.image(SELECT_LINE))
    pictures.textures['setumei2'] = choosing                # it speaks of black keys that close a folder
    main = endless(art, 'expert_in', COURSE_FROM, lambda a: stand_in(art, a, {'cour_dp': 12}), without=('panel_waku',))
    boxes = course_boxes(art, (94, 301), (71, 74))
    rows = M.still(COURSE_LIST, 357, 204, end=S.LONG, kind=CALLBACK)
    shown(A[COURSE_MAIN], main, [rows, *boxes])
    mark = Animation([afp_native.looped(art.animation('panel_change'), MARK_FROM)], S.LONG)
    A[COURSE_MARK].records, A[COURSE_MARK].length = mark.records, mark.length

    unsaid = 'course_text_usr',                         # of the internet ranking, which the arcade leaves out too where there is none
    shown(A[COURSE_NAME], stand_in(art, art.animation('course_info', without=unsaid), {'co_01': 1}))
    pictures.textures['course_text_usr'] = usual = own_courses(pictures.textures['tx_usori'], pictures.textures['course_text_usr'].size)
    own = stand_in(art, art.animation('course_info'), {'course_text_usr': 10})
    for r in named(art, own, ('co_01',)):
        replaced(own, r, [r.moved(LETTERS_APART * n, 0, kind=CALLBACK, what=COURSE_LETTER + n) for n in range(8)])
    shown(A[COURSE_OWN], own)
    shown(A[COURSE_MAKER], stand_in(art, art.animation('c_course_make'), {'course_make_usr': 11}))
    for n, k in zip(COURSE_ROWS, EXPERTS):
        shown(A[n], art.animation('ir_%02d' % k))
    for n, clip in COURSE_CATEGORIES.items():
        shown(A[n], art.animation(clip))
    for n in COURSE_USERS:
        shown(A[n], art.animation('usr_p1_myori', without=('usr_myori',)), [r.moved(0, OWN_ROW) for r in A[n].records if r.kind == ANIMATION])
    for numbers, letters in (COURSE_DECIDED, None), (COURSE_OWN_DECIDED, A[COURSE_LETTERS]):
        for n in numbers:
            decided = stand_in(art, art.animation('expert_decide'), {'cour_dp': 12, 'la_another': 87})
            decided.records = [r.moved(33, 0) if r.kind == CALLBACK and r.what == 87 else r for r in decided.records]     # its right end is there
            for r in named(art, decided, ('co_01',)):
                r.kind, r.what, r.pivot = (ANIMATION, letters, (79, 23)) if letters else (CALLBACK, 109, (56, 23))
            shown(A[n], decided)
    course_cards(art, A)
    for n in COURSE_GONE:
        A[n].records = []
    trimmed(native, before)
    for n, picture in COURSE_SPRITES.items():
        native.sprites[n].image = art.image(picture)
    native.sprites[298].image = usual
    for n, c in enumerate(COURSE_BIG):
        s = native.sprites[117 + n]
        s.image = M.centred(shrunk(small[c], s.size), s.size)


def own_courses(image, size):
    """The arcade's line about a player's own course, without its end that counts four songs: here they are five."""
    from PIL import Image
    line = Image.new('RGBA', size)
    line.paste(image.convert('RGBA').crop((0, 0, OWN_TEXT, image.height)))
    return line


def shrunk(image, size):
    from PIL import Image
    k = min(size[0] / image.width, size[1] / image.height, 1)
    return image.resize((max(1, round(image.width * k)), max(1, round(image.height * k))), Image.LANCZOS)


MARKS = -1, 5                                 # op_mark's place in the two cuts of the window's bar (sirius_screens.TITLES): the arcade's 169 and 12


class Capitals:
    """A file's pictures under the names that the SIRIUS arcade has for the same ones (sirius_options.py, sirius_screens.py)."""
    def __init__(self, art, own=None):
        """own: {name: picture} that is not as in the file."""
        self.image, self.sprites = lambda name: (own or {}).get(name) or art.image(name.lower()), self

    def __getitem__(self, name):
        return Sprite(self.image(name))


def unnamed(box, high=20):
    """A box at the foot without its heading, whose place the PS2's own takes."""
    edge = 10
    box.paste(box.crop((edge, 0, edge + 1, high)).resize((box.width - 2 * edge, high)), (edge, 0))
    return box


def options(native, arts, there={}, howto='howto'):
    """START's window, container 297: this arcade has the same pictures as SIRIUS, but for their looks. there: sirius_options.pictures;
    howto: the file of HOW TO PLAY's."""
    import sirius_menus
    from PIL import ImageChops
    art = arts('opt_select')
    others = {'howto': howto, 'boss': 'mode'}           # the lane and the buttons of the settings pages
    S.settings(native, lambda name: Capitals(arts(others[name])) if name in others else Capitals(art, {n.upper(): unnamed(art.image(n)) for n in ('scg_wind2', 'scg_wind3')}), sirius_menus, there)
    for n, left in zip((74, 75), MARKS):       # the heading's light, which goes up and down there: its middle
        image = native.sprites[n].image.convert('RGB')
        mark = art.image('op_mark').convert('RGB').point(lambda v: v // 2)
        spot = left, 3, left + mark.width, 3 + mark.height
        image.paste(ImageChops.add(image.crop(spot), mark), spot)
        native.sprites[n].image = image.convert('RGBA')


# Results of CLASS MODE: container 30, and the picture behind each class
CLASS_SIGN = 120
CLASS_RESULTS = ((0, '1p_failed'), (1, '1p_clear'), (2, '2p_failed'), (3, '2p_clear'))
CLASS_RESULT_DP, CLASS_RESULT_SP = 4, 5
CLASS_RESULT_LETTERS = {9: 'dan', 10: '1', 11: '10', 14: '2', 16: '3', 18: '4', 20: '5', 22: '6', 24: '7', 26: '8', 28: '9', 31: 'syo', 33: 'den', 35: 'kai', 37: 'kyu'}
CLASS_RESULT_SPRITES = {**{n: 'dn_' + c for n, c in CLASS_RESULT_LETTERS.items()},
                        **{n + i: name + '%02d' % i for n, name in ((50, 't_'), (62, 'cr_'), (72, 'gg_'), (82, 'maxc_')) for i in range(10)}}
NUMBERS_NOW = 13                                        # a callback: the game writes them, at the launcher's RESORT_SCREENS
CLASS_NUMBERS = 't_01', 'maxc_00', 'cr_01', 'gg_01'


def class_result(native, arts, rank={'dn_7': 0, 'dn_kyu': 1}, sign=CLASS_SIGN):
    """rank: what the clip has where the rank's two letters go; sign: from which frame on PASSED and FAILED go round."""
    A, before = native.animations, native.used()
    if len(A) != 6 or len(native.sprites) != 98:
        raise ValueError('unknown container 30')
    art = arts('d_result')

    for n, clip, picture in (CLASS_RESULT_DP, 'dan_result_dp', 14), (CLASS_RESULT_SP, 'dan_result_sp', 25):
        if n == CLASS_RESULT_SP:
            art.pictures.textures['ps_dp'] = art.pictures.textures['ps_sp']     # the clip has the other one in its place
        shown(A[n], stand_in(art, art.animation(clip, without=CLASS_NUMBERS), {**rank, 'class_bg_dummy': picture}),
              [M.still(NUMBERS_NOW, 0, 0, start=min(r.start for r in named(art, art.animation(clip, only=CLASS_NUMBERS), CLASS_NUMBERS)), end=A[n].length + 1000, kind=CALLBACK)])
        art.pictures.made.clear()
        A[n].length -= 1                                    # the game shows the frame of that number too
    for n, clip in CLASS_RESULTS:
        shown(A[n], endless(art, clip, sign))
    trimmed(native, before)
    for n, picture in CLASS_RESULT_SPRITES.items():
        native.sprites[n].image = art.image(picture)


# DJ LEVEL after a course or a game: container 29
TOTAL = (0, '1p_aa'), (1, '1p_aaa'), (3, '2p_aa'), (4, '2p_aaa'), (2, '1p_abcdef'), (5, '2p_abcdef')
TOTAL_FRAME, TOTAL_MODE, TOTAL_FROM = 6, 2, 60         # the clip goes round from there
TOTAL_SPRITES = {**{10 + i: 'rank_' + c for i, c in enumerate('abcdef')}, 19: 'm_class', 21: 'm_beginner', 23: 'm_standard', 25: 'm_hazard', 27: 'm_expert', 29: 'm_free',
                 **{37 + i: 'lvfont%d' % i for i in range(10)}, **{47 + i: 'per%d' % i for i in range(10)}, 59: 'per'}


def total(native, arts):
    A, before = native.animations, native.used()
    if len(A) != 13 or len(native.sprites) != 73:
        raise ValueError('unknown container 29')
    art = arts('djlevel', ('djlevel_w1_bg', 'djlevel_w2_bg'))
    for n, clip in TOTAL:
        level = art.animation(clip)
        shown(A[n], stand_in(art, level, {'rank_a': 0 if clip[0] == '1' else 1}) if clip.endswith('f') else level)
    shown(A[TOTAL_FRAME], endless(art, 'bg_frame', TOTAL_FROM, lambda a: stand_in(art, a, {'m_beginner': TOTAL_MODE})))
    trimmed(native, before)
    for n, picture in TOTAL_SPRITES.items():
        native.sprites[n].image = art.image(picture)


def class_file(rank):
    """The arcade's file for a name of sirius_pictures.CLASS."""
    number = 'SYODAN' in rank and '1' or rank[2:-3]
    return 'class_fail' if rank.endswith('FAILE') else 'class_%s%02d' % ('kyu' if rank.endswith('KYU') else 'dan', int(number))


# {container: (file, picture)}, whole pictures: the classes' and those of a good DJ LEVEL, where the arcade draws lots
LEVELS_SEEN = {'result_aaa': (5, 7, 16, 26, 27, 28), 'result_aa': (8, 17, 24, 25)}
WHOLE = {**{n: (class_file(rank), rank[:2].lower() + '_result_bg') for n, rank in sirius_pictures.CLASS.items()},
         **{n: ('result_a', 'bg%02d' % (k % 4)) for k, n in enumerate(sirius_pictures.CHARACTERS)},
         **{n: (name, 'bg%02d' % (k % (3 if name == 'result_aaa' else 4))) for name, numbers in LEVELS_SEEN.items() for k, n in enumerate(numbers)},
         **{10 + k: ('result_gaugelevel%d' % (k + 1), 'bg00') for k in range(6)}}           # a stage of EXPERT or CLASS, by what is left of the gauge


def whole(name):
    def picture(native, arts):
        if any(s.size != sirius_pictures.SIZE for s in native.sprites):
            raise ValueError('unknown picture')
        for sprite in native.sprites:
            sprite.image = arts(name[0]).image(name[1])
    return picture


GRID, LARGE, EMPTY, STRIP = 8, 30000, .2, 230             # px; px of a picture worth it; the share that has to be empty; px


def boxes(image, depth=2):
    """What is left of a picture around its largest empty rectangle: the parts that hold something, none of them empty itself."""
    import numpy as np
    x0, y0, x1, y1 = image.getchannel('A').getbbox() or (0, 0, 1, 1)
    alpha = np.asarray(image.getchannel('A'))[y0:y1, x0:x1] > 0
    w, h = x1 - x0, y1 - y0
    rows, columns = -(-h // GRID), -(-w // GRID)
    full = np.zeros((rows, columns), bool)
    ys, xs = np.nonzero(alpha)
    full[ys // GRID, xs // GRID] = True
    high, best = np.zeros(columns, int), (0, None)
    for y in range(rows):
        high = np.where(full[y], 0, high + 1)
        for x in np.nonzero(high)[0]:
            low = high[x]
            for right in range(x, columns):
                if not high[right]:
                    break
                low = min(low, high[right])
                area = low * (right - x + 1)
                if area > best[0]:
                    best = area, (x, y - low + 1, right + 1, y + 1)
    if w * h < LARGE or not depth or best[0] * GRID * GRID < EMPTY * w * h:
        n = -(-h // STRIP) if h > 2 * w else 1              # a tall strip in pieces beside each other
        return [(x0, y0 + h * k // n, x1, y0 + h * (k + 1) // n) for k in range(n)]
    left, top, right, bottom = (min(v * GRID, m) for v, m in zip(best[1], (w, h, w, h)))
    out = []
    for box in (0, 0, left, h), (right, 0, w, h), (left, 0, right, top), (left, bottom, right, h):
        if box[0] < box[2] and box[1] < box[3]:
            part = image.crop((x0 + box[0], y0 + box[1], x0 + box[2], y0 + box[3]))
            if part.getchannel('A').getbbox():
                out += [(x0 + box[0] + a, y0 + box[1] + b, x0 + box[0] + c, y0 + box[1] + d) for a, b, c, d in boxes(part, depth - 1)]
    return out


REACH = (-1700, 2340), (-1780, 2260)                    # the console counts to 4096 pixels each way: what lies beyond comes back elsewhere


def key_at(keys, t):
    """The values of an animation's keys at a frame."""
    before = [k for k in keys if k[0] <= t][-1:] or keys[:1]
    after = [k for k in keys if k[0] > t][:1] or before
    (t0, *a), (t1, *b) = before[0], after[0]
    return [round(v + (w - v) * (t - t0) / (t1 - t0)) if t1 > t0 and t > t0 else v for v, w in zip(a, b)]


def within_reach(record):
    """A picture that comes in from many times its size: no larger than the console can draw it, frame by frame while it would be."""
    size = record.kind == SPRITE and (record.what.image.size if record.what.image else record.what.size)
    if not size or not record.keys[1] or all(abs(k[i]) * size[i - 1] < 100 * REACH[0][1] for k in record.keys[1] for i in (1, 2)):
        return record
    held = {}
    for t in range(record.start, record.end + 1):
        place, zoom = key_at(record.keys[0], t), key_at(record.keys[1], t)
        most = []
        for v, at, pivot, side, (low, high) in zip(zoom, place, record.pivot, size, REACH):
            before, after = (pivot, side - pivot) if v >= 0 else (side - pivot, pivot)
            room = min((far / part for far, part in ((at - low, before), (high - at, after)) if part > 0), default=1e9)
            most.append(max(0, int(min(abs(v), 100 * room))) * (1 if v >= 0 else -1))
        if most != zoom[:2]:
            held[t] = most + zoom[2:]
    if not held:
        return record
    edges = {t: key_at(record.keys[1], t) for t in (min(held) - 1, max(held) + 1) if record.start <= t <= record.end}
    keys = {**{k[0]: list(k[1:]) for k in record.keys[1]}, **edges, **held}
    return Record(**{**record.__dict__, 'keys': [record.keys[0], [(t, *keys[t]) for t in sorted(keys)], *record.keys[2:]]})


def lighter(native):
    """Large pictures in parts, without what is empty in them: less for the game to send to the screen's memory in a frame. Nothing is
    drawn larger than the console can."""
    numbered, done, seen, left = {id(s) for s in native.sprites}, {}, set(), list(native.animations)
    while left:
        animation = left.pop()
        if id(animation) in seen:
            continue
        seen.add(id(animation))
        records = []
        for r in animation.records:
            if r.kind == ANIMATION:
                left.append(r.what)
            if r.kind != SPRITE or not r.what.image or id(r.what) in numbered or r.what.image.width * r.what.image.height < LARGE:
                records.append(r)
                continue
            if id(r.what) not in done:
                found = boxes(r.what.image)
                image = r.what.image
                share = 'parts %d' % len(done) if r.what.alone is True else r.what.alone
                done[id(r.what)] = [(r.what, (0, 0))] if found == [(0, 0, *image.size)] else [(Sprite(image.crop(b), alone=share), b[:2]) for b in found]
            records += [Record(**{**r.__dict__, 'what': part, 'pivot': (r.pivot[0] - x, r.pivot[1] - y)}) for part, (x, y) in done[id(r.what)]]
        animation.records = [within_reach(r) for r in records]


BUILD = {3: title, 459: mode, 455: class_select, 457: course_select, 30: class_result, 29: total, 297: options, 2: stage_result, 308: game_over,
         **{n: whole(name) for n, name in sorted(WHOLE.items(), key=lambda w: w[1])}}
# the containers of what OMNIMIX has not: EXPERT and CLASS MODE with their editor, results and pictures, TUTORIAL, the staff roll
ONLY_PS2 = {1, 30, 296, 437, 455, 457, *range(10, 16), *sirius_pictures.CLASS}
FILES = 'gameparts', 'mlist', 'mselect', 'status_window', 'title', 'mode', 'result', 'gameover', 'dan_select', 'expert', 'common', 'd_result', 'djlevel', 'opt_select', 'ending', 'howto', 'tutorial', 'logo', *sorted({name for name, _ in WHOLE.values()})           # of the arcade's sys


class Arts:
    """The arcade's files by their names, one at a time: they are large. read: a file's bytes; movies: its folder of them."""
    key, coins, named = 'resort_anthem', COINS, '8 RESORT ANTHEM'       # named: its game in EMPRESS's messages, from their 1 on
    offers = True                                       # CUSTOMIZE has the arcade's own choices: in its PS2 game
    marks = (255, 190, 40), (60, 24, 8)                 # a warning's: the colour of its sign, of what is round its words

    hue = ORANGE                                        # of EMPRESS's pinks

    def __init__(self, read, movies=None):
        self.read, self.movies, self.held = read, movies, (None, None)

    def home(self):
        """What the screens of the home version share."""
        import resort_home
        return resort_home.Home(self)

    def warned(self):
        """What is behind a warning."""
        import resort_messages
        return resort_messages.sky(self)

    def offered(self, native):
        """CUSTOMIZE's choices."""
        import resort_customize
        resort_customize.offered(native, self, self.titles)

    def plates(self, animations, *front):
        """The players' plates at the foot of a screen, front before them."""
        bars(self('common'), animations, *front)

    @staticmethod
    def colours(colours):
        """EMPRESS's in the arcade's."""
        import resort_home
        return resort_home.own_colours(colours)

    @classmethod
    def of(cls, source):
        """source: the arcade's data/graphic."""
        return cls(lambda name: (source / (name + '.bin')).read_bytes(), source.parent / 'movie')

    def __call__(self, name, halved=(), smooth=(), full=()):
        wanted = name, tuple(halved), tuple(smooth), tuple(full)
        if self.held[0] != wanted:
            self.held = None, None
            self.held = wanted, Art(self.read(name), halved, smooth, full)
        return self.held[1]

    def still(self, name, second, size):
        """A movie's picture at a second; without the movie, or ffmpeg, None."""
        from PIL import Image
        movie = self.movies and self.movies / (name + '.4')
        if not movie or not movie.is_file() or not shutil.which('ffmpeg'):
            return None
        raw = subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-ss', str(second), '-i', str(movie), '-frames:v', '1', '-vf', 'scale=%d:%d:flags=lanczos' % size,
                              '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout
        return Image.frombytes('RGB', size, raw).convert('RGBA') if len(raw) == size[0] * size[1] * 3 else None

    @cached_property
    def titles(self):
        import resort_letters
        return resort_letters.Titles(self)


def in_omnimix(builders, *parts):
    """A PS2 game's builders for OMNIMIX: without what that has not, and with the OMNIMIX of these parts."""
    own = {n: change for part in parts for n, change in part.OMNIMIX.items()}
    return {n: change for n, change in {**builders, **own}.items() if n not in ONLY_PS2}


def builders(home=True):
    """{container: what changes it}; home: of the PS2 game, else of OMNIMIX"""
    import resort_ending
    import resort_home
    import resort_play
    import resort_select
    import resort_tutorial
    made = {**resort_select.BUILD, **resort_tutorial.BUILD, **resort_home.BUILD, **BUILD, **resort_play.BUILD, **resort_ending.BUILD}
    return made if home else in_omnimix(made, resort_select, resort_play)


def accurate_result(originals, arts, change):
    native = N.Native(originals[2])
    change(native, arts, plates=None)
    lighter(native)
    return {M.ACCURATE_RESULT: native.packed()}


def more(originals, arts, page, home=True):
    """(what it is, what makes its files) beside the screens of `builders`."""
    import resort_gallery
    import resort_messages
    import resort_names
    only_ps2 = ('results of ACCURACY MODE', lambda: accurate_result(originals, arts, result)), ('gallery', lambda: resort_gallery.made(originals, arts))
    return (*only_ps2 * home, ('messages', lambda: resort_messages.made(originals, arts, page)), ('names', lambda: resort_names.made(arts, originals)))


SELECT = 303                                            # OMNIMIX's is a file of its own: the launcher offers the PS2 game where that one's is


def made(originals, arts, progress, page=None, label='resort anthem', builders=builders, more=more, home=True):
    """{file: bytes}, a screen each; one whose art is missing or unknown stays EMPRESS's. arts: the arcade's; page: the
    disc's about a bright room (sirius_warning.py); home: for the PS2 game, else for OMNIMIX."""
    out, arts.offers = {}, home
    failed = lambda what, e: progress("%s menus: EMPRESS's %s (%s)" % (label, what, str(e) or type(e).__name__))
    for number, change in builders(home).items():
        try:
            native = N.Native(originals[number])
            native.own = lambda n: N.Native(originals[n])
            sirius_home.meant(native, number)
            how = change(native, arts) or {}            # what it may return: for native_anim.sheets_for
            lighter(native)
            out['%d.if' % number if number == SELECT and not home else M.PS2 % number] = native.packed(**how)
        except M.FAILURES as e:
            failed(S.NAMES.get(number, number), e)
            if number == SELECT:                        # without it there is no look
                raise
    for what, make in more(originals, arts, page, home):
        try:
            out.update((name if isinstance(name, str) else M.PS2 % name, data) for name, data in make().items())
        except M.FAILURES as e:
            failed(what, e)
    return out
