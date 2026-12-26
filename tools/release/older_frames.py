#!/usr/bin/env python3
"""The play frames of the SIRIUS, Resort Anthem and Lincle arcades (gmframe*) -> MEGAMIX/skins/frames.

  py older_frames.py ARCADE_FOLDER MEGAMIX

They are made for 640x480 with the lanes, keys and displays where EMPRESS's narrow frame (data1 67) has them, so they
take its place as they are, for either player or both; the game goes on drawing its own numbers. The art is one picture
per frame here, as it stands once its opening is over, cut up to open as EMPRESS's frames do. frame.if is for the narrow lane, wide.if and wide_2p.if
(data1 69 and 70) for the wide one of either side, *_black.if have empty lanes for the black lane mod.

SIRIUS: a folder per frame with 0.gcz, one packed sheet, and system.idx, its sprites and animations, laid out as in the
PS2's containers. The other two: a TXP2 file per frame, drawn by the AFP renderer; its displays are marked in red.
"""
import argparse
import hashlib
import re
import struct
import sys
from itertools import combinations
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import arcade_frame as F  # noqa: E402
import text_native as T  # noqa: E402
from arcade_import import older_graphics  # noqa: E402

SIRIUS = {'sirius': 0, 'sirius_black': 6, 'iidx_red': 1, 'happy_sky': 2, 'distorted': 3, 'gold': 4, 'dj_troopers': 5}
RESORT = {'resort_anthem': 0, 'resort_anthem_red': 1, 'resort_anthem_blue': 2, 'resort_anthem_silver': 3}
LINCLE = {'lincle': 0, 'lincle_silver': 1, 'lincle_purple': 2}         # its 3 is Resort Anthem's
OUT = 'skins/frames'
BLACK = 0, 0, 0
LANE, SIDE = (25, 0, 144, 321), 446         # 1P's lane; 2P's is the same mirrored, 446 to the right
KEYS = 10, 323, 171, 53                     # 1P's turntable and keys as the game places sprites 12..15, 2P's 449 right
KEYS_2P = 459
PERCENT_SIGN = 0, 29, 8, 53                 # of 2P's gauge, in the corner of its keys' picture
FILES = 'frame', 'wide', 'wide_2p'
SHUTTERS = 'GG_SHILED1', 'GG_SHILED2', 'PAR_SHILED1', 'PAR_SHILED2', 'VJ_SHILED_L', 'VJ_SHILED_R'   # over the displays
# the arcade's callbacks -> EMPRESS's (0x201560), front to back
CALLBACKS = ((403, 0), (402, 1), (212, 2), (211, 3), (210, 4), (209, 5), (208, 6), (205, 7), (206, 8), (207, 9), (110, 10),
             (109, 11), (112, 12), (111, 13), (108, 14), (105, 15), (106, 16), (107, 17), (2, 18), (3, 19), (4, 20), (1, 21))
KEY_CALLBACKS = (24, 10), (25, KEYS_2P)     # they draw sprites 12 / 13 and 15 / 14, by the side of the turntable
LANE_CALLBACKS = (30, LANE[0]), (31, LANE[0] + SIDE)
FIRST_FREE = 16
# EMPRESS's callbacks on Resort Anthem's displays: x, y, pivot; MOVED: by how much a frame's own differ
RESORT_CALLS = {0: (443, 336, 46, 30), 1: (197, 336, 46, 30), 2: (448, 449, 1, 1), 12: (192, 449, 1, 1), 3: (460, 423, 0, 0),
                13: (208, 423, 0, 0), 4: (498, 428, 0, 0), 5: (498, 412, 0, 0), 10: (82, 428, 0, 0), 11: (52, 412, 0, 0),
                6: (613, 381, 0, 0), 14: (23, 381, 0, 0), 7: (421, 351, 0, 0), 8: (430, 351, 0, 0), 9: (443, 351, 0, 0),
                15: (178, 351, 0, 0), 16: (187, 351, 0, 0), 17: (200, 351, 0, 0), 18: (298, 453, 0, 0), 19: (313, 453, 0, 0),
                20: (328, 453, 0, 0), 21: (320, 431, 52, 6)}
