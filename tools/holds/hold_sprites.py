"""Arcade charge-note textures (graphic .ifs) -> EMPRESS-size SPR1 sprites for the hold renderer.

  python3 tools/holds/hold_sprites.py CONTENTS OUT/

CN, BSS and MSS come from notes_cn00.ifs. HCN and HBSS have a file of their own, notes_hcn00.ifs (the same image names
in both; notes_cn00's notes_cn2_* / notes_bss2_* look like plain CN); without it, notes_cn00's are used.

Writes OUT/<name>.spr (SPR1, 8-bit, own palette), OUT/sprites.json (sizes, pivots) and OUT/preview.png for the
narrow (16:9) lanes, and the same in OUT/wide for the wide (4:3) lanes.

Sizes, in EMPRESS's frame: white-key lanes 18 px, blue-key lanes 14 px, turntable 30 px; notes 16 px wide, 6 rows tall (the game's note
sprites are 6 rows: launcher/main.c note_hook). Caps keep the arcade texture's aspect (a 54 x 26
cap is about 2x a normal note's height in the arcade), so they
are 16 x 12, 12 x 12 and 28 x 12 frame px (widths: see WIDTH; heights: CAP_ROWS). Bodies are one tile
of the arcade beam scaled the same way, drawn stretched (zoomY) between the caps.

All 36 sprites share one palette: cont_add (launcher/cont.c) rejects sprites added to a container
together unless their own palettes are byte-identical ("sprites use different palettes").

SPR1 (launcher/main.c spr_file / spr_tex): "SPR1", u16 w, u16 h, u16 sheet (0xffff = own palette),
u8 clear index, u8 0, w*h index bytes, then 256 RGBA palette entries in GS CSM1 order (entry
i ^ (((i >> 3) ^ (i >> 4)) & 1) * 0x18 holds colour i), alpha 0..0x80.
"""
import json
import struct
import sys
from pathlib import Path

# Sizes in frame pixels. Lane insides: white 15, blue 11, turntable 27. Caps and bodies are one px wider (16 / 12 / 28)
# so they reach the lane lines, as in the arcade; the beam art's dark edge columns make the body read slimmer.
WIDTH = {'white': 17, 'black': 13, 'scr': 29}   # one more than the lane-line fit, the extra column on the right
# x pivots: the note x the game hands over is right of the lane's centre (its own notes sit half a pixel
# right too): half a pixel left of the sprite's middle
PIVOT_X = {'white': 8, 'black': 6, 'scr': 14}   # anchored on the left: the extra column is on the right
CAP_WIDTH = WIDTH
CAP_PIVOT_X = PIVOT_X
# the wide (4:3) lanes, measured on a capture: line spacing 28 / 24 / 51, one less as above; drawn into OUT/wide with
# their own palette (the launcher gives them to the container whose notes are wide), the pivot half the width
WIDE = {'white': 27, 'black': 23, 'scr': 50}
# cap heights: the coloured band of every cap texture is about half of its 26 rows (12-13) and that of
# the MSS middle note 12 of its 38: scaled to 12 / 19 rows, the band is 6 rows, a normal note's height,
# as in the arcade (the rest of the cap, silver ring and dark middle, scales with it)
NOTE_ROWS = 6
CAP_ROWS = {'cap': 12, 'middle': 19}
ROWS_PER_PX = 448 / 360            # EMPRESS frame rows per screen pixel (640 x 448 shown at 640 x 360)
WIDE_ROWS_PER_PX = 448 / 480       # 4:3: shown at 640 x 480

# (output name, arcade name, lane kind, part)
def catalogue():
    rows = []
    for kind, pre in (('cn', 'notes_cn'), ('hcn', 'notes_cn2')):
        for col in ('white', 'black'):
            for part in ('start', 'end'):
                rows.append(('%s_%s_%s' % (kind, col, part), '%s_%s_%s' % (pre, col, part), col, 'cap'))
            for b in range(5 if kind == 'hcn' else 3):
                rows.append(('%s_%s_beam%d' % (kind, col, b), '%s_%s_beam%d' % (pre, col, b), col, 'body'))
    for kind, pre in (('bss', 'notes_bss'), ('hbss', 'notes_bss2')):
        for part in ('start', 'end'):
            rows.append(('%s_%s' % (kind, part), '%s_%s' % (pre, part), 'scr', 'cap'))
        for b in range(5 if kind == 'hbss' else 3):
            rows.append(('%s_beam%d' % (kind, b), '%s_beam%d' % (pre, b), 'scr', 'body'))
    # multi-spin scratch middle note (the BSS bar with the light-blue turn mark), last so the others keep
    # their places: drawn centred on a joint, where one section ends and the next starts
    rows.append(('mss_middle', 'notes_mss_middle', 'scr', 'cap'))
    return rows


