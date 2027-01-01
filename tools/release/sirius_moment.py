"""One moment of an arcade animation as a picture: every layer where it is then, its lights added as the arcade adds them."""
from native_anim import ANIMATION, SPRITE

SIZE = 640, 480


def at(keys, t, rest):
    """What the keys say for frame t, between two of them in a straight line; rest: without keys."""
    if not keys:
        return rest
    if t <= keys[0][0]:
        return keys[0][1:]
    for (was, *a), (then, *b) in zip(keys, keys[1:]):
        if t < then:
            return tuple(p + (q - p) * (t - was) / (then - was) for p, q in zip(a, b))
    return keys[-1][1:]


def light(keys, t):
    """(how much of what is behind stays, how much of the layer is added), None for one that just covers it."""
    if not keys:
        return None
    signed = [(when, v >> 8 & 255, (v & 255) - (v & 128) * 2) for when, v in keys]
    return tuple(v / 100 for v in at(signed, t, None))


def moment(arcade, name, t, without=()):
    """arcade: a folder's Arcade; without: names of what is left out."""
    import numpy as np
    from PIL import Image
    canvas = np.zeros((SIZE[1], SIZE[0], 3))
    names = {id(a): n for n, a in arcade.animations.items()}

    def draw(animation, t, place, around):
        for r in reversed(animation.records):
            label = arcade.named(r) if r.kind == SPRITE else names.get(id(r.what)) if r.kind == ANIMATION else None
            if not r.start <= t < r.end or label is None or label in without:
                continue
            (x, y), (wide, high) = at(r.keys[0], t, (0, 0))[:2], at(r.keys[1], t, (100, 100))[:2]
            turn = np.radians(at(r.keys[3], t, (0,))[0])
            c, s = np.cos(turn), np.sin(turn)
            own = place @ [[c * wide / 100, -s * high / 100, x], [s * wide / 100, c * high / 100, y], [0, 0, 1]] @ [[1, 0, -r.pivot[0]], [0, 1, -r.pivot[1]], [0, 0, 1]]
            mix = light(r.keys[2], t)
            if around:
                mix = (max(mix[0], around[0]), mix[1] * around[1]) if mix else around
            if r.kind == ANIMATION:
                draw(r.what, t - r.start, own, mix)
            elif abs(np.linalg.det(own)) > 1e-6:
                image = arcade.image(label).convert('RGBA').transform(SIZE, Image.Transform.AFFINE, tuple(np.linalg.inv(own)[:2].ravel()), Image.Resampling.BILINEAR)
                pixels = np.asarray(image).astype(float)
                colours, alpha = pixels[:, :, :3], pixels[:, :, 3:] / 255
                keep, add = mix or (0, 1)
                canvas[:] = np.clip(canvas * (1 - alpha * (1 - keep)) + colours * alpha * add, 0, 255)
    draw(arcade.animations[name], t, np.eye(3), None)
    return Image.fromarray(canvas.round().astype(np.uint8)).convert('RGBA')
