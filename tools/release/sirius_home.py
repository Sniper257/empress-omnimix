"""The screens that only the home version has, of the SIRIUS arcade's parts: the steel bars and the light of its tutorial list for
the tabs of OPTIONS and CUSTOMIZE, its play frame where they show one, its option window's yellow and black plates for the first
setup's choices, its player's data page behind the statistics, the rows of its song list for the records, its mode boxes for
TRAINING's and its score window for FREE's settings."""
import random
from dataclasses import replace

import sirius_letters
import sirius_options
import sirius_rows
from native_anim import ANIMATION, CALLBACK
from sirius_traces import white_of

# OPTIONS (193)
TAB, CHOSEN, CHOSEN_TAB = 54, 45, (-28, 207, 244, 263)   # the chosen one's place
AROUND = 7                                              # px from a bar to the outer edge of its light: the arcade's
FRAMES = {1: ('single', None), 2: ('wide', None), 3: ('double_left', None), 4: ('double_wide', None), 5: ('single', (5, 0)), 6: ('single', (465, 0)),
          20: ('wide', (22, 159)), 29: ('single', (216, 334))}      # sprites: which frame, from where in it
DRAWN_ON = {11: (1, (5, 112)), 12: (1, (5, 112)), 30: (1, (216, 334))}     # with something of EMPRESS's over it, which stays: her frame, from where
TORN, TITLE = 15, 14                                    # the movie that MISS cuts up; the title, from sirius_traces
# KEY CONFIG's picture: the lines between the lanes in the arcade's wide frame, and where the game wants them; the lanes' lower end, and the lettering's upper
KEY_CONFIG, LANE, EDGE, LANES_FOOT, WORDS_TOP = 20, 28, 5, 162, 209
LANES_FROM, LANES_TO = (68, 96, 120, 148, 172, 200, 224, 252, 253), (*range(73, 270, LANE), 270)
KEYS = {9: (1, None), 22: (.72, 'left'), 23: (.72, 'right')}        # the option window: how large, the side of its name
WINDOW = 172, 172, 172, 255
# CUSTOMIZE (453)
TABS, LIGHTS, OPEN_FROM, CHOSEN_ROW = (52, 53), (49, 50, 51), 272, (286, 176, 640, 226)
OPTIONS_TITLE = 108, 121, 72                            # the animations of its title and hints; the place that the game fills with the page's title
CHOICE_ROW, LOWER = 30, 3                                # the light of a choice: from this row on it is lower, under the name
KEPT = 69, 85                                           # CUSTOMIZE's animation while it is there, in it many times the one with the header
OPTIONS_CORNER, CORNER, NAME = (109, 42), (81, 48), 56  # an animation, the bar in it; CUSTOMIZE's title
LONG, TURN, TURNS = 32000, 60, 40                       # frames, those of the S; how many in one
FLASH, EVERY = (110, 120, 131), 120                     # a title's, in the arcade's 60 to 180, which go round
VERSION_GAP = -3                                        # from a name's end to VER17: the arcade's in MUSIC SELECT
# TRAINING (294)
LANES, KEYS_END, LIST, LIST_SHAPE, PLAIN, ROSE = {1: 0, 2: 446}, (330, 355, 171), 6, 7, (129, 40), 17
OPTION_BOX = (14, 336), (60, 336), (72, 348), (190, 348), (193, 351), (193, 399), (190, 402), (14, 402), (11, 398), (11, 339)     # of player 1; 2's is its mirror image
WORDS_FROM = 100                                        # px: boxes further right hold no words
FAINT, APART = 45, 14                                   # what is no lettering; columns between that and a star beside it
ORANGE = 153, 156, 76, 100, *range(204, 220), *range(248, 252)
# RECORDS (305), STATISTICS (306), the first setup (309), FREE (197)
RECORDS_WORDS = {81: 'ANOTHER', 82: 'BLACK ANOTHER', 83: 'NORMAL', 84: 'HYPER', 85: 'DOUBLE', 86: 'SINGLE', 87: 'ALL'}
STATISTICS_WORDS = {314: 'ANOTHER', 316: 'BLACK ANOTHER', 317: 'NORMAL', 319: 'HYPER', 323: 'DOUBLE', 325: 'SINGLE', 345: 'TOTAL'}
BAR, HANGS = 13, 139                                    # the rows of the bar round OK and EXIT, and from where on something hangs from it
RECORDS, RECORDS_WINDOW, RIVAL_RECORDS, CHOICE = 305, 10, 55, 166       # the animation of its window; the first name in it, before the others'; from one to the next
PASS = 120                                              # frames of the arcade's rings and rulers until they are as they were
RINGS = 190, 45                                         # their middle, beside the list; their light
BEHIND, ROWS, ROW, SCORES, SHOWN = 1, 2, 28, 23, 45 << 8 | 55
ROOM = 66, 382                                          # of the rows' picture: what is between the hints above and the score window
PAGE, FROM = 'PLAYDATA_PAGE5', 120                      # the arcade's page without a word on it, from where it is dark enough
FREE_STATS = 399
PULSE, PULSE_LIGHT = 30, 30                             # DIF_ROOP's: frames from one light to the next; its strength here
PLATES, NOTICE = {97: 98, 99: 100, 101: 102, 103: 104, 105: 98, 106: 107}, 95
NOW_SETTING = 9


