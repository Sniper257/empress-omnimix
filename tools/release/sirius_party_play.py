"""PARTY MODE's play screen of SIRIUS PS2 (offdisc/party_play.c), from the arcade's sys/gmframe_life and life_anime_01 .. 06:
its frame for either side, and for each event the stage round the movie with the character who reacts to the judgements.

Nothing is unpacked during a song: all pictures are there from its beginning. For that the large ones, which are mostly empty,
are cut into strips as wide as what is on them, and a frame needs few of them (Cutter)."""
from dataclasses import replace

FRAME, STAGE = 'gmframe_life', 'life_anime_%02d'
EVENTS = range(1, 7)
FOLDERS = FRAME, *(STAGE % n for n in EVENTS)
PLACE = 67                                              # the container of the narrow lane's frame
FRAME_FILE, STAGE_FILE = 'partyframe%d%s.if', 'partyplay%d.if'
REACTIONS = 'P_GREAT', 'GREAT', 'GOOD', 'BAD', 'POOR', 'FAILED', 'CLEAR_1', 'CLEAR_2', 'NEUTRAL'      # the program has their order too
STAGE_ANIMATIONS = 'CENTER_BG', *('DJ_' + name for name in REACTIONS)
GAUGE = 'GAUGE_TRAN_BLUE', 'GAUGE_TRAN_RED'             # a light's steps, sprites from 16 on: 44 blue ones, 44 red ones
LIGHT, STEP, STEPS = (18, 37), 4, 44
WINDOW = 149, 292                                       # the character's
ROWS, WIDEST, TALL, GAP, WASTE = 15, 127, 63, 12, 1.06  # of a strip, and the tallest of several; empty columns that divide it; how much larger two may be as one
LARGE, GLOW = 6000, 16000                               # pixels that make a picture large; that make light added to others soft enough for half its size
SAME = 6                                                # how much a colour may be off the one behind
SIZES = 40 << 10, 48 << 10, 64 << 10, 96 << 10          # bytes of a sheet: the game sends one it needs whole, every frame
WHOLE = 640 * 512,                                      # the frame is shown all of it: as few and full as they can be
BACK = 2                                                # among how many sheets a strip looks for room: more of them are fuller
SHEETS = 32                                             # what the game has room for in a container's record
LANE, LANE_SPRITE, KEYS_ROW, FIRST = (144, 321), 3, 323, 16
PLACES = ((7, 44), (129, 13)), ((126, 10), (4, 41))     # by side: x of the turntable and the first key in their picture, and turned round
LANES, KEYS = (25, 471), (10, 459)                      # x on either side
OURS, BEHIND = 100, 101                                 # callbacks: party_play.c draws the gauge, and the stage behind the frame
# the arcade's callbacks for either side -> EMPRESS's (0x201560); its gauge is ours
CALLBACKS = ({212: 2, 112: 12, 110: 10, 109: 11, 111: 13, 105: 15, 106: 16, 107: 17, 2: 18, 3: 19, 4: 20, 1: 21, 108: OURS},
             {212: 2, 112: 12, 210: 4, 209: 5, 211: 3, 205: 7, 206: 8, 207: 9, 2: 18, 3: 19, 4: 20, 1: 21, 208: OURS})
KEY_CALLBACK, LANE_CALLBACK = (24, 25), (30, 31)
LANE_NAMES, KEY_NAMES = ('LANE_L', 'LANE_R'), ('SP_1P_TURN', 'SP_2P_TURN', 'X_SP_KEY')


