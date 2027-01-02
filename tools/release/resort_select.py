"""EMPRESS's song select and the screen after the choice as the Resort Anthem arcade's (resort_screens.py builds them): the wheel's bars
(container 0), the screen (303), what the game puts into both (302). The runtime places the rows and draws the difficulty panel
(offdisc/select_badges.c, resort_put and resort_panel)."""
from functools import partial

import sirius_menus as M
import resort_home
import resort_screens as R
from native_anim import ANIMATION, CALLBACK, SPRITE, Native, Record, Sprite

LEVELS = range(1, 13)

# Container 0
LEVEL_DIGITS = {'b': 113, 'y': 140, 'a': 101}            # NORMAL, HYPER, ANOTHER: 1, then 10, 11, 12, 2 to 9
LEVEL_ORDER = 1, 10, 11, 12, *range(2, 10)
BEGINNER_SIGNS, QUESTION = 125, 100
BARS = {22: '5key_ascr_clear', 24: 'b_all', 25: 'b_alphabet', 26: 'b_difficulty', 27: 'b_djlevel', 28: 'b_version', 30: 'clear', 32: 'eclear',
        39: 'fcombo1', 40: 'fcombo2', 41: 'fcombo3', 42: 'hclear', 46: 'nplay'}
OWN_BARS = {23: 'noscore', 29: '5key_ascr_clear', 31: 'b_alphabet', 33: 'mybest', 34: 'mybest', 35: 'b_djlevel', 36: 'local_win', 37: 'b_version',
            38: 'b_version', 43: 'eclear', 44: 'dead', 47: 'mybest', 48: 'nplay', 49: 'wvote', 50: 'wvote', 51: 'wvote', 52: 'wvote', 53: 'wvote', 54: 'hclear'}
NAMES = {66: 'q_t', 69: 'djlv_aaa', 70: 'djlv_aa', 71: 'all_v', **{73 + k: 'djlv_' + c for k, c in enumerate('abcdef')}, 80: '16th', 81: 'u_z', 82: 'other',
         83: 'dif12', 84: 'dif10', 85: 'a_d', 86: 'dif11', 87: 'e_h', 88: 'i_l', 89: 'm_p', **{88 + k: 'dif%d' % k for k in range(2, 10)}, 99: 'dif1'}
CARD = {173: 'ex_score', 210: 'sco_data_bar', 153: 'ec_5k_ascr_clear', 154: 'ec_easyc', 155: 'ec_fcb', 156: 'ec_fcr', 157: 'ec_fcw', 158: 'ec_hdcle', 169: 'ec_nplay',
        174: 'ec_clear', 178: 'ec_faile', **{191 + k: 'ec_num%d' % k for k in range(10)}}     # the score card's
EX_HARD, EX_E, EX_X, EX_WORD = 45, (104, 118), (45, 59), (13, 147)     # EMPRESS's NO USE, which shows nowhere (launcher/main.c); its letters' columns in so_hclear and so_u_z
LAMP_AT = 2, 2                                          # the game shows a lamp 4 px beside its row, the arcade 6: what is cut off is black
CAP, OWN_CAP, PLAIN, LETTERING_Y = 11, 13, 262, 3       # columns: a bar's left end, EMPRESS's, one without lettering; how much lower the lettering is in the higher bar

