"""The screen on which a player dresses the Qpro and buys with DELLAR (offdisc/qpro_screen.c, shop.c), inside CUSTOMIZE. The arcade has
none, both were done on its web site: this one is made of its class select's frame as the home version's other screens, with small
pictures of the parts, the kingdom's treasures as its window shows them, and words in the letters that the arcade has for the names
of players' own courses. The sprites' numbers are qpro_screen.c's."""
import sirius_menus as M
from native_anim import Animation, Sprite
from sirius_screens import LONG

FILE = 'qproscreen.if'
SMALL = 56, 50                                          # a part in the list
LEFT, RIGHT = (20, 60, 218, 452), (228, 60, 622, 452)   # the windows: the figure, the parts
BUTTONS = 170, 169                                      # CUSTOMIZE's circle and cross
MONTHS = 'JANUARY FEBRUARY MARCH APRIL MAY JUNE JULY AUGUST SEPTEMBER OCTOBER NOVEMBER DECEMBER'.split()        # STEP UP's rows of prizes
SONGS = 'SNAKE STICK', 'SA.YO.NA.RA. SUPER STAR', 'TRUST -MATERIAL VER-'           # that the shop asks for (shop.c)
DOES = (*(what + ' X ' + times for what in ('KINGDOM DELLAR', 'KINGDOM EXPERIENCE') for times in ('1.1', '1.5', '3')),       # a treasure's levels (kingdom.c)
        'BOSSES 1-4 DJ LEVEL -1', 'BOSSES 1-4 ANY DJ LEVEL', 'BOSSES 5-8 DJ LEVEL -1', 'BOSSES 5-8 DJ LEVEL -2 & 9 -1', 'BOSSES 5-9 ANY DJ LEVEL')
WORDS = ('HEAD', 'HAIR', 'FACE', 'HAND', 'BODY', 'ITEMS', *'0123456789', 'STEP UP', *MONTHS, 'GOAL', 'KINGDOM BOSS', 'PRICE', 'YOURS', 'WORN', 'PLAYER', 'NEW SONG', 'MISSING',
         'PRESS OK TO BUY', 'FIRST BEAT KINGDOM BOSS', *('FIRST PLAY ' + song for song in SONGS), 'FIRST BUY LEVEL', 'NECKLACE', 'RING', 'AMULET', *DOES)
ICONS = [name + '%02d' % level for name, levels in (('i_nec', 3), ('i_ring', 3), ('i_trz', 5)) for level in range(1, levels + 1)]
CELL, EDGE = (66, 58), 2
SLOT, CHOSEN = ((10, 30, 38, 200), (70, 120, 130, 255)), ((40, 80, 90, 220), (255, 170, 80, 255))      # a place in the list: its ground, its edge


def small(pictures, kind, frame):
    """A part as large as it fits into its place in the list."""
    from PIL import Image, ImageOps
    from lincle_qpro import drawn
    image = drawn(pictures, frame, 3.)
    image = image.crop(image.getbbox() or (0, 0, 1, 1))
    return ImageOps.pad(image, SMALL, Image.Resampling.LANCZOS, (0, 0, 0, 0)) if image.width > 1 else Image.new('RGBA', SMALL)


def icon(image):
    """A treasure twice as large, in the middle of such a place."""
    from PIL import Image
    out, image = Image.new('RGBA', SMALL), image.convert('RGBA').resize([2 * v for v in image.size], Image.NEAREST)
    out.paste(image, ((SMALL[0] - image.width) // 2, (SMALL[1] - image.height) // 2))
    return out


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


def made(mould, arts, parts):
    """mould: CUSTOMIZE's container, of EMPRESS; arts: lincle_screens.Arts; parts: `small` of each place, None = there is none."""
    from PIL import Image
    import native_anim as N
    from lincle_screens import CourseLetters
    home = arts.home()
    native = N.Native(mould)
    pill = home.pill(native, *BUTTONS)
    ground = home.ground(('QPRO', 'SHOP'), RIGHT, hints=False, info=False)
    ground.insert(0, M.still(Sprite(home.window(LEFT)), *LEFT[:2], 6, LONG, M.NORMAL, ((6, 100 << 8), (18, 100))))
    letters = CourseLetters(arts('expert'))
    nothing = Image.new('RGBA', (2, 2))
    native.sprites = [Sprite(image or nothing, alone='parts %d' % (n // 20)) for n, image in enumerate(parts)]
    native.sprites += [Sprite(spaced(letters, word), alone='words') for word in WORDS]
    treasures = arts('boss_phase1')
    native.sprites += [Sprite(icon(treasures.image(name)), alone='words') for name in ICONS]
    native.sprites += [Sprite(slot(*colours), alone='words') for colours in (SLOT, CHOSEN)]
    native.animations = [Animation([pill, *ground], LONG)]
    return native.packed()