DIGITS_2P, DIGITS_1P = (4, 5), (10, 11)     # max combo and score
LINCLE_MOVED = {2: (0, 1), 12: (0, 1), 21: (0, 3)}
GOTHIC_MOVED = {**LINCLE_MOVED, **dict.fromkeys(DIGITS_2P + DIGITS_1P, (0, 1)),
                3: (-3, -1), 13: (-1, -1), 18: (-2, 1), 19: (-2, 1), 20: (-2, 1)}
MOVED = {'dj_troopers': {3: (-3, 0), 13: (-3, 0)},              # so that the game's own label covers the printed one
         'happy_sky': dict.fromkeys(DIGITS_2P, (-2, 0)),
         'resort_anthem': {3: (0, -1), 13: (0, -1)}, 'resort_anthem_blue': {5: (0, 1), 11: (0, 1)},
         'resort_anthem_silver': {5: (0, 1), 11: (0, 1)},
         'lincle': {**LINCLE_MOVED, **dict.fromkeys(DIGITS_2P + DIGITS_1P, (0, -1))},
         'lincle_silver': {**GOTHIC_MOVED, **dict.fromkeys(DIGITS_1P, (-2, 1))}, 'lincle_purple': GOTHIC_MOVED}


# The opening, at the times of EMPRESS's: the borders drop in, the lower plates come from the sides and from below, those
# with the keys after them, then the lane grows out of the keys and the displays light up.
SLIDE = (0, 1), (8, .172), (10, .086), (14, .029), (16, 0)          # frame, how much of the way is left
DROP = (0, 1), (4, .408), (10, .114), (14, 0)
KEYS_AFTER = 10
GROW = (26, 100, 0), (30, 100, 37), (32, 100, 64), (34, 100, 80), (36, 100, 92), (38, 100, 98), (40, 100, 100)
FLASH = (30, 0x643e), (40, 0x6400)          # added to the picture (high byte), as bright as the low byte says
SHOWN = {n: at for at, numbers in {30: (5, 6, 7, 10, 11, 14, 15), 32: (0, 1, 2, 3, 8, 12, 13, 16, 18), 34: (4, 9, 17, 19),
                                   36: (20,), 38: (21,)}.items() for n in numbers}
UNFADED, GLOWS = (6, 14), (0, 1)            # the gauges; what glows over the percentage


def mirrored(*boxes):
    return boxes + tuple((F.SIZE[0] - x1, y0, F.SIZE[0] - x0, y1) for x0, y0, x1, y1 in boxes)


# displays too bright for the game's glowing digits, darkened
RESORT_PERCENT = (172, 347, 214, 370), (412, 347, 457, 370)
BRIGHT = {'sirius': mirrored((174, 353, 209, 372), (50, 412, 153, 428), (80, 428, 153, 446), (159, 440, 234, 460)),
          'sirius_black': mirrored((174, 353, 209, 372), (159, 440, 234, 460)),
          **dict.fromkeys(RESORT, RESORT_PERCENT),
          'resort_anthem': RESORT_PERCENT + mirrored((52, 411, 143, 428), (80, 428, 143, 445))}
NO_BOX = 'sirius', 'sirius_black'           # their hi-speed has no box of its own

# The wide lane's frame, for 1P: the lower plates stay, lane and keys get EMPRESS's wide columns and the gauge plate is
# drawn out at columns without lettering. {column here: column there}
WIDE_LANE = 41, 0, 233, 321
LANE_COLUMNS = {25: 41, 55: 90, 73: 118, 87: 142, 105: 170, 119: 194, 137: 222, 151: 246, 169: 274}
KEY_COLUMNS = {55: 90, 71: 114, 87: 141, 103: 166, 119: 193, 135: 218, 151: 245, 167: 270, 171: 275}
PLATE, BOX = 367, 374                       # rows: the gauge plate's top, the percentage box's end
PLATE_SHIFT, BOX_SHIFT, GAUGE_SHIFT = 11, 104, 161
# rows of the lower plates' top, columns to draw out: by 120 and 30, or by all at the first
SEAMS = {'sirius': (396, 163, 190), 'sirius_black': (396, 163, 190), 'distorted': (404, 150, 190), 'resort_anthem': (403, 140, 190),
         'resort_anthem_red': (409, 140, 190), 'resort_anthem_blue': (409, 140, 190), 'resort_anthem_silver': (409, 128, None),
         'lincle': (402, 140, 190), 'lincle_silver': (405, 140, 190), 'lincle_purple': (403, 140, 190)}
