"""The logos of all styles from the newest arcade's song select (data/graphic/<n>/mselect.ifs: ssm_1st ..) as skins/logos.bin, small
enough for the line above a song's title: the launcher adds them to song select (offdisc/launcher/logos.h, which knows the style of
each song), logo_with_title in offdisc/select_badges.c draws them."""
import io
import os
import struct
import sys
from pathlib import Path

NAMES = '1st', 'sub', '2nd', '3rd', *('%dth' % n for n in range(4, 21)), '21st', '22nd', '23rd', *('%dth' % n for n in range(24, 35))
OWN = 'infinitas'                                       # comes after them: a picture of the player's own, for SIRIUS PS2's home version songs
SIZE = 100, 25
FILE = 'skins/logos.bin'                                # 'LOGO', how many; 256 colours as the game stores them; w, h of each; their pixels
FAINT = 90                                              # less opaque than that is the glow around them


def source(contents):
    """The arcade's file, or None."""
    return max((f for f in Path(contents).glob('data/graphic/*/mselect.ifs') if f.is_file()), key=lambda f: f.parent.name, default=None) if contents else None     # 1's has more styles than 0's


def fitted(image):
    from PIL import Image
    image = image.convert('RGBA')
    image = image.crop(image.getchannel('A').point(lambda v: 255 * (v > FAINT)).getbbox())
    by = min(SIZE[0] / image.width, SIZE[1] / image.height)
    return image.resize((max(1, round(image.width * by)), max(1, round(image.height * by))), Image.LANCZOS)


def own(path):
    """The player's picture, or a clear pixel."""
    from PIL import Image
    return fitted(Image.open(path)) if path else Image.new('RGBA', (1, 1))


def pictures(path):
    """One for each of NAMES, a clear pixel for what the file does not have."""
    from PIL import Image
    sys.path.insert(0, str(Path(__file__).resolve().parent / 'vendor'))
    from bemani.format.ifs import IFS
    file = IFS(Path(path).read_bytes(), decode_textures=True)
    textures = [os.path.join('tex', 'ssm_%s.png' % name) for name in NAMES]     # as the reader joins them
    if not any(t in file.filenames for t in textures):
        raise ValueError('no logos in it')
    return [fitted(Image.open(io.BytesIO(file.read_file(t)))) if t in file.filenames else Image.new('RGBA', (1, 1)) for t in textures]


def packed(images):
    import native_anim
    import numpy as np
    import text_native
    colours, index = native_anim.quantized(np.concatenate([np.asarray(i.convert('RGBA')).reshape(-1, 4) for i in images]))
    colours = colours.astype(int)
    colours[:, 3] = (colours[:, 3] * 128 + 127) // 255
    stored = np.empty((256, 4), np.uint8)
    stored[[text_native.swizzle(i) for i in range(256)]] = colours
    return b''.join([b'LOGO', struct.pack('<I', len(images)), stored.tobytes(), *(struct.pack('<2H', *i.size) for i in images), index.astype(np.uint8).tobytes()])


def read(data):
    """The pictures of a file packed() made, by the style's name."""
    import numpy as np
    from PIL import Image
    import text_native
    count = struct.unpack_from('<I', data, 4)[0] if data[:4] == b'LOGO' else 0
    if count != len(NAMES) + 1:
        raise ValueError('not the logos of the styles')
    colours = np.frombuffer(data, np.uint8, 1024, 8).reshape(256, 4)[[text_native.swizzle(i) for i in range(256)]].astype(int)
    colours[:, 3] = np.minimum(255, colours[:, 3] * 255 // 128)
    out, at = {}, 1032 + 4 * count
    for n, name in enumerate((*NAMES, OWN)):
        w, h = struct.unpack_from('<2H', data, 1032 + 4 * n)
        out[name] = Image.fromarray(colours.astype(np.uint8)[np.frombuffer(data, np.uint8, w * h, at).reshape(h, w)])
        at += w * h
    return out


def build(contents, megamix, infinitas=None, progress=print):
    import megamix as M
    found = source(contents)
    try:
        last = own(infinitas)
    except (OSError, TypeError, ValueError) as e:           # no picture, or an empty one
        progress('left out: %s (%s)' % (infinitas, e))
        last = own(None)
    try:
        if not found:
            raise ValueError('no data/graphic/*/mselect.ifs')
        M.write_atomic(Path(megamix) / FILE, packed([*pictures(found), last]))
    except (ImportError, OSError, ValueError, KeyError, struct.error) as e:
        progress('left out: %s' % (str(e) or type(e).__name__))
