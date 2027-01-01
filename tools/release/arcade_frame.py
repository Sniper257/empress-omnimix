#!/usr/bin/env python3
"""The arcade's SPARKLE SHOWER play frame (data/graphic/gmframe33.ifs) -> MEGAMIX/skins/frames/sparkle_shower.

  py arcade_frame.py CONTENTS MEGAMIX

Four containers that stand in for the game's own frames while 1P plays alone: full*.if, with the arcade's surround, for
the narrow lane of the arcade display mode (data1 67), and wide*.if, the lane panel over a large movie, for the wide lane
of the standard one (69); *_black.if have an empty lane for the black lane mod.

The art is 1920x1080. Scaled to the game's 640x480 its lane and keys fall on EMPRESS's narrow ones, stretched sideways
on the wide ones, but the lettering does not survive: it is wiped first and drawn again in a font made for that size, as
are the digits, gauge and timer. They are sprites with fixed numbers (HUD below = tools/offdisc/arcade_frame.c), drawn
by the runtime for callback 100. The wide frame also has the backdrop of the score graph, which hides the movie there.
"""
import argparse
import hashlib
import struct
import sys
from functools import lru_cache
from pathlib import Path
from typing import NamedTuple

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import explosion_packs as X  # noqa: E402
import text_native as T  # noqa: E402
from arcade_data import compiled  # noqa: E402

SOURCE = 'data/graphic/gmframe33.ifs'
OUT = 'skins/frames/sparkle_shower'
STAMP = 'source.txt'
SIZE = 640, 480
PAGE = 128, 64
LENGTH = 60                             # of a frame's opening; it stands still at its last frame
CALLBACK = 100
DARK = 8, 9, 11
WHITE = 255, 255, 255
CELL_COUNT, GAUGE_H = 50, 10
CELLS = {'lit': ((60, 235, 255), (255, 60, 70)), 'dim': ((12, 52, 58), (74, 14, 20)),
         'hard': ((255, 60, 70),) * 2, 'hard_dim': ((74, 14, 20),) * 2}
DIGITS = 'percent', 'score', 'speed', 'bpm'


class Place:
    """Where the art's columns land on the screen."""
    def __init__(self, zoom, art, screen):
        self.zoom, self.left = zoom, screen - art * zoom

    def x(self, art):
        return round(self.left + art * self.zoom)


class Version:
    """A frame's measures: panel and surround are the places of its art, lane the lane's x and width, gauge its width and
    digits their sizes."""
    def __init__(self, panel, surround, lane, sprite, gauge, digits):
        self.panel, self.surround, self.lane, self.sprite = panel, surround, (*lane, 321), sprite
        self.gauge, self.digits = gauge, dict(zip(DIGITS, digits))


WIDE_ZOOM = 232 / 434                   # EMPRESS's wide lane over the art's
FULL = Version(Place(1 / 3, 0, 0), Place(1 / 3, 0, 0), (25, 0, 144), 'lane', 150, ((8, 9), (10, 8), (8, 8), (11, 10)))
WIDE = Version(Place(WIDE_ZOOM, 75, 42), Place(WIDE_ZOOM, 960, 465), (41, 0, 233), 'lane_wide', 241,
               ((12, 9), (15, 8), (12, 8), (16, 10)))
LEVELS = (('NORMAL', (90, 190, 255)), ('HYPER', (255, 200, 60)), ('ANOTHER', (255, 90, 90)),
          ('BEGINNER', (110, 230, 90)), ('LEGGENDARIA', (255, 110, 255)))
# the lanes' numbers are those of EMPRESS's own (songdb.S lane_spr); each frame has one of them
HUD = ('lit', 'dim', 'lane_wide', 'lane', 'hard', 'hard_dim', 'timer', 'dot', 'level') + tuple(
    '%s%d' % (name, d) for name in DIGITS for d in range(10)) + tuple(name for name, _ in LEVELS)

