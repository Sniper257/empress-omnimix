"""The palm of the Resort Anthem arcade's logo as the PS2 icon of its PS2 game's save file: the logo's own picture of it on both
sides, made solid as sirius_icon.py makes SIRIUS's S."""
import numpy as np

import sirius_icon as S

LOGO = 'rogo_orange'                                    # title.bin's: the logo's coloured part, where nothing touches the palm
WIDE = 4 / 3                                            # the arcade's screen is 16:9, its pictures are drawn for 4:3
OPAQUE, CORNER = 128, 1.1
THICK = .07                                             # of its height, to either side


def palm(logo):
    """(its corners, the logo's picture without transparency), as wide as on the arcade's screen."""
    from PIL import Image
    image = logo.resize((round(logo.width * WIDE), logo.height), Image.BICUBIC)
    outline = max(S.outlines(np.pad(np.asarray(image)[:, :, 3] >= OPAQUE, 1)), key=lambda p: np.ptp(p[:, 1]))
    pixels = np.asarray(image).astype(float)
    seen = pixels[:, :, 3] >= OPAQUE
    ground = Image.new('RGBA', image.size, (*np.rint(pixels[seen][:, :3].mean(0)).astype(int), 255))
    ground.alpha_composite(image)
    return S.corners(outline, CORNER), ground


def texture(picture, place, shape):
    """The palm's face; under it what the sides show: the colour of its trunk's foot, bright in the middle."""
    out = np.zeros((S.TEXTURE, S.TEXTURE, 3))
    out[:S.TEXTURE - S.STRIP] = S.face(picture, place)[:, :, :3]
    foot = shape[shape[:, 1] > shape[:, 1].max() - 12]
    x, y = np.rint(foot.mean(0)).astype(int) - 1
    dark = np.asarray(picture)[y, x, :3] * .55
    shine = np.abs(np.linspace(-1, 1, S.TEXTURE))[None, :, None]
    out[S.TEXTURE - S.STRIP:] = dark + (255 - dark) * .35 * (1 - shine) ** 2
    return out.clip(0, 255).astype(np.uint8)


def icon(title):
    """The .ico file from the arcade's title screen (resort_screens.Art)."""
    shape, picture = palm(title.image(LOGO))
    *body, place = S.solid([shape], np.ptp(shape[:, 1]) * THICK)
    return S.packed(*body, texture(picture, place, shape))