OLD_NAMES = {'notes_mss_middle': 'notes_bss_middle_2'}     # the same texture in older notes_cn00.ifs files


def swizzle(i):
    return i ^ ((((i >> 3) ^ (i >> 4)) & 1) * 0x18)


def shared_palette(images):
    """One 256-entry RGBA palette (index 0 transparent) for all the sprites: the launcher's cont_add
    takes the sprites added to a container in one call only if their palettes are identical."""
    from PIL import Image
    import numpy as np
    px = np.concatenate([np.asarray(i.convert('RGBA')).reshape(-1, 4) for i in images])
    px = px[px[:, 3] >= 8]
    strip = Image.fromarray(px.reshape(1, -1, 4), 'RGBA')
    q = strip.quantize(colors=255, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE)
    pal = np.array(q.getpalette(rawmode='RGBA')[:255 * 4], dtype=np.uint8).reshape(-1, 4)
    colours = np.zeros((256, 4), np.uint8)
    colours[1:len(pal) + 1] = pal
    return colours


def spr1(img, colours=None):
    """RGBA PIL image -> SPR1 bytes with its own palette (index 0 = transparent). `colours`: a shared
    256 x RGBA palette (alpha 0..255) from shared_palette; by default one is made for this image."""
    import numpy as np
    a = np.asarray(img.convert('RGBA')).astype(np.int32)
    h, w = a.shape[:2]
    if colours is None:
        colours = shared_palette([img])
    c = colours.astype(np.int32)
    flat = a.reshape(-1, 4)
    opaque = flat[:, 3] >= 8
    idx = np.zeros(len(flat), np.int32)
    if opaque.any():
        d = ((flat[opaque][:, None, :] - c[None, 1:, :]) ** 2).sum(2)
        idx[opaque] = d.argmin(1) + 1
    table = np.zeros((256, 4), np.uint8)
    ps2 = colours.copy()
    ps2[:, 3] = np.clip(np.round(colours[:, 3].astype(np.int32) * 0x80 / 255), 0, 0x80).astype(np.uint8)
    ps2[0] = 0
    for i in range(256):
        table[swizzle(i)] = ps2[i]
    return b'SPR1' + struct.pack('<HHHBB', w, h, 0xffff, 0, 0) + idx.astype(np.uint8).tobytes() + table.tobytes()