# Container 303
MAINS, BEGINNER = (6, 7, 14, 15, 17), 15
WHEEL = range(18, 25)                                   # callbacks
BPM, BPMS, FOLDER, NUMBER, SONG, STAGE_NAME, HINTS, ARROWS, PLATES = 2, 3, 4, 16, 24, 25, (5, 9, 10), 49, (18, 19, 20, 21)
PLAY_DATA = 181, 237                                    # that bar's own small words, which do not belong there
EVENT_TITLE, EVENT_BAR = 103, 54                         # the folder of the event's song: its name, its row (launcher/main.c)
GROUND, UNSEEN = 0, (38, 39, 40)                          # her third, 38 to 40: the program shows them nowhere
CHOSEN, TWO = {30: 'music_decide', 31: 'music_decide_1p2p'}, (31,)
DECIDE_TEXTS = (65, 145, 46, 15), (65, 166, 54, 15), (65, 211, 62, 15)     # genre, title, artist: x, y, when they come and in how many frames
HINT_LINE = 112                                         # between the lines for START and for SELECT
FROM, PANEL_FROM, HINT_FROM = 120, 60, 120              # frames from which the clips go round
SELECT_LINE, VEFX, WIDER = 152, 29, 8                   # EMPRESS's about it; the columns of the arcade's word in its own, and how many more SELECT has
SIGNS = 161, 160                                        # the PS2's buttons for OK and EXIT
PANEL_AT, PANEL_COMES = (117, 307), (36, 50)            # the first box's middle; how it opens
TITLES = {101: 'all', 105: '16th', **dict(zip((119, 112, 113, 111, 114, 115, 118, 116, 117, 107, 109, 108), ('dif%d' % k for k in LEVELS))),
          121: 'a_d', 122: 'e_h', 123: 'i_l', 120: 'm_p', 73: 'q_t', 106: 'u_z', 110: 'other', **{65 + k: 'lv_' + c for k, c in enumerate(('aaa', 'aa', *'abcdef'))},
          88: 'nopl', 104: 'fcombo_clear', 99: 'hard_clear', 100: 'clear', 98: 'easy_clear', 75: '5key_ascr_clear', 80: 'rival_win', 79: 'rival_lose',
          78: 'rival', 145: 'version', 148: 'difficulty', 144: 'alphabet', 146: 'playdata'}
NUMBER_DIGITS = 174
WINDOW = 37, 126, 195                                   # the window that waits under the foot of the screen
PITCH, BPM_PITCH = 17, 14                                # from digit to digit: MUSIC NUMBER, BPM (1008234f, 100815c8)
# STORY: whose stage it is, and how much of its list was cleared
STORY_PERSON, STORY_LINES, STORY_FROM, STORY_SHEET = 'c%d_%d_chara', ('txt_clear_made', 'txt_allclear_made', 'tassei_slash', 'tassei_kyoku'), 60, 'person'
EVENT_FILE, STORY_FILE = '303event5.if', '303party%d.if'
STORY_DIGITS, STORY_STAGES = M.LEVEL_BLACK, (3, 6)       # chapters, stages in each
BOXES = 'normal', 'hyper', 'another', 'veasy', 'easy', 'hard'
# OMNIMIX's four difficulties (resort_menus.py, panel), where its panel is in every look: BPM and MUSIC NUMBER stand over it. What the launcher
# paints for LEGGENDARIA (launcher/badges.h) is as large as what it is made from
FOUR, BARS_OF_THREE, NUMBER_OVER = ('normal', 'hyper', 'another', 'leggendaria'), ('dif_bg', 'dif_bg_begin', 'diff_tex'), 225
LEGGENDARIA = {6: 1, 11: 8, 17: 14, **{128 + k: 101 + k for k in range(12)}}

# Container 302, after its own pictures (select_badges.c, STAGE_ART)
STAGES = 'ex', 'final', '2nd', '3rd', '4th', '1st'      # as the game has them from 3 on
STAGE_SPRITES = {3: 'extra', 4: 'final', 5: '2nd', 6: '3rd', 7: '4th', 8: '1st'}
DECIDED = 'normal', 'hyper', 'another', 'beginner'      # then the black ANOTHER's
PLAYERS = 'decide_player01', 'decide_player02'
BEATS = 'sel_beat1', 'sel_beat2', 'sel_beat3', 'sel_beatfree'
BPM_DIGITS = 111
CARD_BAR = 2, 48                                         # the scale of the score's bar in the card
# callbacks: the game's for the stage, the runtime's: the mark at the left, the folder's kind and name and the song's genre, title and
# artist; after the choice the stage, the difficulty and who plays
STAGE, BEAT, LEFT, DECIDE_STAGE, DECIDE_LEVEL, DECIDE_PLAYER = 45, 97, 100, 100, 101, 102


