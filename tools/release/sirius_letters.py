"""Words in the thin letters of the SIRIUS arcade's mode names, for the modes that it has no name of. The letters are
drawn here; their colours are the arcade's own, taken row by row from one of its names."""
from functools import lru_cache
from math import cos, hypot, pi, sin

HEIGHT, STROKE, GAP, FINE = 45, 3.5, 2.8, 6


def arc(x, y, rx, ry, start, end):
    """Points on an ellipse, degrees clockwise from the right."""
    steps = [start + (end - start) * k / 24 for k in range(25)]
    return [(x + rx * cos(a * pi / 180), y + ry * sin(a * pi / 180)) for a in steps]


def smooth(*points):
    """A curve through the points."""
    p, out = [points[0], *points, points[-1]], []
    for a, b, c, d in zip(p, p[1:], p[2:], p[3:]):
        for k in range(8):
            t = k / 8
            out.append(tuple(.5 * (2 * b[i] + (c[i] - a[i]) * t + (2 * a[i] - 5 * b[i] + 4 * c[i] - d[i]) * t * t +
                                   (3 * b[i] - a[i] - 3 * c[i] + d[i]) * t ** 3) for i in (0, 1)))
    return out + [points[-1]]


T, B = STROKE / 2, HEIGHT - STROKE / 2                  # the middle of the top and bottom strokes
ROUND = arc(16, 22.5, 14.5, 21, 0, 360)
BOWL = [(T, T), (9, T), *arc(9, 13, 8.5, 11.5, -90, 90), (T, 24.5)]
S = smooth((17.5, 11), (15, 3.8), (9.7, T), (4.2, 4), (T, 10.5), (4.2, 17), (10, 21.5), (15.6, 26), (18, 33), (15.5, 40.7), (9.7, B), (4, 40.7), (T, 33))
LETTERS = {                                             # width, lines
    ' ': (9, []),
    'A': (27, [[(T, HEIGHT), (13.5, 0), (27 - T, HEIGHT)], [(5.5, 32), (21.5, 32)]]),
    'B': (18, [[(T, 0), (T, HEIGHT)], [(T, T), (8, T), *arc(8, 11.5, 7, 10, -90, 90), (T, 21.5)], [(8, 21.5), *arc(8, 32.5, 8.5, 11, -90, 90), (T, B)]]),
    'C': (29, [arc(16, 22.5, 14.5, 21, -42, -318)]),
    'D': (24, [[(T, 0), (T, HEIGHT)], [(T, T), (7, T), *arc(7, 22.5, 15.5, 21, -90, 90), (T, B)]]),
    'E': (16, [[(16, T), (T, T), (T, B), (16, B)], [(T, 22), (15, 22)]]),
    'F': (16, [[(16, T), (T, T), (T, HEIGHT)], [(T, 22), (15, 22)]]),
    'G': (32, [[*arc(16, 22.5, 14.5, 21, -40, -355), (30.5, 25), (17, 25)]]),
    'H': (21, [[(T, 0), (T, HEIGHT)], [(21 - T, 0), (21 - T, HEIGHT)], [(T, 22), (21 - T, 22)]]),
    'I': (3, [[(T, 0), (T, HEIGHT)]]),
    'J': (15, [[(15 - T, 0), (15 - T, 32), *arc(7.5, 32, 6, 11.5, 0, 160)]]),
    'K': (20, [[(T, 0), (T, HEIGHT)], [(19, 0), (T, 26)], [(7, 20.5), (20 - T, HEIGHT)]]),
    'L': (14, [[(T, 0), (T, B), (14, B)]]),
    'M': (31, [[(T, HEIGHT), (5.5, 0), (15.5, HEIGHT - 3), (25.5, 0), (31 - T, HEIGHT)]]),
    'N': (20, [[(T, HEIGHT), (T, 2), (20 - T, HEIGHT - 2), (20 - T, 0)]]),
    'O': (32, [ROUND]),
    'P': (19, [[(T, 0), (T, HEIGHT)], BOWL]),
    'R': (19, [[(T, 0), (T, HEIGHT)], BOWL, [(9, 24.5), *arc(9, 32, 8.5, 7.5, -90, 0), (17.5, HEIGHT)]]),
    'S': (19.5, [S]),
    'T': (18, [[(0, T), (18, T)], [(9, T), (9, HEIGHT)]]),
    'U': (20, [[(T, 0), (T, 30), *arc(10, 31.5, 8.5, 12, 180, 0), (20 - T, 0)]]),
    'V': (24, [[(T, 0), (12, HEIGHT), (24 - T, 0)]]),
    'W': (34, [[(T, 0), (9.5, HEIGHT), (17, 3), (24.5, HEIGHT), (34 - T, 0)]]),
    'X': (22, [[(T, 0), (22 - T, HEIGHT)], [(22 - T, 0), (T, HEIGHT)]]),
    'Y': (22, [[(T, 0), (11, 25), (22 - T, 0)], [(11, 25), (11, HEIGHT)]]),
    'Z': (21, [[(1, T), (18.5, T), (2, B), (21, B)]]),
    '.': (5, [[(T, HEIGHT - 3.5), (T, HEIGHT)]]),
    '-': (13, [[(1, 24), (12, 24)]]),
    '&': (28, [smooth((27, HEIGHT - 1), (17, 29), (8, 16), (5.8, 9.5), (8, 3.6), (12.5, T), (17, 3.6), (19, 9), (16, 15.5), (8.5, 21), (3, 26.5),
                      (T, 33), (4, 40), (10.5, B), (17, 41.5), (22, 35), (24.5, 26))]),
}
CLOSER = {'TA': 9, 'AT': 9, 'RA': 2, 'LO': 2, 'IV': 1, 'VA': 10, 'AV': 10, 'LL': 0, 'LE': 0, 'RY': 1, 'FR': 1, 'OA': 3, 'AD': 1, 'ST': 0}


