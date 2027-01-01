"""The 3D backgrounds of the older arcades' song selects for the PS2, SIRIUS's club (graph_data/model/music_bg) and Resort
Anthem's island (resort_st): the model of EMPRESS's background container, 461, for the runtime's club.c.

The arcade's camera goes one fixed way through a club that stands still, so what can be seen at any time is worked out
here: about 13,000 of the 23,000 triangles are ever seen, 3,000 to 5,000 at once. A triangle gets one colour, its part of
the picture in the light; where the picture has a pattern (the mirror ball, the air vents) it is cut along it. Needs numba.
"""
import re
import struct
from itertools import combinations
from pathlib import Path

import numpy as np

from fast_lzss import lzss

CLUB, ISLAND = 'model/music_bg', 'model/resort_st'
CONTAINER = 461
MAGIC, HEAD, OWN = b'CLB5', 64, 128                     # OWN: club.c's header, after the game's
WIDTH, HEIGHT, VIEW = 640, 480, 60                      # VIEW: degrees from top to bottom
WIDE = .75                                              # SIRIUS's 3D is for a 16:9 screen, 640 pixels wide like the rest
RATE = 2                                                # of its 60 views a second the PS2 shows every second one
NEAR, DEPTH = .2, 65000
TURNING, CLOSE = b'CLB6', .25                          # a model whose parts turn on their own; degrees a rotation may be off
SPAN = 6                                                # frames to a set of visible triangles
ISLAND_SPAN, ISLAND_NEAR = 40, 5                        # it turns slowly, and nothing comes close
SUN = .92                                               # the island's colours have their light in them
SIDE, SIDES_BY_NAME = 4, {'sea': 14, 'bech': 9, 'sky': 30}  # the longest side of its triangles, for the pictures on them
SMALL = 2                                               # pixels: a triangle that never has more in a set's time is left out
MOST = 5600                                             # triangles in the PS2's list
ORIGIN = 1728, 1808                                     # where the game has the screen in the GS's space
PATTERNED = 'mirror_ball', 'ventilater', 'speaker_box'  # what is cut along its picture; the parts are lifted off the black under them
LIFTED, LIFT, PART = 0x8000, 3, 1024                    # club.c's: a triangle's colour + PART * its part
ANY_DEPTH, DEPTH_ONLY = 0x30000, 0x32001               # how the screen is cleared: with the sky's colour, or leaving what is there
# the speakers' picture: rings (middle, radii) and discs (middle, radius)
RINGS = (46, 60, 18.5, 15), (46, 120, 36, 30), (45, 210, 38, 27), (132, 210, 38, 27)
DISCS = (46, 60, 9), (46, 120, 13), (45, 210, 15.5), (120, 210, 11), (142, 210, 11)
SIDES = 12
CONE = 106, 131, 164                                    # the speakers' cones
BRIGHT = {'flash', 'laser', 'spot'}                     # lamps: no shade
AMBIENT, UP = .42, .2
LIGHTS = ((.42, .53, -.74), .38), ((-.65, .22, .72), .26)


def unpacked(path):
    data = path.read_bytes()
    return lzss(data[4:], struct.unpack_from('<I', data)[0])


