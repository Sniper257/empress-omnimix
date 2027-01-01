"""What was left of EMPRESS herself on the other screens: her hearts, wings, butterfly, crest and name. Where the arcade has a
picture for the place it stands there, elsewhere something put together from its art."""
from dataclasses import replace

import sirius_setup
import sirius_warning
from native_anim import ANIMATION, SPRITE

FOLDERS = 'hiscore', 'd_result', 'boss', 'card', 'gameover', 'howto', 'djlevel'
WHITE, BLACK = (255, 255, 255, 255), (0, 0, 0, 255)


def cleared(image, box, source):
    """A place filled with the column `source` beside it."""
    left, top, right, bottom = box
    image.paste(image.crop((source, top, source + 1, bottom)).resize((right - left, bottom - top)), (left, top))
    return image


def centred(image, size):
    from sirius_rest import fitted
    return fitted(image, size)


def white_of(image):
    """An image's shape, for the flash over it."""
    from PIL import Image
    out = Image.new('RGBA', image.size, (255, 255, 255, 0))
    out.putalpha(image.getchannel('A'))
    return out


def lettering(image, size):
    """A picture as the game wants it: first its white shape is taken from the screen, then the picture on black added."""
    from PIL import Image
    image = centred(image, size)
    out, shape = Image.new('RGBA', size, BLACK), Image.new('RGBA', size, BLACK)
    out.alpha_composite(image)
    shape.paste(WHITE, (0, 0), image.getchannel('A'))
    return out, shape


def lights(*numbers):
    """The small light that runs along EMPRESS's lines, a heart or a gem."""
    def change(native, parts, tools):
        for n in numbers:
            native.sprites[n].image = lettering(parts['hiscore'].image('MARU'), native.sprites[n].size)[0]
    return change


STARS = {(640, 280), (640, 220)}, (640, 128)            # the sizes of EMPRESS's star fields; the sparkles on her bars


def drifting(parts, start, come, end):
    """The arcade's stars between two frames: they rise 200 px and give way to the same ones below; before, from `start` to `come`,
    they appear."""
    going, coming = parts['title'].animations['X_STAR'].records[:2]
    x = going.keys[0][0][1]
    layer = lambda r, first, last, ys, light: replace(r, start=first, end=last, keys=[
        [(first, x, ys[0], 0), (last, x, ys[1], 0)], [(first, 100, 100, 0)], [(first, 100 << 8 | light[0]), (last, 100 << 8 | light[1])], []])
    out = [layer(going, come, end, (0, -200), (50, 1)), layer(coming, come, end, (200, 0), (1, 50))]
    return out + ([layer(going, start, come, (0, 0), (1, 50))] if start < come else [])


def stars(native, parts):
    """The arcade's stars for hers, which roll upwards without end."""
    import numpy as np
    fields = {}
    for s in native.sprites:
        if not s.image and (s.size in STARS[0] or s.size == STARS[1]):
            light = np.asarray(native.image(s).convert('L'))
            if light.mean() < 14 and .0003 < (light > 120).mean() < .03:
                fields[id(s)] = s.size
    rolling = {id(a): fields[id(a.records[0].what)] for a in native.animations if a.records and all(id(r.what) in fields for r in a.records)}
    for a in native.animations:
        hers = [r for r in a.records if r.kind == ANIMATION and id(r.what) in rolling]
        if not hers:
            continue
        at = next(n for n, r in enumerate(a.records) if r is hers[0])
        sky = [r for r in hers if rolling[id(r.what)] in STARS[0]]
        long = max(sky, key=lambda r: r.end - r.start, default=None)
        own = drifting(parts, min(r.start for r in sky), long.start, long.end) if sky else []
        a.records = a.records[:at] + own + [r for r in a.records[at:] if not any(r is h for h in hers)]
    shown = {id(r.what) for a in native.animations for r in a.records if r.kind == ANIMATION}
    for a in native.animations:
        if id(a) in rolling and id(a) not in shown:
            a.records = []


def without(*animations):
    def change(native, parts, tools):
        for n in animations:
            native.animations[n].records = []
    return change


