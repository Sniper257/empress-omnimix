"""An arcade's Flash animations (AFP, Resort Anthem and later) as the PS2's own (native_anim.Animation): every picture that a clip
shows becomes a record with key lists for its place, zoom, opacity and turn, frame for frame as the arcade moves it. Both run at
60 frames a second on 640 x 480. What the PS2 cannot do is worked into the pictures: colour shifts, masks and slants.
"""
import math
from dataclasses import dataclass, field, replace

from native_anim import ANIMATION, SHEET, SPRITE, Animation, Record, Sprite

PLAIN, SUBTRACT, MIXED = 0, 1, 2                        # native blends: opaque; subtracted; with an opacity of its own and of what is under it
ADDED, SUBTRACTED = (8,), (9, 70)                       # Flash's
CLOSE = .5, .5, 1., .5                                  # how far a key list may be off: pixels, % of zoom, % of opacity, degrees
SHADES = 8                                              # steps of a colour shift
SLANT = .02                                             # radians
LARGE, MANY = 40000, 128                               # pixels and colours of a picture that needs the 256 colours of a sheet for itself
AREA = 16, 16                                            # the picture that stands for an area of one colour
SCREEN = 640, 480
STRIP, EVEN = 80, 6                                     # a shade that is the same in every column, but for so much: as wide as this


@dataclass(frozen=True)
class Drawn:
    """One picture of one frame. at: its middle, zoom: of its two sides, turn in degrees; tint and light: 0..1 a colour, multiplied and added."""
    key: tuple
    name: str
    at: tuple
    zoom: tuple
    turn: float
    opacity: float
    tint: tuple
    light: tuple
    blend: int
    mask: tuple = None
    corners: tuple = field(default=None, compare=False, repr=False)     # 0,0  w,0  0,h  w,h, slanted or not
    shift: tuple = field(default=None, compare=False, repr=False)       # of hue, saturation and lightness; lane_beams.py's only


def placed(corners, size):
    """(middle, zoom, turn, slant) of a w x h picture whose corners 0,0  w,0  0,h  w,h are there."""
    (ax, ay), (bx, by), (cx, cy), (dx, dy) = corners
    w, h = size
    ux, uy, vx, vy = (bx + dx - ax - cx) / 2, (by + dy - ay - cy) / 2, (cx + dx - ax - bx) / 2, (cy + dy - ay - by) / 2
    wide, high = math.hypot(ux, uy), math.hypot(vx, vy)
    turn = math.atan2(uy, ux) if wide > .01 else math.atan2(-vx, vy)
    side = -vx * math.sin(turn) + vy * math.cos(turn)       # the other side, upright: negative where it is mirrored
    slant = abs(vx * math.cos(turn) + vy * math.sin(turn)) / high if high > .01 else 0
    return ((ax + bx + cx + dx) / 4, (ay + by + cy + dy) / 4), (wide / w, side / h), math.degrees(turn), slant


def turning(clip):
    """A clip that goes round says so in its last frame, which is never seen: its number, or None."""
    last = len(clip.frames) - 1
    if last > 0 and 'loop' in clip.labels:
        frame = clip.frames[last]
        for tag in clip.tags[frame.start_tag_offset:frame.start_tag_offset + frame.num_tags]:
            if hasattr(tag, 'bytecode') and any("'loop'" in str(action) for action in tag.bytecode.actions):
                return last
    return None


