"""PS2 SPU2 ADPCM (VAG-style) codec and EMPRESS frame framing. Stdlib only.

A frame is 16 bytes = 28 samples: byte0 = filter<<4 | shift, byte1 = loop
flags, bytes 2..15 = 4-bit residuals, low nibble first.

EMPRESS stores frames with two bytes disguised (see audio_transform.py, which
converts older discs to this form): byte0 ^ 0xff, and byte2 minus 36 in
keysound banks ("wp\\x03") or minus 2 in backing streams. `disguise` applies
that; `plausibility` lets the probe confirm the rule on real EMPRESS files.

`encode` is most of a song conversion's time. With numba installed (pip install numba) it runs compiled, about a
hundred times faster, and gives the same bytes; without it, the plain Python below.
"""
import struct

try:
    import numpy as _np
    from numba import njit as _njit
except Exception:                                   # noqa: BLE001 - optional: any import problem means plain Python
    _njit = None

FILTERS = ((0, 0), (60, 0), (115, -52), (98, -55), (122, -60))
BANK_DELTA = 36
STREAM_DELTA = 2
FLAG_END = 1      # loop end: voice stops/releases after this frame
FLAG_REPEAT = 2
FLAG_START = 4
STREAM_MAGIC = 0x08640001


def _clamp(v):
    return -32768 if v < -32768 else 32767 if v > 32767 else v


def decode(data, state=(0, 0)):
    """Decode raw (undisguised) ADPCM frames to int samples."""
    if len(data) % 16:
        raise ValueError('ADPCM data is not whole frames')
    s1, s2 = state
    if _njit is not None:
        out, bad = _decode_compiled(_np.frombuffer(data, _np.uint8), s1, s2)
        if bad >= 0:
            raise ValueError('Invalid ADPCM frame header at %d' % bad)
        return out.tolist()
    out = []
    for at in range(0, len(data), 16):
        head = data[at]
        f, shift = head >> 4, head & 15
        if f > 4 or shift > 12:
            raise ValueError('Invalid ADPCM frame header at %d' % at)
        f0, f1 = FILTERS[f]
        for byte in data[at + 2:at + 16]:
            for nib in (byte & 15, byte >> 4):
                r = (nib - 16 if nib & 8 else nib) << 12
                v = _clamp((r >> shift) + ((s1 * f0 + s2 * f1 + 32) >> 6))
                out.append(v)
                s2, s1 = s1, v
    return out


def _try(block, f, shift, s1, s2):
    f0, f1 = FILTERS[f]
    nibs = []
    err = 0
    scale = 1 << shift
    for x in block:
        p = (s1 * f0 + s2 * f1 + 32) >> 6
        q = ((x - p) * scale + 2048) >> 12
        q = -8 if q < -8 else 7 if q > 7 else q
        v = _clamp(((q << 12) >> shift) + p)
        err += (x - v) * (x - v)
        nibs.append(q & 15)
        s2, s1 = s1, v
    return err, nibs, s1, s2