def picture(path):
    """A 256 x 256 picture of 16-bit colours, 0..255."""
    p = np.frombuffer(unpacked(path)[24:], '<u2').reshape(256, 256)
    return np.stack([(p >> s & 31) * 255 // 31 for s in (10, 5, 0)], -1).astype(np.uint8)


def numbers(text):
    return np.array(re.findall(r'-?\d+\.\d+|-?\d+', text), float)


def fan(values, count):
    """The polygons of a list (corners, their numbers ...) as triangles, and which polygon each is of."""
    at, out, owner = 0, [], []
    for n in range(count):
        k = int(values[at])
        q = values[at + 1:at + 1 + k].astype(int)
        out += [(q[0], q[j], q[j + 1]) for j in range(1, k - 1)]
        owner += [n] * (k - 2)
        at += k + 1
    return np.array(out), np.array(owner)


class Scene:
    """The .x file: corners (triangle, corner, x y z), normals, uv, the triangles' materials, and how camera and model turn.
    order: the pictures' names."""
    def __init__(self, text, order):
        part = lambda name, end, start=0: numbers(text[text.index('{', text.index(name, start)) + 1:text.index(end, text.index(name, start))])
        v = part('  Mesh ', 'MeshNormals')
        n = int(v[0])
        points, faces = v[1:1 + 3 * n].reshape(-1, 3), int(v[1 + 3 * n])
        corners, owner = fan(v[2 + 3 * n:], faces)
        v = part('MeshNormals', 'MeshTextureCoords')
        k = int(v[0])
        normals, turned = v[1:1 + 3 * k].reshape(-1, 3), fan(v[2 + 3 * k:], faces)[0]
        uv = part('MeshTextureCoords', 'MeshMaterialList')[1:1 + 2 * n].reshape(-1, 2)
        at = text.index('MeshMaterialList')
        listed = text[at:text.index('Frame ', at)]
        names = re.findall(r'\{ (\w+) \}', listed)
        self.corners, self.normals, self.uv = points[corners], normals[turned], uv[corners]
        self.material = numbers(listed[listed.index('{') + 1:listed.index('{ ' + names[0])]).astype(int)[2:2 + faces][owner]
        self.names = [re.sub(r'^[a-z]+_[a-z]+_(\d+_)?', '', m) for m in names]
        self.pictures = [order.index(re.search(r'"(\w+)\.bmp"', text[text.index('Material %s ' % m):])[1]) for m in names]
        keys = text[text.index('Animation Animation0'):].split('AnimationKey')
        read = lambda k: np.array([numbers(l)[2:] for l in keys[k].split('\n') if re.match(r'\s+\d+;[34];', l)])
        self.turned, self.camera = read(1), (read(4), read(6))


def cells(image):
    """The one-coloured rectangles of a picture that has black lines between them: [(x0, y0, x1, y1, colour)]."""
    left, out = image.astype(int).sum(-1) > 30, []
    while left.any():
        y, x = np.argwhere(left)[0]
        same = lambda a: (np.abs(a.astype(int) - image[y, x].astype(int)).max(-1) < 9)
        w = np.argmin(np.append(same(image[y, x:]) & left[y, x:], False))
        rows = (same(image[y:, x:x + w]) & left[y:, x:x + w]).all(1)
        h = np.argmin(np.append(rows, False))
        out.append((np.array([(x, y), (x + w, y), (x + w, y + h), (x, y + h)]), image[y, x]))
        left[y:y + h, x:x + w] = False
    return out


def rings(image):
    """The speakers' picture: rings in pieces, and discs."""
    out = []
    around = lambda x, y, r, *steps: [(x + r * np.sin(2 * np.pi * k / SIDES), y - r * np.cos(2 * np.pi * k / SIDES)) for k in steps]
    for x, y, outer, inner in RINGS:
        light = image[int(y - (outer + inner) / 2), x]
        out += [(around(x, y, outer, k, k + 1) + around(x, y, inner, k + 1, k), light) for k in range(SIDES)]
    out += [(around(*disc, *range(SIDES)), image[disc[1], disc[0]]) for disc in DISCS]
    return [(np.array(shape), colour) for shape, colour in out]


def cut(corners, uv, shape):
    """The part of a triangle whose uv lie in a shape without dents, clockwise as seen, as triangles."""
    poly = [np.append(p, q) for p, q in zip(corners, uv * 256)]
    for (x, y), (x1, y1) in zip(shape, np.roll(shape, -1, 0)):
        out = []
        for p, q in zip(poly, poly[1:] + poly[:1]):
            a, b = ((x1 - x) * (c[4] - y) - (y1 - y) * (c[3] - x) for c in (p, q))
            if a >= 0:
                out.append(p)
            if (a >= 0) != (b >= 0):
                out.append(p + (q - p) * a / (a - b))
        poly = out
        if len(poly) < 3:
            return []
    return [(poly[0][:3], poly[j][:3], poly[j + 1][:3]) for j in range(1, len(poly) - 1)]


def area(corners):
    return np.linalg.norm(np.cross(corners[1] - corners[0], corners[2] - corners[0])) / 2


def halved(scene, longest=SIDES_BY_NAME):
    """The island's triangles, cut in two until their pictures show. longest: their sides, by the pictures' names."""
    corners, uv, material = [], [], []
    left = list(zip(scene.corners, scene.uv, scene.material))
    while left:
        c, q, m = left.pop()
        sides = [np.linalg.norm(c[k] - c[(k + 1) % 3]) for k in range(3)]
        k = int(np.argmax(sides))
        if sides[k] <= longest.get(scene.names[m], SIDE):
            corners.append(c)
            uv.append(q)
            material.append(m)
            continue
        a, b, o = k, (k + 1) % 3, (k + 2) % 3
        for x, y in ((a, o), (o, b)):
            left.append((np.array([c[x], (c[a] + c[b]) / 2, c[y]]), np.array([q[x], (q[a] + q[b]) / 2, q[y]]), m))
    return np.array(corners), np.array(uv), np.array(material)


def painted(scene, pictures):
    """(corners, colours, whether lifted) of the island's triangles, each of its picture's colour there."""
    grid = np.array([(a, b, 7 - a - b) for a in range(8) for b in range(8 - a)]) / 7 * .9 + .1 / 3
    corners, uv, material = halved(scene)
    at = ((grid @ uv) * 256).astype(int) & 255
    colours = np.array([pictures[scene.pictures[m]][a[:, 1], a[:, 0]].mean(0) for m, a in zip(material, at)]) * SUN
    return corners, (np.rint(colours / 4) * 4).clip(0, 255).astype(np.uint8), np.zeros(len(corners), bool)


def coloured(scene, pictures):
    """(corners, colours, whether lifted) of the club's triangles, each of one colour in the light."""
    grid = np.array([(a, b, 7 - a - b) for a in range(8) for b in range(8 - a)]) / 7 * .92 + .08 / 3
    corners, colours, lifted = [], [], []
    for n, name in enumerate(scene.names):
        own = np.flatnonzero(scene.material == n)
        image = pictures[scene.pictures[n]]
        if not len(own):
            continue
        normal = scene.normals[own].mean(1)
        normal /= np.maximum(np.linalg.norm(normal, axis=1, keepdims=True), 1e-9)
        light = AMBIENT + UP * np.maximum(normal[:, 1], 0) + sum(k * np.maximum(normal @ np.array(d), 0) for d, k in LIGHTS)
        if name in BRIGHT:
            light[:] = 1
        elif name.startswith('speaker_cone'):               # round: many flat sides would show
            light[:] = light.mean()
        at = np.clip((grid @ scene.uv[own]) * 256, 0, 255).astype(int)
        under = image[at[:, :, 1], at[:, :, 0]].astype(int)
        shapes = (rings if name.startswith('speaker') else cells)(image) if name.startswith(PATTERNED) else []
        if name.startswith('speaker_cone'):
            under[:] = CONE
        for t, l, plain in zip(own, light, under.mean(1)):
            low, high = scene.uv[t].min(0) * 256, scene.uv[t].max(0) * 256
            near = [(shape, colour) for shape, colour in shapes if (shape.min(0) < high).all() and (shape.max(0) > low).all()]
            parts = [(np.array(part), colour) for shape, colour in near for part in cut(scene.corners[t], scene.uv[t], shape)]
            covered = sum(area(p) for p, _ in parts) / max(area(scene.corners[t]), 1e-12)
            if covered > .98 and all((colour == parts[0][1]).all() for _, colour in parts):
                plain, parts = parts[0][1], []
            elif covered > .02:
                plain = np.zeros(3)
            else:
                parts = []
            corners += [scene.corners[t], *(p for p, _ in parts)]
            colours += [plain * l, *(colour * l for _, colour in parts)]
            lifted += [False] + [True] * len(parts)
    return np.array(corners), np.clip(np.rint(colours), 0, 255).astype(np.uint8), np.array(lifted)


def turns(keys):
    """Matrices of the rotations w x y z."""
    w, x, y, z = keys[:, 0], *-keys[:, 1:4].T
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y + z * w), 2 * (x * z - y * w)],
                     [2 * (x * y - z * w), 1 - 2 * (x * x + z * z), 2 * (y * z + x * w)],
                     [2 * (x * z + y * w), 2 * (y * z - x * w), 1 - 2 * (x * x + y * y)]]).transpose(2, 0, 1)