def tab(art, size, joined):
    """A steel bar that comes from an edge of the screen; joined: the side where it does."""
    from PIL import Image
    bar = sirius_rows.spread(art.image('LISTB'), size[0] + 30, sirius_rows.SPREAD).resize((size[0] + 30, size[1]), Image.LANCZOS)
    return bar.crop((30, 0, size[0] + 30, size[1]) if joined == 'left' else (0, 0, *size))


def light(art, size):
    """Its light round what is chosen, over black: the game adds it."""
    from PIL import Image
    out = Image.new('RGBA', size, (0, 0, 0, 255))
    out.alpha_composite(sirius_rows.framed(art.image('CA_WAKU'), size))
    return out


def bar_light(native, number, art, bar, joined):
    """The light round a bar (left, top, right, bottom) that comes from the side `joined`, as far from it as the arcade's."""
    left, top, right, bottom = bar
    size = right - left + 2 * AROUND, bottom - top + 2 * AROUND
    whole = light(art, (size[0] + 24, size[1]))
    cut = AROUND + 24 if joined == 'left' else 0
    S, at = native.sprites, (left if joined == 'left' else left - AROUND, top - AROUND)
    S[number].image = whole.crop((cut, 0, cut + size[0] - AROUND, size[1]))
    for a in native.animations:
        a.records = [replace(r.moved(*(to - was for to, was in zip(at, r.keys[0][-1][1:3]))), pivot=(0, 0)) if r.what is S[number] else r for r in a.records]


def play_frames(parts):
    """{name: the arcade's play frame, windows and all} as MEGAMIX has it."""
    import older_frames as F
    import sirius_setup
    folder = parts['title'].folder.parent / sirius_setup.FRAME
    return frames_of(F.sirius([(folder / f).read_bytes() for f in ('0.gcz', 'system.idx')], 'sirius'), 'sirius')


def frames_of(read, name):
    """The frame of a reader of older_frames.py in all its widths."""
    import older_frames as F
    (single, _), (double, *_) = read
    double = F.double(double)
    return {width: image.convert('RGBA') for width, image in (
        ('single', single), ('wide', F.widened(single, name)), ('double_left', F.double_left(double, name)), ('double_wide', F.double_wide(double, name)))}


def cut(image, at, size):
    return image.resize(size) if at is None and image.size != size else image if at is None else image.crop((*at, at[0] + size[0], at[1] + size[1]))


def nine_lanes(frame):
    """KEY CONFIG's lanes as the game puts the buttons on them: two of the turntable's, one for each direction, and seven keys, all as wide."""
    (first, *_, end), (to, *_) = LANES_FROM, LANES_TO
    out = frame.copy()
    stretch = lambda box, x, width: out.paste(frame.crop(box).resize((width, box[3] - box[1])), (x, box[1]))
    for a, b, x, y in zip(LANES_FROM, LANES_FROM[1:], LANES_TO, LANES_TO[1:]):
        stretch((a, 0, b, WORDS_TOP), x, y - x)
    stretch((first - EDGE, 0, first, WORDS_TOP), first - EDGE, to - first + EDGE)      # beside the turntable, which stays round
    out.paste(frame.crop((first, 0, first + 2, LANES_FOOT)), (to - LANE, 0))
    stretch((end - 1, WORDS_TOP, end, frame.height), end, frame.width - end)
    return out


