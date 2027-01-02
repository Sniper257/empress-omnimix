"""EMPRESS's other screens in the look of the SIRIUS arcade; sirius_menus.py builds them with song select."""
from dataclasses import replace

import sirius_letters as L
import sirius_home
import sirius_options
import sirius_rest as rest
import sirius_signs
import sirius_timing
import sirius_traces
from native_anim import ANIMATION, CALLBACK, SPRITE


def like(a, b):
    """Whether two pictures are the same but for the rounding of their colours."""
    from PIL import ImageChops, ImageStat
    if a.size != b.size:
        return False
    return max(ImageStat.Stat(ImageChops.difference(*(p.convert('RGBa') for p in (a, b)))).mean) < 3


def shared(native, arcade):
    """Where the arcade shows a picture that EMPRESS has too, EMPRESS's own: stored once."""
    own = [(s, native.image(s)) for s in native.sprites]
    same = {id(s): next((o for o, image in own if like(image, s.image)), s) for s in arcade.sprites.values()}
    for a in arcade.reached():
        for r in a.records:
            if r.kind == SPRITE:
                r.what = same[id(r.what)]


def trimmed(native, before):
    """Without the art that EMPRESS's animations showed (native.used() before) and nothing shows any more."""
    from PIL import Image
    blank, now = Image.new('RGBA', (1, 1)), native.used()
    for s in native.sprites:
        if id(s) in before and id(s) not in now:
            s.image, s.sheet = blank, None
    for n, (w, h) in enumerate(native.file.sizes):          # what is left on a big empty sheet moves
        left = [s for s in native.sprites if s.sheet == n and not s.image]
        if sum(s.size[0] * s.size[1] for s in left) * 2 < w * h and all(s.size[0] <= 640 for s in left):
            for s in left:
                s.image = native.image(s)


# Result: container 2's animations and the arcade's, whose callbacks the game knows under other numbers
RESULT = ('1P_AA 1P_AAA 1P_ABCDEF 1P_LOCAL_WIN - 2P_AA 2P_AAA 2P_ABCDEF 2P_LOCAL_WIN - CLEAR FAILED NEW_REC_1P NEW_REC_2P '
          'RESULT_CLEARBG RESULT_CLEARBG_1P RESULT_CLEARBG_2P RESULT_EXPERTBG RESULT_EXPERTBG_1P RESULT_EXPERTBG_2P '
          'RESULT_FAILEDBG RESULT_FAILEDBG_1P RESULT_FAILEDBG_2P RESULT_GOLIBG RESULT_GOLIBG_1P RESULT_GOLIBG_2P '
          'RIVAL_W_SEL X_1P_GRAPH X_1P_REPORT X_2P_GRAPH X_2P_REPORT - - X_PIKA_GREAT X_PIKA_GREAT_1P X_PIKA_GREAT_2P '
          'X_WAKU2 X_WAKU3 X_WAKU4').split()
RESULT_CALLBACKS = {1: 0, 31: 1, 2: 8, 32: 9, 3: 10, 4: 11, 7: 12, 8: 13, 6: 14, 11: 15, 12: 16, 13: 17, 21: 18, 22: 19, 23: 20}
PICTURE, ARCADE_PICTURE = 21, 5                         # the callback that shows a clear picture
RIVAL_CREST = 48, 20, 164, 146                          # EMPRESS's, over its rows
RIVAL_WINDOW = 13                                       # eight rows where the arcade has four


PARTY_RESULT = {'%s%s' % (state, theirs): '%s%s' % (state, own) for state in ('', 'FAILED_') for theirs, own in (('1P_FAN', '1P_TOTAL'), ('2P_FAN', '2P_TOTAL'))}
PARTY_RESULT.update({'CLEAR_STAGE_EV': 'CLEAR_STAGE', 'FAILED_STAGE_EV': 'FAILED_STAGE'})
SOFT = 'STAR_LINE_BLUE', 'STAR_LINE_RED', *('DE_S_MARK%02d' % n for n in range(30))


def result(native, arcades, tools, party=False, counts=True):
    """party: PARTY MODE's, which says EVENT RESULT and has the song's fans for the total score; counts: with FAST and SLOW, which the arcade has not."""
    arcade = arcades('result')
    if party:
        for theirs, own in PARTY_RESULT.items():
            arcade.sprites[own].image = arcade.image(theirs)
    if len(native.animations) != len(RESULT):
        raise ValueError('unknown container 2')
    tools.halved(arcade, *SOFT)
    before = native.used()
    if counts:
        sirius_timing.plates(arcade, tools)
    shared(native, arcade)
    for animation, name in zip(native.animations, RESULT):
        if name == '-':
            continue
        pictures, records = [r for r in animation.records if r.kind == CALLBACK and r.what == PICTURE], []
        for r in arcade.animations[name].records:
            if r.kind != CALLBACK:
                records.append(r)
            elif r.what == ARCADE_PICTURE:
                records += pictures
                pictures = []
            else:
                records.append(replace(r, what=RESULT_CALLBACKS[r.what]))
        animation.records = records
    native.sprites[RIVAL_WINDOW].image = tools.bluer(sirius_traces.cleared(native.image(RIVAL_WINDOW), RIVAL_CREST, 12))
    trimmed(native, before)


