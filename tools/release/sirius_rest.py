"""The rest of EMPRESS's screens in the look of the SIRIUS arcade, beside those of sirius_screens.py: the menus below mode
select, courses, classes, records, TRAINING, the first setup. EMPRESS builds its menus alike: a pink frame above and below
whose parts stand in the same places, a backdrop with stars, buttons of a few kinds. So most of this is tables: which
picture of which container is of which kind."""
from dataclasses import dataclass, replace

import sirius_customize
import sirius_letters as L
import sirius_setup
from native_anim import ANIMATION, CALLBACK, SPRITE

SKY = 'X_STAR', 'X_STAR_MAP', 'X_BG_GRD'
OWN_NAME = 'MODE_T', 'MODE_T_BG', 'TIME_REMAIN_LINE'     # of the arcade's frame: what mode select alone has
HEADING_AT = 48, 33                                     # the middle of the heading's height, its left end
MODE_UP = -41                                           # SINGLE PLAY MODE: out of the way of OK and EXIT
LABEL = 45, 21                                          # EMPRESS's 'information'
OK_AT, HINT_AT = 43, (-46, 13)                          # where OK and EXIT come to stand; how far the hints move
SOFT = {'mode': ('BG_BREAK1', 'BG_BREAK2', 'BG_BREAK3', '2_BG_BLACK', 'BG_DECISION')}       # drawn at half their size
WIDE = 600                                              # px: a bar of EMPRESS's frame


@dataclass
class Menu:
    """main: its animations with the frame; back: with the backdrop; heading: its name; gone: other sprites of EMPRESS's
    frame, gone_animations: the sparkles on its bars; line: where a light goes through the big
    name."""
    main: tuple
    back: tuple
    heading: str
    gone: tuple = ()
    gone_animations: tuple = ()
    line: tuple = (181, 222)
    lines: bool = False                                 # three lines of hints, two of them drawn apart: they stay


MENUS = {
    196: Menu((3,), (0,), 'SAVE & LOAD', gone_animations=(1,)),
    307: Menu((3, 11), (0,), 'STATISTICS', gone=(27, 46, 47), gone_animations=(1,)),
    437: Menu((5,), (), 'TUTORIAL SELECT', gone=(44, 60, 61), gone_animations=(2,), line=(169, 200)),
    454: Menu((10, 14), (2,), 'RIVAL', gone=(57, 200, 201), gone_animations=(7, 34)),
    455: Menu((21,), (), 'CLASS SELECT', gone=(70, 71, 72, 73, 76, 157, 158, 65, 66), gone_animations=(25,), line=(150, 234), lines=True),
    457: Menu((14,), (), 'COURSE SELECT', gone=(43, 44, 45, 46, 60, 282, 283), gone_animations=(31,), line=None, lines=True),
    304: Menu((5, 6), (), 'EMPRESS PLACE', gone=(61, 62, 63, 64, 66), gone_animations=(12,), line=None, lines=True),
}


BACKS = {193: (3,), 294: (0,)}                           # animations that are a backdrop alone


class Parts:
    """The arcade's pictures that several screens share, taken apart once."""
    def __init__(self, arcades, tools):
        self.arcades, self.tools, self.kept = arcades, tools, {}

    def __getitem__(self, name):
        if name not in self.kept:
            arcade = self.kept[name] = self.arcades(name)
            self.tools.halved(arcade, *SOFT.get(name, ()))
            for soft in SOFT.get(name, ()):
                arcade.sprites[soft].alone = arcade.sprites[soft].image.width >= 320
            if name == 'mode':
                self.tools.unlabelled(arcade.sprites['TIME_REMAIN1'].image)
        return self.kept[name]


