#!/usr/bin/env python3
"""The 3D scene of the SIRIUS arcade's PARALLEL ROTATION (graph_data/model/boss_st) for the PS2: container 461's model there,
for the runtime's club.c. Rings of the "IIDX CELESTIAL MAP" and spheres of stars, each part turning on its own; on them the
gems that stand for the songs, which club.c moves. The gems' own files (boss_icon1.xz, boss_icon2.xz) are in no known copy of the
game: they are made here from a picture of the screen, with the colours of the pictures for them. Needs numba.
"""
import re

import numpy as np

import sirius_club as C

FOLDER = 'model/boss_st'
FILE = '461event.if'
MAGIC = b'CLB7'
SPAN, SAMPLE = 40, 5                                    # views to a set of visible triangles, and of those that are looked at
EYE, AT, TILT, TILTS = (-.65, .63, 1), (2.3, -1.5, -1), .5, 8       # the camera; how much higher it is for the secret song
OPACITY = .5                                            # the field's light is added to what is there
LIGHT = np.array((1, 1, -1)) / 3 ** .5                  # where it is from
SMALL, DARK = 1.2, 6                                    # what is left out: square pixels, of 255
LINES, SIDES, STARS, RULER, NUMBERS, STRIPES = 0, 1, 2, 3, 4, 5     # the pictures
PLAIN = 57, 66, 82                                      # the seventh, one colour
# the gems, regular bodies of twenty faces with an edge at the top
MIDDLE, AROUND = (.09, .05, -.49), .71                  # of the ring
GEMS = 4
SIZE, BIG = .193, .45                                   # from the middle to a corner: the three, the red one
FRAME = .048                                            # what of a face is its bright edge, from the side to the middle
STEPS = 3                                               # pieces of an edge, each of one colour
HIGHEST = .85065


def frames(text):
    """[(name, scale and place, corners, normals, uv, the triangles' materials)] of the parts, and their rotations, one a view."""
    out, moves = [], {}
    end = text.index('AnimationSet')
    starts = [(m.start(), m[1]) for m in re.finditer(r'(?m)^ +Frame (Frame\d+)_\w+ \{', text)]
    for (at, name), (stop, _) in zip(starts, starts[1:] + [(end, '')]):
        part = text[at:stop]
        if ' Mesh ' not in part:
            continue
        section = lambda start, stop, part=part: C.numbers(part[part.index('{', part.index(start)) + 1:part.index(stop, part.index(start))])
        place = section('FrameTransformMatrix', '}').reshape(4, 4)
        v = section(' Mesh ', 'MeshNormals')
        n = int(v[0])
        points, faces = v[1:1 + 3 * n].reshape(-1, 3), int(v[1 + 3 * n])
        triangles, owner = C.fan(v[2 + 3 * n:], faces)
        v = section('MeshNormals', 'MeshTextureCoords')
        k = int(v[0])
        normals = v[1:1 + 3 * k].reshape(-1, 3)[C.fan(v[2 + 3 * k:], faces)[0]].mean(1)
        uv = section('MeshTextureCoords', 'MeshMaterialList')[1:1 + 2 * n].reshape(-1, 2)
        listed = part[part.index('MeshMaterialList'):]
        material = C.numbers(re.match(r'[\s\d,;]*', listed[listed.index('{') + 1:])[0]).astype(int)[2:2 + faces][owner]
        out.append((name, place, points[triangles], normals, uv[triangles], material))
    for animation in re.split(r'\n\s*(?=Animation Animation\d)', text[text.index('Animation Animation0'):]):
        lines = animation.split('AnimationKey')[1].split('\n')
        moves[re.search(r'\{ (Frame\d+)_', animation)[1]] = np.array([C.numbers(l)[2:] for l in lines if re.match(r'\s+\d+;4;', l)])
    return out, moves


def dots(image):
    """The stars: [(three corners, colour)]."""
    left, out = image.astype(int).sum(-1) > 60, []
    while left.any():
        group, new = set(), [tuple(np.argwhere(left)[0])]
        while new:
            y, x = new.pop()
            if 0 <= y < 256 and 0 <= x < 256 and left[y, x]:
                left[y, x] = False
                group.add((y, x))
                new += [(y + a, x + b) for a in (-1, 0, 1) for b in (-1, 0, 1)]
        y, x = np.array(sorted(group)).T
        r = (len(x) / 1.3) ** .5
        at = np.array((x.mean() + .5, y.mean() + .5))
        out.append((np.array([at + r * np.array(d) for d in ((0, -1), (.87, .5), (-.87, .5))]), image[y, x].mean(0)))
    return out