# Class results (30): failed and passed; the ranks, {ours: (the arcade's, where the white shape is)}
SIGNS = '1P_FUGOKAKU', '1P_GOKAKU', '2P_FUGOKAKU', '2P_GOKAKU'    # animations 0 to 3
RANKS = {9: ('DAN', 30), 10: ('DAN1', 13), 11: ('DAN10', 12), **{10 + 2 * n: ('DAN%d' % n, 11 + 2 * n) for n in range(2, 10)},
         31: ('DANSYO', 32), 33: ('DEN', 34), 35: ('KAI', 36), 37: ('KYU', 38), 44: ('DANI', 45)}


# The screens: the class's name and the rank stand in one line before a flare, where EMPRESS had two lines and flourishes
CLASS_SCREENS, CLASS_TITLE = {4: 'DAN_RESULT_SP', 5: 'DAN_RESULT_DP'}, (*range(39, 46), 96)
LABELS, WIDER = {48: 'PLAYER01', 46: 'PLAYER02'}, 12    # their white shapes after them; the arcade's second one is wider
TOTAL, TOTAL_PARTS, TOTAL_NAME = 6, {'X_PLAYER01': 11, 'X_PLAYER02': 12, 'X_PIKA_GREAT': 10}, 2     # total result (29): the animations with the numbers, the game's callback for the mode's name
TOTAL_MODES = {19: 'CLASS', 21: 'BEGINNER', 23: 'STANDARD', 25: 'HAZARD', 27: 'EXPERT', 29: 'FREE'}
RANK_AT = {0: (109, -28), 2: (109, -28), 1: (114, -28), 3: (114, -28)}


def joined(images):
    from PIL import Image
    out, x = Image.new('RGBA', (sum(i.width for i in images), max(i.height for i in images))), 0
    for i in images:
        out.paste(i, (x, 0))
        x += i.width
    return out


def total_result(native, parts, tools):
    """The arcade's screen, around the numbers that the game draws."""
    A, art = native.animations, parts['djlevel']
    own = {id(art.animations[name]): A[n] for name, n in TOTAL_PARTS.items()}
    A[TOTAL].records = [replace(r, what=TOTAL_NAME) if r.kind == tools.CALLBACK else replace(r, what=own.get(id(r.what), r.what)) for r in art.animations['BG_FRAME'].records]
    for n, name in TOTAL_MODES.items():
        native.sprites[n].image = art.image('M_' + name)


def class_result(native, parts, tools):
    from PIL import Image
    S, art = native.sprites, parts['d_result']
    for n, name in enumerate(SIGNS):
        native.animations[n].records = art.animations[name].records
    for n, (name, shape) in RANKS.items():
        S[n].image, S[shape].image = lettering(art.image(name), S[n].size)
    for n, name in LABELS.items():
        width, height = S[n].size
        more = WIDER if name == 'PLAYER02' else 0
        label = Image.new('RGBA', (width + more, height))
        for picture, y in (name, 8), ('PLAY_CLRE', 19):
            picture = art.image(picture)
            picture = picture.crop(picture.convert('L').getbbox())
            label.paste(picture, (1 if name == 'PLAYER01' else label.width - picture.width, y))
        S[n].image, S[n + 1].image = label, white_of(label)
        for a in native.animations:
            a.records = [replace(r, pivot=(r.pivot[0] + more, r.pivot[1])) if r.what is S[n] or r.what is S[n + 1] else r for r in a.records]
    hers = {id(S[n]) for n in CLASS_TITLE}
    for n, name in CLASS_SCREENS.items():
        a, arcade = native.animations[n], art.animations[name]
        title = [r for r in arcade.records if art.named(r) == 'DANI']
        flare = [r for r in arcade.records if (art.named(r) or '').startswith('BLUE_CRACK')]
        kept = [r.moved(*RANK_AT[r.what]) if r.kind == tools.CALLBACK and r.what in RANK_AT else r for r in a.records if id(r.what) not in hers]
        rank = [k for k, r in enumerate(kept) if r.kind == tools.CALLBACK and r.what in RANK_AT][-1] + 1
        a.records = kept[:rank] + title + flare + kept[rank:]


