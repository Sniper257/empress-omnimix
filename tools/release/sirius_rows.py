"""COURSE SELECT and TUTORIAL SELECT in the SIRIUS look: the arcade's own screens (sys/expert, sys/tutorial) behind EMPRESS's
numbers, hints and lists, and its tubes and steel bars in the size of EMPRESS's rows."""
from dataclasses import replace

from native_anim import ANIMATION, CALLBACK, SPRITE
from sirius_traces import RANKS, joined, lettering, white_of

OFFICIAL, USER, FLASH, GLOW = 19, 20, 18, 17            # sprites of COURSE SELECT
OWN_LABEL = 117, 41, 192, 52                            # USER COURSE on a tube
PANEL, CATEGORY = 'PANEL_IR1', 'CATE_USER'              # what a tube's glass is taken from
GLASS, LINE, SHORT = (52, 9, 202, 52), 40, (74, 181)    # its place; from which row on it is CATEGORY's; that one's word
FADES = 12                                              # px: how fast a tube's own light does
BETWEEN = 54, 200                                       # a tube's glass, between the lights at its ends
TUBE_TOP, MIDDLE, LIGHT_AT = 3, 121, 2                  # a tube's middle without its pins; its light's is this far from half its width
BUTTON_HEIGHT = .88                                     # of the arcade's tube
ROOM, WORD = (28, 10), 144                              # from a callback's place to the button; the longest name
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
TUBE_WIDTH, TUBE_MIDDLE, CLASSES = 242, 114, 21
PINS = TUBE_WIDTH // 2 - TUBE_MIDDLE
BIG, MARKS = 26, {80: ('BLU_FU', 'BLU_GO', 'BLU_KAKU'), 81: ('KI_GO', 'KI_KAKU')}      # failed, passed
KANJI = {83: 'DAN1', 84: 'DAN10', **{83 + n: 'DAN%d' % n for n in range(2, 10)}, 93: 'DAN', 94: 'DEN', 95: 'KAI', 96: 'KYU', 97: 'DANSYO'}
BEHIND = {'X_NANAME_LINE', 'EX_MEMORI', 'X_BORDER', 'X_BORDER2', 'BORDER_EN', 'IN_FRAME_TUTO1', 'IN_FRAME_TUTO2', 'IN_FRAME_B1', 'IN_FRAME_B2', 'BG'}
COURSES, TUTORIALS, DECIDED = 14, 5, 8                  # animations: the screens, the one after a tutorial is chosen
PLATES, METER = range(34, 40), 15                       # EMPRESS's difficulties, for which the arcade has drums
STAGES, STAGES_AT = 69, ((124, 0), (227, -6), (640, -12))   # the names of a course's stages, on each of the drums
STAGES_UP = -4                                          # to the arcade's place, level with their bars
OTHER_NAME = 16, 17, 18                                 # callbacks: the only player's name once more, on the plate that is not there
WINDOW = 17                                             # behind the songs of a course
TO_ARCADE = {**{n: (-13, 7) for n in range(23, 27)}, **{n: (-5, 7) for n in range(27, 31)}, **{n: (-1, 7) for n in range(31, 35)},
             20: (-13, -4), 21: (-6, -4), 22: (0, -4), 19: (7, -18)}    # callbacks: the levels, the difficulties, the songs, how far to the arcade's places
SCORE = 31                                              # CLASS SELECT's score window, clear of the player's plate
CHOSEN = {5: 'DIF_EXBAR_EX', 6: 'DIF_EXBAR_HYPER', 7: 'DIF_EXBAR_NORMAL'}      # the light around the chosen difficulty; its white shape is before them
CHOSEN_AT = 10, 8                                       # from EMPRESS's corner to the arcade's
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


def placed(image, size, at):
    from PIL import Image
    out = Image.new('RGBA', size)
    out.paste(image, at)
    return out


def glass(art, name):
    """One of the arcade's tubes without its lettering. They are all of one shape: the upper part has none on PANEL, the line
    below that is short on CATEGORY, over which each row goes on from one side to the other."""
    import numpy as np
    from PIL import Image
    left, top, right, bottom = GLASS
    plate = np.asarray(art.image(PANEL).convert('RGB')).copy()
    line = np.asarray(art.image(CATEGORY).convert('RGB')).astype(float)
    start, end = SHORT
    sides = [line[:, x:x + 4].mean(1) for x in (start - 4, end)]
    share = np.linspace(0, 1, end - start)[None, :, None]
    line[:, start:end] = sides[0][:, None] * (1 - share) + sides[1][:, None] * share
    plate[LINE:bottom] = line[LINE:bottom].round()
    image = art.image(name)
    own, plate = np.asarray(image.convert('RGB')).astype(float)[top:bottom], plate[top:bottom, left:right].astype(float)
    away = np.exp(-np.arange(right - left) / FADES)[None, :, None]
    lit = [own[:, x:x + 2].mean(1) - plate[:, at] for x, at in ((left - 2, 0), (right, -1))]     # its own light goes on into it
    plate += lit[0][:, None] * away + lit[1][:, None] * away[:, ::-1]
    image.paste(Image.fromarray(plate.round().clip(0, 255).astype(np.uint8)), (left, top))
    return image


