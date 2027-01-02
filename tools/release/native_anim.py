"""The PS2's picture containers (data1) with their animations, taken apart and put together again.

A container has sheets of 256 colours, sprites (rectangles on them) and animations: records, front to back, each a
sprite, another animation or a callback of the game's, with key lists for its place, zoom, opacity and turn. The arcade's
system.idx (SIRIUS and its time) holds the same records.
"""
import os
import struct
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from functools import lru_cache

import explosion_packs as X
import text_native as T
from arcade_frame import encoded_chunk, packed
from fast_lzss import lzss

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
    alone: object = False                               # on a sheet, so with 256 colours, of its own; or what it shares one with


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

    def later(self, ticks):
        return Record(**{**self.__dict__, 'start': self.start + ticks, 'end': self.end + ticks, 'keys': [[(t + ticks, *rest) for t, *rest in keys] for keys in self.keys]})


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
        while struct.unpack_from('<H', data, at)[0] != 0xffff:
            kind, what, blend, _, start, end, loop, px, py, *lists = struct.unpack_from('<6HI2h4I', data, at)
            at += 36
            if what == 0xffff:                          # a picture that was taken out of an arcade's folder: nothing to draw
                continue
            what = sprites[what] if kind == SPRITE else read(starts(what)) if kind == ANIMATION else what
            animation.records.append(Record(kind, what, blend, start, end, (px, py), [key_list(data, a, f) for a, f in zip(lists, KEYS)], loop))
        animation.length = struct.unpack_from('<H', data, at + 10)[0]
        animation.middle = struct.unpack_from('<2h', data, at + 16)
        return animation
    return read


LEAST = 128, 64                                         # a sheet's smallest size: one page
SPARE = 8                                               # room for the sheets that the launcher adds (cont.c)
WORTH = 16384                                           # a sheet moves to a smaller one for this many bytes


def joined(boxes):
    """Boxes (x0, y0, x1, y1) with those that touch made one."""
    out = []
    for box in boxes:
        box = list(box)
        while True:
            near = [o for o in out if box[0] < o[2] and o[0] < box[2] and box[1] < o[3] and o[1] < box[3]]
            if not near:
                break
            for o in near:
                out.remove(o)
                box = [min(box[0], o[0]), min(box[1], o[1]), max(box[2], o[2]), max(box[3], o[3])]
        out.append(box)
    return out