def patterned(corners, uv, shapes):
    """The parts of triangles that shapes of a repeated picture lie on: (triangles, colours, which each is of)."""
    out, colours, owner = [], [], []
    boxes = [(np.array(s, float), c, np.min(s, 0), np.max(s, 0)) for s, c in shapes]
    for n, (c, q) in enumerate(zip(corners, uv)):
        low, high = q.min(0) * 256, q.max(0) * 256
        for right in range(int(low[0] // 256), int(high[0] // 256) + 1):
            for down in range(int(low[1] // 256), int(high[1] // 256) + 1):
                by = np.array((right, down)) * 256
                for shape, colour, a, b in boxes:
                    if ((a + by) < high).all() and ((b + by) > low).all():
                        pieces = C.cut(c, q, shape + by) or C.cut(c, q, shape[::-1] + by)
                        out += pieces
                        colours += [colour] * len(pieces)
                        owner += [n] * len(pieces)
    return np.array(out).reshape(-1, 3, 3), np.array(colours).reshape(-1, 3), np.array(owner, int)


def lit(normals, rotations):
    """What of the light falls on faces that turn, on average."""
    turned = np.einsum('vij,nj->vni', C.turns(rotations[::100]), normals / np.linalg.norm(normals, axis=1, keepdims=True))
    return np.maximum(turned @ LIGHT, 0).mean(0)


def field(text, pictures):
    """(corners, colours, parts) of the rings and stars, and the parts' rotations."""
    shapes = {STARS: dots(pictures[STARS]), **{n: [(s, c) for s, c in C.cells(pictures[n])] for n in (RULER, NUMBERS, STRIPES)}}
    corners, colours, parts = [], [], []
    listed, moves = frames(text)
    for part, (name, place, c, normals, uv, material) in enumerate(listed):
        c = c @ place[:3, :3] + place[3, :3]
        light = lit(normals, moves[name])
        for m in np.unique(material):
            own = material == m
            if MATERIALS[m] is None:
                made = c[own], np.full((own.sum(), 3), PLAIN), np.arange(own.sum())
            else:
                made = patterned(c[own], uv[own], shapes[MATERIALS[m]])
            corners.append(made[0])
            colours.append(made[1] * light[own][made[2]][:, None])
            parts.append(np.full(len(made[0]), part))
    return np.concatenate(corners), np.concatenate(colours), np.concatenate(parts), [moves[name] for name, *_ in listed]


MATERIALS = STARS, None, RULER, STRIPES, NUMBERS        # as the meshes number them; None: the plain one


def body():
    """The corners and faces of a regular body of twenty faces."""
    g = (1 + 5 ** .5) / 2
    corners = np.array([p for a in (1, -1) for b in (g, -g) for p in ((0, b, a), (a, 0, b), (b, a, 0))]) / (1 + g * g) ** .5
    near = np.linalg.norm(corners[:, None] - corners[None], axis=2) < 1.1
    faces = [(a, b, c) for a in range(12) for b in range(a) for c in range(b) if near[a, b] and near[b, c] and near[a, c]]
    return corners, np.array([f if np.linalg.det(corners[list(f)]) > 0 else f[::-1] for f in faces])


def gem(size, image, column):
    """(corners, colours) of a gem's dark faces, then of their bright edges, coloured by how high they are; the faces' normals; their greys."""
    points, faces = body()
    inner, edges, colours = [], [], []
    for face in points[faces]:
        middle = face.mean(0)
        small = face + (middle - face) * FRAME * 2
        inner.append(small)
        for k in range(3):
            a, b, c, d = face[k], face[(k + 1) % 3], small[k], small[(k + 1) % 3]
            for n in range(STEPS):
                p, q, r, s = (x + (y - x) * t for t, (x, y) in ((n / STEPS, (a, b)), ((n + 1) / STEPS, (a, b)), (n / STEPS, (c, d)), ((n + 1) / STEPS, (c, d))))
                high = np.mean([p, q, r, s], 0)[1]
                edges += [(p, q, r), (r, q, s)]
                colours += [image[int((HIGHEST - high) / (2 * HIGHEST) * 255), column]] * 2
    return np.array(inner) * size, np.array(edges) * size, np.array(colours, float)


def cameras():
    """Its matrices, from low to high."""
    out = []
    for n in range(TILTS + 1):
        eye = np.array(EYE) + (0, TILT * n / TILTS, 0)
        ahead = AT - eye
        ahead /= np.linalg.norm(ahead)
        right = np.cross((0, 1, 0), ahead)
        right /= np.linalg.norm(right)
        up = np.cross(ahead, right)
        lens = C.HEIGHT / 2 / np.tan(np.radians(C.VIEW / 2))
        rows = np.stack([16 * (lens * C.WIDE * right + (C.ORIGIN[0] + C.WIDTH / 2) * ahead), 16 * (-lens * up + (C.ORIGIN[1] + C.HEIGHT / 2) * ahead), ahead])
        out.append(np.column_stack([rows, -rows @ eye]))
    return np.array(out)


def visible(corners, parts, rotations, ways):
    """Which triangles are on the screen in each set's time, large enough to be seen, wherever the camera is."""
    out, sizes = [], np.array((C.WIDTH, C.HEIGHT)) * 16
    for at in range(0, len(rotations[0]) - 1, SPAN):
        most = np.zeros(len(corners))
        for view in range(at, at + SPAN + 1, SAMPLE):
            turned = np.stack([C.turns(r[view:view + 1])[0] for r in rotations])[parts]
            points = np.einsum('nij,nkj->nki', turned, corners)
            for way in ways[::2]:
                p = points @ way[:, :3].T + way[:, 3]
                near = np.maximum(p[..., 2], C.NEAR)
                xy = p[..., :2] / near[..., None] - np.array(C.ORIGIN) * 16
                there = (p[..., 2] > C.NEAR).any(1) & (xy.max(1) > 0).all(1) & (xy.min(1) < sizes).all(1)
                a, b = xy[:, 1] - xy[:, 0], xy[:, 2] - xy[:, 0]
                most = np.maximum(most, there * np.abs(a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]) / 512)
        out.append(most > SMALL)
    return np.array(out)


def model(folder):
    import struct
    pictures = [C.picture(folder / ('%d.gcz' % n)) for n in range(6)]
    text = C.unpacked(folder / 'boss_filed.xz').decode('latin1').replace('\r', '')
    corners, colours, parts, rotations = field(text, pictures)
    rotations = [r[::C.RATE] for r in rotations]
    ways = cameras()
    shown = visible(corners, parts, rotations, ways)
    used = shown.any(0) & (colours.max(1) * OPACITY > DARK)
    corners, colours, parts, shown = corners[used], colours[used] * OPACITY, parts[used], shown[:, used]

    fields, solid, tints, owners = len(rotations), [], [], []
    points, faces = body()
    normals = points[faces].sum(1)
    normals /= np.linalg.norm(normals, axis=1, keepdims=True)
    high = (HIGHEST - points[faces].mean(1)[:, 1]) / (2 * HIGHEST)
    greys = pictures[SIDES][(high * 255).astype(int), 0].astype(float)[:, 0]
    for n in range(GEMS):
        red = n == GEMS - 1
        inner, edges, bright = gem(BIG if red else SIZE, pictures[LINES], 200 if red else 40)
        solid += [inner, edges]
        tints += [np.arange(20) + 20 * red, bright]
        owners += [np.full(20 + len(edges), fields + n)]
    count = sum(map(len, solid))
    more = -count % 32                                  # the see-through ones begin with a word of the sets
    solid.append(np.repeat(solid[-1][-1:], more, 0))
    tints.append(np.repeat(tints[-1][-1:], more, 0))
    owners.append(np.full(more, fields + GEMS - 1))
    # the palette: the faces', which club.c lights, then all others
    bright = np.rint(np.concatenate([t for t in tints if t.ndim == 2] + [colours])).clip(0, 255)
    palette, which = np.unique(np.rint(bright / 4) * 4, axis=0, return_inverse=True)
    which, numbers = iter(which.reshape(-1) + 40), []
    for t in tints:
        numbers.append(t if t.ndim == 1 else np.fromiter(which, int, len(t)))
    numbers.append(np.fromiter(which, int, len(colours)))
    palette = np.column_stack([np.concatenate([np.zeros((40, 3)), palette.clip(0, 255)]), np.full(40 + len(palette), 128)])

    every, owner = np.concatenate([*solid, corners]), np.concatenate([*owners, parts])
    points, triangles = C.together(np.column_stack([owner.repeat(3), every.reshape(-1, 3).round(4)]))
    still = np.tile((1., 0, 0, 0), (len(rotations[0]), 1))
    kept = C.turning([*rotations] + [still] * GEMS, ways)[0]
    shown = np.concatenate([np.ones((len(shown), count + more), bool), shown], 1)
    wave = np.sin(np.arange(257) * 2 * np.pi / 256)
    gems = struct.pack('<257f', *wave) + struct.pack('<4f', *MIDDLE, AROUND) + (normals / 3 ** .5).astype('<f4').tobytes() + greys.astype('<f4').tobytes()
    colour, first = np.concatenate(numbers) + C.PART * owner, count + more
    quads, colours, seen = C.paired(triangles[first:], colour[first:], shown[:, first:])
    quads = np.concatenate([triangles[:first][:, [0, 1, 2, 2]], quads])
    shown = np.concatenate([shown[:, :first], seen], 1)
    return C.written(MAGIC, points, quads, palette, np.append(colour[:first], colours), shown, kept, len(rotations[0]) - 1, SPAN, C.NEAR,
                     C.ANY_DEPTH, fields + GEMS, 1, (count + more) // 32, gems)


def container(native, folder):
    return C.container(native, model(folder))
