"""CUSTOMIZE's icons for the SIRIUS arcade's play frames, drawn as EMPRESS's are: the middle of the frame, close, before
something of its style. SIRIUS's two have the S of its explosion where EMPRESS's have a heart; the older styles' have the arcade's own
picture of each, from its PARALLEL ROTATION screens (sys/boss)."""

FOLDER = 'boss'
SIZE, ZOOM = (42, 23), 4                                # of the picture, and how much larger it is drawn
W, H = SIZE[0] * ZOOM, SIZE[1] * ZOOM
MIDDLE = 196                                            # how much of the frame's width it shows
TALL, TOP, SEEN = 84, 2, 40                             # the S: its height and place, and from which brightness on it counts
EDGE = 0, 10, 30
LIGHTS = {'sirius': (150, 200, 240), 'sirius_black': (95, 100, 125)}
# the arcade's picture, and what is seen of it: facets, clouds, a grid of light, a road at night, stripes of a hangar
PICTURES = {'iidx_red': ('BG_VER11', (255, 265, 485, 391)), 'happy_sky': ('BG_VER12', (380, 225, 620, 356)), 'distorted': ('BG_VER13', (415, 225, 585, 318)),
            'gold': ('BG_VER14', (330, 215, 590, 357)), 'dj_troopers': ('BG_VER15', (290, 300, 570, 453))}


def plain(colour):
    from PIL import Image
    return Image.new('RGB', (W, H), tuple(min(255, int(v)) for v in colour))


def glowing(light):
    """What the S stands before."""
    from PIL import Image, ImageChops, ImageDraw, ImageFilter
    glow, black = Image.new('L', (W, H)), plain((0, 0, 0))
    ImageDraw.Draw(glow).ellipse((W // 2 - 46, -14, W // 2 + 46, 72), fill=110)
    fall = Image.linear_gradient('L').resize((W, H)).point(lambda v: 60 - v // 5)
    return ImageChops.add(Image.composite(plain(light), black, fall), Image.composite(plain(light), black, glow.filter(ImageFilter.GaussianBlur(14))))


def shining(out, burst):
    """With the S of the arcade's explosion before it, a dark edge round it."""
    from PIL import Image, ImageChops, ImageFilter
    light = Image.new('RGB', burst.size)
    light.paste(burst.convert('RGB'), (0, 0), burst.getchannel('A'))
    left, top, right, bottom = light.convert('L').point(lambda v: 255 * (v > SEEN)).getbbox()
    light = light.crop((left, top, right, bottom)).resize((round((right - left) * TALL / (bottom - top)), TALL), Image.LANCZOS)
    whole = plain((0, 0, 0))
    whole.paste(light, ((W - light.width) // 2, TOP))
    shape = whole.convert('L').point(lambda v: min(255, v * 3)).filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(3))
    return ImageChops.add(Image.composite(plain(EDGE), out, shape.point(lambda v: v * 3 // 4)), whole.point(lambda v: min(255, v * 5 // 4)))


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


def icon(border, place, frame, name, boss, burst):
    """border: one of EMPRESS's icons, whose picture is at the place; burst: the explosion's S."""
    from PIL import Image, ImageEnhance
    if name in LIGHTS:
        out, lower = glowing(LIGHTS[name]), 10
    else:
        picture, seen = PICTURES[name]
        out, lower = whole(boss.image(picture)).crop(seen).resize((W, H), Image.LANCZOS), 20
        out = ImageEnhance.Brightness(ImageEnhance.Contrast(out).enhance(1.2)).enhance(1.25)
    before(out, frame, lower)
    if name in LIGHTS:
        out = shining(out, burst)
    border.paste(out.resize(SIZE, Image.LANCZOS), place)
    return border


def before(out, frame, lower):
    """The middle of a play frame over a picture, so many rows lower."""
    from PIL import Image, ImageEnhance
    left, tall = (frame.width - MIDDLE) // 2, H * MIDDLE // W
    middle = frame.crop((left, frame.height - tall, left + MIDDLE, frame.height)).resize((W, H), Image.LANCZOS)
    out.paste(ImageEnhance.Brightness(middle.convert('RGB')).enhance(1.25), (0, lower), middle.getchannel('A'))
