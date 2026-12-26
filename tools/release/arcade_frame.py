#!/usr/bin/env python3
"""The arcade's SPARKLE SHOWER play frame (data/graphic/gmframe33.ifs) -> MEGAMIX/skins/frames/sparkle_shower.

  py arcade_frame.py CONTENTS MEGAMIX

Four containers that stand in for the game's own frames while 1P plays alone: full*.if, with the arcade's surround, for
the narrow lane of the arcade display mode (data1 67), and wide*.if, the lane panel over a large movie, for the wide lane
of the standard one (69); *_black.if have an empty lane for the black lane mod.

The art is 1920x1080. Scaled to the game's 640x480 its lane and keys fall on EMPRESS's narrow ones, stretched sideways
on the wide ones, but the lettering does not survive: it is wiped first and drawn again in a font made for that size, as
are the digits, gauge and timer. They are sprites with fixed numbers (HUD below = tools/offdisc/arcade_frame.c), drawn
by the runtime for callback 100.
"""
import argparse
import hashlib
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import explosion_packs as X  # noqa: E402
import text_native as T  # noqa: E402

SOURCE = 'data/graphic/gmframe33.ifs'
OUT = 'skins/frames/sparkle_shower'
STAMP = 'source.txt'
SIZE = 640, 480
CALLBACK = 100
DARK = 8, 9, 11
WHITE = 255, 255, 255
CELL_COUNT, GAUGE_H = 50, 10
CELLS = {'lit': ((60, 235, 255), (255, 60, 70)), 'dim': ((12, 52, 58), (74, 14, 20)),
         'hard': ((255, 60, 70),) * 2, 'hard_dim': ((74, 14, 20),) * 2}
DIGITS = 'percent', 'score', 'speed', 'bpm'


class Version:
    """A frame's measures: zoom and left are the art's x scale and place, lane the lane's x and width, digits their sizes."""
    def __init__(self, zoom, left, lane, sprite, gauge, digits):
        self.zoom, self.left, self.lane, self.sprite = zoom, left, (*lane, 321), sprite
        self.gauge, self.digits = gauge, dict(zip(DIGITS, digits))

    def x(self, art):
        return round(self.left + art * self.zoom)


FULL = Version(1 / 3, 0, (25, 0, 144), 'lane', 150, ((8, 9), (10, 8), (8, 8), (11, 10)))
WIDE = Version(232 / 434, 42 - 75 * 232 / 434, (41, 0, 233), 'lane_wide', 241, ((12, 9), (15, 8), (12, 8), (16, 10)))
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


def scaled(img, version):
    """At the game's size, sharpened, with hard edges as its own frames have."""
    from PIL import Image, ImageFilter
    small = img.convert('RGBa').resize((round(img.width * version.zoom), SIZE[1]), Image.LANCZOS).convert('RGBA')
    alpha = small.getchannel('A').point(lambda v: 255 if v >= 128 else 0)
    small = small.convert('RGB').filter(ImageFilter.UnsharpMask(1, 90, 0)).convert('RGBA')
    small.putalpha(alpha)
    out = Image.new('RGBA', SIZE)
    for x in range(version.x(0)):                           # the art's edge goes on to the screen's
        out.paste(small.crop((0, 0, 1, SIZE[1])), (x, 0))
    out.paste(small, (version.x(0), 0))
    return out


def art(path):
    """(panel, surround), pictures at the art's size without their lettering."""
    layers = X.open_layers(path)
    layers.r.textures = _Parts(layers.r.textures)
    panel, surround = (rendered(layers, c) for c in ('1p_frame', 'center_frame_sp'))
    return cleaned(panel, PANEL_WIPE, PANEL_FILL), cleaned(surround, ROUND_WIPE, ROUND_FILL)


def lettered(img, version, lines):
    img = scaled(img, version)
    for words, x, y in lines:
        text(img, words, version.x(x), y)
    return img


def plate(surround, version):
    """The surround's BPM display alone."""
    from PIL import Image, ImageDraw
    mask = Image.new('L', SIZE)
    ImageDraw.Draw(mask).polygon([(version.x(x), y) for x, y in PLATE], fill=255)
    return Image.composite(surround, Image.new('RGBA', SIZE), mask).crop((version.x(810), 411, version.x(1110) + 1, 453))


PLATE = (810, 418), (888, 411), (1032, 411), (1110, 418), (1110, 444), (1080, 452), (840, 452), (810, 444)
PLATE_AT = 465, 417                     # of the wide frame: its middle under the movie, its top
ROUND_PARTS = ((180, 0, 460, 44), (180, 410, 460, 70)), ((503, 44, 137, 366),)


