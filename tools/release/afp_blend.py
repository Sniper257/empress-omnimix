"""bemaniutils' AFP compositing (bemani/format/afp/blend/blend.py) compiled with numba.

The same per-pixel arithmetic as its pure-Python renderer, without its C++ module (which needs a compiler):
install() swaps affine_composite and perspective_composite in bemani.format.afp.render for these. An HSL shift is
blend.py's too: after the mult/add colour, through colorsys's HLS, its sum wrapped and clamped as HSL.as_rgb does.
"""
import numpy as np
from numba import njit, prange
from PIL import Image

SUPPORTED = (0, 1, 2, 3, 8, 9, 13, 70, 256, 257)
AA_NONE, AA_UNSCALED_SSAA, AA_SSAA, AA_SSAA_OR_BILINEAR = 0, 1, 2, 3


@njit(cache=True)
def _clamp(v):
    v = np.rint(v)
    return 0 if v < 0 else 255 if v > 255 else int(v)


@njit(cache=True)
def _trunc(v):
    return int(np.rint(v * 1e5) / 1e5)            # Point.as_tuple: int(round(v, 5))


@njit(cache=True)
def _map(m, persp, x, y, out):
    """Canvas point -> texture point through the inverse matrix; False where a perspective point is behind."""
    tx = m[0] * x + m[3] * y + m[9]
    ty = m[1] * x + m[4] * y + m[10]
    if persp:
        tz = m[2] * x + m[5] * y + m[11]
        if tz <= 0.0:
            return False
        tx /= tz
        ty /= tz
    out[0] = tx
    out[1] = ty
    return True


@njit(cache=True)
def _hue(m1, m2, h):
    h = h % 1.0
    if h < 1.0 / 6.0:
        return m1 + (m2 - m1) * h * 6.0
    if h < 0.5:
        return m2
    if h < 2.0 / 3.0:
        return m1 + (m2 - m1) * (2.0 / 3.0 - h) * 6.0
    return m1


@njit(cache=True)
def _shift(rgb, hsl):
    """rgb (0..255, in place) shifted by hsl: colorsys.rgb_to_hls, + hsl, HSL.as_rgb."""
    r, g, b = rgb[0] / 255.0, rgb[1] / 255.0, rgb[2] / 255.0
    hi, lo = max(r, g, b), min(r, g, b)
    l = (hi + lo) / 2.0
    h = s = 0.0
    if hi != lo:
        span = hi - lo
        s = span / (hi + lo) if l <= 0.5 else span / (2.0 - hi - lo)
        rc, gc, bc = (hi - r) / span, (hi - g) / span, (hi - b) / span
        h = (bc - gc if r == hi else 2.0 + rc - bc if g == hi else 4.0 + gc - rc) / 6.0 % 1.0
    h += hsl[0]
    while h < 0.0:
        h += 1.0
    while h > 1.0:
        h -= 1.0
    s = min(max(s + hsl[1], 0.0), 1.0)
    l = min(max(l + hsl[2], 0.0), 1.0)
    if s == 0.0:
        rgb[0] = rgb[1] = rgb[2] = _clamp(l * 255)
        return
    m2 = l * (1.0 + s) if l <= 0.5 else l + s - l * s
    m1 = 2.0 * l - m2
    rgb[0] = _clamp(_hue(m1, m2, h + 1.0 / 3.0) * 255)
    rgb[1] = _clamp(_hue(m1, m2, h) * 255)
    rgb[2] = _clamp(_hue(m1, m2, h - 1.0 / 3.0) * 255)


