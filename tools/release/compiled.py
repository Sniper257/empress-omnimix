"""What takes longest in plain Python, compiled: the same results, some hundred times as fast. The modules these are for have
them in plain Python as well, for where numba is missing: this cannot be imported there."""
import numpy as np
from numba import njit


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
