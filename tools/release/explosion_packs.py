#!/usr/bin/env python3
"""Arcade note explosions (data/graphic/expNN.ifs) -> MEGAMIX custom explosion packs, picked in the customize menu.

  py explosion_packs.py CONTENTS MEGAMIX

The launcher reads custom/catalog.txt ("MMCA1", then `kind id frames x y path name` lines; kind 1 = explosion) and
adds each path as a data1 container; the runtime draws animation 0 of it in place of the game's own explosion,
frame by frame (customize_assets.c ca_bomb_map: tick = frames - the lane's countdown). Its layout is EMPRESS's own
explosion container's (data1 0x92, animations 10..18), every frame one 36-byte record:
  u16 0, u16 sprite, u16 blend (2 = additive, as EMPRESS's DEFAULT), u16 100, u16 first tick, u16 end tick, u32 0,
  u16 anchor x, u16 anchor y (the hit point in the sprite), u32 position keys, u32 0, u32 level keys, u32 0
then an end record (sprite 0xffff) spanning the whole animation. Position keys are (u16 tick, 6 zero bytes) at the
record's first and end tick, then 0xffff; level keys (u16 tick, u8 100, u8 100) at its first tick, then 0xffff
(EMPRESS's own read 91 or 100, then 100). All frames share one sheet and palette, as each of EMPRESS's explosions
does: the game holds one texture per explosion, and frames on separate sheets overwrote one another while drawn.

The arcade draws the explosions with additive layers, so each frame is rendered on black at 60 fps and drawn
additively: black adds nothing. Sizes follow EMPRESS's DEFAULT explosion against the arcade's classic one (exp00):
113 px for its 256 px stage. Frames are trimmed to their lit part and packed on one 256-colour sheet; a pack over BUDGET
bytes of sheet shows every frame twice as long and keeps half of them (EMPRESS's own hold each 2 ticks), then
shrinks. A pack's file name carries its content hash: the launcher's prepared build is keyed by catalog.txt.
"""
import argparse
import hashlib
import re
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / 'vendor'))
import text_native as T  # noqa: E402

SCALE = 113 / 256
BUDGET = 160 * 1024             # sheet bytes (palette + pixels) of one pack
LEVEL = (100, 100)              # each frame's level key (EMPRESS's own: 91 or 100, then 100); None: an empty list
LIT = 8                         # a pixel brighter than this in any channel is part of the explosion
FADE = (16, 40)                 # glow fainter than 16 goes black, ramping back to full at 40: the PS2's 16-bit screen
                                # dithers faint colour into a dot grid, and most of an arcade explosion is faint glow
COMPILED = 'custom/compiled/'
# the arcade's own names (its customize list, by expNN); EMPRESS has 0-8 under the same names, so those say (AC)
NAMES = ('Default (AC)', 'First generation (AC)', '9th style (AC)', 'IIDX RED (AC)', 'HAPPY SKY (AC)', 'DistorteD (AC)',
         'GOLD (AC)', 'DJ TROOPERS (AC)', 'EMPRESS (AC)', 'SIRIUS', 'Resort Anthem', 'Lincle', 'tricoro', 'SPADA',
         'Only One Bomb', 'PENDUAL', 'copula', 'SINOBUZ', 'CANNON SPARK', 'Rootage', 'HEROIC VERSE', 'BISTROVER',
         'Nice Flash', 'RESIDENT', 'EPOLIS', 'Pinky Crush', 'Sparkle Shower', 'ZINRAI')
CATALOG = 'custom/catalog.txt'


def render(path, scale):
    """[(RGB array)] of the explosion's frames at 60 fps on black, and the stage centre in them."""
    import numpy as np
    import arcade_layers as L
    from bemani.format.afp.types import Color, Matrix
    layers = L.Layers(path)
    clip = Path(path).stem
    if clip not in layers.names:
        raise ValueError('%s holds no %s animation' % (path, clip))
    box = layers.r.compute_path_location(clip)
    frames = [np.asarray(img.convert('RGB')) for img in layers.r.render_path(
        clip, background_color=Color(0.0, 0.0, 0.0, 1.0), only_frames=list(range(1, layers.length(clip) + 1)),
        movie_transform=Matrix.affine(a=scale, b=0.0, c=0.0, d=scale, tx=0.0, ty=0.0))]
    return [faded(f) for f in frames], (box.width * scale / 2, box.height * scale / 2)


def faded(frame):
    """The frame with its faint glow taken out (FADE), its colours kept."""
    import numpy as np
    low, full = FADE
    m = frame.max(2).astype(np.float32)
    level = np.where(m >= full, m, np.clip((m - low) * full / (full - low), 0, None))
    return (frame * (level / np.maximum(m, 1))[..., None]).round().astype(np.uint8)