@njit(cache=True)
def _blend(dst, s0, s1, s2, s3, add, mult, hsl, func, out):
    s0 = _clamp(s0 * mult[0] + 255 * add[0])
    s1 = _clamp(s1 * mult[1] + 255 * add[1])
    s2 = _clamp(s2 * mult[2] + 255 * add[2])
    s3 = _clamp(s3 * mult[3] + 255 * add[3])
    if hsl.shape[0]:
        out[0], out[1], out[2] = s0, s1, s2
        _shift(out, hsl)
        s0, s1, s2 = out[0], out[1], out[2]
    d0, d1, d2, d3 = dst[0], dst[1], dst[2], dst[3]
    if func == 3:
        sa = s3 / 255.0
        out[0] = _clamp(255 * ((d0 / 255.0) * (s0 / 255.0) * sa) + d0 * (1.0 - sa))
        out[1] = _clamp(255 * ((d1 / 255.0) * (s1 / 255.0) * sa) + d1 * (1.0 - sa))
        out[2] = _clamp(255 * ((d2 / 255.0) * (s2 / 255.0) * sa) + d2 * (1.0 - sa))
        out[3] = d3
    elif func == 8:
        if s3 == 0:
            out[0], out[1], out[2], out[3] = d0, d1, d2, d3
            return
        sp = s3 / 255.0
        out[0] = _clamp(d0 + s0 * sp)
        out[1] = _clamp(d1 + s1 * sp)
        out[2] = _clamp(d2 + s2 * sp)
        out[3] = _clamp(d3 + 255 * sp)
    elif func == 9 or func == 70:
        if s3 == 0:
            out[0], out[1], out[2], out[3] = d0, d1, d2, d3
            return
        sp = s3 / 255.0
        out[0] = _clamp(d0 - s0 * sp)
        out[1] = _clamp(d1 - s1 * sp)
        out[2] = _clamp(d2 - s2 * sp)
        out[3] = d3
    elif func == 13:
        out[0] = _clamp(255 * (2.0 * (d0 / 255.0) * (s0 / 255.0)))
        out[1] = _clamp(255 * (2.0 * (d1 / 255.0) * (s1 / 255.0)))
        out[2] = _clamp(255 * (2.0 * (d2 / 255.0) * (s2 / 255.0)))
        out[3] = d3
    elif func == 256:
        on = d3 != 0 and s3 != 0
        out[0], out[1], out[2], out[3] = (255, 0, 0, 255) if on else (0, 0, 0, 0)
    elif func == 257:
        out[0], out[1], out[2], out[3] = (255, 0, 0, 255) if s3 != 0 else (0, 0, 0, 0)
    else:
        if s3 == 0:
            out[0], out[1], out[2], out[3] = d0, d1, d2, d3
        elif s3 == 255:
            out[0], out[1], out[2], out[3] = s0, s1, s2, s3
        else:                                       # its new alpha always comes out 1.0
            sp = s3 / 255.0
            dp = d3 / 255.0
            rem = 1.0 - sp
            out[0] = _clamp(d0 * dp * rem + s0 * sp)
            out[1] = _clamp(d1 * dp * rem + s1 * sp)
            out[2] = _clamp(d2 * dp * rem + s2 * sp)
            out[3] = 255


@njit(cache=True, nogil=True)
def _row(img, tex, mask, m, persp, y, minx, maxx, xscale, yscale, xs, ys, add, mult, hsl, func, aa):
    h, w = img.shape[0], img.shape[1]
    th, tw = tex.shape[0], tex.shape[1]
    p = np.empty(2)
    avg = np.empty(4)
    out = np.empty(4, np.int64)
    ax = ay = 0
    for x in range(minx, maxx):
        if mask.shape[0] and mask[y, x] == 0:
            continue
        dst = img[y, x]
        if aa == AA_NONE:
            if not _map(m, persp, x + 0.5, y + 0.5, p):
                continue
            tx, ty = _trunc(p[0]), _trunc(p[1])
            if tx < 0 or ty < 0 or tx >= tw or ty >= th:
                continue
            t = tex[ty, tx]
            _blend(dst, t[0], t[1], t[2], t[3], add, mult, hsl, func, out)
        else:
            bilinear = False
            if aa == AA_SSAA_OR_BILINEAR and xscale >= 1.0 and yscale >= 1.0 and _map(m, persp, x + 0.5, y + 0.5, p):
                ax, ay = _trunc(p[0]), _trunc(p[1])
                bilinear = not (ax <= 0 or ay <= 0 or ax >= tw - 1 or ay >= th - 1)
            if bilinear:
                xr, yr = p[0] - ax, p[1] - ay
                t00, t10, t01, t11 = tex[ay, ax], tex[ay, ax + 1], tex[ay + 1, ax], tex[ay + 1, ax + 1]
                p00, p10, p01, p11 = t00[3] / 255.0, t10[3] / 255.0, t01[3] / 255.0, t11[3] / 255.0
                y0p = p00 * (1.0 - xr) + p10 * xr
                y1p = p01 * (1.0 - xr) + p11 * xr
                fp = y0p * (1.0 - yr) + y1p * yr
                if fp <= 0.0:
                    avg[0], avg[1], avg[2], avg[3] = 255, 255, 255, 0
                else:
                    for c in range(3):
                        y0 = t00[c] * p00 * (1.0 - xr) + t10[c] * p10 * xr
                        y1 = t01[c] * p01 * (1.0 - xr) + t11[c] * p11 * xr
                        avg[c] = int((y0 * (1.0 - yr) + y1 * yr) / fp)
                    avg[3] = int(fp * 255)
            else:
                r = g = b = a = count = denom = 0
                for yi in range(5):
                    for xi in range(5):
                        xl, yl = x + xs[xi], y + ys[yi]
                        if xl < 0.0 or yl < 0.0 or xl >= w or yl >= h:
                            continue
                        denom += 1
                        if not _map(m, persp, xl, yl, p):
                            continue
                        ax, ay = _trunc(p[0]), _trunc(p[1])
                        if ax < 0 or ay < 0 or ax >= tw or ay >= th:
                            continue
                        t = tex[ay, ax]
                        if t[3] == 0:
                            continue
                        ap = t[3] / 255.0
                        r += int(t[0] * ap)
                        g += int(t[1] * ap)
                        b += int(t[2] * ap)
                        a += t[3]
                        count += 1
                if count == 0:
                    continue
                alpha = a // denom
                if alpha == 0:
                    avg[0], avg[1], avg[2], avg[3] = 255, 255, 255, 0
                else:
                    ap = alpha / 255.0
                    avg[0], avg[1], avg[2], avg[3] = int((r / denom) / ap), int((g / denom) / ap), int((b / denom) / ap), alpha
            _blend(dst, avg[0], avg[1], avg[2], avg[3], add, mult, hsl, func, out)
        img[y, x, 0], img[y, x, 1], img[y, x, 2], img[y, x, 3] = out[0], out[1], out[2], out[3]



