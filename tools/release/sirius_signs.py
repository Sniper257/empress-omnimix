"""OK and EXIT in the corner, the same on every screen: upright, in the letters of the arcade's 1st STAGE, which it shows in that
box (MU_1ST, MU_EXTRA of its song select), at the size and place song select gives them."""
from dataclasses import replace
from functools import lru_cache
from math import ceil

from native_anim import SPRITE, Sprite

CAP, HIGH, FINE = 31, 14, 8                             # high: MU_EXTRA's E and X, ours; drawn so much larger
STROKE, EDGE = 2 * CAP / HIGH, (19, 26, 52)             # two of our pixels; the arcade's dark edge
H = STROKE / 2
LETTERS = {                                             # width, lines
    'E': (14.5, [[(14.5, H), (H, H), (H, CAP - H), (14.5, CAP - H)], [(H, 15), (14, 15)]]),
    'X': (21, [[(H, 0), (21 - H, CAP)], [(21 - H, 0), (H, CAP)]]),
    'I': (STROKE, [[(H, 0), (H, CAP)]]),
    'T': (4 * STROKE, [[(0, H), (4 * STROKE, H)], [(2 * STROKE, 0), (2 * STROKE, CAP)]]),
    'K': (18.5, [[(H, 0), (H, CAP)], [(17, 0), (H + 1, 18)], [(7.5, 12.5), (16.4, CAP)]]),
    'O': (25, []),
}
# container: EXIT, OK (what follows each is the shape that is taken away under it), or without shapes
SHAPED = {193: (154, 160), 196: (30, 32), 197: (68, 70), 296: (226, 228), 304: (168, 171), 306: (310, 312), 307: (40, 42), 437: (54, 56),
          453: (164, 166), 454: (187, 189), 455: (151, 153), 457: (276, 278), 459: (128, 130)}
PLAIN = {303: (141, 142), 305: (67, 68)}
PLACES = {**SHAPED, **PLAIN}
GALLERY = {69: 'EXIT', 70: 'EXIT', 71: 'OK', 72: 'OK'}  # container 199, whose pictures keep their places: a word, its shape, the other
AT, SIZE, REACH = (494, 39), 80, 170                    # OK's middle; %; how far right of OK the row goes


@lru_cache(None)
def sign(word):
    """The word with its edge, white."""
    from PIL import Image, ImageChops, ImageDraw, ImageFilter
    k = HIGH * FINE / CAP
    places, room = [2], 2 * FINE                        # every letter begins on a pixel
    for c in word:
        places.append(places[-1] + ceil(LETTERS[c][0] * HIGH / CAP - .3) + 1)
    shape = Image.new('L', ((places[-1] + 1) * FINE, HIGH * FINE + 2 * room))
    draw = ImageDraw.Draw(shape)
    for c, place in zip(word, places):
        x, (width, lines) = place * FINE, LETTERS[c]
        if c == 'O':
            draw.ellipse((x, room - .4 * k, x + width * k, room + (CAP + .4) * k), 255)
            draw.ellipse((x + STROKE * k, room + (STROKE - .8) * k, x + (width - STROKE) * k, room + (CAP + .8 - STROKE) * k), 0)
        for line in lines:
            draw.line([(x + px * k, room + py * k) for px, py in line], 255, round(STROKE * k))
    for y in (0, room + HIGH * FINE):                   # slanting lines end level
        draw.rectangle((0, y, shape.width, y + room - 1), 0) if 'O' not in word else None
    size = shape.width // FINE, shape.height // FINE
    letters = shape.resize(size, Image.LANCZOS)
    under = shape.filter(ImageFilter.MaxFilter(2 * FINE + 1)).resize(size, Image.LANCZOS)
    out = Image.composite(Image.new('RGB', size, (255, 255, 255)), Image.new('RGB', size, EDGE), letters).convert('RGBA')
    out.putalpha(ImageChops.lighter(letters, under))
    return out


def corner(native, number, tools):
    """OK, EXIT and their buttons of a container's animations; the last one's, for a screen that has none."""
    from sirius_traces import white_of
    shaped = number in SHAPED
    exits, ok = PLACES[number]
    S, new, row = native.sprites, {}, []
    words = {id(S[exits]): 'EXIT', id(S[ok]): 'OK'}
    shapes = {id(S[exits + 1]): 'EXIT', id(S[ok + 1]): 'OK'} if shaped else {}

    def made(sprite):
        """(what stands for a sprite, by how much of its pivot)"""
        if id(sprite) not in new:
            word = words.get(id(sprite)) or shapes.get(id(sprite))
            if word:
                image = sign(word)
                image = white_of(image) if id(sprite) in shapes else image
            else:
                image = native.image(sprite).convert('RGBA')
                pad = image.width > image.height + 2
                image = tools.hued(tools.keypad(image), .56, 2, .02) if pad else tools.smaller(image, SIZE) if image.width > 16 else image
            new[id(sprite)] = Sprite(image), word
        return new[id(sprite)]

    for a in native.animations:
        place = {id(r): r.keys[0][-1][1:3] for r in a.records if r.kind == SPRITE and r.keys[0]}
        first = next((place[id(r)] for r in a.records if words.get(id(r.what)) == 'OK' and id(r) in place), None)
        if not first or first[0] < 400 or first[1] > 112:
            continue
        by, row = 100 if number in (303, 459) else SIZE, []      # those two are at their size
        for n, r in enumerate(a.records):
            x, y = place.get(id(r), (0, 0))
            if id(r) in place and 0 <= x - first[0] <= REACH and abs(y - first[1]) <= 3 and max(r.what.size) < 60:
                what, word = made(r.what) if by != 100 or id(r.what) in words or id(r.what) in shapes else (r.what, None)
                at = AT[0] + (x - first[0]) * by // 100 - x, AT[1] - first[1]
                pivot = (what.image.width // 2, what.image.height // 2) if word else r.pivot if by == 100 else tuple(p * by // 100 for p in r.pivot)
                a.records[n] = replace(r.moved(*at), what=what, pivot=pivot)
                row.append(a.records[n])
    return row


def in_place():
    """The gallery's, at EMPRESS's places."""
    from PIL import Image
    from sirius_traces import white_of
    out = {}
    for n, word in GALLERY.items():
        image = Image.new('RGBA', (45, 24) if word == 'EXIT' else (37, 24))
        own = sign(word)
        image.paste(own, ((image.width - own.width) // 2, (image.height - own.height) // 2))
        out[n] = image if n % 2 else white_of(image)
    return out
