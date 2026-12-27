"""The PS2's picture containers (data1) with their animations, taken apart and put together again.

A container has sheets of 256 colours, sprites (rectangles on them) and animations: records, front to back, each a
sprite, another animation or a callback of the game's, with key lists for its place, zoom, opacity and turn. The arcade's
system.idx (SIRIUS and its time) holds the same records.
"""
import struct
from dataclasses import dataclass, field
from functools import lru_cache

import explosion_packs as X
import text_native as T
from arcade_frame import encoded_chunk, packed

SPRITE, ANIMATION, CALLBACK = 0, 2, 3
SHEET = 640, 512
KEYS = '<4h', '<4h', '<2H', '<2h'                       # place, zoom, opacity, turn


@dataclass(eq=False)
class Sprite:
    """image: RGBA, opacity 0..255; or where it is on a sheet that stays as it is."""
    image: object = None
    sheet: object = None
    at: tuple = ()
    size: tuple = ()
    alone: bool = False                                 # on a sheet, so with 256 colours, of its own


@dataclass(eq=False)
class Animation:
    records: list = field(default_factory=list)
    length: int = 60
    middle: tuple = (320, 240)                          # it is cut at twice this


@dataclass
class Record:
    kind: int
    what: object                                        # Sprite, Animation or the callback's number
    blend: int
    start: int
    end: int
    pivot: tuple
    keys: list                                          # four lists of tuples, each with its frame first
    loop: int = 0

    def moved(self, dx, dy, **changes):
        keys = [[(t, x + dx, y + dy, *rest) for t, x, y, *rest in self.keys[0]], *self.keys[1:]]
        return Record(**{**self.__dict__, 'keys': keys, **changes})


def key_list(data, at, form):
    keys = []
    while at and struct.unpack_from('<h', data, at)[0] != -1:
        keys.append(struct.unpack_from(form, data, at))
        at += struct.calcsize(form)
    return keys


def records(data, starts, sprites):
    """An Animation for every start in the data; nested ones are the same objects."""
    made = {}

    def read(at):
        if at in made:
            return made[at]
        animation = made[at] = Animation()
        while struct.unpack_from('<H', data, at + 2)[0] != 0xffff:
            kind, what, blend, _, start, end, loop, px, py, *lists = struct.unpack_from('<6HI2h4I', data, at)
            what = sprites[what] if kind == SPRITE else read(starts(what)) if kind == ANIMATION else what
            animation.records.append(Record(kind, what, blend, start, end, (px, py), [key_list(data, a, f) for a, f in zip(lists, KEYS)], loop))
            at += 36
        animation.length = struct.unpack_from('<H', data, at + 10)[0]
        animation.middle = struct.unpack_from('<2h', data, at + 16)
        return animation
    return read


LEAST = 128, 64                                         # a sheet's smallest size: one page