FONT = {
    'A': '.##.#..######..##..#', 'B': '###.#..####.#..####.', 'C': '.####...#...#....###', 'D': '###.#..##..##..####.',
    'E': '#####...###.#...####', 'G': '.####...#.###..#.###', 'H': '#..##..######..##..#', 'L': '#...#...#...#...####',
    'N': '#..###.##.###..##..#', 'O': '.##.#..##..##..#.##.', 'P': '###.#..####.#...#...', 'R': '###.#..####.#.#.#..#',
    'S': '.####....##....####.', 'U': '#..##..##..##..#.##.', 'V': '#..##..##..#.##..##.', 'X': '#..#.##..##..##.#..#',
    '%': '#..#..#..#..#...#..#', 'I': '###.#..#..#.###', 'T': '###.#..#..#..#.', 'Y': '#.##.#.#..#..#.', '-': '......###......',
    '.': '....#', ' ': '..........', 'M': '#...###.###.#.##...##...#'}      # 5 rows each
SEGMENTS = {'0': 'abcdef', '1': 'bc', '2': 'abged', '3': 'abgcd', '4': 'fgbc', '5': 'afgcd', '6': 'afgedc', '7': 'abc',
            '8': 'abcdefg', '9': 'abcdfg'}

# the arcade's lettering and sample values, in its own pixels: wiped along the row, or filled with the boxes' black
PANEL_WIPE = ((50, 878, 172, 892), (214, 941, 270, 953), (382, 941, 454, 953), (46, 42, 60, 53), (46, 690, 60, 701))
PANEL_FILL = ((398, 866, 503, 892), (170, 957, 316, 982), (358, 955, 484, 980), (51, 895, 502, 922), (49, 55, 57, 76))
ROUND_WIPE = ((914, 1053, 1006, 1068), (845, 1000, 874, 1012), (1042, 1000, 1078, 1012), (428, 42, 516, 60),
              (1406, 42, 1492, 60), (424, 68, 518, 90), (1400, 68, 1496, 90))
ROUND_FILL = ((904, 970, 1016, 1010), (684, 44, 1236, 92))
PANEL_TEXT = (('GROOVE GAUGE', 141, 391), ('SCORE', 240, 418), ('HI-SPEED', 417, 418), ('S', 54, 18), ('E', 54, 306), ('%', 495, 390))
ROUND_TEXT = (('BPM', 960, 444), ('MIN', 861, 444), ('MAX', 1062, 444))     # x in the art's pixels, y in the game's


