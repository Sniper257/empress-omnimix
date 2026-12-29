"""What takes longest in plain Python, compiled: the same results, some hundred times as fast. The modules these are for have
them in plain Python as well, for where numba is missing: this cannot be imported there."""
import numpy as np
from numba import njit, prange

LAST = 16                                               # bits of lzss_encode's table of three bytes' last places


@njit(cache=True, nogil=True)
def msadpcm(data, ch, block, per_block, coefs, adapt):
    """arcade_data._msadpcm's samples, [channel, n]; None for what only plain Python can say: a predictor out of
    range, a damaged file's step beyond 64 bits."""
    head, size, n = 7 * ch, len(data), 0
    out = np.empty((ch, (size // block + 1) * per_block), np.int32)
    delta, s1, s2 = np.zeros(2, np.int64), np.zeros(2, np.int64), np.zeros(2, np.int64)
    for start in range(0, size, block):
        stop = min(start + block, size)
        if stop - start < head:
            break
        for k in range(ch):
            if data[start + k] >= len(coefs):
                return None
            for values, at in ((delta, ch), (s1, 3 * ch), (s2, 5 * ch)):
                at += start + 2 * k
                values[k] = ((np.int64(data[at]) | np.int64(data[at + 1]) << 8) ^ 0x8000) - 0x8000
            out[k, n], out[k, n + 1] = s2[k], s1[k]
        nibbles = min(2 * (stop - start - head), (per_block - 2) * ch)
        for i in range(nibbles):
            byte, k = np.int64(data[start + head + (i >> 1)]), i % ch
            nib = byte & 15 if i & 1 else byte >> 4
            c0, c1 = coefs[data[start + k]]
            v = ((s1[k] * c0 + s2[k] * c1) >> 8) + (nib - 16 if nib & 8 else nib) * delta[k]
            v = -32768 if v < -32768 else 32767 if v > 32767 else v
            s2[k], s1[k] = s1[k], v
            out[k, n + 2 + i // ch] = v
            delta[k] = max(adapt[nib] * delta[k] >> 8, 16)
            if delta[k] > 1 << 40:
                return None
        n += 2 + nibbles // ch
    return out[:, :n]


@njit(cache=True, nogil=True)
def _inside(a, b):
    return b[0] <= a[0] and b[1] <= a[1] and b[2] >= a[2] and b[3] >= a[3]


@njit(cache=True, nogil=True)
def places(sizes, order, width, height):
    """arcade_frame.packed's places for one width, [x, y] each; none when something has no room."""
    at = np.empty((len(sizes), 2), np.int64)
    free = np.empty((64, 4), np.int64)                  # the largest empty rectangles: x0, y0, x1, y1
    free[0], count = np.array((0, 0, width + 1, height)), 1
    for i in order:
        pw, ph = sizes[i, 0] + 1, sizes[i, 1] + 1
        spot = -1
        for n in range(count):
            f = free[n]
            if f[2] - f[0] >= pw and f[3] - f[1] >= ph and (spot < 0 or (f[1], f[0]) < (free[spot, 1], free[spot, 0])):
                spot = n
        if spot < 0:
            return at[:0]
        x, y = free[spot, 0], free[spot, 1]
        at[i] = free[spot, :2]
        new = np.empty((4 * count, 4), np.int64)        # only what is new can be inside another
        kept = cut = 0
        for n in range(count):
            x0, y0, x1, y1 = free[n]
            if x >= x1 or x + pw <= x0 or y >= y1 or y + ph <= y0:
                free[kept] = free[n]
                kept += 1
                continue
            for piece in ((x0, y0, x, y1), (x + pw, y0, x1, y1), (x0, y0, x1, y), (x0, y + ph, x1, y1)):
                if piece[2] > piece[0] and piece[3] > piece[1]:
                    new[cut] = np.array(piece)
                    cut += 1
        if kept + cut > len(free):
            more = np.empty((2 * (kept + cut), 4), np.int64)
            more[:kept] = free[:kept]
            free = more
        count = kept
        for n in range(cut):
            for m in range(kept):
                if _inside(new[n], free[m]):
                    break
            else:
                for m in range(cut):                    # of two the same the first stays
                    if m != n and _inside(new[n], new[m]) and (m < n or not _inside(new[m], new[n])):
                        break
                else:
                    free[count] = new[n]
                    count += 1
    return at


@njit(cache=True, nogil=True)
def chart_steps(data):
    """chart_lz.steps, [form, length, distance] each: 0 literals, 1 the short form, 2 the long one."""
    n = len(data)
    last, before = np.full(1 << 16, -1, np.int32), np.full(n, -1, np.int32)
    long_, short = np.zeros((n, 2), np.int32), np.zeros((n, 2), np.int32)       # length, distance
    for i in range(n):
        if i + 3 <= n:
            key = (np.uint32(data[i]) << 8 ^ np.uint32(data[i + 1]) << 4 ^ np.uint32(data[i + 2])) & 0xffff
            j, left = last[key], 256
            while j >= 0 and i - j <= 1023 and left:
                if data[j] == data[i] and data[j + 1] == data[i + 1] and data[j + 2] == data[i + 2]:
                    left -= 1
                    k = 3
                    while k < 34 and i + k < n and data[j + k] == data[i + k]:
                        k += 1
                    if k > long_[i, 0]:
                        long_[i, 0], long_[i, 1] = k, i - j
                    if k == 34:
                        break
                j = before[j]
            before[i], last[key] = last[key], i
        for d in range(1, min(i, 16) + 1):
            k = 0
            while k < 5 and i + k < n and data[i - d + k] == data[i + k]:
                k += 1
            if k >= 2 and k > short[i, 0]:
                short[i, 0], short[i, 1] = k, d
    cost, how = np.zeros(n + 1, np.int64), np.zeros((n, 3), np.int32)
    for i in range(n - 1, -1, -1):
        c = 1 << 60
        for k in range(1, min(70, n - i) + 1):
            to = cost[i + k] + (9 * k if k < 8 else 9 + 8 * k)
            if to < c:
                c, how[i, 0], how[i, 1] = to, 0, k
        for form, found, bits in ((1, short, 9), (2, long_, 17)):
            for k in range(form + 1, found[i, 0] + 1):
                if cost[i + k] + bits < c:
                    c, how[i, 0], how[i, 1], how[i, 2] = cost[i + k] + bits, form, k, found[i, 1]
        cost[i] = c
    out, count, i = np.empty((n, 3), np.int32), 0, 0
    while i < n:
        out[count] = how[i]
        count += 1
        i += how[i, 1]
    return out[:count]


@njit(cache=True, nogil=True)
def lzss_encode(data, limit):
    """bga_codec.lzss_plain."""
    n = len(data)
    last, before = np.full(1 << LAST, -1, np.int32), np.full(n, -1, np.int32)
    length, place = np.zeros(n, np.int32), np.zeros(n, np.int32)
    for i in range(n - 2):
        key = ((np.int64(data[i]) * 65599 + data[i + 1]) * 65599 + data[i + 2]) & 0xffffffff
        key = (key ^ key >> 16) & (1 << LAST) - 1
        j, left = last[key], limit
        while j >= 0 and i - j <= 4095 and left:
            if data[j] == data[i] and data[j + 1] == data[i + 1] and data[j + 2] == data[i + 2]:
                left -= 1
                k = length[i]
                if k and (i + k >= n or data[j + k] != data[i + k]):        # no longer than the best so far
                    j = before[j]
                    continue
                k = 3
                while k < 18 and i + k < n and data[j + k] == data[i + k]:
                    k += 1
                if k > length[i]:
                    length[i], place[i] = k, j
                    if k == 18:
                        break
            j = before[j]
        before[i], last[key] = last[key], i
    cost, step = np.zeros(n + 1, np.int64), np.ones(n + 1, np.int32)
    for i in range(n - 1, -1, -1):
        cost[i] = cost[i + 1] + 9
        for k in range(3, length[i] + 1):
            if cost[i + k] + 17 < cost[i]:
                cost[i], step[i] = cost[i + k] + 17, k
    out = np.empty(n + n // 8 + 2, np.uint8)
    i = at = flags = bit = 0
    while i < n:
        if not bit:
            flags, at = at, at + 1
            out[flags] = 0
        if step[i] == 1:
            out[flags] |= 1 << bit
            out[at] = data[i]
            at += 1
        else:
            ring = 0xfee + place[i] & 0xfff
            out[at], out[at + 1] = ring & 0xff, ring >> 4 & 0xf0 | step[i] - 3
            at += 2
        bit = bit + 1 & 7
        i += step[i]
    return out[:at]


@njit(cache=True, nogil=True)
def lzss(data, size):
    """text_native.lzss; empty when there is something wrong."""
    out, ring = np.empty(size, np.uint8), np.zeros(4096, np.uint8)
    n, at, made, pos = len(data), 0, 0, 0xfee
    while made < size:
        if at >= n:
            return out[:0]
        flags, at = data[at], at + 1
        for bit in range(8):
            if made == size:
                break
            if flags >> bit & 1:
                if at >= n:
                    return out[:0]
                out[made] = ring[pos] = data[at]
                at, made, pos = at + 1, made + 1, pos + 1 & 4095
            else:
                if at + 2 > n:
                    return out[:0]
                start, count = int(data[at]) | (int(data[at + 1]) & 240) << 4, (int(data[at + 1]) & 15) + 3
                at += 2
                if made + count > size:
                    return out[:0]
                for k in range(count):
                    out[made] = ring[pos] = ring[start + k & 4095]
                    made, pos = made + 1, pos + 1 & 4095
    return out


@njit(cache=True, nogil=True, parallel=True)
def seen(points, triangles, lifted, parts, matrices, size, origin, near, steps):
    """sirius_club.seen. steps: of the depth, and of what is lifted."""
    (width, height), (left, top), (depths, lift) = size, origin, steps
    out = np.zeros((len(matrices), len(triangles)), np.int32)
    for f in prange(len(matrices)):
        depth = np.zeros((height, width), np.int32)
        who = np.full((height, width), -1, np.int32)
        p = np.zeros((4, 3), np.float32)
        v = np.zeros((3, 3), np.float32)
        for t in range(len(triangles)):
            m = matrices[f, parts[t]]
            for c in range(3):
                q = points[triangles[t, c]]
                for r in range(3):
                    v[c, r] = m[r, 0] * q[0] + m[r, 1] * q[1] + m[r, 2] * q[2] + m[r, 3]
            n = 0
            for c in range(3):                          # in front of the camera only
                a, b = v[c], v[(c + 1) % 3]
                if a[2] > near:
                    p[n] = a
                    n += 1
                if (a[2] > near) != (b[2] > near):
                    k = (near - a[2]) / (b[2] - a[2])
                    p[n] = a + (b - a) * k
                    n += 1
            for c in range(n):
                p[c, 0] = p[c, 0] / p[c, 2] / 16 - left
                p[c, 1] = p[c, 1] / p[c, 2] / 16 - top
                p[c, 2] = int(depths * near / p[c, 2]) + 1 + (lift if lifted[t] else 0)
            for c in range(1, n - 1):
                ax, ay, az = p[0]
                bx, by, bz = p[c]
                cx, cy, cz = p[c + 1]
                area = (bx - ax) * (cy - ay) - (by - ay) * (cx - ax)
                if abs(area) < 1e-6:
                    continue
                x0, x1 = max(0, int(min(ax, bx, cx))), min(width - 1, int(max(ax, bx, cx)) + 1)
                y0, y1 = max(0, int(min(ay, by, cy))), min(height - 1, int(max(ay, by, cy)) + 1)
                for y in range(y0, y1 + 1):
                    for x in range(x0, x1 + 1):
                        u = ((bx - x) * (cy - y) - (by - y) * (cx - x)) / area
                        w = ((cx - x) * (ay - y) - (cy - y) * (ax - x)) / area
                        if u < 0 or w < 0 or u + w > 1:
                            continue
                        z = int(u * az + w * bz + (1 - u - w) * cz)
                        if z >= depth[y, x]:
                            depth[y, x] = z
                            who[y, x] = t
        for y in range(height):
            for x in range(width):
                if who[y, x] >= 0:
                    out[f, who[y, x]] += 1
    return out
