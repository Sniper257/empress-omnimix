#!/usr/bin/env python3
"""The arcade's SPARKLE SHOWER play frame (data/graphic/gmframe33.ifs) -> MEGAMIX/skins/frames/sparkle_shower.

  py arcade_frame.py CONTENTS MEGAMIX

Four containers that stand in for the standard frame (data1 67) while 1P plays alone: left*.if, the lane panel over a
large movie, for the standard display mode, and full*.if, with the arcade's surround, for the arcade one; *_black.if
have an empty lane for the black lane mod.

The art is 1920x1080. Scaled to the game's 640x480 its lane and keys fall on EMPRESS's own, but the lettering does
not survive: it is wiped first and drawn again in a font made for that size, as are the digits, gauge and timer. They
are sprites with fixed numbers (HUD below = tools/offdisc/arcade_frame.c), drawn by the runtime for callback 100.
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
LANE = 25, 0, 144, 321                  # x, y, w, h; sprite 3 as in EMPRESS's (songdb.S lane_spr)
CALLBACK = 100
DARK = 8, 9, 11
WHITE = 255, 255, 255
GAUGE = 50, 10                          # cells of 3 px, height
CELLS = {'lit': ((60, 235, 255), (255, 60, 70)), 'dim': ((12, 52, 58), (74, 14, 20)),
         'hard': ((255, 60, 70),) * 2, 'hard_dim': ((74, 14, 20),) * 2}
DIGITS = (('percent', 8, 9), ('score', 10, 8), ('speed', 8, 8), ('bpm', 11, 10))
LEVELS = (('NORMAL', (90, 190, 255)), ('HYPER', (255, 200, 60)), ('ANOTHER', (255, 90, 90)),
          ('BEGINNER', (110, 230, 90)), ('LEGGENDARIA', (255, 110, 255)))
HUD = ('lit', 'dim', 'hard', 'lane', 'hard_dim', 'timer', 'dot', 'level') + tuple(
    '%s%d' % (name, d) for name, _, _ in DIGITS for d in range(10)) + tuple(name for name, _ in LEVELS)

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
PANEL_TEXT = (('GROOVE GAUGE', 47, 391), ('SCORE', 80, 418), ('HI-SPEED', 139, 418), ('S', 18, 18), ('E', 18, 306), ('%', 165, 390))
ROUND_TEXT = (('BPM', 320, 444), ('MIN', 287, 444), ('MAX', 354, 444))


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


def gauge(colours):
    from PIL import Image
    cells, h = GAUGE
    img = Image.new('RGBA', (cells * 3, h), DARK + (255,))
    for x in range(cells * 3):
        for y in range(h):
            if x % 3 < 2:
                shade = 1.15 if y < 2 else .75 if y > 7 else 1
                img.putpixel((x, y), tuple(min(255, int(v * shade)) for v in colours[x // 3 >= 40]) + (255,))
    return img


def timer():
    from PIL import Image
    img = Image.new('RGBA', (3, 8), (255, 170, 40, 255))
    for x, y in ((1, 2), (1, 3), (1, 4), (1, 5)):
        img.putpixel((x, y), (255, 244, 190, 255))
    return img


def hud(lane):
    """{name of HUD: picture}."""
    from PIL import Image
    out = {name: gauge(c) for name, c in CELLS.items()}
    out.update(lane=lane, timer=timer(), dot=Image.new('RGBA', (2, 2), WHITE + (255,)), level=word('LV.', WHITE))
    out.update({'%s%d' % (name, d): digit(str(d), w, h) for name, w, h in DIGITS for d in range(10)})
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


def scaled(img):
    """At the game's size, sharpened, with hard edges as its own frames have."""
    from PIL import Image, ImageFilter
    small = img.convert('RGBa').resize(SIZE, Image.LANCZOS).convert('RGBA')
    alpha = small.getchannel('A').point(lambda v: 255 if v >= 128 else 0)
    small = small.convert('RGB').filter(ImageFilter.UnsharpMask(1, 90, 0)).convert('RGBA')
    small.putalpha(alpha)
    return small


def art(path):
    """(panel, surround, lane), pictures at the game's size."""
    layers = X.open_layers(path)
    layers.r.textures = _Parts(layers.r.textures)
    panel, surround = (rendered(layers, c) for c in ('1p_frame', 'center_frame_sp'))
    panel = scaled(cleaned(panel, PANEL_WIPE, PANEL_FILL))
    surround = scaled(cleaned(surround, ROUND_WIPE, ROUND_FILL))
    for words, x, y in PANEL_TEXT:
        text(panel, words, x, y)
    for words, x, y in ROUND_TEXT:
        text(surround, words, x, y)
    x, y, w, h = LANE
    lane = panel.crop((x, y, x + w, y + h))
    panel.paste((0, 0, 0, 0), (x, y, x + w, y + h))
    return panel, surround, lane


def plate(surround):
    """The surround's BPM display alone."""
    from PIL import Image, ImageDraw
    mask = Image.new('L', SIZE)
    ImageDraw.Draw(mask).polygon(((270, 418), (296, 411), (344, 411), (370, 418), (370, 444), (360, 452), (280, 452), (270, 444)), fill=255)
    return Image.composite(surround, Image.new('RGBA', SIZE), mask)


PANEL_PARTS = ((0, 322, 204, 158), (0, 0, 25, 322), (169, 0, 13, 322))
PLATE_PART = (270, 411, 101, 42)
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


def frames(path):
    """{file name: container}."""
    from PIL import Image
    panel, surround, lane = art(path)
    out = {}
    cut = lambda img, boxes: [img.crop((x, y, x + w, y + h)) for x, y, w, h in boxes]
    for black in (False, True):
        pictures = hud(Image.new('RGBA', LANE[2:], (0, 0, 0, 255)) if black else lane)
        first = [pictures[name] for name in HUD]
        for full in (False, True):
            groups = [first, cut(panel, PANEL_PARTS) + ([] if full else cut(plate(surround), [PLATE_PART]))]
            boxes = list(PANEL_PARTS) + ([] if full else [PLATE_PART])
            for part in ROUND_PARTS if full else ():
                groups.append(cut(surround, part))
                boxes += part
            still = [(3, CALLBACK, 0, 0), (0, HUD.index('lane'), *LANE[:2])]
            still += [(0, len(HUD) + n, x, y) for n, (x, y, _, _) in enumerate(boxes)]
            out['%s%s.if' % ('full' if full else 'left', '_black' if black else '')] = container(groups, still)
    return out


def build(contents, megamix, progress=print):
    src, out = Path(contents) / SOURCE, Path(megamix) / OUT
    if not src.is_file():
        progress('no %s in the arcade folder' % SOURCE)
        return False
    stamp = hashlib.sha256(Path(__file__).read_bytes() + src.read_bytes()).hexdigest()
    names = [n + b + '.if' for n in ('left', 'full') for b in ('', '_black')]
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
