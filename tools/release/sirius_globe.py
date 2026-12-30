"""The star globe behind the SIRIUS arcade's mode select (graph_data/model/mode_bg) for the PS2: container 460's model for the
runtime's club.c. A sphere of thin rings with wide ones around it, seventeen parts that each turn on their own; a triangle
is cut where its picture's colour changes. Needs numba.
"""
import re

import numpy as np

import sirius_club as C

FOLDER, CONTAINER = 'model/mode_bg', 460
CAMERA = 'Camera_1'                                     # its other one stands still
SPAN, STEP, SMALL = 10, 8, 5                             # views to a set of visible triangles, to a matrix of the camera; pixels
PLAIN = 44                                              # how far a triangle's colours may be apart
ROUND = '02_disks'                                      # the picture whose colours go outwards
SHADES = 8                                              # steps of the colours
DIM, OPACITY = (.74, .95, 1), .26                      # pale lines over the backdrop and its dark band, as in the arcade


def meshes(text):
    """[(name, corners, normals, uv, the triangles' materials)]"""
    starts = [m.start() for m in re.finditer(r'(?m)^ +Frame \w*Layer\d+', text)]
    out = []
    for at, end in zip(starts, starts[1:] + [text.index('AnimationSet')]):
        part = text[at:end]
        section = lambda name, stop='}': C.numbers(part[part.index('{', part.index(name)) + 1:part.index(stop, part.index(name))])
        v = section(' Mesh ', 'MeshNormals')
        n = int(v[0])
        points, faces = v[1:1 + 3 * n].reshape(-1, 3), int(v[1 + 3 * n])
        triangles, owner = C.fan(v[2 + 3 * n:], faces)
        v = section('MeshNormals')
        normals = v[1:1 + 3 * int(v[0])].reshape(-1, 3)[C.fan(v[2 + 3 * int(v[0]):], faces)[0]]
        uv = section('MeshTextureCoords')[1:1 + 2 * n].reshape(-1, 2)
        material = section('MeshMaterialList').astype(int)[2:2 + faces][owner]
        out.append((re.search(r'Layer\d+', part)[0], points[triangles], normals, uv[triangles], material))
    return out


def pictures_of(text, count):
    """The names of the first materials' pictures."""
    names = re.findall(r'\{ (\w+) \}', text[text.index('MeshMaterialList'):])[:count]
    return [re.search(r'"(\w+)\.bmp"', text[text.index('Material %s ' % m):])[1] for m in names]


def movements(text):
    """{part or camera: (its rotations, its places)}, one a view."""
    out = {}
    for animation in re.split(r'\n\s*(?=Animation Animation\d)', text[text.index('Animation Animation0'):]):
        keys = animation.split('AnimationKey')
        read = lambda k: np.array([C.numbers(line)[2:] for line in keys[k].split('\n') if re.match(r'\s+\d+;[34];', line)])
        out[re.search(r'\{ \w*?(Layer\d+|[Cc]amera_\w+) \}', animation)[1]] = read(1), read(3)
    return out


def bands(profile):
    """Where a row of colours is cut so that one colour will do between two cuts: [(from, to, colour)]."""
    out, at = [], 0
    for n in range(1, len(profile) + 1):
        if n == len(profile) or np.ptp(profile[at:n + 1].astype(int), 0).max() > PLAIN:
            out.append((at, n, profile[at:n].mean(0)))
            at = n
    return out


def sliced(corners, along, low, high):
    """The part of a triangle where `along`, a number at each corner, is from low to high, as triangles."""
    poly = [np.append(c, a) for c, a in zip(corners, along)]
    for sign, limit in (1, low), (-1, high):
        out = []
        for p, q in zip(poly, poly[1:] + poly[:1]):
            a, b = sign * (p[3] - limit), sign * (q[3] - limit)
            if a >= 0:
                out.append(p)
            if (a > 0 > b) or (a < 0 < b):
                out.append(p + (q - p) * a / (a - b))
        poly = out
        if len(poly) < 3:
            return []
    return [np.array([poly[0][:3], poly[k][:3], poly[k + 1][:3]]) for k in range(1, len(poly) - 1)]


def painted(corners, uv, image, outward):
    """A picture's triangles, each of one colour: (corners, colours). Where its colours go from the middle outwards the
    triangles are wide and cut into bands, elsewhere they are narrow."""
    out, colours = [], []
    if not outward:
        grid = np.array([(a, b, 5 - a - b) for a in range(6) for b in range(6 - a)]) / 5 * .94 + .02
        at = np.floor(grid @ uv * 256).astype(int) & 255
        out, colours = corners, image[at[:, :, 1], at[:, :, 0]].mean(1)
    else:
        rings = bands(image[128, 128:])
        for c, q in zip(corners, uv):
            along = np.minimum(np.hypot(*(q - .5).T) * 256, 128)
            for low, high, colour in rings:
                pieces = sliced(c, along, low, high)
                out += pieces
                colours += [colour] * len(pieces)
    return np.array(out), (np.rint(np.array(colours) * DIM / SHADES) * SHADES).clip(0, 255).astype(np.uint8)


def gathered(folder):
    """The triangles, their colours, the part each is of, the parts' rotations and the camera, a view each."""
    order = re.findall(r'(\w+)\.bmp *=', C.unpacked(next(folder.glob('*.inz'))).decode('latin1'))
    text = C.unpacked(next(folder.glob('*.xz'))).decode('latin1').replace('\r', '')
    parts = meshes(text)
    pictures = pictures_of(text, max(m.max() for *_, m in parts) + 1)
    images = {name: C.picture(folder / ('%d.gcz' % order.index(name))) for name in set(pictures)}
    moves = movements(text)
    corners, colours, part, rotations = [], [], [], []
    for n, (name, c, _, uv, material) in enumerate(parts):
        for m in np.unique(material):
            made = painted(c[material == m], uv[material == m], images[pictures[m]], pictures[m] == ROUND)
            corners.append(made[0])
            colours.append(made[1])
            part.append(np.full(len(made[0]), n))
        rotations.append(moves[name][0][::C.RATE])
    return np.concatenate(corners), np.concatenate(colours), np.concatenate(part), rotations, C.views(*(m[::C.RATE] for m in moves[CAMERA]), np.array([(1., 0, 0, 0)]), C.WIDE)


def picture(folder, view=0):
    """The globe as it stands in a view, light on black."""
    from PIL import Image, ImageDraw
    corners, colours, part, rotations, camera = gathered(folder)
    turned = np.stack([C.turns(r[view:view + 1])[0] for r in rotations])[part]
    points = np.einsum('nij,nkj->nki', turned, corners) @ camera[view][:, :3].T + camera[view][:, 3]
    depth = points[..., 2]
    shown = np.flatnonzero((depth > C.NEAR).all(1))
    places = (points[..., :2] / depth[..., None] / 16 - C.ORIGIN) * 2
    out = Image.new('RGB', (C.WIDTH * 2, C.HEIGHT * 2))
    draw = ImageDraw.Draw(out)
    for n in shown[np.argsort(-depth[shown].mean(1))]:
        draw.polygon([tuple(p) for p in places[n]], fill=tuple(int(v) for v in colours[n]))
    return out.resize((C.WIDTH, C.HEIGHT), Image.LANCZOS)


def model(folder):
    corners, colours, part, rotations, camera = gathered(folder)
    return C.packed(corners, colours, np.zeros(len(corners), bool), (camera, rotations), SPAN, C.NEAR,
                    part, STEP, C.DEPTH_ONLY, SMALL, OPACITY)