class Clips:
    """The clips of a TXP2 file (older_frames.Txp2) taken down as they are drawn, without drawing them."""
    def __init__(self, file):
        self.r, self.frames, self.seen, self.slanted = file.r, {}, None, set()
        self.lengths = {s.exported_name: turning(s) or len(s.frames) for s in self.r.swfs.values()}

    def _object(self, thing, transform, projection, mask, tint, light, blend, path, shift=None):
        from bemani.format.afp.render import PlacedClip, PlacedImage, PlacedShape
        from bemani.format.afp.types import Color, Point
        if not thing.visible:
            return
        transform = thing.transform.multiply(transform).translate(Point.identity().subtract(thing.rotation_origin))
        projection = 2 if projection == 2 else thing.projection
        light = (thing.add_color or Color(0., 0., 0., 0.)).multiply(tint).add(light)
        tint = (thing.mult_color or Color(1., 1., 1., 1.)).multiply(tint)
        own = thing.blend or 0
        if thing.hsl_shift:
            shift = thing.hsl_shift.add(shift) if shift else thing.hsl_shift
        blend = blend if blend not in (0, 1, 2) and own in (0, 1, 2) else own
        if thing.mask:
            b = thing.mask.bounds
            points = [transform.multiply_point(Point(x, y)) for x in (b.left, b.right) for y in (b.top, b.bottom)]
            box = min(p.x for p in points), min(p.y for p in points), max(p.x for p in points), max(p.y for p in points)
            mask = tuple(f(p, q) for f, p, q in zip((max, max, min, min), mask, box)) if mask else box
        if isinstance(thing, PlacedClip):
            for n, part in sorted(enumerate(thing.placed_objects), key=lambda p: (p[1].depth, p[0])):
                self._object(part, transform, projection, mask, tint, light, blend, path + ((part.depth, part.object_id),), shift)
        elif isinstance(thing, PlacedShape):
            for n, part in enumerate(thing.source.draw_params):
                if not part.flags & 1:
                    return
                if part.flags & 2:
                    self._picture(part.region, self.r.textures[part.region].size, transform, projection, mask, tint, light, blend, path + ((n, 0),), shift)
                elif part.flags & 8 and part.blend and part.blend.a:
                    points = thing.source.vertex_points
                    x, y = min(p.x for p in points), min(p.y for p in points)
                    size = max(p.x for p in points) - x, max(p.y for p in points) - y
                    self._picture(None, size, transform.translate(Point(x, y)), projection, mask, tint.multiply(part.blend), light, blend, path + ((n, 0),), shift)
        elif isinstance(thing, PlacedImage):
            name = thing.source.reference
            self._picture(name, self.r.textures[name].size, transform, projection, mask, tint, light, blend, path + ((0, 0),), shift)

    def _picture(self, name, size, transform, projection, mask, tint, light, blend, path, shift=None):
        from bemani.format.afp.types import Point
        camera = getattr(self.r, '_AFPRenderer__camera', None) if projection == 2 else None
        corners = []
        for x, y in ((0, 0), (size[0], 0), (0, size[1]), size):
            p = transform.multiply_point(Point(x, y))
            if camera:
                far = (p.z - camera.center.z) / camera.focal_length
                if far <= 0:
                    return
                p = Point((p.x - camera.center.x) / far + camera.center.x, (p.y - camera.center.y) / far + camera.center.y)
            corners.append((p.x, p.y))
        at, zoom, turn, slant = placed(corners, size if name else AREA)
        if slant > SLANT:
            self.slanted.add((name, round(slant, 2)))
        if tint.a <= .004 or not zoom[0] or not zoom[1]:
            return
        shade = lambda c: tuple(min(1, max(0, round(v * SHADES) / SHADES)) for v in (c.r, c.g, c.b))
        self.seen.append(Drawn(path, name, at, zoom, turn, min(1, tint.a), shade(tint), shade(light), blend, mask and tuple(round(v) for v in mask), tuple(corners),
                               shift and (shift.h, shift.s, shift.l)))

    def traced(self, clip, through=False):
        """[the pictures of each frame, back to front]. through: without the clip's own jumps and stops, so also what only the program goes to ('finish')"""
        if through:
            return self._through(clip)
        if clip not in self.frames:
            from bemani.format.afp.types import Color
            hook, frames = '_AFPRenderer__render_object', []
            before, reached = getattr(type(self.r), hook), []

            def note(image, root, transform, projection, mask, tint, light, hsl, blend, only_depths=None, prefix=''):
                self.seen = []
                self._object(root, transform, projection, None, tint, light, blend, ())
                reached.append(self.seen)
                return image
            setattr(self.r, hook, note)
            try:
                for _ in zip(range(self.lengths[clip]), self.r.render_path(clip, background_color=Color(0., 0., 0., 1.))):    # some begin anew for ever
                    frames.append(reached[-1])
            finally:
                delattr(self.r, hook)
            assert getattr(type(self.r), hook) is before
            self.frames[clip] = frames
        return self.frames[clip]

    def _through(self, clip):
        if (clip, True) not in self.frames:
            again = self.frames.pop(clip, None)
            jumps = [t.bytecode for s in self.r.swfs.values() if s.exported_name == clip for f in s.frames[1:]      # the first one's hides what is never shown
                     for t in s.tags[f.start_tag_offset:f.start_tag_offset + f.num_tags] if getattr(t, 'bytecode', None)]
            actions = [b.actions for b in jumps]
            for b in jumps:
                b.actions = []
            try:
                self.frames[clip, True] = self.traced(clip)
            finally:
                for b, had in zip(jumps, actions):
                    b.actions = had
                self.frames.pop(clip, None)
                if again is not None:
                    self.frames[clip] = again
        return self.frames[clip, True]


STILL = 4                                               # frames
MANY_TIMES = 24                                         # from so many on numpy is faster