def carried_over(old, page, new):
    """What EMPRESS's picture has on her frame, on ours."""
    import numpy as np
    from PIL import Image
    a, b, out = (np.asarray(i.convert('RGBA')).astype(int) for i in (old, page, new))
    more = np.abs(a - b).max(2, keepdims=True) > 24
    return Image.fromarray(np.where(more, a, out).astype(np.uint8))


def torn(image):
    """A movie that a MISS disturbs: rows of it moved aside and lit."""
    from PIL import Image
    out, dice = image.copy(), random.Random(17)
    y = 0
    while y < image.height:
        high = dice.choice((1, 1, 2, 3, 6, 10))
        if dice.random() < .4:
            row, aside = image.crop((0, y, image.width, min(y + high, image.height))), dice.randint(-14, 14)
            out.paste(row, (aside, y))
            if high < 3:
                out.paste(Image.blend(out.crop((0, y, image.width, y + 1)), Image.new('RGBA', (image.width, 1), (190, 215, 235, 255)), .45), (0, y))
        y += high
    return out


def option_window(art, size, zoom, side):
    from PIL import Image
    keys = sirius_options.keys(art)
    keys = keys.resize((round(keys.width * zoom * size[0] / 254), round(keys.height * zoom * size[0] / 254)), Image.LANCZOS) if side is None else \
        keys.resize((size[0] - 6, (size[0] - 6) * keys.height // keys.width), Image.LANCZOS)
    out = Image.new('RGBA', size, (0, 0, 0, 255))
    at = (size[1] - keys.height) // 2
    if side:
        name = art.image('OP_WINDOW_NAME_' + side.upper()) if 'OP_WINDOW_NAME_' + side.upper() in art.sprites else None
        at = size[1] - keys.height - 3
        for y in 0, size[1] - 1:
            out.paste(WINDOW, (0, y, size[0], y + 1))
        if name:
            out.alpha_composite(name, (0, 1))
    out.alpha_composite(keys, ((size[0] - keys.width) // 2, max(0, at)))
    return out


def framed_previews(native, frames):
    """OPTIONS's pictures of a play frame, of those of play_frames()."""
    S = native.sprites
    hers = {n: native.image(n) for n in {of for of, _ in DRAWN_ON.values()}}
    for n, (of, at) in DRAWN_ON.items():
        size = S[n].size
        S[n].image = carried_over(native.image(n), cut(hers[of], at, size), cut(frames['single'], at, size))
    for n, (name, at) in FRAMES.items():
        S[n].image = cut(frames[name], at, S[n].size)


def options(native, parts, tools):
    S, art, bars = native.sprites, parts['opt_select'], parts['tutorial']
    S[TAB].image = tab(bars, S[TAB].size, 'left')
    bar_light(native, CHOSEN, bars, CHOSEN_TAB, 'left')
    framed_previews(native, play_frames(parts))
    S[KEY_CONFIG].image = nine_lanes(S[KEY_CONFIG].image)
    S[TORN].image = torn(S[TITLE].image)
    for n, (zoom, side) in KEYS.items():
        S[n].image = option_window(art, S[n].size, zoom, side)
    title, hints = (native.animations[n] for n in OPTIONS_TITLE[:2])         # the title stands still but for a new page; the hints go round before it
    hints.records.insert(0, flash(next(r for r in title.records if r.kind == CALLBACK and r.what == OPTIONS_TITLE[2])))
    cornered(native, *OPTIONS_CORNER, parts, tools)


def version(parts):
    """VER17 beside a heading: its record of the arcade's frame, when it stands there."""
    arcade = parts['mode']
    return next(r for r in arcade.animations['MODE_FRAME'].records if r.kind != CALLBACK and arcade.named(r) == 'IN_FRAME_VER17' and r.start == 45)


def flash(r, start=FLASH[0]):
    """The light of the arcade's MUSIC SELECT and PARTY MODE on a title's record: the title once more, added to itself."""
    x, y = r.keys[0][-1][1:3]
    at = [start + t - FLASH[0] for t in FLASH]
    return replace(r, start=at[0], end=at[2], blend=2, keys=[[(start, x, y, 0)], [(start, 100, 100, 0)], [(at[0], 100 << 8), (at[1], 100 << 8 | 100), (at[2], 100 << 8)], []])


def cornered(native, number, bar, parts, tools, title=None):
    """The turning S and the lower half of the box for OK and EXIT on the bar of an animation that ends and stays, and the
    flash of its title."""
    arcade, a, S = parts['mode'], native.animations[number], native.sprites
    frame = [(arcade.named(r), r) for r in arcade.animations['MODE_FRAME'].records if r.kind != CALLBACK]
    of = lambda name, start: [r for named, r in frame if named == name and r.start == start]
    turn = of('3D_SMALL_MARK', TURN)
    turns = tools.N.Animation([
        replace(r, start=t, end=t + r.end - r.start, keys=[[(t, *r.keys[0][-1][1:])], *([(t, *keys[-1][1:])] if keys else [] for keys in r.keys[1:])])
        for t in range(0, TURNS * TURN, TURN) for r in turn], TURNS * TURN)
    there = lambda r, x, y, start: replace(r, start=start, end=LONG, keys=[[(start, x, y, 0)], [], [(start, r.keys[2][-1][1])], []])
    (box,) = of('TIME_REMAIN2', 30)
    n = next(n for n, r in enumerate(a.records) if r.what is S[bar])
    always = lambda animation: [tools.still(animation, 0, 0, t, t + TURNS * TURN, kind=ANIMATION) for t in range(0, LONG - TURNS * TURN, TURNS * TURN)]
    a.records[n:n] = [*always(turns), there(box, *box.keys[0][-1][1:3], 6)]
    if title is not None:
        shown = next(r for r in a.records if r.what is S[title])
        a.records[:0] = always(tools.N.Animation([flash(shown, t) for t in range(FLASH[0], TURNS * TURN, EVERY)], TURNS * TURN))
    for r in a.records:
        r.end = LONG if r.end == a.length else r.end
    a.length = LONG


def framed(*numbers, front=False):
    """The arcade's turning S in animations that go round as the arcade's do; front: with the lower half of the box, before all else."""
    def change(native, parts, tools):
        arcade = parts['mode']
        names = ('3D_SMALL_MARK', 'TIME_REMAIN2')[:1 + front]
        ours = [r for r in arcade.animations['MODE_FRAME'].records if r.kind != CALLBACK and arcade.named(r) in names]
        for a in (native.animations[n] for n in numbers):
            new = [replace(r, end=min(r.end, a.length)) for r in ours if r.start < a.length]
            a.records[0 if front else len(a.records):0 if front else len(a.records)] = new
    return change


def lowered(border, row, by):
    """A border with all from a row on lower: the row itself fills in."""
    out = border.copy()
    out.paste(border.crop((0, row, border.width, border.height - by)), (0, row + by))
    for y in range(row, row + by):
        out.paste(border.crop((0, row, border.width, row + 1)), (0, y))
    return out


def customize(native, parts, tools):
    from PIL import Image
    S, bars = native.sprites, parts['tutorial']
    whole, short = TABS
    S[whole].image = tab(bars, S[whole].size, 'right')
    S[short].image = Image.new('RGBA', S[short].size)
    S[short].image.paste(S[whole].image.crop((OPEN_FROM, 0, *S[whole].size)), (OPEN_FROM, 0))
    bar_light(native, LIGHTS[0], bars, CHOSEN_ROW, 'right')
    for n in LIGHTS[1:]:
        S[n].image = light(bars, S[n].size)
    S[LIGHTS[2]].image = lowered(S[LIGHTS[2]].image, CHOICE_ROW, LOWER)
    for a in native.animations:                         # hers let the backdrop through
        for r in a.records:
            if any(r.what is S[n] for n in TABS):
                r.keys[2] = [(t, 100) for t, _ in r.keys[2]]
    cornered(native, *CORNER, parts, tools, NAME)
    kept, restarted = (native.animations[n] for n in KEPT)  # EMPRESS starts its header anew every 10 frames: this one goes on
    first = next(n for n, r in enumerate(kept.records) if r.what is restarted)
    kept.records = [r for r in kept.records if r.what is not restarted]
    kept.records.insert(first, tools.still(native.animations[CORNER[0]], 320, 240, 0, kept.length, kind=ANIMATION, pivot=(320, 240), loop=TURN))


def golden(image):
    """Orange with white letters as the arcade's yellow with black ones."""
    import numpy as np
    from PIL import Image
    a = np.asarray(image.convert('RGBA')).astype(float)
    r, b = a[..., 0], a[..., 2]
    letter = np.clip(b / 255 * 1.15, 0, 1)
    down = np.linspace(0, 1, image.height)[:, None]
    shade = 1 - .3 * np.abs(down * 2 - .9)
    lit = (r > 120) & (r > b + 40) | (letter > .3) & (r > 120)
    gold = np.stack([255 * shade, 214 * shade, 74 * shade], -1) * (1 - letter[..., None])
    a[..., :3] = np.where(lit[..., None], gold, a[..., :3])
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def longest(words):
    """The columns of a line of lettering: of the runs in it, the one with the most on it."""
    import numpy as np
    lit = (np.asarray(words) > FAINT).sum(0)
    columns = np.flatnonzero(lit)
    if not len(columns):
        return 0, 0
    runs = np.split(columns, np.flatnonzero(np.diff(columns) > APART) + 1)
    run = max(runs, key=lambda r: lit[r].sum())
    return int(run[0]), int(run[-1]) + 1


def boxed(image, places, parts, tools):
    """Boxes of the arcade's mode select with the words of a picture in them, without the stars around those."""
    from PIL import Image
    from sirius_screens import glass
    out, mask = Image.new('RGBA', image.size), Image.new('L', image.size)
    for left, top, right, bottom in places:
        out.paste(glass(tools.framed(parts['mode'].image('MINI_WAKU1'), (right - left, bottom - top))), (left, top))
        if left < WORDS_FROM:                           # the others are for what is chosen
            end = min(right - 4, left + 190)
            _, colour, bright = image.crop((left + 4, top + 4, end, bottom - 4)).convert('RGB').convert('HSV').split()
            words = Image.composite(bright, Image.new('L', bright.size), colour.point(lambda v: 255 * (v < 70)))
            start, stop = longest(words)
            mask.paste(words.point(lambda v: v if v > FAINT else 0).crop((start, 0, stop, words.height)), (left + 4 + start, top + 4))
    out.paste((255, 255, 255, 255), (0, 0), mask)
    return out


def places_of(shape):
    """The boxes of a list, from their white shapes."""
    out, on = [], shape.convert('RGBA').load()
    lit = lambda x, y: x < shape.width and y < shape.height and on[x, y][3] > 100 and on[x, y][0] > 200
    for y in range(shape.height):
        for x in range(shape.width):
            if lit(x, y) and not any(a <= x < c and b <= y < d for a, b, c, d in out):
                right, bottom = x, y
                while lit(right, y):
                    right += 1
                while lit(x, bottom):
                    bottom += 1
                if right - x > 20:
                    out.append((x, y, right, bottom))
    return out


def training(native, parts, tools):
    from PIL import Image, ImageDraw
    S, frame = native.sprites, play_frames(parts)['single']
    for n, x in LANES.items():
        w, h = S[n].size
        beside, end, edge = KEYS_END
        lane, box = frame.crop((x, 0, x + w, h)), Image.new('L', (w, h))
        lane.paste((0, 0, 0, 0), (edge, beside, w, h) if not x else (0, beside, w - edge, h))
        lane.paste((0, 0, 0, 0), (0, end, w, h))
        ImageDraw.Draw(box).polygon([(w - 1 - a if x else a, b) for a, b in OPTION_BOX], fill=255)
        lane.paste(tools.bluer(native.image(n)), (0, 0), box)
        S[n].image = lane
    S[LIST].image = boxed(native.image(LIST), places_of(native.image(LIST_SHAPE)), parts, tools)
    S[ROSE].image = tools.bluer(S[ROSE].image)
    for n in PLAIN:
        S[n].image = boxed(native.image(n), [(0, 0, *S[n].size)], parts, tools)
    for n in ORANGE:
        S[n].image = golden(native.image(n))


def moving(back, parts, tools):
    """Over the arcade's still picture what moves behind its other screens: EXPERT's rings that go off into the distance, mode
    select's two rulers, the title's stars and their map."""
    import sirius_screens
    N, still, title = tools.N, back.records, parts['title']
    ring = parts['expert'].animations['X_BORDER']       # there in a band 200 high, here on the whole screen
    ring = N.Animation([r.moved(0, 240 - ring.middle[1]) for r in ring.records], ring.length)
    rulers = sirius_screens.ruler_pass(parts['mode'], tools)[1]
    back.length = title.animations['TITLE_TAIKI'].length
    for r in still:
        r.end = back.length
    passes = lambda what, x, light: [tools.still(what, x, 240, t, t + PASS, kind=N.ANIMATION, blend=2, pivot=(320, 240), alpha=((t, 100 << 8 | light),)) for t in range(0, back.length, PASS)]
    back.records = passes(ring, *RINGS) + passes(rulers, 320, 100) + title.taken('TITLE_TAIKI', 'X_STAR', 'X_STAR_MAP') + still


def records(native, parts, tools):
    S, art = native.sprites, parts['mselect']
    moving(native.animations[BEHIND], parts, tools)
    list_rows(native, *(art.image(name).crop((120, 0, 121, ROW)) for name in ('LISTB', 'LISTR')))
    window = tools.framed(art.image('SCO_DATA_W'), S[SCORES].size)
    window.alpha_composite(art.image('SCO_DATA_FONT'), (8, 3))
    S[SCORES].image = window


def list_rows(native, plain, lit):
    """The rows behind RECORDS's songs, of a column of an ordinary one and of the chosen one's."""
    from PIL import Image
    S = native.sprites
    size = S[ROWS].size
    old, out = native.image(ROWS).convert('RGB'), Image.new('RGBA', size)
    grey, blue = (column.resize((size[0], ROW)) for column in (plain, lit))
    for y in range(0, size[1], ROW):
        chosen = max(old.getpixel((9, min(y + ROW // 2, size[1] - 1)))) > 60
        out.paste(blue if chosen else grey, (0, y))
    for end in (0, ROOM[0]), (ROOM[1], size[1]):
        out.paste((0, 0, 0, 0), (0, end[0], size[0], end[1]))
    S[ROWS].image = out
    for a in native.animations:
        for r in a.records:
            if r.what is S[ROWS]:
                r.keys[2] = [(t, v if v & 255 == 0 else SHOWN) for t, v in r.keys[2]]


def data_page(parts):
    data = parts['card'].image(PAGE)
    return data.crop((2, FROM, data.width - 2, data.height - 2))


def panels(page, data, places, row):
    """Windows of a picture where the game writes: in SIRIUS's look the arcade's data page."""
    from PIL import ImageDraw
    page = page.copy()
    draw = ImageDraw.Draw(page)
    for (left, top, right, bottom), rows in places:
        page.paste(data.resize((right - left, bottom - top)), (left, top))
        draw.rectangle((left, top, right - 1, bottom - 1), outline=(190, 208, 216, 255))
        for y in range(top + row - 1, bottom - 4, row) if rows else ():
            draw.line((left + 6, y, right - 7, y), (150, 172, 184, 255))
    return page


def labels(words, places):
    """What a page is about (sirius_letters.label) beside its heading: {sprite: word}, the next one is its flash if that is the word's
    white shape; places: {the game's callback: how much further right and lower}."""
    def change(native, parts, tools):
        from PIL import Image
        for n, word in words.items():
            text, out = sirius_letters.label(parts['expert'], word), Image.new('RGBA', native.sprites[n].size)
            out.alpha_composite(text, (0, (out.height - text.height) // 2))
            native.sprites[n].image = out
            if word != 'BLACK ANOTHER' and len(places) > 2:
                native.sprites[n + 1].image = white_of(out)
        for a in native.animations:
            a.records = [r.moved(*places[r.what]) if r.kind == CALLBACK and r.what in places and r.keys[0][0][2] < 60 else r for r in a.records]
    return change


def beside_help(native, parts, tools):
    """What hangs from the corner's bar only under SORT BY, as the help line reaches that far."""
    from PIL import ImageDraw
    name, whole = 'TIME_REMAIN2', parts['mode']
    corner = tools.N.Sprite(whole.image(name).convert('RGBA').copy())
    draw = ImageDraw.Draw(corner.image)
    width, height = corner.image.size
    draw.rectangle((0, BAR, width, height), (0, 0, 0, 0))
    draw.polygon([(HANGS, BAR), (HANGS + 9, height - 1), (width - 10, height - 1), (width - 1, BAR)], (0, 0, 0, 255))
    for a in native.animations:
        a.records = [replace(r, what=corner) if r.what is whole.sprites[name] else r for r in a.records]


def without_rivals(native):
    """The window over RECORDS with two choices, in its middle (launcher/main.c, records_window)."""
    window, rival = native.animations[RECORDS_WINDOW].records, native.sprites[RIVAL_RECORDS]
    window = [r for r in window if r.what is not rival and not (r.kind == CALLBACK and r.what in (2, 5))]
    choices = [r for r in window if r.kind == CALLBACK or r.what in native.sprites[RIVAL_RECORDS + 1:RIVAL_RECORDS + 3]]
    if len(choices) != 6:
        raise ValueError('unknown container %d' % RECORDS)
    native.animations[RECORDS_WINDOW].records = [r.moved(-CHOICE // 2, 0) if r in choices else r for r in window]


def hers(native, number):
    """A sprite in EMPRESS's own colours."""
    changed, native.palettes = native.palettes, {}
    try:
        return native.image(number).convert('RGBA')
    finally:
        native.palettes = changed


def kept_hers(native, *numbers):
    """Sprites that stay as EMPRESS has them."""
    for n in numbers:
        native.sprites[n].image = hers(native, n)


def meant(native, number):
    """Before a screen of any look is made: what its colour says something about."""
    kept_hers(native, *MEANT.get(number, ()))


def her_reds(native, numbers, recoloured):
    """Where a colour says something, full reds and purples stay EMPRESS's; the letters beside them are recoloured with the screen."""
    import numpy as np
    from PIL import Image
    for n in numbers:
        out, own = (np.array(image.convert('RGBA')) for image in (recoloured(n), hers(native, n)))
        hue, strength, _ = np.moveaxis(np.asarray(Image.fromarray(own).convert('RGB').convert('HSV')).astype(int), -1, 0)
        back = (strength > REDS[2]) & ((hue >= REDS[0]) | (hue <= REDS[1]))
        out[back] = own[back]
        native.sprites[n].image = Image.fromarray(out)


def statistics(native, parts, tools):
    from PIL import Image
    name = native.image(FREE_STATS).convert('RGBA')
    bright = name.convert('L')
    most = max(1, bright.getextrema()[1])
    native.sprites[FREE_STATS].image = Image.merge('RGBA', [bright.point(lambda v: min(255, v * 235 // most))] * 3 + [name.getchannel('A')])


def half_red(number):
    """The lights of a container wholly in the arcade's blue."""
    def change(native, parts, tools):
        for n in HALF_RED[number]:
            native.sprites[n].image = tools.hued(native.image(n), tools.BLUE / 360)
    return change


def statistics_reds(native, parts, tools):
    from sirius_screens import rosy
    her_reds(native, STATISTICS_REDS, lambda n: tools.bluer(native.image(n), lambda colours: rosy(tools.blue(colours))))


def setup(native, parts, tools):
    from PIL import Image, ImageDraw
    S, art = native.sprites, parts['opt_select']
    bar = art.image('OP_GLOW_EASY')
    bar = bar.crop(bar.getbbox())
    plain = bar.crop((3, 0, 6, bar.height))
    def gold(size):
        out = Image.new('RGBA', size, (0, 0, 0, 255))
        out.paste(plain.resize((size[0] - 4, size[1] - 4), Image.BICUBIC), (2, 2))
        ImageDraw.Draw(out).rectangle((1, 1, size[0] - 2, size[1] - 2), outline=(255, 245, 190, 255))
        return out
    for lit, dark in PLATES.items():
        words, size = native.image(dark).convert('L'), S[lit].size
        S[lit].image = gold(size)
        S[lit].image.paste((0, 0, 0, 255), (0, 0), words)
        S[dark].image = Image.new('RGBA', size, (0, 0, 0, 255))
        S[dark].image.paste((255, 255, 255, 255), (0, 0), words)
        ImageDraw.Draw(S[dark].image).rectangle((1, 1, size[0] - 2, size[1] - 2), outline=WINDOW)
    S[NOTICE].image = gold(S[NOTICE].size)
    chosen = {id(S[n]) for n in PLATES}
    def lit(r):
        """The plate, and once it is there its own light over it, in the time of the arcade's chosen difficulty: its letters stay black."""
        whole = all(v & 255 >= 50 for _, v in r.keys[2])
        since = r.start if whole else max(t for t, _ in r.keys[2])
        times = range(since, since + (r.end - since) // PULSE * PULSE + 1, PULSE // 2)
        plate = replace(r, keys=[*r.keys[:2], [], *r.keys[3:]]) if whole else r
        light = replace(r, start=since, keys=[*r.keys[:2], [(t, 100 << 8 | n % 2 * PULSE_LIGHT) for n, t in enumerate(times)], []])
        return [light, plate][len(times) < 2:]                      # the first record is the topmost
    for a in native.animations:
        a.records = [made for r in a.records for made in (lit(r) if id(r.what) in chosen and r.blend else [r])]


def free_window(native, art, tools):
    """NOW SETTING: the arcade's score window, whose darkness shows what is behind it."""
    S = native.sprites
    S[NOW_SETTING].image = tools.framed(art.image('SCO_DATA_W'), S[NOW_SETTING].size)
    for a in native.animations:
        a.records = [replace(r, keys=[*r.keys[:2], [(t, v if v & 255 == 0 else 15 << 8 | 85) for t, v in r.keys[2]], *r.keys[3:]]) if r.what is S[NOW_SETTING] else r
                     for r in a.records]


REDS = 188, 6, 150                                       # from purple to red, of 256 hues; and how strong
# the judgements' boxes and the DJ LEVELs', in the colours of their ring and bars; ANOTHER in the lines below; its tabs that are shut and their cross
STATISTICS_REDS = 11, 309, 268, 271, 282, 285
# EMPRESS's pictures whose colour has a meaning, by container; in every look as she has them, whatever its hue
MEANT = {29: (36,),                                     # the PERFECT GREAT that flashes
         294: (101, 102, 176, 197, 223),                # ANOTHER that is shut, the lines through what cannot be chosen
         303: (228,),                                   # a FULL COMBO's F
         305: (100, 115, 138, 139, 140, 146),           # 10th and 9th dan (the arcades' are as red), D, E, F, FULL COMBO
         306: (330, 332, 336, 347, 363, 417),           # the cross and ANOTHER of shut tabs, the two dans, PERFECT GREAT
         309: (11, 27),                                 # the warnings about the controllers
         312: (48,),                                    # the light on a window
         453: (125,),                                   # .. and on the list
         454: (193, 270, 285, 421, 422, 450)}           # ANOTHER, the two dans, what is compared with a rival while it is off
HALF_RED = {304: (262,), 307: (3,)}                     # lights of which only the darker part would be blue


CHANGES = {193: (options,), 453: (customize,), 294: (training,), 296: (framed(19, front=True),), RECORDS: (records, labels(RECORDS_WORDS, {22: (112, -3), 23: (83, -2)}), framed(40, front=True), beside_help),
           306: (statistics, statistics_reds, labels(STATISTICS_WORDS, {0: (147, -15), 1: (147, -15), 2: (172, -17), 3: (172, -17)}), framed(8, 25)), 309: (setup,), **{n: (half_red(n),) for n in HALF_RED}}
