"""The rows of COURSE SELECT and TUTORIAL SELECT in the SIRIUS look: the arcade's tubes (sys/expert) and steel bars (sys/tutorial),
in the size of EMPRESS's rows."""
from sirius_traces import cleared

OFFICIAL, USER, FLASH, GLOW = 19, 20, 18, 17            # sprites of COURSE SELECT
LABEL, OWN_LABEL, BLANK = (52, 41, 205, 52), (117, 41, 192, 52), 50     # on a tube: its second line, USER COURSE in it, a column without
TUBE_TOP, CUTS, MIDDLE = 3, (90, 160), 121              # where a tube is made narrower, beside its light; the light then
NAMES = {0: (-4, 3), 1: (6, -2)}                        # how far the name goes: an official course's, alone on its tube; the player's own
BARS = {28: 'LISTA', 29: 'LISTB', 30: 'LISTC', 31: 'LISTD'}
BAR_FLASH, BAR_GLOW, SPREAD = 27, 21, 136


def white(image):
    """An image's shape, for the flash over it."""
    from PIL import Image
    out = Image.new('RGBA', image.size, (255, 255, 255, 0))
    out.putalpha(image.getchannel('A'))
    return out


def spread(image, width, at):
    """As wide as asked, from the column `at` on."""
    from PIL import Image
    more = width - image.width
    out = Image.new('RGBA', (width, image.height))
    out.paste(image.crop((0, 0, at, image.height)), (0, 0))
    if more > 0:
        out.paste(image.crop((at, 0, at + 1, image.height)).resize((more, image.height)), (at, 0))
    out.paste(image.crop((at + max(0, -more), 0, image.width, image.height)), (at + max(0, more), 0))
    return out


def narrowed(image, width):
    half = (image.width - width) // 2
    return spread(spread(image, image.width - half, CUTS[1]), width, CUTS[0])


def placed(image, size, at):
    from PIL import Image
    out = Image.new('RGBA', size)
    out.paste(image, at)
    return out


def tube(art, name, size, own=False):
    image = art.image(name)
    label = image.crop(OWN_LABEL)
    cleared(image, LABEL, BLANK)
    image = narrowed(image, size[0])
    if own:
        image.paste(label, (MIDDLE - label.width // 2, LABEL[1]))
    return placed(image, size, (0, TUBE_TOP))


def courses(native, parts, tools):
    S, art = native.sprites, parts['expert']
    tools.see_through(native, (OFFICIAL, USER), (FLASH,))
    size, glow = S[OFFICIAL].size, S[GLOW].size
    rows = {id(S[OFFICIAL]): 0, id(S[USER]): 1}
    for a in native.animations:
        which = next((rows[id(r.what)] for r in a.records if id(r.what) in rows), None)
        if which is not None:
            a.records = [r if r.kind == tools.SPRITE else r.moved(*NAMES[which]) for r in a.records]
    S[OFFICIAL].image, S[USER].image = tube(art, 'PANEL_IR1', size), tube(art, 'USER_P1', size, True)
    S[FLASH].image = white(S[OFFICIAL].image)
    light = art.image('EX_ICON_SEL02')
    light.alpha_composite(art.image('EX_ICON_SEL01'), (8, 8))
    S[GLOW].image = placed(narrowed(light, light.width - 16), glow, (0, 0))


def tutorials(native, parts, tools):
    S, art = native.sprites, parts['tutorial']
    tools.see_through(native, BARS, (BAR_FLASH,))
    width, height = S[BAR_FLASH].size
    for n, name in BARS.items():
        bar = spread(art.image(name), width - 8, SPREAD)
        S[n].image = placed(bar.crop((0, 1, bar.width, 1 + height)), S[n].size, (4, 0))
    S[BAR_FLASH].image = white(S[min(BARS)].image)
    S[BAR_GLOW].image = placed(spread(art.image('CA_WAKU'), width + 6, SPREAD), S[BAR_GLOW].size, (3, -2))
