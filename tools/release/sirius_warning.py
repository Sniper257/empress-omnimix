"""The page between the makers' logos that asks for a bright room and some distance from the TV: EMPRESS's own lettering, read
from the player's disc (MEGAMIX has a notice of its own there), before SIRIUS's sky as hers is before EMPRESS's."""
import struct
from pathlib import Path

CONTAINER, PAGE = 311, 4                                # the logos; the page among its pictures
SECTOR, SECTORS = 134588 + 34441, 149                   # of the container on the disc
LINES = (250, 112, 392, 142), (220, 204, 428, 242), (156, 264, 488, 302), (196, 324, 452, 360)       # its four lines of lettering
BESIDE = 120                                            # px at each side without text
THIN = LINES[0], (214, 328, 224, 339), (372, 328, 382, 339), (437, 344, 448, 359), (225, 270, 236, 283)     # its thinnest strokes: WARNING, ゜, ゛ of だ and べ, 。
AROUND, SURE, FAINT, LEAST = 31, .62, .3, 3             # px: what a letter is told from; a stroke's opacity, a mark's; its size, which a glint has not
BACK, DIM = ('tu_total', 'LO_BG'), (.42, .60, .80)      # the arcade's celestial map, darker for the white letters
SCAN = 1, .88, 1, 1.12                                  # how bright each row of four is
SHADE, SHADE_AT, SHADE_SOFT = (0, 8, 30), (2, 2), 1.4


def page(disc):
    """The disc's picture, None if it is not that disc."""
    import native_anim
    disc = Path(disc)
    if not disc.is_file() or disc.stat().st_size < (SECTOR + SECTORS) * 2048:
        return None
    with open(disc, 'rb') as f:
        f.seek(SECTOR * 2048)
        data = f.read(SECTORS * 2048)
    try:
        native = native_anim.Native(data)
        image = native.image(PAGE).convert('RGB')
    except (ValueError, IndexError, KeyError, struct.error):
        return None
    return image if image.size == (640, 480) else None


def lettering(image):
    """How much of each pixel is a white letter: what is lighter than the middle of its surroundings, without the sparks."""
    import numpy as np
    from PIL import Image, ImageFilter
    dark = Image.fromarray(np.asarray(image.convert('RGB')).min(2))
    behind = dark.filter(ImageFilter.MedianFilter(AROUND)).filter(ImageFilter.GaussianBlur(3))
    light = np.asarray(dark, float)
    base = np.asarray(behind, float) * scan_of(light)
    share = np.clip((light - base - 6) / np.maximum(1, 232 - base), 0, 1)
    out = np.zeros_like(share)
    for boxes, sure in (LINES[1:], SURE), (THIN, FAINT):
        for left, top, right, bottom in boxes:
            part = share[top:bottom, left:right]
            out[top:bottom, left:right] = np.maximum(out[top:bottom, left:right], np.where(strokes(part, sure), part, 0))
    return Image.fromarray((out * 255).round().astype(np.uint8))


def scan_of(light):
    """How bright each row's scan line makes it, told beside the text: else the bright ones next to a letter count as a part of it."""
    import numpy as np
    rows = np.median(np.hstack([light[:, :BESIDE], light[:, -BESIDE:]]), 1) + 1
    period = len(SCAN)
    even = np.convolve(np.pad(rows, period, 'edge'), np.array([.5, *[1] * (period - 1), .5]) / period, 'same')[period:-period]
    return (rows / even)[:, None]


def strokes(share, sure):
    """The sure parts of letters with the soft edge around them."""
    import numpy as np
    around = lambda what: np.lib.stride_tricks.sliding_window_view(np.pad(what, 1), (3, 3))
    core = share > sure
    return around(core & (around(core).sum((2, 3)) >= LEAST)).any((2, 3)) & (share > .06)


def scanned(image):
    """With the fine lines that both games have over it, measured from their pages."""
    import numpy as np
    from PIL import Image
    rows = np.array([SCAN[y % len(SCAN)] for y in range(image.height)])[:, None, None]
    return Image.fromarray((np.asarray(image.convert('RGB')) * rows).round().clip(0, 255).astype(np.uint8)).convert('RGBA')


def container(original, arcades, found):
    """The logos' container with the page made from the disc's."""
    import native_anim
    from PIL import Image, ImageChops, ImageFilter
    letters = lettering(found)
    sky = Image.new('RGBA', found.size, (0, 0, 0, 255))
    sky.alpha_composite(arcades(BACK[0]).image(BACK[1]).convert('RGBA'))
    sky = scanned(Image.merge('RGB', [c.point(lambda v, k=k: round(v * k)) for c, k in zip(sky.convert('RGB').split(), DIM)]))
    shade = ImageChops.offset(letters, *SHADE_AT).filter(ImageFilter.GaussianBlur(SHADE_SOFT)).point(lambda v: min(255, v * 3 // 2))
    sky.paste(Image.new('RGBA', sky.size, (*SHADE, 255)), (0, 0), shade)
    sky.paste(Image.new('RGBA', sky.size, (255, 255, 255, 255)), (0, 0), letters)
    native = native_anim.Native(original)
    native.sprites[PAGE].image = sky
    return native.packed()
