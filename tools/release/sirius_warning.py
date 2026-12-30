"""The page between the makers' logos that asks for a bright room and some distance from the TV: EMPRESS's own lettering, read
from the player's disc (MEGAMIX has a notice of its own there), before SIRIUS's sky as hers is before EMPRESS's."""
import struct
from pathlib import Path

CONTAINER, PAGE = 311, 4                                # the logos; the page among its pictures
SECTOR, SECTORS = 134588 + 34441, 149                   # of the container on the disc
WORDS, WHITE, FAINT = (150, 100, 495, 365), 250, .35    # where the lettering is; nothing else there is as light; the least of a soft edge
LINE = 190, 316, 1.23, 2.5                              # the picture's thin line that runs into the letters, on both sides: a place on it, how steep, how near
BACK, DIM = ('tu_total', 'LO_BG'), (.42, .60, .80)      # the arcade's celestial map, darker for the white letters
SCAN = .8, .8, 1.2, 1.2                                 # how bright each row of four is
SHADE, SHADE_AT, SHADE_SOFT = .55, (4, 4), 1.8          # how dark the letters' shadow is, where it falls, its blur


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


def lettering(image, words=WORDS, shadowed=False):
    """How much of each pixel is a letter: all of the page's pure white, which only they have, and the soft edge beside that;
    shadowed: at their sides that is measured against what is next to it in its row, their shadow."""
    import numpy as np
    from PIL import Image, ImageFilter
    left, top, right, bottom = words
    dark = Image.fromarray(np.asarray(image.convert('RGB').crop(words)).min(2))
    light, behind = (np.asarray(i, float) for i in (dark, dark.filter(ImageFilter.MedianFilter(21))))
    white = light >= WHITE
    beside = np.lib.stride_tricks.sliding_window_view(np.pad(white, 1), (3, 3)).any((2, 3))
    down, across = np.mgrid[top:bottom, left:right]
    x, y, steep, near = LINE
    clear = np.abs(down - y - steep * (np.minimum(across, image.width - across) - x)) > near
    soft = (light - behind) / np.maximum(1, 255 - behind)
    share = np.where(white, 1, np.where(beside & clear & (soft > FAINT), soft, 0))
    if shadowed:
        row = lambda a, by: np.lib.stride_tricks.sliding_window_view(np.pad(a, ((0, 0), (by, by)), 'edge'), 2 * by + 1, 1)
        next_to = row(light, 2).min(2)
        side = (light - next_to) / np.maximum(1, 255 - next_to)
        share = np.where(~white & row(white, 1).any(2) & clear & (side > FAINT / 3), np.maximum(share, side), share)
    out = Image.new('L', image.size)
    out.paste(Image.fromarray((share * 255).round().astype(np.uint8)), (left, top))
    return out


def scanned(image):
    """With the fine lines that both games' pages have."""
    import numpy as np
    from PIL import Image
    rows = np.array([SCAN[y % len(SCAN)] for y in range(image.height)])[:, None, None]
    return Image.fromarray((np.asarray(image.convert('RGB')) * rows).round().clip(0, 255).astype(np.uint8)).convert('RGBA')


def dimmed(picture, by=DIM):
    """A picture of the whole screen, darker and with the lines, for white letters."""
    from PIL import Image
    sky = Image.new('RGBA', picture.size, (0, 0, 0, 255))
    sky.alpha_composite(picture.convert('RGBA'))
    return scanned(Image.merge('RGB', [c.point(lambda v, k=k: round(v * k)) for c, k in zip(sky.convert('RGB').split(), by)]))


def container(original, arcades, found):
    """The logos' container with the page made from the disc's."""
    return written(original, dimmed(arcades(BACK[0]).image(BACK[1])), found)


def written(original, sky, found):
    import native_anim
    from PIL import Image, ImageChops, ImageFilter
    letters = lettering(found)
    shade = ImageChops.offset(letters, *SHADE_AT).filter(ImageFilter.GaussianBlur(SHADE_SOFT)).point(lambda v: round(v * SHADE))
    sky.paste(Image.new('RGBA', sky.size, 'black'), (0, 0), shade)
    sky.paste(Image.new('RGBA', sky.size, (255, 255, 255, 255)), (0, 0), letters)
    native = native_anim.Native(original)
    native.sprites[PAGE].image = sky
    return native.packed()
