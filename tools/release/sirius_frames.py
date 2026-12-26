#!/usr/bin/env python3
"""The play frames of the SIRIUS arcade (graph_data/sys/gmframe0..6) -> MEGAMIX/skins/frames.

  py sirius_frames.py SIRIUS_FOLDER MEGAMIX

They are made for 640x480 with the lanes, keys and displays where EMPRESS's narrow frame (data1 67) has them, so they
take its place as they are, for either player or both; the game goes on drawing its own numbers. The art is one picture
per frame here, as it stands once its opening animation is over. frame_black.if has empty lanes for the black lane mod.

A folder holds 0.gcz, one packed sheet, and system.idx, its sprites and animations, laid out as in the PS2's containers.
"""
import argparse
import hashlib
import re
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import arcade_frame as F  # noqa: E402
import text_native as T  # noqa: E402
from arcade_import import sirius_graphics  # noqa: E402

FRAMES = {'sirius': 0, 'sirius_black': 6, 'iidx_red': 1, 'happy_sky': 2, 'distorted': 3, 'gold': 4, 'dj_troopers': 5}
OUT = 'skins/frames'
BLACK = 0, 0, 0
LANE, SIDE = (25, 0, 144, 321), 446         # 1P's lane; 2P's is the same mirrored, 446 to the right
KEYS = 10, 323, 171, 53                     # 1P's turntable and keys as the game places sprites 12..15, 2P's 449 right
KEYS_2P = 459
SHUTTERS = 'GG_SHILED1', 'GG_SHILED2', 'PAR_SHILED1', 'PAR_SHILED2', 'VJ_SHILED_L', 'VJ_SHILED_R'   # over the displays
PARTS = (0, 322, 240, 158), (400, 322, 240, 158), (240, 410, 160, 70)
SIDES = (0, 0, 25, 322), (169, 0, 2, 322), (469, 0, 2, 322), (615, 0, 25, 322)
# the arcade's callbacks -> EMPRESS's (0x201560), front to back
CALLBACKS = ((403, 0), (402, 1), (212, 2), (211, 3), (210, 4), (209, 5), (208, 6), (205, 7), (206, 8), (207, 9), (110, 10),
             (109, 11), (112, 12), (111, 13), (108, 14), (105, 15), (106, 16), (107, 17), (2, 18), (3, 19), (4, 20), (1, 21))
KEY_CALLBACKS = (24, 10), (25, KEYS_2P)     # they draw sprites 12 / 13 and 15 / 14, by the side of the turntable
LANE_CALLBACKS = (30, LANE[0]), (31, LANE[0] + SIDE)
FIRST_FREE = 16
# displays too bright for the game's glowing digits, darkened (1P's; 2P's are mirrored)
BRIGHT = {'sirius': ((174, 353, 209, 372), (50, 412, 153, 428), (80, 428, 153, 446), (159, 440, 234, 460)),
          'sirius_black': ((174, 353, 209, 372), (159, 440, 234, 460))}


def sheet(data):
    """The picture of a .gcz: LZSS over a header and 32-bit B G R A."""
    import numpy as np
    from PIL import Image
    raw = T.lzss(data[4:], struct.unpack_from('<I', data)[0])
    if raw[:2] != b'GC':
        raise ValueError('not a GCZ picture')
    w, h = struct.unpack_from('>2H', raw, 12)
    px = np.frombuffer(raw, np.uint8, w * h * 4, 24).reshape(h, w, 4)
    return Image.fromarray(px[:, :, [2, 1, 0, 3]].copy())


class Index:
    """A system.idx: rects, names, records and the first record of every animation."""
    def __init__(self, data):
        self.data = data[4:]
        self.records = struct.unpack_from('<I', self.data, 16)[0]
        at = max(m.end() for m in re.finditer(rb'\xff\xff\xff\xff.{32}', self.data, re.S))
        names = [(m[1].decode(), struct.unpack('<H', m[2])[0]) for m in re.finditer(rb'([A-Z0-9_]+)\0(..)', self.data[at:], re.S)]
        first = [n for n, _ in names].index('DOUBLE')
        self.names, self.animations = [n for n, _ in names[:first]], dict(names[first:])
        self.rects = [struct.unpack_from('<4H', self.data, 0x1b8 + 8 * n) for n in range(len(self.names))]

    def animation(self, number):
        at = self.records + 36 * number
        while True:
            record = struct.unpack_from('<6HI2h4I', self.data, at)
            if record[1] == 0xffff:
                return
            yield record
            at += 36

    def key(self, at, frame, size):
        """The values of a key list at a frame; each key is its frame and size - 1 values, 0xffff ends it."""
        value = None
        while True:
            key = struct.unpack_from('<%dh' % size, self.data, at)
            if key[0] == -1:
                return value[1:]
            if value is None or key[0] <= frame:
                value = key
            at += 2 * size


