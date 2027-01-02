#!/usr/bin/env python3
"""Arcade lane beams (data/graphic/beamNN.ifs, _short, _veryshort) -> MEGAMIX custom lane beams, picked in CUSTOMIZE.

  py lane_beams.py CONTENTS MEGAMIX

Each length of a kind becomes one data1 container with a sheet of its own; its animations are turntable, white key and
blue key, drawn in place of EMPRESS's beams (songdb.S beam_hook). The art has the wide lanes' size; the runtime narrows
it for narrow lanes.

The arcade (bm2dx.dll 0x180905c60) sets a beam's clip to one frame at a time: 1 when its key is pressed, 3 for as long as
it is held, and from there, or from 1 where nothing is held (the turntable, auto play), on to the end, where it is gone.
The clips' own scripts, which turn round in their `loop` part, never run. EMPRESS counts the same way from tick 3, so
frame n is tick n + LATER, and beam_hook holds tick 3 + LATER.

Pictures are kept once, at the largest size they are shown in; what a clip does to them, growing, narrowing and fading,
is in the records' keys. So only lightning, whose picture changes, has more than three.
custom/catalog.txt gets `kind id 60 0 0 path name` lines, a kind for each length.
"""
import argparse
import colorsys
import hashlib
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import afp_native as A  # noqa: E402
import arcade_names  # noqa: E402
import explosion_packs as X  # noqa: E402
import native_anim as N  # noqa: E402
from older_frames import whole_moves  # noqa: E402

LENGTHS = {'': 4, '_short': 6, '_veryshort': 7}         # custom_art.h LANE_BEAM_KINDS
TICKS, LATER = 60, 2
HELD = 3                        # the clip's frame
PARTS = (('turn', 48, 25), ('white', 26, 14), ('black', 22, 11))
#        the arcade's name, width, x of its middle (EMPRESS's own wide beams')
JUDGE = 256                     # the judge line's y in the animation
STAGE, LANE = 725, 321          # the arcade's lane height and EMPRESS's for it
CLOSE = 0                       # A.lines: keys on every frame's own values, rounded
LIT, GLOW = 3, 12               # a pixel's light that counts as part of a picture; of lightning's many, where less would take a fifth more memory
DARK = 64                       # from this opacity on a picture's black counts too
EDGE = 1                        # a clear pixel round an arcade picture, which its lane has on either side too
TALLEST = 304                   # no beam is higher in EMPRESS's lane


def beams(contents, length=''):
    """[(number, path)] of the arcade's lane beams of a length."""
    return sorted((int(p.stem[4:6]), p) for p in (Path(contents) / 'data' / 'graphic').glob('beam*%s.ifs' % length)
                  if re.fullmatch(r'beam\d\d' + length, p.stem))


def scripted(tags):
    """The tags with a script, those of clips inside too."""
    for tag in tags:
        if hasattr(tag, 'bytecode'):
            yield tag
        yield from scripted(getattr(tag, 'tags', ()))


class Beam:
    """A beam's three clips, frame by frame, and its pictures. Lane coordinates are the arcade's; `foot` is the middle of the lane
    on the judge line."""
    def __init__(self, path):
        layers = X.open_layers(path)
        for clip in layers.r.swfs.values():
            whole_moves(clip.tags)
            for tag in scripted(clip.tags):
                tag.bytecode.actions = []
        clips = A.Clips(layers)
        self.textures = layers.r.textures
        self.parts = []
        for part, width, _ in PARTS:
            frames = clips.traced('beam_' + part)
            if any(len(frame) > 1 for frame in frames) or not any(frames):
                raise ValueError('beam_%s: a clip of another kind' % part)
            lane = self.lanes(layers, part)
            self.parts.append(([(n, frame[0]) for n, frame in enumerate(frames) if frame], lane, width / (lane + 2 * EDGE)))

    @staticmethod
    def lanes(layers, part):
        return round(layers.r.compute_path_location('beam_' + part).width)


def picture(d):
    """What tells pictures apart: lightning is one picture in a hue for each part."""
    return d.name, d.shift


def coloured(image, shift):
    """An RGBA image with its hue, saturation and lightness shifted."""
    import numpy as np
    from PIL import Image
    if not shift:
        return image
    pixels = np.asarray(image).copy()
    colours, back = np.unique(pixels[:, :, :3].reshape(-1, 3), axis=0, return_inverse=True)
    out = []
    for colour in colours / 255:
        h, l, s = colorsys.rgb_to_hls(*colour)
        out.append(colorsys.hls_to_rgb((h + shift[0]) % 1, *(min(1, max(0, v + by)) for v, by in ((l, shift[2]), (s, shift[1])))))
    pixels[:, :, :3] = np.rint(np.array(out) * 255)[back.reshape(-1)].reshape(pixels[:, :, :3].shape)
    return Image.fromarray(pixels)


