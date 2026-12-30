"""The screen on which a player dresses the Qpro (offdisc/qpro_screen.c), inside CUSTOMIZE. The arcade has none, that was done on its
web site: this one is made of its class select's frame as the home version's other screens, with small pictures of the parts and
words in the letters that the arcade has for the names of players' own courses. The sprites' numbers are qpro_screen.c's."""
import sirius_menus as M
from native_anim import Animation, Sprite
from sirius_screens import LONG

FILE = 'qproscreen.if'
SMALL = 56, 50                                          # a part in the list
LEFT, RIGHT = (20, 60, 218, 452), (228, 60, 622, 452)   # the windows: the figure, the parts
BUTTONS = 170, 169                                      # CUSTOMIZE's circle and cross
MONTHS = 'JANUARY FEBRUARY MARCH APRIL MAY JUNE JULY AUGUST SEPTEMBER OCTOBER NOVEMBER DECEMBER'.split()        # STEP UP's rows of prizes
WORDS = ('HEAD', 'HAIR', 'FACE', 'HAND', 'BODY', *'0123456789', 'STEP UP', *MONTHS, 'GOAL', 'KINGDOM BOSS', 'PRICE', 'YOURS', 'WORN', 'PLAYER', 'NEW SONG')
CELL, EDGE = (66, 58), 2
SLOT, CHOSEN = ((10, 30, 38, 200), (70, 120, 130, 255)), ((40, 80, 90, 220), (255, 170, 80, 255))      # a place in the list: its ground, its edge


def small(pictures, kind, frame):
    """A part as large as it fits into its place in the list."""
    from PIL import Image, ImageOps
    from lincle_qpro import drawn
    image = drawn(pictures, frame, 3.)
    image = image.crop(image.getbbox() or (0, 0, 1, 1))
    return ImageOps.pad(image, SMALL, Image.Resampling.LANCZOS, (0, 0, 0, 0)) if image.width > 1 else Image.new('RGBA', SMALL)


def slot(ground, edge):
    from PIL import Image
    out = Image.new('RGBA', CELL, edge)
    out.paste(ground, (EDGE, EDGE, CELL[0] - EDGE, CELL[1] - EDGE))
    return out


def spaced(letters, words):
    """The arcade's letters have no space."""
    from PIL import Image
    images = [letters.written(word) for word in words.split()]
    out = Image.new('RGBA', (sum(i.width for i in images) + 8 * (len(images) - 1), images[0].height))
    x = 0
    for image in images:
        out.paste(image, (x, 0))
        x += image.width + 8
    return out


def sign(arts):
    """On CUSTOMIZE, black as the arcade's hints: EFFECT for the Qpro."""
    from PIL import Image
    from lincle_screens import CourseLetters
    from resort_home import bar
    word = spaced(CourseLetters(arts('expert')), 'EFFECT - QPRO')
    word = word.resize((word.width * 14 // word.height, 14), Image.Resampling.LANCZOS)
    out = bar((word.width + 16, 20))
    out.alpha_composite(word, (8, 3))
    return out


def made(mould, arts, parts):
    """mould: CUSTOMIZE's container, of EMPRESS; arts: lincle_screens.Arts; parts: `small` of each place, None = there is none."""
    from PIL import Image
    import native_anim as N
    from lincle_screens import CourseLetters
    home = arts.home()
    native = N.Native(mould)
    pill = home.pill(native, *BUTTONS)
    ground = home.ground(('QPRO',), RIGHT, hints=False, info=False)
    ground.insert(0, M.still(Sprite(home.window(LEFT)), *LEFT[:2], 6, LONG, M.NORMAL, ((6, 100 << 8), (18, 100))))
    letters = CourseLetters(arts('expert'))
    nothing = Image.new('RGBA', (2, 2))
    native.sprites = [Sprite(image or nothing, alone='parts %d' % (n // 20)) for n, image in enumerate(parts)]
    native.sprites += [Sprite(spaced(letters, word), alone='words') for word in WORDS]
    native.sprites += [Sprite(slot(*colours), alone='words') for colours in (SLOT, CHOSEN)]
    native.animations = [Animation([pill, *ground], LONG)]
    return native.packed()