def decode(spr):
    """SPR1 with own palette -> RGBA (alpha 0..255) PIL image, as the launcher reads it."""
    from PIL import Image
    import numpy as np
    w, h, sheet, clear, _ = struct.unpack_from('<HHHBB', spr, 4)
    if spr[:4] != b'SPR1' or sheet != 0xffff:
        raise ValueError('not an own-palette SPR1')
    px = np.frombuffer(spr, np.uint8, w * h, 12).reshape(h, w)
    table = np.frombuffer(spr, np.uint8, 0x400, 12 + w * h).reshape(256, 4)
    colours = table[[swizzle(i) for i in range(256)]].astype(np.int32)
    colours[:, 3] = np.minimum(255, colours[:, 3] * 255 // 0x80)
    return Image.fromarray(colours[px].astype(np.uint8), 'RGBA')


def arcade_files(args, pattern):
    """The .ifs files named by args: files, wildcards (Windows shells pass them through), or folders: the graphic
    folder itself, or the arcade's contents (or data) folder holding data/graphic."""
    out = []
    for f in args:
        if f.is_dir():
            here = next((d for d in (f, f / 'graphic', f / 'data' / 'graphic', f / 'contents' / 'data' / 'graphic')
                         if any(d.glob(pattern))), f)
            out += sorted(here.glob(pattern))
        elif any(c in str(f) for c in '*?['):
            out += sorted(f.parent.glob(f.name))
        else:
            out.append(f)
    return out


def scaled(src, kind, part, wide=False):
    from PIL import Image
    w = WIDE[kind] if wide else (CAP_WIDTH if part == 'cap' else WIDTH)[kind]
    if part == 'cap':
        h = CAP_ROWS['middle' if src.height > 30 else 'cap']
    else:
        h = max(2, round(src.height * w / src.width * (WIDE_ROWS_PER_PX if wide else ROWS_PER_PX)))
    return src.resize((w, h), Image.LANCZOS)


def pivot_x(kind, part, wide):
    return WIDE[kind] // 2 if wide else (CAP_PIVOT_X if part == 'cap' else PIVOT_X)[kind]


def write_set(sources, out, wide):
    """One sprite set (catalogue order, one palette) into OUT: the .spr files, sprites.json and preview.png."""
    from PIL import Image
    out.mkdir(parents=True, exist_ok=True)
    rows = [(name, arcade, kind, part, scaled(sources[arcade], kind, part, wide)) for name, arcade, kind, part in catalogue()]
    colours = shared_palette([r[4] for r in rows])
    manifest, previews = {}, []
    for name, arcade, kind, part, img in rows:
        data = spr1(img, colours)
        (out / (name + '.spr')).write_bytes(data)
        manifest[name] = {'from': arcade, 'lane': kind, 'part': part, 'w': img.width, 'h': img.height,
                          'pivot': [pivot_x(kind, part, wide), img.height if part == 'cap' else 0]}
        previews.append((name, decode(data)))
    (out / 'sprites.json').write_text(json.dumps(manifest, indent=1) + '\n', encoding='utf-8')
    cell = 64 if wide else 40
    sheet = Image.new('RGBA', (cell * 8, cell * ((len(previews) + 7) // 8)), (24, 24, 28, 255))
    for i, (name, img) in enumerate(previews):
        big = img.resize((img.width * 2, img.height * 2), Image.NEAREST)
        sheet.alpha_composite(big, ((i % 8) * cell + (cell - big.width) // 2, (i // 8) * cell + 4))
    sheet.save(out / 'preview.png')
    return len(previews)


def textures(arcade):
    """(notes_cn00.ifs, notes_hcn00.ifs) under an arcade folder, None for one that is not there."""
    cn = next(iter(arcade_files([Path(arcade)], 'notes_cn00.ifs') or sorted(Path(arcade).rglob('notes_cn00.ifs'))), None)
    hell = cn.with_name('notes_hcn00.ifs') if cn else None
    return cn, hell if hell and hell.is_file() else None


def build(cn, hell, out):
    """Both sets (OUT and OUT/wide) from the texture files; returns the number of sprites in each."""
    import tempfile
    import konami_tex
    from PIL import Image
    with tempfile.TemporaryDirectory() as tmp:
        plain, own = Path(tmp) / 'cn', Path(tmp) / 'hcn'
        konami_tex.main([str(cn), str(plain)])
        if hell:
            konami_tex.main([str(hell), str(own)])
        sources = {}
        for name, arcade, _, _ in catalogue():
            folders = (own, plain) if name.startswith(('hcn_', 'hbss_')) else (plain,)
            names = [n for n in (arcade, OLD_NAMES.get(arcade)) if n]
            src = next((d / (n + '.png') for d in folders for n in names if (d / (n + '.png')).is_file()), None)
            if src is None:
                raise ValueError('%s has no %s' % (cn, arcade))
            sources[arcade] = Image.open(src).convert('RGBA')
        write_set(sources, out / 'wide', True)
        return write_set(sources, out, False)


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 2:
        sys.exit(__doc__)
    cn, hell = textures(argv[0])
    if cn is None:
        sys.exit('no notes_cn00.ifs under %s' % argv[0])
    out = Path(argv[1])
    print('%d sprites -> %s (and %s)' % (build(cn, hell, out), out, out / 'wide'))


if __name__ == '__main__':
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'release'))      # konami_tex.py, in the repo
    main()
