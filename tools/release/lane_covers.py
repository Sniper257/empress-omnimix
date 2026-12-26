#!/usr/bin/env python3
"""Arcade lane covers (data/graphic/laneNNN.ifs, still ones) -> MEGAMIX custom lane covers, picked in the launcher.

  py lane_covers.py CONTENTS MEGAMIX

EMPRESS draws its SUDDEN+ / LIFT cover from one container per cover and lane width (its table at 0x281e00: narrow
0x6e.., wide 0x93..): one 256x384 8-bit sheet holding a 233x321 (wide) or 144x321 (narrow) opaque sprite. Each arcade
cover (434x726) is scaled to fill the wide sprite, centred across and kept to its bottom (the edge in view while the
cover is partly down); the narrow one shows it whole at 3/4 width (as EMPRESS narrows its own art for narrow lanes). Each
is on its own 256-colour palette, written into a copy of EMPRESS's own grey cover container of that
width (only palette and pixels change). custom/catalog.txt gets `2 id 1 0 0 path name` (wide) and `3 ...` (narrow)
lines; the launcher registers them with the prepared build and its Lane cover setting picks one at start-up.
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
import arcade_names  # noqa: E402
import text_native as T  # noqa: E402

COMPILED = 'custom/compiled/'
CATALOG = 'custom/catalog.txt'
MAX_ID = 511
# EMPRESS's grey cover (customize cover 0) in both widths: the containers each pack copies
TEMPLATES = {'wide': ('a/7a/36', 233), 'narrow': ('a/7d/2f', 144)}
HEIGHT = 321
KIND = {'wide': 2, 'narrow': 3}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def template(megamix, width):
    """EMPRESS's own cover container of that width from the MEGAMIX folder (pinned by its installed manifest)."""
    rel, w = TEMPLATES[width]
    data = (Path(megamix) / rel).read_bytes()
    c = T.Container(data)
    if c.sizes != [(256, 384)] or c.rects != [(0, 0, w, HEIGHT)]:
        raise ValueError('%s is not EMPRESS\'s %s lane cover' % (rel, width))
    return data, c


def picture(path):
    """The cover's RGBA picture (PIL) from a still laneNNN.ifs."""
    import konami_tex as K
    from PIL import Image
    imgs = [i for i in K.images(Path(path).read_bytes()) if i['name'] == Path(path).stem]
    if not imgs:
        raise ValueError('%s holds no %s image' % (path, Path(path).stem))
    return Image.frombytes('RGBA', tuple(imgs[0]['size']), K.to_rgba(imgs[0]))


def fitted(img, w, h=HEIGHT):
    """img for a w x h cover, on black (EMPRESS's covers are opaque): scaled to fill it, centred across and kept to its
    bottom; for the narrow width the whole picture, narrowed."""
    from PIL import Image
    if w < TEMPLATES['wide'][1]:
        crop = img.resize((w, h), Image.LANCZOS)
    else:
        scale = max(w / img.width, h / img.height)
        big = img.resize((max(w, round(img.width * scale)), max(h, round(img.height * scale))), Image.LANCZOS)
        x = (big.width - w) // 2
        crop = big.crop((x, big.height - h, x + w, big.height))
    out = Image.new('RGBA', (w, h), (0, 0, 0, 255))
    out.alpha_composite(crop)
    return out.convert('RGB')


