#!/usr/bin/env python3
"""Arcade lane beams (data/graphic/beamNN.ifs, the still ones) -> MEGAMIX custom lane beams, picked in the launcher.

  py lane_beams.py CONTENTS MEGAMIX

Each .ifs holds three pictures, one per kind of lane: turntable, white key, blue key. They become the animations 0-2 of
one data1 container with a sheet and palette of its own, drawn in place of EMPRESS's beams (songdb.S beam_hook) and
added to the lanes, so black adds nothing. The art has the wide lanes' size; the runtime narrows it for narrow lanes.

An animation is one record as EMPRESS's own beams have it (data1 0x92, animations 0x15-0x19): position keys at the
lane's left edge and 256 px above the judge line, size keys and level keys (the formats are in explosion_packs.py; a
size key is u16 tick, u16 width %, u16 height %, u16 0). The game shows tick 4 while a key is held and runs on when it
is let go. EMPRESS's reach their full height at tick 6, so held ones are shorter; the arcade's stand at full height
while held, so these do at tick 4.

custom/catalog.txt gets `4 id 60 0 0 path name` lines. The animated beam (lightning) is left out.
"""
import argparse
import hashlib
import re
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import explosion_packs as X  # noqa: E402
import konami_tex as K  # noqa: E402

KIND, TICKS = 4, 60
PARTS = (('playm_bar_turn', 48, 25, 24), ('playm_bar_white', 26, 13, 12), ('playm_bar_black', 22, 12, 12))
#        picture, width, x of its position key and of its anchor (EMPRESS's own wide beams')
HEIGHT = 255                    # with the pixel between sprites, a sheet of 256 rows
JUDGE = 256                     # the judge line's y in the animation
LANE = 321 / 725                # EMPRESS's lane height for the arcade's
SIZES = ((0, 100, 0), (4, 100, 100), (6, 100, 100), (20, 0, 100))
LEVELS = ((6, 100, 100), (20, 0, 100))
NAMES = {0: 'Teal', 1: 'Orange', 2: 'Pink', 3: 'White', 5: 'Stars', 6: 'Spotlight', 7: 'Needle', 8: 'Crimson',
         9: 'Flame', 10: 'Edges', 11: 'Glow', 12: 'Yellow', 13: 'Pink stars', 14: 'Amber'}


def beams(contents):
    """[(number, path)] of the arcade's lane beams at their normal length."""
    return sorted((int(p.stem[4:]), p) for p in (Path(contents) / 'data' / 'graphic').glob('beam*.ifs')
                  if re.fullmatch(r'beam\d\d', p.stem))


def name(number):
    return NAMES.get(number, 'Lane beam %02d' % number)


def pictures(path):
    """The three pictures (turntable, white, blue) as lit on black, or None for an animated beam."""
    from PIL import Image
    found = {i['name']: i for i in K.images(Path(path).read_bytes())}
    if any(part[0] not in found for part in PARTS):
        return None
    out = []
    for part in PARTS:
        art = Image.frombytes('RGBA', tuple(found[part[0]]['size']), K.to_rgba(found[part[0]]))
        lit = Image.new('RGBA', art.size, (0, 0, 0, 255))
        lit.alpha_composite(art)
        out.append(lit.convert('RGB'))
    return out


def fitted(images):
    """The pictures at the game's size, standing on their bottom edge; all lowered alike if one is too tall."""
    import numpy as np
    from PIL import Image
    full = max(i.height for i in images)
    rows = max(i.height - int(np.argmax(np.asarray(i).max((1, 2)) > X.LIT)) for i in images)
    height = min(HEIGHT, max(1, round(rows * LANE)))
    out = []
    for image, (_, width, _, _) in zip(images, PARTS):
        art = np.zeros((HEIGHT, width, 3), np.uint8)
        crop = image.crop((0, full - rows, image.width, full))
        art[HEIGHT - height:] = np.asarray(crop.resize((width, height), Image.LANCZOS))
        out.append(art)
    return out


