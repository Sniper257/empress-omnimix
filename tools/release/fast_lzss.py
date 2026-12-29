"""text_native.lzss compiled, some hundred times as fast. Plain Python where numba is missing."""
import text_native
from arcade_data import compiled

_decoder = None                                         # once it has been needed (text_native takes it from then on)


def lzss(data, size):
    global _decoder
    if _decoder is None:
        fast = compiled()
        _decoder = (lambda data, size: fast.lzss(fast.np.frombuffer(data, 'u1'), size).tobytes()) if fast else text_native.lzss
    return data and 0 < size <= 1 << 24 and _decoder(bytes(data), size) or text_native.lzss(data, size)     # which says what is wrong