class Native:
    """A container's sprites and animations; sheets stay as they are until a sprite of theirs gets an image."""
    def __init__(self, data):
        self.file = T.Container(data)
        meta = self.file.meta
        count, at = struct.unpack_from('<H', meta, 4)[0], struct.unpack_from('<I', meta, 12)[0]
        self.sprites = [Sprite(None, y // 1024, (x, y % 1024), (w, h)) for x, y, w, h in self.file.rects]
        starts = struct.unpack_from('<%dI' % count, meta, at)
        read = records(meta, lambda n: starts[n], self.sprites)
        self.animations = [read(at) for at in starts]
        self.palettes = {}                              # sheet: a function from colours to colours
        self.lent = ()                                  # sheets others' sprites take their colours from, by number

    @lru_cache(None)
    def sheet(self, n):
        """(colours, indices) of a sheet; opacity 0..255."""
        import numpy as np
        w, h = self.file.sizes[n]
        raw = np.frombuffer(self.file.chunk(n + 1), np.uint8)
        colours = raw[:1024].reshape(256, 4)[[T.swizzle(i) for i in range(256)]].copy()
        colours[:, 3] = np.minimum(colours[:, 3].astype(int) * 255 // 128, 255)
        return colours, raw[1024:][X.layout(w, h)].reshape(h, w)

    def image(self, sprite):
        from PIL import Image
        sprite = self.sprites[sprite] if isinstance(sprite, int) else sprite
        if sprite.image:
            return sprite.image
        colours, index = self.sheet(sprite.sheet)
        (x, y), (w, h) = sprite.at, sprite.size
        return Image.fromarray(self.palettes.get(sprite.sheet, lambda c: c)(colours)[index[y:y + h, x:x + w]])

    def used(self):
        """The sprites its animations show."""
        seen, found, left = set(), set(), list(self.animations)
        while left:
            animation = left.pop()
            if id(animation) in seen:
                continue
            seen.add(id(animation))
            for r in animation.records:
                if r.kind == SPRITE:
                    found.add(id(r.what))
                elif r.kind == ANIMATION:
                    left.append(r.what)
        return found

    def packed(self):
        """The container. Sheets with a changed sprite are made anew, the others keep their bytes but for the palette."""
        new = [s for s in self.sprites if s.image]
        listed = {id(s) for s in self.sprites}
        order, left = [], list(self.animations)         # nested animations follow the numbered ones
        while left:
            animation = left.pop(0)
            if any(animation is a for a in order):
                continue
            order.append(animation)
            for r in animation.records:
                if r.kind == ANIMATION:
                    left.append(r.what)
                elif r.kind == SPRITE and id(r.what) not in listed:
                    listed.add(id(r.what))
                    self.sprites.append(r.what)
                    new.append(r.what)
        order = self.animations + [a for a in order if not any(a is b for b in self.animations)]
        touched = {s.sheet for s in new if s.sheet is not None}
        for s in self.sprites:                          # what shares a sheet with a changed one moves with it
            if not s.image and s.sheet in touched:
                s.image = self.image(s)
                new.append(s)
        kept = {s.sheet for s in self.sprites if not s.image}
        others = [n for n in sorted(kept) if n not in self.lent] + sheets_for(new)
        chunks, sizes, rects = [], [], {}
        while others or len(sizes) <= max(self.lent, default=-1):
            at = len(sizes)
            part = at if at in self.lent else others.pop(0)
            if part in self.lent and part not in kept:      # only its colours are still wanted
                sizes.append(LEAST)
                chunks.append(with_palette(self.file.chunk(part + 1)[:1024], self.palettes.get(part), self.sheet(part)[0]) + bytes(LEAST[0] * LEAST[1]))
            elif isinstance(part, int):
                sizes.append(self.file.sizes[part])
                chunks.append(with_palette(self.file.chunk(part + 1), self.palettes.get(part), self.sheet(part)[0]))
                rects.update({id(s): (s.at[0], at * 1024 + s.at[1], *s.size) for s in self.sprites if not s.image and s.sheet == part})
            else:
                size, places, group = part
                rects.update({id(s): (x, at * 1024 + y, *s.image.size) for (x, y), s in zip(places, group)})
                sizes.append(size)
                chunks.append(sheet(size, places, [s.image for s in group]))
        meta = self.meta(sizes, [rects[id(s)] for s in self.sprites], order)
        encoded = [encoded_chunk(c) for c in [meta] + chunks]
        return (struct.pack('<HH', 4 + 8 * len(encoded), len(chunks)) +
                b''.join(struct.pack('<II', len(c), len(p)) for c, p in zip([meta] + chunks, encoded)) + b''.join(encoded))

    def meta(self, sizes, rects, order):
        number = {id(s): n for n, s in enumerate(self.sprites)}
        rects_at = -(-(16 + 4 * len(sizes)) // 16) * 16
        at = rects_at + 8 * len(rects)
        starts = {}
        for a in order:
            starts[id(a)] = at
            at += 36 * (len(a.records) + 1)
        lines, keys, seen = b'', bytearray(), {}
        which = {id(a): n for n, a in enumerate(order)}
        for a in order:
            for r in a.records:
                lists = []
                for values, form in zip(r.keys, KEYS):
                    raw = b''.join(struct.pack(form, *v) for v in values) + struct.pack('<2h', -1, 0) if values else b''
                    if raw and raw not in seen:
                        seen[raw] = at + len(keys)
                        keys += raw
                    lists.append(seen.get(raw, 0))
                what = number[id(r.what)] if r.kind == SPRITE else which[id(r.what)] if r.kind == ANIMATION else r.what
                lines += struct.pack('<6HI2h4I', r.kind, what, r.blend, 100, r.start, r.end, r.loop, *r.pivot, *lists)
            lines += struct.pack('<6HI2h4I', 0xffff, 0xffff, 0, 0xffff, 0, a.length, 0, *a.middle, 0, 0, 0, 0)
        table = -(-(at + len(keys)) // 4) * 4
        meta = struct.pack('<4H2I', 0, len(sizes), len(order), len(rects), rects_at, table)
        meta = (meta + b''.join(struct.pack('<2H', *s) for s in sizes)).ljust(rects_at, b'\0')
        meta += b''.join(struct.pack('<4H', *r) for r in rects) + lines + bytes(keys)
        meta = meta.ljust(table, b'\0') + b''.join(struct.pack('<I', starts[id(a)]) for a in order)
        return meta.ljust(-(-len(meta) // 16) * 16, b'\0')


def with_palette(raw, change, colours):
    if not change:
        return raw
    out = bytearray(raw)
    for i, (r, g, b, _) in enumerate(change(colours).tolist()):
        out[4 * T.swizzle(i):4 * T.swizzle(i) + 3] = bytes((r, g, b))
    return bytes(out)


def sheets_for(sprites):
    """[(size, places, sprites)]: sprites on as few sheets as they need, in the order given."""
    out, group = [], []
    for s in sprites:
        fits = packed(tuple(q.image.size for q in group + [s]))
        if group and (s.alone or group[-1].alone or not fits or fits[1] > SHEET[1]):
            out.append(group)
            group = []
        group.append(s)
    if group:
        out.append(group)
    return [((f[0], f[1]), f[2], g) for g in out for f in [packed(tuple(q.image.size for q in g))]]


def quantized(pixels, count=256):
    """(colours, index of each pixel) for RGBA pixels: k-means over the distinct ones, by how often they occur."""
    import numpy as np
    from PIL import Image
    pixels = np.where(pixels[:, 3:] > 0, pixels, 0).astype(np.uint8)
    distinct, back, times = np.unique(pixels, axis=0, return_inverse=True, return_counts=True)
    back = back.reshape(-1)
    if len(distinct) <= count:
        return np.vstack([distinct, np.zeros((count - len(distinct), 4), np.uint8)]), back
    seen = lambda c: np.concatenate([c[:, :3] * c[:, 3:] / 255, c[:, 3:]], axis=1)         # as they look on the screen
    points, weight = seen(distinct.astype(np.float32)), np.sqrt(times).astype(np.float32)
    first = Image.fromarray(distinct.reshape(1, -1, 4)).quantize(count - 1, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE)
    label = np.asarray(first).reshape(-1).astype(int) + 1
    label[distinct[:, 3] == 0] = 0
    centres = np.zeros((count, 4), np.float32)

    def nearest():
        square = (centres ** 2).sum(1)
        return np.concatenate([(square - 2 * part @ centres.T).argmin(1) for part in np.array_split(points, len(points) // 8192 + 1)])

    for turn in range(7):
        if turn:
            label = nearest()
            label[distinct[:, 3] == 0] = 0
        total = np.bincount(label, weight, count)
        for k in range(4):
            centres[:, k] = np.bincount(label, weight * points[:, k], count) / np.maximum(total, 1e-6)
        centres[0] = 0
        empty = np.flatnonzero(total[1:] == 0) + 1
        if len(empty):                                  # to the worst served colours
            far = ((points - centres[label]) ** 2).sum(1) * weight
            centres[empty] = points[np.argsort(-far)[:len(empty)]]
    label = nearest()
    label[distinct[:, 3] == 0] = 0
    alpha = np.maximum(centres[:, 3:], 1)
    colours = np.concatenate([centres[:, :3] * 255 / alpha, centres[:, 3:]], axis=1)
    return np.clip(np.rint(colours), 0, 255).astype(np.uint8), label[back]


def sheet(size, places, images):
    import numpy as np
    w, h = size
    whole = np.zeros((h, w, 4), np.uint8)
    for (x, y), image in zip(places, images):
        whole[y:y + image.height, x:x + image.width] = np.asarray(image)
    colours, index = quantized(whole.reshape(-1, 4))
    colours = colours.astype(int)
    colours[:, 3] = (colours[:, 3] * 128 + 127) // 255
    raw = np.empty(1024 + w * h, np.uint8)
    raw[:1024].reshape(256, 4)[[T.swizzle(i) for i in range(256)]] = colours
    raw[1024:][X.layout(w, h)] = index
    return raw.tobytes()
