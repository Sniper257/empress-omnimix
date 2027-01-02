#!/usr/bin/env python3
"""Arcade lane covers (data/graphic/laneNNN.ifs, still ones) -> MEGAMIX custom lane covers, picked under CUSTOMIZE.

  py lane_covers.py CONTENTS MEGAMIX [OLDER ...]

EMPRESS draws its SUDDEN+ / LIFT cover from one container per cover and lane width (its table at 0x281e00: narrow
0x6e.., wide 0x93..): one 256x384 8-bit sheet holding a 233x321 (wide) or 144x321 (narrow) opaque sprite. Each arcade
cover (434x726) is scaled to fill the wide sprite, centred across and kept to its bottom (the edge in view while the
cover is partly down); the narrow one shows it whole at 3/4 width (as EMPRESS narrows its own art for narrow lanes).

A cover that EMPRESS has too (cover_pairs.py) is not made: custom/covers.txt says which of EMPRESS's it is. One that the
SIRIUS, Resort Anthem or Lincle arcade has (OLDER: their folders) is that arcade's own picture, as it is, on narrow lanes;
what only they have is a cover of its own. custom/catalog.txt gets `2 id 1 0 0 path name` (wide) and `3 ...` (narrow)
lines; the launcher registers them with the prepared build.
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
import cover_pairs  # noqa: E402
import text_native as T  # noqa: E402

COMPILED = 'custom/compiled/'
CATALOG = 'custom/catalog.txt'
MAX_ID = 511
# EMPRESS's grey cover (customize cover 0) in both widths: the containers each pack copies
TEMPLATES = {'wide': ('a/7a/36', 233), 'narrow': ('a/7d/2f', 144)}
HEIGHT = 321
KIND = {'wide': 2, 'narrow': 3}
PAIRS = 'custom/covers.txt'             # `number EMPRESS's`: the newest arcade's that are not made
OWN = 36                                # EMPRESS's, from sprite FIRST of CUSTOMIZE's container on
CUSTOMIZE, FIRST = 453, 8
GAMMA = 2.2                             # scaled as light, not as numbers
# the older arcades' that EMPRESS has not (sirius_items.py, resort_customize.py, lincle_customize.py), each by the first that has it; ids from FIRST_OLDER on
OLDER, FIRST_OLDER = (('SIRIUS', (9, 10, 12, 22, 23, 27)), ('RESORT ANTHEM', (36, 37, 38, 39, 40)), ('LINCLE', tuple(range(41, 49)))), 480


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


def scaled(img, size):
    import numpy as np
    from PIL import Image
    light = (np.asarray(img.convert('RGB'), np.float32) / 255) ** GAMMA
    parts = [np.asarray(Image.fromarray(light[:, :, k]).resize(size, Image.LANCZOS)) for k in range(3)]
    return Image.fromarray((np.clip(np.stack(parts, 2), 0, 1) ** (1 / GAMMA) * 255 + .5).astype(np.uint8))


def fitted(img, w, h=HEIGHT):
    """img for a w x h cover, on black (EMPRESS's covers are opaque): scaled to fill it, centred across and kept to its
    bottom; for the narrow width the whole picture, narrowed. One that has the size stays as it is."""
    from PIL import Image
    out = Image.new('RGBA', img.size, (0, 0, 0, 255))
    out.alpha_composite(img.convert('RGBA'))
    if out.size == (w, h):
        return out.convert('RGB')
    if w < TEMPLATES['wide'][1]:
        return scaled(out, (w, h))
    scale = max(w / img.width, h / img.height)
    big = scaled(out, (max(w, round(img.width * scale)), max(h, round(img.height * scale))))
    x = (big.width - w) // 2
    return big.crop((x, big.height - h, x + w, big.height))


def container(base, c, rgb):
    """base (an EMPRESS cover container) with its sprite's palette and pixels from rgb."""
    import native_anim
    from bga_codec import lzss_encode
    raw = native_anim.sheet(c.sizes[0], [(0, 0)], [rgb.convert('RGBA')])
    off, n = struct.unpack_from('<HH', base)
    if n != 1:
        raise ValueError('unexpected cover container layout')
    _, meta_at, meta_packed = c.chunks[0]
    packed = lzss_encode(raw, 48)
    out = base[:off - 8] + struct.pack('<II', len(raw), len(packed)) + base[meta_at:meta_at + meta_packed] + packed
    return out + bytes(-len(out) % 16)


def empress_covers(megamix):
    """Her pictures for narrow lanes as CUSTOMIZE shows them, in its order."""
    import native_anim
    import sirius_menus
    native = native_anim.Native(sirius_menus.own_containers(megamix, (CUSTOMIZE,))[CUSTOMIZE])
    return [native.image(FIRST + n).convert('RGB') for n in range(OWN)]


def older_covers(folders):
    """[(label, picture)] of OLDER's whose arcade is among the folders; None for the others: each keeps its place."""
    import resort_screens
    import sirius_menus as M
    from arcade_import import lincle_graphics, resort_graphics
    found = {}
    for folder in folders:
        if source := M.sirius_graphics(folder):
            arcade = M.Arcade(source / M.PLAY)
            found['SIRIUS'] = lambda n, a=arcade: a.image('LANE%02d' % n)
        for label, graphics in ('RESORT ANTHEM', resort_graphics), ('LINCLE', lincle_graphics):
            if source := graphics(folder):
                arts = resort_screens.Arts.of(source)
                found[label] = lambda n, a=arts: a('lane%03d' % n).image('lane%03d' % n)
    return [('%s %d' % (label, n + 1), found[label](n)) if label in found else None for label, numbers in OLDER for n in numbers]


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


def write(path, data):
    if not path.is_file() or path.read_bytes() != data:
        tmp = path.with_suffix('.tmp')
        tmp.write_bytes(data)
        tmp.replace(path)


def matched(sources, old, out, progress):
    """{number: which of the old pictures it is}"""
    from stamps import Stamps
    stamps = Stamps(out, 'pairs', (cover_pairs.__file__,), b''.join(image.convert('RGB').tobytes() for image in old))
    finder, found = None, {}
    for i, (number, src) in enumerate(sources):
        if (best := stamps.get(src)) is None:
            finder = finder or cover_pairs.Finder(old)
            try:
                best = finder.best(picture(src).convert('RGB'))
            except Exception as e:  # noqa: BLE001 - said where it is made
                progress('%s: not compared (%s)' % (src.name, e))
                continue
            stamps.put(src, best)
        found[number] = best
        if (i + 1) % 25 == 0:
            progress('lane covers: %d/%d compared' % (i + 1, len(sources)))
    stamps.save()
    return cover_pairs.chosen(found)


def build(contents, megamix, progress=print, older=()):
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
    empress, others = empress_covers(megamix), older_covers(older)
    there = [n for n, other in enumerate(others) if other]
    pairs = matched(sources, empress + [others[n][1] for n in there], out, progress)
    partner = {number: there[k - OWN] for number, k in pairs.items() if k >= OWN}
    import konami_tex
    import native_anim
    from stamps import Stamps
    stamps = Stamps(out, 'covers', (__file__, konami_tex.__file__, native_anim.__file__, T.__file__), b''.join(b[0] for b in bases.values()))
    names = arcade_names.names(contents, 'covers', [n for n, _ in sources], 'Lane cover %03d')
    made, lines = [], []

    def cover(stem, pictures):
        """pictures: what each width is made of"""
        files = {}
        for w, image in pictures.items():
            data = container(*bases[w], fitted(image, TEMPLATES[w][1]))
            files[w] = 'arcade_%s_%s-%s.bin' % (stem, w, sha(data)[:12])     # new art, new cache key
            write(out / files[w], data)
        return files

    def listed(number, name, files):
        for w in TEMPLATES:
            lines.append('%d %d 1 0 0 %s%s %s' % (KIND[w], number, COMPILED, files[w], name))
            made.append(files[w])
    for i, (number, src) in enumerate(sources):
        if (i + 1) % 25 == 0 or i + 1 == len(sources):
            progress('lane covers: %d/%d' % (i + 1, len(sources)))
        if pairs.get(number, OWN) < OWN:
            continue
        if number + 1 > MAX_ID or number + 1 in taken:      # the launcher setting stores it: the same art keeps the same id
            progress('%s: skipped (cover id %d is in use)' % (src.name, number + 1))
            continue
        k = partner.get(number)
        kept = stamps.get(src)
        files = kept and kept['files']
        if not files or kept['partner'] != k or not all((out / f).is_file() for f in files.values()):
            try:
                img = picture(src)
                files = cover(src.stem, {'wide': img, 'narrow': img if k is None else others[k][1]})
            except Exception as e:  # noqa: BLE001 - one broken cover must not stop the rest
                progress('%s: skipped (%s)' % (src.name, e))
                continue
            stamps.put(src, {'partner': k, 'files': files})
        listed(number + 1, names[number], files)
    for k in set(there) - set(partner.values()):
        if FIRST_OLDER + k not in taken:
            label, image = others[k]
            listed(FIRST_OLDER + k, label, cover('lane_%s' % label.lower().replace(' ', '_'), {w: image for w in TEMPLATES}))
    for old in out.glob('arcade_lane*.bin'):
        if old.name not in made:
            old.unlink()
    stamps.save()
    (megamix / PAIRS).write_text(''.join('%d %d\n' % (number + 1, k) for number, k in sorted(pairs.items()) if k < OWN), encoding='utf-8', newline='\n')
    kinds = sorted(keep + sorted(lines, key=lambda l: [int(v) for v in l.split()[:2]]), key=lambda l: int(l.split()[0]))
    tmp = megamix / (CATALOG + '.tmp')
    tmp.write_text('MMCA1\n' + ''.join(l + '\n' for l in kinds), encoding='utf-8', newline='\n')
    tmp.replace(megamix / CATALOG)
    progress('lane covers: %d, %d are EMPRESS\'s and %d an older arcade\'s' % (len(made) // 2, len(pairs) - len(partner), len(partner)))
    return made


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('contents', type=Path, help="the arcade's contents folder")
    p.add_argument('megamix', type=Path, help='your MEGAMIX folder')
    p.add_argument('older', type=Path, nargs='*', help="the SIRIUS, Resort Anthem and Lincle arcades' folders")
    a = p.parse_args(argv)
    build(a.contents, a.megamix, older=a.older)


if __name__ == '__main__':
    main()