@njit(cache=True, parallel=True, nogil=True)
def _composite(img, tex, mask, m, persp, minx, maxx, miny, maxy, xscale, yscale, add, mult, hsl, func, aa):
    if aa == AA_UNSCALED_SSAA:
        xswing, yswing = 0.5, 0.5
    else:
        xswing, yswing = 0.5 * max(1.0, xscale), 0.5 * max(1.0, yscale)
    xs = np.array([0.5 - xswing, 0.5 - xswing / 2.0, 0.5, 0.5 + xswing / 2.0, 0.5 + xswing])
    ys = np.array([0.5 - yswing, 0.5 - yswing / 2.0, 0.5, 0.5 + yswing / 2.0, 0.5 + yswing])
    for y in prange(miny, maxy):
        _row(img, tex, mask, m, persp, y, minx, maxx, xscale, yscale, xs, ys, add, mult, hsl, func, aa)

def _coefficients(matrix, point):
    o = matrix.multiply_point(point(0.0, 0.0, 0.0))
    px, py, pz = (matrix.multiply_point(point(*v)) for v in ((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0)))
    return np.array([px.x - o.x, px.y - o.y, px.z - o.z, py.x - o.x, py.y - o.y, py.z - o.z,
                     pz.x - o.x, pz.y - o.y, pz.z - o.z, o.x, o.y, o.z])


def _arrays(img, mask, texture, add_color, mult_color, hsl_shift):
    canvas = np.array(img.convert('RGBA'), dtype=np.uint8)
    alpha = np.array(mask.split()[-1], dtype=np.uint8) if mask else np.zeros((0, 0), np.uint8)
    tex = np.array(texture.convert('RGBA'), dtype=np.uint8)
    add = np.array([add_color.r, add_color.g, add_color.b, add_color.a])
    mult = np.array([mult_color.r, mult_color.g, mult_color.b, mult_color.a])
    hsl = np.zeros(0) if hsl_shift.is_identity else np.array([hsl_shift.h, hsl_shift.s, hsl_shift.l])
    return canvas, alpha, tex, add, mult, hsl


def install():
    """Use these in bemaniutils' renderer (bemani must be importable)."""
    from bemani.format.afp import render
    from bemani.format.afp.blend.perspective import perspective_calculate
    from bemani.format.afp.types import Point

    def affine_composite(img, add_color, mult_color, hsl_shift, transform, mask, blendfunc, texture,
                         single_threaded=False, aa_mode=AA_SSAA_OR_BILINEAR):
        try:
            inverse = transform.inverse()
        except ZeroDivisionError:
            return img
        if blendfunc not in SUPPORTED:
            return img
        corners = [transform.multiply_point(Point(x, y)) for x, y in
                   ((0, 0), (texture.width, 0), (0, texture.height), (texture.width, texture.height))]
        minx = max(int(min(p.x for p in corners)), 0)
        maxx = min(int(max(p.x for p in corners)) + 1, img.width)
        miny = max(int(min(p.y for p in corners)), 0)
        maxy = min(int(max(p.y for p in corners)) + 1, img.height)
        if maxx <= minx or maxy <= miny:
            return img
        canvas, alpha, tex, add, mult, hsl = _arrays(img, mask, texture, add_color, mult_color, hsl_shift)
        _composite(canvas, tex, alpha, _coefficients(inverse, Point), False, minx, maxx, miny, maxy,
                   1.0 / inverse.xscale, 1.0 / inverse.yscale, add, mult, hsl, blendfunc, aa_mode)
        return Image.fromarray(canvas, 'RGBA')

    def perspective_composite(img, add_color, mult_color, hsl_shift, transform, camera, focal_length, mask,
                              blendfunc, texture, single_threaded=False, aa_mode=AA_SSAA):
        if blendfunc not in SUPPORTED:
            return img
        inverse, minx, miny, maxx, maxy = perspective_calculate(img.width, img.height, texture.width,
                                                                texture.height, transform, camera, focal_length)
        if inverse is None:
            return img
        canvas, alpha, tex, add, mult, hsl = _arrays(img, mask, texture, add_color, mult_color, hsl_shift)
        _composite(canvas, tex, alpha, _coefficients(inverse, Point), True, minx, maxx, miny, maxy,
                   transform.xscale, transform.yscale, add, mult, hsl, blendfunc, aa_mode)
        return Image.fromarray(canvas, 'RGBA')

    render.affine_composite = affine_composite
    render.perspective_composite = perspective_composite
    render.print = lambda *_, **__: None        # it warns of every looped animation