class Native:
    """A container's sprites and animations; sheets stay as they are until a sprite of theirs gets an image. No data: an empty one."""
    def __init__(self, data=None):
        self.file, self.sprites, self.animations = None, [], []
        self.palettes = {}                              # sheet: a function from colours to colours
        self.lent = ()                                  # sheets others' sprites take their colours from, by number
        self.more = b''                                 # what comes after the table of animations, for the runtime
        self.tuck = None                                # what goes into its sheets' free room, if they have it: tucked's pictures and colours
        if data is None:
            return
        self.file = T.Container(data)
        meta = self.file.meta
        count, at = struct.unpack_from('<H', meta, 4)[0], struct.unpack_from('<I', meta, 12)[0]
        self.sprites = [Sprite(None, y // 1024, (x, y % 1024), (w, h)) for x, y, w, h in self.file.rects]
        starts = struct.unpack_from('<%dI' % count, meta, at)
        read = records(meta, lambda n: starts[n], self.sprites)
        self.animations = [read(at) for at in starts]

    @lru_cache(None)
    def sheet(self, n):
        """(colours, indices) of a sheet; opacity 0..255."""
        import numpy as np
        w, h = self.file.sizes[n]
        raw = np.frombuffer(self.file.chunk(n + 1), np.uint8)
        return palette_of(raw), raw[1024:][X.layout(w, h)].reshape(h, w)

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

    def recoloured(self, n):
        """A sheet with its new palette: (bytes, packed). What was packed stays, but for its beginning."""
        _, at, count = self.file.chunks[n + 1]
        change, packed = self.palettes.get(n), self.file.data[at:at + count]
        return with_palette(self.file.chunk(n + 1), change), tinted_sheet(packed, change) if change else packed

    def shrunk(self, n):
        """A sheet that lost most of its sprites, on a smaller one: (size, raw, {id(sprite): place}), or None. Each pixel keeps its
        number, and what lies a pixel around a sprite comes along for the sampler."""
        import numpy as np
        w, h = self.file.sizes[n]
        left = [s for s in self.sprites if not s.image and s.sheet == n]
        if any(s.at[0] + s.size[0] > w or s.at[1] + s.size[1] > h for s in left):
            return None
        around = {id(s): (max(x - 1, 0), max(y - 1, 0), min(x + sw + 1, w), min(y + sh + 1, h)) for s in left for (x, y), (sw, sh) in [(s.at, s.size)]}
        boxes = joined(around.values())
        fits = packed(tuple((x1 - x0, y1 - y0) for x0, y0, x1, y1 in boxes))
        if not fits or w * h - fits[0] * fits[1] < WORTH:
            return None
        index, small = self.sheet(n)[1], np.zeros((fits[1], fits[0]), np.uint8)
        places = {}
        for (x0, y0, x1, y1), (x, y) in zip(boxes, fits[2]):
            small[y:y + y1 - y0, x:x + x1 - x0] = index[y0:y1, x0:x1]
            places.update({id(s): (s.at[0] - x0 + x, s.at[1] - y0 + y) for s in left
                           for a in [around[id(s)]] if x0 <= a[0] and a[2] <= x1 and y0 <= a[1] and a[3] <= y1})
        raw = np.empty(1024 + small.size, np.uint8)
        raw[:1024] = np.frombuffer(with_palette(self.file.chunk(n + 1)[:1024], self.palettes.get(n)), np.uint8)
        raw[1024:][X.layout(*fits[:2])] = small.reshape(-1)
        return fits[:2], raw.tobytes(), places

    def packed(self, **sheets):
        """The container. Sheets with a changed sprite are made anew, the others keep their bytes but for the palette.
        sheets: for sheets_for."""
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
        others = [n for n in sorted(kept) if n not in self.lent] + sheets_for(new, **sheets)
        chunks, sizes, rects = [], [], {}
        while others or len(sizes) <= max(self.lent, default=-1):
            at = len(sizes)
            part = at if at in self.lent else others.pop(0)
            if part in self.lent and part not in kept:      # only its colours are still wanted
                sizes.append(LEAST)
                raw = with_palette(self.file.chunk(part + 1)[:1024], self.palettes.get(part)) + bytes(LEAST[0] * LEAST[1])
                chunks.append((raw, encoded_chunk(raw)))
            elif isinstance(part, int):
                size, raw, places = self.shrunk(part) or (self.file.sizes[part], None, None)
                sizes.append(size)
                chunks.append((raw, encoded_chunk(raw)) if raw else self.recoloured(part))
                rects.update({id(s): (x, at * 1024 + y, *s.size) for s in self.sprites if not s.image and s.sheet == part
                              for x, y in [places[id(s)] if raw else s.at]})
            else:
                size, places, group = part
                rects.update({id(s): (x, at * 1024 + y, *s.image.size) for (x, y), s in zip(places, group)})
                sizes.append(size)
                chunks.append((size, places, [s.image for s in group]))
        with ThreadPoolExecutor(min(8, os.cpu_count() or 1)) as pool:       # most of it is NumPy's and compiled code: each on a CPU of its own
            chunks = list(pool.map(lambda c: c if len(c) == 2 else packed_sheet(*c), chunks))
        meta = self.meta(sizes, [rects[id(s)] for s in self.sprites], order, self.more)
        chunks.insert(0, (meta, encoded_chunk(meta)))
        made = (struct.pack('<HH', 4 + 8 * len(chunks), len(chunks) - 1) +
                b''.join(struct.pack('<II', len(raw), len(p)) for raw, p in chunks) + b''.join(p for _, p in chunks))
        try:
            return tucked(made, *self.tuck) if self.tuck else made
        except ValueError:
            return made

    def meta(self, sizes, rects, order, more=b''):
        number = {id(s): n for n, s in enumerate(self.sprites)}
        rects_at = -(-(16 + 4 * (len(sizes) + SPARE)) // 16) * 16
        at = rects_at + 8 * len(rects)
        starts = []                                     # each its own, also of one that is there twice: the game changes its lines as it loads them
        for a in order:
            starts.append(at)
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
        meta = meta.ljust(table, b'\0') + struct.pack('<%dI' % len(starts), *starts) + more
        return meta.ljust(-(-len(meta) // 16) * 16, b'\0')


def parts(data, until):
    """The packed bytes' parts, literals (value,) and copies (place, length), to the first group of eight that begins `until`
    bytes or further on: (them, the bytes read, the bytes that they make)."""
    out, at, made = [], 0, 0
    while made < until and at < len(data):
        flags, at = data[at], at + 1
        for bit in range(8):
            if at >= len(data):
                break
            if flags >> bit & 1:
                out.append((data[at],))
                at, made = at + 1, made + 1
            else:
                out.append((data[at] | (data[at + 1] & 240) << 4, (data[at + 1] & 15) + 3))
                at, made = at + 2, made + out[-1][1]
    return out, at, made


REACH = 1024 + 4096                                     # nothing from here on copies from the palette


def tinted_sheet(packed, change):
    """A packed sheet with its palette changed: only its beginning is packed anew."""
    first, at, made = parts(packed, REACH)
    raw = lzss(packed[:at], made)
    new = with_palette(raw, change)
    if new == raw:
        return packed
    first = parts(encoded_chunk(new), made)[0]
    for k in range(len(first) - 1, -1, -1):             # the rest begins with a new group: one copy more, as a literal and a shorter one
        if at == len(packed) or not len(first) % 8:
            break
        if len(first[k]) == 2 and first[k][1] > 3:
            ring, n = first[k]
            done = sum(p[1] if len(p) == 2 else 1 for p in first[:k])
            first[k:k + 1] = [(new[done],), (ring + 1 & 4095, n - 1)]
    else:
        raise ValueError('a sheet without a copy in its beginning')
    out = bytearray()
    for i in range(0, len(first), 8):
        group = first[i:i + 8]
        out.append(sum(1 << b for b, p in enumerate(group) if len(p) == 1))
        for p in group:
            out += bytes(p) if len(p) == 1 else bytes((p[0] & 255, p[0] >> 4 & 240 | p[1] - 3))
    return bytes(out) + packed[at:]


def palette_of(raw):
    """A sheet's colours, opacity 0..255."""
    import numpy as np
    colours = np.frombuffer(raw, np.uint8, 1024).reshape(256, 4)[[T.swizzle(i) for i in range(256)]].copy()
    colours[:, 3] = np.minimum(colours[:, 3].astype(int) * 255 // 128, 255)
    return colours


def with_palette(raw, change):
    if not change:
        return raw
    out = bytearray(raw)
    for i, (r, g, b, _) in enumerate(change(palette_of(raw)).tolist()):
        out[4 * T.swizzle(i):4 * T.swizzle(i) + 3] = bytes((r, g, b))
    return bytes(out)


def rebuilt(data, make):
    """A container with other packed sheets: make(its number, packed)."""
    end, sheets = struct.unpack_from('<2H', data)
    table = end - 8 * (sheets + 1)
    if not 4 <= table <= end <= len(data):
        raise ValueError('Invalid native chunk table')
    head, out, at = bytearray(data[:end]), [], end
    for n in range(sheets + 1):
        count = struct.unpack_from('<I', data, table + 8 * n + 4)[0]
        part = data[at:at + count]
        at += count
        if n:
            part = make(n - 1, part)
        struct.pack_into('<I', head, table + 8 * n + 4, len(part))
        out.append(part)
    return bytes(head) + b''.join(out)


def tinted(data, change):
    """A container with all its sheets' colours changed."""
    return rebuilt(data, lambda _, part: tinted_sheet(part, change))


def reanimated(data, change):
    """A container whose animations were changed, change(sprites, animations); its sheets, one missing maybe, stay as they are."""
    end, held = struct.unpack_from('<2H', data)
    first = end - 8 * (held + 1)
    whole, packed = struct.unpack_from('<2I', data, first)
    meta = lzss(data[end:end + packed], whole)
    _, sheets, count, sprites, rects, at = struct.unpack_from('<4H2I', meta)
    places = [struct.unpack_from('<4H', meta, rects + 8 * n) for n in range(sprites)]
    starts = struct.unpack_from('<%dI' % count, meta, at)
    native = Native.__new__(Native)
    native.sprites = [Sprite(None, y // 1024, (x, y % 1024), (w, h)) for x, y, w, h in places]
    read = records(meta, lambda n: starts[n], native.sprites)
    native.animations = [read(at) for at in starts]
    change(native.sprites, native.animations)
    meta = native.meta([struct.unpack_from('<2H', meta, 16 + 4 * n) for n in range(sheets)], places, native.animations)
    chunk = encoded_chunk(meta)
    return data[:first] + struct.pack('<2I', len(meta), len(chunk)) + data[first + 8:end] + chunk + data[end + packed:]


def repainted(data, change, pictures, sheets=None):
    """A container that expects a sheet it does not hold (the gallery's), its own left where they are: pictures {sprite: an
    image of its size, or a function that makes it of the one there} drawn in place, the colours of these sheets (or all) changed."""
    import numpy as np
    end, held = struct.unpack_from('<2H', data)
    sheets = range(held) if sheets is None else sheets
    first = end - 8 * (held + 1)
    meta = lzss(data[end:end + struct.unpack_from('<I', data, first + 4)[0]], struct.unpack_from('<I', data, first)[0])
    rects = struct.unpack_from('<I', meta, 8)[0]
    size = lambda n: struct.unpack_from('<2H', meta, 16 + 4 * n)
    drawn = {}
    for sprite, image in pictures.items():
        x, y, w, h = struct.unpack_from('<4H', meta, rects + 8 * sprite)
        if not callable(image) and image.size != (w, h) or y >> 10 >= held:
            raise ValueError('unknown sprite %d' % sprite)
        drawn.setdefault(y >> 10, []).append(((x, y & 1023, x + w, (y & 1023) + h), image))

    def make(n, part):
        if n not in drawn:
            return tinted_sheet(part, change) if n in sheets else part
        w, h = size(n)
        raw = np.frombuffer(lzss(part, 1024 + w * h), np.uint8)
        colours = change(palette_of(raw)) if n in sheets else palette_of(raw)
        from PIL import Image
        whole = Image.fromarray(colours[raw[1024:][X.layout(w, h)].reshape(h, w)])
        for at, image in drawn[n]:
            whole.paste(image(whole.crop(at)) if callable(image) else image, at[:2])
        return encoded_chunk(sheet((w, h), [(0, 0)], [whole]))
    return rebuilt(data, make)


def extended(data, number, drawn, more, first=None):
    """A container with one of its sheets painted anew: drawn {sprite on it: image, None = cleared, or what makes one of it}, and sprites after its own,
    more [((x, y), image)] in a free part of it; first: the number that the first of them must get."""
    import numpy as np
    from PIL import Image
    end, held = struct.unpack_from('<2H', data)
    table, at, chunks = end - 8 * (held + 1), end, []
    for n in range(held + 1):
        whole, packed = struct.unpack_from('<2I', data, table + 8 * n)
        chunks.append([whole, data[at:at + packed]])
        at += packed
    meta = bytearray(lzss(chunks[0][1], chunks[0][0]))
    count, rects = struct.unpack_from('<HI', meta, 6)
    known = [struct.unpack_from('<4H', meta, rects + 8 * n) for n in range(count)]
    if first not in (None, count):
        raise ValueError('%d sprites, not %d' % (count, first))
    w, h = struct.unpack_from('<2H', meta, 16 + 4 * number)
    raw = np.frombuffer(lzss(chunks[number + 1][1], 1024 + w * h), np.uint8)
    painted = Image.fromarray(palette_of(raw)[raw[1024:][X.layout(w, h)].reshape(h, w)])
    for sprite, image in drawn.items():
        x, y, a, b = known[sprite]
        box = x, y & 1023, x + a, (y & 1023) + b
        if callable(image):
            image = image(painted.crop(box))
        if y >> 10 != number or image and image.size != (a, b):
            raise ValueError('unknown sprite %d' % sprite)
        painted.paste(image or (0, 0, 0, 0), box)
    for (x, y), image in more:
        x1, y1 = x + image.width, y + image.height
        if x1 > w or y1 > h or any(s >> 10 == number and x < r + a and r < x1 and y < (s & 1023) + b and (s & 1023) < y1 for r, s, a, b in known):
            raise ValueError('no room for a sprite on sheet %d' % number)
        painted.paste(image, (x, y))
        known.append((x, y + 1024 * number, *image.size))
    chunks[number + 1][1] = encoded_chunk(sheet((w, h), [(0, 0)], [painted]))
    meta += bytes(-len(meta) % 16)
    struct.pack_into('<HI', meta, 6, len(known), len(meta))
    meta += b''.join(struct.pack('<4H', *r) for r in known)
    meta += bytes(-len(meta) % 16)
    chunks[0] = [len(meta), encoded_chunk(bytes(meta))]
    return data[:table] + b''.join(struct.pack('<2I', whole, len(part)) for whole, part in chunks) + b''.join(part for _, part in chunks)


def sheets_for(sprites, most=SHEET[0] * SHEET[1], back=1, high=1024):
    """[(size, places, sprites)]: sprites in the order given, each on one of the last `back` sheets if it has room; of the last of its kind
    (`alone`) where some are named. high: with a sheet's height fewer are needed, as a wide one is taken where the smallest is too high."""
    out, named = [], any(isinstance(s.alone, str) for s in sprites)
    for s in sprites:
        for group in () if s.alone is True else [g for g in out if g[0].alone == s.alone][-back:] if named else [g for g in out[-back:] if not g[0].alone]:
            fits = packed(tuple(q.image.size for q in group + [s]), high)
            if fits and fits[1] <= SHEET[1] and fits[0] * fits[1] <= most:
                group.append(s)
                break
        else:
            out.append([s])
    return [((f[0], f[1]), f[2], g) for g in out for f in [packed(tuple(q.image.size for q in g), high)]]


def distinct_colours(pixels, **more):
    """np.unique of RGBA rows, which it would sort as records: as one number each, in the same order."""
    import numpy as np
    numbers, *rest = np.unique(np.ascontiguousarray(pixels, np.uint8).view('>u4').reshape(-1).astype(np.uint32), **more)
    return numbers.astype('>u4').view(np.uint8).reshape(-1, 4), *rest


NEAR = 512                                              # pixels compared with the colours at a time


def quantized(pixels, count=256):
    """(colours, index of each pixel) for RGBA pixels: k-means over the distinct ones, by how often they occur."""
    import numpy as np
    from PIL import Image
    pixels = np.where(pixels[:, 3:] > 0, pixels, 0).astype(np.uint8)
    distinct, back, times = distinct_colours(pixels, return_inverse=True, return_counts=True)
    if len(distinct) <= count:
        return np.vstack([distinct, np.zeros((count - len(distinct), 4), np.uint8)]), back
    seen = lambda c: np.concatenate([c[:, :3] * c[:, 3:] / 255, c[:, 3:]], axis=1)         # as they look on the screen
    points, weight = seen(distinct.astype(np.float32)), np.sqrt(times).astype(np.float32)
    first = Image.fromarray(distinct.reshape(1, -1, 4)).quantize(count - 1, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE)
    label = np.asarray(first).reshape(-1).astype(int) + 1
    label[distinct[:, 3] == 0] = 0
    centres = np.zeros((count, 4), np.float32)

    doubled, found, room = 2 * points, np.empty(len(points), np.intp), np.empty((NEAR, count), np.float32)

    def nearest():
        square = (centres ** 2).sum(1)
        for at in range(0, len(points), NEAR):          # what fits in the processor's cache
            part, out = doubled[at:at + NEAR], found[at:at + NEAR]
            far = np.matmul(part, centres.T, out=room[:len(part)])
            np.subtract(square, far, out=far).argmin(1, out=out)
        return found.copy()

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


def packed_sheet(size, places, images):
    raw = sheet(size, places, images)
    return raw, encoded_chunk(raw)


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


def rooms(taken, size):
    """Places for pictures of that size, a pixel around each, where `taken` has nothing."""
    out, (w, h) = [], (size[0] + 2, size[1] + 2)
    y = 0
    while y + h <= taken.shape[0]:
        x = 0
        while x + w <= taken.shape[1]:
            there = taken[y:y + h, x:x + w].any(0).nonzero()[0]
            if len(there):
                x += int(there.max()) + 1
            else:
                taken[y:y + h, x:x + w] = True
                out.append((x + 1, y + 1))
                x += w
        y += 1
    return out


LAST = 6                                                # sheets, the builder's own: it puts them after those that it left as they were


def tucked(data, pictures, colours):
    """A container with pictures {number of a sprite that shows nothing: an image} in the free room of its last sheets, of the smallest ones
    that have it: no sheet gets larger. colours: how many of a sheet's are kept for them, what else is on it has the others."""
    import numpy as np
    from itertools import combinations
    native, (end, held) = Native(data), struct.unpack_from('<2H', data)
    if any(max(native.sprites[n].size) > 1 for n in pictures):
        raise ValueError('a sprite that shows something')
    order = sorted(pictures, key=lambda n: -pictures[n].width * pictures[n].height)
    free, sizes = {}, native.file.sizes

    def places(n):
        w, h = sizes[n]
        taken, out = np.zeros((h, w), bool), {}
        for s in native.sprites:
            if s.sheet == n and max(s.size) > 1:
                (x, y), (a, b) = s.at, s.size
                taken[max(y - 1, 0):y + b + 1, max(x - 1, 0):x + a + 1] = True
        for size in dict.fromkeys(pictures[k].size for k in order):
            out[size] = rooms(taken, size)
        return out
    last = range(max(0, len(sizes) - LAST), len(sizes))
    free = {n: places(n) for n in last}
    enough = lambda some: all(sum(len(free[n][size]) for n in some) >= sum(pictures[k].size == size for k in order) for size in {p.size for p in pictures.values()})
    chosen = min((some for k in (1, 2, 3) for some in combinations(last, k) if enough(some)), key=lambda some: sum(sizes[n][0] * sizes[n][1] for n in some), default=None)
    if not chosen:
        raise ValueError('no free room')
    at = {}
    for n in sorted(chosen, key=lambda n: sizes[n][0] * sizes[n][1]):
        for k in order:
            if k not in at and free[n][pictures[k].size]:
                at[k] = n, free[n][pictures[k].size].pop(0)
    whole = np.concatenate([np.asarray(pictures[k].convert('RGBA')).reshape(-1, 4) for k in order])
    own, index = quantized(whole, colours)
    index = dict(zip(order, np.split(index, np.cumsum([pictures[k].width * pictures[k].height for k in order])[:-1])))

    def make(n, part):
        mine = [k for k in order if at[k][0] == n]
        if not mine:
            return part
        w, h = sizes[n]
        old, pixels = native.sheet(n)
        kept, new = quantized(old[pixels.reshape(-1)], 256 - colours)
        new = new.reshape(h, w)
        for k in mine:
            x, y = at[k][1]
            new[y:y + pictures[k].height, x:x + pictures[k].width] = 256 - colours + index[k].reshape(pictures[k].height, -1)
        palette = np.vstack([kept, own]).astype(int)
        palette[:, 3] = (palette[:, 3] * 128 + 127) // 255
        raw = np.empty(1024 + w * h, np.uint8)
        raw[:1024].reshape(256, 4)[[T.swizzle(i) for i in range(256)]] = palette
        raw[1024:][X.layout(w, h)] = new.reshape(-1)
        return encoded_chunk(raw.tobytes())
    out = rebuilt(data, make)
    first = end - 8 * (held + 1)
    whole, packed_ = struct.unpack_from('<2I', out, first)
    meta = bytearray(lzss(out[end:end + packed_], whole))
    rects = struct.unpack_from('<I', meta, 8)[0]
    for k, (n, (x, y)) in at.items():
        struct.pack_into('<4H', meta, rects + 8 * k, x, n * 1024 + y, *pictures[k].size)
    chunk = encoded_chunk(bytes(meta))
    return out[:first] + struct.pack('<2I', whole, len(chunk)) + out[first + 8:end] + chunk + out[end + packed_:]