def whole(v):
    """To the nearest pixel, a half always up: what stands on halves in the arcade's file stays together."""
    return math.floor(v + .501)


def rests(times, values):
    """[(first, last)] of `times`: where something stands still for STILL frames or longer."""
    out, first = [], 0
    for k in range(1, len(times) + 1):
        if k == len(times) or max(abs(p - q) for p, q in zip(values[times[k]], values[times[first]])) > .05:
            if k - first >= STILL:
                out.append((first, k - 1))
            first = k
    return out


def lines(values, close):
    """[(time, value)]: the fewest whole-number keys between which straight lines stay `close` to values {time: tuple}. What stands still
    stands exactly where it does in the arcade: not a pixel off on a long line to its last key."""
    times = sorted(values)
    keys = {t: tuple(whole(v) for v in values[t]) for t in times}
    out, at = times[:1], 0
    for first, last in [*rests(times, values), (len(times) - 1,) * 2]:
        for t in times[first:last + 1]:
            keys[t] = keys[times[(first + last) // 2]]
        out += between(times[at:first + 1], keys, values, close)[1:]
        if last > first:
            out.append(times[last])
        at = last
    while len(out) > 1 and keys[out[-1]] == keys[out[-2]]:  # the last one holds
        out.pop()
    return [(t, *keys[t]) for t in out]


def between(times, keys, values, close):
    """The times of the fewest keys that do from the first of `times` to the last."""
    import numpy as np
    if len(times) > MANY_TIMES:
        at, there = np.array(times, float), np.array([values[t] for t in times], float)

    def far(a, b, t):
        s = (t - a) / (b - a)
        return max(abs(p + (q - p) * s - v) for p, q, v in zip(keys[a], keys[b], values[t]))

    def good(k):
        if k - first <= MANY_TIMES:
            return all(far(times[first], times[k], times[i]) <= close + .5 for i in range(first + 1, k))
        a, b, p, q = times[first], times[k], np.array(keys[times[first]], float), np.array(keys[times[k]], float)
        s = ((at[first + 1:k] - a) / (b - a))[:, None]
        return abs(p + (q - p) * s - there[first + 1:k]).max() <= close + .5
    out, first = [times[0]], 0
    while first < len(times) - 1:
        last, step = first + 1, 1
        while last + step < len(times) and good(last + step):   # in ever longer steps, then back
            last, step = last + step, step * 2
        while step:
            if last + step < len(times) and good(last + step):
                last += step
            else:
                step //= 2
        out.append(times[last])
        first = last
    return out


def even(image):
    """Whether its columns are all the same."""
    import numpy as np
    rows = np.asarray(image.convert('RGBA')).astype(int)
    return image.width > STRIP and image.height <= SHEET[1] and abs(rows - rows[:, image.width // 2:][:, :1]).max() <= EVEN


def combed(image):
    """Whether every other row, from the first, is black."""
    import numpy as np
    rows = np.asarray(image.convert('RGBA')).astype(int)
    return image.height % 4 == 0 and rows[..., 3].min() == 255 and rows[::2, :, :3].mean() < 1 and rows[1::2, :, :3].mean() > 8


DITHERED = 240                                          # colours left to a picture whose shades are spread


def dithered(image, colours=DITHERED):
    """An opaque picture in few enough colours for its sheet, its fine shades spread over the pixels instead of standing in bands."""
    from PIL import Image
    plain = image.convert('RGB')
    few = plain.quantize(colours, method=Image.Quantize.MEDIANCUT, kmeans=4)
    return plain.quantize(palette=few, dither=Image.Dither.FLOYDSTEINBERG).convert('RGBA')


class Pictures:
    """The file's pictures as sprites, each made once, with what a record cannot do worked in."""
    def __init__(self, textures, halved=(), smooth=(), full=()):
        """smooth: names of opaque ones with fine shades (dithered). halved: of soft ones that lose nothing by it; what is larger than a sheet always is, but those in full: as large as a sheet. A shade of even rows is a strip of all its rows; one with black rows is made of the others, and the black ones are a strip over it."""
        self.textures, self.made, self.smooth = textures, {}, smooth
        self.shrink = {n: min(1 if n in full else .5, SHEET[0] / i.width, SHEET[1] / i.height) for n, i in textures.items() if n in halved or i.width > SHEET[0] or i.height > SHEET[1]}
        self.strips = {n for n in self.shrink if even(textures[n])}
        self.combed = {n for n in self.shrink if combed(textures[n])}

    def sprite(self, name, tint=(1, 1, 1), silhouette=None, size=None, crop=None):
        """size: in pixels, where it never changes; crop: of the picture at that size."""
        if name and size == self.textures[name].size:
            size = None
        key = name, tint, silhouette, size, crop
        if key not in self.made:
            from PIL import Image
            image = self.textures[name].convert('RGBA') if name else Image.new('RGBA', AREA, (255, 255, 255, 255))
            if name in self.strips:
                image = image.crop((image.width // 2, 0, image.width // 2 + 1, image.height)).resize((STRIP, image.height))
            elif name in self.combed:
                image = lit_rows(image).resize((image.width // 2, image.height // 2), Image.LANCZOS)
            elif name in self.shrink:
                image = image.resize([max(1, round(v * self.shrink[name])) for v in image.size], Image.LANCZOS)
            if size and size != image.size:
                image = image.resize(size, Image.LANCZOS)
            if crop:
                image = image.crop(crop)
            r, g, b, a = image.split()
            if silhouette:
                r, g, b = (a.point(lambda _, v=v: round(255 * v)) for v in silhouette)
            elif tint != (1, 1, 1):
                r, g, b = (c.point(lambda p, v=v: round(p * v)) for c, v in zip((r, g, b), tint))
            image = Image.merge('RGBA', (r, g, b, a))
            if name in self.smooth and not silhouette:
                image = dithered(image)
            self.made[key] = Sprite(image, alone=name in self.strips or image.width * image.height >= LARGE and image.getcolors(MANY) is None)
        return self.made[key]


    def comb(self, height):
        """The black rows."""
        from PIL import Image
        key = 'comb', height
        if key not in self.made:
            strip = Image.new('RGBA', (STRIP, height))
            for y in range(0, height, 2):
                strip.paste((0, 0, 0, 255), (0, y, STRIP, y + 1))
            self.made[key] = Sprite(strip)
        return self.made[key]


def lit_rows(image):
    from PIL import Image
    import numpy as np
    return Image.fromarray(np.asarray(image)[1::2])


def seen(d, pictures):
    """Whether something of it is on the screen."""
    w, h = pictures.textures[d.name].size if d.name else AREA
    reach = math.hypot(w * d.zoom[0], h * d.zoom[1]) / 2
    return -reach < d.at[0] < SCREEN[0] + reach and -reach < d.at[1] < SCREEN[1] + reach


def animation(clips, pictures, clip, first=0, last=None, without=(), only=None, hold=True, inside=False, through=False):
    """The frames first..last of a clip as a native animation that starts at 0. without, only: picture names. hold: the last frame stays.
    inside: without what is off the screen, for long rolls."""
    frames = (clips.traced(clip, True) if through else clips.traced(clip))[first:last]
    order, runs = {}, {}
    for t, drawn in enumerate(frames):
        for place, d in enumerate(drawn):
            if d.name in without or only is not None and d.name not in only or inside and not seen(d, pictures):
                continue
            look = d.name, d.tint, d.light, d.blend, d.mask
            found = runs.setdefault((d.key, look), [])
            if not found or max(found[-1]) != t - 1:
                found.append({})
            found[-1][t] = d
    out = Animation(length=len(frames))
    for (key, (name, tint, light, blend, mask)), parts in runs.items():
        for part in parts:
            out.records += made(pictures, part, len(frames), name, tint, light, blend, mask, hold)
    out.records.sort(key=lambda r: r.order, reverse=True)
    for r in out.records:
        del r.order
    return out


def upright(part):
    """Half a turn is a picture mirrored both ways: said so, it needs no turn."""
    if all(abs(abs(d.turn) - 180) < CLOSE[3] for d in part.values()):
        return {t: replace(d, turn=0., zoom=(-d.zoom[0], -d.zoom[1])) for t, d in part.items()}
    return part


def aside(half, d, scale):
    """How far the middle of a picture with odd sides is from its pivot on the screen, where it is drawn larger and turned."""
    x, y = (v * z * s for v, z, s in zip(half, d.zoom, scale))
    turn = math.radians(d.turn)
    return x * math.cos(turn) - y * math.sin(turn), x * math.sin(turn) + y * math.cos(turn)


def made(pictures, part, length, name, tint, light, blend, mask, hold):
    part = upright(part)
    start, end = min(part), max(part) + 1
    if hold and end == length:
        end += 1
    key = part[start].key
    w, h = pictures.textures[name].size if name else AREA
    zooms = [d.zoom for d in part.values()]
    fixed = name and all(abs(z[k] - zooms[0][k]) * v < .5 for z in zooms for k, v in enumerate((w, h)))
    moving = any(math.dist(d.at, part[start].at) > .6 or abs(d.turn - part[start].turn) > .5 for d in part.values())
    size = crop = None
    if fixed and name not in pictures.shrink and max(abs(z) for z in zooms[0]) <= 1.02:
        size = max(1, round(w * abs(zooms[0][0]))), max(1, round(h * abs(zooms[0][1])))
    middle = lambda d: d.at
    if mask and size and not moving and not round(part[start].turn):
        x, y = (part[start].at[k] - size[k] / 2 for k in (0, 1))
        crop = max(0, round(mask[0] - x)), max(0, round(mask[1] - y)), min(size[0], round(mask[2] - x)), min(size[1], round(mask[3] - y))
        if crop[0] >= crop[2] or crop[1] >= crop[3]:
            return []
        shift = (crop[0] + crop[2] - size[0]) / 2, (crop[1] + crop[3] - size[1]) / 2
        middle = lambda d: (d.at[0] + shift[0], d.at[1] + shift[1])
    sprite = pictures.sprite(name, tint, None, size, crop)
    ow, oh = sprite.image.size
    pivot = ow // 2, oh // 2
    flat = size and all(z > 0 for z in zooms[0])
    scale = (w / ow, h / oh) if not size else (1 / abs(zooms[0][0]), 1 / abs(zooms[0][1]))
    beside = lambda d: aside((ow / 2 - pivot[0], oh / 2 - pivot[1]), d, scale)
    place = lines({t: tuple(v - o for v, o in zip(middle(d), beside(d))) for t, d in part.items()}, CLOSE[0])
    zoom = [] if flat else lines({t: (100 * d.zoom[0] * scale[0], 100 * d.zoom[1] * scale[1]) for t, d in part.items()}, CLOSE[1])
    turns = unwound({t: d.turn for t, d in part.items()})
    turn = lines({t: (v,) for t, v in turns.items()}, CLOSE[3]) if any(abs(v) > .4 for v in turns.values()) else []
    opacity = [(t, v) for t, v in lines({t: (100 * d.opacity,) for t, d in part.items()}, CLOSE[2])]
    kind, pairs = MIXED, []
    if blend in ADDED:
        pairs = [(t, v | 100 << 8) for t, v in opacity]
    elif blend in SUBTRACTED:
        kind, pairs = SUBTRACT, [(t, 100 << 8 | -v & 255) for t, v in opacity]
    elif all(v >= 100 for _, v in opacity):
        kind = PLAIN
    else:
        pairs = [(t, v | 100 - v << 8) for t, v in opacity]
    keys = [[(*k, 0) for k in place], [(*k, 0) for k in zoom], pairs, turn]
    out = [Record(SPRITE, sprite, kind, start, end, pivot, keys)]
    if name in pictures.combed and not size:
        wide = lines({t: (100 * d.zoom[0] * w / STRIP, 100 * d.zoom[1]) for t, d in part.items()}, CLOSE[1])
        comb = Record(SPRITE, pictures.comb(h), kind, start, end, (STRIP // 2, h // 2), [[(*k, 0) for k in lines({t: d.at for t, d in part.items()}, CLOSE[0])], [(*k, 0) for k in wide], pairs, turn])
        comb.order = (*key, (1 << 20, 0))
        out.append(comb)
    if any(light):                                      # added light: the picture's shape in that colour over it
        shape = Record(SPRITE, pictures.sprite(name, (1, 1, 1), light, size, crop), MIXED, start, end, pivot,
                       [keys[0], keys[1], [(t, v | 100 << 8) for t, v in opacity], turn])
        shape.order = (*key, (1 << 20, 0))
        out.append(shape)
    out[0].order = key
    return out


def unwound(turns):
    """Degrees without jumps of a whole turn."""
    out, was = {}, None
    for t in sorted(turns):
        v = turns[t]
        while was is not None and v - was > 180:
            v -= 360
        while was is not None and v - was < -180:
            v += 360
        out[t] = was = v
    return out


LONG = 32000                                            # frames: nine minutes, about as many as a record can count


def looped(part, start=0, until=LONG):
    """A record that shows an animation again and again from `start` on. The game plays one that is in another only once, so it is
    there as often as it takes, in groups: few records to look through in a frame."""
    def row(what, times):
        n = what.length
        return Animation([Record(ANIMATION, what, PLAIN, k * n, (k + 1) * n, (0, 0), [[(k * n, 0, 0, 0)], [], [], []]) for k in range(times)], n * times)
    times = max(1, -(-(until - start) // part.length))
    group = math.ceil(math.sqrt(times))
    whole = row(row(part, group), max(1, times // group))
    return Record(ANIMATION, whole, PLAIN, start, start + whole.length, (0, 0), [[(start, 0, 0, 0)], [], [], []])