SEAM = 405, 150, 190
GAP, TRIM = (238, 402), 490                 # over the BPM display, filled with the top of 2P's score plate from x 490 on
FAR_EDGE = (615, 618), (622, 640)           # 2P's border without the slot of its progress bar, beside the movie
# the wide frames' callbacks: the narrow one's display and how far right it went; 2P's
WIDE_CALLS = ({0: (1, BOX_SHIFT), 1: (2, 0), 2: (10, 0), 3: (11, 0), 4: (12, 0), 5: (13, 0), 6: (14, PLATE_SHIFT),
               **{n: (n + 8, BOX_SHIFT) for n in (7, 8, 9)}, **{n: (n + 8, 0) for n in range(10, 14)}},
              {0: (0, -BOX_SHIFT), 1: (2, 0), 2: (4, 0), 3: (5, 0), 4: (12, 0), 5: (3, 0), 6: (6, -PLATE_SHIFT - 2),
               **{n: (n, -BOX_SHIFT) for n in (7, 8, 9)}, **{n: (n + 8, 0) for n in range(10, 14)}})


def sheet(data):
    """The picture of a .gcz: LZSS over a header and 32-bit B G R A."""
    import numpy as np
    from PIL import Image
    raw = T.lzss(data[4:], struct.unpack_from('<I', data)[0])
    if raw[:2] != b'GC':
        raise ValueError('not a GCZ picture')
    w, h = struct.unpack_from('>2H', raw, 12)
    px = np.frombuffer(raw, np.uint8, w * h * 4, 24).reshape(h, w, 4)
    return Image.fromarray(px[:, :, [2, 1, 0, 3]].copy())


class Index:
    """A system.idx: rects, names, records and the first record of every animation."""
    def __init__(self, data):
        self.data = data[4:]
        self.records = struct.unpack_from('<I', self.data, 16)[0]
        at = max(m.end() for m in re.finditer(rb'\xff\xff\xff\xff.{32}', self.data, re.S))
        names = [(m[1].decode(), struct.unpack('<H', m[2])[0]) for m in re.finditer(rb'([A-Z0-9_]+)\0(..)', self.data[at:], re.S)]
        first = [n for n, _ in names].index('DOUBLE')
        self.names, self.animations = [n for n, _ in names[:first]], dict(names[first:])
        self.rects = [struct.unpack_from('<4H', self.data, 0x1b8 + 8 * n) for n in range(len(self.names))]

    def animation(self, number):
        at = self.records + 36 * number
        while True:
            record = struct.unpack_from('<6HI2h4I', self.data, at)
            if record[1] == 0xffff:
                return
            yield record
            at += 36

    def key(self, at, frame, size):
        """The values of a key list at a frame; each key is its frame and size - 1 values, 0xffff ends it."""
        value = None
        while True:
            key = struct.unpack_from('<%dh' % size, self.data, at)
            if key[0] == -1:
                return value[1:]
            if value is None or key[0] <= frame:
                value = key
            at += 2 * size