# Title: container 3's logo coming in and staying, for both discs and at both heights; the change to the next screen
LOGO_IN, LOGO, LOGIN, TITLE_BACKS = (3, 4, 5, 6), (8, 9, 10, 11), (1, 2), (7, 18)       # 18: her pink sky
PRESS_START, PRESS_START_ANIMATION = 56, 12


def title(native, arcades, tools):
    arcade = arcades('title')
    if len(native.animations) != 25:
        raise ValueError('unknown container 3')
    before, A = native.used(), native.animations
    tools.halved(arcade, 'BG', 'BG_BREAK1', 'BG_BREAK2', 'BG_BREAK3', 'S_BREAK', 'BLUEBALL', '2_BG_BLACK', 'KIRA')

    def without_coins(name, until=None):
        for r in arcade.animations[name].records:
            if until and r.end == arcade.animations[name].length:
                r = replace(r, end=until)
            if r.kind == ANIMATION and r.what is arcade.animations['X_COIN_BRINK']:
                r = replace(r, what=A[PRESS_START_ANIMATION])
            if r.what is arcade.sprites['CREDIT'] and name == 'LOGO_IN':
                r = replace(r, keys=[r.keys[0], [], [(r.start, 100 << 8), (r.start + 20, 100 << 8 | 100)], []])
            yield r
    for numbers, name in (LOGO_IN, 'LOGO_IN'), (LOGO, 'TITLE_TAIKI'), (LOGIN, 'LOGIN'):
        for n in numbers:
            A[n].records = list(without_coins(name, A[n].length))
    sirius_traces.without(*sirius_traces.GONE[3])(native, None, tools)
    for n in TITLE_BACKS:
        A[n].records, A[n].length = arcade.animations['TITLE_BG'].records, arcade.animations['TITLE_BG'].length
    native.sprites[PRESS_START].image = tools.centred(arcade.image('START'), native.sprites[PRESS_START].size)
    trimmed(native, before)


# Mode select: container 459. The game puts its names, buttons and texts where the callbacks are
MODES = 'BEGINNER CUSTOMIZE DANI EXPERT FREE GALLERY OPTIONS RIVAL SAVE&LOAD STANDARD STATISTICS TRAINING TUTORIAL'.split()
MODE_NAMES = 39, 30, 49, 70, 54, 44, 41, 51, 27, 68, 33, 36, 47      # each mode's name in EMPRESS's colours
MODE_LABELS = 164, 160, 153, 174, 178, 172, 166, 176, 156, 158, 162, 168, 170   # on its button; the next one is lit
WHEEL = 'STANDARD EXPERT DANI BEGINNER TUTORIAL FREE TRAINING GALLERY STATISTICS OPTIONS CUSTOMIZE RIVAL SAVE&LOAD PARTY'.split()  # the game's order, then ours
MODE_SPRITES, MODE_ANIMATIONS = 241, 89                 # EMPRESS's; then what the runtime draws (select_badges.c, mode_wheel)
MODE_MAIN, MODE_BACK, MODE_DECIDED, MODE_TEXT, MODE_ARROWS, NAME_AT = 24, 2, 5, 23, 88, (143, 40)
MODE_PARTY = 'CO_PARTY'                                # what the arcade says about it: the first sprite of ours
PLATE = 901                                             # the arcade's callback for PLAYER 01
MODE_LIST = 33, 36, 37, 38                              # EMPRESS's list: its frame, its places
MODE_BIG = 25, *range(6, 19)                            # the name beside it, the light behind that
TABS = 113, 114                                         # its small buttons below
SIZES = {'S': (88, 22), 'M': (158, 38), 'B': (210, 50)}  # the names' on the wheel
LETTERS = {'S': 17, 'M': 28}                            # how high ours are
STREAK = 'BG_BREAK1', 'BG_BREAK2', 'BG_BREAK3'
BUTTONS = (480, 39), (443, 103), {128: 1, 129: 1, 130: 1, 131: 1, 143: 1, 145: 1, 146: 1, 150: 0, 151: 0}      # OK and EXIT: where to, from where; the keypads' 0
HINTS = (-46, 13), (108, 136, 137, 138, 139, 152), (84,)
SKY = 'X_STAR', 'X_STAR_MAP', 'X_BG_GRD'
KEYS = 150, 151
GROUNDS = 78, 79                                       # of the window for DJ POINT
NAVY, LIGHT = (0, 0, 60), (40, 150, 255)
# The backdrop, as the arcade shows it: silver above and below a dark band. (height, colour), then what that is multiplied by
# at the left, in the middle and at the right
SILVER = (0, (150, 170, 184)), (67, (127, 146, 160)), (80, (131, 150, 164)), (93, (127, 146, 160)), (107, (106, 127, 138)), (120, (75, 97, 108)), \
    (139, (60, 82, 94)), (240, (34, 52, 62)), (353, (42, 62, 72)), (373, (73, 93, 106)), (387, (101, 121, 132)), (400, (126, 145, 157)), \
    (413, (131, 150, 165)), (480, (140, 160, 172))
SIDES = (0, (1, 1.12, 1.16)), (345, (1, 1, 1)), (640, (.95, .86, .8))
BAND = (0, (0, 34, 55)), (345, (0, 16, 30)), (640, (0, 0, 0))
BAND_AT, BAND_DARK = (139, 353), 84                     # from, to; %


def mode_name(arcade, word, size, colours):
    """A mode's name: size B, M or S."""
    if word + '_' + size in arcade.sprites:
        return arcade.image(word + '_' + size)
    if size == 'B':
        return L.glowing(L.written(word, colours), NAVY, 4, 1.4, 2.2)
    return L.glowing(L.written(word, colours, LETTERS[size]), NAVY, 3, 1.2, 1.6)