def strips(image):
    """[(x, y, picture)] of what is not empty; strips under one another are one where that adds little that is."""
    import numpy as np
    from PIL import Image
    a = np.asarray(image.convert('RGBA'))
    full, boxes, above = a[:, :, 3] > 0, [], []
    rows = np.flatnonzero(full.any(1))
    for y in range(rows[0], rows[-1] + 1, ROWS) if len(rows) else ():
        band, here = full[y:y + ROWS], []
        columns = np.flatnonzero(band.any(0))
        for part in np.split(columns, np.flatnonzero(np.diff(columns) > GAP) + 1) if len(columns) else ():
            for x0 in range(int(part[0]), int(part[-1]) + 1, WIDEST):
                x1 = min(x0 + WIDEST, int(part[-1]) + 1)
                there = np.flatnonzero(band[:, x0:x1].any(1))
                if len(there):
                    here.append([x0, y + int(there[0]), x1, y + int(there[-1]) + 1])
        for n, box in enumerate(here):
            for old in above:
                both = [*map(min, old[:2], box[:2]), *map(max, old[2:], box[2:])]
                if both[2] - both[0] <= WIDEST and both[3] - both[1] <= TALL and area(both) <= WASTE * (area(old) + area(box)):
                    old[:], here[n] = both, old
                    above.remove(old)
                    break
            else:
                boxes.append(box)
        above = here[:]
    return [(x0, y0, Image.fromarray(a[y0:y1, x0:x1])) for x0, y0, x1, y1 in boxes]


def area(box):
    return (box[2] - box[0]) * (box[3] - box[1])


def straight(record):
    """Whether a picture keeps its size and stands upright: between zoomed or turned strips one would see through."""
    _, zoom, _, turn = record.keys
    return all(k[1:3] == (100, 100) for k in zoom) and not any(k[1] for k in turn)


