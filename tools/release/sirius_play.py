"""The SIRIUS arcade's lettering for EMPRESS's play screen (container 183): numbers, difficulties, stages, hi-speeds and
effects. sirius_menus.py uses it for SIRIUS's look, older_frames.py for the SIRIUS arcade's play frames."""
CONTAINER = 183
SCORE, PERCENT, BPM, SPEED = 47, 57, 81, 118                # EMPRESS's sprites: ten digits each, the hi-speeds 0.5 to 5.0
WORDS = {67: 'M_ANO', 69: 'M_BEGIN', 70: 'M_NORMAL', 71: 'M_TUTORIAL', 72: 'ST_EXTRA', 73: 'M_HYPER', 75: 'ST_FINAL',
         76: 'ST_DEMO', 77: 'ST_2ND', 78: 'ST_3RD', 79: 'ST_4TH', 80: 'ST_1ST',
         **{first + n: name % n for first, name in ((SCORE, 'SCO%d'), (PERCENT, 'PAR%02d'), (BPM, 'BPM%02d')) for n in range(10)}}
VERSION = 74                                                # 2DX16
BLACK = 68                                                  # the black ANOTHER; in Omnimix the launcher paints LEGGENDARIA over it (badges.h)
EFFECTS = {91: 'EF_ECHO1', 92: 'EF_ECHO2', 93: 'EF_ECHO3'}
PLATES = range(94, 98)                                      # SURROUND 1 to 3 and TRAINING, which the arcade does not have
GLOW = 0, 131, 255
EDGE, DARK = (255, 40, 80), (48, 0, 10)                     # of the black ANOTHER's letters
SPRITES = 129                                               # EMPRESS's; EFFECTOR OFF follows them (launcher/main.c PLAY_NO_EFFECT)


def version(arcade):
    """2DX17 of the letters of 2ND, EXTRA and 1ST; the 7 is an N without its left leg."""
    from PIL import Image
    second, extra, first = (arcade.image(name) for name in ('ST_2ND', 'ST_EXTRA', 'ST_1ST'))
    edge, seven = second.getpixel((2, 1)), second.crop((12, 0, 25, 14))
    seven.paste((0, 0, 0, 0), (0, 6, 8, 14))
    seven.paste(edge, (0, 6, 5, 7))
    seven.paste(second.crop((0, 4, 5, 6)), (0, 4))
    seven.paste(edge, (4, 5, 9, 6))
    seven.paste(edge, (8, 5, 9, 14))
    out = Image.new('RGBA', (55, 14))
    for x, letter in ((0, second.crop((0, 0, 13, 14))), (12, second.crop((24, 0, 37, 14))), (24, extra.crop((12, 0, 25, 14))),
                      (36, first.crop((0, 0, 7, 14))), (42, seven)):
        out.alpha_composite(letter, (x, 0))
    return out


def black(image):
    """ANOTHER's word for the black ANOTHER: its letters dark, a red edge around them."""
    from PIL import Image, ImageFilter
    letters = image.getchannel('R').point(lambda v: 255 * (v > 150))
    out = Image.new('RGBA', image.size, EDGE + (0,))
    out.putalpha(letters.filter(ImageFilter.MaxFilter(3)))
    out.paste(DARK + (255,), (0, 0), letters)
    return out


def unplated(image):
    """EMPRESS's dark letters on a light plate as the arcade's: white ones that glow."""
    from PIL import Image, ImageFilter
    letters = Image.new('L', image.size)
    inside = image.crop((8, 2, image.width - 8, image.height - 2))
    letters.paste(inside.getchannel('G').point(lambda v: max(0, min(255, (190 - v) * 2))), (8, 2))
    out = Image.new('RGBA', image.size, GLOW + (0,))
    out.putalpha(letters.filter(ImageFilter.GaussianBlur(1.2)).point(lambda v: min(255, v * 2)))
    out.alpha_composite(Image.merge('RGBA', (*[Image.new('L', image.size, 255)] * 3, letters)))
    return out


def lettered(native, arcade, framed, version=version, plain=unplated):
    """framed: for the arcade's own frames, whose hi-speed boxes are white and whose effects have no plate. version, plain: what makes the
    pictures that the arcade has not (resort_play.py has its own)."""
    if len(native.sprites) != SPRITES:
        raise ValueError('unknown container %d' % CONTAINER)
    pictures = {n: arcade.image(name) for n, name in WORDS.items()}
    pictures[VERSION], pictures[BLACK] = version(arcade), black(arcade.image('M_ANO'))
    if framed:
        pictures.update({SPEED + n: arcade.image('HS_%02d' % (5 * n + 5)) for n in range(10)})
        pictures[SPEED + 10] = arcade.image('HS_OFF')
        pictures.update({n: arcade.image(name) for n, name in EFFECTS.items()})
        pictures.update({n: plain(native.image(n)) for n in PLATES})
        native.sprites.append(arcade.sprites['EF_OFF'])
    for n, picture in pictures.items():
        native.sprites[n].image, native.sprites[n].sheet = picture, None    # on a sheet of their own: the judgements keep theirs


def container(native, arcade, framed):
    lettered(native, arcade, framed)
    return native.packed()


# What else play shows, in the containers of the notes for narrow and wide lanes: {container: (how many sprites, the stage's sign,
# FULL COMBO's light, STAGE FAILED's animation)}
NOTES = {109: (617, 122, 5, 23), 146: (618, 123, 6, 20)}
STAGES = '1ST', '2ND', '3RD', '4TH', 'FINAL', 'EXTRA'
SOFT = 'BG_MISS_1', 'STAGE_FAILED_BLUE', 'STAGE_FAILED_GLOW_1'


def sign(arcade):
    """The arcade's sign without the stage's name, which the game writes on it itself: what its six have in common."""
    from PIL import ImageChops
    signs = [arcade.image('S_' + name).convert('RGB') for name in STAGES]
    out = signs[0]
    for other in signs[1:]:
        out = ImageChops.darker(out, other)
    return out.point(lambda v: v if v < 110 else 40).convert('RGBA')


def signs(number, native, arcade, tools):
    """The stage's sign, FULL COMBO and STAGE FAILED."""
    from PIL import Image
    count, at, light, failed = NOTES[number]
    S = native.sprites
    if len(S) != count:
        raise ValueError('unknown container %d' % number)
    before = native.used()
    tools.halved(arcade, *SOFT)
    S[at].image = tools.centred(sign(arcade), S[at].size)
    S[light].image = arcade.image('LIGHT_ORANGE').resize(S[light].size, Image.LANCZOS)
    for a in native.animations:                         # the arcade has the seven lights alone, at the same places; EMPRESS more behind them
        if any(r.what is S[light] for r in a.records):
            a.records = [r for r in a.records if r.what is S[light]]
    animation, own = native.animations[failed], arcade.animations['MISS']
    animation.records, animation.length = own.records, own.length
    tools.screens.trimmed(native, before)
    return native.packed()
