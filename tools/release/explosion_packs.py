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
LEVEL = (100, 100)              # each frame's level key (EMPRESS's own: 91 or 100, then 100)
LIT = 8                         # a pixel brighter than this in any channel is part of the explosion
COMPILED = 'custom/compiled/'
# the arcade's own names (its customize list, by expNN); EMPRESS has 0-8 under the same names, so those say (AC)
NAMES = ('Default (AC)', 'First generation (AC)', '9th style (AC)', 'IIDX RED (AC)', 'HAPPY SKY (AC)', 'DistorteD (AC)',
         'GOLD (AC)', 'DJ TROOPERS (AC)', 'EMPRESS (AC)', 'SIRIUS', 'Resort Anthem', 'Lincle', 'tricoro', 'SPADA',
         'Only One Bomb', 'PENDUAL', 'copula', 'SINOBUZ', 'CANNON SPARK', 'Rootage', 'HEROIC VERSE', 'BISTROVER',
         'Nice Flash', 'RESIDENT', 'EPOLIS', 'Pinky Crush', 'Sparkle Shower', 'ZINRAI')
CATALOG = 'custom/catalog.txt'
# the light at the judge line while a note is held (lnote00.ifs, bm2dx.dll 0x91e080): white key, blue key, turntable of
# CN / BSS, then of HCN / HBSS, and the ticks each kept frame shows. Catalog kind 0 id 63; holds_draw.c numbers them.
HOLDS, HOLD_ID = 'lnote00.ifs', 63
HOLD_CLIPS = ((('lnote00_lo_siro_push', 'lnote00_lo_ao_push', 'lnote00_lo_scr_push'), 2),
              (('lnote00_lo_siro2_push', 'lnote00_lo_ao2_push', 'lnote00_lo_scr2_push'), 3))
HOLD_TICKS = 24                 # their 25th frame is the first again


def open_layers(path):
    import arcade_layers
    return arcade_layers.Layers(path)


def render(layers, clip):
    """[(RGB array)] of a clip's frames at 60 fps on black, and the stage centre in them."""
    import numpy as np
    from bemani.format.afp.types import Color, Matrix
    if clip not in layers.names:
        raise ValueError('no %s animation' % clip)
    box = layers.r.compute_path_location(clip)
    frames = [np.asarray(img.convert('RGB')) for img in layers.r.render_path(
        clip, background_color=Color(0.0, 0.0, 0.0, 1.0), only_frames=list(range(1, layers.length(clip) + 1)),
        movie_transform=Matrix.affine(a=SCALE, b=0.0, c=0.0, d=SCALE, tx=0.0, ty=0.0))]
    return frames, (box.width * SCALE / 2, box.height * SCALE / 2)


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