def bar(own, image):
    """An arcade's bar with EMPRESS's lettering, for a folder that the arcade has not."""
    import numpy as np
    from PIL import Image
    out = image.convert('RGBA').copy()
    out.paste(out.crop((PLAIN, 0, PLAIN + 1, out.height)).resize((out.width - CAP - 4, out.height)), (CAP, 0))
    pixels = np.asarray(own.convert('RGBA')).astype(int)
    lettering = np.abs(pixels - np.median(pixels[:, PLAIN - 16:PLAIN + 16], axis=1, keepdims=True)).max(2) > 8
    lettering[:, :OWN_CAP] = False
    out.paste(own, (0, LETTERING_Y), Image.fromarray(lettering))
    return out


def ex_hard(art):
    """HARD CLEAR's bar for ReMOD's EX-HARD CLEAR, which the arcade has not: in the letters of its folders."""
    from PIL import Image, ImageDraw
    out, word = art.image('so_hclear').convert('RGBA'), art.image('so_hclear').convert('RGBA').crop((EX_WORD[0], 0, EX_WORD[1], 33))
    letter, other = (art.image(name).convert('RGBA').crop((columns[0], 0, columns[1], high)) for name, columns, high in (('so_hclear', EX_E, 33), ('so_u_z', EX_X, 14)))
    edge = out.getpixel((EX_WORD[0], 12))
    light = other.convert('L').point(lambda v: 255 if v > 150 else 0)
    out.paste(out.crop((PLAIN, 0, PLAIN + 1, out.height)).resize((EX_WORD[1] - CAP, out.height)), (CAP, 0))
    left = EX_WORD[0]
    out.paste(letter, (left, 0))
    out.paste(edge, (left + 13, 9), other.getchannel('A'))
    out.paste((255, 255, 255, 255), (left + 13, 9), light)
    draw = ImageDraw.Draw(out)
    draw.rectangle((left + 27, 13, left + 33, 18), edge)
    draw.rectangle((left + 28, 15, left + 32, 16), (255, 255, 255, 255))
    out.paste(word, (left + 33, 0))
    return out


def wheel(native, arts, marker=lambda arts: arts('mselect').image('mini_light').resize((17, 22)), four=False):
    from PIL import Image
    import resort_menus as look
    S = native.sprites
    if len(S) < 100:
        raise ValueError('unknown container 0')
    S[64].image = marker(arts)
    card = {name: arts('status_window').image(name) for name in CARD.values()}
    art = arts('mlist')
    for n, name in OWN_BARS.items():
        S[n].image = bar(native.image(n), art.image('so_' + name))
    for n, name in {**BARS, **NAMES}.items():
        S[n].image = art.image('so_' + name)
    S[EX_HARD].image = ex_hard(art)
    for n, name in CARD.items():
        S[n].image = card[name]
    S[0].image, S[21].image = art.image('ca_waku'), art.image('listb')
    S[55].image = Image.new('RGBA', S[21].size, (56, 40, 0, 255))
    for colour, first in LEVEL_DIGITS.items():
        for k, level in enumerate(LEVEL_ORDER):
            S[first + k].image = art.image('list_%s%d' % (colour, level))
    S[QUESTION].image = art.image('hatena')
    for k in range(3):
        S[BEGINNER_SIGNS + k].image = art.image('list_beg%d' % (k + 1))
    for n, name in look.LAMPS.items():
        lamp = Image.new('RGBA', (20, 36), (0, 0, 0, 255))
        lamp.alpha_composite(art.image('clearlump_' + name))
        S[n].image = lamp.crop((*LAMP_AT, 20, 36))
    for n, like in LEGGENDARIA.items() if four else ():
        S[n].image = S[like].image
    together(native, [S[n] for n in (*BARS, *OWN_BARS, EX_HARD, *NAMES)], 'folders')
    orange(native)


