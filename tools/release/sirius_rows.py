"""COURSE SELECT and TUTORIAL SELECT in the SIRIUS look: the arcade's own screens (sys/expert, sys/tutorial) behind EMPRESS's
numbers, hints and lists, and its tubes and steel bars in the size of EMPRESS's rows."""
from dataclasses import replace

from native_anim import ANIMATION, CALLBACK, SPRITE
from sirius_traces import cleared, white_of

OFFICIAL, USER, FLASH, GLOW = 19, 20, 18, 17            # sprites of COURSE SELECT
LABEL, OWN_LABEL, BLANK = (52, 41, 205, 52), (117, 41, 192, 52), 50     # on a tube: its second line, USER COURSE in it, a column without
TUBE_TOP, CUTS, MIDDLE = 3, (90, 160), 121              # where a tube is made narrower, beside its light; the light then
NAMES = {0: (-4, 3), 1: (6, -2)}                        # how far the name goes: an official course's, alone on its tube; the player's own
BARS = {28: 'LISTA', 29: 'LISTB', 30: 'LISTC', 31: 'LISTD'}
BAR_FLASH, BAR_GLOW, SPREAD = 27, 21, 136
CHOSEN_COURSE, LAST, BAND_END = (47, 49, 50), 180, 170  # animations; the arcade's band ends before EMPRESS's screen
STAYS = {87: (-220, 132), 88: (-220, 132), 12: (181, 219)}     # callbacks: the difficulty and the play style, how far they go
LEVELS = {111: 'LA_ANOTHER', 113: 'LA_NORMAL', 115: 'LA_HYPER'}
NAME_FROM, NAME_DOWN = 187, 38
BEHIND = {'X_NANAME_LINE', 'EX_MEMORI', 'X_BORDER', 'BORDER_EN', 'IN_FRAME_TUTO1', 'IN_FRAME_TUTO2', 'IN_FRAME_B1', 'IN_FRAME_B2', 'BG'}
COURSES, TUTORIALS, DECIDED = 14, 5, 8                  # animations: the screens, the one after a tutorial is chosen
PLATES, METER = range(34, 40), 15                       # EMPRESS's difficulties, for which the arcade has drums
DRUMS = ((124, 0), (227, 6), (640, 12))                 # the arcade's columns: where each ends, how far EMPRESS's is from it
CHOSEN = 5, 6, 7                                        # the light around the chosen difficulty; its white shape is before them
GAUGE, BOX = (3, 4), 6                                  # TUTORIAL SELECT: the scroll bar, behind the explanation


def spread(image, width, at):
    """As wide as asked, from the column `at` on."""
    from PIL import Image
    more = width - image.width
    out = Image.new('RGBA', (width, image.height))
    out.paste(image.crop((0, 0, at, image.height)), (0, 0))
    if more > 0:
        out.paste(image.crop((at, 0, at + 1, image.height)).resize((more, image.height)), (at, 0))
    out.paste(image.crop((at + max(0, -more), 0, image.width, image.height)), (at + max(0, more), 0))
    return out


def narrowed(image, width):
    half = (image.width - width) // 2
    return spread(spread(image, image.width - half, CUTS[1]), width, CUTS[0])


def placed(image, size, at):
    from PIL import Image
    out = Image.new('RGBA', size)
    out.paste(image, at)
    return out