def container(sheets):
    """A data1 container of looped or one-shot animations, sheets = [[(crops, centre, ticks per crop), ...], ...]: the
    animations are numbered through all sheets, those of one inner list share its sheet and palette."""
    from bga_codec import lzss_encode
    clips = [clip for group in sheets for clip in group]
    rects, records, images = [], [], []
    for n, group in enumerate(sheets):
        sw, sh, at, raw = sheet([c for crops, _, _ in group for c in crops])
        images.append((sw, sh, raw))
        lit = [c for crops, _, _ in group for c in crops if c]
        rects += [(x, n * 1024 + y, c[2].shape[1], c[2].shape[0]) for (x, y), c in zip(at, lit)]
    rects_at = 208
    records_at = rects_at + 8 * len(rects)
    keys_at = records_at + 36 * (len(rects) + len(clips))
    table_at = keys_at + 32 * len(rects)
    meta = bytearray(-(table_at + 4 * len(clips)) // 16 * -16)     # the sheet after it must start on a quadword: the game DMAs it
    struct.pack_into('<4H2I', meta, 0, 0, len(sheets), len(clips), len(rects), rects_at, table_at)
    for n, (sw, sh, _) in enumerate(images):
        struct.pack_into('<2H', meta, 16 + 4 * n, sw, sh)
    for s, r in enumerate(rects):
        struct.pack_into('<4H', meta, rects_at + 8 * s, *r)
    s, at = 0, records_at
    for a, (crops, centre, ticks) in enumerate(clips):
        struct.pack_into('<I', meta, table_at + 4 * a, at)
        cx, cy = round(centre[0]), round(centre[1])
        for k, c in enumerate(crops):
            if not c:
                continue
            first, end, keys = k * ticks, (k + 1) * ticks, keys_at + 32 * s
            struct.pack_into('<6HI2H4I', meta, at, 0, s, 2, 100, first, end, 0, cx - c[0], cy - c[1], keys, 0, keys + 24, 0)
            struct.pack_into('<H6xH6xH6x', meta, keys, first, end, 0xffff)
            struct.pack_into('<H2BH2x', meta, keys + 24, first, *LEVEL, 0xffff)
            s, at = s + 1, at + 36
        struct.pack_into('<6HI2H4I', meta, at, 0xffff, 0xffff, 0, 0xffff, 0, len(crops) * ticks, 0, cx, cy, 0, 0, 0, 0)
        at += 36
    chunks = [bytes(meta)] + [raw for _, _, raw in images]
    packed = [lzss_encode(c, 48) for c in chunks]
    head = struct.pack('<HH', 4 + 8 * len(chunks), len(sheets)) + b''.join(struct.pack('<II', len(r), len(p)) for r, p in zip(chunks, packed))
    return head + b''.join(packed)


def build_pack(path):
    """(container bytes, total ticks, anchor) of one expNN.ifs."""
    layers = open_layers(path)
    frames, centre = render(layers, Path(path).stem)
    crops, ticks, shrink = fit(frames, centre)
    if not any(crops):
        raise ValueError('%s draws nothing' % path)
    centre = (round(centre[0] * shrink), round(centre[1] * shrink))
    return container([[(crops, centre, ticks)]]), len(crops) * ticks, centre


def build_holds(path):
    """(container bytes, total ticks, anchor) of the held-note effects: HOLD_CLIPS, looped while a note is held."""
    layers = open_layers(path)
    sheets = []
    for clips, step in HOLD_CLIPS:
        sheets.append([])
        for clip in clips:
            frames, centre = render(layers, clip)
            sheets[-1].append((trimmed(frames[:HOLD_TICKS:step], centre), centre, step))
    return container(sheets), HOLD_TICKS, (0, 0)


def read_catalog(megamix):
    """Catalog lines kept from other tools: not ours (paths outside COMPILED + 'arcade_exp' / 'arcade_hold')."""
    path = Path(megamix) / CATALOG
    if not path.is_file():
        return []
    lines = path.read_text(encoding='utf-8').splitlines()[1:]
    return [l for l in lines if l.strip() and not any(' %sarcade_%s' % (COMPILED, x) in l for x in ('exp', 'hold'))]


def build(contents, megamix, progress=print):
    megamix, graphic = Path(megamix), Path(contents) / 'data' / 'graphic'
    sources = sorted(p for p in graphic.glob('exp*.ifs') if re.fullmatch(r'exp\d\d', p.stem))
    if not sources:
        progress('no note explosions under %s' % graphic)
        return []
    keep = read_catalog(megamix)
    taken = {tuple(map(int, l.split()[:2])) for l in keep}
    jobs = [(1, int(p.stem[3:]) + 1, p, build_pack,         # the customize setting stores the id: the same art keeps its own
             NAMES[int(p.stem[3:])] if int(p.stem[3:]) < len(NAMES) else 'ARCADE %s' % p.stem[3:]) for p in sources]
    if (graphic / HOLDS).is_file():
        jobs.insert(0, (0, HOLD_ID, graphic / HOLDS, build_holds, 'HELD NOTES'))
    out = megamix / COMPILED
    out.mkdir(parents=True, exist_ok=True)
    import arcade_layers
    from stamps import Stamps
    stamps = Stamps(out, 'explosions', (__file__, arcade_layers.__file__, T.__file__))
    made, lines = [], []
    for i, (kind, pack, src, make, label) in enumerate(jobs):
        if pack > 63 or (kind, pack) in taken:
            progress('%s: skipped (customize id %d is in use)' % (src.name, pack))
            continue
        kept = stamps.get(src)
        if kept and (out / kept[0]).is_file():
            progress('[%d/%d] %s: unchanged' % (i + 1, len(jobs), src.name))
            name, ticks, x, y = kept
        else:
            progress('[%d/%d] %s' % (i + 1, len(jobs), src.name))
            try:
                data, ticks, (x, y) = make(src)
            except Exception as e:  # noqa: BLE001 - one broken animation must not stop the rest
                progress('%s: skipped (%s)' % (src.name, e))
                continue
            if not (0 <= x <= 256 and 0 <= y <= 256 and ticks <= 120):
                progress('%s: skipped (too big for an explosion)' % src.name)
                continue
            name = 'arcade_%s-%s.bin' % ('hold' if make is build_holds else src.stem,
                                         hashlib.sha256(data).hexdigest()[:12])     # new art, new cache key
            dest = out / name
            if not dest.is_file() or dest.read_bytes() != data:
                tmp = dest.with_suffix('.tmp')
                tmp.write_bytes(data)
                tmp.replace(dest)
            stamps.put(src, [name, ticks, x, y])
        lines.append('%d %d %d %d %d %s%s %s' % (kind, pack, ticks, x, y, COMPILED, name, label))
        made.append(name)
    for old in [*out.glob('arcade_exp*.bin'), *out.glob('arcade_hold*.bin')]:
        if old.name not in made:
            old.unlink()
    stamps.save()
    kinds = sorted(keep + lines, key=lambda l: int(l.split()[0]))
    tmp = megamix / (CATALOG + '.tmp')
    tmp.write_text('MMCA1\n' + ''.join(l + '\n' for l in kinds), encoding='utf-8', newline='\n')
    tmp.replace(megamix / CATALOG)
    progress('note explosions: %d packs' % sum(l.startswith('1 ') for l in lines))
    return made


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('contents', type=Path, help="the arcade's contents folder")
    p.add_argument('megamix', type=Path, help='your MEGAMIX folder')
    a = p.parse_args(argv)
    build(a.contents, a.megamix)


if __name__ == '__main__':
    main()
