#!/usr/bin/env python3
"""Arcade lane beams (data/graphic/beamNN.ifs) -> MEGAMIX custom lane beams, picked in the launcher.

  py lane_beams.py CONTENTS MEGAMIX

They become the animations turntable, white key, blue key of one data1 container with a sheet and palette of its own,
drawn in place of EMPRESS's beams (songdb.S beam_hook) and added to the lanes, so black adds nothing. The art has the
wide lanes' size; the runtime narrows it for narrow lanes.

The arcade (bm2dx.dll 0x1808f0920) shows frame 1 of a beam's clip when its key is pressed, frame 3 for as long as it
is held, then runs to the clip's end. EMPRESS does the same with ticks 3 and 4, so frame n is tick n + 1 here. Most
clips are one still picture: half height in frame 1, whole from frame 2, gone after frame 10. The others (lightning)
are drawn frame by frame, every second one kept, as in the explosion packs.

Records are EMPRESS's own beams' (data1 0x92, animations 0x15-0x19; formats in explosion_packs.py), with position keys
at the lane's left edge and 256 px above the judge line, and size keys (u16 tick, u16 width %, u16 height %, u16 0).
custom/catalog.txt gets `4 id 60 0 0 path name` lines.
"""
import argparse
import hashlib
import re
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import arcade_names  # noqa: E402
import explosion_packs as X  # noqa: E402
import konami_tex as K  # noqa: E402

KIND, TICKS = 4, 60
PARTS = (('turn', 48, 25, 24), ('white', 26, 13, 12), ('black', 22, 12, 12))
#        the arcade's name, width, x of its position key and of its anchor (EMPRESS's own wide beams')
HEIGHT = 255                    # with the pixel between sprites, a still beam's sheet has 256 rows
JUDGE = 256                     # the judge line's y in the animation
STAGE = 725                     # the arcade's lane height ..
LANE = 321 / STAGE              # .. and EMPRESS's for it
STILL_END = 12
STILL_SIZES = ((3, 100, 50), (4, 100, 100))
FRAMES = ((1, 0, 4), (3, 4, 6), (5, 6, 8), (7, 8, 10), (9, 10, 12), (11, 12, 14), (13, 14, 16))    # clip frame, ticks


def beams(contents):
    """[(number, path)] of the arcade's lane beams at their normal length."""
    return sorted((int(p.stem[4:]), p) for p in (Path(contents) / 'data' / 'graphic').glob('beam*.ifs')
                  if re.fullmatch(r'beam\d\d', p.stem))


def pictures(path):
    """The three pictures of a still beam, as lit on black, or None for an animated one."""
    from PIL import Image
    found = {i['name']: i for i in K.images(Path(path).read_bytes())}
    if any('playm_bar_' + part[0] not in found for part in PARTS):
        return None
    out = []
    for part in PARTS:
        source = found['playm_bar_' + part[0]]
        art = Image.frombytes('RGBA', tuple(source['size']), K.to_rgba(source))
        lit = Image.new('RGBA', art.size, (0, 0, 0, 255))
        lit.alpha_composite(art)
        out.append(lit.convert('RGB'))
    return out


def fitted(images):
    """Still pictures at the game's size, standing on their bottom edge; all lowered alike if one is too tall."""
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


def drawn(path):
    """[[(art, its x in the lane, first tick, end tick)]] of an animated beam's three clips, cut to what is lit."""
    import numpy as np
    from PIL import Image
    from bemani.format.afp.types import Color
    layers = X.open_layers(path)
    out = []
    for part, width, _, _ in PARTS:
        frames = layers.r.render_path('beam_' + part, background_color=Color(0.0, 0.0, 0.0, 1.0),
                                      only_frames=[f + 1 for f, _, _ in FRAMES])
        clip = []
        for image, (_, first, end) in zip(frames, FRAMES):
            art = np.asarray(image.convert('RGB').resize((width, round(STAGE * LANE)), Image.LANCZOS))
            rows, columns = (art.max(2) > X.LIT).nonzero()
            if len(rows):
                x0 = int(columns.min())
                clip.append((art[max(int(rows.min()), len(art) - HEIGHT):, x0:int(columns.max()) + 1], x0, first, end))
        out.append(clip)
    return out