def sheet(pictures):
    """(w, h, [(x, y)], raw chunk) of pictures on one sheet: 255 colours and a clear one."""
    import numpy as np
    from PIL import Image
    order = sorted(range(len(pictures)), key=lambda i: (-pictures[i].height, -pictures[i].width))
    best = None
    for w in range(16 * -(-max(p.width for p in pictures) // 16), 641, 16):
        at, x, y, tall = {}, 0, 0, 0
        columns = []                    # [x, width, next y]: a picture goes under the first column wide enough
        for i in order:
            pw, ph = pictures[i].size
            spot = next((c for c in columns if c[1] >= pw + 1 and c[2] + ph <= tall), None)
            if spot:
                at[i] = spot[0], spot[2]
                spot[2] += ph + 1
                continue
            if x + pw > w:
                x, y = 0, tall
                columns = []
            at[i] = x, y
            columns.append([x, pw + 1, y + ph + 1])
            tall = max(tall, y + ph + 1)
            x += pw + 1
        h = -(-max(at[i][1] + pictures[i].height for i in at) // 4) * 4
        if h <= 1024 and (not best or w * h < best[0]):
            best = w * h, w, h, at
    _, w, h, at = best
    whole = Image.new('RGBA', (w, h))
    for i, p in enumerate(pictures):
        whole.paste(p, at[i])
    a = np.asarray(whole)
    solid = a[:, :, 3] > 127
    seen = Image.fromarray(a[solid][:, :3].reshape(1, -1, 3)).quantize(255, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    index = np.zeros((h, w), np.uint8)
    index[solid] = np.asarray(seen).reshape(-1) + 1
    palette = ([0, 0, 0] + (seen.getpalette() or [])[:765] + [0] * 768)[:768]
    raw = bytearray(1024 + w * h)
    for i in range(1, 256):
        raw[T.swizzle(i) * 4:T.swizzle(i) * 4 + 4] = bytes(palette[3 * i:3 * i + 3]) + b'\x80'
    pixels = np.empty(w * h, np.uint8)
    pixels[X.layout(w, h)] = index.reshape(-1)
    raw[1024:] = pixels.tobytes()
    return w, h, [at[i] for i in range(len(pictures))], bytes(raw)


def container(groups, still):
    """A frame container: groups = [[picture, ..], ..], a sheet each, numbered through; still = [(kind, number, x, y), ..],
    its first animation, front to back. The standard frame's other six are empty."""
    from bga_codec import lzss_encode
    sheets = [sheet(g) for g in groups]
    rects = [(x, n * 1024 + y, *p.size) for n, (g, s) in enumerate(zip(groups, sheets)) for (x, y), p in zip(s[2], g)]
    rects_at = -(-(16 + 4 * len(sheets)) // 16) * 16
    records_at = rects_at + 8 * len(rects)
    keys_at = records_at + 36 * (len(still) + 2)
    table_at = keys_at + 24 * len(still)
    meta = bytearray(-(table_at + 4 * 7) // 16 * -16)
    struct.pack_into('<4H2I', meta, 0, 0, len(sheets), 7, len(rects), rects_at, table_at)
    for n, (w, h, _, _) in enumerate(sheets):
        struct.pack_into('<2H', meta, 16 + 4 * n, w, h)
    for n, r in enumerate(rects):
        struct.pack_into('<4H', meta, rects_at + 8 * n, *r)
    for n, (kind, number, x, y) in enumerate(still):
        keys = keys_at + 24 * n
        struct.pack_into('<6HI2H4I', meta, records_at + 36 * n, kind, number, 0, 100, 0, 60, 0, 0, 0, keys, 0, 0, 0)
        struct.pack_into('<H2hH H2hH H6x', meta, keys, 0, x, y, 0, 60, x, y, 0, 0xffff)
    end = records_at + 36 * len(still)
    for at, centre in ((end, (SIZE[0] // 2, SIZE[1] // 2)), (end + 36, (0, 0))):
        struct.pack_into('<6HI2H4I', meta, at, 0xffff, 0xffff, 0, 0xffff, 0, 60, 0, *centre, 0, 0, 0, 0)
    struct.pack_into('<7I', meta, table_at, records_at, *[end + 36] * 6)
    chunks = [bytes(meta)] + [s[3] for s in sheets]
    packed = [lzss_encode(c, 48) for c in chunks]
    return (struct.pack('<HH', 4 + 8 * len(chunks), len(sheets)) +
            b''.join(struct.pack('<II', len(c), len(p)) for c, p in zip(chunks, packed)) + b''.join(packed))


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
        panel, surround = lettered(panel_art, version, PANEL_TEXT), lettered(surround_art, version, ROUND_TEXT)
        x, y, w, h = version.lane
        parts = [cut(panel, panel_parts(panel, version))]
        if version is FULL:
            parts += [cut(surround, p) for p in ROUND_PARTS]
        else:
            bpm = plate(surround, version)
            parts[0].append((bpm, (PLATE_AT[0] - bpm.width // 2, PLATE_AT[1])))
        placed = [at for group in parts for _, at in group]
        still = [(3, CALLBACK, 0, 0), (0, HUD.index(version.sprite), x, y)]
        still += [(0, len(HUD) + n, *at) for n, at in enumerate(placed)]
        for black in (False, True):
            lane = Image.new('RGBA', (w, h), (0, 0, 0, 255)) if black else panel.crop((x, y, x + w, y + h))
            pictures = hud(version, lane)
            groups = [[pictures[n] for n in HUD]] + [[p for p, _ in group] for group in parts]
            out['%s%s.if' % (name, '_black' if black else '')] = container(groups, still)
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
