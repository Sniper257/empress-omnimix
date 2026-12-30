"""The S of the SIRIUS arcade's song select as the PS2 icon of SIRIUS PS2's save file, upright and still (the PS2's browser cannot
turn only the one that is chosen): the arcade has 30 pictures of it turning, so its outline comes from the one that faces it, its
depth from the one seen edge-on."""
import struct

import numpy as np

FRONT, EDGE = '3D_BIG_MARK00', '3D_BIG_MARK07'          # facing it; a quarter turn on
FRAMES = 60                                             # of its one pose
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


def corners(path, out=CORNER):
    """The corners of a closed outline that stand out further than this."""
    def between(a, b):
        part = path[a:b + 1]
        way = part[-1] - part[0]
        far = np.abs(way[0] * (part[:, 1] - part[0, 1]) - way[1] * (part[:, 0] - part[0, 0])) / max(np.hypot(*way), 1e-9)
        k = int(far.argmax())
        return between(a, a + k) + between(a + k, b) if far[k] > out else [a]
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
            raise ValueError('unknown outline of the save file\'s icon')
        out.append((a, b, c))
        left.remove(b)
    return out + [tuple(left)]


def depth(edge):
    """Half of its thickness, in the picture's pixels."""
    side = np.argwhere(np.asarray(edge)[:, :, 3] > LINE)[:, ::-1].astype(float)
    _, ways = np.linalg.eigh(np.cov((side - side.mean(0)).T))
    across = (side - side.mean(0)) @ ways[:, 0]
    return np.percentile(np.abs(across), 90) * 1.1


def solid(shapes, deep):
    """(corners, uv, normals, place of its face in the texture) of the triangles of flat shapes made solid, in pixels around their
    middle; x right, y down, z away."""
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
    return np.array(points), np.array(uv, float), np.array(normals), (low, scale)


def face(front, place):
    """The arcade's picture where the texture has the face."""
    from PIL import Image
    low, scale = place
    out = front.transform((TEXTURE, TEXTURE - STRIP), Image.AFFINE, (1 / scale, 0, low[0] - 1 - 1 / scale, 0, 1 / scale, low[1] - 1 - 1 / scale), Image.BILINEAR)
    return np.asarray(out).astype(float)


def picture(front, place):
    """Its face, the arcade's light over steel, and below that what its sides show."""
    size, light = (TEXTURE, TEXTURE - STRIP), face(front, place)
    down = np.linspace(1.5, .8, size[1])[:, None, None]
    out = np.zeros((TEXTURE, TEXTURE, 3))
    out[:size[1]] = np.array(FACE) * down + light[:, :, :3] * light[:, :, 3:] / 255 * 1.3
    shine = np.abs(np.linspace(-1, 1, TEXTURE))[None, :, None]
    out[size[1]:] = np.array(FACE) * 1.2 + (np.array(LIGHT) - np.array(FACE)) * (1 - shine) ** 2 * np.linspace(.4, 1, STRIP)[:, None, None]
    return out.clip(0, 255).astype(np.uint8)


def icon(arcade):
    """The .ico file from the arcade's song select (sirius_menus.Arcade)."""
    front = arcade.image(FRONT)
    *body, place = solid([corners(p) for p in outlines(filled(front))], depth(arcade.image(EDGE)))
    return packed(*body, picture(front, place))


def packed(points, uv, normals, texture):
    """The .ico file of a solid that stands still."""
    scale = TALL / np.ptp(points[:, 1])
    points = points * scale + (0, MIDDLE, 0)
    body = struct.pack('<4Ii', 0x10000, 1, 7, 0x3f800000, len(points))
    fixed = lambda v: struct.pack('<4h', *np.rint(np.asarray(v) * UNIT).astype(int), 0)
    for n in range(len(points)):
        body += fixed(points[n]) + fixed(normals[n])
        body += struct.pack('<2h4B', *np.rint(uv[n] / TEXTURE * UNIT).astype(int), 128, 128, 128, 255)
    body += struct.pack('<IIfII', 1, FRAMES, 1, 0, 1) + struct.pack('<2I4f', 0, 2, 0, 1, FRAMES, 1)
    p = texture.astype('<u2') >> 3
    body += (p[:, :, 0] | p[:, :, 1] << 5 | p[:, :, 2] << 10 | 0x8000).astype('<u2').tobytes()
    if len(body) > MOST:
        raise ValueError('the icon of the save file is too large: %d bytes' % len(body))
    return body