def orange(native):
    """What stays of EMPRESS's pictures: her pinks in the arcade's orange."""
    for n in range(len(native.file.sizes)):
        native.palettes[n] = R.orange


def together(native, sprites, name):
    """What shows at the same time shares its sheets: the game sends the whole of them."""
    for s in sprites:
        if not s.alone:
            s.image, s.alone = s.image or native.image(s), name


def texts(native, art, number=250):
    """The song's and the folder's texts, where the arcade has them; number: MUSIC NUMBER's row."""
    A = native.animations
    calls = lambda clip, records: R.shown(A[clip], R.Animation(length=60), records)
    come = lambda number, x, y, t: M.still(number, x, y, start=t, end=61, kind=CALLBACK, blend=M.NORMAL, alpha=((t, 100 << 8), (t + 8, 100)))
    three = lambda first, x: [come(first + k, x + BPM_PITCH * k, 225, 8 + 2 * k) for k in range(3)]
    label = R.named(art, art.animation('bpm'), ('bpm',))
    dash = R.named(art, art.animation('bpm'), ('bpm_kara',))
    calls(BPM, [*three(M.LOOK_OWN + 2, 128), *label])
    calls(BPMS, [*three(M.LOOK_OWN + 2, 128), *three(M.LOOK_OWN + 5, 187), *dash, *label])
    calls(NUMBER, [come(M.LOOK_OWN + 26 + k, 289 + PITCH * k, number, 14) for k in range(3)])
    calls(FOLDER, [come(LEFT, 65, 139, 0), come(LEFT + 1, 67, 164, 4)])
    own = [r for r in A[SONG].records if r.kind == CALLBACK and r.what == 41]
    calls(SONG, [*own, come(LEFT + 2, 87, 140, 0), come(LEFT + 3, 87, 160, 4), come(LEFT + 4, 87, 204, 10), *art.animation('sound_info').records])


def shown_in(native):
    """The animations that others show."""
    return {id(r.what) for a in native.animations for r in a.records if r.kind == ANIMATION}


def story_texts(native, art):
    """A STORY song's, further to the right: the person whose stage it is stands at the left."""
    A = native.animations
    come = lambda number, x, y: M.still(number, x, y, end=61, kind=CALLBACK)
    three = lambda first, x: [come(M.LOOK_OWN + first + k, x + BPM_PITCH * k, 233) for k in range(3)]
    label, dash = (R.named(art, art.animation('bpm_story'), (name,)) for name in ('bpm', 'bpm_kara'))
    for n, records in (BPM, [*three(2, 241), *label]), (BPMS, [*three(2, 241), *three(5, 300), *dash, *label]), \
                      (SONG, [come(LEFT + 2, 160, 152), come(LEFT + 3, 87, 170), come(LEFT + 4, 141, 214)]):
        A[n].records, A[n].length = records, 60


def told(art):
    """What stands beside the wheel in STORY: the person, how much of the stage's list was cleared (select_badges.c, look_fans)."""
    records = [Record(**{**r.__dict__, 'start': STORY_FROM, 'end': R.S.LONG, 'keys': [[(STORY_FROM, *r.keys[0][0][1:])], [], [], []]})
               for r in R.named(art, art.animation('sound_info_story'), (*STORY_LINES, STORY_PERSON % (1, 1)))]
    return [M.still(M.PANEL_DRAW, 0, 0, STORY_FROM, R.S.LONG, kind=CALLBACK), *records]