def container(base, c, rgb):
    """base (an EMPRESS cover container) with its sprite's palette and pixels from rgb."""
    from bga_codec import lzss_encode
    from PIL import Image
    q = rgb.quantize(256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    pal = q.getpalette()[:768] + [0] * (768 - len(q.getpalette()[:768]))
    w, h = rgb.size
    raw = bytearray(c.chunk(1))
    for i in range(256):
        at = T.swizzle(i) * 4
        raw[at:at + 4] = bytes((pal[i * 3], pal[i * 3 + 1], pal[i * 3 + 2], 128))
    import numpy as np
    from explosion_packs import layout
    sheet = np.full((384, 256), min(range(256), key=lambda i: sum(pal[i * 3:i * 3 + 3])), np.uint8)
    sheet[:h, :w] = np.frombuffer(q.tobytes(), np.uint8).reshape(h, w)
    pixels = np.zeros(256 * 384, np.uint8)
    pixels[layout(256, 384)] = sheet.ravel()
    raw[1024:] = pixels.tobytes()
    off, n = struct.unpack_from('<HH', base)
    if n != 1:
        raise ValueError('unexpected cover container layout')
    _, meta_at, meta_packed = c.chunks[0]
    packed = lzss_encode(bytes(raw), 48)
    out = base[:off - 8] + struct.pack('<II', len(raw), len(packed)) + base[meta_at:meta_at + meta_packed] + packed
    return out + bytes(-len(out) % 16)


def covers(contents):
    """[(number, path)] of the still covers in the arcade data."""
    return sorted((int(p.stem[4:]), p) for p in (Path(contents) / 'data' / 'graphic').glob('lane*.ifs')
                  if re.fullmatch(r'lane\d{3}', p.stem))


def read_catalog(megamix):
    """Catalog lines kept from other tools: not ours."""
    path = Path(megamix) / CATALOG
    if not path.is_file():
        return []
    lines = path.read_text(encoding='utf-8').splitlines()[1:]
    return [l for l in lines if l.strip() and (' %sarcade_lane' % COMPILED) not in l]


def build(contents, megamix, progress=print):
    megamix = Path(megamix)
    sources = covers(contents)
    if not sources:
        progress('no lane covers under %s/data/graphic' % contents)
        return []
    bases = {w: template(megamix, w) for w in TEMPLATES}
    keep = read_catalog(megamix)
    taken = {int(l.split()[1]) for l in keep if l.split()[0] in ('2', '3')}
    out = megamix / COMPILED
    out.mkdir(parents=True, exist_ok=True)
    import konami_tex
    from stamps import Stamps
    stamps = Stamps(out, 'covers', (__file__, konami_tex.__file__, T.__file__), b''.join(b[0] for b in bases.values()),
                    same=('9943e486a10195c6',))     # only the names changed
    names = arcade_names.names(contents, 'covers', [n for n, _ in sources], 'Lane cover %03d')
    made, lines = [], []
    for i, (number, src) in enumerate(sources):
        cover = number + 1                       # the launcher setting stores it: the same art keeps the same id
        if cover > MAX_ID or cover in taken:
            progress('%s: skipped (cover id %d is in use)' % (src.name, cover))
            continue
        if (i + 1) % 25 == 0 or i + 1 == len(sources):
            progress('lane covers: %d/%d' % (i + 1, len(sources)))
        files = stamps.get(src)
        if not (files and all((out / f).is_file() for f in files.values())):
            try:
                img = picture(src)
                packs = {w: container(*bases[w], fitted(img, TEMPLATES[w][1])) for w in TEMPLATES}
            except Exception as e:  # noqa: BLE001 - one broken cover must not stop the rest
                progress('%s: skipped (%s)' % (src.name, e))
                continue
            files = {}
            for w, data in packs.items():
                files[w] = 'arcade_%s_%s-%s.bin' % (src.stem, w, sha(data)[:12])     # new art, new cache key
                dest = out / files[w]
                if not dest.is_file() or dest.read_bytes() != data:
                    tmp = dest.with_suffix('.tmp')
                    tmp.write_bytes(data)
                    tmp.replace(dest)
            stamps.put(src, files)
        for w in TEMPLATES:
            lines.append('%d %d 1 0 0 %s%s %s' % (KIND[w], cover, COMPILED, files[w], names[number]))
            made.append(files[w])
    for old in out.glob('arcade_lane*.bin'):
        if old.name not in made:
            old.unlink()
    stamps.save()
    kinds = sorted(keep + lines, key=lambda l: int(l.split()[0]))
    tmp = megamix / (CATALOG + '.tmp')
    tmp.write_text('MMCA1\n' + ''.join(l + '\n' for l in kinds), encoding='utf-8', newline='\n')
    tmp.replace(megamix / CATALOG)
    progress('lane covers: %d covers' % (len(made) // 2))
    return made


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('contents', type=Path, help="the arcade's contents folder")
    p.add_argument('megamix', type=Path, help='your MEGAMIX folder')
    a = p.parse_args(argv)
    build(a.contents, a.megamix)


if __name__ == '__main__':
    main()