# What the pictures are. button: {number: its text, '' for none}, with the white shape that flashes over them; light: the
# glow around the chosen one; lit: orange that is yellow in the arcade; own: colours that mean something, left alone; wiped: {number: a
# column to fill with, the places with EMPRESS's flourishes}; top, bottom: bars of the frame that stay where they
# are; card: what holds a course's difficulty, {number: colour}, chosen: a chart's when it is chosen; the shape for both is 36
# or the card's before the first; heading: {number: the screen's name}, with its shape; printed: the same where the game
# draws it; name: the big one beside the buttons and its white shape after it; player: {number: the
# arcade's plate, how bright} and their white shapes; pills: the options' names; back: {number: (folder, picture)};
# course: {number: (the arcade's picture of its name, which)}, after a small one its white shape: only for SIRIUS as a PS2 game,
# which has the arcade's courses; else EMPRESS's name in the arcade's letters
@dataclass
class Art:
    button: dict = ()
    flash: tuple = ()
    light: tuple = ()
    name: dict = ()
    player: dict = ()
    player_flash: tuple = ()
    pills: range = ()
    back: dict = ()
    none: tuple = ()
    tab: dict = ()
    taken: dict = ()
    top: tuple = ()
    bottom: tuple = ()
    heading: dict = ()
    lit: tuple = ()
    own: tuple = ()
    wiped: dict = ()
    card: dict = ()
    printed: dict = ()
    chosen: dict = ()
    course: dict = ()
    kept: tuple = ()                                    # sheets whose colours stay


def players(first):
    """EMPRESS's six plates in the order of most containers: absent 1, 2, DOUBLE PLAY twice, 1, 2 and the shapes."""
    n = first
    return dict(player={n: ('PLAYER01', .45), n + 1: ('PLAYER02', .45), n + 2: ('PLAYER01_DP', 1), n + 3: (None, 1), n + 4: ('PLAYER01', 1),
                        n + 6: ('PLAYER02', 1)}, player_flash=(n + 5, n + 7))


GREEN = .4                                              # a button in this hue: the player's own courses


def modes(first):
    return {first + i: ('expert', 'COUR_' + side) for i, side in enumerate(('2P', 'DP', 'SP'))}


def ranking(word):
    return lambda parts, tools, own: ranking_page(word, parts, own)


BLUEPRINT, CLEAR, DARK = ('tu_total', 'LO_BG'), ('result', 'CLEARBG'), ('mode', '2_BG_BLACK')
# the ten expert courses in their order (offdisc/launcher/courses.h): the names beside the buttons and those in them (white)
COURSES_457 = {**{n: ('CO_%02d', i) for i, n in enumerate((53, 51, 58, 48, 52, 55, 50, 49, 59, 54), 1)},
               **{n: ('IN_IR%02dX', i) for i, n in enumerate((216, 210, 226, 161, 213, 223, 207, 164, 229, 219), 1)}}
