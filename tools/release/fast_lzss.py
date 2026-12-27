"""bga_codec.lzss_encode compiled: the same bytes, some hundred times as fast. Plain Python where numba is missing."""
import bga_codec

BITS = 16                                               # of the table of three bytes' last places
_compiled = None


def _compile():
    import numpy as np
    from numba import njit

    @njit(cache=False)
    def encode(data, limit):
        n = len(data)
        last, before = np.full(1 << BITS, -1, np.int32), np.full(n, -1, np.int32)
        length, place = np.zeros(n, np.int32), np.zeros(n, np.int32)
        for i in range(n - 2):
            key = ((data[i] * 65599 + data[i + 1]) * 65599 + data[i + 2]) & 0xffffffff
            key = (key ^ key >> 16) & (1 << BITS) - 1
            j, left = last[key], limit
            while j >= 0 and i - j <= 4095 and left:
                if data[j] == data[i] and data[j + 1] == data[i + 1] and data[j + 2] == data[i + 2]:
                    left -= 1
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
    return lambda data, limit: encode(np.frombuffer(data, np.uint8).astype(np.int64), limit).tobytes()


def lzss_encode(data, chain_limit=2048):
    global _compiled
    if _compiled is None:
        try:
            _compiled = _compile()
        except ImportError:
            _compiled = bga_codec.lzss_encode
    return _compiled(bytes(data), chain_limit) if data else b''