if _njit is not None:
    @_njit(cache=True, nogil=True)
    def _decode_compiled(data, s1, s2):                       # decode() above; with the place of a bad frame, or -1
        f0s = _np.array((0, 60, 115, 98, 122), _np.int64)
        f1s = _np.array((0, 0, -52, -55, -60), _np.int64)
        out = _np.zeros(data.shape[0] // 16 * 28, _np.int64)
        n = 0
        for at in range(0, data.shape[0], 16):
            f, shift = data[at] >> 4, data[at] & 15
            if f > 4 or shift > 12:
                return out, at
            for i in range(28):
                byte = data[at + 2 + i // 2]
                nib = _np.int64(byte >> 4 if i & 1 else byte & 15)
                if nib & 8:
                    nib -= 16
                v = ((nib << 12) >> shift) + ((s1 * f0s[f] + s2 * f1s[f] + 32) >> 6)
                v = -32768 if v < -32768 else 32767 if v > 32767 else v
                out[n] = v
                n += 1
                s2, s1 = s1, v
        return out, -1

    @_njit(cache=True, nogil=True)
    def _encode_compiled(x, end_flags, s1, s2, thorough):     # encode() below, step for step
        f0s = _np.array((0, 60, 115, 98, 122), _np.int64)
        f1s = _np.array((0, 0, -52, -55, -60), _np.int64)
        count = x.shape[0]
        total = (count + 27) // 28
        out = _np.zeros(total * 16, _np.uint8)
        block = _np.zeros(28, _np.int64)
        nibs = _np.zeros(28, _np.int64)
        best_nibs = _np.zeros(28, _np.int64)
        for n in range(total):
            for i in range(28):
                j = n * 28 + i
                block[i] = x[j] if j < count else 0
            best_err = -1
            best_f = 0
            best_sh = 0
            best_s1 = 0
            best_s2 = 0
            for f in range(5):
                f0 = f0s[f]
                f1 = f1s[f]
                a, b, peak = s1, s2, 0
                for i in range(28):
                    r = block[i] - ((a * f0 + b * f1 + 32) >> 6)
                    if r < 0:
                        r = -r
                    if r > peak:
                        peak = r
                    b = a
                    a = block[i]
                k = 0
                while k < 12 and peak > (7 << k):
                    k += 1
                shift = 12 - k
                lo = 0 if thorough else max(shift - 1, 0)
                hi = 12 if thorough else shift
                for sh in range(lo, hi + 1):
                    scale = 1 << sh
                    t1, t2, err = s1, s2, 0
                    for i in range(28):
                        if best_err >= 0 and err >= best_err:     # it cannot win any more
                            break
                        xv = block[i]
                        pr = (t1 * f0 + t2 * f1 + 32) >> 6
                        q = ((xv - pr) * scale + 2048) >> 12
                        if q < -8:
                            q = -8
                        elif q > 7:
                            q = 7
                        v = ((q << 12) >> sh) + pr
                        if v < -32768:
                            v = -32768
                        elif v > 32767:
                            v = 32767
                        err += (xv - v) * (xv - v)
                        nibs[i] = q & 15
                        t2 = t1
                        t1 = v
                    if best_err < 0 or err < best_err:
                        best_err, best_f, best_sh, best_s1, best_s2 = err, f, sh, t1, t2
                        for i in range(28):
                            best_nibs[i] = nibs[i]
                if best_err == 0:
                    break
            s1, s2 = best_s1, best_s2
            o = n * 16
            out[o] = best_f << 4 | best_sh
            out[o + 1] = end_flags if n == total - 1 else 0
            for i in range(14):
                out[o + 2 + i] = best_nibs[2 * i] | best_nibs[2 * i + 1] << 4
        return out


def encode(samples, end_flags=FLAG_END, state=(0, 0), thorough=False):
    """Encode int16 samples; the last frame gets `end_flags` (0 for streams). thorough tries every shift of every
    filter (about 2 dB less noise, several times slower) instead of the two next to the residual's peak."""
    if _njit is not None:
        x = _np.asarray(samples, dtype=_np.int64).reshape(-1)
        if x.shape[0] == 0:
            x = _np.zeros(1, _np.int64)
        return _encode_compiled(x, end_flags, state[0], state[1], thorough).tobytes()
    return encode_python(samples, end_flags, state, thorough)


def encode_python(samples, end_flags=FLAG_END, state=(0, 0), thorough=False):
    """encode() without numba."""
    s1, s2 = state
    count = len(samples)
    if count == 0:
        samples = [0]
        count = 1
    frames = bytearray()
    total = (count + 27) // 28
    for n in range(total):
        block = list(samples[n * 28:n * 28 + 28])
        block += [0] * (28 - len(block))
        best = None
        for f in range(5):
            f0, f1 = FILTERS[f]
            # Peak residual with the ideal (unquantized) history picks the shift.
            a, b, peak = s1, s2, 0
            for x in block:
                r = x - ((a * f0 + b * f1 + 32) >> 6)
                peak = max(peak, r if r >= 0 else -r)
                b, a = a, x
            k = 0
            while k < 12 and peak > 7 << k:
                k += 1
            shift = 12 - k
            for sh in range(13) if thorough else sorted({shift, max(0, shift - 1)}):
                got = _try(block, f, sh, s1, s2)
                if best is None or got[0] < best[0]:
                    best = (got[0], f, sh, got[1], got[2], got[3])
            if best[0] == 0:
                break
        _, f, sh, nibs, s1, s2 = best
        flags = end_flags if n == total - 1 else 0
        frames.append(f << 4 | sh)
        frames.append(flags)
        frames.extend(nibs[i] | nibs[i + 1] << 4 for i in range(0, 28, 2))
    return bytes(frames)


def disguise(data, delta, reverse=False):
    """EMPRESS frame disguise: byte0 ^ 0xff, byte2 - delta (reverse undoes it)."""
    if len(data) % 16:
        raise ValueError('ADPCM data is not whole frames')
    out = bytearray(data)
    out[0::16] = bytes(out[0::16]).translate(bytes(i ^ 255 for i in range(256)))
    step = delta if reverse else -delta
    out[2::16] = bytes(out[2::16]).translate(bytes((i + step) & 255 for i in range(256)))
    return bytes(out)


def plausibility(data, delta=None):
    """Fraction of frames with a legal header/flags; delta=None means raw frames."""
    if delta is not None:
        data = disguise(data[:len(data) - len(data) % 16], delta, reverse=True)
    frames = len(data) // 16
    if not frames:
        return 0.0, {}
    good = 0
    flags = {}
    for at in range(0, frames * 16, 16):
        head, flag = data[at], data[at + 1]
        if head >> 4 <= 4 and head & 15 <= 12 and flag <= 7:
            good += 1
        flags[flag] = flags.get(flag, 0) + 1
    return good / frames, flags


def _padded(samples, lead, length):
    if _njit is None:
        return [0] * lead + [int(v) for v in samples] + [0] * (length - len(samples))
    out = _np.zeros(lead + length, _np.int64)
    out[lead:lead + len(samples)] = samples
    return out


def stream(channels, rate, volume=0x7f, interleave=16, loop=None):
    """EMPRESS backing stream: 0x800 header + disguised frames, stereo interleaved per frame.

    Header fields follow audio_transform.eighth-stream-v3 (the only native layout
    known from this repository); `volume` is the value stored at +0x28. With loop (the sample it repeats from), as
    the game's menu music: silence up to a frame edge, the intro once (flags 0), then the rest repeating (flags 6
    first, 2, 3 last; header +0x10 loop start, +0x14 loop length, in bytes).
    """
    if len(channels) not in (1, 2) or interleave != 16:
        raise ValueError('Unsupported stream layout')
    length = max(len(c) for c in channels)
    lead = 28 + -loop % 28 if loop is not None else 0
    coded = [bytearray(encode(_padded(c, lead, length), end_flags=0)) for c in channels]
    first = (lead + loop) // 28 if loop is not None else 0
    if loop is not None:
        if first * 16 >= len(coded[0]):
            raise ValueError('Loop starts past the end')
        for c in coded:
            c[16 * first + 17::16] = bytes([FLAG_REPEAT]) * (len(c) // 16 - first - 1)
            c[16 * first + 1], c[-15] = FLAG_REPEAT | FLAG_START, FLAG_REPEAT | FLAG_END
    body = bytearray(len(coded) * len(coded[0]))
    for k, c in enumerate(coded):
        for i in range(16):
            body[16 * k + i::16 * len(coded)] = c[i::16]
    start = 16 * len(coded) * first if loop is not None else 0
    head = bytearray(0x800)
    struct.pack_into('<12I', head, 0, STREAM_MAGIC, 0, 0x800, len(body), start, len(body) - start if loop is not None else 0,
                     rate, len(channels), 1, 16, volume, 1)
    return bytes(head) + disguise(body, STREAM_DELTA)


def resample(samples, src, dst):
    """Linear-interpolation resampler for keysounds that must fit the bank budget."""
    if src == dst or not samples:
        return list(samples)
    n = max(1, (len(samples) * dst + src - 1) // src)
    out = []
    last = len(samples) - 1
    for i in range(n):
        pos = i * src
        j, frac = divmod(pos, dst)
        if j >= last:
            out.append(samples[last])
        else:
            a, b = samples[j], samples[j + 1]
            out.append(a + (b - a) * frac // dst)
    return out
