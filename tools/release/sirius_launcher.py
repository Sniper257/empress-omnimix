"""The launcher in SIRIUS's look, from the player's own arcade data: launcher.bin, read by launcher/main.c.

"MLK1", then the logo of the title screen (440 x 215, RGBA) and a night sky behind the menus with that screen's star map
and stars (320 x 240, RGBA, drawn twice as large). Alpha as the PS2 has it, 128 = opaque.
"""
LOGO, SKY = (440, 215), (320, 240)
SEEN = 60, 390                                           # columns of the logo that the ISO's page shows (sirius_page.py LOGO_SEEN)
TOP, BOTTOM = (3, 8, 26), (10, 34, 74)
MAP_AT, MAP_LIGHT, STAR_LIGHT = (214, 12), .32, .8       # in 640 x 480


def ps2(image):
    r, g, b, a = image.convert('RGBA').split()
    from PIL import Image
    return Image.merge('RGBA', (r, g, b, a.point(lambda v: (v + 1) // 2))).tobytes()


def placed(mark):
    """Another arcade's logo, as wide as the ISO's page shows of it."""
    from PIL import Image
    out, room = Image.new('RGBA', LOGO), SEEN[1] - SEEN[0]
    mark = mark.convert('RGBA').crop(mark.getbbox())
    mark = mark.resize((room, round(mark.height * room / mark.width)), Image.LANCZOS)
    out.alpha_composite(mark, (SEEN[0], (LOGO[1] - mark.height) // 2))
    return out


def logo(title):
    from PIL import Image
    out, mark = Image.new('RGBA', LOGO), title.image('TITLE1')
    out.alpha_composite(mark, ((LOGO[0] - mark.width) // 2, (LOGO[1] - mark.height) // 2))
    return out


def sky(title):
    from PIL import Image
    out = Image.new('RGBA', (640, 480))
    for y in range(480):
        out.paste(tuple(round(a + (b - a) * y / 479) for a, b in zip(TOP, BOTTOM)) + (255,), (0, y, 640, y + 1))
    for name, at, light in (('BG_MAP2', MAP_AT, MAP_LIGHT), ('BG_STAR', (20, 40), STAR_LIGHT)):
        layer = title.image(name)
        layer.putalpha(layer.getchannel('A').point(lambda v: round(v * light)))
        out.alpha_composite(layer.crop((0, 0, 640 - at[0], 480 - at[1])), at)
    return out.resize(SKY, Image.LANCZOS)


def picture(title):
    return b'MLK1' + ps2(logo(title)) + ps2(sky(title))