def container(arts):
    from bga_codec import lzss_encode
    width, height, places, raw = X.sheet([(0, 0, a) for a in arts])
    count = len(arts)
    rects_at = 208
    records_at = rects_at + 8 * count
    table_at = records_at + 72 * count
    keys_at = table_at + 4 * count
    keys = bytearray()

    def add(form, rows):
        at = keys_at + len(keys)
        for row in rows:
            keys.extend(struct.pack(form, *row))
        keys.extend(struct.pack('<H6x', 0xffff))
        return at
    sizes, levels = add('<3H2x', SIZES), add('<H2B', LEVELS)
    meta = bytearray(keys_at)
    struct.pack_into('<4H2I2H', meta, 0, 0, 1, count, count, rects_at, table_at, width, height)
    for k, ((x, y), art, (_, w, left, anchor)) in enumerate(zip(places, arts, PARTS)):
        struct.pack_into('<4H', meta, rects_at + 8 * k, x, y, w, art.shape[0])
        at = records_at + 72 * k
        position = add('<3H2x', ((0, left, JUDGE), (TICKS, left, JUDGE)))
        struct.pack_into('<6HI2H4I', meta, at, 0, k, 2, 100, 0, TICKS, 0, anchor, art.shape[0], position, sizes, levels, 0)
        struct.pack_into('<6HI2H4I', meta, at + 36, 0xffff, 0xffff, 0, 0xffff, 0, TICKS, 0, w // 2, JUDGE // 2, 0, 0, 0, 0)
        struct.pack_into('<I', meta, table_at + 4 * k, at)
    meta += keys
    meta += bytes(-len(meta) % 16)              # the sheet after it must start on a quadword: the game DMAs it
    packed = [lzss_encode(bytes(chunk), 48) for chunk in (meta, raw)]
    return (struct.pack('<2H4I', 20, 1, len(meta), len(packed[0]), len(raw), len(packed[1]))) + b''.join(packed)


def read_catalog(megamix):
    """Catalog lines kept from other tools: not ours."""
    path = Path(megamix) / X.CATALOG
    if not path.is_file():
        return []
    lines = path.read_text(encoding='utf-8').splitlines()[1:]
    return [l for l in lines if l.strip() and (' %sarcade_beam' % X.COMPILED) not in l]


def build(contents, megamix, progress=print):
    megamix = Path(megamix)
    sources = beams(contents)
    if not sources:
        progress('no lane beams under %s/data/graphic' % contents)
        return []
    keep = read_catalog(megamix)
    taken = {int(l.split()[1]) for l in keep if l.split()[0] == str(KIND)}
    out = megamix / X.COMPILED
    out.mkdir(parents=True, exist_ok=True)
    from stamps import Stamps
    stamps = Stamps(out, 'beams', (__file__, X.__file__, K.__file__))
    made, lines = [], []
    for number, src in sources:
        beam = number + 1                       # the setting stores it: the same art keeps the same id
        if beam in taken:
            progress('%s: skipped (beam id %d is in use)' % (src.name, beam))
            continue
        file = stamps.get(src)
        if not file or not (out / file).is_file():
            try:
                images = pictures(src)
                if not images:
                    progress('%s: skipped (animated)' % src.name)
                    continue
                data = container(fitted(images))
            except Exception as e:  # noqa: BLE001 - one broken beam must not stop the rest
                progress('%s: skipped (%s)' % (src.name, e))
                continue
            file = 'arcade_%s-%s.bin' % (src.stem, hashlib.sha256(data).hexdigest()[:12])      # new art, new cache key
            tmp = (out / file).with_suffix('.tmp')
            tmp.write_bytes(data)
            tmp.replace(out / file)
            stamps.put(src, file)
        lines.append('%d %d %d 0 0 %s%s %s' % (KIND, beam, TICKS, X.COMPILED, file, name(number)))
        made.append(file)
    for old in out.glob('arcade_beam*.bin'):
        if old.name not in made:
            old.unlink()
    stamps.save()
    kinds = sorted(keep + lines, key=lambda l: int(l.split()[0]))
    tmp = megamix / (X.CATALOG + '.tmp')
    tmp.write_text('MMCA1\n' + ''.join(l + '\n' for l in kinds), encoding='utf-8', newline='\n')
    tmp.replace(megamix / X.CATALOG)
    progress('lane beams: %d' % len(made))
    return made


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('contents', type=Path, help="the arcade's contents folder")
    p.add_argument('megamix', type=Path, help='your MEGAMIX folder')
    a = p.parse_args(argv)
    build(a.contents, a.megamix)


if __name__ == '__main__':
    main()