@lru_cache(None)
def mask(word, height, stroke):
    """The word's shape."""
    from PIL import Image, ImageDraw
    size, x, lines = height / HEIGHT, 0., []
    gap = GAP + 4 * (1 - size)
    for k, c in enumerate(word):
        wide, strokes = LETTERS[c]
        x -= CLOSER.get(word[k - 1:k + 1], 0) if k else 0
        lines += [[((x + px) * size * FINE, py * size * FINE) for px, py in line] for line in strokes]
        x += wide + gap
    out = Image.new('L', (int((x - gap) * size * FINE) + 1, int(height * FINE)))
    draw, w = ImageDraw.Draw(out), max(1, round(STROKE * stroke * FINE * (size + .25 * (1 - size))))
    for line in lines:
        draw.line(line, 255, w, joint='curve')
    return out.resize((-(-out.width // FINE), height), Image.BOX)


def gradient(image):
    """An arcade name's colour in the middle of its strokes in each of its rows, top to bottom, without the dark edge."""
    import numpy as np
    a = np.asarray(image).astype(float)
    rows = np.flatnonzero((a[:, :, 3] > 200).any(1))
    out = []
    for y in range(rows[0], rows[-1] + 1):
        row = a[y][a[y, :, 3] > 200][:, :3]
        out.append(tuple(int(v) for v in row[np.argsort(row.sum(1))[-max(1, len(row) // 2):]].mean(0)))
    light = [k for k, colour in enumerate(out) if sum(colour) > 300]
    return out[light[0]:light[-1] + 1]


def written(word, colours, height=HEIGHT, stroke=1.):
    from PIL import Image
    shape = mask(word, height, stroke)
    column = Image.new('RGB', (1, len(colours)))
    column.putdata(colours)
    out = column.resize((1, height), Image.BILINEAR).resize(shape.size).convert('RGBA')
    out.putalpha(shape)
    return out


def glowing(image, colour, room, width, strength):
    """An image with light around it, `room` larger on each side."""
    from PIL import Image, ImageFilter
    alpha = Image.new('L', (image.width + 2 * room, image.height + 2 * room))
    alpha.paste(image.getchannel('A'), (room, room))
    out = Image.new('RGBA', alpha.size, colour + (0,))
    out.putalpha(alpha.filter(ImageFilter.GaussianBlur(width)).point(lambda v: min(255, int(v * strength))))
    out.alpha_composite(image, (room, room))
    return out


def rounded(r, *points):
    """A line through the points with round corners."""
    out = [points[0]]
    for a, b, c in zip(points, points[1:], points[2:]):
        sides = [((q[0] - b[0]), (q[1] - b[1])) for q in (a, c)]
        long = [hypot(*side) for side in sides]
        turn = min(r, *(d / 2 if q not in (points[0], points[-1]) else d for q, d in zip((a, c), long)))
        (ax, ay), (cx, cy) = (((b[0] + side[0] * turn / d), (b[1] + side[1] * turn / d)) for side, d in zip(sides, long))
        for k in range(17):
            t = k / 16 * pi / 2
            # an ellipse's quarter between the two sides
            u, v = 1 - sin(t), 1 - cos(t)
            out.append((b[0] + (ax - b[0]) * u + (cx - b[0]) * v, b[1] + (ay - b[1]) * u + (cy - b[1]) * v))
    return out + [points[-1]]


# The arcade's headings (MODE, MUSIC, COURSE, LEAGUE SELECT, PARALLEL ROTATION) have wide letters with round shoulders and upright
# strokes WIDER than the level ones: drawn with one stroke, then widened. What ends at the top or the bottom runs over it, and is cut there.
HEADING, BOLD, WIDER, SPACE = 23, 4.3, 1.32, 3.
UP, LOW, MID, OVER = BOLD / 2, HEADING - BOLD / 2, HEADING / 2, HEADING + 4
STEM = [(UP, -4), (UP, OVER)]
HEADS = {                                               # width, lines
    ' ': (8, []),
    'A': (19, [[(.6, OVER), (8.6, -4)], [(18.4, OVER), (10.4, -4)], [(5, 15.6), (14, 15.6)]]),
    'B': (16.5, [STEM, rounded(4.4, (UP, UP), (15.5 - UP, UP), (15.5 - UP, MID), (UP, MID)), rounded(4.4, (UP, MID), (16.5 - UP, MID), (16.5 - UP, LOW), (UP, LOW))]),
    'C': (16, [rounded(6.5, (16, UP), (UP, UP), (UP, LOW), (16, LOW))]),
    'D': (17, [STEM, rounded(6.5, (UP, UP), (17 - UP, UP), (17 - UP, LOW), (UP, LOW))]),
    'E': (15, [rounded(5, (15, UP), (UP, UP), (UP, LOW), (15, LOW)), [(UP, MID), (14, MID)]]),
    'F': (14.5, [rounded(5, (14.5, UP), (UP, UP), (UP, OVER)), [(UP, MID), (13.5, MID)]]),
    'G': (17, [rounded(6.5, (16, UP), (UP, UP), (UP, LOW), (17 - UP, LOW)), [(17 - UP, HEADING), (17 - UP, MID - 1)], [(9, MID + 1), (17 - UP, MID + 1)]]),
    'I': (BOLD, [STEM]),
    'H': (17, [STEM, [(17 - UP, -4), (17 - UP, OVER)], [(UP, MID), (17 - UP, MID)]]),
    'J': (14, [rounded(5.5, (14 - UP, -4), (14 - UP, LOW), (.5, LOW))]),
    'K': (17, [STEM, [(16.6, -4), (5, 12)], [(6, 9), (16.4, OVER)]]),
    'L': (13.5, [rounded(4, (UP, -4), (UP, LOW), (13.5, LOW))]),
    'M': (22, [STEM, [(22 - UP, -4), (22 - UP, OVER)], [(1.6, -4), (11, 20)], [(20.4, -4), (11, 20)]]),
    'N': (17.5, [STEM, [(17.5 - UP, -4), (17.5 - UP, OVER)], [(1.2, -2), (16.3, HEADING + 2)]]),
    'O': (17.5, [rounded(6.5, (8.75, UP), (UP, UP), (UP, LOW), (17.5 - UP, LOW), (17.5 - UP, UP), (8.75, UP))]),
    'Q': (17.5, [rounded(6.5, (8.75, UP), (UP, UP), (UP, LOW), (17.5 - UP, LOW), (17.5 - UP, UP), (8.75, UP)), [(10, 14), (17.5, OVER)]]),
    'P': (16, [STEM, rounded(5.5, (UP, UP), (16 - UP, UP), (16 - UP, 14), (UP, 14))]),
    'R': (16.5, [STEM, rounded(5, (UP, UP), (16 - UP, UP), (16 - UP, 13), (UP, 13)), rounded(4, (8, 13), (16.5 - UP, 13), (16.5 - UP, OVER))]),
    'S': (16, [rounded(4.4, (15.5, UP), (UP, UP), (UP, MID), (16 - UP, MID), (16 - UP, LOW), (.5, LOW))]),
    'T': (15.5, [[(0, UP), (15.5, UP)], [(7.75, UP), (7.75, OVER)]]),
    'U': (17, [rounded(6.5, (UP, -4), (UP, LOW), (17 - UP, LOW), (17 - UP, -4))]),
    'V': (18.5, [[(.6, -4), (8.6, OVER)], [(17.9, -4), (9.9, OVER)]]),
    'W': (26, [[(.8, -4), (7.4, OVER)], [(12.6, -2), (7.4, OVER)], [(13.4, -2), (18.6, OVER)], [(25.2, -4), (18.6, OVER)]]),
    'X': (18.5, [[(.6, -4), (17.9, OVER)], [(17.9, -4), (.6, OVER)]]),
    'Y': (18, [[(.4, -4), (9, 14)], [(17.6, -4), (9, 14)], [(9, 12), (9, OVER)]]),
    'Z': (16, [[(.5, UP), (13.2, UP)], [(.5, LOW), (15.8, LOW)], [(13.6, 1.5), (2.4, HEADING - 1.5)]]),
    '&': (19, [smooth((19.5, HEADING + 1), (13, 16), (6.5, 9), (5, 5.8), (6.4, 3.2), (9.2, UP), (12, 3.2), (13, 5.8), (11, 9), (5.5, 12), (2.9, 15.6),
                      (4.6, 19.3), (8.4, LOW), (13, 19), (16.6, 12))]),
    '0': (16.5, [rounded(6, (8.25, UP), (UP, UP), (UP, LOW), (16.5 - UP, LOW), (16.5 - UP, UP), (8.25, UP))]),
    '1': (8.5, [[(0, UP), (8.5 - UP, UP), (8.5 - UP, OVER)]]),
    '2': (16, [rounded(4.4, (.5, UP), (16 - UP, UP), (16 - UP, MID), (UP, MID), (UP, LOW), (15.5, LOW))]),
    '3': (16, [rounded(4.4, (.5, UP), (16 - UP, UP), (16 - UP, LOW), (.5, LOW)), [(3, MID), (16 - UP, MID)]]),
    '4': (17, [rounded(3, (UP, -4), (UP, 15), (17, 15)), [(12.5, 8), (12.5, OVER)]]),
    '5': (16, [rounded(4.4, (15.5, UP), (UP, UP), (UP, MID), (16 - UP, MID), (16 - UP, LOW), (.5, LOW))]),
    '6': (16, [rounded(4.4, (15, UP), (UP, UP), (UP, LOW), (16 - UP, LOW), (16 - UP, MID), (UP, MID))]),
    '7': (15, [rounded(3, (0, UP), (15 - UP, UP), (15 - UP, OVER))]),
    '8': (16.5, [rounded(4.4, (8, UP), (UP, UP), (UP, LOW), (16.5 - UP, LOW), (16.5 - UP, UP), (8, UP)), [(UP, MID), (16.5 - UP, MID)]]),
    '9': (16, [rounded(4.4, (16 - UP, MID), (UP, MID), (UP, UP), (16 - UP, UP), (16 - UP, LOW), (1, LOW))]),
    '.': (BOLD, [[(UP, HEADING - 4), (UP, OVER)]]),
    ',': (BOLD, [[(UP, HEADING - 5), (UP, OVER)]]),
    ':': (BOLD, [[(UP, 4), (UP, 8.4)], [(UP, HEADING - 7), (UP, HEADING - 2.6)]]),
    ';': (BOLD, [[(UP, 4), (UP, 8.4)], [(UP, HEADING - 7), (UP, HEADING)]]),
    '-': (10, [[(0, MID), (10, MID)]]),
    '+': (13, [[(0, MID), (13, MID)], [(6.5, 5), (6.5, HEADING - 5)]]),
    '/': (12, [[(11.4, -4), (.6, OVER)]]),
    '(': (8, [rounded(6, (8, UP), (UP, UP), (UP, LOW), (8, LOW))]),
    ')': (8, [rounded(6, (0, UP), (8 - UP, UP), (8 - UP, LOW), (0, LOW))]),
    '<': (12, [[(11.4, 3), (1.5, MID), (11.4, HEADING - 3)]]),
    '>': (12, [[(.6, 3), (10.5, MID), (.6, HEADING - 3)]]),
    '!': (BOLD, [[(UP, -4), (UP, 14)], [(UP, HEADING - 4), (UP, OVER)]]),
    '?': (14, [rounded(4.4, (.5, UP), (14 - UP, UP), (14 - UP, 12), (7, 12), (7, 15.5)), [(7, HEADING - 4), (7, OVER)]]),
    "'": (BOLD, [[(UP, -4), (UP, 7)]]),
    '_': (14, [[(0, LOW), (14, LOW)]]),
}
# Round MUSIC SELECT's and PARALLEL ROTATION's white: {how much of what is near is white: the colour}, a dark edge that is blue light in
# narrow gaps; how wide it is solid, and where its shadow falls
GLOW, SOLID, CAST = {0: (36, 42, 49), .2: (58, 68, 80), .34: (96, 114, 134), .46: (136, 160, 190), .6: (150, 175, 205)}, 3.6, (1, 2)


@lru_cache(None)
def head(c):
    """One letter's shape at FINE times its size."""
    from PIL import Image, ImageDraw
    wide, lines = HEADS[c]
    out = Image.new('L', (round(wide * WIDER * FINE), HEADING * FINE))
    flat = Image.new('L', (round(wide * FINE), HEADING * FINE))
    draw, half = ImageDraw.Draw(flat), BOLD * FINE / 2
    for line in lines:
        line = [(x * FINE, y * FINE) for x, y in line]
        draw.line(line, 255, round(BOLD * FINE))
        for x, y in line[1:-1]:                             # its turns, without gaps
            draw.ellipse((x - half, y - half, x + half, y + half), 255)
    out.paste(flat.resize(out.size, Image.BILINEAR))
    return out


def heading(word, room=250):
    """A screen's name as the arcade writes MUSIC SELECT: white with a slate edge and a shadow below. The letters stand as far apart
    as each other where they are nearest."""
    import numpy as np
    from PIL import Image, ImageFilter
    near = round(SPACE * FINE)
    x, at, edge = 0, [], None                               # edge: how far right the letter before reaches in each row
    for c in word:
        shape = head(c)
        solid = np.asarray(shape) > 127
        if not solid.any():
            x, edge = x + shape.width, None
            continue
        left = np.where(solid.any(1), solid.argmax(1), 1 << 20)
        if edge is not None:
            around = np.lib.stride_tricks.sliding_window_view(np.pad(edge, near, constant_values=-1 << 20), 2 * near + 1).max(1)
            x = max(near + int((around - left).max()), x - 4 * FINE)
        at.append((shape, x))
        edge = np.where(solid.any(1), x + shape.width - solid[:, ::-1].argmax(1), -1 << 20)
        x += shape.width
    word = Image.new('L', (x, HEADING * FINE))
    for shape, left in at:
        word.paste(255, (left, 0), shape)
    wide = min(room, -(-word.width // FINE))
    shape = Image.new('L', ((wide + 12) * FINE, (HEADING + 12) * FINE))
    shape.paste(word.resize((wide * FINE, HEADING * FINE), Image.LANCZOS), (6 * FINE, 4 * FINE))
    size = shape.width // FINE, shape.height // FINE
    body = shape.filter(ImageFilter.GaussianBlur(SOLID * FINE / 2)).point(lambda v: min(255, max(0, v - 16) * 24))
    shade = Image.new('L', shape.size)
    shade.paste(body, tuple(round(v * FINE) for v in CAST))
    white, body, shade = (i.resize(size, Image.BOX) for i in (shape, body, shade.filter(ImageFilter.GaussianBlur(.9 * FINE))))
    near = np.asarray(white.filter(ImageFilter.GaussianBlur(1.5))) / 255
    light = np.stack([np.interp(near, list(GLOW), [colour[k] for colour in GLOW.values()]) for k in range(3)], 2)
    out = Image.new('RGBA', size)
    out.putalpha(shade.point(lambda v: v * 9 // 20))
    for picture, alpha in (Image.fromarray(light.round().astype(np.uint8)), body), (Image.new('RGB', size, (255, 255, 255)), white):
        picture.putalpha(alpha)
        out.alpha_composite(picture)
    return out


# What a page is about, beside its heading: in the letters of the arcade's SINGLE PLAY MODE and DOUBLE PLAY MODE (sys/expert): the
# picture and the columns that each is in. H, R and T, which these words have not, and A, which runs into its neighbours there, are of their strokes
OF_ARCADE = {'S': ('COUR_SP', 1, 13), 'I': ('COUR_SP', 14, 17), 'N': ('COUR_SP', 18, 30), 'G': ('COUR_SP', 31, 43), 'P': ('COUR_SP', 69, 79),
             'Y': ('COUR_DP', 109, 121), 'M': ('COUR_SP', 117, 131), 'D': ('COUR_DP', 2, 12), 'O': ('COUR_DP', 13, 26), 'U': ('COUR_DP', 27, 38),
             'B': ('COUR_DP', 38, 49), 'L': ('COUR_DP', 50, 60), 'E': ('COUR_DP', 60, 70)}
OF_STROKES = {'A': ('....####....',) * 2 + ('...######...',) * 2 + ('..###..###..',) * 3 + ('.##########.',) * 3 + ('###......###',) * 3,
              'H': ('###....###',) * 5 + ('##########',) * 3 + ('###....###',) * 5, 'T': ('###########',) * 3 + ('....###....',) * 10,
              'R': ('########..', '#########.', '##########', '###....###', '###....###', '##########', '#########.', '########..', '###.###...',
                    '###.####..', '###..####.', '###...####', '###....###')}
TALL, ROW = 13, slice(1, 14)                            # a letter's rows, and where they are in the pictures
COLOURED = {'NORMAL': ('EX_NORMAL', (0, 46, 58)), 'HYPER': ('LA_HYPER', None), 'ANOTHER': ('LA_ANOTHER', None)}     # the arcade's names of the difficulties, and an edge that is not theirs
BLACK, RED = ((0, 0, 0), (0, 0, 0), (96, 0, 8)), (225, 24, 32)      # the black ANOTHER's, which the arcade had not: top to bottom, and its edge


@lru_cache(None)
def letter(arcade, c):
    """How much of its points is inside its edge, 0 to 1, without what stands beside it."""
    import numpy as np
    if c in OF_STROKES:
        return np.array([[float(point == '#') for point in row] for row in OF_STROKES[c]])
    name, left, right = OF_ARCADE[c]
    rows = np.asarray(arcade.image(name).convert('RGBA')).astype(float)[ROW]
    green, dark = np.where(rows[..., 3] == 255, rows[..., 1], 0), 25
    shape = np.clip((green - dark) / (np.sort(green)[:, -6:].mean(1, keepdims=True) - dark), 0, 1)[:, left:right]
    todo = [max(((y, x) for y in range(4, 9) for x in range(shape.shape[1]) if shape[y, x] > .9), key=lambda at: -abs(at[1] - shape.shape[1] // 2))]
    kept = np.zeros(shape.shape, bool)
    while todo:
        y, x = todo.pop()
        if 0 <= y < TALL and 0 <= x < shape.shape[1] and not kept[y, x]:
            kept[y, x] = True
            if shape[y, x] > .5:
                todo += [(y + dy, x + dx) for dy in (-1, 0, 1) for dx in (-1, 0, 1)]
    shape = np.clip((np.where(kept, shape, 0) - .2) * 2, 0, 1)   # crisp, as those of strokes
    return shape[:, shape.any(0)]


def label(arcade, word):
    """All words alike: two points between letters, one of the edge's colour round them."""
    import numpy as np
    from PIL import Image, ImageFilter
    shapes = [letter(arcade, c) for c in word.split()[-1]]
    whole, x = np.zeros((TALL + 2, sum(s.shape[1] + 1 for s in shapes) + 1)), 1
    for shape in shapes:
        whole[ROW, x:x + shape.shape[1]] = shape
        x += shape.shape[1] + 1
    if word == 'BLACK ANOTHER':
        fill, edge = np.array(BLACK, float), np.array(RED, float)
    else:
        fill, edge = colours_of(arcade, word)
    at = np.linspace(0, len(fill) - 1, TALL)
    fill = np.stack([np.interp(at, range(len(fill)), fill[:, k]) for k in range(3)], 1)
    colours = np.vstack([edge, fill, edge])[:, None]
    out = Image.fromarray((edge + (colours - edge) * whole[..., None]).round().astype(np.uint8), 'RGB').convert('RGBA')
    out.putalpha(Image.fromarray((255 * (whole > .3)).astype(np.uint8)).filter(ImageFilter.MaxFilter(3)))
    return out


def colours_of(arcade, word):
    """(those inside its letters, row by row, that of their edge)"""
    import numpy as np
    name, edge = COLOURED.get(word, ('COUR_SP', None))
    rows = [row[row[:, 3] == 255][:, :3] for row in np.asarray(arcade.image(name).convert('RGBA')).astype(float)]
    rows = [row for row in rows if len(row) > 30]
    fill = np.stack([row[row.sum(1).argsort()[-6:]].mean(0) for row in rows[1:-1]])
    return fill, np.array(edge, float) if edge else np.median(rows[0], 0)