EMPRESS_COURSES = 'FINE TUNE', 'EURO & RAVE', 'GRACE', 'HARDCORE STANCE', 'SELECTION', 'TRANCE', 'TECHNO BURNING', 'CRY-MAX EMPRESS', 'V.A.', 'EMPRESS'
HEARTS_455, HEARTS_457 = range(108, 112), range(232, 238)             # in the corners of EMPRESS's buttons
GALLERY, SETUP = 199, 309
ART = {
    196: Art(button={19: ''}, flash=(20,), light=(9,), none=(15, 16)),
    307: Art(button={13: 'MUSIC RECORDS', 14: '', 16: 'STATISTICS'}, flash=(15,), light=(9,), none=(17, 18, 19, 20, 38),
             name={23: 'MUSIC RECORDS', 25: 'STATISTICS'}),
    437: Art(button={28: '', 29: '', 30: '', 31: ''}, flash=(27,), light=(21,), player={22: ('PLAYER02', 1), 24: ('PLAYER01', 1)},
             player_flash=(23, 25), back={0: DARK, 1: BLUEPRINT}, none=(7, 18, 20, 26),
             taken={39: ('tu_total', 'TUB_01'), 41: ('tu_total', 'TUB_02'), 38: ('tu_total', 'TUB_03'), 40: ('tu_total', 'TUB_04'),
                    48: ('tu_total', 'TUB_01'), 49: ('tu_total', 'TUB_02'), 50: ('tu_total', 'TUB_03'), 51: ('tu_total', 'TUB_04')}),
    454: Art(button={28: 'EDIT ARCADE RIVAL LIST', 29: 'RENAME', 30: 'EDIT RIVAL LIST', 31: ''}, flash=(32,), light=(20,), none=(34, 35, 132), own=(*range(40, 49), *range(82, 98)), lit=(25, 65, 202),
             name={53: 'EDIT ARCADE RIVAL LIST', 55: 'EDIT RIVAL LIST', 60: 'RENAME'}),
    455: Art(button={29: '', 30: '', 31: '', 32: ''}, flash=(28,), light=(11,), none=(3, 8, 10, 25, 26, 27, 78, 79, *HEARTS_455), back={0: BLUEPRINT}, taken=modes(67),
             pills=range(114, 151), **players(17)),
    457: Art(button={19: '', 20: GREEN}, flash=(18,), light=(17,), none=(8, 13, 16, 29, 43, 44, 45, 46, 60, 108, 109, *HEARTS_457), card={5: (255, 60, 70), 6: (255, 170, 40), 7: (60, 120, 255)}, back={0: DARK, 1: BLUEPRINT},
             course=COURSES_457, taken=modes(40),
             pills=range(239, 276), lit=(), tab={34: 'ANOTHER', 36: 'HYPER', 38: 'NORMAL'}, **players(21)),
    29: Art(back={0: CLEAR}, none=(9, 16), heading={19: 'CLASS', 21: 'BEGINNER', 23: 'STANDARD', 25: 'HAZARD', 27: 'EXPERT', 29: 'FREE', 31: 'DJ LEVEL'}),
    30: Art(none=(39, 40, 41, 42, 43)),
    GALLERY: Art(),
    192: Art(back={0: lambda parts, tools, own: portrait(parts, own), 59: lambda parts, tools, own: portrait(parts, own)}, lit=(30,)),
    193: Art(top=(42,), bottom=(74,), printed={84: 'VIBRATION SETTINGS', 86: 'CONTROLLER SETUP', 88: 'DISPLAY SETTINGS', 90: 'MOVIE SETTINGS',
             92: 'EXTRA SETTINGS', 94: 'SOUND SETTINGS', 96: 'GAME LEVEL', 98: 'OPTIONS'}, lit=(45, *range(101, 107), *range(169, 248), 304), none=(112,)),
    194: Art(back={n: ranking('CLASS RANKING' if n < 2 else 'INTERNET RANKING') for n in range(8)}),
    294: Art(bottom=(26,), top=(32,), none=(28, 323)),
    295: Art(lit=(14, 26)),
    296: Art(button={3: GREEN}, flash=(4,), top=(9,), bottom=(5,), none=(27, 218, 230), own=(6,), wiped={1: (240, (0, 6, 200, 44), (440, 6, 640, 44))}, heading={25: 'ORIGINAL COURSE SETTING'}, **players(11)),
    304: Art(tab={55: 'ANOTHER', 57: 'HYPER', 59: 'NORMAL'}, back={0: DARK, 1: BLUEPRINT, 2: CLEAR, 3: CLEAR, 4: CLEAR},
             none=(22, 31, 39, 50, 61, 62, 63, 64, 66, 70, 71), chosen={35: 'ANOTHER', 37: 'HYPER', 38: 'NORMAL'}, wiped={128: (4, (0, 0, 263, 26), (377, 0, 640, 26))}, pills=range(130, 167), player={**players(41)['player'], 47: ('PLAYER02', 1), 48: ('PLAYER01', 1)},
             player_flash=(46, 49)),
    305: Art(top=(22,), heading={26: 'MUSIC RECORDS'}, back={0: BLUEPRINT}, light=(19,), none=(16,)),
    306: Art(back={0: lambda parts, tools, own: panels(parts, own)}, heading={264: 'STATISTICS'}),
    SETUP: Art(pills=range(95, 108),
             heading={88: 'NAME ENTRY', 90: 'CONTROLLER SETUP', 92: 'SCREEN SETTING'}),
    sirius_customize.SCREEN: Art(back={2: BLUEPRINT}, top=(48,), bottom=(47,), heading={56: 'CUSTOMIZE'}, lit=(49, 50, 51, 112, 113, 158, 159),
                                kept=sirius_customize.CHOICES),
    451: Art(top=(3,), back={0: BLUEPRINT}, name={17: 'STANDARD - DOUBLE PLAY -', 21: 'STANDARD - SINGLE PLAY -'},
             course={n: ('IN_IR%02d', i) for i, n in enumerate((33, 27, 39, 19, 29, 37, 25, 23, 41, 35), 1)}),
}



