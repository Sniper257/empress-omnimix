"""The spinning S of the SIRIUS arcade's song select as the PS2 icon of SIRIUS PS2's save file: the arcade has 30 pictures of
it, so its outline comes from the one that faces it, its depth and the axis it turns on from the one seen edge-on."""
import struct

import numpy as np

FRONT, EDGE = '3D_BIG_MARK00', '3D_BIG_MARK07'          # facing it; a quarter turn on
SHAPES, STEP = 8, 24                                    # the turn's poses and the frames between two of them
UNIT, TALL, MIDDLE = 4096, 4.4, -2.4                    # the PS2's; the S's height and where its middle is, up being minus
LINE, CORNER = 24, 2.2                                  # the outline's opacity from which it is a line; px: how far a corner stands out
TEXTURE, STRIP = 128, 16                                # the last rows: the sides' picture
FACE, LIGHT = (58, 78, 92), (236, 246, 255)
MOST = 0xffff                                           # bytes: what the launcher can give the game


def filled(image):
    """Where the S is: what the outside does not reach over its outline."""
    line = np.pad(np.asarray(image)[:, :, 3] > LINE, 1)
    outside = np.zeros_like(line)
    outside[0, 0] = True
    while True:
        grown = outside.copy()
        grown[1:] |= outside[:-1]
        grown[:-1] |= outside[1:]
        grown[:, 1:] |= outside[:, :-1]
        grown[:, :-1] |= outside[:, 1:]
        grown &= ~line
        if (grown == outside).all():
            return ~outside
        outside = grown


def outlines(mask, least=60):
    """The edges of its parts along the pixels, clockwise as seen."""
    steps, at = {}, np.argwhere(mask)
    for y, x in at:
        for inside, start, end in (((y - 1, x), (x, y), (x + 1, y)), ((y, x + 1), (x + 1, y), (x + 1, y + 1)),
                                   ((y + 1, x), (x + 1, y + 1), (x, y + 1)), ((y, x - 1), (x, y + 1), (x, y))):
            if not mask[inside]:
                steps.setdefault(start, []).append(end)
    out = []
    while steps:
        start = next(iter(steps))
        path = [start]
        while path[-1] in steps:
            ends = steps[path[-1]]
            end = ends.pop()
            if not ends:
                del steps[path[-1]]
            path.append(end)
        if len(path) > least:
            out.append(np.array(path[:-1], float))
    return out


def corners(path):
    """The corners of a closed outline."""
    def between(a, b):
        part = path[a:b + 1]
        way = part[-1] - part[0]
        far = np.abs(way[0] * (part[:, 1] - part[0, 1]) - way[1] * (part[:, 0] - part[0, 0])) / max(np.hypot(*way), 1e-9)
        k = int(far.argmax())
        return between(a, a + k) + between(a + k, b) if far[k] > CORNER else [a]
    path = np.roll(path, -int(((path - path.mean(0)) ** 2).sum(1).argmax()), 0)
    half = int(((path - path[0]) ** 2).sum(1).argmax())
    path = np.vstack([path, path[:1]])
    return path[between(0, half) + between(half, len(path) - 1)]