def text(img, words, middle, y, colour=WHITE, shadow=(20, 24, 28)):
    """Words in the 5-row font, centred on middle."""
    glyphs = [FONT[c] for c in words]
    x = round(middle - (sum(len(g) // 5 + 1 for g in glyphs) - 1) / 2)
    for off, c in ((1, shadow), (0, colour)):
        at = x
        for g in glyphs:
            w = len(g) // 5
            for i, p in enumerate(g):
                if p == '#':
                    img.putpixel((at + i % w + off, y + i // w + off), c + (255,))
            at += w + 1


def digit(d, w, h):
    from PIL import Image, ImageDraw
    img, m = Image.new('RGBA', (w, h)), h // 2
    draw = ImageDraw.Draw(img)
    parts = {'a': (0, 0, w - 1, 1), 'd': (0, h - 2, w - 1, h - 1), 'g': (0, m, w - 1, m), 'f': (0, 0, 1, m),
             'e': (0, m, 1, h - 1), 'b': (w - 2, 0, w - 1, m), 'c': (w - 2, m, w - 1, h - 1)}
    for s in SEGMENTS[d]:
        draw.rectangle(parts[s], fill=WHITE + (255,))
    return img


def word(words, colour):
    from PIL import Image
    img = Image.new('RGBA', (64, 7))
    text(img, words, 32, 0, colour)
    return img.crop(img.getbbox())


def gauge(colours, width):
    from PIL import Image
    img = Image.new('RGBA', (width, GAUGE_H), DARK + (255,))
    ends = [round(width * i / CELL_COUNT) for i in range(CELL_COUNT + 1)]
    for i in range(CELL_COUNT):
        for y in range(GAUGE_H):
            shade = 1.15 if y < 2 else .75 if y > 7 else 1
            colour = tuple(min(255, int(v * shade)) for v in colours[i >= 40]) + (255,)
            for x in range(ends[i], ends[i + 1] - 1):
                img.putpixel((x, y), colour)
    return img


def timer():
    from PIL import Image
    img = Image.new('RGBA', (3, 8), (255, 170, 40, 255))
    for x, y in ((1, 2), (1, 3), (1, 4), (1, 5)):
        img.putpixel((x, y), (255, 244, 190, 255))
    return img


def hud(version, lane):
    """{name of HUD: picture}."""
    from PIL import Image
    out = {name: gauge(c, version.gauge) for name, c in CELLS.items()}
    out.update(dict.fromkeys(('lane', 'lane_wide'), Image.new('RGBA', (1, 1))), **{version.sprite: lane})
    out.update(timer=timer(), dot=Image.new('RGBA', (2, 2), WHITE + (255,)), level=word('LV.', WHITE))
    out.update({'%s%d' % (name, d): digit(str(d), *version.digits[name]) for name in DIGITS for d in range(10)})
    out.update({name: word(name, c) for name, c in LEVELS})
    return out


class _Parts(dict):
    """The clip's textures; those of other archives (sample digits and names) are left blank."""
    def __contains__(self, key):
        return True

    def __missing__(self, key):
        from PIL import Image
        return Image.new('RGBA', (4, 4))


def rendered(layers, clip):
    """The middle frame of a clip with its transparency: drawn over black and over white."""
    import numpy as np
    from bemani.format.afp.types import Color
    from PIL import Image
    frame = max(1, layers.length(clip) // 2 + 1)
    black, white = (np.asarray(next(iter(layers.r.render_path(clip, background_color=Color(v, v, v, 1.), only_frames=[frame])))
                               .convert('RGB')).astype(float) for v in (0., 1.))
    alpha = 255 - (white - black).mean(2, keepdims=True)
    rgb = np.where(alpha > 0, black * 255 / np.maximum(alpha, 1), 0)
    return Image.fromarray(np.dstack([rgb, alpha]).clip(0, 255).astype(np.uint8))


def cleaned(img, wipe, fill):
    import numpy as np
    from PIL import Image, ImageDraw
    a = np.asarray(img).astype(float)
    for x0, y0, x1, y1 in wipe:
        left, right = (a[y0:y1, x:x + 3].mean(1)[:, None] for x in (x0 - 3, x1))
        t = np.linspace(0, 1, x1 - x0)[None, :, None]
        a[y0:y1, x0:x1] = left * (1 - t) + right * t
    img = Image.fromarray(a.astype(np.uint8))
    for box in fill:
        ImageDraw.Draw(img).rectangle(box, fill=DARK + (255,))
    return img


def scaled(img, place):
    """At the game's size, sharpened, with hard edges as its own frames have."""
    from PIL import Image, ImageFilter
    small = img.convert('RGBa').resize((round(img.width * place.zoom), SIZE[1]), Image.LANCZOS).convert('RGBA')
    alpha = small.getchannel('A').point(lambda v: 255 if v >= 128 else 0)
    small = small.convert('RGB').filter(ImageFilter.UnsharpMask(1, 90, 0)).convert('RGBA')
    small.putalpha(alpha)
    out = Image.new('RGBA', SIZE)
    for x in range(place.x(0)):                           # the art's edge goes on to the screen's
        out.paste(small.crop((0, 0, 1, SIZE[1])), (x, 0))
    out.paste(small, (place.x(0), 0))
    return out


def art(path):
    """(panel, surround), pictures at the art's size without their lettering."""
    layers = X.open_layers(path)
    layers.r.textures = _Parts(layers.r.textures)
    panel, surround = (rendered(layers, c) for c in ('1p_frame', 'center_frame_sp'))
    return cleaned(panel, PANEL_WIPE, PANEL_FILL), cleaned(surround, ROUND_WIPE, ROUND_FILL)


def lettered(img, place, lines):
    img = scaled(img, place)
    for words, x, y in lines:
        text(img, words, place.x(x), y)
    return img


def plate(surround, place):
    """The surround's BPM display alone, and its place."""
    from PIL import Image, ImageDraw
    mask = Image.new('L', SIZE)
    ImageDraw.Draw(mask).polygon([(place.x(x), y) for x, y in PLATE], fill=255)
    box = mask.getbbox()
    return Image.composite(surround, Image.new('RGBA', SIZE), mask).crop(box), box[:2]


def backdrop(surround_art, surround):
    """What shows round the score graph of the wide layout: the surround's side panels, each at the other side, over its
    bottom bar."""
    left, right = (scaled(surround_art, Place(WIDE_ZOOM, art, screen)) for art, screen in ((1509, 288), (411, SIZE[0])))
    middle = (288 + SIZE[0]) // 2
    left.paste(right.crop((middle, 0, *SIZE)), (middle, 0))
    left.paste(surround.crop((0, 410, *SIZE)), (0, 410))
    return left


PLATE = (810, 418), (888, 411), (1032, 411), (1110, 418), (1110, 444), (1080, 452), (840, 452), (810, 444)
BACKDROP = (288, 410, 352, 70), (288, 322, 102, 88), (390, 380, 162, 30), (552, 380, 38, 30), (590, 0, 50, 322), (590, 322, 50, 88)     # as in arcade_frame.c
ROUND_PARTS = ((180, 0, 460, 44), (180, 410, 460, 70)), ((503, 44, 137, 366),)


def places(sizes, order, width, height):
    """[(x, y)] for pictures of these sizes, a pixel apart, each as high up as it goes; empty when one has no room."""
    free, at = [(0, 0, width + 1, height)], {}              # the largest empty rectangles: x0, y0, x1, y1
    for i in order:
        pw, ph = sizes[i][0] + 1, sizes[i][1] + 1
        spots = [(y, x) for x, y, x1, y1 in free if x1 - x >= pw and y1 - y >= ph]
        if not spots:
            return []
        y, x = min(spots)
        at[i] = x, y
        rest, cut = [], {}                                  # cut: what is new; only that can be inside another
        for f in free:
            if x >= f[2] or x + pw <= f[0] or y >= f[3] or y + ph <= f[1]:
                rest.append(f)
                continue
            pieces = [c for c in ((f[0], f[1], x, f[3]), (x + pw, f[1], f[2], f[3]), (f[0], f[1], f[2], y), (f[0], y + ph, f[2], f[3]))
                      if c[2] > c[0] and c[3] > c[1]]
            rest += pieces
            cut.update(dict.fromkeys(pieces))
        rest = list(dict.fromkeys(rest))
        free = [c for c in rest if c not in cut or not any(c != d and d[0] <= c[0] and d[1] <= c[1] and d[2] >= c[2] and d[3] >= c[3] for d in rest)]
    return [at[i] for i in range(len(sizes))]


@lru_cache(None)
def packed(sizes, high=1024):
    """(w, h, [(x, y)]) of a small sheet for pictures of these sizes, a pixel apart. The game uploads whole pages (PAGE) only."""
    pages = lambda size, page: -(-size // page) * page
    order = sorted(range(len(sizes)), key=lambda i: (-max(sizes[i]), -min(sizes[i])))
    fast, best = compiled(), None
    for w in range(pages(max(s[0] for s in sizes), PAGE[0]), SIZE[0] + 1, PAGE[0]):
        if fast:
            at = [tuple(p) for p in fast.places(fast.np.array(sizes, 'i8'), fast.np.array(order, 'i8'), w, high).tolist()]
        else:
            at = places(sizes, order, w, high)
        if at:
            h = pages(max(y + size[1] for (_, y), size in zip(at, sizes)), PAGE[1])
            if not best or w * h < best[0] * best[1]:
                best = w, h, at
    return best


def sheet(pictures):
    """(w, h, [(x, y)], raw chunk) of pictures on one sheet: 255 colours and a clear one."""
    import numpy as np
    from PIL import Image
    w, h, at = packed(tuple(p.size for p in pictures))
    whole = Image.new('RGBA', (w, h))
    for i, p in enumerate(pictures):
        whole.paste(p, at[i])
    a = np.asarray(whole)
    solid = a[:, :, 3] > 127
    seen = Image.fromarray(a[solid][:, :3].reshape(1, -1, 3)).quantize(255, method=Image.Quantize.MEDIANCUT, kmeans=3, dither=Image.Dither.NONE)
    index = np.zeros((h, w), np.uint8)
    index[solid] = np.asarray(seen).reshape(-1) + 1
    palette = ([0, 0, 0] + (seen.getpalette() or [])[:765] + [0] * 768)[:768]
    raw = bytearray(1024 + w * h)
    for i in range(1, 256):
        raw[T.swizzle(i) * 4:T.swizzle(i) * 4 + 4] = bytes(palette[3 * i:3 * i + 3]) + b'\x80'
    pixels = np.empty(w * h, np.uint8)
    pixels[X.layout(w, h)] = index.reshape(-1)
    raw[1024:] = pixels.tobytes()
    return w, h, at, bytes(raw)


@lru_cache(8)                           # frames that differ in their lane share the other sheet
def encoded_chunk(raw):
    from bga_codec import lzss_encode
    return lzss_encode(raw, 48)


class Record(NamedTuple):
    """One line of an animation: a sprite (kind 0) or a callback (3), its pivot at x, y from frame start on. Keys: path =
    (frame, dx, dy) from there, zoom = (frame, x %, y %), alpha = (frame, value), 100 = solid, turn = (frame, degrees); between keys it moves evenly."""
    kind: int
    number: int
    x: int
    y: int
    blend: int = 0
    px: int = 0
    py: int = 0
    start: int = 0
    end: int = LENGTH
    path: tuple = ((0, 0, 0),)
    zoom: tuple = ()
    alpha: tuple = ()
    turn: tuple = ()

    def keys(self):
        """Its key lists, packed."""
        path = [struct.pack('<4h', t, self.x + dx, self.y + dy, 0) for t, dx, dy in self.path]
        zoom = [struct.pack('<4h', *key, 0) for key in self.zoom]
        alpha = [struct.pack('<2H', *key) for key in self.alpha]
        turn = [struct.pack('<2h', *key) for key in self.turn]
        return [b''.join(keys) + struct.pack('<2h', -1, 0) if keys else b'' for keys in (path, zoom, alpha, turn)]


def container(groups, records):
    """A frame container: groups = [[picture, ..], ..], a sheet each, numbered through; records = [Record or the values of
    one, ..], its first animation, front to back. The standard frame's other six are empty."""
    sheets = [sheet(g) for g in groups]
    rects = [(x, n * 1024 + y, *p.size) for n, (g, s) in enumerate(zip(groups, sheets)) for (x, y), p in zip(s[2], g)]
    rects_at = -(-(16 + 4 * len(sheets)) // 16) * 16
    records_at = rects_at + 8 * len(rects)
    keys_at = records_at + 36 * (len(records) + 2)
    lines, keys = b'', b''
    for r in (Record(*r) for r in records):
        at = []
        for packed_keys in r.keys():
            at.append(keys_at + len(keys) if packed_keys else 0)
            keys += packed_keys
        lines += struct.pack('<6HI2h4I', r.kind, r.number, r.blend, 100, r.start, r.end, 0, r.px, r.py, *at)
    centre = SIZE[0] // 2, SIZE[1] // 2
    end = [struct.pack('<6HI2h4I', 0xffff, 0xffff, 0, 0xffff, 0, LENGTH, 0, *at, 0, 0, 0, 0) for at in (centre, (0, 0))]
    meta = struct.pack('<4H2I', 0, len(sheets), 7, len(rects), rects_at, keys_at + len(keys))
    meta += b''.join(struct.pack('<2H', w, h) for w, h, _, _ in sheets)
    meta = meta.ljust(rects_at, b'\0') + b''.join(struct.pack('<4H', *r) for r in rects) + lines + b''.join(end) + keys
    meta += struct.pack('<7I', records_at, *[records_at + 36 * (len(records) + 1)] * 6)
    meta = meta.ljust(-(-len(meta) // 16) * 16, b'\0')
    chunks = [meta] + [s[3] for s in sheets]
    encoded = [encoded_chunk(c) for c in chunks]
    return (struct.pack('<HH', 4 + 8 * len(chunks), len(sheets)) +
            b''.join(struct.pack('<II', len(c), len(p)) for c, p in zip(chunks, encoded)) + b''.join(encoded))


def panel_parts(panel, version):
    """The lane panel round its lane: [(x, y, w, h)]."""
    x, _, w, h = version.lane
    right = panel.crop((x + w, 0, SIZE[0], h)).getbbox()[2]
    bottom = panel.crop((0, h, SIZE[0], SIZE[1])).getbbox()[2]
    return (0, h, bottom, SIZE[1] - h), (0, 0, x, h), (x + w, 0, right, h)


def frames(path):
    """{file name: container}."""
    from PIL import Image
    panel_art, surround_art = art(path)
    out = {}
    cut = lambda img, boxes: [(img.crop((x, y, x + w, y + h)), (x, y)) for x, y, w, h in boxes]
    for name, version in (('wide', WIDE), ('full', FULL)):
        panel = lettered(panel_art, version.panel, PANEL_TEXT)
        surround = lettered(surround_art, version.surround, ROUND_TEXT)
        x, y, w, h = version.lane
        still = cut(panel, panel_parts(panel, version))
        if version is FULL:
            groups = [still] + [cut(surround, p) for p in ROUND_PARTS]
            hidden = []
        else:
            groups = [still + [plate(surround, version.surround)]]
            hidden = [p for p, _ in cut(backdrop(surround_art, surround), BACKDROP)]
        first = len(HUD) + len(hidden)
        records = [(3, CALLBACK, 0, 0), (0, HUD.index(version.sprite), x, y)]
        records += [(0, first + n, *at) for n, at in enumerate(at for group in groups for _, at in group)]
        sheets = [[p for p, _ in group] for group in groups]
        sheets[0] = hidden + sheets[0]
        for black in (False, True):
            lane = Image.new('RGBA', (w, h), (0, 0, 0, 255)) if black else panel.crop((x, y, x + w, y + h))
            pictures = hud(version, lane)
            out['%s%s.if' % (name, '_black' if black else '')] = container([[pictures[n] for n in HUD]] + sheets, records)
    return out


def build(contents, megamix, progress=print):
    src, out = Path(contents) / SOURCE, Path(megamix) / OUT
    if not src.is_file():
        progress('no %s in the arcade folder' % SOURCE)
        return False
    stamp = hashlib.sha256(Path(__file__).read_bytes() + src.read_bytes()).hexdigest()
    names = [n + b + '.if' for n in ('wide', 'full') for b in ('', '_black')]
    if all((out / n).is_file() for n in names) and (out / STAMP).is_file() and (out / STAMP).read_text() == stamp:
        progress('SPARKLE SHOWER frame: unchanged')
        return True
    try:
        made = frames(src)
    except Exception as e:  # noqa: BLE001 - an art file we cannot read must not stop the import
        progress('SPARKLE SHOWER frame: skipped (%s)' % e)
        return False
    out.mkdir(parents=True, exist_ok=True)
    for name, data in list(made.items()) + [(STAMP, stamp.encode())]:
        tmp = out / (name + '.tmp')
        tmp.write_bytes(data)
        tmp.replace(out / name)
    progress('SPARKLE SHOWER frame: made')
    return True


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('contents', type=Path)
    p.add_argument('megamix', type=Path)
    a = p.parse_args(argv)
    return 0 if build(a.contents, a.megamix) else 1


if __name__ == '__main__':
    sys.exit(main())
