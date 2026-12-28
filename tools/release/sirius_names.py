"""The names of the older styles' folders in the SIRIUS look: the arcade's own pictures, for the wheel's bar and beside it, in
place of those that the Builder sets itself (arcade_style.py). The launcher takes them by the folder's name (folders())."""
import struct

STYLES = {'1st_style': '1ST', 'substream': 'SUB', **{'%s_style' % n: n.upper() for n in ('2nd', '3rd', '4th', '5th', '6th', '7th', '8th', '9th', '10th')},
          'red': '11TH', 'happy_sky': '12TH', 'distorted': '13TH', 'gold': '14TH', 'dj_troopers': '15TH', 'empress': '16TH', 'sirius': '17TH'}
KINDS = {'label': ('SO_', 0, 0), 'caption': ('SS_', 303, 12)}       # the arcade's pictures; the container and the sheet whose colours they get
FILE = '%s_%s.spr'


def sprite(image, palette, sheet):
    """A launcher sprite in the nearest colours, see-through ones among them."""
    import numpy as np
    colours = np.array(palette, float)
    colours[:, 3] = np.minimum(colours[:, 3] * 2, 255)
    clear = next(i for i, c in enumerate(palette) if not c[3])
    seen = lambda c: np.concatenate([c[..., :3] * c[..., 3:] / 255, c[..., 3:]], -1)
    pixels = np.asarray(image.convert('RGBA'), float)
    near = np.abs(seen(pixels)[:, :, None] - seen(colours)[None, None]).sum(-1).argmin(-1).astype(np.uint8)
    near[pixels[:, :, 3] < 8] = clear
    return b'SPR1' + struct.pack('<3H2B', *image.size, sheet, clear, 0) + near.tobytes()


def made(originals, arcade):
    import text_native
    out = {}
    for kind, (prefix, container, sheet) in KINDS.items():
        palette = text_native.Container(originals[container]).palette(sheet)
        for style, name in STYLES.items():
            out[FILE % (style, kind)] = sprite(arcade.image(prefix + name), palette, sheet)
    return out
