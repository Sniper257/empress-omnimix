"""The screens before the first save (container 309): controller, screen, DJ NAME and region, in the look of the SIRIUS
arcade. EMPRESS made them out of its arcade's card and name screens, and so did SIRIUS (graph_data/sys/name): the letters,
boxes and region names are the same in both; the backdrop, the lights and the flight into the game are SIRIUS's own."""
from dataclasses import replace

import older_frames
from native_anim import CALLBACK

FOLDER, FRAME = 'name', 'gmframe0'
BACKDROPS = 0, 1
PANEL, HEART = 10, (270, 303, 288, 322)                 # EMPRESS's sign in a corner of the panels
NOTES = 11, 27                                          # orange boxes with a warning
NOTE = 0, 132, 210
HINT = {220: 'TURN_DE'}
WIDE, STANDARD = 19, 20                                 # the previews of the two ways to play
FLIGHT, SIGNS = 37, (0, *range(82, 88))                 # into the game; EMPRESS's butterfly and turning letters in it
SPARKLE, DRIFTING = 52, (11, 16, 17)                    # her stars, each drawn by the game; what is only a backdrop, 180 frames long
SOFT = 'BG_HALF01', 'BG_HALF02', 'BG_BREAK1', 'BG_BREAK2', 'BG_BREAK3', '2_BG_BLACK'


def backdrop(arcade, radar=False):
    out = arcade.image('CARD_BG')
    if radar:                                           # behind DJ NAME and the region
        from PIL import Image, ImageChops
        light = Image.new('RGB', out.size)
        for name, bright in (('SITE', .5), ('SIRIUS_MARU1', .3)):
            image = arcade.image(name)
            image = image.resize((image.width * 480 // 406, image.height * 480 // 406), Image.LANCZOS).convert('RGB')
            light.paste(image.point(lambda v: int(v * bright)), ((640 - image.width) // 2, (480 - image.height) // 2))
        out = ImageChops.add(out.convert('RGB'), light).convert('RGBA')
    return out


def previews(parts):
    """{sprite: the arcade's play frame over its title}: both sides, and one with wide lanes."""
    from PIL import Image
    source = parts['title'].folder.parent / FRAME
    frame = older_frames.sirius([(source / f).read_bytes() for f in ('0.gcz', 'system.idx')], 'sirius')[0][0]
    title = parts['title'].image('TITLE1')
    out = {}
    for number, picture, middle in ((WIDE, frame, 320), (STANDARD, older_frames.widened(frame, 'sirius'), 439)):
        scene = backdrop(parts[FOLDER])
        logo = title.resize((280, title.height * 280 // title.width), Image.LANCZOS)
        scene.alpha_composite(logo, (middle - 140, 170 - logo.height // 2))
        scene.alpha_composite(picture.convert('RGBA'))
        out[number] = scene
    return out


def note(colours):
    """The orange of a warning as the arcade's blue."""
    out = colours.copy()
    r, g, b = colours[:, :3].astype(int).T
    lit = (r > g + 60) & (g >= b)
    out[lit, :3] = [[c * v // 255 for c in NOTE] for v in r[lit]]
    return out


def changed(native, parts, tools):
    from PIL import Image
    S, arcade = native.sprites, parts[FOLDER]
    tools.halved(arcade, *SOFT)
    for n in BACKDROPS:
        S[n].image, S[n].alone = backdrop(arcade, n == 1), True
    for n, image in previews(parts).items():
        S[n].image, S[n].alone = image.resize(S[n].size, Image.LANCZOS), True
    left, top, right, bottom = HEART
    panel = S[PANEL].image = native.image(PANEL)
    panel.paste(panel.crop((left - 1, top, left, bottom)).resize((right - left, bottom - top)), (left, top))
    for n in NOTES:
        S[n].image = tools.bluer(native.image(n), note)
    for n, name in HINT.items():
        S[n].image = arcade.image(name)
    A = native.animations
    for n in SIGNS:
        A[n].records = []
    S[SPARKLE].image = Image.new('RGBA', S[SPARKLE].size)
    for n in DRIFTING:                                  # the arcade's soft lights before its backdrop, where EMPRESS has stars
        A[n].records[-1:-1] = [r for r in arcade.animations['X_BG'].records if r.kind != CALLBACK]
    A[FLIGHT].records = [replace(r, end=min(r.end, A[FLIGHT].length)) for r in arcade.animations['GAME_START'].records]