def views(turn, place, turned, wide=1.):
    """The camera's matrices, with the model's own turning: rows for x and y in 1/16 pixel of the GS's space, times the
    depth, and for the depth. wide: what the picture's shape does to its width."""
    rows = turns(turn)
    lens = HEIGHT / 2 / np.tan(np.radians(VIEW / 2))
    right, up, ahead = rows.transpose(1, 0, 2)
    rows = np.stack([16 * (lens * wide * right + (ORIGIN[0] + WIDTH / 2) * ahead),
                     16 * (-lens * up + (ORIGIN[1] + HEIGHT / 2) * ahead), ahead], 1)
    return np.concatenate([rows @ turns(turned).transpose(0, 2, 1), -(rows @ place[:, :, None])], 2).astype('<f4')


def seen(points, triangles, lifted, parts, matrices, near):
    """How many pixels every triangle has in every frame, by a depth buffer with the GS's steps (frames, triangles)."""
    import compiled
    return compiled.seen(points.astype(np.float32), triangles, lifted, parts, matrices, (WIDTH, HEIGHT), ORIGIN, near, (DEPTH, LIFT))


def model(folder):
    """The model for club.c, from the arcade's folder."""
    island = folder.name == Path(ISLAND).name
    span, near = (ISLAND_SPAN, ISLAND_NEAR) if island else (SPAN, NEAR)
    order = re.findall(r'(\w+)\.bmp *=', unpacked(next(folder.glob('*.inz'))).decode('latin1'))
    scene = Scene(unpacked(next(folder.glob('*.xz'))).decode('latin1').replace('\r', ''), order)
    corners, colours, lifted = (painted if island else coloured)(scene, [picture(folder / ('%d.gcz' % n)) for n in range(max(scene.pictures) + 1)])
    turn, place = scene.camera
    matrices = views(turn, place, scene.turned) if island else views(turn[::RATE], place[::RATE], scene.turned[::RATE], WIDE)
    return packed(corners, colours, lifted, matrices, span, near)