def clips(path):
    """(the three clips as drawn() gives them, size keys)."""
    images = pictures(path)
    if images:
        return [[(art, 0, 0, STILL_END)] for art in fitted(images)], STILL_SIZES
    return drawn(path), ()


def container(three, sizes):
    from bga_codec import lzss_encode
    frames = [f for clip in three for f in clip]
    width, height, places, raw = X.sheet([(0, 0, f[0]) for f in frames])
    rects_at = 208
    records_at = rects_at + 8 * len(frames)
    table_at = records_at + 36 * (len(frames) + len(three))
    keys_at = table_at + 4 * len(three)
    keys = bytearray()

    def add(form, rows):
        at = keys_at + len(keys)
        for row in rows:
            keys.extend(struct.pack(form, *row))
        keys.extend(struct.pack('<H6x', 0xffff))
        return at
    size_keys, level_keys = add('<3H2x', sizes) if sizes else 0, add('<H2B', ((0, 100, 100),))
    meta = bytearray(keys_at)
    struct.pack_into('<4H2I2H', meta, 0, 0, 1, len(three), len(frames), rects_at, table_at, width, height)
    for s, ((x, y), f) in enumerate(zip(places, frames)):
        struct.pack_into('<4H', meta, rects_at + 8 * s, x, y, f[0].shape[1], f[0].shape[0])
    s, at = 0, records_at
    for k, (clip, (_, lane, left, anchor)) in enumerate(zip(three, PARTS)):
        struct.pack_into('<I', meta, table_at + 4 * k, at)
        position = add('<3H2x', ((0, left, JUDGE), (TICKS, left, JUDGE)))
        for art, x0, first, end in clip:
            struct.pack_into('<6HI2h4I', meta, at, 0, s, 2, 100, first, end, 0, anchor - x0, art.shape[0], position, size_keys, level_keys, 0)
            s, at = s + 1, at + 36
        struct.pack_into('<6HI2H4I', meta, at, 0xffff, 0xffff, 0, 0xffff, 0, TICKS, 0, lane // 2, JUDGE // 2, 0, 0, 0, 0)
        at += 36
    meta += keys
    meta += bytes(-len(meta) % 16)              # the sheet after it must start on a quadword: the game DMAs it
    packed = [lzss_encode(bytes(chunk), 48) for chunk in (meta, raw)]
    return struct.pack('<2H4I', 20, 1, len(meta), len(packed[0]), len(raw), len(packed[1])) + b''.join(packed)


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
    names = arcade_names.names(contents, 'beams', [n for n, _ in sources], 'Lane beam %02d')
    made, lines = [], []
    for number, src in sources:
        beam = number + 1                       # the setting stores it: the same art keeps the same id
        if beam in taken:
            progress('%s: skipped (beam id %d is in use)' % (src.name, beam))
            continue
        file = stamps.get(src)
        if not file or not (out / file).is_file():
            try:
                data = container(*clips(src))
            except Exception as e:  # noqa: BLE001 - one broken beam must not stop the rest
                progress('%s: skipped (%s)' % (src.name, e))
                continue
            file = 'arcade_%s-%s.bin' % (src.stem, hashlib.sha256(data).hexdigest()[:12])      # new art, new cache key
            tmp = (out / file).with_suffix('.tmp')
            tmp.write_bytes(data)
            tmp.replace(out / file)
            stamps.put(src, file)
        lines.append('%d %d %d 0 0 %s%s %s' % (KIND, beam, TICKS, X.COMPILED, file, names[number]))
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
