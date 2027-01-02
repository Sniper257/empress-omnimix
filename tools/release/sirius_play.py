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

# the score graph's panel beside a wide lane (1P, 2P) and DOUBLE's lanes at the left: from and to where the frames leave room, an even column
# of its edge, where the dark strip starts, whether it is the other way round; a column of its bevel
GRAPHS, BEVEL = {189: (275, 603, 314, 316, False), 190: (37, 365, 314, 316, True), 191: (377, 622, 221, 223, False)}, 4
NOTCHED, NOTCH = (189, 190), ((62, 100), (328, 377), 14)  # columns that move, rows, how far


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
# STAGE FAILED's animation, the orange light in the song's progress bar)}
NOTES = {109: (617, 122, 23, 145), 146: (618, 123, 20, 148)}
# FULL COMBO moves in both games alike; the arcade's pictures for it, and EMPRESS's glow on the judgement line, which it has not
SPLASH = {109: {3: 'LANE_EF', 5: 'LIGHT_ORANGE', 12: 'FL_LASER', 146: 'FL_LENSF', 616: 'Y_GRA'},
          146: {3: 'LANE_EF', 6: 'LIGHT_ORANGE', 13: 'FL_LASER', 146: 'FL_LENSF', 617: 'Y_GRA'}}
LINE_GLOW = {109: 95, 146: 96}
# The plate under a lifted judgement line and the covers' digits for ACCURACY MODE (offdisc/arcade_covers.c), in place of sprites that nothing
# shows any more: the plate's left half, as it is the same mirrored, in six parts from the top, as far as LIFT shows it; the white digits, the green
PLATE, DIGITS = {109: (26, 33, 34, 36, 77, 112), 146: (27, 34, 35, 37, 78, 113)}, {109: (143, 144), 146: (144, 145)}
PLATE_SIZE, PLATE_PART, DIGIT = (144, 321), (72, 51), (6, 8)
COVER_COLOURS, PLATE_GREYS = 32, 24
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


def undotted(image):
    """EMPRESS's light for the place in the song without the green and grey points that its few colours left in the red round it."""
    import numpy as np
    from PIL import Image
    a = np.asarray(image.convert('RGBA')).astype(float)
    red, green = a[:, :, 0], a[:, :, 1]
    good = (red > 1.2 * green) | (a[:, :, :3].max(2) == 0)
    out = a.copy()
    for y, x in np.argwhere(~good):
        near = [(v, u) for v, u in ((y - 1, x), (y + 1, x), (y, a.shape[1] - 1 - x)) if 0 <= v < a.shape[0] and good[v, u]]
        lit = a[y, x].max(initial=0, where=[True, True, True, False])
        out[y, x, :3] = np.mean([a[p][:3] for p in near], axis=0) if near and np.ptp(a[y, x, :3]) > 20 else (lit, lit / 5, 0)
    return Image.fromarray(out.round().astype(np.uint8))


def greys(picture, count):
    """A picture in so few greys, what each pixel is off by given on to the next ones."""
    import numpy as np
    from PIL import Image
    left = np.asarray(picture.convert('L')).astype(float)
    shades = np.linspace(left.min(), left.max(), count).round()
    left = np.pad(left, 1)
    for y in range(1, picture.height + 1):
        for x in range(1, picture.width + 1):
            shade = shades[np.abs(shades - left[y, x]).argmin()]
            off, left[y, x] = left[y, x] - shade, shade
            for dy, dx, share in (0, 1, 7), (1, -1, 3), (1, 0, 5), (1, 1, 1):
                left[y + dy, x + dx] += off * share / 16
    return Image.fromarray(left[1:-1, 1:-1].astype(np.uint8)).convert('RGBA')