def between(keys, step):
    """Rotations on the shortest way between every step-th."""
    n = np.arange(len(keys) - 1)
    a, b, t = keys[n // step * step], keys[n // step * step + step], (n % step / step)[:, None]
    q = a + (b - a) * t
    return np.append(q / np.linalg.norm(q, axis=1, keepdims=True), keys[-1:], 0)


def turning(rotations, ways):
    """What the PS2 makes the parts' matrices of: the camera's, and as few of each part's rotations as stay within CLOSE of all
    of them; and the rotations, on the shortest way."""
    kept, keys = b'', []
    for q in rotations:
        q = q / np.linalg.norm(q, axis=1, keepdims=True)
        q *= np.cumprod(np.append(1, np.where((q[1:] * q[:-1]).sum(1) < 0, -1, 1)))[:, None]
        for every in (8, 4, 2, 1):
            if (len(q) - 1) % every:
                continue
            away = np.degrees(2 * np.arccos(np.abs((between(q, every) * q).sum(1)).clip(0, 1)))
            if away.max() < CLOSE:
                break
        keys.append((q, every, len(kept)))
        kept += np.rint(q[::every] * 32767).astype('<i2').tobytes()
    ways = ways.astype('<f4').tobytes()
    at = 8 * len(keys) + len(ways)
    return b''.join(struct.pack('<2I', at + place, every) for _, every, place in keys) + ways + kept, [q for q, *_ in keys]


def turned(camera, rotations):
    """Every view's matrices of the parts."""
    return np.stack([np.concatenate([camera[:, :, :3] @ turns(q).transpose(0, 2, 1), camera[:, :, 3:]], 2) for q in rotations], 1).astype('<f4')


def together(points):
    """A point is moved once: (the different ones, the triangles' numbers of them), a part's together (their first number) and in the
    order in which they come."""
    points, first, order = np.unique(points, axis=0, return_index=True, return_inverse=True)
    first = np.lexsort((first, points[:, 0]))
    rank = np.argsort(first)
    return points[first], rank[order.reshape(-1)].reshape(-1, 3)


def paired(triangles, colour, shown):
    """Two triangles of one colour with a side in common are a strip of four points for the PS2, which takes less time; those
    first that are seen together the most. (quads, a triangle by itself with its last point twice; their colours; when they
    are shown)"""
    sides = {}
    for n, t in enumerate(triangles.tolist()):
        for k in range(3):
            sides.setdefault((*sorted((t[k], t[k - 1])), colour[n]), []).append(n)
    pairs = np.array([(a, b) for on in sides.values() for a, b in combinations(on, 2)], int).reshape(-1, 2)
    apart = np.count_nonzero(shown[:, pairs[:, 0]] != shown[:, pairs[:, 1]], axis=0)
    quads, other = np.column_stack([triangles, triangles[:, 2]]), np.full(len(triangles), -1)
    shown, first = shown.copy(), np.ones(len(triangles), bool)
    for a, b in pairs[np.argsort(apart, kind='stable')].tolist():
        if other[a] < 0 > other[b]:
            own, its = triangles[a].tolist(), triangles[b].tolist()
            alone, = set(own) - set(its) or {own[0]}
            at = own.index(alone)
            quads[a] = alone, own[at - 2], own[at - 1], (set(its) - set(own) or {its[0]}).pop()
            shown[:, a] |= shown[:, b]
            other[a], other[b], first[b] = b, a, False
    return quads[first], colour[first], shown[:, first]


def written(magic, points, quads, palette, colour, shown, ways, frames, span, near, clear, parts, step, solid=0, more=b'', extra=0):
    """The model for club.c. points: from together; quads: from paired. shown: which of them, for every span frames; solid, more: CLB7's
    and CLB8's; extra: bytes of the list for what is no quad."""
    owner, points = points[:, 0].astype(int), points[:, 1:]
    starts = np.append(0, np.cumsum(-(-np.bincount(owner, minlength=parts) // 32)))         # a part's points begin at a 32nd
    place = 32 * starts[owner] + np.arange(len(points)) - np.searchsorted(owner, owner)
    points, own = np.zeros((32 * starts[-1], 3)), points
    points[place], quads = own, place[quads]
    moved = np.zeros((len(shown), len(points)), bool)
    for view, seen_now in zip(moved, shown):
        view[quads[seen_now]] = True
    if len(points) > 0xffff or len(palette) > PART:
        raise ValueError('the 3D background has too many points')
    shown, count = np.pad(shown, ((0, 0), (0, -shown.shape[1] % 32))), len(quads)
    sets = lambda what: np.packbits(what, axis=1, bitorder='little').tobytes()
    room = (int(shown.sum(1).max()) + 400) * 40 + 256 + extra   # 400 for those cut at the edges
    data = [points.astype('<f4').tobytes(), np.column_stack([quads, colour]).astype('<u2').tobytes(), palette.astype(np.uint8).tobytes(),
            ways, sets(shown), sets(moved), bytes(8 * len(points)), bytes(room), more, starts.astype('<u4').tobytes()]
    at, places, body = HEAD + OWN, [], b''
    for part in data:
        places.append(at + len(body))
        body += part + bytes(-len(part) % 64)
    prim = 0x44 if solid or palette[:, 3].min() < 128 else 4        # strips, blended or not
    head = magic + struct.pack('<5I', len(points), count, frames, span, room) + struct.pack('<8I', *places[:8]) + \
        struct.pack('<2f7I', near, DEPTH * near, clear, parts, step, solid, *places[8:], prim)
    # the game's own header: number, points, triangles (none: its objects draw nothing), a second number, frames
    return struct.pack('<5I', 0x63, 0, 0, 0, 1).ljust(HEAD, b'\0') + head.ljust(OWN, b'\0') + body


def visible(owned, lifted, part, matrices, span, near, small=SMALL):
    """The triangles that are ever seen, neighbours in time side by side, and which of them in every set's time. owned: their
    corners, each with its part before it."""
    points, which = np.unique(owned, axis=0, return_inverse=True)
    points, triangles = points[:, 1:], which.reshape(-1, 3).astype(np.int32)
    counts = seen(points, triangles, lifted, part, matrices, near)
    most = np.array([counts[at:at + span + 1].max(0) for at in range(0, len(counts), span)])
    shown = most > np.where(lifted, 0, small)
    if shown.shape[1] > MOST:
        shown &= most > np.sort(most, 1)[:, -1 - MOST, None]
    kept = np.flatnonzero(shown.any(0))
    kept = kept[np.argsort(shown[:, kept].argmax(0), kind='stable')]        # neighbours in time are neighbours in memory
    return kept, shown[:, kept]


def packed(corners, colours, lifted, matrices, span=SPAN, near=NEAR, part=None, step=1, clear=ANY_DEPTH, small=SMALL, opacity=1.):
    """The model for club.c: triangles, their colours, whether lifted, the views' matrices. Where parts turn on their own,
    part says which one each triangle is of and matrices is (the camera's, every part's rotations)."""
    if part is None:
        part, matrices = np.zeros(len(corners), int), matrices[:, None]
        magic, ways = MAGIC, matrices.tobytes()
    else:
        camera, rotations = matrices
        ways, rotations = turning(rotations, camera[::step])
        magic, matrices = TURNING, turned(camera, rotations)
    owned = np.column_stack([part.repeat(3), corners.reshape(-1, 3).round(4)])      # a point is moved once: one part's
    if len(matrices) > 1:
        matrices = matrices[:-1]                        # the last is the first again
    if len(matrices) % step or matrices.shape[1] > LIFTED // PART:
        raise ValueError('the 3D background turns in an unknown way')
    kept, shown = visible(owned, lifted, part, matrices, span, near, small)
    points, triangles = together(owned.reshape(-1, 3, 4)[kept].reshape(-1, 4))
    palette, colour = np.unique(colours[kept], axis=0, return_inverse=True)
    colour = colour.reshape(-1) + PART * part[kept] + LIFTED * lifted[kept]
    quads, colour, shown = paired(triangles, colour, shown)
    return written(magic, points, quads, np.column_stack([palette, np.full(len(palette), round(128 * opacity))]), colour, shown, ways,
                   len(matrices), span, near, clear, matrices.shape[1], step)


def container(native, made, own=()):
    """EMPRESS's container 461 or 460 with this for its only model. own: packed sheets in place of the container's."""
    from native_anim import encoded_chunk
    start, sheets, models = struct.unpack_from('<3H', native)
    pairs = [struct.unpack_from('<2I', native, 8 + 8 * n) for n in range(1 + sheets + models)]
    if start != 8 + 8 * len(pairs) or not models:
        raise ValueError('unknown container of a 3D background')
    keep, room = sum(p for _, p in pairs[:1 + sheets]), sum(r for r, _ in pairs[1 + sheets:])
    if len(made) > room:
        raise ValueError('the 3D background needs %d bytes, the game has %d' % (len(made), room))
    packed, kept = encoded_chunk(made), native[start:start + keep]
    if own:
        kept = kept[:pairs[0][1]] + b''.join(own)
        pairs[1:1 + sheets] = [(size, len(sheet)) for (size, _), sheet in zip(pairs[1:1 + sheets], own, strict=True)]
    return (struct.pack('<4H', 8 + 8 * (sheets + 2), sheets, 1, struct.unpack_from('<H', native, 6)[0]) +
            b''.join(struct.pack('<2I', *p) for p in pairs[:1 + sheets] + [(len(made), len(packed))]) +
            kept + packed)