def tube(art, name, size, own=False):
    image = art.image(name)
    label = image.crop(OWN_LABEL)
    cleared(image, LABEL, BLANK)
    image = narrowed(image, size[0])
    if own:
        image.paste(label, (MIDDLE - label.width // 2, LABEL[1]))
    return placed(image, size, (0, TUBE_TOP))


def one_sky(art, parts):
    """The folder's own picture of the stars is the title's, which is there already."""
    for a in art.reached():
        for r in a.records:
            if r.what is art.sprites['BG_STAR']:
                r.what = parts['title'].sprites['BG_STAR']


def framed(image, size):
    """A box of light in another size, its corners as they are."""
    from PIL import Image
    def across(picture, long):
        half, middle = min(picture.width, long) // 2, picture.width // 2
        out = Image.new('RGBA', (long, picture.height))
        out.paste(picture.crop((middle, 0, middle + 1, picture.height)).resize((long, picture.height)), (0, 0))
        out.paste(picture.crop((0, 0, half, picture.height)), (0, 0))
        out.paste(picture.crop((picture.width - half, 0, picture.width, picture.height)), (long - half, 0))
        return out
    turned = across(image, size[0]).transpose(Image.Transpose.ROTATE_90)
    return across(turned, size[1]).transpose(Image.Transpose.ROTATE_270)


def behind(arcade, name):
    return [r for r in arcade.animations[name].records if arcade.named(r) in BEHIND]


def drums(arcade):
    out = []
    for r in arcade.animations['EXPERT_IN'].records:
        if (arcade.named(r) or '').startswith('EX_') and arcade.named(r) not in ('EX_FRAME', 'EX_MEMORI'):
            out.append(r.moved(next(far for end, far in DRUMS if r.keys[0][-1][1] < end), 0))
    return out


def decided(native, art):
    """A course is chosen: the arcade's band with the difficulty, the course and the play style in it. No list of options."""
    marks = {id(r.what) for n in CHOSEN_COURSE for r in native.animations[n].records if r.kind == ANIMATION}
    screen = [replace(r, end=LAST) if r.end >= BAND_END else r for r in art.animations['EXPERT_DECIDE'].records
              if r.kind != CALLBACK and not (art.named(r) == 'FLASH' and r.start)]
    for n in CHOSEN_COURSE:
        own = []
        for r in native.animations[n].records:
            if r.kind == CALLBACK and r.what in STAYS:
                own.append(r.moved(*STAYS[r.what]))
            elif r.keys[0][-1][2] == NAME_FROM and (r.kind == CALLBACK or id(r.what) in marks):       # not its mirror image below
                own.append(r.moved(0, NAME_DOWN))
        native.animations[n].records = own + screen


def courses(native, parts, tools):
    S, art = native.sprites, parts['expert']
    tools.see_through(native, (OFFICIAL, USER), (FLASH,))
    size, glow = S[OFFICIAL].size, S[GLOW].size
    rows = {id(S[OFFICIAL]): 0, id(S[USER]): 1}
    for a in native.animations:
        which = next((rows[id(r.what)] for r in a.records if id(r.what) in rows), None)
        if which is not None:
            a.records = [r if r.kind == SPRITE else r.moved(*NAMES[which]) for r in a.records]
    S[OFFICIAL].image, S[USER].image = tube(art, 'PANEL_IR1', size), tube(art, 'USER_P1', size, True)
    S[FLASH].image = white_of(S[OFFICIAL].image)
    hers = {id(S[n]) for n in PLATES} | {id(a) for a in native.animations if any(r.what is S[METER] for r in a.records)}
    screen = native.animations[COURSES]
    first = max(n for n, r in enumerate(screen.records) if id(r.what) in hers) + 1
    kept = lambda records: [r for r in records if id(r.what) not in hers]
    screen.records = kept(screen.records[:first]) + drums(art) + kept(screen.records[first:]) + behind(art, 'EXPERT_IN')
    decided(native, art)
    one_sky(art, parts)
    for n, name in LEVELS.items():
        label = art.image(name)
        S[n].image = placed(label, S[n].size, ((S[n].size[0] - label.width) // 2, (S[n].size[1] - label.height) // 2))
        S[n + 1].image = white_of(S[n].image)
    for n in CHOSEN:
        S[n].image = framed(parts['tutorial'].image('CA_WAKU'), S[n].size)
    S[CHOSEN[0] - 1].image = white_of(S[CHOSEN[0]].image)
    light = art.image('EX_ICON_SEL02')
    light.alpha_composite(art.image('EX_ICON_SEL01'), (8, 8))
    S[GLOW].image = placed(narrowed(light, light.width - 16), glow, (0, 0))


def tutorials(native, parts, tools):
    S, art = native.sprites, parts['tutorial']
    tools.see_through(native, BARS, (BAR_FLASH,))
    one_sky(art, parts)
    width, height = S[BAR_FLASH].size
    for n, name in BARS.items():
        bar = spread(art.image(name), width - 8, SPREAD)
        S[n].image = placed(bar.crop((0, 1, bar.width, 1 + height)), S[n].size, (4, 0))
    S[BAR_FLASH].image = white_of(S[min(BARS)].image)
    S[BOX].image = art.image('TU_BG')
    hers = {id(S[n]) for n in GAUGE}
    screen = native.animations[TUTORIALS]
    gauge = next(r for r in art.animations['TUTORIAL_IN'].records if art.named(r) == 'X_M_GAUGE')
    lines = [r for r in art.animations['TUTORIAL_IN'].records if (art.named(r) or '').startswith('LINE_TITLE')]
    screen.records = [gauge] + [r for r in screen.records if id(r.what) not in hers] + lines + behind(art, 'TUTORIAL_IN')
    decided = native.animations[DECIDED]
    decided.records = [r for r in decided.records if r.kind == CALLBACK] + \
        [r for r in art.animations['TUTORIAL_DECIDE'].records if art.named(r) == 'X_DECIDE_PARTS']
    S[BAR_GLOW].image = placed(spread(art.image('CA_WAKU'), width + 6, SPREAD), S[BAR_GLOW].size, (3, -2))
