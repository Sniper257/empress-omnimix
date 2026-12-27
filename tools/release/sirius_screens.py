"""EMPRESS's other screens in the look of the SIRIUS arcade; sirius_menus.py builds them with song select."""
from dataclasses import replace

import sirius_letters as L
import sirius_rest as rest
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
          'RESULT_CLEARBG RESULT_CLEARBG_1P RESULT_CLEARBG_2P RESULT_GOLIBG RESULT_GOLIBG_1P RESULT_GOLIBG_2P '
          'RESULT_FAILEDBG RESULT_FAILEDBG_1P RESULT_FAILEDBG_2P RESULT_GOLIBG RESULT_GOLIBG_1P RESULT_GOLIBG_2P '
          'RIVAL_W_SEL X_1P_GRAPH X_1P_REPORT X_2P_GRAPH X_2P_REPORT - - X_PIKA_GREAT X_PIKA_GREAT_1P X_PIKA_GREAT_2P '
          'X_WAKU2 X_WAKU3 X_WAKU4').split()
RESULT_CALLBACKS = {1: 0, 31: 1, 2: 8, 32: 9, 3: 10, 4: 11, 7: 12, 8: 13, 6: 14, 11: 15, 12: 16, 13: 17, 21: 18, 22: 19, 23: 20}
PICTURE, ARCADE_PICTURE = 21, 5                         # the callback that shows a clear picture
RIVAL_WINDOW = 13                                       # eight rows where the arcade has four


SOFT = 'STAR_LINE_BLUE', 'STAR_LINE_RED', *('DE_S_MARK%02d' % n for n in range(30))


def result(native, arcades, tools):
    arcade = arcades('result')
    if len(native.animations) != len(RESULT):
        raise ValueError('unknown container 2')
    tools.halved(arcade, *SOFT)
    before = native.used()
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
    native.sprites[RIVAL_WINDOW].image = tools.bluer(native.image(RIVAL_WINDOW))
    trimmed(native, before)


# Title: container 3's logo coming in and staying, for both discs and at both heights; the change to the next screen
LOGO_IN, LOGO, LOGIN, TITLE_BACK = (3, 4, 5, 6), (8, 9, 10, 11), (1, 2), 7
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
    A[TITLE_BACK].records, A[TITLE_BACK].length = arcade.animations['TITLE_BG'].records, arcade.animations['TITLE_BG'].length
    native.sprites[PRESS_START].image = tools.centred(arcade.image('START'), native.sprites[PRESS_START].size)
    trimmed(native, before)


# Mode select: container 459. The game puts its names, buttons and texts where the callbacks are
MODES = 'BEGINNER CUSTOMIZE DANI EXPERT FREE GALLERY OPTIONS RIVAL SAVE&LOAD STANDARD STATISTICS TRAINING TUTORIAL'.split()
MODE_NAMES = 39, 30, 49, 70, 54, 44, 41, 51, 27, 68, 33, 36, 47      # each mode's name in EMPRESS's colours
MODE_GLOWS = 13, 12, 16, 20, 17, 19, 14, 24, 11, 18, 22, 23, 15
MODE_LABELS = 164, 160, 153, 174, 178, 172, 166, 176, 156, 158, 162, 168, 170   # on its button; the next one is lit
MODE_MAIN, MODE_BACK, MODE_DECIDED, NAME_AT, GLOW_AT = 24, 2, 5, (143, 40), (150, 47)
NAME, DESCRIPTION = (181, 222), 2
PLATES, LIT_PLATES, CURSOR, TAB, LIT_TAB = (115, 116, 117, 118, 119), (115, 116), 109, 114, 113
STREAK = 'BG_BREAK1', 'BG_BREAK2', 'BG_BREAK3'
HEADER = (-34, -61), (128, 129, 130, 131, 143, 145, 146, 150, 151)                # OK and EXIT, into the box of the time
HINTS = (-46, 13), (108, 136, 137, 138, 139, 152), (84,)
SKY = 'X_STAR', 'X_STAR_MAP', 'X_BG_GRD'
KEYS = 150, 151
GROUNDS = 78, 79                                       # of the windows at the bottom
NAVY, LIGHT = (0, 0, 60), (40, 150, 255)


