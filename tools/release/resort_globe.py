"""The island in the sea behind the Resort Anthem arcade's mode select (graph_data/model/mode_bg) for the PS2: container 460's
model for the runtime's club.c, with its two sheets of pictures.

As in the arcade the camera stands still and the island, two layers of sea with a rainbow and three of clouds turn, 2000 views
of 60 a second to the loop. The island is made of triangles with a colour at each corner, which club.c lights as they turn; the
sea, the rainbow and the clouds are pictures whose light is added to what is there. Needs numba.
"""
import re
import struct
from types import SimpleNamespace

import numpy as np

import sirius_club as C
import sirius_globe as G

FOLDER, CONTAINER = G.FOLDER, G.CONTAINER
MAGIC = b'CLB8'
CAMERA = 'camera_mode'
SPAN, NEAR = 25, .25                                    # views to a set of visible triangles; nothing on the screen is nearer
LIGHT = np.array((1, 1, -1)) / 3 ** .5                  # to where the arcade's one light is; what looks away from it is black
KEY = 0, 255, 0                                         # the arcade does not draw this colour of its pictures
# the longest side of the island's triangles, by their picture, and at the picture's edge; its houses, rocks and ships are small enough
LAND = 'island_tex01', 'island_tex02', 'island_tex03', 'island_tex04'
SIDES = {**dict.fromkeys(LAND, .065), 'sea_side': .12}
EDGES = {**dict.fromkeys(LAND, .03), 'sea_side': .05}
WHOLE = 9                                               # a side of a triangle that is not cut
AROUND = .3                                             # how far from a corner, of the way to the middle, its colour is taken
SMALL = 3                                               # pixels: a side of a rock that never has more is left out
SHADES = 768                                            # colours with a direction
SHEET = 256
REPEATED, ONCE = 128, 5                                 # the sea's side in its sheet; CLAMP for what is there once
# {picture: (sheet, its place there, what of it has light, its size there)}
SEA = {'island_sea%d' % (n + 1): (0, (REPEATED * n, 0), (0, 0, 256, 256), (REPEATED, REPEATED)) for n in range(2)}
PLACES = {**SEA, 'rainbow': (0, (0, REPEATED + 1), (6, 149, 250, 256), (244, 107)), 'cloud1': (1, (0, 0), (15, 35, 236, 232), (158, 140)),
          'cloud2': (1, (160, 0), (16, 126, 203, 237), (96, 57)), 'cloud3': (1, (0, 142), (26, 59, 235, 220), (148, 114))}
PICTURE, SMOOTH = 272, 8                                # bytes of the list a picture may take, and a triangle more than one of a single colour
UNCUT = 400 * 40                                        # of the list, for triangles cut at the edges: here none are


def materials(text):
    """[(picture, the light it has of its own)] of a file."""
    return [(name, C.numbers(own)[0]) for own, name in re.findall(r'Material \{\n(?:.*\n){3}(.*)\n\s*TextureFilename \{\n\s*"(\w+)\.bmp"', text[text.index('MeshMaterialList'):])]


def layers(folder, name):
    """[(corners, normals, uv, each triangle's picture and own light, rotations)] of a file, and the movements."""
    text = C.unpacked(folder / (name + '.xz')).decode('latin1').replace('\r', '')
    moves, listed, out = G.movements(text), materials(text), []
    for layer, corners, normals, uv, material in G.meshes(text):
        turned, place = (m[::C.RATE] for m in moves[layer])
        if np.ptp(place, 0).any() or place[0, [0, 2]].any() or turned[:, [1, 3]].any():
            raise ValueError('the 3D background moves in an unknown way')
        out.append((corners + place[0], normals, uv, [listed[m] for m in material], turned))
    return out, moves