def runs(frames):
    """Frames in a row that show one picture."""
    out = []
    for n, d in frames:
        if out and picture(out[-1][-1][1]) == picture(d) and out[-1][-1][0] == n - 1:
            out[-1].append((n, d))
        else:
            out.append([(n, d)])
    return out


RASTER = (0, 8, 2, 10), (12, 4, 14, 6), (3, 11, 1, 9), (15, 7, 13, 5)


def spread(images):
    """Images in the 256 colours of one sheet, the shades between two of them as a raster of both: in bands they would show."""
    import numpy as np
    from PIL import Image
    pixels = np.concatenate([np.asarray(i).reshape(-1, 4) for i in images])
    turn = np.concatenate([np.tile(RASTER, (i.height // 4 + 1, i.width // 4 + 1))[:i.height, :i.width].reshape(-1) for i in images])
    colours = N.quantized(pixels)[0]
    seen = lambda c: np.concatenate([c[:, :3] * (c[:, 3:] / 255), c[:, 3:]], axis=1).astype(np.float32)      # as they look on black
    wanted, there, out = seen(pixels.astype(np.float32)), seen(colours.astype(np.float32)), np.zeros(len(pixels), int)
    for at in range(0, len(pixels), 4096):
        v, rows = wanted[at:at + 4096], np.arange(len(wanted[at:at + 4096]))
        far = ((v[:, None] - there) ** 2).sum(2)
        first = far.argmin(1)
        far[rows, first] = np.inf
        second = far.argmin(1)
        step = there[second] - there[first]
        share = ((v - there[first]) * step).sum(1) / np.maximum((step ** 2).sum(1), 1e-6)      # how far it lies towards the second
        out[at:at + 4096] = np.where(share > (turn[at:at + 4096] + .5) / 16, second, first)
    out[pixels[:, 3] == 0] = 0
    done, at = colours[out], 0
    made = []
    for i in images:
        made.append(Image.fromarray(done[at:at + i.width * i.height].reshape(i.height, i.width, 4)))
        at += i.width * i.height
    return made


class Kept:
    """A beam's pictures at the largest size they have from a held key on (the one or two frames before pass too fast to see it), and
    after `laid` where they are on the sheet."""
    def __init__(self, beam):
        from PIL import Image, ImageOps
        largest = {}
        for frames, _, across in beam.parts:
            for n, d in frames:
                was = largest.get(picture(d), (False, 0, 0))
                largest[picture(d)] = max(was, (n >= HELD, d.zoom[0] * across, d.zoom[1] * LANE / STAGE))
        self.images, self.scale, self.used, self.at = {}, {}, {}, {}
        for name, (_, *zoom) in largest.items():
            whole = ImageOps.expand(beam.textures[name[0]].convert('RGBA'), EDGE, (0, 0, 0, 0))
            size = [max(1, round(v * z)) for v, z in zip(whole.size, zoom)]
            self.images[name] = coloured(whole.resize(size, Image.LANCZOS), name[1])
            self.scale[name] = size[0] / whole.width, size[1] / whole.height

    def shown(self, name, box):
        """The part of a picture's box that shows anything, noted as used; or None."""
        import numpy as np
        size = self.images[name].size
        x0, y0, x1, y1 = (min(max(0, v), size[k % 2]) for k, v in enumerate(box))
        pixels = np.asarray(self.images[name].crop((x0, y0, x1, y1))).astype(int)
        seen = (pixels[:, :, :3].max(2, initial=0) * pixels[:, :, 3] > 255 * (GLOW if len(self.images) > len(PARTS) else LIT)) | (pixels[:, :, 3] > DARK)
        rows, columns = seen.nonzero()
        if not len(rows):
            return None
        box = x0 + int(columns.min()), y0 + int(rows.min()), x0 + int(columns.max()) + 1, y0 + int(rows.max()) + 1
        was = self.used.get(name, box)
        self.used[name] = (*map(min, was[:2], box[:2]), *map(max, was[2:], box[2:]))
        return box

    def laid(self):
        """A container with what is used of each picture, once."""
        native = N.Native()
        native.sprites = [N.Sprite(image) for image in spread([self.images[name].crop(box) for name, box in self.used.items()])]
        native = N.Native(native.packed(high=N.SHEET[1]))
        self.at = {name: (s.sheet, s.at[0] - box[0], s.at[1] - box[1]) for (name, box), s in zip(self.used.items(), native.sprites)}
        native.sprites = []
        return native

    def sprite(self, name, box):
        sheet, x, y = self.at[name]
        return N.Sprite(None, sheet, (x + box[0], y + box[1]), (box[2] - box[0], box[3] - box[1]))


def records(frames, lane, across, left, kept):
    """[(picture, box in it, record)] of a part: one for each run of a picture, its foot on the judge line."""
    out = []
    down, foot = LANE / STAGE, (lane / 2, STAGE - EDGE)
    for run in runs(frames):
        name = picture(run[0][1])
        scale, image = kept.scale[name], kept.images[name]
        half = [v / s / 2 for v, s in zip(image.size, scale)]

        def inside(point, d):                           # a point of the lane, in the kept picture
            return [((p - a) / z + h) * s for p, a, z, h, s in zip(point, d.at, d.zoom, half, scale)]
        widest = max((d for _, d in run), key=lambda d: d.zoom[0] * d.zoom[1])
        pivot, box = [A.whole(v) for v in inside(foot, widest)], (0, 0, *image.size)
        if widest.mask:
            box = [A.whole(v) for corner in (widest.mask[:2], widest.mask[2:]) for v in inside(corner, widest)]
        box = kept.shown(name, box)
        if not box:
            continue
        place, zoom, share = {}, {}, {}
        for n, d in run:
            on = [a + (p / s - h) * z for a, p, s, h, z in zip(d.at, pivot, scale, half, d.zoom)]       # where the pivot is
            place[n + LATER] = left + (on[0] - foot[0]) * across, JUDGE + (on[1] - foot[1]) * down
            zoom[n + LATER] = 100 * d.zoom[0] * across / scale[0], 100 * d.zoom[1] * down / scale[1]
            share[n + LATER] = 100 * d.opacity,
        under = (lambda v: 100) if run[0][1].blend in A.ADDED else (lambda v: 100 - v)
        keys = [[(*k, 0) for k in A.lines(place, CLOSE)], [(*k, 0) for k in A.lines(zoom, CLOSE)],
                [(t, v | under(v) << 8) for t, v in A.lines(share, CLOSE)], []]
        out.append((name, box, N.Record(N.SPRITE, None, A.MIXED, run[0][0] + LATER, run[-1][0] + 1 + LATER,
                                        (pivot[0] - box[0], pivot[1] - box[1]), keys)))
    return out


def container(beam):
    kept, sprites = Kept(beam), {}
    parts = [records(*part, left, kept) for part, (_, _, left) in zip(beam.parts, PARTS)]
    native = kept.laid()
    for part, (_, width, _) in zip(parts, PARTS):
        for name, box, record in part:
            if (name, box) not in sprites:
                sprites[name, box] = kept.sprite(name, box)
                native.sprites.append(sprites[name, box])
            record.what = sprites[name, box]
        native.animations.append(N.Animation([record for _, _, record in part], TICKS, (width // 2, JUDGE // 2)))
    return native.packed()


def read_catalog(megamix):
    """Catalog lines kept from other tools: not ours."""
    path = Path(megamix) / X.CATALOG
    if not path.is_file():
        return []
    lines = path.read_text(encoding='utf-8').splitlines()[1:]
    return [l for l in lines if l.strip() and (' %sarcade_beam' % X.COMPILED) not in l]


def held(data):
    """What a held key shows of each part of a container: RGBA pictures as wide as its lane and TALLEST high, on the judge line."""
    from PIL import Image
    native, out = N.Native(data), []
    for (_, width, _), animation in zip(PARTS, native.animations):
        lane = Image.new('RGBA', (width, TALLEST), (0, 0, 0, 0))
        for r in animation.records:
            if r.start <= HELD + LATER < r.end:
                lane.paste(native.image(r.what), (width // 2 - r.pivot[0], TALLEST - r.pivot[1]))
        out.append(lane)
    return out


def build(contents, megamix, progress=print):
    megamix = Path(megamix)
    sources = beams(contents)
    if not sources:
        progress('no lane beams under %s/data/graphic' % contents)
        return []
    keep = read_catalog(megamix)
    taken = {tuple(map(int, l.split()[:2])) for l in keep}
    out = megamix / X.COMPILED
    out.mkdir(parents=True, exist_ok=True)
    from stamps import Stamps
    stamps = Stamps(out, 'beams', (__file__, X.__file__, N.__file__, A.__file__))
    names = arcade_names.names(contents, 'beams', [n for n, _ in sources], 'Lane beam %02d')
    made, lines = [], []
    for length, kind in LENGTHS.items():
        for number, src in beams(contents, length):
            beam = number + 1                   # the setting stores it: the same art keeps the same id
            if (kind, beam) in taken or number not in names:
                progress('%s: skipped (beam id %d is in use)' % (src.name, beam))
                continue
            file = stamps.get(src)
            if not file or not (out / file).is_file():
                try:
                    data = container(Beam(src))
                except Exception as e:  # noqa: BLE001 - one broken beam must not stop the rest
                    progress('%s: skipped (%s)' % (src.name, e))
                    continue
                file = 'arcade_%s-%s.bin' % (src.stem, hashlib.sha256(data).hexdigest()[:12])      # new art, new cache key
                tmp = (out / file).with_suffix('.tmp')
                tmp.write_bytes(data)
                tmp.replace(out / file)
                stamps.put(src, file)
            lines.append('%d %d %d 0 0 %s%s %s' % (kind, beam, TICKS, X.COMPILED, file, names[number]))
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
