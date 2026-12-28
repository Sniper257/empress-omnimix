"""COURSE SELECT and TUTORIAL SELECT in the SIRIUS look: the arcade's own screens (sys/expert, sys/tutorial) behind EMPRESS's
numbers, hints and lists, and its tubes and steel bars in the size of EMPRESS's rows."""
from dataclasses import replace

from native_anim import CALLBACK, SPRITE
from sirius_traces import RANKS, cleared, joined, lettering, white_of

OFFICIAL, USER, FLASH, GLOW = 19, 20, 18, 17            # sprites of COURSE SELECT
LABEL, OWN_LABEL, BLANK = (52, 41, 205, 52), (117, 41, 192, 52), 50     # on a tube: its second line, USER COURSE in it, a column without
TUBE_TOP, CUTS, MIDDLE = 3, (90, 160), 121              # where a tube is made narrower, beside its light; the light then
NAMES = {0: (-4, 3), 1: (6, -2)}                        # how far the name goes: an official course's, alone on its tube; the player's own
BARS = {28: 'LISTA', 29: 'LISTB', 30: 'LISTC', 31: 'LISTD'}
BAR_FLASH, BAR_GLOW, SPREAD = 27, 21, 136
CHOSEN_COURSE, LAST, BAND_END = (47, 49, 50), 180, 170  # animations; the arcade's band ends before EMPRESS's screen
MIDDLE_STYLE = 181, 219                                 # from EMPRESS's corner to the arcade's place for the play style
CHOSEN_CLASS, CLASS_NAME, CLASS_STYLE, CLASS_TITLE, MIRRORED = 38, 37, 16, 65, 17950
STAYS = {87: (-220, 132), 88: (-220, 132), 12: MIDDLE_STYLE}     # callbacks: the difficulty and the play style, how far they go
LEVELS = {111: 'LA_ANOTHER', 113: 'LA_NORMAL', 115: 'LA_HYPER'}
NAME_FROM, BAND_NAME, BAND_OPEN = 187, 225, 45
TUBES, TUBE_FLASH, TUBE_GLOW = {29: 'PANEL_IR1', 30: 'LR_O', 31: 'USER_P1', 32: 'AJR_G'}, 28, 11     # CLASS SELECT: blue, green, red, gold
TUBE_WIDTH, INSIDE, CLASSES = 242, (52, 8, 205, 52), 21
BIG, MARKS = 26, {80: ('BLU_FU', 'BLU_GO', 'BLU_KAKU'), 81: ('KI_GO', 'KI_KAKU')}      # failed, passed
KANJI = {83: 'DAN1', 84: 'DAN10', **{83 + n: 'DAN%d' % n for n in range(2, 10)}, 93: 'DAN', 94: 'DEN', 95: 'KAI', 96: 'KYU', 97: 'DANSYO'}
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


def plain_tube(image):
    """A tube without anything written on it."""
    cleared(image, INSIDE, BLANK)
    return narrowed(image, TUBE_WIDTH)


def tube_light(art, size, width):
    light = art.image('EX_ICON_SEL02')
    light.alpha_composite(art.image('EX_ICON_SEL01'), (8, 8))
    return placed(narrowed(light, light.width - art.image('PANEL_IR1').width + width), size, (0, 0))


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


def band(art):
    return [replace(r, end=LAST) if r.end >= BAND_END else r for r in art.animations['EXPERT_DECIDE'].records
            if r.kind != CALLBACK and not (art.named(r) == 'FLASH' and r.start)]


def on_band(art, a, places, named):
    """What EMPRESS shows of this on the band, from the frame at which the arcade does: `places`, how far each callback goes, and
    the name (`named`), of which hers flew in from several sides."""
    still = [r for r in a.records if r.end == LAST]
    name = next(r for r in still if named(r) and not (r.keys[2] and r.keys[2][-1][1] == MIRRORED))
    own = [replace(name.moved(0, BAND_NAME - name.keys[0][-1][2]), start=BAND_OPEN)]
    if name.kind == CALLBACK:
        glow = next(r for r in art.animations['EXPERT_DECIDE'].records if r.kind == CALLBACK and r.end < LAST)
        own.insert(0, replace(glow, what=name.what, pivot=name.pivot))
    return own + [replace(r.moved(*places[r.what]), start=BAND_OPEN) for r in still if r.kind == CALLBACK and r.what in places] + band(art)


def decided(native, art):
    """A course is chosen: the arcade's band with the difficulty, the course and the play style in it. No list of options."""
    for n in CHOSEN_COURSE:
        a = native.animations[n]
        a.records = on_band(art, a, STAYS, lambda r: r.keys[0][-1][2] == NAME_FROM and r.kind != SPRITE)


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
    S[GLOW].image = tube_light(art, glow, size[0])


def classes(native, parts, tools):
    """CLASS SELECT, whose folder (dan_e) cannot be read: the course screen, its tubes and the class result's lettering."""
    S, art, result = native.sprites, parts['expert'], parts['d_result']
    tools.see_through(native, TUBES, (TUBE_FLASH,))
    one_sky(art, parts)
    for n, name in TUBES.items():
        S[n].image = plain_tube(art.image(name))
    S[TUBE_FLASH].image = white_of(S[min(TUBES)].image)
    S[TUBE_GLOW].image = tube_light(art, S[TUBE_GLOW].size, S[min(TUBES)].image.width)
    wide = {id(S[n]) for n in (*TUBES, TUBE_FLASH)}
    for a in native.animations:
        a.records = [replace(r, pivot=tuple(p // 2 for p in S[min(TUBES)].image.size)) if id(r.what) in wide else r for r in a.records]
    for n, (name, shape) in RANKS.items():              # the big ones of a class that is chosen, in the class result's order
        S[n + BIG].image, S[shape + BIG].image = lettering(result.image(name), S[n + BIG].size)
    for n, names in MARKS.items():
        mark = joined([result.image(name) for name in names])
        width, height = S[n].size
        k = min(width / mark.width, height / mark.height)
        mark = mark.resize((round(mark.width * k), round(mark.height * k)))
        S[n].image = placed(mark, S[n].size, ((width - mark.width) // 2, (height - mark.height) // 2))
    for n, name in KANJI.items():
        letter = result.image(name)
        letter = letter.crop(letter.getchannel('A').point(lambda v: 255 if v > 9 else 0).getbbox())
        width, height = S[n].size
        k = min(width / letter.width, height / letter.height, 1)
        letter = letter.resize((round(letter.width * k), round(letter.height * k)))
        S[n].image = placed(letter, S[n].size, ((width - letter.width) // 2, (height - letter.height) // 2))
    chosen, name = native.animations[CHOSEN_CLASS], native.animations[CLASS_NAME]
    chosen.records = on_band(art, chosen, {CLASS_STYLE: MIDDLE_STYLE}, lambda r: r.what is name)
    S[CLASS_TITLE].image, S[CLASS_TITLE + 1].image = lettering(result.image('DANI'), S[CLASS_TITLE].size)
    native.animations[CLASSES].records += [r for r in behind(art, 'EXPERT_IN') if art.named(r) != 'EX_MEMORI']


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