def settled(index, picture, name):
    """(picture, {the arcade's callback: (x, y, pivot x, pivot y)}) of an animation at its last frame, without its lanes."""
    from PIL import Image
    calls = {}

    def draw(number, dx, dy, out):
        records = list(index.animation(number))
        frame = max(r[5] for r in records) - 1
        for kind, what, _, _, start, end, _, px, py, place, zoom, alpha, _ in reversed(records):
            if not start <= frame < end:
                continue
            x, y = index.key(place, frame, 4)[:2]
            x, y = x + dx, y + dy
            if kind == 3:
                calls[what] = x, y, px, py
            elif kind == 2:
                out = draw(what, x - px, y - py, out)
            elif index.names[what] not in SHUTTERS:
                zx, zy = index.key(zoom, frame, 4)[:2] if zoom else (100, 100)
                seen = index.key(alpha, frame, 2)[0] & 255 if alpha else 100
                left, top, w, h = index.rects[what]
                piece = picture.crop((left, top, left + w, top + h))
                if (zx, zy) != (100, 100):
                    piece = piece.resize((max(1, w * zx // 100), max(1, h * zy // 100)))
                if seen < 100:
                    piece.putalpha(piece.getchannel('A').point(lambda v: v * seen // 100))
                layer = Image.new('RGBA', F.SIZE)
                layer.paste(piece, (x - px * zx // 100, y - py * zy // 100))
                out = Image.alpha_composite(out, layer)
        return out

    return draw(index.animations[name], 0, 0, Image.new('RGBA', F.SIZE)), calls


def moved(calls, name):
    by = MOVED.get(name, {})
    return {n: (*map(sum, zip(at, by.get(n, (0, 0)))), *at[2:]) for n, at in calls.items()}


def sirius(files, name):
    img, calls = settled(Index(files[1]), sheet(files[0]), 'SINGLE')
    return img, moved({ours: calls[theirs] for theirs, ours in CALLBACKS}, name)


class Txp2:
    """A TXP2 file loaded for drawing (arcade_frame.rendered), its red marks hidden."""
    def __init__(self, data):
        import afp_blend
        import arcade_layers  # noqa: F401 - it finds the bemani package
        from bemani.format.afp import AFPRenderer, TXP2File
        from bemani.format.afp.types import Color
        afp_blend.install()
        file = TXP2File(data)
        self.r = AFPRenderer({}, {}, {})            # its defaults are shared by every renderer
        for shape in file.shapes:
            for part in shape.draw_params:
                if part.region is None and part.blend and (part.blend.r, part.blend.g, part.blend.b) == (1, 0, 0):
                    part.blend = Color(0., 0., 0., 0.)
            self.r.add_shape(shape.name, shape)
        for name, region in zip(file.regionmap.entries, file.texture_to_region):
            img = file.textures[region.textureno].img
            self.r.add_texture(name, img.crop((region.left // 2, region.top // 2, region.right // 2, region.bottom // 2)))
        for swf in file.swfdata:
            self.r.add_swf(swf.exported_name, swf)

    def length(self, clip):
        return next(len(s.frames) for s in self.r.swfs.values() if s.exported_name == clip)


def txp2(files, name):
    img = F.rendered(Txp2(files[0]), 'single')
    x, y, w, h = LANE
    for left in (x, x + SIDE):                      # some lanes stop short of the top
        top = next(row for row in range(h) if img.getpixel((left + w // 2, row))[3] > 250)
        for row in range(top):
            img.paste(img.crop((left, 100, left + w, 101)), (left, row))
    return img, moved(RESORT_CALLS, name)


def solid(img):
    """Hard edges: glows stay where only black is behind them, not over the movie."""
    import numpy as np
    from PIL import Image
    a = np.asarray(img).astype(float)
    alpha = a[:, :, 3]
    least = np.full(alpha.shape, 1)
    least[:416, 162:478] = 128
    out = np.dstack([a[:, :, :3] * alpha[:, :, None] / 255, np.where(alpha >= least, 255, 0)])
    return Image.fromarray(out.astype(np.uint8))


def readable(img, name, calls):
    """Dark displays for digits the game draws as light: the hi-speed boxes and BRIGHT."""
    from PIL import Image, ImageDraw
    draw = ImageDraw.Draw(img)
    for box in BRIGHT.get(name, ()):
        part = img.crop(box).convert('RGB')
        img.paste(Image.blend(part, Image.new('RGB', part.size, F.DARK), .78), box)
    for number in (3, 13):
        x, y = calls[number][:2]
        if name in NO_BOX:
            draw.rectangle((x - 3, y - 1, x + 20, y + 9), fill=F.DARK + (255,))
        if name not in SIRIUS or name in NO_BOX:
            continue
        for i in range(x - 6, x + 26):
            for j in range(y - 5, y + 14):
                if min(img.getpixel((i, j))[:3]) > 236:
                    img.putpixel((i, j), F.DARK + (255,))
    return img


def keys(img):
    """Sprites 12..15: 1P's turntable and keys, with the turntable at the other side, then 2P's likewise."""
    x, y, w, h = KEYS
    one, two = (img.crop((left, y, left + w, y + h)) for left in (x, KEYS_2P))
    row = lambda left, right: img.crop((left, y, right, y + 45))
    one_turned, two_turned = one.copy(), two.copy()
    one_turned.paste(row(469, 624), (469 - SIDE - x, 0))
    two_turned.paste(row(16, 171), (16 + SIDE - KEYS_2P, 0))
    two_turned.paste(two.crop(PERCENT_SIGN), PERCENT_SIGN)
    return one, one_turned, two, two_turned


def away(box):
    """How far a part comes: from the nearer side, or from below in the middle."""
    x, y, w, _ = box
    if x + w <= F.SIZE[0] // 2 or x == 0:
        return -x - w, 0
    return (F.SIZE[0] - x, 0) if x >= F.SIZE[0] // 2 or x + w == F.SIZE[0] else (0, F.SIZE[1] - y)


def way(far, ease, after=0):
    return tuple((after + t, round(far[0] * left), round(far[1] * left)) for t, left in ease)


def cuts(seam, borders, edges, upper, lower):
    """[(box, how it comes)]: a frame but for its lanes. seam = the row of the lower plates' top."""
    down = lambda x0, x1: (x0, seam, x1 - x0, F.SIZE[1] - seam)
    out = [(box, dict(path=way((0, -box[1] - box[3]), DROP))) for box in borders]
    out += [((x, *LANE[1:2], 2, LANE[3] + 1), dict(start=GROW[0][0], zoom=GROW)) for x in edges]
    out += [(box, dict(path=way(away(box), SLIDE, KEYS_AFTER), start=KEYS_AFTER)) for box in upper]
    return out + [(box, dict(path=way(away(box), SLIDE))) for box in (down(*x) for x in lower)]


def part(kind, number, box, blend=0, start=0, zoom=(), **way):
    x, y, _, h = box
    foot = h if zoom else 0                                 # it grows from there
    return F.Record(kind, number, x, y + foot, blend, 0, foot, start, zoom=zoom, **way)


def opened(first, parts):
    """The records of a frame's parts, the first one sprite number first; those that slide flash when they are there."""
    sliding = [(n, box) for n, (box, how) in enumerate(parts) if 'zoom' not in how]
    flash = [F.Record(0, first + n, *box[:2], 2, start=FLASH[0][0], end=FLASH[-1][0], alpha=FLASH) for n, box in sliding]
    return flash + [part(0, first + n, box, **how) for n, (box, how) in enumerate(parts)]


def display(number, narrow, x, y, px, py):
    """The record of a number callback; narrow = what the narrow frame calls it."""
    start = SHOWN[narrow]
    if narrow in UNFADED:
        return F.Record(3, number, x, y, 0, px, py, start)
    alpha = (start, 0x6400), (start + 6, 0x6464 if narrow in GLOWS else 100)
    return F.Record(3, number, x, y, 2, px, py, start, alpha=alpha)


def container(img, calls, seam, black=False):
    from PIL import Image
    x, y, w, h = LANE
    lane = Image.new('RGBA', (w, h), BLACK + (255,)) if black else img.crop((x, y, x + w, y + h))
    blank = Image.new('RGBA', (1, 1))
    first = [blank] * 3 + [lane] + [blank] * 8 + list(keys(img))
    parts = cuts(seam - 1, ((0, 0, 25, 322), (615, 0, 25, 322)), (169, 469),
                 ((0, 322, 240, seam - 323), (400, 322, 240, seam - 323)), ((0, 240), (400, 640), (240, 400)))
    records = [display(n, n, *calls[n]) for _, n in CALLBACKS]
    records += [F.Record(3, n, x, KEYS[1], start=KEYS_AFTER, path=way((-240 if x < F.SIZE[0] // 2 else 240, 0), SLIDE, KEYS_AFTER))
                for n, x in KEY_CALLBACKS]
    records += [part(3, n, (x, *LANE[1:]), start=GROW[0][0], zoom=GROW) for n, x in LANE_CALLBACKS]
    return pictured(img, first, parts, records)


def pictured(img, first, parts, records):
    """The container of the first sprites and a frame's parts, on the two sheets that take the least memory."""
    def cost(chosen):
        sheets = [p.size for p in first] + [parts[n][0][2:] for n in chosen], [box[2:] for n, (box, _) in enumerate(parts) if n not in chosen]
        fits = [F.packed(tuple(s)) for s in sheets]
        return sum(f[0] * f[1] for f in fits) if all(fits) else F.SIZE[0] * 2048

    chosen = min((c for k in range(len(parts)) for c in combinations(range(len(parts)), k)), key=cost)
    parts = [parts[n] for n in chosen] + [p for n, p in enumerate(parts) if n not in chosen]
    pictures = [img.crop((x, y, x + w, y + h)) for (x, y, w, h), _ in parts]
    return F.container([first + pictures[:len(chosen)], pictures[len(chosen):]], records + opened(len(first), parts))


def widened(img, name):
    """1P's wide frame out of the narrow one."""
    from PIL import Image, ImageDraw
    seam, first, second = SEAMS.get(name, SEAM)
    out = Image.new('RGBA', F.SIZE)

    def put(x0, y0, x1, y1, x, width=None):
        piece = img.crop((x0, y0, x1, y1))
        if width:
            piece = piece.resize((width, y1 - y0), Image.NEAREST if y0 == 0 or x1 - x0 == 1 else Image.BILINEAR)
        out.paste(piece, (x, y0))

    def columns(there, y0, y1):
        for (x0, a), (x1, b) in zip(there.items(), list(there.items())[1:]):
            put(x0, y0, x1, y1, a, b - a)

    put(0, seam, *F.SIZE, 0)
    put(0, 0, 25, 322, 16)
    put(169, 0, 171, 322, 274)
    x = 603
    for x0, x1 in FAR_EDGE:
        put(x0, 0, x1, 322, x)
        out.paste(img.crop((x0, 200, x1, 200 + seam - 322)), (x, 322))
        x += x1 - x0
    columns(LANE_COLUMNS, 0, 322)
    put(0, PLATE, first, seam, PLATE_SHIFT)
    put(first - 1, PLATE, first, seam, PLATE_SHIFT + first, GAUGE_SHIFT + 229 - PLATE_SHIFT - first)
    if second:
        put(first, BOX, second, seam, first + GAUGE_SHIFT - 30)
        put(second - 1, BOX, second, seam, second + GAUGE_SHIFT - 30, 30)
    put(second or first, BOX, 240, seam, (second or first) + GAUGE_SHIFT)
    put(226, PLATE, 240, BOX, 226 + GAUGE_SHIFT)
    put(0, 322, 55, PLATE, 16, 74)                          # evenly, which leaves the turntable round, its middle at x 64
    turntable = Image.new('L', (74, 50))                    # (older_disc_hook, songdb.S) and down over the plate
    ImageDraw.Draw(turntable).ellipse((24, 0, 72, 48), fill=255)
    out.paste(img.crop((0, 322, 55, 372)).resize((74, 50), Image.BILINEAR), (16, 322), turntable)
    columns(KEY_COLUMNS, 322, PLATE)
    put(171, 322, 240, BOX, 171 + BOX_SHIFT)
    px = out.load()
    half = (GAP[1] - GAP[0]) // 2
    for n, x in enumerate(range(*GAP)):
        y = seam
        while not px[x, y][3]:
            px[x, y] = px[TRIM + min(n, 2 * half - 1 - n), y]
            y += 1
    for y, above in ((seam, 1), (PLATE, 1), (seam - 1, -1)):  # a dark line where a cut shows
        for x in range(F.SIZE[0] if y == seam else 402):
            if px[x, y][3] and not px[x, y - above][3]:
                px[x, y - above] = BLACK + (255,)
    return out


def wide_container(img, calls, name, side, black=False):
    from PIL import Image, ImageOps
    if side:                                                # drawn mirrored, so that its lettering is not
        img = ImageOps.mirror(widened(ImageOps.mirror(img), name))
    else:
        img = widened(img, name)
    seam = SEAMS.get(name, SEAM)[0]
    parts = cuts(seam - 1, ((0, 0, 41, 322), (603, 0, 25, seam - 1)), (274,), ((0, 322, 402, seam - 323),),
                 ((0, 240), (400, 640), (240, 400)))
    turned = lambda box: (F.SIZE[0] - box[0] - box[2], *box[1:]) if side else box
    if side:
        parts = [(turned(box), {**how, 'path': tuple((t, -dx, dy) for t, dx, dy in how['path'])} if 'path' in how else how)
                 for box, how in parts]
    x, y, w, h = turned(WIDE_LANE)
    lane = Image.new('RGBA', (w, h), BLACK + (255,)) if black else img.crop((x, y, x + w, y + h))
    records = [display(n, narrow, calls[narrow][0] + dx, *calls[narrow][1:]) for n, (narrow, dx) in WIDE_CALLS[side].items()]
    records.append(part(0, 2, (x, y, w, h), start=GROW[0][0], zoom=GROW))
    blank = Image.new('RGBA', (1, 1))                       # its lane is sprite 2
    return pictured(img, [blank, blank, lane], parts, records)


def frames(source):
    """[(name, reader, its files)] of an arcade's graphics folder."""
    if (source / 'gmframe0.bin').is_file():
        style = LINCLE if source.name == 'graphic' else RESORT
        return [(name, txp2, [source / ('gmframe%d.bin' % n)]) for name, n in style.items()]
    return [(name, sirius, [source / ('gmframe%d' % n) / f for f in ('0.gcz', 'system.idx')]) for name, n in SIRIUS.items()]


def build(folder, megamix, progress=print):
    source = older_graphics(folder)
    if not source:
        progress('no SIRIUS, Resort Anthem or Lincle play frames in %s' % folder)
        return False
    tools = hashlib.sha256(Path(__file__).read_bytes() + Path(F.__file__).read_bytes()).digest()
    for name, reader, files in frames(source):
        out = Path(megamix) / OUT / name
        try:
            data = [f.read_bytes() for f in files]
            stamp = hashlib.sha256(tools + b''.join(data)).hexdigest()
            if (out / F.STAMP).is_file() and (out / F.STAMP).read_text() == stamp and all(
                    (out / (f + b + '.if')).is_file() for f in FILES for b in ('', '_black')):
                progress('%s: unchanged' % name)
                continue
            img, calls = reader(data, name)
            img = readable(solid(img), name, calls)
            made = {}
            for black, mark in ((False, ''), (True, '_black')):
                made['frame%s.if' % mark] = container(img, calls, SEAMS.get(name, SEAM)[0], black)
                for side in (0, 1):
                    made['%s%s.if' % (FILES[1 + side], mark)] = wide_container(img, calls, name, side, black)
            made[F.STAMP] = stamp.encode()
        except Exception as e:  # noqa: BLE001 - one frame we cannot read must not stop the others
            progress('%s: skipped (%s)' % (name, e))
            continue
        out.mkdir(parents=True, exist_ok=True)
        for file, content in made.items():
            tmp = out / (file + '.tmp')
            tmp.write_bytes(content)
            tmp.replace(out / file)
        progress('%s: made' % name)
    return True


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('arcade', type=Path)
    p.add_argument('megamix', type=Path)
    a = p.parse_args(argv)
    return 0 if build(a.arcade, a.megamix) else 1


if __name__ == '__main__':
    sys.exit(main())