def triangles(shape):
    """A polygon's, by cutting its ears off."""
    turn = lambda a, b, c: (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    left, out = list(range(len(shape))), []
    while len(left) > 3:
        for k, b in enumerate(left):
            a, c = left[k - 1], left[(k + 1) % len(left)]
            if turn(*shape[[a, b, c]]) > 0 and not any(min(turn(shape[p], shape[q], shape[n]) for p, q in ((a, b), (b, c), (c, a))) >= 0
                                                       for n in left if n not in (a, b, c)):
                break
        else:
            raise ValueError('the S has an unknown outline')
        out.append((a, b, c))
        left.remove(b)
    return out + [tuple(left)]


def solid(front, edge):
    """(corners, uv, normals, axis) of its triangles, in pixels around its middle; x right, y down, z away."""
    shapes = [corners(p) for p in outlines(filled(front))]
    side = np.argwhere(np.asarray(edge)[:, :, 3] > LINE)[:, ::-1].astype(float)
    values, ways = np.linalg.eigh(np.cov((side - side.mean(0)).T))
    axis = np.append(ways[:, 1], 0)
    across = (side - side.mean(0)) @ ways[:, 0]
    deep = np.percentile(np.abs(across), 90) * 1.1
    middle = (np.vstack(shapes).min(0) + np.vstack(shapes).max(0)) / 2
    scale = (TEXTURE - STRIP - 2) / np.ptp(np.vstack(shapes), 0).max()
    points, uv, normals = [], [], []
    low = np.vstack(shapes).min(0)
    for shape in shapes:
        flat = shape - middle
        for t in triangles(shape):
            for z, order in ((-deep, t), (deep, t[::-1])):
                points += [(*flat[n], z) for n in order]
                uv += [(shape[n] - low) * scale + 1 for n in order]
                normals += [(0, 0, np.sign(z))] * 3
        for a, b, p, q in zip(flat, np.roll(flat, -1, 0), range(len(flat)), range(1, len(flat) + 1)):
            way = b - a
            normal = np.array([way[1], -way[0], 0]) / np.hypot(*way)
            quad = [(*a, -deep), (*a, deep), (*b, deep), (*b, -deep)]
            place = [((p % 2) * 90 + 10, TEXTURE - 2), ((p % 2) * 90 + 10, TEXTURE - STRIP + 2),
                     ((p % 2) * 90 + 28, TEXTURE - STRIP + 2), ((p % 2) * 90 + 28, TEXTURE - 2)]
            for n in (0, 1, 2, 0, 2, 3):
                points.append(quad[n])
                uv.append(place[n])
                normals.append(normal)
    return np.array(points), np.array(uv, float), np.array(normals), axis, (low, scale)


def picture(front, place):
    """Its face, the arcade's light over steel, and below that what its sides show."""
    from PIL import Image
    low, scale = place
    size = TEXTURE, TEXTURE - STRIP
    light = front.transform(size, Image.AFFINE, (1 / scale, 0, low[0] - 1 - 1 / scale, 0, 1 / scale, low[1] - 1 - 1 / scale), Image.BILINEAR)
    light = np.asarray(light).astype(float)
    down = np.linspace(1.5, .8, size[1])[:, None, None]
    out = np.zeros((TEXTURE, TEXTURE, 3))
    out[:size[1]] = np.array(FACE) * down + light[:, :, :3] * light[:, :, 3:] / 255 * 1.3
    shine = np.abs(np.linspace(-1, 1, TEXTURE))[None, :, None]
    out[size[1]:] = np.array(FACE) * 1.2 + (np.array(LIGHT) - np.array(FACE)) * (1 - shine) ** 2 * np.linspace(.4, 1, STRIP)[:, None, None]
    return out.clip(0, 255).astype(np.uint8)


def turned(points, axis, angle):
    cos, sin = np.cos(angle), np.sin(angle)
    return points * cos + np.cross(axis, points) * sin + np.outer(points @ axis, axis) * (1 - cos)


def icon(arcade):
    """The .ico file from the arcade's song select (sirius_menus.Arcade)."""
    front, edge = arcade.image(FRONT), arcade.image(EDGE)
    points, uv, normals, axis, place = solid(front, edge)
    scale = TALL / np.ptp(points[:, 1])
    poses = [turned(points, axis, 2 * np.pi * k / SHAPES) * scale + (0, MIDDLE, 0) for k in range(SHAPES)]
    body = struct.pack('<4Ii', 0x10000, SHAPES, 7, 0x3f800000, len(points))
    fixed = lambda v: struct.pack('<4h', *np.rint(np.asarray(v) * UNIT).astype(int), 0)
    for n in range(len(points)):
        body += b''.join(fixed(pose[n]) for pose in poses) + fixed(normals[n])
        body += struct.pack('<2h4B', *np.rint(uv[n] / TEXTURE * UNIT).astype(int), 128, 128, 128, 255)
    frames = SHAPES * STEP
    body += struct.pack('<IIfII', 1, frames, 1, 0, SHAPES)
    for k in range(SHAPES):                                 # each pose is all there at its time and gone at its neighbours'
        keys = [(0, 1), (STEP, 0), (frames - STEP, 0), (frames, 1)] if not k else [(k * STEP + s * STEP, 1 - abs(s)) for s in (-1, 0, 1)]
        body += struct.pack('<2I', k, len(keys)) + b''.join(struct.pack('<2f', *key) for key in keys)
    p = picture(front, place).astype('<u2') >> 3
    body += (p[:, :, 0] | p[:, :, 1] << 5 | p[:, :, 2] << 10 | 0x8000).astype('<u2').tobytes()
    if len(body) > MOST:
        raise ValueError('the icon of the save file is too large: %d bytes' % len(body))
    return body