def across(image, width):
    """In another width, its ends as they are."""
    from PIL import Image
    start, end = BETWEEN
    out = Image.new('RGBA', (width, image.height))
    out.paste(image.crop((0, 0, start, image.height)), (0, 0))
    rest = image.width - end
    out.paste(image.crop((start, 0, end, image.height)).resize((width - start - rest, image.height), Image.LANCZOS), (start, 0))
    out.paste(image.crop((end, 0, image.width, image.height)), (width - rest, 0))
    return out


def tube(art, name, size, own=False):
    from PIL import ImageChops
    clean = glass(art, name)
    image = across(clean, size[0])
    if own:
        at = MIDDLE - (OWN_LABEL[2] - OWN_LABEL[0]) // 2, OWN_LABEL[1]
        line = ImageChops.subtract(art.image(name).crop(OWN_LABEL).convert('RGB'), clean.crop(OWN_LABEL).convert('RGB'))
        place = (*at, at[0] + line.width, at[1] + line.height)
        image.paste(ImageChops.add(image.crop(place).convert('RGB'), line), at)
    return placed(image, size, (0, TUBE_TOP))


def one_sky(art, parts):
    """The folder's own picture of the stars is the title's, which is there already."""
    for a in art.reached():
        for r in a.records:
            if r.what is art.sprites['BG_STAR']:
                r.what = parts['title'].sprites['BG_STAR']


def tube_light(art, size, width):
    """Around a tube of this width: the left half of the arcade's, both ways. The right end of hers is open, as her rows go on
    past the edge of the screen."""
    from PIL import ImageOps
    light = art.image('EX_ICON_SEL02')
    light.alpha_composite(art.image('EX_ICON_SEL01'), (8, 8))
    middle = LIGHT_AT + width // 2
    half = light.crop((0, 0, middle, light.height))
    out = placed(half, size, (0, 0))
    out.paste(ImageOps.mirror(half), (middle, 0))
    return out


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