# Course ranking (451): the arcade's own, whose bar says SIRIUS TOP5 PLAYERS, PLAY STYLE and DIFFICULTY
MEDALS, FIRST_MEDAL = ('1ST', '2ND', '3RD', '4TH', '5TH'), 5
BAR, BAR_AT, BACK, ON_BAR = 3, 43, 0, (250, 251, 271, 272)
NAMES = {233: 'DP_BUMON', 235: 'DIF_ANOTHER', 237: 'DIF_NORMAL', 239: 'DIF_HYPER', 241: 'SP_BUMON'}
PLATE = 526, 56, 630, 75                                # under the difficulty, which the game adds to what is there
LOWER = {0: 27, 3: 4}                                   # animations that say where the course's name and the style stand


def ranking(native, parts, tools):
    from PIL import Image, ImageDraw
    S, art = native.sprites, parts['hiscore']
    for i, name in enumerate(MEDALS):
        n = FIRST_MEDAL + 2 * i
        S[n].image, S[n + 1].image = centred(art.image(name), S[n].size), lettering(art.image(name), S[n].size)[1]
    for n, name in NAMES.items():
        S[n].image, S[n + 1].image = lettering(art.image(name), S[n].size)
    S[BACK].image, S[BAR].image = art.image('ALL_BG02'), art.image('ALL_BG01')
    ImageDraw.Draw(S[BAR].image).rectangle(PLATE, (6, 14, 40, 255), (120, 150, 190, 255))
    for n in ON_BAR:
        S[n].image = Image.new('RGBA', S[n].size)
    for r in (r for a in native.animations for r in a.records if r.what is S[BAR]):
        r.pivot, r.keys[0] = (320, S[BAR].image.height // 2), [(t, x, BAR_AT, z) for t, x, _, z in r.keys[0]]
    for n, down in LOWER.items():
        native.animations[n].records = [r.moved(0, down) for r in native.animations[n].records]


# Statistics (306): where the game writes: a panel, whether each of its rows has a line
PANELS = ((24, 90, 287, 249), True), ((16, 256, 293, 276), False), ((16, 276, 246, 417), True), ((302, 90, 625, 147), True), \
    ((302, 155, 627, 219), False), ((302, 224, 627, 310), False), ((265, 316, 462, 335), False), ((265, 335, 626, 421), False)
ROW = 20


def panels(page):
    from PIL import Image, ImageDraw
    over = Image.new('RGBA', page.size)
    draw = ImageDraw.Draw(over)
    for (left, top, right, bottom), rows in PANELS:
        draw.rectangle((left, top, right - 1, bottom - 1), (0, 8, 28, 150))
        for y in (top, *(range(top + ROW - 1, bottom - 4, ROW) if rows else ())):
            draw.line((left, y, right - 1, y), (110, 190, 255, 100))
    return Image.alpha_composite(page, over)


# OPTIONS (193): the picture for the brightness, the play screen, what the vibration moves
TITLE, WIDE_TITLE, PREVIEW, EMBLEM = 14, 13, 33, 34           # MOVIE ASPECT shows the title at 4:3 and, narrower with more beside it, at 16:9


def options(native, parts, tools):
    from PIL import Image, ImageDraw
    S = native.sprites
    page, logo = sirius_setup.backdrop(parts[sirius_setup.FOLDER], True), parts['gameover'].image('TITLE1')
    logo = logo.resize((460, logo.height * 460 // logo.width), Image.LANCZOS)
    page.alpha_composite(logo, (90, 240 - logo.height // 2))
    for n, x in ((TITLE, 80), (WIDE_TITLE, 18)):
        S[n].image = page.crop((x, 0, 640 - x, 480)).resize(S[n].size, Image.LANCZOS)
    old = native.image(PREVIEW).convert('RGB')
    size, pixel = old.size, old.load()
    view = sirius_setup.previews(parts)[sirius_setup.WIDE].resize(size, Image.LANCZOS).convert('L').convert('RGBA')
    box = [(x, y) for y in range(size[1]) for x in range(size[0]) if pixel[x, y][0] > 200 > 90 > pixel[x, y][2]]
    if box:                                             # the orange one, round what the setting moves
        xs, ys = zip(*box)
        ImageDraw.Draw(view).rounded_rectangle((min(xs), min(ys), max(xs), max(ys)), 5, outline=(255, 210, 60, 255), width=2)
    S[PREVIEW].image = view
    mark = parts['result'].image('DE_S_MARK00').convert('RGBa').convert('RGB').point(lambda v: min(255, v * 5 // 2))
    S[EMBLEM].image = centred(mark.convert('RGBA'), S[EMBLEM].size)


# HOW TO PLAY (192): the arcade's own from the first frame to the last, with its Charge Note and Backspin Scratch. The game plays
# this one animation for as long as it is
HOW_TO_PLAY = 1


def how_to_play(data, parts, tools):
    native, whole = tools.N.Native(data), parts['howto'].animations['HOWTOPLAY']
    for a in native.animations:
        a.records = []
    native.animations[HOW_TO_PLAY] = whole
    native.sprites, seen, left = [], {id(whole)}, [whole]
    while left:
        for r in left.pop().records:
            if id(r.what) not in seen:
                seen.add(id(r.what))
                if r.kind == ANIMATION:
                    left.append(r.what)
                    native.animations.append(r.what)
                elif r.kind == SPRITE:
                    native.sprites.append(r.what)
    return native.packed()


# Bars and buttons of EMPRESS's with something of hers in a corner: {container: {sprite: ((place, the column that fills it), ..)}}
CORNERS = {296: {221: (((4, 6, 18, 28), 3),)},
           305: {23: (((520, 1, 606, 13), 300),)}}
SCROLL_BARS, BAR_PLACE = {437: (3, 4), 305: (6,)}, (21, 249, 3, 11)    # a gem on a ribbon at both ends; the bar itself


def plain_bar(image):
    from PIL import Image
    top, foot, left, right = BAR_PLACE
    out, middle, edge = Image.new('RGBA', image.size), image.height // 2, image.getpixel((left, image.height // 2))
    out.paste(image.crop((0, middle, image.width, middle + 1)).resize((image.width, foot - top)), (0, top))
    for y in top, foot - 2:
        out.paste(edge, (left, y, right, y + 2))
    return out


def corners(number):
    def change(native, parts, tools):
        for n, places in CORNERS.get(number, {}).items():
            image = native.image(n)
            for box, source in places:
                cleared(image, box, source)
            native.sprites[n].image = tools.bluer(image)
        for n in SCROLL_BARS.get(number, ()):
            image = native.image(n)
            native.sprites[n].image = tools.bluer(plain_bar(image))
    return change


# TRAINING (294): the wings that open over it and beside its name, the crest behind its window
WINGS = 48, 49, 50, 51


def training(native, parts, tools):
    without(38)(native, parts, tools)
    S = native.sprites
    wings = {id(S[n]) for n in WINGS}
    for a in native.animations:
        a.records = [r for r in a.records if id(r.what) not in wings]
    S[17].image = cleared(native.image(17), (4, 4, S[17].size[0] - 4, S[17].size[1] - 4), 3)


def cabinet(native, parts, tools):
    """The arcade's, as large as there and as high as its card screen has it: on the backdrop's beam, which there it stands 1 px further right of."""
    machine, card = native.sprites[26], parts['card']
    place = next(r for r in card.animations['CARD_BG'].records if card.named(r) == 'KYOTAI')
    _, _, y, _ = place.keys[0][0]
    x = 322
    machine.image, machine.alone = card.image('KYOTAI'), True
    for r in (r for a in native.animations for r in a.records if r.what is machine):
        r.pivot, r.keys[0] = place.pivot, [(t, x, y, z) for t, _, _, z in r.keys[0]]


GONE = {3: (15, 21), 459: (0, 81)}                      # animations of hers: the turning heart, the name on the title, the winged button


def records(native, parts, tools):
    corners(305)(native, parts, tools)
    A, back = native.animations, native.sprites[0]      # the gems that come and go before the backdrop
    A[1].records = [r for r in A[1].records if r.what is back]


CHANGES = {29: (total_result,), 30: (class_result,), 193: (options,), 196: (lights(27),), 294: (training,), 296: (corners(296),), 305: (records,),
           309: (cabinet,), 437: (lights(52), corners(437)), 451: (ranking,), 454: (lights(79),)}


# WHICH MODE MATCHES YOU? and its like: the arcade has a picture of one, which it never shows
SAYINGS = {196: 28, 307: 39, 437: 53, 454: 184, 455: 112, 457: 368}


def changed(number, native, parts, tools):
    if number in SAYINGS:
        from PIL import Image
        said = native.sprites[SAYINGS[number]]
        said.image = Image.new('RGBA', said.size)
    for change in CHANGES.get(number, ()):
        change(native, parts, tools)


# Messages and small windows that are otherwise only recoloured, painted in place: the picture that is there -> ours
NAME_AT = {1: (320, 178), 2: (320, 180), 8: (186, 56), 9: (186, 54), 23: (186, 68), 24: (186, 68), 27: (146, 61)}      # of a patch with `16 EMPRESS`
LINE, SIX, NAME_END, EDGE = 22, 12, 118, 122            # its height; in it the 6 and the end; what a window's own frame takes
CUT = {'S': (105, 118), 'R': (69, 83), 'E': (30, 41), 'M': (41, 57)}     # letters of EMPRESS that other names have too
WIDTHS = {'7': 11, '8': 12, ' ': 6, 'I': 5, 'U': 13, 'O': 17, 'T': 13, 'A': 15, 'N': 15, 'H': 14, '9': 12, 'L': 11, 'C': 16}


def letter(which):
    """The ones that the patch does not have, in its strokes."""
    from PIL import Image, ImageDraw
    k = 8
    out = Image.new('L', (WIDTHS[which] * k, LINE * k))
    draw, top, foot, w = ImageDraw.Draw(out), 4 * k, 18 * k, 14
    if which == 'I':
        draw.rectangle((2 * k - 2, top, 2 * k + w - 2, foot), 255)
    elif which == '7':
        draw.line((k, top + w // 2, 10 * k, top + w // 2), 255, w)
        draw.line((10 * k - w // 2, top + w // 2, 4 * k, foot), 255, w)
    elif which == 'U':
        left, right = k + w // 2, 11 * k
        draw.line((left, top, left, 13 * k), 255, w)
        draw.line((right, top, right, 13 * k), 255, w)
        draw.arc((k, foot - 11 * k + 6, 11 * k + w // 2, foot), 0, 180, 255, w)
    elif which == '8':
        draw.ellipse((2 * k, top, 9 * k, 11 * k), outline=255, width=w)
        draw.ellipse((k, 10 * k - 4, 10 * k, foot), outline=255, width=w)
    elif which == '9':
        draw.ellipse((k, top, 10 * k, 12 * k), outline=255, width=w)
        draw.line((10 * k - w // 2, 8 * k, 6 * k, foot), 255, w)
    elif which == 'L':
        draw.rectangle((k, top, k + w - 2, foot), 255)
        draw.rectangle((k, foot - w + 2, 10 * k, foot), 255)
    elif which == 'C':
        draw.arc((k, top - 2, 15 * k + 4, foot + 2), 45, 315, 255, w)
    elif which == 'O':
        draw.ellipse((k, top - 2, 15 * k + 4, foot + 2), outline=255, width=w)
    elif which == 'T':
        draw.rectangle((k, top, 12 * k, top + w - 2), 255)
        draw.rectangle((6 * k - 3, top, 6 * k + w - 3, foot), 255)
    elif which == 'A':
        draw.line((k + 4, foot, 7 * k, top, 13 * k - 4, foot), 255, w)
        draw.line((4 * k, 14 * k - 4, 10 * k, 14 * k - 4), 255, w)
    elif which in 'NH':
        end = WIDTHS[which] * k - k - w
        for left in k, end:
            draw.rectangle((left, top, left + w - 2, foot), 255)
        draw.line((k + w // 2, top, end + w // 2, foot) if which == 'N' else (k, 11 * k, end, 11 * k), 255, w)
    return Image.merge('RGB', [out.resize((WIDTHS[which], LINE), Image.BOX)] * 3)


def renamed(at, framed, title='7 SIRIUS'):
    """EMPRESS's name in a message as another's, from the 6 on; the line in the middle again."""
    from PIL import Image

    def change(image):
        x, y = at
        edge = EDGE if framed else 0
        line = image.crop((edge, y, image.width - edge, y + LINE)).convert('RGB')
        x -= edge
        patch = line.crop((x, 0, x + 120, LINE))
        name = [patch.crop((CUT[c][0], 0, CUT[c][1], LINE)) if c in CUT else letter(c) for c in title]
        parts = [line.crop((0, 0, x + SIX, LINE)), *name, line.crop((x + NAME_END, 0, line.width, LINE))]
        whole = joined([p.convert('RGBA') for p in parts])
        if whole.width > line.width:                    # without the room beside it, narrower if that is not enough
            left, _, right, _ = whole.convert('L').point(lambda v: 255 * (v > 60)).getbbox()
            whole = whole.crop((left, 0, right, whole.height))
            whole = whole if whole.width <= line.width else whole.resize((line.width, whole.height), Image.LANCZOS)
        moved = (line.width - whole.width) // 2
        out, new = image.copy(), centred(whole.crop((0, 0, whole.width, LINE)), (whole.width, LINE))
        out.paste(BLACK, (edge, y, image.width - edge, y + LINE))
        out.paste(new, (edge + moved, y))
        return out
    return change


def words_on(back, words, around=(0, 10, 40)):
    from PIL import ImageFilter
    out = back()
    out.paste((*around, 255), (0, 0), words.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(3)))
    out.paste(WHITE, (0, 0), words)
    return out


ONE_PLAYER = 95, 105, 545, 385                          # where its words are


def warning(back, mark=(70, 170, 255), around=(0, 10, 40), clean=lambda words: words, up=0):
    """The page for one player only: EMPRESS's words on the arcade's page; mark: the colour of the exclamation mark, up: how much higher
    than behind WARNING it stands; around: the colour of what is round the words; clean: what is done to these."""
    def marked():
        from PIL import ImageDraw
        out = back()
        draw = ImageDraw.Draw(out)
        draw.polygon(((312, 82 - up), (328, 82 - up), (323, 142 - up), (317, 142 - up)), (*mark, 255))
        draw.ellipse((313, 148 - up, 327, 162 - up), (*mark, 255))
        return out

    def change(image):
        return words_on(marked, clean(sirius_warning.lettering(image, ONE_PLAYER, True)), around)
    return change


# TUTORIAL's window (438): the gems and ribbons at the ends of its lines, {sprite: their places}, and the light on the gems
ENDS = {2: ((0, 10, 38, 40), (262, 10, 300, 40), (0, 170, 38, 208), (262, 170, 300, 208)),
        12: ((0, 0, 38, 34), (265, 0, 300, 34)), 13: ((0, 0, 38, 34), (262, 0, 300, 34))}
STARRY, GEM, PLAIN = 3, 11, 60


def ended(places):
    def change(image):
        for box in places:
            cleared(image, box, PLAIN)
        return image
    return change


def starry(stars):
    from PIL import Image
    out = Image.new('RGBA', stars.size, BLACK)          # it darkens what is behind the text
    out.alpha_composite(stars)
    return out


def painted(number, page, stars):
    """{sprite: what to do with its picture} for a container of texts and small windows."""
    if number == 198:
        return {0: warning(page), **{n: renamed(at, n < 3) for n, at in NAME_AT.items()}}
    if number == 310:
        return {14: lambda image: cleared(image, (3, 1, 143, 14), 30)}
    if number == 312:
        return {1: lambda image: cleared(image, (0, 0, *image.size), 0)}
    if number == 438:
        return {STARRY: lambda image: starry(stars(image.size)), GEM: lambda image: cleared(image, (0, 0, *image.size), 0),
                **{n: ended(places) for n, places in ENDS.items()}}
    return {}