def decided(art, stage, texts, alone=()):
    """{animation: the arcade's clip after the choice}; stage: its picture of one; alone: the one of who plays alone; x, y of genre, title and artist, when they come and in how many frames."""
    clips = {n: art.animation(clip) for n, clip in CHOSEN.items()}
    plain = {id(s) for key, s in art.pictures.made.items() if key[0] is None}
    for n, a in clips.items():
        R.stand_in(art, a, {**({} if n in TWO else dict.fromkeys(alone, DECIDE_PLAYER)), 'decide_another': DECIDE_LEVEL, stage: DECIDE_STAGE})
        first = next(i for i, r in enumerate(a.records) if id(r.what) not in plain)      # behind the black at its end
        a.records[first:first] = [M.still(M.LOOK_TEXT + k, x, y, start=t, end=a.length + 1, kind=CALLBACK, blend=M.NORMAL, alpha=((t, 100 << 8), (t + come, 100)))
                                  for k, (x, y, t, come) in enumerate(texts)]
    return clips


def chosen(native, clips):
    """The game's animations after the choice, and those that leave meanwhile."""
    A = native.animations
    for n, a in clips.items():
        for r in a.records:
            if r.kind == SPRITE and not r.what.alone:
                r.what.alone = 'after the choice'
        R.shown(A[n], a)
        A[n - 18].records, A[n - 18].length = A[n - 18].records[-1:], a.length
        A[n - 18].records[0].end = a.length + 1
        A[n - 18].records[0].keys = [[(0, 0, 0, 0)], [], [], []]
        A[n - 18].records[0].pivot = 0, 0


def emptied(native, before, nested):
    """Without what EMPRESS has there and the arcades have not; before, nested: her sprites in use and her animations in others."""
    from PIL import Image
    A = native.animations
    A[STAGE_NAME].records = A[ARROWS].records = []
    A[GROUND].records[0].what.image = Image.new('RGBA', (1, 1))     # under it all: black
    for n in (*M.PLACE, *UNSEEN):
        A[n].records = []
    M.only_used(native)
    while any(id(a) not in shown_in(native) and a.records for a in nested):
        for a in nested:
            a.records = a.records if id(a) in shown_in(native) else []
    R.trimmed(native, before)