def recentred(native, images, tubes=()):
    """Pictures of another size, the middle where EMPRESS's has it; a tube's is that of its body, without the pins."""
    moved = {}
    for n, image in images.items():
        s = native.sprites[n]
        across, down = ((new - old) // 2 for new, old in zip(image.size, s.size))
        moved[id(s)] = across - PINS * (n in tubes), down
        s.image = image
    for a in native.animations:
        a.records = [replace(r, pivot=(r.pivot[0] + moved[id(r.what)][0], r.pivot[1] + moved[id(r.what)][1])) if id(r.what) in moved else r for r in a.records]


def in_the_middle(native, plates, names):
    """Names drawn apart from their tube, in the middle of its body."""
    plates, names = ({id(native.sprites[n]) for n in numbers} for numbers in (plates, names))
    for a in native.animations:
        tube = next((r for r in a.records if id(r.what) in plates), None)
        if not tube:
            continue
        top, bottom = solid(tube.what.image)
        x, y = (at - pivot for at, pivot in zip(tube.keys[0][-1][1:3], tube.pivot))
        for n, r in enumerate(a.records):
            if id(r.what) in names:
                width, height = r.what.image.size
                at = r.keys[0][-1][1:3]
                a.records[n] = replace(r, pivot=(width // 2, height // 2)).moved(x + TUBE_MIDDLE - at[0], y + (top + bottom) // 2 - at[1])


def solid(image):
    """(top, bottom) of what is not faint in a picture."""
    return image.getchannel('A').point(lambda v: 255 * (v > 128)).getbbox()[1::2]


def level(native, page, rows, light, plates):
    """The callbacks `rows` are a light and a tube for each row, which EMPRESS has a pixel or more out of line: the rows as far
    apart as each other, one under the other, and the light in the middle of its tube."""
    def middle(numbers):
        shown = {id(native.sprites[n]) for n in numbers}
        r = next(r for a in native.animations for r in a.records if id(r.what) in shown and r.keys[0] and r.keys[0][-1][2])
        return r.keys[0][-1][2] - r.pivot[1] + sum(solid(r.what.image)) / 2
    of = {r.what: r for r in page.records if r.kind == CALLBACK and r.what in rows}
    if len(of) < len(rows):
        return
    lights, tubes = ([of[n] for n in list(rows)[k::2]] for k in (0, 1))
    at = lambda r: r.keys[0][-1][1:3]
    (x, top), (_, end), steps = at(tubes[0]), at(tubes[-1]), len(tubes) - 1
    pitch = round((end - top) / steps) if steps else 0
    down = middle(plates) - middle((light,)) + lights[0].pivot[1] - tubes[0].pivot[1]
    beside, to = at(lights[0])[0] - x, {}
    for k, (glow, tube) in enumerate(zip(lights, tubes)):
        y = end - pitch * (steps - k)
        to[tube.what], to[glow.what] = (x, y), (x + beside, int(y + down + .5))
    page.records = [r.moved(to[r.what][0] - at(r)[0], to[r.what][1] - at(r)[1]) if r.kind == CALLBACK and r.what in to else r for r in page.records]


def lower(image):
    """A tube for EMPRESS's rows, which are closer together than the arcade's: a gap is left between two."""
    from PIL import Image
    return image.resize((image.width, round(image.height * BUTTON_HEIGHT)), Image.LANCZOS)


def buttons(plates, flash, light, screens, rows, words=(), beside=()):
    """A small menu that the arcade does not have, as its course screen: tubes for buttons ({number: its name}); `words`,
    names drawn apart, each with its white shape after it. `rows`: the callbacks that draw them, `beside`: an animation next to them, out
    of the way of the pins."""
    def change(native, parts, tools):
        from sirius_screens import mode_name
        import sirius_letters as L
        art = parts['expert']
        colours = L.gradient(parts['mode'].image('STANDARD_B'))
        tools.see_through(native, plates, (flash,))
        one_sky(art, parts)
        images = {}
        tube = lambda: lower(across(glass(art, 'PANEL_IR1'), TUBE_WIDTH))
        def lettered(word):
            name = mode_name(parts['mode'], word, 'S', colours)
            name = name.crop(name.getbbox())
            return name.resize((WORD, name.height)) if name.width > WORD else name
        for n, word in plates.items():
            images[n] = tube()
            if word:
                name = lettered(word)
                top, bottom = solid(images[n])
                images[n].alpha_composite(name, (TUBE_MIDDLE - name.width // 2, (top + bottom - name.height) // 2))
        images[flash] = white_of(tube())
        images[light] = lower(tube_light(art, (TUBE_WIDTH + 18, 74), TUBE_WIDTH))
        for n, word in dict(words).items():
            images[n] = lettered(word)
            images[n + 1] = white_of(images[n])
        recentred(native, images, (*plates, flash, light))
        in_the_middle(native, plates, [n + white for n in dict(words) for white in (0, 1)])
        drawn = {id(native.sprites[n]) for n in (*plates, light)}
        parts_of = {id(r.what) for a in native.animations for r in a.records if r.kind == ANIMATION}
        for a in native.animations:                     # the game shows nothing outside a callback's window
            if id(a) not in parts_of and any(id(r.what) in drawn for r in a.records):
                a.records, a.middle = [r.moved(*ROOM) for r in a.records], (a.middle[0] + ROOM[0], a.middle[1] + ROOM[1])
        for n in beside:
            native.animations[n].records = [r.moved(ROOM[0], 0) for r in native.animations[n].records]
        for page in (native.animations[n] for n in screens):
            page.records = [r if r.kind != CALLBACK else r.moved(-ROOM[0], -ROOM[1]) if r.what in rows else r
                            for r in page.records] + [r for r in behind(art, 'EXPERT_IN') if art.named(r) != 'EX_MEMORI']
            level(native, page, rows, light, plates)
    return change


def behind(arcade, name):
    return [r for r in arcade.animations[name].records if arcade.named(r) in BEHIND]


def drums(arcade):
    return [r for r in arcade.animations['EXPERT_IN'].records
            if (arcade.named(r) or '').startswith('EX_') and arcade.named(r) not in ('EX_FRAME', 'EX_MEMORI')]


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
    stages = native.animations[STAGES]
    screen.records = [r.moved(next(far for end, far in STAGES_AT if r.keys[0][-1][1] < end), STAGES_UP) if r.what is stages else r
                      for r in screen.records if not (r.kind == CALLBACK and r.what in OTHER_NAME)]
    screen.records = [r.moved(*TO_ARCADE[r.what]) if r.kind == CALLBACK and r.what in TO_ARCADE else r.moved(*TO_ARCADE[19]) if r.what is S[WINDOW] else r
                      for r in screen.records]
    decided(native, art)
    one_sky(art, parts)
    for n, name in LEVELS.items():
        label = art.image(name)
        S[n].image = placed(label, S[n].size, ((S[n].size[0] - label.width) // 2, (S[n].size[1] - label.height) // 2))
        S[n + 1].image = white_of(S[n].image)
    for n, light in CHOSEN.items():
        S[n].image = placed(art.image(light), S[n].size, CHOSEN_AT)
    shape = S[min(CHOSEN) - 1]                          # nothing dark behind it: it only shines
    shape.image = placed(shape.image, shape.size, shape.size)
    S[GLOW].image = tube_light(art, glow, size[0])


def classes(native, parts, tools):
    """CLASS SELECT, whose folder (dan_e) cannot be read: the course screen, its tubes and the class result's lettering."""
    S, art, result = native.sprites, parts['expert'], parts['d_result']
    for a in native.animations:
        a.records = [r.moved(0, -8) if r.what is native.animations[SCORE] else r for r in a.records]
    tools.see_through(native, TUBES, (TUBE_FLASH,))
    one_sky(art, parts)
    images = {n: across(glass(art, name), TUBE_WIDTH) for n, name in TUBES.items()}
    images[TUBE_FLASH] = white_of(images[min(TUBES)])
    images[TUBE_GLOW] = tube_light(art, S[TUBE_GLOW].size, TUBE_WIDTH)
    recentred(native, images, images)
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