class Cutter:
    """The arcade's animations with fewer and smaller pictures. The large ones that stand still are drawn together here: what
    an animation shows all the time is one picture, and in front of it come its poses, only where they differ from that."""
    def __init__(self, N, size):
        self.N, self.size, self.pictures, self.cut, self.stands, self.order = N, size, {}, {}, set(), {}

    def sprite(self, image):
        return self.pictures.setdefault((image.size, image.tobytes()), self.N.Sprite(image))

    def record(self, image, start, end, x=0, y=0):
        N, key = self.N, (image.size, image.tobytes())
        if key not in self.cut:
            self.cut[key] = N.Animation([N.Record(N.SPRITE, self.sprite(p), 0, 0, 30000, (0, 0), [[(0, *at, 0)], [(0, 100, 100, 0)], [], []])
                                         for *at, p in strips(image)], 30000)
        return N.Record(N.ANIMATION, self.cut[key], 0, start, end, (0, 0), [[(start, x, y, 0)], [(start, 100, 100, 0)], [], []])

    def flat(self, records, start=0, end=30000, dx=0, dy=0):
        """The records with those of nested animations that are only put somewhere in their place."""
        N, out = self.N, []
        for r in records:
            first, last = r.start + start, min(r.end + start, end)
            keys = [[(k[0] + start, *k[1:]) for k in part] for part in r.keys]
            keys[0] = [(t, x + dx, y + dy, *rest) for t, x, y, *rest in keys[0]]
            if first >= last:
                continue
            if r.kind == N.ANIMATION and straight(r) and not r.keys[2] and len(r.keys[0]) == 1:
                out += self.flat(r.what.records, first, last, keys[0][0][1] - r.pivot[0], keys[0][0][2] - r.pivot[1])
            else:
                out.append(replace(r, start=first, end=last, keys=keys, loop=0))
        return out

    def still(self, r):
        return (r.kind == self.N.SPRITE and straight(r) and not r.keys[2] and len(r.keys[0]) == 1 and
                r.what.image.width * r.what.image.height > LARGE)

    def joined(self, records):
        """Large pictures that are shown again where they were, right after, as one record."""
        out, last = [], {}
        for r in records:
            key = (id(r.what), r.keys[0][0][1:3], r.pivot) if self.still(r) else None
            same = next((q for q in last.get(key, ()) if q.end == r.start), None) if key else None
            if same:
                same.end = r.end
                continue
            r = replace(r)
            out.append(r)
            last.setdefault(key, []).append(r)
        return out

    def moving(self, r):
        """The records in place of one that fades, moves or is small."""
        if r.kind != self.N.SPRITE:
            return [r]
        image = r.what.image.convert('RGBA')
        box, pixels = image.getbbox(), image.width * image.height
        if not box:
            return []
        if pixels > LARGE and straight(r) and id(r.what) in self.stands:            # it flickers over itself: the same strips
            return [replace(r, what=self.sprite(p), pivot=(r.pivot[0] - x, r.pivot[1] - y)) for x, y, p in strips(image)]
        if pixels > GLOW and r.keys[2] and all(v >> 8 == 100 for _, v in r.keys[2]):
            half = image.resize((image.width // 2, image.height // 2))
            zoom = [(t, 2 * x, 2 * y, *rest) for t, x, y, *rest in r.keys[1]]
            return [replace(r, what=self.sprite(half), pivot=(r.pivot[0] // 2, r.pivot[1] // 2), keys=[r.keys[0], zoom, *r.keys[2:]])]
        return [replace(r, what=self.sprite(image.crop(box)), pivot=(r.pivot[0] - box[0], r.pivot[1] - box[1]))]

    def drawn(self, records):
        from PIL import Image
        whole = Image.new('RGBA', self.size)
        for r in reversed(records):
            layer = Image.new('RGBA', self.size)
            layer.paste(r.what.image.convert('RGBA'), (r.keys[0][0][1] - r.pivot[0], r.keys[0][0][2] - r.pivot[1]))
            whole.alpha_composite(layer)
        return whole

    def pose(self, records, behind):
        """What these show other than the picture behind them."""
        import numpy as np
        from PIL import Image
        a, b = np.asarray(self.drawn(records)).astype(int).copy(), np.asarray(behind).astype(int)
        a[np.abs(a - b).max(2) <= SAME] = 0
        return Image.fromarray(a.astype(np.uint8))

    def animation(self, old):
        N, length = self.N, old.length
        records = self.joined(self.flat(old.records, end=length))
        large = [r for r in records if self.still(r)]
        self.stands.update(id(r.what) for r in large)
        always = [r for r in large if r.start == 0 and r.end >= length]
        behind = self.drawn(always)
        times = sorted({0, length, *(t for r in large for t in (r.start, r.end))})
        poses = []
        for start, end in zip(times, times[1:]):
            there = [r for r in large if r.start <= start < r.end]
            if len(there) > len(always):
                image = self.pose(there, behind)
                if image.getbbox():
                    poses.append(self.record(image, start, end))
        first = next((n for n, r in enumerate(records) if self.still(r) and r not in always), len(records))
        last = max((n for n, r in enumerate(records) if any(r is a for a in always)), default=len(records))      # she stands behind the booth and moves
        front, back, under = ([s for r in part if not self.still(r) for s in self.moving(r)]
                              for part in (records[:min(first, last)], records[min(first, last):last], records[last:]))
        ground = self.record(behind, 0, length)
        for r in (ground, *under, *poses, *back, *front):       # what is shown together comes together, so on the same sheets
            for s in (q.what for q in r.what.records) if r.kind == N.ANIMATION else [r.what]:
                self.order.setdefault(id(s), s)
        return N.Animation([*front, *poses, *back, ground, *under], length, old.middle)


def container(native, sprites, animations, sizes, back):
    """sprites: those with fixed numbers, or all in the order they are to have on the sheets."""
    native.sprites, native.animations = list(sprites), animations
    for size in sizes:
        data = native.packed(most=size, back=back)
        if data[2] <= SHEETS:
            return data
    raise ValueError('too many sheets')


def stage(arcade, native, N):
    screen, window = Cutter(N, (640, 480)), Cutter(N, WINDOW)
    animations = [(window if name.startswith('DJ_') else screen).animation(arcade.animations[name]) for name in STAGE_ANIMATIONS]
    return container(native, [*screen.order.values(), *window.order.values()], animations, SIZES, BACK)


def turntable_left(lane, side):
    """A side's lane as the game has it for both: it turns that round where the turntable is at the right."""
    from PIL import ImageOps
    return ImageOps.mirror(lane) if side else lane


def frame(arcade, native, N, side, black):
    """The arcade's frame of a side with what the game draws itself: the lane as sprite 3, the keys as 12 to 15."""
    from PIL import Image
    blank, single = N.Sprite(Image.new('RGBA', (1, 1))), arcade.animations['SINGLE_%dP' % (side + 1)]
    lane = arcade.image(LANE_NAMES[side])
    left = LANES[side] - 9 - 460 * side                 # the lane's own art stands at 9 or 469 and has borders
    inside = (left, 0, left + LANE[0], LANE[1])
    fixed = [blank] * FIRST + [N.Sprite(light(arcade.animations[name], n * STEP, N)) for name in GAUGE for n in range(STEPS)]
    fixed[LANE_SPRITE] = N.Sprite(Image.new('RGBA', LANE, (0, 0, 0, 255)) if black else turntable_left(lane.crop(inside), side))
    lane.paste((0, 0, 0, 0), inside)
    keys, turned = keys_of(arcade, side)
    fixed[12 + 2 * side], fixed[13 + 2 * side] = N.Sprite(keys), N.Sprite(turned)

    r = replace(next(r for r in single.records if r.kind != N.CALLBACK and arcade.named(r) == LANE_NAMES[side]), what=N.Sprite(lane))
    own = [[(t, LANES[side], 0, 0) for t, *_ in r.keys[0]], *r.keys[1:]]
    lanes = [r, replace(r, kind=N.CALLBACK, what=LANE_CALLBACK[side], pivot=(0, 0), keys=own, loop=0)]
    def kept(records):
        out = []
        for r in records:
            name = None if r.kind == N.CALLBACK else arcade.named(r)
            if r.kind == N.CALLBACK:
                if r.what in CALLBACKS[side]:
                    r = replace(r, what=CALLBACKS[side][r.what])
                    out.append(replace(r.moved(-r.pivot[0], -r.pivot[1]), pivot=(0, 0)) if r.what == OURS else r)
            elif r.kind == N.ANIMATION and name not in KEY_NAMES:
                # the lane stands among its parts: over the black at the screen's sides, which would hide the box of the song's place
                at = next(n for n, part in enumerate(r.what.records) if part.kind != N.CALLBACK and arcade.named(part) in LANE_NAMES)
                before, behind = (replace(r, what=N.Animation(parts, r.what.length, r.what.middle)) for parts in (r.what.records[:at], r.what.records[at + 1:]))
                out += [before, *lanes, behind]
            elif name not in KEY_NAMES and name not in LANE_NAMES:
                out.append(r)
        return out
    records = kept(single.records)
    records.insert(0, N.Record(N.CALLBACK, KEY_CALLBACK[side], 0, 5, single.length, (0, 0), [[(5, KEYS[side], KEYS_ROW, 0)], [(5, 100, 100, 0)], [], []]))
    records.append(N.Record(N.CALLBACK, BEHIND, 0, 0, single.length, (0, 0), [[(0, 0, 0, 0)], [(0, 100, 100, 0)], [], []]))
    return container(native, fixed, [N.Animation(records, single.length, single.middle)], WHOLE, SHEETS)


def light(animation, tick, N):
    """One of the gauge's lights at a time, as one picture: the game puts up to twenty of them on the screen in every frame."""
    from PIL import Image
    whole = Image.new('RGBA', LIGHT)
    for r in reversed(animation.records):
        if r.kind == N.SPRITE and r.start <= tick < r.end:
            _, x, y, *_ = r.keys[0][0]
            whole.alpha_composite(r.what.image.convert('RGBA'), (x - r.pivot[0], y - r.pivot[1]))
    return whole


def keys_of(arcade, side):
    """The turntable and keys as the arcade has them, and with the turntable at the other side of the keys."""
    from PIL import Image
    turn, white, black = (arcade.image(name) for name in ('SP_%dP_TURN' % (side + 1), 'SP_1PKEY_WHITE', 'SP_1PKEY_BLACK'))
    out = []
    for turntable, first in PLACES[side]:
        whole = Image.new('RGBA', (171, 53))
        whole.alpha_composite(turn, (turntable, 0))
        for n in range(7):
            whole.alpha_composite(black if n % 2 else white, (first + 16 * n + (5 if n % 2 else 0), 0))
        out.append(whole)
    return out


PARTS = 1 + len(EVENTS)                                 # `at`'s calls


def made(original, arcades, tools, at=lambda name: None):
    """original: EMPRESS's frame, whose container it becomes."""
    N, out = tools.N, {}
    at('PARTY MODE: play frame')
    for side in (0, 1):
        for black, mark in ((False, ''), (True, '_black')):
            out[FRAME_FILE % (side, mark)] = frame(arcades(FRAME), N.Native(original), N, side, black)
    for n in EVENTS:
        at('PARTY MODE: stage %d of %d' % (n, len(EVENTS)))
        out[STAGE_FILE % (n - 1)] = stage(arcades(STAGE % n), N.Native(original), N)
    return out
