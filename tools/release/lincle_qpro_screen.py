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
DOES = (*(what + ' X' + times for what in ('DELLAR', 'EXPERIENCE') for times in ('1.1', '1.5', '3')),        # a treasure's levels (kingdom.c)
        'DJ LEVEL -1', 'ANY DJ LEVEL', 'DJ LEVEL -1', 'DJ LEVEL -2', 'ANY DJ LEVEL')        # an amulet's with the crests of the bosses it is for
GOODS = 'FRAME', 'LANE COVER', 'TURNTABLE', 'EXPLOSION', 'MUSIC', 'VOICE', 'NOTES', 'FULL COMBO'          # CUSTOMIZE's categories in its order
OR = 'OR DEFEAT', 'OR FULL COMBO DRIVE ME CRAZY', 'OR FULL COMBO SA.YO.NA.RA.'       # how a frame and a voice are won, too (prizes.c)
WORDS = ('HEAD', 'HAIR', 'FACE', 'HAND', 'BODY', 'ITEMS', *GOODS, *'0123456789', *('STEP UP - ' + month for month in MONTHS), 'STEP UP - GOAL', 'PRICE', 'OWNED', 'EQUIPPED', 'PLAYER',
         'NEW SONG!', 'NOT ENOUGH DELLAR', 'BUY THIS ITEM?', 'DEFEAT', *('PLAY ' + song for song in SONGS), 'REQUIRES LEVEL', 'NECKLACE', 'RING', 'AMULET', *DOES)
ICONS = [name + '%02d' % level for name, levels in (('i_nec', 3), ('i_ring', 3), ('i_trz', 5)) for level in range(1, levels + 1)]
CELL, EDGE = (66, 58), 2
SUBTITLE, ARROW = 'waku_top_kazari02', 'yaji_yellow2'     # the small mark of the line under the arcade's title, which is not here; of its class select's hints
MARK = 1, 1, 8, 8                                       # the E of what one wears, in the pictures of the treasures
CHAIN = (7, 4), (6, 5), (5, 5), (4, 6), (4, 7)            # the part of the necklace's chain behind it
SLOT, CHOSEN = ((10, 30, 38, 200), (70, 120, 130, 255)), ((40, 80, 90, 220), (255, 170, 80, 255))      # a place in the list: its ground, its edge


def small(pictures, kind, frame):
    """A part as large as it fits into its place in the list."""
    from PIL import Image, ImageOps
    from lincle_qpro import drawn
    image = drawn(pictures, frame, 3.)
    image = image.crop(image.getbbox() or (0, 0, 1, 1))
    return ImageOps.pad(image, SMALL, Image.Resampling.LANCZOS, (0, 0, 0, 0)) if image.width > 1 else Image.new('RGBA', SMALL)


def unmarked(image, chain):
    """A treasure without its E. The ring and the amulet are the same on both sides; the chain goes on as it does beside it."""
    image = image.copy()
    for y in range(MARK[1], MARK[3]):
        for x in range(MARK[0], MARK[2]):
            image.putpixel((x, y), (0, 0, 0, 0) if chain else image.getpixel((image.width - 1 - x, y)))
    for n, at in enumerate(CHAIN if chain else ()):
        image.putpixel(at, image.getpixel((8, 3) if n < 2 else (3, 8)))
    return image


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


def made(mould, arts, parts, goods=()):
    """mould: CUSTOMIZE's container, of EMPRESS; arts: lincle_screens.Arts; parts: `small` of each place, None = there is none; goods: small
    pictures of CUSTOMIZE's choices (lincle_shop.py)."""
    from PIL import Image, ImageOps
    import native_anim as N
    from lincle_kingdom import BOSSES
    from lincle_screens import CourseLetters
    home = arts.home()
    native = N.Native(mould)
    pill = home.pill(native, *BUTTONS)
    ground = home.ground(('DELLAR', 'SHOP'), RIGHT, hints=False, info=False, without=(SUBTITLE,))
    ground.insert(0, M.still(Sprite(home.window(LEFT)), *LEFT[:2], 6, LONG, M.NORMAL, ((6, 100 << 8), (18, 100))))
    letters = CourseLetters(arts('expert'))
    nothing = Image.new('RGBA', (2, 2))
    native.sprites = [Sprite(image or nothing, alone='parts %d' % (n // 20)) for n, image in enumerate(parts)]
    native.sprites += [Sprite(spaced(letters, word), alone='words') for word in WORDS]
    treasures = [arts('boss_phase1').image(name).convert('RGBA') for name in ICONS]
    native.sprites += [Sprite(icon(image), alone='words') for image in (*(unmarked(t, name.startswith('i_nec')) for t, name in zip(treasures, ICONS)), *treasures)]
    native.sprites += [Sprite(slot(*colours), alone='words') for colours in (SLOT, CHOSEN)]
    native.sprites += [Sprite(spaced(letters, word), alone='words') for word in OR]
    bosses, arrow = arts('boss_select'), arts('dan_select').image(ARROW).convert('RGBA')
    crests = [bosses.image('c_%s_mini_n' % name).convert('RGBA') for name in BOSSES]
    native.sprites += [Sprite(image, alone='words') for image in (*(bosses.image('n_%s_n' % name if name != BOSSES[-1] else 'n_' + name) for name in BOSSES),
                                                                 *(crest.resize([v // 2 for v in crest.size], Image.LANCZOS) for crest in crests), ImageOps.mirror(arrow), arrow,
                                                                 spaced(letters, '-1'))]
    native.sprites += [Sprite(image, alone='goods %d' % (n // 40)) for n, image in enumerate(goods)]
    native.animations = [Animation([pill, *ground], LONG)]
    return native.packed()