def settled(index, picture, name):
    """(picture, {callback: (x, y, pivot x, pivot y)}) of an animation at its last frame, without its lanes."""
    from PIL import Image
    calls = {}

    def draw(number, dx, dy, out):
        records = list(index.animation(number))
        frame = max(r[5] for r in records) - 1
        for kind, what, _, _, start, end, _, px, py, place, zoom, alpha, _ in reversed(records):
            if not start <= frame < end:
                continue
            x, y = index.key(place, frame, 4)[:2]
            x, y = x + dx, y + dy
            if kind == 3:
                calls[what] = x, y, px, py
            elif kind == 2:
                out = draw(what, x - px, y - py, out)
            elif index.names[what] not in SHUTTERS:
                zx, zy = index.key(zoom, frame, 4)[:2] if zoom else (100, 100)
                seen = index.key(alpha, frame, 2)[0] & 255 if alpha else 100
                left, top, w, h = index.rects[what]
                piece = picture.crop((left, top, left + w, top + h))
                if (zx, zy) != (100, 100):
                    piece = piece.resize((max(1, w * zx // 100), max(1, h * zy // 100)))
                if seen < 100:
                    piece.putalpha(piece.getchannel('A').point(lambda v: v * seen // 100))
                layer = Image.new('RGBA', F.SIZE)
                layer.paste(piece, (x - px * zx // 100, y - py * zy // 100))
                out = Image.alpha_composite(out, layer)
        return out

    return draw(index.animations[name], 0, 0, Image.new('RGBA', F.SIZE)), calls


def solid(img):
    """Hard edges: glows stay where only black is behind them, not over the movie."""
    import numpy as np
    from PIL import Image
    a = np.asarray(img).astype(float)
    alpha = a[:, :, 3]
    least = np.full(alpha.shape, 1)
    least[:416, 162:478] = 128
    out = np.dstack([a[:, :, :3] * alpha[:, :, None] / 255, np.where(alpha >= least, 255, 0)])
    return Image.fromarray(out.astype(np.uint8))


def readable(img, name, calls):
    """Dark displays for digits the game draws as light: the hi-speed boxes and BRIGHT."""
    from PIL import Image, ImageDraw
    draw = ImageDraw.Draw(img)
    for x0, y0, x1, y1 in BRIGHT.get(name, ()):
        for box in ((x0, y0, x1, y1), (F.SIZE[0] - x1, y0, F.SIZE[0] - x0, y1)):
            img.paste(Image.blend(img.crop(box).convert('RGB'), Image.new('RGB', (x1 - x0, y1 - y0), F.DARK), .78), box)
    for number in (111, 211):
        x, y = calls[number][:2]
        if name in BRIGHT:
            draw.rectangle((x - 3, y - 1, x + 20, y + 9), fill=F.DARK + (255,))
            continue
        for i in range(x - 6, x + 26):
            for j in range(y - 5, y + 14):
                if min(img.getpixel((i, j))[:3]) > 236:
                    img.putpixel((i, j), F.DARK + (255,))
    return img


def keys(img):
    """Sprites 12..15: 1P's turntable and keys, with the turntable at the other side, then 2P's likewise."""
    x, y, w, h = KEYS
    one, two = (img.crop((left, y, left + w, y + h)) for left in (x, KEYS_2P))
    row = lambda left, right: img.crop((left, y, right, y + 45))
    one_turned, two_turned = one.copy(), two.copy()
    one_turned.paste(row(469, 624), (469 - SIDE - x, 0))
    two_turned.paste(row(16, 171), (16 + SIDE - KEYS_2P, 0))
    return one, one_turned, two, two_turned


def container(name, img, calls, black=False):
    from PIL import Image
    x, y, w, h = LANE
    lane = Image.new('RGBA', (w, h), BLACK + (255,)) if black else img.crop((x, y, x + w, y + h))
    blank = Image.new('RGBA', (1, 1))
    first = [blank] * 3 + [lane] + [blank] * 8 + list(keys(img))
    cut = lambda boxes: [img.crop((x, y, x + w, y + h)) for x, y, w, h in boxes]
    records = [(3, ours, *calls[theirs][:2], 0 if ours in (6, 14, 21) else 2, *calls[theirs][2:]) for theirs, ours in CALLBACKS]
    records += [(3, n, x, KEYS[1]) for n, x in KEY_CALLBACKS] + [(3, n, x, 0) for n, x in LANE_CALLBACKS]
    records += [(0, FIRST_FREE + n, *box[:2]) for n, box in enumerate(SIDES + PARTS)]
    return F.container([first + cut(SIDES), cut(PARTS)], records)


def build(folder, megamix, progress=print):
    source = sirius_graphics(folder)
    if not source:
        progress('no SIRIUS play frames (graph_data/sys/gmframe0) in %s' % folder)
        return False
    tools = hashlib.sha256(Path(__file__).read_bytes() + Path(F.__file__).read_bytes()).digest()
    for name, number in FRAMES.items():
        files = [source / ('gmframe%d' % number) / f for f in ('0.gcz', 'system.idx')]
        out = Path(megamix) / OUT / name
        try:
            data = [f.read_bytes() for f in files]
            stamp = hashlib.sha256(tools + b''.join(data)).hexdigest()
            if (out / F.STAMP).is_file() and (out / F.STAMP).read_text() == stamp and all(
                    (out / f).is_file() for f in ('frame.if', 'frame_black.if')):
                progress('%s: unchanged' % name)
                continue
            img, calls = settled(Index(data[1]), sheet(data[0]), 'SINGLE')
            if name == 'dj_troopers':                       # so that the game's own label covers the printed one
                calls.update({n: (calls[n][0] - 3, *calls[n][1:]) for n in (111, 211)})
            img = readable(solid(img), name, calls)
            made = {'frame.if': container(name, img, calls), 'frame_black.if': container(name, img, calls, True),
                    F.STAMP: stamp.encode()}
        except Exception as e:  # noqa: BLE001 - one frame we cannot read must not stop the others
            progress('%s: skipped (%s)' % (name, e))
            continue
        out.mkdir(parents=True, exist_ok=True)
        for file, content in made.items():
            tmp = out / (file + '.tmp')
            tmp.write_bytes(content)
            tmp.replace(out / file)
        progress('%s: made' % name)
    return True


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('sirius', type=Path)
    p.add_argument('megamix', type=Path)
    a = p.parse_args(argv)
    return 0 if build(a.sirius, a.megamix) else 1


if __name__ == '__main__':
    sys.exit(main())
