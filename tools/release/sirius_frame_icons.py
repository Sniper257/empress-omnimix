"""CUSTOMIZE's icons for the SIRIUS arcade's play frames, drawn as EMPRESS's are: the middle of the frame, close, before
something of its style. SIRIUS's two have a shining S where EMPRESS's have a heart; the older styles' have the arcade's own
picture of each, from its PARALLEL ROTATION screens (sys/boss)."""

FOLDER = 'boss'
SIZE, ZOOM = (42, 23), 4                                # of the picture, and how much larger it is drawn
W, H = SIZE[0] * ZOOM, SIZE[1] * ZOOM
MIDDLE = 196                                            # how much of the frame's width it shows
EMBLEM = (.98, .02), (.30, .10), (.06, .36), (.60, .60), (.52, .70), (.02, .98), (.70, .90), (.94, .62), (.40, .38), (.48, .28)
EMBLEM_SIZE = 56
LIGHTS = {'sirius': (150, 200, 240), 'sirius_black': (95, 100, 125)}
# the arcade's picture, and what is seen of it: facets, clouds, a grid of light, a road at night, stripes of a hangar
PICTURES = {'iidx_red': ('BG_VER11', (255, 265, 485, 391)), 'happy_sky': ('BG_VER12', (380, 225, 620, 356)), 'distorted': ('BG_VER13', (415, 225, 585, 318)),
            'gold': ('BG_VER14', (330, 215, 590, 357)), 'dj_troopers': ('BG_VER15', (290, 300, 570, 453))}


def plain(colour):
    from PIL import Image
    return Image.new('RGB', (W, H), tuple(min(255, int(v)) for v in colour))


def shining(light):
    """An S before a glow."""
    from PIL import Image, ImageChops, ImageDraw, ImageFilter
    glow, shape, black = Image.new('L', (W, H)), Image.new('L', (W * 4, H * 4)), plain((0, 0, 0))
    ImageDraw.Draw(glow).ellipse((W // 2 - 46, -14, W // 2 + 46, 72), fill=130)
    fall = Image.linear_gradient('L').resize((W, H)).point(lambda v: 107 - v // 4)
    out = ImageChops.add(Image.composite(plain(light), black, fall), Image.composite(plain(light), black, glow.filter(ImageFilter.GaussianBlur(14))))
    ImageDraw.Draw(shape).polygon([((W - EMBLEM_SIZE) * 2 + x * EMBLEM_SIZE * 4, 8 + y * EMBLEM_SIZE * 4) for x, y in EMBLEM], fill=255)
    shape = shape.resize((W, H), Image.LANCZOS)
    out = Image.composite(plain(v * .35 for v in light), out, shape.filter(ImageFilter.GaussianBlur(5)).point(lambda v: min(170, v * 4 // 3)))
    return out, shape


def whole(image):
    """The arcade's picture has gaps between its pieces: filled with what is round them."""
    from PIL import Image, ImageFilter
    image = image.convert('RGBA')
    image.putalpha(image.getchannel('A').filter(ImageFilter.MinFilter(9)).point(lambda v: 255 * (v > 250)))     # without the pieces' edges
    out = Image.new('RGBA', image.size, (0, 0, 0, 255))
    for radius in (60, 24, 10, 4):
        soft = image.convert('RGBa').filter(ImageFilter.BoxBlur(radius)).convert('RGBA')
        soft.putalpha(soft.getchannel('A').point(lambda v: min(255, v * 4)))
        out.alpha_composite(soft)
    out.alpha_composite(image)
    return out.convert('RGB')


def icon(border, place, frame, name, boss):
    """border: one of EMPRESS's icons, whose picture is at the place."""
    from PIL import Image, ImageEnhance
    if name in LIGHTS:
        (out, emblem), lower = shining(LIGHTS[name]), 10
    else:
        picture, seen = PICTURES[name]
        out, emblem, lower = whole(boss.image(picture)).crop(seen).resize((W, H), Image.LANCZOS), None, 20
        out = ImageEnhance.Brightness(ImageEnhance.Contrast(out).enhance(1.2)).enhance(1.25)
    before(out, frame, lower)
    if emblem:
        out.paste(plain(150 + v // 2 for v in LIGHTS[name]), (0, 0), emblem)
    border.paste(out.resize(SIZE, Image.LANCZOS), place)
    return border


def before(out, frame, lower):
    """The middle of a play frame over a picture, so many rows lower."""
    from PIL import Image, ImageEnhance
    left, tall = (frame.width - MIDDLE) // 2, H * MIDDLE // W
    middle = frame.crop((left, frame.height - tall, left + MIDDLE, frame.height)).resize((W, H), Image.LANCZOS)
    out.paste(ImageEnhance.Brightness(middle.convert('RGB')).enhance(1.25), (0, lower), middle.getchannel('A'))