def mode_name(arcade, tools, word, size, colours):
    """A mode's name: size B or S."""
    if word + '_' + size in arcade.sprites:
        return arcade.image(word + '_' + size)
    if size == 'B':
        return L.glowing(L.written(word, colours), NAVY, 4, 1.4, 2.2)
    return L.glowing(L.written(word, colours, 17), NAVY, 3, 1.2, 1.6)


def streak(arcade, still, x, y):
    """The arcade's beam of light through a point."""
    at = {'BG_BREAK1': (0, 0), 'BG_BREAK2': (0, 4), 'BG_BREAK3': (0, -2)}
    return [replace(r, keys=[[(r.start, x + at[name][0], y + at[name][1], 0)], *r.keys[1:]])
            for name in STREAK for r in arcade.taken('MODE_WAIT', name)]


def mode(native, arcades, tools):
    from PIL import Image
    arcade = arcades('mode')
    S, A, still = native.sprites, native.animations, tools.still
    if len(A) != 89 or len(S) != 241:
        raise ValueError('unknown container 459')
    before = native.used()
    number = {id(s): n for n, s in enumerate(S)}
    shown = lambda r, *names: r.kind == SPRITE and number.get(id(r.what)) in names
    tools.halved(arcade, *STREAK, '2_BG_BLACK', 'BG_DECISION', 'BLUEBALL', 'BG_STAR')
    for name in 'BG_DECISION', '2_BG_BLACK':                 # soft colours over the whole screen
        arcade.sprites[name].alone = True
    colours = L.gradient(arcade.image('STANDARD_B'))
    lone = lambda image, at, **how: still(tools.N.Sprite(image), *at, pivot=(image.width // 2, image.height // 2), **how)

    for word, name, glow, label in zip(MODES, MODE_NAMES, MODE_GLOWS, MODE_LABELS):
        big, small = mode_name(arcade, tools, word, 'B', colours), mode_name(arcade, tools, word, 'S', colours)
        light = L.glowing(big, LIGHT, 16, 6, 1.1)
        for a in A:
            if any(shown(r, name) for r in a.records):
                a.records = [lone(big, NAME_AT, end=a.length)]
            elif any(shown(r, glow) for r in a.records):
                a.records = [lone(light, GLOW_AT, end=a.length, blend=2, alpha=((0, 100 << 8), (30, 100 << 8 | 60)))]
        for n, image in (label, tools.shaded(small, .6)), (label + 1, small):
            S[n].image = image
            for r in [r for a in A for r in a.records if shown(r, n)]:
                r.pivot, r.keys[0] = (image.width // 2, image.height // 2), [(t, 77, 15, z) for t, _, _, z in r.keys[0]]
    for n in PLATES:
        S[n].image = tools.framed(tools.shaded(arcade.image('MINI_WAKU1'), 1 if n in LIT_PLATES else .6), None, S[n].size)
    S[CURSOR].image = tools.framed(arcade.image('BIG_WAKU1'), None, S[CURSOR].size)
    for n, dim in (TAB, .45), (LIT_TAB, 1):
        plate = Image.new('RGBA', S[n].size)
        plate.paste(tools.framed(tools.shaded(arcade.image('MINI_WAKU1'), dim), None, (46, 24)), (2, 5))
        S[n].image = plate

    for n in KEYS:
        S[n].image = tools.hued(native.image(n), .56, 2, .02)

    for r in [r for a in A for r in a.records if shown(r, *GROUNDS)]:
        r.keys[2] = [(r.start, 6 << 8 | 94)]

    old = A[MODE_MAIN].records
    frame = [r for r in arcade.animations['MODE_FRAME'].records if r.kind != CALLBACK and arcade.named(r) != 'TIME_REMAIN_LINE']
    tools.unlabelled(arcade.sprites['TIME_REMAIN1'].image)
    out = [r for r in old if shown(r, 238) or r.kind == CALLBACK and 3 <= r.what <= 15]
    out = [r.moved(0, -26) if r.kind == CALLBACK else r for r in out]
    out += [r.moved(*HEADER[0]) for r in old if shown(r, *HEADER[1])]
    out += [r.moved(*HINTS[0]) for r in old if shown(r, *HINTS[1]) or r.kind == ANIMATION and r.what is A[84]]
    out += arcade.taken('MODE_IN', 'INFORMATION') + [r for r in old if shown(r, 120)]
    out += [r for r in old if r.kind == CALLBACK and not 3 <= r.what <= 15] + frame
    out += streak(arcade, still, *NAME)
    A[MODE_MAIN].records = out
    sky = arcades('title')                                  # its stars, their map and its clouds
    A[MODE_BACK].length = sky.animations['TITLE_TAIKI'].length
    A[MODE_BACK].records = sky.taken('TITLE_TAIKI', *SKY) + [replace(r, end=A[MODE_BACK].length) for r in arcade.animations['X_BG'].records]

    names = [r for r in arcade.animations['DECIDE_FREE'].records]
    A[MODE_DECIDED].records = [tools.Record(CALLBACK, 0, 0, r.start, r.end, NAME_AT, [[(0, 320, 240, 0)], r.keys[1], [], []])
                               if r.what is arcade.sprites['FREE_B'] else r for r in names]
    trimmed(native, before)
    for n in range(len(native.file.sizes)):
        native.palettes[n] = tools.blue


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
FREE_SHAPES = {19: 18, 21: 20, 51: 49}
FREE_KEYBOARDS = 22, 23, 24, 25, 26, 27, 28, 29, 30
FREE_HEADER = (-34, -5), (68, 69, 70, 71, 80, 81, 82, 85, 86)
FREE_HINTS = (-46, 4), (31, 75, 76, 83, 84, 87)
FREE_KEEP = 64, 66, 72
FREE_MARK, FREE_WORDS = 35, (68, 70)                       # beside the row; OK and EXIT
UNDERLINES = (98, 0), (203, 38), (312, 80)              # y, frame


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
        lit = arcade.image('BIG_WAKU1' if dim == 1 else 'MINI_WAKU1')
        S[n].image = tools.framed(tools.shaded(lit, dim), None, S[n].size)
        if dim == 1:
            glow = Image.new('RGBA', S[n].size, LIGHT + (70,))
            S[n].image.paste(Image.alpha_composite(S[n].image, glow), (0, 0), S[n].image.getchannel('A'))
    for n, of in FREE_SHAPES.items():
        S[n].image = Image.new('RGBA', S[n].size, (255, 255, 255, 255))
        S[n].image.putalpha(S[of].image.getchannel('A'))
    for n in FREE_KEYBOARDS:
        S[n].image = lit_keys(native.image(n))
    for n, strength in (85, 2), (86, 2), (FREE_MARK, 1), *((n, 1) for n in FREE_WORDS):
        S[n].image = tools.hued(native.image(n), .56, strength, .02)

    old, frame = A[FREE_MAIN].records, arcade.animations['MODE_FRAME'].records
    tools.unlabelled(arcade.sprites['TIME_REMAIN1'].image)
    left_out = 'TIME_REMAIN_LINE', 'MODE_T_BG'
    name = tools.Sprite(L.glowing(arcade.image('FREE_M'), NAVY, 5, 2, 2.4))
    header = [replace(r, what=name, pivot=(84, 24), keys=[[(t, x - 28, y - 5, z) for t, x, y, z in r.keys[0]], r.keys[1], [], []], blend=0) if arcade.named(r) == 'MODE_T' else r
              for r in frame if r.kind != CALLBACK and arcade.named(r) not in left_out]
    line = arcade.sprites['D_M_LINE']
    out = [r for r in old if shown(r, 106)] + [r.moved(*FREE_HEADER[0]) for r in old if shown(r, *FREE_HEADER[1])]
    out += [r.moved(*FREE_HINTS[0]) for r in old if shown(r, *FREE_HINTS[1]) or r.kind == ANIMATION and r.what is A[FREE_MORE]]
    out += arcade.taken('MODE_IN', 'INFORMATION')
    out += [r for r in old if r.kind == CALLBACK or shown(r, *FREE_KEEP) or r.kind == ANIMATION and r.what is A[12]]
    out += [tools.still(line, 12, y, 14 + t // 4, zoom=((14 + t // 4, 0, 100), (30 + t // 4, 100, 100)), blend=2, alpha=((14, 100 << 8 | 70),)) for y, t in UNDERLINES]
    A[FREE_MAIN].records = out + header
    A[FREE_TEXT].records = [r.moved(0, -14) for r in A[FREE_TEXT].records]

    A[FREE_BACK].records = lasting(select, tools) + ([] if select.club else arcade.animations['X_BG'].records)
    A[FREE_BACK].length = LONG
    faster = lambda t: t * FREE_SPLASH // 180
    for n in FREE_START:
        A[n].records = [replace(r, start=faster(r.start), end=faster(r.end), keys=[[(faster(k[0]), *k[1:]) for k in keys] for keys in r.keys])
                        for r in arcade.animations['DECIDE_FREE'].records]
    trimmed(native, before)
    for n in range(len(native.file.sizes)):
        native.palettes[n] = tools.blue


# These keep EMPRESS's art in blue: the dan courses' pictures, texts, small windows
RECOLOURED = 31, 32, 195, 198, 298, 310, 312


def recoloured(data, tools):
    return tools.N.tinted(data, lambda colours: rosy(tools.blue(colours)))


def rosy(colours):
    """What is left of EMPRESS's rose and maroon, whose hues reach into red, in blue; bright red stays."""
    import colorsys
    out = colours.copy()
    for i, (r, g, b, _) in enumerate(colours.tolist()):
        h, s, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
        if s > .06 and (h < .055 or h > .97) and (s < .6 or v < .7):
            out[i, :3] = [round(255 * c) for c in colorsys.hsv_to_rgb(.57, s, v)]
    return out


# START's windows on song select (297) with the arcade's own frame, boxes, yellow bars and marks. The names stay EMPRESS's,
# whose lettering ReMOD's texts among them have; option_lit in select_badges.c turns them black on the yellow
SETTINGS = {1: 'OP_BG', 3: 'SCG_WIND', 5: 'B_GLOW', 6: 'SCG_WAKU', 42: 'GHOST_ON_TYPE_A', 43: 'GHOST_ON_TYPE_B', 44: 'GHOST_ON_TYPE_C',
            73: 'SG_KAGE', 76: 'SCG_YAJI'}
FRAME, GHOST, LIT = 0, 4, (37, 38, 39, 45, 56, 57, 58, 63, 64)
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


def ghost_box(own, arcade):
    """The arcade's box for the ghost score, as wide as EMPRESS's, whose heading names the PS2's button."""
    from PIL import Image, ImageFilter
    box = arcade.image('SCG_WIND2')
    out, more, split, end = Image.new('RGBA', own.size), own.width - box.width, 51, 165
    middle = more - 3                                   # EMPRESS's GHOST OFF, under the game's TYPE A ON
    out.paste(box.crop((0, 0, split, box.height)), (0, 0))
    out.paste(box.crop((split, 0, split + 1, box.height)).resize((middle, box.height)), (split, 0))
    out.paste(box.crop((split, 0, end, box.height)), (split + middle, 0))
    out.paste(box.crop((end, 0, end + 1, box.height)).resize((3, box.height)), (end + middle, 0))
    out.paste(box.crop((end, 0, box.width, box.height)), (end + more, 0))
    letters = own.crop((12, 3, own.width - 12, 19)).convert('L').point(lambda v: min(255, max(0, v - 120) * 2))
    around = letters.filter(ImageFilter.MaxFilter(3))
    out.paste((0, 24, 56), (12, 3), around)
    out.paste((255, 255, 255), (12, 3), letters)
    return out


def settings(native, arcades, tools):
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
    S[GHOST].image = ghost_box(native.image(GHOST), arcade)
    bar = arcade.image('OP_GLOW_EASY').crop((10, 0, 11, 18))
    for n in LIT:
        S[n].image = bar.resize(S[n].size, Image.BILINEAR)
    for n in range(len(native.file.sizes)):
        native.palettes[n] = yellow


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
FOLDERS = 'result', 'title', 'mode', 'gameover', 'opt_select', 'tu_total'
NUMBERS = (*BUILD, *rest.ART, *RECOLOURED)


def made(originals, arcades, tools, progress):
    """{container: bytes}. A screen whose arcade art is missing or unknown is EMPRESS's in blue, like the rest."""
    out = {}
    for number, change in BUILD.items():
        try:
            container = tools.N.Native(originals[number])
            change(container, arcades, tools)
            out[number] = container.packed()
        except tools.FAILURES as e:
            progress('sirius menus: %s only recoloured (%s)' % (change.__name__.replace('_', ' '), str(e) or type(e).__name__))
            out[number] = recoloured(originals[number], tools)
    for number, data in rest.made(originals, arcades, tools).items():
        if isinstance(data, Exception):
            progress('sirius menus: container %d only recoloured (%s)' % (number, str(data) or type(data).__name__))
            data = recoloured(originals[number], tools)
        out[number] = data
    out.update((number, recoloured(originals[number], tools)) for number in RECOLOURED)
    return out