def grouped(values, most):
    """The group of every row, at most so many: the widest one is cut in two until there are enough."""
    groups = [np.arange(len(values))]
    spread = lambda g: values[g].var(0) * len(g)
    wide = [spread(groups[0])]
    while len(groups) < most and max(w.max() for w in wide) > 1e-9:
        n = max(range(len(groups)), key=lambda k: wide[k].max())
        along = values[groups[n]][:, wide[n].argmax()]
        above = along > along.mean()
        groups.append(groups[n][above])
        groups[n] = groups[n][~above]
        wide[n] = spread(groups[n])
        wide.append(spread(groups[-1]))
    out = np.empty(len(values), int)
    for n, g in enumerate(groups):
        out[g] = n
    return out


def found(images, names, material, uv):
    """The colours of a picture at places in it, and which of them the arcade draws."""
    at = np.floor(uv * SHEET).astype(int) & SHEET - 1
    colours = np.stack([images[n] for n in names])[material.reshape(-1, *[1] * (uv.ndim - 2)), at[..., 1], at[..., 0]].astype(float)
    return colours, (colours != KEY).any(-1)


def averaged(colours, there):
    return (colours * there[..., None]).sum(-2) / np.maximum(there.sum(-1), 1)[..., None]


def island(layer, images):
    """(corners, colours, normals, whether rock) of the island's triangles, a colour and a normal at each corner."""
    corners, normals, uv, listed, _ = layer
    names = sorted({name for name, _ in listed})
    grid = np.array([(a, b, 7 - a - b) for a in range(8) for b in range(8 - a)]) / 7 * .9 + .1 / 3
    cut = lambda corners, more, material, sides: C.halved(SimpleNamespace(corners=corners, uv=more, material=material, names=names), {**dict.fromkeys(names, WHOLE), **sides})
    drawn = lambda more, material: found(images, names, material, grid @ more[..., :2])[1].mean(1)
    corners, more, material = cut(corners, np.dstack([uv, normals]), np.array([names.index(name) for name, _ in listed]), SIDES)
    share = drawn(more, material)
    edge = (share > 0) & (share < 1)
    finer = cut(corners[edge], more[edge], material[edge], EDGES)
    corners, more, material = (np.concatenate([a[~edge], b]) for a, b in zip((corners, more, material), finer))
    kept = drawn(more, material) > .5
    corners, more, material = corners[kept], more[kept], material[kept]
    uv, land = more[..., :2], np.isin(names, list(SIDES))[material]
    near = np.eye(3)[:, None] * (1 - AROUND) + grid * AROUND        # places around each corner
    colours, there = found(images, names, material, np.einsum('kgc,ncu->nkgu', near, uv))
    plain = averaged(*found(images, names, material, grid @ uv))[:, None]
    colours = np.where(there.any(-1)[..., None], averaged(colours, there), plain)
    _, spot = np.unique(corners[land].reshape(-1, 3).round(5), axis=0, return_inverse=True)
    spot = spot.reshape(-1)                             # triangles that meet have one colour there
    colours[land] = np.stack([(np.bincount(spot, c) / np.bincount(spot))[spot] for c in colours[land].reshape(-1, 3).T], -1).reshape(-1, 3, 3)
    return corners, np.where(land[:, None, None], colours, plain), more[..., 2:], material == names.index('rock')


def shaded(colours, normals):
    """The shades of corners, (colour, normal) each, and which each corner has: those that look alike in any light share one."""
    which = grouped(np.column_stack([colours / 255 * .6, normals * colours.mean(1)[:, None] / 255]), SHADES)
    count = np.bincount(which)
    return [np.column_stack([np.bincount(which, v) / count for v in values.T]) for values in (colours, normals)], which