def fitted(image, size, zoom=1.):
    """An image in the middle of a size, made smaller where it is too large."""
    from PIL import Image
    zoom = min(zoom, size[0] / image.width, size[1] / image.height)
    if zoom != 1:
        image = image.resize((max(1, round(image.width * zoom)), max(1, round(image.height * zoom))), Image.LANCZOS)
    out = Image.new('RGBA', size)
    out.paste(image, ((size[0] - image.width) // 2, (size[1] - image.height) // 2))
    return out


def white(image):
    """An image's shape, for the flash over it."""
    from PIL import Image
    out = Image.new('RGBA', image.size, (255, 255, 255, 0))
    out.putalpha(image.getchannel('A'))
    return out


def button(size, word, small, parts, tools):
    """The arcade's button, black between two blue edges, its corners 4 px inside EMPRESS's."""
    from PIL import Image
    from sirius_screens import glass
    out = Image.new('RGBA', size)
    out.paste(glass(tools.framed(parts['mode'].image('MINI_WAKU1'), (size[0] - 8, size[1] - 10))), (4, 5))
    if word == GREEN:
        return tools.hued(out, GREEN)
    if word:
        out.alpha_composite(fitted(small(word), (size[0] - 30, size[1] - 16)), (15, 8))
    return out


def glow(size, colour):
    """Light around a button, over black: the game adds it."""
    from PIL import Image, ImageDraw, ImageFilter
    line = Image.new('L', size)
    ImageDraw.Draw(line).rectangle((9, 9, size[0] - 10, size[1] - 10), outline=255, width=2)
    around = line.filter(ImageFilter.GaussianBlur(3.5)).point(lambda v: min(255, v * 4))
    out = Image.new('RGB', size)
    out.paste(colour, (0, 0), around)
    out.paste((190, 236, 255), (0, 0), line)
    return out.convert('RGBA')


def card(size, colour):
    """A plate from its colour to black, with a light edge."""
    from PIL import Image, ImageDraw
    out = Image.new('RGBA', size)
    box = size[0] // 12, 4, size[0] - size[0] // 12, size[1] * 21 // 25
    draw = ImageDraw.Draw(out)
    for y in range(box[1], box[3]):
        part = 1 - .8 * (y - box[1]) / (box[3] - box[1])
        draw.line((box[0], y, box[2], y), tuple(int(c * part) for c in colour) + (255,))
    draw.rectangle(box, outline=(225, 240, 255, 255), width=2)
    return out


def chosen(size, word, parts, tools):
    """A chart's plate with the arcade's DECIDE? under it."""
    plate, mark = (tools.narrow(parts['mselect'].image('DIF_BAR_' + word)), parts['mselect'].image('DIF_BAR_DECIDE'))
    out = fitted(plate.resize((plate.width * 9 // 8, plate.height * 9 // 8)), size)
    mark = mark.resize((size[0], max(1, mark.height * size[0] // mark.width))) if mark.width > size[0] else mark
    out.alpha_composite(mark, ((size[0] - mark.width) // 2, max(0, size[1] - mark.height)))
    return out


def bar(size, name, parts, tab=False):
    """A bar of the arcade's frame at the top (with the box for OK and EXIT) or the bottom of a picture."""
    from PIL import Image
    image = parts['mode'].image(name)
    image = image.resize((640, image.height)) if image.width != 640 else image
    out = Image.new('RGBA', (640, max(size[1], 56) if tab else size[1]))
    if tab:
        out.paste(image, (0, 0))
        box = parts['mode'].image('TIME_REMAIN1')
        out.alpha_composite(box, (357, 28))
    else:
        out.paste(image.crop((0, max(0, image.height - out.height), 640, image.height)), (0, max(0, out.height - image.height)))
    return out


def blueprint(size, parts, light=1.):
    from PIL import Image
    image = parts['tu_total'].image('LO_BG').convert('RGB').resize(size, Image.BICUBIC)
    return image.point(lambda v: int(v * light)).convert('RGBA')


def framed_page(parts, word, light=1.):
    """A whole picture with the arcade's frame and a name in it."""
    out = blueprint((640, 480), parts, light)
    out.alpha_composite(bar((640, 56), 'IN_FRAME1', parts, True))
    low = bar((640, 50), 'IN_FRAME2', parts)
    out.alpha_composite(low, (0, 430))
    name = L.heading(word)
    out.alpha_composite(name, (HEADING_AT[0], HEADING_AT[1] - name.height // 2))
    return out


def ranking_page(word, parts, own):
    """The pages with a password for the ranking of the time: EMPRESS's line at the bottom stays."""
    from PIL import Image
    out = framed_page(parts, word, .55)
    robot = parts['tu_total'].image('LO_CHARA')
    robot.putalpha(robot.getchannel('A').point(lambda v: v * 3 // 5))
    out.alpha_composite(robot.crop((0, 0, 640, 374)), (0, 56))
    line = own.crop((150, 440, 490, 470)).convert('L').point(lambda v: 255 - v)
    out.paste((255, 255, 255), (150, 402), line)
    return out


def portrait(parts, own):
    """HOW TO PLAY's pictures: the arcade's robot before its blueprint."""
    from PIL import Image
    robot = parts['tu_total'].image('LO_CHARA').crop((90, 0, 640, 480))
    robot = robot.resize((robot.width * own.width // 430, robot.height * own.width // 430), Image.LANCZOS)
    out = blueprint(own.size, parts, .8)
    out.alpha_composite(robot.crop((0, 0, own.width, min(robot.height, own.height))), (0, max(0, min(own.height - robot.height, own.height // 4))))
    return out


def panels(parts, own):
    """Statistics: EMPRESS's panels are drawn into its backdrop: where it is darker than around them, the arcade's gets dark."""
    from PIL import Image, ImageFilter
    grey = own.convert('L')
    around = grey.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(14))
    import numpy as np
    dark = np.clip(np.asarray(grey, float) / np.maximum(np.asarray(around, float), 1), .3, 1)[:, :, None]
    page = np.asarray(framed_page(parts, ' ', .7).convert('RGB'), float)
    dark[:58] = dark[428:] = 1
    return Image.fromarray((page * dark).astype(np.uint8)).convert('RGBA')


def wiped(image, source, places, tools):
    image = image.copy()
    for left, top, right, end in places:
        image.paste(image.crop((source, top, source + 1, end)).resize((right - left, end - top)), (left, top))
    return tools.bluer(image)


def violet(colours):
    """EMPRESS PLACE's purple as blue."""
    import colorsys
    out = colours.copy()
    for i, (r, g, b, _) in enumerate(colours.tolist()):
        h, s, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
        if .66 < h < .9 and s > .08:
            out[i, :3] = [round(255 * c) for c in colorsys.hsv_to_rgb(.58, s, v)]
    return out


PRINTED_AT = 13, 8                                      # where the game draws the top left of a heading of its own


def printed(word):
    """A heading for the game's drawing, as wide as it is: letters to add to the screen, the shape to take away from it first."""
    from PIL import Image
    name = L.heading(word)
    at = HEADING_AT[0] - PRINTED_AT[0], HEADING_AT[1] - PRINTED_AT[1] - name.height // 2
    size = at[0] + name.width, at[1] + name.height
    letters, shape = Image.new('RGBA', size, (0, 0, 0, 255)), Image.new('RGBA', size, (0, 0, 0, 255))
    letters.alpha_composite(name, at)
    shape.paste((255, 255, 255, 255), (at[0], at[1], at[0] + name.width, at[1] + name.height), name.getchannel('A'))
    return letters, shape


def gallery(data, parts, tools):
    """Container 199, whose last sheet the game brings: the pictures in it keep their colours."""
    from PIL import Image
    back, top, none = blueprint((640, 480), parts, .6), bar((640, 64), 'IN_FRAME1', parts, True), Image.new('RGBA', (109, 46), (0, 0, 0, 255))
    name = L.heading('GALLERY')                         # on the bar: the place of EMPRESS's is too narrow
    top.alpha_composite(name, (HEADING_AT[0], HEADING_AT[1] - name.height // 2))
    return tools.N.repainted(data, tools.blue, {0: back, 8: bar((640, 90), 'IN_FRAME2', parts), 9: top,
                                                11: none, 12: none}, range(3))


def entitled(native, words):
    """Headings as pictures of their own, on the frame's bar; the shapes under them are part of ours."""
    S, number = native.sprites, number_of(native)
    for n, word in words.items():
        S[n].image, S[n + 1].image = L.heading(word), empty((8, 8))
    for a in native.animations:
        for r in a.records:
            if number(r) in words and r.kind == SPRITE:
                r.pivot, r.blend = (0, r.what.image.height // 2), 0
                r.keys[2] = [(t, v & 255) for t, v in r.keys[2]]
                r.keys[0] = [(t, HEADING_AT[0] + min(0, x - place(r)[0]), HEADING_AT[1], z) for t, x, _, z in r.keys[0]]


def painted(native, parts, tools, art, ps2=False):
    """The pictures of a container by their kinds."""
    from sirius_screens import LIGHT, lettered, mode_name, yellow
    S, mode = native.sprites, parts['mode']
    colours = L.gradient(mode.image('STANDARD_B'))
    name = lambda size: lambda word: mode_name(mode, word, size, colours)
    for n, word in dict(art.button).items():
        S[n].image = button(S[n].size, word, name('S'), parts, tools)
    for n in art.flash:
        S[n].image = white(button(S[n].size, '', None, parts, tools))
    tools.see_through(native, dict(art.button), art.flash)
    for n in art.light:
        S[n].image = glow(S[n].size, LIGHT)
    courses = dict(art.course)
    names = {**dict(art.name), **({} if ps2 else {n: EMPRESS_COURSES[i - 1] for n, (picture, i) in courses.items() if not picture.endswith('X')})}
    for n, word in names.items():
        S[n].image = fitted(name('B')(word), S[n].size, .9)
        if n + 1 not in names and n + 1 < len(S) and S[n + 1].size[1] == S[n].size[1]:
            S[n + 1].image = white(S[n].image)
    for n, (picture, which) in courses.items() if ps2 else ():
        S[n].image = parts['expert'].image(picture % which)
        if picture.startswith('IN'):
            S[n + 1].image = white(S[n].image)
    for n, (plate, light) in dict(art.player).items():
        image = parts['mselect'].image(plate or 'PLAYER02')
        if not plate:                                   # DOUBLE PLAY's right one has no name
            image.paste(image.crop((138, 14, 139, 30)).resize((90, 16)), (140, 14))
        S[n].image = fitted(tools.shaded(image, light), S[n].size)
    for n in art.player_flash:
        S[n].image = white(fitted(parts['mselect'].image('PLAYER01'), S[n].size))
    for n in art.pills:
        S[n].image = tools.bluer(native.image(n), lettered)
    for n, word in dict(art.tab).items():
        S[n].image = fitted(tools.narrow(parts['mselect'].image('DIF_BAR_' + word)), S[n].size)
        S[n + 1].image = white(S[n].image)
    for n, (folder, picture) in dict(art.taken).items():
        S[n].image = fitted(parts[folder].image(picture), S[n].size)
    for n, what in dict(art.back).items():
        image = what(parts, tools, native.image(n)) if callable(what) else parts[what[0]].image(what[1])
        S[n].image, S[n].alone = image.convert('RGB').resize(S[n].size).convert('RGBA'), True
    for n in art.top:
        S[n].image = bar(S[n].size, 'IN_FRAME1', parts, True)
    for n in art.bottom:
        S[n].image = bar(S[n].size, 'IN_FRAME2', parts)
    for n in art.lit:
        S[n].image = tools.bluer(native.image(n), yellow)
    for n, colour in dict(art.card).items():
        S[n].image = card(S[n].size, colour)
        S[min(art.card) - 1].image = white(S[n].image)
    for n, word in dict(art.chosen).items():
        S[n].image = chosen(S[n].size, word, parts, tools)
        S[36].image = white(S[n].image)
    for n in art.own:
        S[n].image = native.image(n)
    for n, (source, *places) in dict(art.wiped).items():
        S[n].image = wiped(native.image(n), source, places, tools)
    entitled(native, dict(art.heading))
    for n, word in dict(art.printed).items():
        S[n].image, S[n + 1].image = printed(word)
    for n in art.none:
        S[n].image = empty(S[n].size)


def empty(size):
    from PIL import Image
    return Image.new('RGBA', size)


def number_of(native):
    sprites, animations = ({id(x): n for n, x in enumerate(xs)} for xs in (native.sprites, native.animations))
    return lambda r: sprites.get(id(r.what)) if r.kind == SPRITE else animations.get(id(r.what)) if r.kind == ANIMATION else None


def place(record):
    return record.keys[0][-1][1:3] if record.keys[0] else (0, 0)


def sky(parts, length_of):
    """The arcade's stars, their map and its clouds, as behind mode select."""
    title, mode = parts['title'], parts['mode']
    length_of.length = title.animations['TITLE_TAIKI'].length
    return title.taken('TITLE_TAIKI', *SKY) + [replace(r, end=length_of.length) for r in mode.animations['X_BG'].records]


def menu(native, parts, tools, look):
    from sirius_screens import streak
    arcade, number, A, S = parts['mode'], number_of(native), native.animations, native.sprites
    frame = [r for r in arcade.animations['MODE_FRAME'].records if r.kind != CALLBACK and arcade.named(r) not in OWN_NAME]
    name = tools.N.Sprite(L.heading(look.heading))
    title = [tools.still(name, HEADING_AT[0], HEADING_AT[1], 15, 180, pivot=(0, name.image.height // 2),
                         alpha=((15, 0), (23, 100)))]
    for n in look.main:
        kept, bar = [], None
        for r in A[n].records:
            (x, y), what = place(r), number(r)
            size = S[what].size if r.kind == SPRITE else (0, 0)
            if bar is None and size[0] >= WIDE and size[1] < 480:
                bar = len(kept)
            if r.kind == SPRITE and (what in look.gone or size[0] >= WIDE or y < 45 and x < 160 or size == LABEL and not look.lines or x > 600 and y < 90 and size[0] > 40) or \
                    r.kind == ANIMATION and what in look.gone_animations:
                continue
            if r.kind == SPRITE and x > 440 and y < 112 and size[0] < 60 and size[1] < 30:
                r = r.moved(-34, OK_AT - (104 if y > 90 else 47))
            elif not look.lines and r.kind == SPRITE and x < 160 and y < 80:
                r = r.moved(*HINT_AT)
            kept.append(r)
        over = title + frame
        if look.lines:                                  # a wheel below the frame, as in EMPRESS; the mode's name above OK and EXIT
            kept = [r.moved(0, MODE_UP) if r.kind == CALLBACK and place(r)[0] == 509 and place(r)[1] < 60 else r for r in kept]
            records = kept[:bar] + over + kept[bar:]
        else:
            records = [r for r in kept if r.kind == CALLBACK] + [r for r in kept if r.kind != CALLBACK] + \
                arcade.taken('MODE_IN', 'INFORMATION') + over
        A[n].records = records + (streak(arcade, tools.still, *look.line) if look.line else [])
    for n in look.back:
        A[n].records = sky(parts, A[n])
    for n in look.gone_animations:                      # courses.h, courses.c: the row of a course that is not there
        A[n].records = []


def finished(native, before, tools, first=None, kept=()):
    from sirius_screens import trimmed, without_rose
    without_rose(native, lambda colours: tools.blue(first(colours) if first else colours), kept)
    trimmed(native, before)


# CLASS MODE's results: a picture for each rank, SP then DP, and one for a failed course; how many stages it lists
CLASS_RESULTS = {**{n: ('CLEARBG', 4) for n in range(31, 49)}, 49: ('FAILEDBG', 4), **{n: ('CLEARBG', 3) for n in range(50, 66)}, 66: ('FAILEDBG', 3)}
STAGE_BOX, STAGE_STEP, COMBO_BOX = (17, 110, 210, 137), 32, (18, 0, 210, 25)        # EMPRESS's, that the numbers go in
STAGE_WORDS, RATE_WORDS, SECOND_PLAYER = (17, 95, 210, 109), ((24, 47, 88, 74), (186, 47, 205, 74)), 412


def class_result(own, backdrop, stages, tools):
    """The arcade's backdrop with what EMPRESS's picture says about the numbers, but for its characters."""
    from PIL import Image, ImageChops, ImageFilter
    out, combo = Image.eval(backdrop, lambda v: v * 3 // 4).convert('RGB'), STAGE_BOX[1] + STAGE_STEP * stages
    boxes = [tuple(v + STAGE_STEP * k * (i % 2) for i, v in enumerate(STAGE_BOX)) for k in range(stages)]
    boxes.append((COMBO_BOX[0], combo + COMBO_BOX[1], COMBO_BOX[2], combo + COMBO_BOX[3]))
    words = STAGE_WORDS, *((left, combo + top, right, combo + bottom) for left, top, right, bottom in RATE_WORDS)
    own = tools.bluer(own).convert('RGB')
    for right in (0, SECOND_PLAYER)[:stages - 2]:
        for box in boxes:
            out.paste(own.crop(box), (box[0] + right, box[1]))
        for box in words:
            part = own.crop(box)
            shape = ImageChops.lighter(ImageChops.lighter(*part.split()[:2]), part.split()[2]).point(lambda v: min(255, max(0, v - 130) * 3))
            at = box[0] + right, box[1]
            out.paste((0, 0, 0), at, shape.filter(ImageFilter.MaxFilter(3)))
            out.paste(part, at, shape)
    return out.convert('RGBA')


def class_results(originals, parts, tools):
    """The pictures say the same but for the characters, so one is made for each kind."""
    known, out = {}, {}
    for n, kind in CLASS_RESULTS.items():
        if kind not in known:
            native = tools.N.Native(originals[n])
            if len(native.sprites) != 1 or native.sprites[0].size != (640, 480):
                raise ValueError('unknown class result')
            native.sprites[0].image = class_result(native.image(0), parts['result'].image(kind[0]), kind[1], tools)
            known[kind] = native.packed()
        out[n] = known[kind]
    return out


def made(originals, arcades, tools):
    """{container: its bytes, or what went wrong}; those with courses also for SIRIUS as a PS2 game."""
    parts, out = Parts(arcades, tools), {}
    for n, art, ps2 in [(n, art, False) for n, art in ART.items()] + [(n, art, True) for n, art in ART.items() if art.course]:
        try:
            if n == GALLERY:
                out[n] = gallery(originals[n], parts, tools)
                continue
            native = tools.N.Native(originals[n])
            before = native.used()
            if n in MENUS:
                menu(native, parts, tools, MENUS[n])
            for a in BACKS.get(n, ()):
                native.animations[a].records = sky(parts, native.animations[a])
            painted(native, parts, tools, art, ps2)
            if n == SETUP:
                sirius_setup.changed(native, parts, tools)
            if n == sirius_customize.SCREEN:
                sirius_customize.changed(native, parts, tools)
            finished(native, before, tools, violet if n == 304 else None, art.kept)
            out[tools.PS2 % n if ps2 else n] = native.packed()
        except tools.FAILURES as e:
            out.setdefault(n, e)
    try:
        out.update(class_results(originals, parts, tools))
    except tools.FAILURES as e:
        out.update(dict.fromkeys(CLASS_RESULTS, e))
    return out