def wheel_name(image, size):
    """In the middle of the size that the arcade's have."""
    from PIL import Image
    width, height = SIZES[size]
    if image.width > width:
        image = image.resize((width, image.height), Image.LANCZOS)
    out = Image.new('RGBA', (width, height))
    out.paste(image, ((width - image.width) // 2, (height - image.height) // 2))
    return out


def shades(width, height, columns, rows=((0, (1, 1, 1)),)):
    """A soft backdrop, its colours by where they are (columns: across 640 px, rows: down 480)."""
    import numpy as np
    from PIL import Image

    def along(stops, count, whole):
        at, colours = zip(*stops)
        return np.stack([np.interp((np.arange(count) + .5) * whole / count, at, c) for c in zip(*colours)], 1)
    out = along(rows, height, 480)[:, None] * along(columns, width, 640)[None]
    return Image.fromarray(np.uint8(np.clip(out + .5, 0, 255))).convert('RGBA')


def streak(arcade, still, x, y):
    """The arcade's beam of light through a point."""
    at = {'BG_BREAK1': (0, 0), 'BG_BREAK2': (0, 4), 'BG_BREAK3': (0, -2)}
    return [replace(r, keys=[[(r.start, x + at[name][0], y + at[name][1], 0)], *r.keys[1:]])
            for name in STREAK for r in arcade.taken('MODE_WAIT', name)]


def backdrop(tools):
    """Silver, on which a dark band opens; the globe is drawn over both."""
    first, last = BAND_AT
    silver, dark = (tools.N.Sprite(shades(160, height, *how), alone=True) for height, how in ((240, (SIDES, SILVER)), (10, (BAND,))))
    return [tools.still(dark, 0, (first + last) // 2, 6, LONG, zoom=((6, 400, 0), (16, 400, (last - first) * 10)), blend=2, pivot=(0, 5),
                        alpha=((6, (100 - BAND_DARK) << 8 | BAND_DARK),)),
            tools.still(silver, 0, 0, 0, LONG, zoom=((0, 400, 200),))]


def middle(name, tools, end=120):
    return tools.still(name, *NAME_AT, end=end, pivot=(name.image.width // 2, name.image.height // 2))


def ruler_pass(arcade, tools):
    """The arcade's two rulers: how they come in, one pass of them as an animation, when that begins. Each ruler is a piece twice."""
    N, moving, ruler = tools.N, arcade.animations['X_MEMORI'], arcade.sprites['BG_MEMORI']
    ruler.image = ruler.image.crop((0, 0, ruler.image.width, RULER))
    whole = [part for r in moving.records for part in (r, r.moved(*((-RULER, 0) if r.keys[3] else (0, RULER))))]
    start = max(r.start for r in whole)
    coming, passing = ([r for r in whole if (r.start == start) == late] for late in (False, True))
    return coming, N.Animation([r.later(-start) for r in passing], moving.length - start), start


def rulers(arcade, tools):
    """They pass by for good; here an animation inside another runs once."""
    N, (coming, pass_by, start) = tools.N, ruler_pass(arcade, tools)
    many = N.Animation([tools.still(pass_by, 0, 0, t, t + pass_by.length, kind=ANIMATION) for t in range(0, RULERS * pass_by.length, pass_by.length)], RULERS * pass_by.length)
    return coming + [tools.still(many, 0, 0, t, min(t + many.length, LONG), kind=ANIMATION) for t in range(start, LONG, many.length)]


def wheel(arcade, tools, colours):
    """The arcade's wheel as mode_wheel draws it: the bar behind and the rulers, the boxes as they stand and turn, the names."""
    N = tools.N
    of = lambda name: [r for r in arcade.animations[name].records if r.kind != CALLBACK]
    line = arcade.sprites['BG_MODELINE']
    band = [tools.still(line, 323, 247, 14, LONG, zoom=((14, 100, 0), (24, 100, 100)), blend=2, pivot=(299, 30), alpha=((14, 100 << 8 | 45),)),
            *rulers(arcade, tools)]
    out = [N.Animation(band, LONG)]
    out += [N.Animation(of(name), arcade.animations[name].length) for name in ('MODE_WAIT', 'MODE_UP', 'MODE_DOWN')]
    names = {(size, word): N.Sprite(wheel_name(mode_name(arcade, word, size, colours), size)) for size in SIZES for word in WHEEL}
    out += [N.Animation([tools.still(names[size, word], 0, 0)], 180) for size in SIZES for word in WHEEL]
    out.append(N.Animation([middle(names['B', 'PARTY'], tools)], 120))
    return out, names


# Mode select: container 459
def mode(native, arcades, tools):
    arcade = arcades('mode')
    S, A, still = native.sprites, native.animations, tools.still
    if len(A) != MODE_ANIMATIONS or len(S) != MODE_SPRITES:
        raise ValueError('unknown container 459')
    before = native.used()
    S.append(arcade.sprites[MODE_PARTY])
    number = {id(s): n for n, s in enumerate(S)}
    shown = lambda r, *names: r.kind == SPRITE and number.get(id(r.what)) in names
    tools.halved(arcade, *STREAK, 'BG_DECISION', 'BLUEBALL')
    arcade.sprites['BG_DECISION'].alone = True          # soft colours over the whole screen
    colours = L.gradient(arcade.image('STANDARD_B'))
    turning, names = wheel(arcade, tools, colours)

    for word, name, label in zip(MODES, MODE_NAMES, MODE_LABELS):
        big = names['B', word]
        for a in A:
            if any(shown(r, name) for r in a.records):
                a.records = [middle(big, tools, a.length)]
            elif any(shown(r, label, label + 1, *TABS) for r in a.records):
                a.records = []
    for n in (*MODE_LIST, *MODE_BIG, *sirius_traces.GONE[459]):
        A[n].records = []
    A[MODE_TEXT].records = [r.moved(-11, 20) for r in A[MODE_TEXT].records]
    loop = arcade.animations['YAJI_LOOP']               # twice, and in the first of the two the signs, which the arcade draws from its program:
    arrows = [r.moved(248, 32) for r in loop.records]   # where and how long, from a recording of the machine; added to what is there
    later = [replace(r, start=r.start + loop.length, end=r.end + loop.length, keys=[[(k[0] + loop.length, *k[1:]) for k in keys] for keys in r.keys]) for r in arrows]
    A[MODE_ARROWS].records = arrows + later + [still(arcade.sprites['TURNTABLE'], 543, y, 0, 56, blend=tools.NORMAL, alpha=(
        (0, 100 << 8), (15, 100 << 8 | 50), (40, 100 << 8 | 50), (56, 100 << 8))) for y in (205, 280)]
    A[MODE_ARROWS].length = 2 * loop.length

    for n, lettered in BUTTONS[2].items():
        image = native.image(S[n]).convert('RGBA')
        S[n].image = tools.bluer(tools.smaller(image, 80)) if lettered else tools.hued(tools.keypad(image), .56, 2, .02)

    for r in [r for a in A for r in a.records if shown(r, *GROUNDS)]:
        r.keys[2] = [(r.start, 6 << 8 | 94)]

    old = A[MODE_MAIN].records
    frame = [r for r in arcade.animations['MODE_FRAME'].records if r.kind != CALLBACK and arcade.named(r) != 'TIME_REMAIN_LINE']
    tools.unlabelled(arcade.sprites['TIME_REMAIN1'].image)

    def button(r):
        (x, y), (from_x, from_y) = BUTTONS[:2]
        _, at_x, at_y, _ = r.keys[0][0]
        return replace(r, pivot=tuple(p * 4 // 5 for p in r.pivot), keys=[[(r.start, x + (at_x - from_x) * 4 // 5, y + at_y - from_y, 0)], *r.keys[1:]])
    out = [r for r in old if shown(r, 238)] + [button(r) for r in old if shown(r, *BUTTONS[2])]
    out += [r.moved(*HINTS[0]) for r in old if shown(r, *HINTS[1]) or r.kind == ANIMATION and r.what is A[84]]
    out += arcade.taken('MODE_IN', 'INFORMATION')
    out += [replace(r, kind=SPRITE, what=arcade.sprites['0901']) for r in arcade.animations['MODE_FRAME'].records if r.kind == CALLBACK and r.what == PLATE]
    title = next(r for r in frame if arcade.named(r) == 'MODE_T' and r.end == A[MODE_MAIN].length)
    A[MODE_MAIN].records = [sirius_home.flash(title)] + out + frame     # the arcade's stays still here alone; the user's choice
    A[MODE_BACK].records, A[MODE_BACK].length = backdrop(tools), LONG

    decided = [r for r in arcade.animations['DECIDE_FREE'].records]
    A[MODE_DECIDED].records = [tools.Record(CALLBACK, 0, 0, r.start, r.end, NAME_AT, [[(0, 320, 240, 0)], r.keys[1], [], []])
                               if r.what is arcade.sprites['FREE_B'] else r for r in decided]
    A += turning
    for n in range(len(native.file.sizes)):
        native.palettes[n] = tools.blue
    sirius_signs.corner(native, 459, tools)
    trimmed(native, before)


# GAME OVER: container 308
def game_over(native, arcades, tools):
    if len(native.animations) <= GAME_OVER:
        raise ValueError('unknown container 308')
    arcade, before = arcades('gameover'), native.used()
    for a in native.animations:
        a.records = []
    native.animations[GAME_OVER].records = arcade.animations['GAMEOVER'].records
    native.animations[GAME_OVER].length = arcade.animations['GAMEOVER'].length
    trimmed(native, before)


GAME_OVER = 2


# The menu of FREE: container 197, of our own making in SIRIUS's style, over song select's 3D background and what moves
# in front of it
FREE_BACK, FREE_MAIN, FREE_TEXT, FREE_START, FREE_MORE = 0, 4, 3, (1, 35), 34
FREE_SPLASH = 82                                        # frames until the songs come
HEADINGS = {64: 'PLAY MODE', 66: 'AUTO PLAY', 72: 'START GAME'}      # EMPRESS's; the next one is its shadow
FREE_BOXES = {17: 1, 18: .75, 20: .6, 49: .6, 50: 1}    # sprites and how bright; + 1 or 4 is the white shape under it
FREE_HIGHEST = 52                                       # the chosen box is as high as the others: the light round it is for both
FREE_SHAPES = {19: 18, 21: 20, 51: 49}
FREE_CHOSEN = {23: (2, -3), 24: (2, -3)}                # the light round the chosen box, made for EMPRESS's
FREE_LIGHT, FREE_WIDER = 32, 3                          # that of the low boxes; it touched them
FREE_SLIM = 1, 4                                        # rows of the arcade's bars that are left out: names nearly fill the boxes
FREE_KEYBOARDS = 22, 23, 24, 25, 26, 27, 28, 29, 30
FREE_HEADER = (-34, -5), (68, 69, 70, 71, 80, 81, 82, 85, 86)
FREE_HINTS = (-46, 4), (31, 75, 76, 83, 84, 87)
FREE_KEEP = 64, 66, 72
FREE_MARK, FREE_WORDS = 35, (68, 70)                       # beside the row; OK and EXIT
FREE_SHADE = 55                                         # % of black over the 3D background and what moves before it: the menu is read over them
UNDERLINES = (98, 0), (203, 38), (312, 80)              # y, frame


def glass(box, dark=150):
    """The arcade's box, which it adds to the screen: its lines, darkened between them, nothing outside its cut corners."""
    import numpy as np
    from PIL import Image
    a = np.asarray(box.convert('RGBA')).copy()
    light = a[:, :, :3].max(2).astype(int)
    a[:, :, 3] = dark + light * (255 - dark) // 255
    for row, line in zip(a, light > 100):
        if line.any():
            at = np.flatnonzero(line)
            row[:at[0], 3] = row[at[-1] + 1:, 3] = 0
    return Image.fromarray(a)


def by_rows(image, rows):
    """A picture of these rows of one."""
    import numpy as np
    from PIL import Image
    return Image.fromarray(np.asarray(image.convert('RGBA'))[rows])


def free_box(size, lit, dim, tools):
    """In the middle of what EMPRESS's lettering is centred in, whose box has its edge on the left and below."""
    from PIL import Image
    box = glass(tools.shaded(tools.framed(lit, (size[0] - 5, min(size[1], FREE_HIGHEST) * 8 // 9)), dim))
    rows = [y for y in range(box.height) if min(y, box.height - 1 - y) not in FREE_SLIM]
    box = by_rows(box, rows[:len(rows) // 2] + [box.height // 2] * 2 * len(FREE_SLIM) + rows[len(rows) // 2:])
    if dim == 1:
        box.paste(Image.alpha_composite(box, Image.new('RGBA', box.size, LIGHT + (70,))), (0, 0), box.getchannel('A').point(lambda v: 255 * (v > 0)))
    out = Image.new('RGBA', size)
    out.paste(box, (5, 0))
    return out


def lit_keys(image):
    """EMPRESS's keyboards: the player's keys as light as ice, those that play themselves blue."""
    import numpy as np
    from PIL import Image
    a = np.asarray(image.convert('RGB').convert('HSV')).copy()
    h, s = a[:, :, 0].astype(int) * 360 // 255, a[:, :, 1]
    own, auto = (s > 40) & ((h < 30) | (h > 345)), (s > 40) & (h > 270) & (h <= 345)
    a[own, 0], a[auto, 0] = 138, 149
    a[own, 1] = a[own, 1] // 2
    out = Image.fromarray(a, 'HSV').convert('RGB').convert('RGBA')
    out.putalpha(image.getchannel('A'))
    return out


LONG = 32000                                            # frames; the game shows the last one from then on
RULERS, RULER = 40, 6 * 71                              # how often the rulers pass in one animation; a piece of one, its lines alike every 71


def lasting(select, tools):
    """What moves in front of song select's 3D background, again and again; its bands come in once."""
    bands, moving = [], []
    whole = select.animations['MUSIC_BG'].length
    for r in select.animations['MUSIC_BG'].records:
        (bands if r.kind == SPRITE and select.named(r) != 'BLUE' else moving).append(r)
    turn = tools.still(tools.N.Animation(moving, whole), 0, 0, end=whole, kind=ANIMATION, blend=tools.NORMAL)
    return [replace(turn, start=t, end=t + whole) for t in range(0, LONG - whole, whole)] + [replace(r, end=LONG) for r in bands]


def free(native, arcades, tools):
    from PIL import Image
    S, A = native.sprites, native.animations
    if len(A) != 48 or len(S) != 114:
        raise ValueError('unknown container 197')
    arcade, select, before = arcades('mode'), arcades('mselect'), native.used()
    number = {id(s): n for n, s in enumerate(S)}
    shown = lambda r, *names: r.kind == SPRITE and number.get(id(r.what)) in names
    tools.halved(arcade, *STREAK, 'BG_DECISION', 'BLUEBALL')
    tools.halved(select, 'IN_FRAME_GRADATION')
    arcade.sprites['BG_DECISION'].alone = True
    colours = L.gradient(arcade.image('STANDARD_B'))

    for n, word in HEADINGS.items():
        name = L.glowing(L.written(word, colours, 19, 1.15), NAVY, 3, 1.2, 1.6)
        for r in [r for a in A for r in a.records if shown(r, n)]:
            r.pivot, r.blend, r.keys[2] = (r.pivot[0] and name.width // 2, name.height // 2), 0, []
        for a in A:
            a.records = [r for r in a.records if not shown(r, n + 1)]
        S[n].image = name
    for n, dim in FREE_BOXES.items():
        S[n].image = free_box(S[n].size, arcade.image('BIG_WAKU1' if dim == 1 else 'MINI_WAKU1'), dim, tools)
    light = tools.bluer(native.image(FREE_LIGHT).convert('RGBA'))
    S[FREE_LIGHT].image = by_rows(light, sorted([*range(light.height), *[light.height // 2] * FREE_WIDER]))
    for n, of in FREE_SHAPES.items():
        S[n].image = Image.new('RGBA', S[n].size, (255, 255, 255, 255))
        S[n].image.putalpha(S[of].image.getchannel('A').point(lambda v: max(0, v - 90) * 255 // 165))      # what the game's code takes away
    tools.see_through(native, FREE_BOXES, FREE_SHAPES)
    for n in FREE_KEYBOARDS:
        S[n].image = lit_keys(native.image(n))
    for n, strength in (85, 2), (86, 2), (FREE_MARK, 1), *((n, 1) for n in FREE_WORDS):
        S[n].image = tools.hued(native.image(n), .56, strength, .02)

    old, frame = A[FREE_MAIN].records, arcade.animations['MODE_FRAME'].records
    tools.unlabelled(arcade.sprites['TIME_REMAIN1'].image)
    left_out = 'TIME_REMAIN_LINE', 'MODE_T_BG'
    name = tools.Sprite(L.heading('FREE'))
    header = [replace(r, what=name, pivot=(0, name.image.height // 2), keys=[[(t, *rest.HEADING_AT, z) for t, _, _, z in r.keys[0][-1:]], r.keys[1], [], []], blend=0) if arcade.named(r) == 'MODE_T' else r
              for r in frame if r.kind != CALLBACK and arcade.named(r) not in left_out]
    line = arcade.sprites['D_M_LINE']
    out = [r for r in old if shown(r, 106)] + [r.moved(*FREE_HEADER[0]) for r in old if shown(r, *FREE_HEADER[1])]
    out += [r.moved(*FREE_HINTS[0]) for r in old if shown(r, *FREE_HINTS[1]) or r.kind == ANIMATION and r.what is A[FREE_MORE]]
    out += arcade.taken('MODE_IN', 'INFORMATION')
    out += [r for r in old if r.kind == CALLBACK or shown(r, *FREE_KEEP) or r.kind == ANIMATION and r.what is A[12]]
    out += [tools.still(line, 12, y, 14 + t // 4, zoom=((14 + t // 4, 0, 100), (30 + t // 4, 100, 100)), blend=2, alpha=((14, 100 << 8 | 70),)) for y, t in UNDERLINES]
    beside = rest.HEADING_AT[0] + name.image.width + sirius_home.VERSION_GAP
    header = [r.moved(beside - r.keys[0][-1][1] + r.pivot[0], 0) if r.kind != CALLBACK and arcade.named(r) == 'IN_FRAME_VER17' else r for r in header]
    A[FREE_MAIN].records = [sirius_home.flash(next(r for r in header if r.what is name and r.end == A[FREE_MAIN].length))] + out + header
    A[FREE_TEXT].records = [r.moved(0, -14) for r in A[FREE_TEXT].records]
    for n, by in FREE_CHOSEN.items():
        A[n].records = [r.moved(*by) for r in A[n].records]

    shade = tools.still(tools.Sprite(Image.new('RGBA', (8, 8), (0, 0, 0, 255))), 320, 240, end=LONG, zoom=((0, 8000, 6000),), alpha=((0, 100 << 8 | FREE_SHADE),), pivot=(4, 4))
    A[FREE_BACK].records = [shade] + lasting(select, tools) + ([] if select.club else arcade.animations['X_BG'].records)
    A[FREE_BACK].length = LONG
    faster = lambda t: t * FREE_SPLASH // 180
    for n in FREE_START:
        A[n].records = [replace(r, start=faster(r.start), end=faster(r.end), keys=[[(faster(k[0]), *k[1:]) for k in keys] for keys in r.keys])
                        for r in arcade.animations['DECIDE_FREE'].records]
    without_rose(native, tools.blue)
    sirius_home.free_window(native, select, tools)
    sirius_signs.corner(native, 197, tools)
    trimmed(native, before)


# These keep EMPRESS's art in blue: texts, small windows
RECOLOURED = 195, 198, 310, 312, 438, 447, 450


def recoloured(number, originals, tools, pictures=()):
    data, colours = originals[number], lambda c: rosy(tools.blue(c))
    try:
        native = tools.N.Native(data)
        meant = sirius_home.MEANT.get(number, ())
        reds = {n: image for n, s in enumerate(native.sprites) for image in [native.image(s) if n in meant else red(native.image(s), tools.blue)] if image}
    except ValueError:                                  # 198 expects a sheet that it does not hold
        reds = {}
    pictures = {**reds, **dict(pictures)}
    return tools.N.repainted(data, colours, pictures) if pictures else tools.N.tinted(data, colours)


def warm(colours):
    """Of each colour whether it is one of rose and maroon, whose hues reach into red, and whether it is a bright red or orange."""
    import numpy as np
    c = colours[..., :3].astype(int)
    high, low = c.max(-1), c.min(-1)
    r, g, b = (c[..., k] for k in range(3))
    span = np.maximum(high - low, 1)
    hue, strength = (g - b) / span / 6, (high - low) / np.maximum(high, 1)
    lit = (strength >= .6) & (high >= .7 * 255)
    near = (r == high) & (strength > .06)
    return near & (hue < .055) & (hue > -.03) & ~lit, near & (hue < .12) & (hue > -.03) & lit


def rosy(colours):
    """What is left of EMPRESS's rose and maroon in blue; bright red stays."""
    import colorsys
    out = colours.copy()
    for i in warm(colours)[0].nonzero()[0]:
        _, s, v = colorsys.rgb_to_hsv(*(colours[i, :3] / 255))
        out[i, :3] = [round(255 * c) for c in colorsys.hsv_to_rgb(.57, s, v)]
    return out


def red(image, blue):
    """A picture that is red itself (the O button, FAILED, a warning), with its dark and soft edges, or None."""
    import numpy as np
    from PIL import Image
    a = np.asarray(image.convert('RGBA'))
    rose, bright = (part[a[..., 3] > 100].sum() for part in warm(a))
    if rose and bright * RED_ITSELF > rose:
        return Image.fromarray(blue(a.reshape(-1, 4)).reshape(a.shape).astype(np.uint8))


RED_ITSELF = 3                                          # as many times its bright points at most are the dark and soft ones


def without_rose(native, blue, kept=()):
    """All of a container's colours, but for the pictures that are red themselves and the sheets to keep."""
    for s in native.sprites:
        if not s.image and s.sheet not in kept:
            s.image = red(native.image(s), blue)
    for n in {*range(len(native.file.sizes))} - {*kept}:
        native.palettes[n] = lambda colours: rosy(blue(colours))


# START's windows on song select (297) with the arcade's own frame, boxes, yellow bars and marks. The names stay EMPRESS's,
# whose lettering ReMOD's texts among them have; option_lit in select_badges.c turns them black on the yellow
SETTINGS = {1: 'OP_BG', 3: 'SCG_WIND', 5: 'B_GLOW', 6: 'SCG_WAKU', 42: 'GHOST_ON_TYPE_A', 43: 'GHOST_ON_TYPE_B', 44: 'GHOST_ON_TYPE_C',
            73: 'SG_KAGE', 76: 'SCG_YAJI'}
REMOD_BOX, REMOD_TEXT = 77, (53, 28, 199, 68)           # a sprite of our own behind EMPRESS's; the room for ReMOD's text
FRAME, KEYS, GHOST, LIT = 0, 2, 4, (37, 38, 39, 45, 56, 57, 58, 63, 64)
HARD = 39                                               # of these HAZARD's, a held key's HARD, in the console's own window
TITLES = {74: ('OP_W1', (170, 276)), 75: ('OP_W2', (7, 125))}  # the frame's own heading, for the left window (whose frame is
BAR, HEADING, EMPTY = 20, (12, 280), 150                # mirrored) and the right one; the bar's height, what has none, its look
YELLOW = 255, 235, 110


def yellow(colours):
    """EMPRESS's orange and red lights as the arcade's yellow."""
    import colorsys
    out = colours.copy()
    for i, (r, g, b, _) in enumerate(colours.tolist()):
        h, s, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
        if s > .55 and v > .5 and (h < .17 or h > .98):
            out[i, :3] = [round(c * v) for c in YELLOW]
    return out


def reddened(image):
    """A yellow picture in EMPRESS's second light, which the arcade does not have."""
    from PIL import Image
    r, g, b, a = image.convert('RGBA').split()
    return Image.merge('RGBA', (r, *2 * [b.point(lambda v: v * 3 // 4)], a))


def widened(box, size):
    """The arcade's box beside the score graph's, as wide as EMPRESS's."""
    from PIL import Image
    out, more, split, end = Image.new('RGBA', size), size[0] - box.width, 51, 165
    middle = more - 3                                   # EMPRESS's GHOST OFF, under the game's TYPE A ON
    out.paste(box.crop((0, 0, split, box.height)), (0, 0))
    out.paste(box.crop((split, 0, split + 1, box.height)).resize((middle, box.height)), (split, 0))
    out.paste(box.crop((split, 0, end, box.height)), (split + middle, 0))
    out.paste(box.crop((end, 0, end + 1, box.height)).resize((3, box.height)), (end + middle, 0))
    out.paste(box.crop((end, 0, box.width, box.height)), (end + more, 0))
    return out


def ghost_box(own, arcade):
    """The ghost score's, whose heading names the PS2's button."""
    from PIL import ImageFilter
    out = widened(arcade.image('SCG_WIND2'), own.size)
    letters = own.crop((12, 3, own.width - 12, 19)).convert('L').point(lambda v: min(255, max(0, v - 120) * 2))
    around = letters.filter(ImageFilter.MaxFilter(3))
    out.paste((0, 24, 56), (12, 3), around)
    out.paste((255, 255, 255), (12, 3), letters)
    return out


def remod_box(size, arcade):
    """The same without its texts, for ReMOD's (option_box in select_badges.c)."""
    out = widened(arcade.image('SCG_WIND2'), size)
    out.paste((0, 0, 0, 255), REMOD_TEXT)
    return out


def controls(native, arcades, tools):
    """The settings pages' buttons: sirius_options.buttons()."""
    keypads = [tools.hued(tools.keypad(native.own(303).image(n)), .56, 2, .02) for n in tools.KEYPADS]
    keypads.sort(key=lambda k: k.getpixel((3, 2))[3])   # the white keys first
    return sirius_options.buttons(native.own(193), keypads, arcades('boss').image('BUTTON'), arcades('howto'))


def settings(native, arcades, tools, there={}):
    from PIL import Image
    arcade, S = arcades('opt_select'), native.sprites
    for n, name in SETTINGS.items():
        if arcade.sprites[name].image.size != S[n].size:
            raise ValueError('unknown ' + name)
        S[n].image = arcade.image(name)
    frame = arcade.image('OP_W2')
    frame.paste(frame.crop((EMPTY, 0, EMPTY + 1, BAR)).resize((HEADING[1] - HEADING[0], BAR)), (HEADING[0], 0))
    S[FRAME].image = frame
    for n, (name, (left, right)) in TITLES.items():
        S[n].image = arcade.image(name).crop((left, 0, right, BAR))
    if len(S) != REMOD_BOX:
        raise ValueError('unknown START window')
    S.append(tools.Sprite(remod_box(S[GHOST].size, arcade)))
    S[GHOST].image = ghost_box(native.image(GHOST), arcade)
    S[KEYS].image = sirius_options.keys(arcade)
    pictures = sirius_options.pictures(arcade, there)
    S += [tools.Sprite(i) for i in pictures]
    bar = arcade.image('OP_GLOW_EASY').crop((10, 0, 11, 18))
    for n in LIT:
        S[n].image = bar.resize(S[n].size, Image.BILINEAR)
    for n in range(len(native.file.sizes)):
        native.palettes[n] = yellow
    hazard = [S[HARD].image] + [pictures[n] for n in sirius_options.hard()]
    S += [tools.Sprite(i) for i in sirius_options.cells(native) + [reddened(i) for i in hazard] + controls(native, arcades, tools)]


OPTIONS_ON = range(65, 109)                             # container 302: the options' names


def lettered(colours):
    """The options' names in container 302: those that are on are orange on orange; now black on yellow."""
    out = colours.copy()
    r, g, b = colours[:, :3].astype(int).T
    out[(r > 200) & (r < 225) & (g > 90) & (b < 40), :3] = 16, 10, 0
    light = (r == 255) & (b < 100)
    out[light, 1] = (120 + g[light] * 5 // 8).clip(0, 245)
    return out


BUILD = {2: result, 3: title, 197: free, 297: settings, 308: game_over, 459: mode}  # container: what changes it
FOLDERS = 'result', 'title', 'mode', 'gameover', 'opt_select', 'tu_total', 'expert', rest.sirius_setup.FOLDER, rest.sirius_setup.FRAME, *(f for f in rest.sirius_customize.FOLDERS if f not in ('gameparts', rest.sirius_setup.FRAME)), *(f for f in sirius_traces.FOLDERS if f not in ('gameover', 'boss')), 'tutorial'
NUMBERS = (*BUILD, *rest.ART, *RECOLOURED)


NAMES = {2: 'results', 3: 'title', 197: 'FREE', 297: 'settings', 308: 'GAME OVER', 459: 'mode select', 196: 'SAVE & LOAD', 307: 'STATISTICS menu',
         437: 'TUTORIAL', 454: 'RIVAL', 455: 'CLASS SELECT', 457: 'COURSE SELECT', 29: 'total result', 30: 'class result', 199: 'GALLERY', 192: 'HOW TO PLAY',
         193: 'OPTIONS', 194: 'rankings', 294: 'TRAINING', 295: 'EMPRESS PLACE', 296: 'course editor', 304: 'EMPRESS PLACE songs', 305: 'RECORDS', 306: 'STATISTICS',
         309: 'first setup', 453: 'CUSTOMIZE', 451: 'course ranking', 195: 'option texts', 198: 'memory card messages', 312: 'new record windows',
         310: 'pause menu', 450: 'name letters', 438: 'TUTORIAL window', 447: 'messages'}
PARTS = len(NUMBERS)                                    # `at`'s calls


def made(originals, arcades, tools, progress, at=lambda name: None):
    """{container: bytes}; at: told each screen's name before it is made. A screen whose arcade art is missing or unknown is EMPRESS's in blue, like the rest;
    CUSTOMIZE stays hers, as the launcher counts on what is added there."""
    out = {}
    begin = lambda number: at(NAMES.get(number, 'screen %d' % number))
    for number, change in BUILD.items():
        begin(number)
        try:
            container = tools.N.Native(originals[number])
            container.own = lambda n: tools.N.Native(originals[n])
            change(container, arcades, tools)
            out[number] = container.packed()
        except tools.FAILURES as e:
            progress('sirius menus: %s only recoloured (%s)' % (change.__name__.replace('_', ' '), str(e) or type(e).__name__))
            out[number] = recoloured(number, originals, tools)
    try:
        container = tools.N.Native(originals[2])
        result(container, arcades, tools, counts=False)
        out[tools.ACCURATE_RESULT] = container.packed()
    except tools.FAILURES:
        pass                                            # said above
    said = set()
    for number, data in rest.made(originals, arcades, tools, begin).items():
        if isinstance(data, Exception):
            if id(data) not in said:                    # one reason may be many containers'
                progress('sirius menus: container %d %s (%s)' % (number, 'left out' if number == rest.sirius_customize.SCREEN else 'only recoloured', str(data) or type(data).__name__))
            said.add(id(data))
            if number == rest.sirius_customize.SCREEN:
                continue
            data = recoloured(number, originals, tools)
        out[number] = data
    page = lambda: rest.blueprint((640, 480), rest.Parts(arcades, tools), .7)
    stars = lambda size: arcades('title').image('BG_STAR').crop((0, 0, *size))
    for number in RECOLOURED:
        begin(number)
        try:
            out[number] = recoloured(number, originals, tools, sirius_traces.painted(number, page, stars))
        except tools.FAILURES:
            out[number] = recoloured(number, originals, tools)
    return out