def covered(number, native, picture, plate, digits):
    """picture(name): one of the arcade's; plate, digits: what they are called, '..%d' for both colours."""
    from PIL import Image
    whole, (w, h), (dw, dh) = picture(plate), PLATE_PART, DIGIT
    drawn = [picture(name % n) for name in digits for n in range(10)]
    if whole.size != PLATE_SIZE or any(d.size != DIGIT for d in drawn):
        raise ValueError('unknown plate or digits of the covers')
    half, made = greys(whole.crop((0, 0, w, h * len(PLATE[number]))), PLATE_GREYS), {}
    made.update((n, half.crop((0, k * h, w, k * h + h))) for k, n in enumerate(PLATE[number]))
    for k, n in enumerate(DIGITS[number]):
        made[n] = Image.new('RGBA', (10 * dw, dh))
        for d, digit in enumerate(drawn[10 * k:10 * k + 10]):
            made[n].paste(digit, (d * dw, 0))
    native.tuck = made, COVER_COLOURS


def signs(number, native, arcade, tools):
    """The stage's sign, FULL COMBO, STAGE FAILED and the light in the progress bar."""
    from PIL import Image
    count, at, failed, place = NOTES[number]
    S = native.sprites
    if len(S) != count:
        raise ValueError('unknown container %d' % number)
    before = native.used()
    tools.halved(arcade, *SOFT)
    S[at].image = tools.centred(sign(arcade), S[at].size)
    S[place].image = undotted(native.image(place))
    for n, name in SPLASH[number].items():
        S[n].image = arcade.image(name).resize(S[n].size, Image.LANCZOS)
    for a in native.animations:
        a.records = [r for r in a.records if r.what is not S[LINE_GLOW[number]]]
    animation, own = native.animations[failed], arcade.animations['MISS']
    animation.records, animation.length = own.records, own.length
    tools.screens.trimmed(native, before)
    if 'LIFT' in arcade.sprites:
        covered(number, native, arcade.image, 'LIFT', ('HIDSUD_%d', 'HIDSUD_G_%d'))
    return native.packed()


def notched(image):
    """The panel's lower corner, cut out for the percentage box of EMPRESS's frame, as far in as SIRIUS's boxes go."""
    (x0, x1), rows, by = NOTCH
    out, side = image.copy(), image.crop((x0, rows[0], x1, rows[1]))
    out.paste(image.crop((x1, rows[0], x1 + 1, rows[1])).resize((by, side.height)), (x1 - by, rows[0]))
    out.paste(side, (x0 - by, rows[0]))
    return out


def graph(number, native, near=False):
    """The score graph's panel: as wide as the arcade's frames leave room, and its dark strip at the edge gone; near: for SIRIUS's own frames."""
    from PIL import Image, ImageOps
    left, right, even, strip, mirrored = GRAPHS[number]
    panel, place = native.sprites[0], native.animations[1].records[0].keys[0][0][1]
    image = native.image(panel).convert('RGBA')
    if mirrored:                                        # as the first player's
        image = ImageOps.mirror(image)
    if near:
        image = notched(image)
    more = 0 if mirrored else place - left
    out = Image.new('RGBA', (right - left, image.height))
    if more:                                            # its bevel is drawn out; what is behind its lower corners
        out.paste(image.getpixel((even, 200)), (0, 0, out.width, image.height - 1))
        out.alpha_composite(image.crop((BEVEL, 0, BEVEL + 1, image.height)).resize((more, image.height)), (BEVEL, 0))
        out.alpha_composite(image.crop((0, 0, BEVEL, image.height)))
    out.alpha_composite(image.crop((BEVEL if more else 0, 0, strip, image.height)), (BEVEL + more if more else 0, 0))
    end = image.crop((even, 0, even + 1, image.height))
    for y in range(1, image.height - 1):                # the axle ends before the edge
        if max(end.getpixel((0, y))[:3]) < 8 and end.getpixel((0, y))[3]:
            end.putpixel((0, y), end.getpixel((0, y - 1)))
    out.alpha_composite(end.resize((out.width - strip - more, image.height)), (strip + more, 0))
    for r in native.animations[1].records:
        if r.what is panel:
            r.keys[0] = [(t, x + left - place, *rest) for t, x, *rest in r.keys[0]]
    panel.image = ImageOps.mirror(out) if mirrored else out
    return native.packed()