def added(layer, part):
    """The pictures of a layer of sea or clouds as club.c has them. Its triangles are pairs, each with one picture."""
    corners, normals, uv, listed, _ = layer
    out = []
    for n in range(0, len(corners), 2):
        name, own = listed[n]
        sheet, at, crop, size = PLACES[name]
        low, high, clamp = np.array(crop[:2]) / 256, np.array(crop[2:]) / 256, ONCE
        if name in SEA:                                 # REGION_REPEAT: this part of the sheet, over and over
            low, high = uv[n:n + 2].min((0, 1)), uv[n:n + 2].max((0, 1))
            clamp = 15 | REPEATED - 1 << 4 | at[0] << 14 | REPEATED - 1 << 24 | at[1] << 34
            at = 0, 0
        plane = np.linalg.solve(np.column_stack([uv[n], np.ones(3)]), corners[n])
        for u, v in ((low[0], low[1]), (high[0], low[1]), (high[0], high[1]), (low[0], high[1])):
            place = [(a + (w * 256 - c) * s / (d - c)) / SHEET for a, w, c, d, s in zip(at, (u, v), crop, crop[2:], size)]
            out.append(struct.pack('<5f', *np.array((u, v, 1)) @ plane, *place))
        light = round(128 * min(1, own + max(0, normals[n, 0] @ LIGHT)))
        out.append(struct.pack('<4IQ', part, light * 0x10101 | 0x80000000, CONTAINER << 16 | sheet, 0, clamp))
    return out


def sheets(folder):
    """The two sheets of pictures, packed."""
    from PIL import Image
    from native_anim import packed_sheet
    images, out = pictures(folder), []
    for n in range(2):                                  # the sea's sides fit each other: nothing from beyond them
        named = [(at, Image.fromarray(images[name]).convert('RGBA').crop(crop).resize(size, Image.BOX if name in SEA else Image.LANCZOS))
                 for name, (sheet, at, crop, size) in PLACES.items() if sheet == n]
        out.append(packed_sheet((SHEET, SHEET), *zip(*named))[1])
    return out


def pictures(folder):
    """{name: 256 x 256 colours}"""
    order = re.findall(r'(\w+)\.bmp *=', C.unpacked(next(folder.glob('*.inz'))).decode('latin1'))
    return {name: C.picture(folder / ('%x.gcz' % n)) for n, name in enumerate(order)}


def model(folder):
    (ground,), moves = layers(folder, 'island')
    others = [layer for name in ('sea', 'cloud') for layer in layers(folder, name)[0]]
    corners, colours, normals, rock = island(ground, pictures(folder))
    still, frames = np.array([(1., 0, 0, 0)]), len(ground[4]) - 1
    camera = C.views(*(m[::C.RATE] for m in moves[CAMERA]), still, C.WIDE)
    if np.ptp(camera, 0).any():
        raise ValueError('the camera of the 3D background moves')
    ways, rotations = C.turning([layer[4] for layer in [ground, *others]], camera[::frames])

    owned = np.column_stack([np.zeros(3 * len(corners)), corners.reshape(-1, 3).round(6)])
    kept, shown = C.visible(owned, np.zeros(len(corners), bool), np.zeros(len(corners), int), C.turned(camera, rotations[:1])[:-1], SPAN, NEAR,
                            np.where(rock, SMALL, 0))
    (colours, normals), which = shaded(*(values[kept].reshape(-1, 3) for values in (colours, normals)))
    points, triangles = C.together(np.column_stack([which, owned.reshape(-1, 3, 4)[kept].reshape(-1, 4)[:, 1:]]))
    shades = np.zeros(len(colours), [('normal', '<f4', 3), ('colour', 'u1', 4)])
    shades['normal'], shades['colour'][:, :3] = normals, np.rint(colours)
    seen = [picture for n, layer in enumerate(others) for picture in added(layer, 1 + n)]
    count = len(seen) // 5                              # four corners and the rest
    more = struct.pack('<3f3I', *np.linalg.solve(camera[0][:, :3].T, LIGHT), len(shades), count, 0) + shades.tobytes() + b''.join(seen) + \
        points[:, 0].astype('<u2').tobytes()
    points[:, 0] = 0                                    # all of them the island's, in the order they have
    return C.written(MAGIC, points, np.column_stack([triangles, triangles[:, 2]]), np.zeros((len(shades), 4)), np.zeros(len(kept), int), shown, ways, frames, SPAN, NEAR,
                     C.ANY_DEPTH, 1 + len(others), frames, 0, more, SMOOTH * int(shown.sum(1).max()) + PICTURE * count + 256 - UNCUT)


def container(native, folder):
    """EMPRESS's container 460 with this for its only model, and for its two sheets."""
    return C.container(native, model(folder), sheets(folder))