def titled(native, art, style):
    """The folders' names, the event's by its style, and MUSIC NUMBER's digits."""
    S = native.sprites
    for k, (n, name) in enumerate(sorted(TITLES.items())):          # one or two of them show at a time
        S[n].image, S[n].alone = art.image('ss_' + name), 'titles %d' % (k // 8)
    S[EVENT_TITLE].image, row = art.image('ss_' + style), art.image('so_b_rival')
    left, right = PLAY_DATA
    row.paste(row.crop((left, 0, left + 1, row.height)).resize((right - left, row.height)), (left, 0))
    row.alpha_composite(art.image('so_' + style), (16, 9))
    S[EVENT_BAR].image = row
    for n, name in M.FAILED.items():
        S[n] = Sprite(art.image(name.lower()))
    for k in range(10):
        S[NUMBER_DIGITS + k].image = art.image('mn_%d' % k)


def four_bar(art, draw, names, start, **more):
    """OMNIMIX's panel with these difficulties, and before it what the runtime draws into it, as it is there from `start` on. draw: the arcade's
    (bar, its left top corner)."""
    image, (x, y) = draw(art, names)
    middle = M.PANEL[1] + 31
    return [M.still(M.PANEL_DRAW, M.FIRST + M.BOX // 2, middle, start, R.S.LONG, kind=CALLBACK, **more), M.still(Sprite(image), x, middle, start, R.S.LONG, pivot=(0, middle - y), **more)]


def four_lit(native, look, art):
    """Its lit boxes, in the places of EMPRESS's gems."""
    for n, name in {**look.PLATES, M.LEGGENDARIA: 'leggendaria'}.items():
        native.sprites[n].image = look.lit(art, name)


def screen(native, arts, kind='', four=False):
    """Container 303; kind: 'ex' on the EXTRA STAGE that the event gives, 'story' in STORY; four: OMNIMIX's, with four difficulties."""
    import resort_menus as look
    A, S = native.animations, native.sprites
    if len(S) != M.FIRST_NEW:
        raise ValueError('unknown container 303')
    before, inside = native.used(), shown_in(native)
    nested = [a for a in A if id(a) in inside]
    pill = arts.home().pill(native, *SIGNS, resort_home.BETWEEN)
    arts.plates([A[n] for n in PLATES], pill)
    track = Sprite(arts('common').image('_mselect_line'))
    art = arts('mselect', ('orange_waku', 'wave_bottom', 'red_waku', 'wave_bottom_ex', 'yaij_bokashi', 'decide_yaji_line'))
    pictures = art.pictures.textures
    pictures['b_vefx'] = R.select_line(pictures['b_vefx'], native.image(SELECT_LINE), VEFX, WIDER)

    def under_all(animation, beginner=False):
        animation = R.stand_in(art, animation, {'stage_extra': STAGE, 'sel_beat1': BEAT})
        lower = [r for r in R.named(art, animation, ('button',)) if r.keys[0][-1][2] > HINT_LINE] * beginner         # there is nothing to choose with SELECT
        animation.records = [r for r in animation.records if not any(r is l for l in lower)]
        return animation
    clip = 'music_in_under' + ('_' + kind if kind else '')
    ground, beginner = (R.endless(art, clip, FROM, lambda a, k=k: under_all(a, k)) for k in (False, True))
    def beside_word(a):
        for r in R.named(art, a, ('b_vefx_flash',)):
            r.keys[0] = [(t, x + WIDER, *more) for t, x, *more in r.keys[0]]
        return a
    line = R.endless(art, 'vefx_default', HINT_FROM, beside_word)
    after = decided(art, 'stage_decidefinal', DECIDE_TEXTS, PLAYERS[:1])
    art = arts('mlist')
    placed = [*('diff_' + n for n in BOXES), 'dif_black_12_w', 'dif_yasu_green', 'dif_fu_green', 'dif_nan_green', *BARS_OF_THREE * four]
    panels = {clip: R.endless(art, clip, PANEL_FROM, without=placed) for clip in ('diff_in', 'diff_begin_in')}
    a, b = PANEL_COMES
    opening = {'zoom': ((a, 100, 7), (b, 100, 100))}
    changing = [M.still(M.PANEL_DRAW, *PANEL_AT, a, R.S.LONG, kind=CALLBACK, **opening)]
    begins, chooses = (four_bar(art, look.panel_at, names, a, **opening) for names in (look.BEGINS, FOUR)) if four else (changing, changing)
    beside = told(art) if kind == 'story' else []
    for n in MAINS:
        rows = [r for r in A[n].records if r.kind == CALLBACK and r.what in WHEEL]
        panel = [] if n not in (6, 14, 15) else beside if kind == 'story' else [*begins, *panels['diff_begin_in'].records] if n == BEGINNER else [*chooses, *panels['diff_in'].records]
        for r in rows:
            r.end = R.S.LONG
        R.shown(A[n], beginner if n == BEGINNER else ground, [M.still(track, *look.TRACK, 20, R.S.LONG, alpha=((20, 100 << 8), (34, 100))), *rows, *panel])
    texts(native, art, *[NUMBER_OVER] * four)
    if kind == 'story':
        story_texts(native, art)
    for n in HINTS:
        R.shown(A[n], line if kind != 'story' else R.Animation(length=60))
    chosen(native, after)
    A[M.UNDER].records = []
    emptied(native, before, nested)
    titled(native, art, '18th')
    for suffix in ('', '_w', '_w', '_w', '_w'):
        S.extend(Sprite(M.number(art.image('dif_black_%02d%s' % (k, suffix)))) for k in LEVELS)
    boxes = [*(art.image('diff_' + n) for n in BOXES), M.blackened(art.image('diff_another')), art.image('diff_icon'), *(art.image('dif_%s_green' % n) for n in ('yasu', 'fu', 'nan')),
             art.image('list_cn')]
    S += map(Sprite, unseen(boxes) if four else boxes)
    if four:
        four_lit(native, look, art)
        S[M.DECIDE].image = look.decide(art)
    S += [Sprite(arts('mselect').image(n), alone='after the choice') for n in PLAYERS]
    if kind == 'story':
        for k in range(10):
            S[STORY_DIGITS + k].image = art.image('tassei_%d' % k)
        S.append(next(r.what for r in beside if r.kind == SPRITE and r.what.image.size == art.image(STORY_PERSON % (1, 1)).size))
        S[-1].alone = STORY_SHEET
    together(native, S[M.FIRST_NEW:], 'panel')
    together(native, [S[n] for n in (GROUND, *WINDOW, *range(NUMBER_DIGITS, NUMBER_DIGITS + 10), *M.BUTTON_SPRITES)], R.STAYS)
    together(native, [track, pill.what, *(r.what for n in (BPM, BPMS) for r in A[n].records if r.kind == SPRITE)], R.STAYS)
    orange(native)


def unseen(images):
    """Places for what OMNIMIX does without, so that all after them keeps its number (select_badges.c)."""
    from PIL import Image
    return [Image.new('RGBA', (1, 1)) for _ in images]


def shown_in_both(native, arts, beats=BEATS, bar_at=CARD_BAR, four=None):
    """Container 302: the score card, the stages, the chosen difficulty. four: of OMNIMIX, the look's module (resort_menus.py)."""
    import resort_menus as look
    art = arts('mlist')
    look.score_window(native, art)
    card = arts('status_window')
    native.sprites[0].image = card.image('score_waku')
    native.sprites[0].image.alpha_composite(card.image('sco_data_djlv'), bar_at)
    art = arts('mlist')
    for k in range(10):
        native.sprites[BPM_DIGITS + k].image = art.image('bpm%d' % k)
    art = arts('mselect')
    for n, name in STAGE_SPRITES.items():
        native.sprites[n].image = art.image('stage_' + name)
    native.sprites += [Sprite(art.image(n)) for n in (*('stage_decide' + s for s in STAGES), *('decide_' + d for d in DECIDED))]
    another = art.image('decide_another')
    native.sprites += [Sprite(four.chosen_word(arts, another.size) if four else M.blackened(another)), *(Sprite(art.image(n)) for n in beats)]
    S = native.sprites
    together(native, [S[0], S[1], S[2], *(S[n] for n in STAGE_SPRITES), *(S[BPM_DIGITS + k] for k in range(10)), *S[len(S) - len(beats):]], R.STAYS)
    together(native, S[-len(beats) - len(DECIDED) - 1 - len(STAGES):], 'after the choice')
    orange(native)


def others(original, arts):
    """{file: bytes}: song select on the EXTRA STAGE, and for each of STORY's stages, which differ by the person alone."""
    out = {}
    for name, kind in (EVENT_FILE, 'ex'), (STORY_FILE % 0, 'story'):
        native = Native(original)
        screen(native, arts, kind)
        at = len(native.sprites) - 1                        # the person
        R.lighter(native)
        out[name] = native.packed()
    chapters, stages = STORY_STAGES
    art = arts('mlist')
    for n in range(1, chapters * stages):
        native = Native(out[STORY_FILE % 0])
        native.sprites[at].image = art.image(STORY_PERSON % (n // stages + 1, n % stages + 1))
        out[STORY_FILE % n] = native.packed()
    return out


def in_omnimix(native, arts):
    import resort_menus
    shown_in_both(native, arts, four=resort_menus)


BUILD = {0: wheel, 303: screen, 302: shown_in_both}
OMNIMIX = {0: partial(wheel, four=True), 303: partial(screen, four=True), 302: in_omnimix}