def trimmed(frames, centre):
    """[(x0, y0, RGB crop)] of each lit frame (unlit ones dropped from the end, kept blank inside); every crop holds
    the centre, so its anchor (the hit point) stays inside it, as in EMPRESS's own frames."""
    out = []
    cx, cy = round(centre[0]), round(centre[1])
    for f in frames:
        lit = (f.max(2) > LIT).nonzero()
        if not len(lit[0]):
            out.append(None)
            continue
        y0, y1 = min(lit[0].min(), cy), min(max(lit[0].max() + 1, cy + 1), f.shape[0])
        x0, x1 = min(lit[1].min(), cx), min(max(lit[1].max() + 1, cx + 1), f.shape[1])
        out.append((int(x0), int(y0), f[y0:y1, x0:x1]))
    while out and out[-1] is None:
        out.pop()
    return out


def packed(crops):
    """(sheet w, sheet h, [(x, y) of each lit crop]): all frames on one sheet, as EMPRESS keeps each explosion (the
    game holds one texture per explosion: frames on several sheets overwrote one another while drawn). Rows of
    crops a pixel apart, so filtering at an edge reads black; the width (128-640, whole 8-bit pages) that wastes
    least, the height in whole pages (64) and at most 704, the bounds of EMPRESS's own sheets."""
    sizes = [(c[2].shape[1], c[2].shape[0]) for c in crops if c]
    order = sorted(range(len(sizes)), key=lambda k: -sizes[k][1])
    best = None
    for width in range(128, 641, 128):
        if any(w + 1 > width for w, _ in sizes):
            continue
        at, x, y, row = [None] * len(sizes), 0, 0, 0
        for k in order:
            w, h = sizes[k]
            if x + w + 1 > width:
                x, y, row = 0, y + row + 1, 0
            at[k] = (x, y)
            x, row = x + w + 1, max(row, h)
        height = -(-(y + row + 1) // 64) * 64
        if height <= 704 and (best is None or width * height < best[0] * best[1]):
            best = (width, height, at)
    if best is None:
        raise ValueError('explosion frames do not fit one sheet')
    return best


def cost(crops):
    width, height, _ = packed(crops)
    return 1024 + width * height


def fit(frames, centre):
    """(crops, ticks per frame, scale factor applied after SCALE) within BUDGET: every frame shown for 2 ticks
    first (half of them kept), then the art shrunk; ValueError if it still does not fit at a third."""
    import numpy as np
    from PIL import Image
    step, shrink = 1, 1.0
    while shrink > 0.33:
        crops = trimmed(frames[::step], (centre[0] * shrink, centre[1] * shrink))
        try:
            if cost(crops) <= BUDGET:
                return crops, step, shrink
        except ValueError:                                  # a frame wider than any sheet: shrink
            pass
        if step == 1 and len(frames) > 2:
            step = 2
            continue
        shrink *= 0.9
        frames = [np.asarray(Image.fromarray(f).resize((max(1, round(f.shape[1] * 0.9)), max(1, round(f.shape[0] * 0.9))),
                                                       Image.LANCZOS)) for f in frames]
    raise ValueError('too big for an explosion')


def sheet(crops):
    """(w, h, [(x, y) of each lit crop], raw chunk: swizzled RGBA palette, alpha 0x80, then PSMT8 pixels): every
    frame on one sheet with one 256-colour palette."""
    import numpy as np
    from PIL import Image
    sw, sh, at = packed(crops)
    rgb = np.zeros((sh, sw, 3), np.uint8)
    for (x, y), c in zip(at, [c for c in crops if c]):
        rgb[y:y + c[2].shape[0], x:x + c[2].shape[1]] = c[2]
    img = Image.fromarray(rgb).quantize(256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    pal = (img.getpalette() or [])[:768]
    pal += [0] * (768 - len(pal))
    raw = bytearray(1024 + sw * sh)
    for i in range(256):
        raw[T.swizzle(i) * 4:T.swizzle(i) * 4 + 4] = bytes((pal[3 * i], pal[3 * i + 1], pal[3 * i + 2], 0x80))
    pixels = np.empty(sw * sh, np.uint8)
    pixels[layout(sw, sh)] = np.asarray(img, np.uint8).reshape(-1)
    raw[1024:] = pixels.tobytes()
    return sw, sh, at, bytes(raw)


_layouts = {}


def layout(w, h):
    """Where each pixel (row-major) goes in a PSMT8 sheet (text_native.offset, all at once)."""
    if (w, h) not in _layouts:
        import numpy as np
        y, x = np.mgrid[0:h, 0:w]
        xr = x ^ (4 * (((y >> 1) ^ (y >> 2)) & 1))
        _layouts[w, h] = ((y >> 2) * 4 * w + (y & 1) * 2 * w + (x >> 4) * 32 + 4 * (xr & 7) + 2 * ((xr >> 3) & 1)
                          + ((y & 3) >> 1)).reshape(-1)
    return _layouts[w, h]


def container(crops, centre, ticks):
    """A data1 container with animation 0 playing the crops, ticks each, from one sheet; (bytes, total ticks, anchor)."""
    from bga_codec import lzss_encode
    shown = [(k, c) for k, c in enumerate(crops) if c]
    sw, sh, at, raw = sheet(crops)
    n = len(shown)
    rects_at = 208
    records_at = rects_at + 8 * n
    keys_at = records_at + 36 * (n + 1)
    table_at = keys_at + 32 * n
    meta = bytearray(table_at + 4)
    total = len(crops) * ticks
    struct.pack_into('<4H2I', meta, 0, 0, 1, 1, n, rects_at, table_at)
    struct.pack_into('<2H', meta, 16, sw, sh)
    cx, cy = round(centre[0]), round(centre[1])
    for s, ((k, (x0, y0, img)), (x, y)) in enumerate(zip(shown, at)):
        struct.pack_into('<4H', meta, rects_at + 8 * s, x, y, img.shape[1], img.shape[0])
        keys = keys_at + 32 * s
        struct.pack_into('<6HI2H4I', meta, records_at + 36 * s, 0, s, 2, 100, k * ticks, (k + 1) * ticks, 0,
                         cx - x0, cy - y0, keys, 0, keys + 24, 0)
        struct.pack_into('<H6xH6xH6x', meta, keys, k * ticks, (k + 1) * ticks, 0xffff)
        struct.pack_into('<H2BH2x', meta, keys + 24, k * ticks, *LEVEL, 0xffff) if LEVEL else struct.pack_into('<H', meta, keys + 24, 0xffff)
    struct.pack_into('<6HI2H4I', meta, records_at + 36 * n, 0xffff, 0xffff, 0, 0xffff, 0, total, 0, cx, cy, 0, 0, 0, 0)
    struct.pack_into('<I', meta, table_at, records_at)
    chunks = [bytes(meta), raw]
    packed = [lzss_encode(c, 48) for c in chunks]
    head = struct.pack('<HH', 4 + 8 * 2, 1) + b''.join(struct.pack('<II', len(r), len(p)) for r, p in zip(chunks, packed))
    return head + b''.join(packed), total, (cx, cy)


def build_pack(path):
    """(container bytes, total ticks, anchor) of one expNN.ifs."""
    frames, centre = render(path, SCALE)
    crops, ticks, shrink = fit(frames, centre)
    if not any(crops):
        raise ValueError('%s draws nothing' % path)
    return container(crops, (centre[0] * shrink, centre[1] * shrink), ticks)


def read_catalog(megamix):
    """Catalog lines kept from other tools: not ours (paths outside COMPILED + 'arcade_exp')."""
    path = Path(megamix) / CATALOG
    if not path.is_file():
        return []
    lines = path.read_text(encoding='utf-8').splitlines()[1:]
    return [l for l in lines if l.strip() and (' %sarcade_exp' % COMPILED) not in l]


def build(contents, megamix, progress=print):
    megamix = Path(megamix)
    sources = sorted(p for p in (Path(contents) / 'data' / 'graphic').glob('exp*.ifs') if re.fullmatch(r'exp\d\d', p.stem))
    if not sources:
        progress('no note explosions under %s/data/graphic' % contents)
        return []
    keep = read_catalog(megamix)
    taken = {int(l.split()[1]) for l in keep if l.split()[0] == '1'}
    out = megamix / COMPILED
    out.mkdir(parents=True, exist_ok=True)
    made, lines = [], []
    for i, src in enumerate(sources):
        number = int(src.stem[3:])
        pack = number + 1                       # the customize setting stores it: the same art keeps the same id
        if pack > 63 or pack in taken:
            progress('%s: skipped (customize id %d is in use)' % (src.name, pack))
            continue
        progress('[%d/%d] %s' % (i + 1, len(sources), src.name))
        try:
            data, ticks, (x, y) = build_pack(src)
        except Exception as e:  # noqa: BLE001 - one broken animation must not stop the rest
            progress('%s: skipped (%s)' % (src.name, e))
            continue
        if not (0 <= x <= 256 and 0 <= y <= 256 and ticks <= 120):
            progress('%s: skipped (too big for an explosion)' % src.name)
            continue
        name = 'arcade_%s-%s.bin' % (src.stem, hashlib.sha256(data).hexdigest()[:12])   # new art, new cache key
        dest = out / name
        if not dest.is_file() or dest.read_bytes() != data:
            tmp = dest.with_suffix('.tmp')
            tmp.write_bytes(data)
            tmp.replace(dest)
        lines.append('1 %d %d %d %d %s%s %s' % (pack, ticks, x, y, COMPILED, name,
                                                 NAMES[number] if number < len(NAMES) else 'ARCADE %02d' % number))
        made.append(name)
    for old in out.glob('arcade_exp*.bin'):
        if old.name not in made:
            old.unlink()
    kinds = sorted(keep + lines, key=lambda l: int(l.split()[0]))
    tmp = megamix / (CATALOG + '.tmp')
    tmp.write_text('MMCA1\n' + ''.join(l + '\n' for l in kinds), encoding='utf-8', newline='\n')
    tmp.replace(megamix / CATALOG)
    progress('note explosions: %d packs' % len(made))
    return made


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('contents', type=Path, help="the arcade's contents folder")
    p.add_argument('megamix', type=Path, help='your MEGAMIX folder')
    a = p.parse_args(argv)
    build(a.contents, a.megamix)


if __name__ == '__main__':
    main()
