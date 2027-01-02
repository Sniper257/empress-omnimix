"""START's key window on song select as the SIRIUS arcade has it: every key under a heading with what is chosen, and beside
the window the list of a key's options for a while after it was pressed (option_keys.c draws both).

The pictures are the arcade's (sys/opt_select). It has no R-RANDOM, ASSIST EASY, EX-HARD (ReMOD's) and DOUBLE: those are put
together from the letters of its other names.
"""
# group: (its list's picture, [(the option's yellow picture, its place in that list, its small one)]); no place: our row
GROUPS = (
    ('STYLE', [('RAN', 0, 'RANDOM'), ('R_RAN', None, None), ('SRAN', 1, 'S_RANDOM'), ('MIR', 2, 'MIRROR'), ('RAN_MIR', None, 'RAN_MIR'),
               ('R_RAN_MIR', None, None), ('SRAN_MIR', None, 'S_RAN_MIR')]),
    ('GAUGE', [('A_EASY', None, None), ('EASY', 0, 'EASY'), ('HARD', 1, 'HARD'), ('EX_HARD', None, None)]),
    ('ASSIST', [('SCR', 0, 'SCRATCH'), ('5KEY', 1, '5KEYS'), ('LEGACY', 2, 'LEGACY'), ('SCR_5KEY', 3, 'SCR_5KEY'),
                ('SCR_LEGACY', 4, 'SCR_LEGACY'), ('5KEY_LEGACY', 5, '5KEY_LEGACY'), ('FULL_ASSIST', 6, 'FULL_ASSIST')]),
    ('FLIP', [('FLIP', 0, 'FLIP'), ('BATTLE', None, 'BATTLE')]),
    ('RANGE', [('HIDDEN', 6, 'HIDDEN'), ('SUDDEN', 5, 'SUDDEN'), ('SUD_HID', 7, 'SUD_HID'), ('HIDDEN_PLUS', 1, 'HID_PLUS'),
               ('SUDDEN_PLUS', 0, 'SUDDEN_PLUS'), ('SUD_HID_PLUS', 2, 'SUD_HID_PLUS'), ('LIFT', 3, 'LIFT'),
               ('LIFT_SUD_PLUS', 4, 'LIFT_SUD_PLUS')]),
    ('HISPEED', [('HIS%d_%d' % (n // 2, n % 2 * 5), n - 1, 'HIS%d_%d' % (n // 2, n % 2 * 5)) for n in range(1, 11)]))
ROWS = sum(len(options) for _, options in GROUPS)
HEAD, ROW, LIGHT = 14, 24, 3                            # the heights of a list's heading and rows; a yellow one's place in it
# names of ours: parts of others, (picture, from x, to x); the two halves of an X are the arms of a K
ARMS = ('5KEY', 41, 46), ('5KEYS', 21, 26)
LONG = {'R_RAN': [('RAN', 23, 29), ('SRAN', 23, 84)], 'R_RAN_MIR': [('RAN', 23, 29), ('SRAN_MIR', 20, 89)],
        'A_EASY': [('FULL_ASSIST', 45, 88), 4, ('EASY', 33, 66)],
        'EX_HARD': [('EASY', 34, 41), 'X', ('SRAN', 23, 28), ('HARD', 34, 68)]}
SHORT = {'R_RAN': [('RANDOM', 6, 12), ('S_RANDOM', 11, 52)], 'R_RAN_MIR': [('RAN_MIR', 5, 11), ('S_RAN_MIR', 9, 53)],
         'A_EASY': [('SCRATCH', 11, 24), ('EASY', 15, 43)], 'EX_HARD': [('EASY', 15, 21), 'X', ('SCRATCH', 19, 23), ('HARD', 15, 46)],
         'DOUBLE': [('SUDDEN', 22, 29), ('RANDOM', 33, 42), ('SUDDEN', 14, 22), ('BATTLE', 10, 17), ('BATTLE', 38, 43), ('BATTLE', 43, 49)]}
NAME = 30, 210, 83, 230                                 # the room for what is chosen under the first white key
SIDES = 2, 31, 113, 68                                  # DOUBLE's STYLE-L and STYLE-R in the arcade's picture of its keys
FAINT, ROUNDS = .12, 4                                  # less than this is no letter; letters and their light depend on each other
HALO, GAIN, LIT = 2, 3, .6                              # the light round the letters: measured on the arcade's own names
HIGH = 18                                               # a yellow picture
KEYS = 19, 24, 254, 242                                 # its picture of the keys where EMPRESS has its own, which stands there in the window

# The console's own window (0x209330), a line for each of its rows: ASSIST's of ours, in its own lettering
EASY, SCRATCH, KEYS5, BATTLE, FLIPPED, GLOW = 27, 24, 23, 25, 28, 38   # container 297
LETTERS = {'L': (BATTLE, 68, 79), 'E': (EASY, 31, 42), 'A': (SCRATCH, 28, 42), 'C': (SCRATCH, 59, 72), 'Y': (KEYS5, 60, 74), 'A-SCR': (SCRATCH, 28, 83),
           '5KEYS': (KEYS5, 25, 85), 'LIFT': ((FLIPPED, 47, 59), (FLIPPED, 59, 63), (FLIPPED, 37, 47), (BATTLE, 55, 67))}                    # where they are there
G = """
...+#####+..
.+########+.
.##########.
####+..+####
###+....+++.
###.........
###...######
###...######
###...++####
###+.....###
####+...+###
.###########
.+######+###
...#####.+##"""                                         # as in TRAINING's REGUL-SPEED, the only one in this lettering, but not narrowed
EDGE = 3                                                # of a cell
NARROW = (9, 1), (9, 1), (10, 1), (11, 0), (10, 0), (11, 0)    # LEGACY's letters in its cell: how wide, the gap after each
THIRDS = (0, 75), (74, 74), (147, 74)                   # ASSIST's three cells in the place of the game's two, one line between two of them


def lit(bar, letters):
    """The empty bar with the light that letters have round them."""
    import numpy as np
    from PIL import Image, ImageFilter
    halo = np.asarray(Image.fromarray((letters * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(HALO))) / 255.
    return bar + (255 - bar) * (halo * GAIN).clip(0, LIT)[:, :, None]


def lettering(image, plain):
    """How much of a yellow picture is letter; plain: one whose fifth column has none."""
    import numpy as np
    own, bar = (np.asarray(i.convert('RGBA')).astype(float) for i in (image, plain))
    light, bar, letters = own[:, :, :3].mean(2), np.repeat(bar[:, 5:6, :3], image.width, 1), np.zeros(own.shape[:2])
    for _ in range(ROUNDS):
        letters = np.where(own[:, :, 3] > 200, (1 - light / lit(bar, letters).mean(2).clip(1)).clip(0, 1), 0)
    letters[letters < FAINT] = 0
    return letters


def word(parts, letters, arms):
    """Letters of other names side by side; letters: how much of each point of a name's picture is one."""
    import numpy as np
    out = []
    for part in parts:
        if isinstance(part, int):
            out.append(np.zeros((HIGH, part)))
        elif part == 'X':
            half = letters(arms[0])[:, arms[1]:arms[2]]
            out += [half[:, ::-1], half]
        else:
            out.append(letters(part[0])[:, part[1]:part[2]])
    return np.concatenate(out, axis=1)


def yellow(letters, plain):
    """The letters in the middle of the yellow bar, with the light round them that the arcade's have."""
    import numpy as np
    from PIL import Image
    own = np.asarray(plain.convert('RGBA')).copy()
    on = np.where((own[:, :, 3] > 200).any(0))[0]
    own[:, on] = own[:, on[2:3]]
    mask = np.zeros(own.shape[:2])
    left = (on[0] + on[-1] + 1 - letters.shape[1]) // 2
    mask[:, left:left + letters.shape[1]] = letters
    own[:, :, :3] = (lit(own[:, :, :3].astype(float), mask) * (1 - mask[:, :, None])).round()
    return Image.fromarray(own)


def white(letters, row):
    """The letters in the middle of a list's empty row."""
    from PIL import Image
    out = row.copy()
    mask = Image.fromarray((letters * 255).astype('uint8'))
    out.paste((255, 255, 255, 255), ((row.width - mask.width) // 2, LIGHT), mask)
    return out


def pictures(arcade, there={}):
    """there: {an option of ours that this arcade has: (its picture's name, its place in the list)}.
    [the rows white on black, the same yellow, the small names yellow, DOUBLE's, the headings, STYLE-L and STYLE-R, their list's], the groups in order."""
    import numpy as np
    own_name = lambda n: there[n][0] if n in there else n
    long, short = (lambda n: arcade.image('OP_GLOW_' + own_name(n))), (lambda n: arcade.image('OP_MAIN_' + own_name(n)))
    groups = [(group, [(n, *((there[n][1], n) if n in there else (place, little))) for n, place, little in options]) for group, options in GROUPS]
    plain, small = long('EASY'), short('EASY')
    lists = {name: arcade.image('OP_WINDOW_' + name) for name, _ in GROUPS}
    lists['BATTLE'] = arcade.image('OP_WINDOW_BATTLE')
    cut = lambda name, n: lists[name].crop((0, HEAD + ROW * n, lists[name].width, HEAD + ROW * (n + 1)))
    empty = cut('GAUGE', 0)
    empty.paste((0, 0, 0, 255), (8, 3, empty.width - 8, ROW - 4))
    places = {name: (group, place) for group, options in groups for name, place, _ in options if place is not None}

    def clean(name):                                    # from its list, white on black, where it is in one
        if name not in places:
            return lettering(long(name), plain)
        return np.asarray(cut(*places[name]).convert('L').crop((0, LIGHT, empty.width, LIGHT + HIGH))) / 255.
    rows, glows, names = [], [], []
    for group, options in groups:
        for name, place, little in options:
            letters = word(LONG[name], clean, ARMS[0]) if name in LONG and name not in there else None
            glows.append(long(name) if letters is None else yellow(letters, plain))
            rows.append(cut('BATTLE', 0) if name == 'BATTLE' else cut(group, place) if place is not None else
                        white(clean(name) if letters is None else letters, empty))
            names.append(short(little) if little else yellow(word(SHORT[name], lambda n: lettering(short(n), small), ARMS[1]), small))
    both = arcade.image('OP_WINDOW_STYLE_NO_SSR')
    sides = [arcade.image('OP_CW_DP1').crop(SIDES), both.crop((0, 0, both.width, HEAD))]
    return rows + glows + names + [yellow(double(arcade), small)] + [lists[name].crop((0, 0, lists[name].width, HEAD)) for name, _ in GROUPS] + sides


def hard():
    """HARD among pictures(): in its list, yellow, and the small name."""
    row = [name for _, options in GROUPS for name, *_ in options].index('HARD')
    return ROWS + row, 2 * ROWS + row


def cut(cell, start, end):
    """A letter or a word of a cell, how much of each point is one."""
    import numpy as np
    return np.asarray(cell.convert('L')).astype(float)[EDGE:-EDGE, start:end] / 255


def legacy(part):
    """LEGACY, of the letters that there are, narrowed."""
    import numpy as np
    from PIL import Image
    rows = G.split()
    drawn, top = np.array([['.+#'.index(c) / 2 for c in row] for row in rows]), np.where((part('C') > .5).any(1))[0][0]
    g = np.zeros((part('C').shape[0], drawn.shape[1]))
    g[top:top + len(rows)] = drawn
    out = []
    for letter, (width, gap) in zip((part('L'), part('E'), g, part('A'), part('C'), part('Y')), NARROW):
        inked = np.where((letter > .3).any(0))[0]       # its strokes start and end on whole points
        small = Image.fromarray(letter[:, inked[0]:inked[-1] + 1].astype('float32')).resize((width, len(letter)), Image.BOX)
        out += [(np.asarray(small) / .85).clip(0, 1), np.zeros((len(letter), gap))]
    return np.concatenate(out, 1)


def cell(sides, letters, width, glow=None, framed=True):
    """A cell of this width that says so, white on black; with the light's picture black on yellow; not framed: only what is in it, so
    that the line's own frame and the cursor's round it stay in sight. sides: the game's cell that its left
    half is of and the one that its right half is of. SCRATCH's has the black edge on the left, KEYS5's on the right; the other
    side ends with the line that it shares with the next cell."""
    import numpy as np
    from PIL import Image
    (left, first), (right, last) = sides
    out, room, start, stop = Image.new('RGBA', (width, left.height)), width // 2, EDGE - (not first), width - EDGE + (not last)
    if framed:
        out.paste(left.crop((0, 0, room, left.height)), (0, 0))
        out.paste(right.crop((right.width - width + room, 0, right.width, right.height)), (room, 0))
    high = left.height - 2 * EDGE
    out.paste((0, 0, 0, 255), (start, EDGE, stop, EDGE + high))
    if glow:
        out.paste(glow.convert('RGBA').resize((stop - start, high), Image.BILINEAR), (start, EDGE))
    words = Image.fromarray((letters * 255).astype(np.uint8))
    out.paste((0, 0, 0, 255) if glow else (255, 255, 255, 255), (start + (stop - start - words.width + 1) // 2, EDGE), words)
    return out


def cells(native):
    """[ASSIST's line with LEGACY NOTE, what is in its three cells without their words, the same lit, LIFT for HIDDEN's cell]"""
    import numpy as np
    from PIL import Image
    images = {n: native.image(n) for n in (EASY, SCRATCH, KEYS5, BATTLE, GLOW, FLIPPED)}
    part = lambda name: cut(images[LETTERS[name][0]], *LETTERS[name][1:])
    left, right = images[SCRATCH], images[KEYS5]
    made = [(((left, True), (left, False)), part('A-SCR'), THIRDS[0][1]), (((right, False), (left, False)), part('5KEYS'), THIRDS[1][1]),
            (((right, False), (right, True)), legacy(part), THIRDS[2][1])]
    line = Image.new('RGBA', (THIRDS[-1][0] + THIRDS[-1][1], left.height))
    for (x, _), one in zip(THIRDS, made):
        line.paste(cell(*one), (x, 0))
    return [line] + [cell(sides, 0 * word, width, framed=False) for sides, word, width in made] + [cell(*one, images[GLOW], False) for one in made] + \
        [relettered(images[FLIPPED], np.concatenate([np.pad(cut(images[n], a, b), ((0, 0), (0, GAP))) for n, a, b in LETTERS['LIFT']], 1))]


# LIFT in TRAINING's cells (container 294), of the letters of their FLIP
TRAINING = 340                                          # sprites there, after which ours come (option_keys.c, training_cover)
FLIP = 77
LIFT = (36, 47), (47, 58), (58, 62), 3, 4               # F, L, I; of a T: how high F's upper stroke is, where I's stands under it
NAMES, SMALL_FLIP = 77, 61                              # container 297: its sprites; FLIP among the keys' names
SMALL_LIFT = (8, 17), (19, 28), (29, 32), 2, 3
COVERS = (53, 57, 101, 1), (77, 82, 47, 1), (204, 207, 37, .8)      # large, small, NOW SETTING: a cell, HIDDEN+ / SUDDEN+, from where its second half, how wide LIFT beside it
GAP = 1                                                 # between two letters that do not bring their own, and the two halves
INSIDE = 4                                              # columns of a cell that are its edge


def inked(cell):
    """(a cell's ground, its letters' colour, how much of each point is letter)"""
    import numpy as np
    own = np.asarray(cell.convert('RGBA')).astype(float)
    ground = np.repeat(own[:, INSIDE - 1:INSIDE], own.shape[1], 1)
    away = np.abs(own - ground).sum(2)
    away[:EDGE - 1] = away[1 - EDGE:] = away[:, :INSIDE - 1] = away[:, 1 - INSIDE:] = 0
    ink = np.unravel_index(away.argmax(), away.shape)
    return ground, own[ink], away / away[ink]


def lift(flip, letters=LIFT):
    """How much of each point of LIFT is letter, its own rows alone."""
    import numpy as np
    own = inked(flip)[2]
    (f, l, i), (bar, stem) = (own[:, a:b] for a, b in letters[:3]), letters[3:]
    rows = np.where((f > .5).any(1))[0]
    t = np.zeros(f.shape)
    t[:rows[0] + bar] = f[:rows[0] + bar]
    t[rows[0] + bar:, stem:stem + i.shape[1]] = i[rows[0] + bar:]
    gap = np.zeros((len(f), GAP))
    return np.concatenate([l, i, gap, f, gap, t], 1)[rows[0]:rows[-1] + 1]


def window_lift(native):
    """EMPRESS's own windows, container 297: LIFT for HIDDEN's cell and among the names of the keys."""
    if len(native.sprites) != NAMES:
        raise ValueError('unknown container 297')
    small = native.image(SMALL_FLIP)
    return cells(native)[-1:] + [relettered(small, lift(small, SMALL_LIFT))]


def relettered(cell, letters):
    """A cell with other letters in its middle, in its own colours."""
    import numpy as np
    from PIL import Image
    ground, ink, _ = inked(cell)
    out, (high, wide) = np.asarray(cell.convert('RGBA')).astype(float), letters.shape
    top, left = (out.shape[0] - high) // 2, (out.shape[1] - wide) // 2
    out[EDGE - 1:1 - EDGE, INSIDE - 1:1 - INSIDE] = ground[EDGE - 1:1 - EDGE, INSIDE - 1:1 - INSIDE]
    part = out[top:top + high, left:left + wide]
    part += (ink - part) * letters[:, :, None]
    return Image.fromarray(out.round().astype(np.uint8))


def training_lift(native):
    """TRAINING's LIFT and LIFT / SUDDEN+, large, small and in NOW SETTING, as this look has the others."""
    import numpy as np
    from PIL import Image
    if len(native.sprites) != TRAINING:
        raise ValueError('unknown container 294')
    word, out = lift(native.image(FLIP)), []
    for cell, both, start, wide in COVERS:
        cell, rest = native.image(cell), inked(native.image(both))[2][:, start:1 - INSIDE]
        rest = rest[:, :np.where((rest > .1).any(0))[0][-1] + 1]
        rest = rest[len(rest) // 2 - 8:len(rest) // 2 + 8]      # the stroke is a row higher and lower than the letters
        first = word if wide == 1 else (np.asarray(Image.fromarray(word.astype('float32')).resize((round(word.shape[1] * wide), len(word)), Image.BOX)) / .85).clip(0, 1)
        out += [relettered(cell, word), relettered(cell, np.concatenate([np.pad(first, ((1, 1), (0, GAP))), rest], 1))]
    return out


BUTTON = 46, 30                                         # the size of the pictures of buttons(), but for the first and the last
CROSS, CIRCLE, UP, DOWN = 274, 275, 150, 140            # EMPRESS's OPTIONS, container 193
SMALL_START, LETTER = ((327, 0), (327, 10), (324, 0), (324, 10), (327, 10)), 10      # S, T of STEREO, A, R of ARCADE there; from letter to letter
ARROW = 56                                              # rows of the arcade's TURN arrow above its word


def button(*parts):
    """Pictures beside each other in the middle of one of BUTTON's size."""
    from PIL import Image
    out = Image.new('RGBA', BUTTON)
    x = (BUTTON[0] - sum(p.width for p in parts) - 2 * (len(parts) - 1)) // 2
    for p in parts:
        out.alpha_composite(p.convert('RGBA'), (x, (BUTTON[1] - p.height) // 2))
        x += p.width + 2
    return out


def directions(up, down):
    """Up over down, as they are on the controller."""
    from PIL import Image
    up, down = (i.crop(i.getbbox()) for i in (up.convert('RGBA'), down.convert('RGBA')))
    out = Image.new('RGBA', (BUTTON[0], up.height + 2 + down.height))
    for i, y in (up, 0), (down, up.height + 2):
        out.alpha_composite(i, ((out.width - i.width) // 2, y))
    return out


RIM = .82                                               # of a button's radius: beyond it EMPRESS's are pinkish, and black in the corners


def round_only(image):
    """A button cut out as a circle, its edge grey."""
    from PIL import Image, ImageChops, ImageDraw
    image = image.convert('RGBA')

    def disc(size):
        out = Image.new('L', (image.width * 8, image.height * 8))
        x, y = (round(n * (1 - size) / 2) for n in out.size)
        ImageDraw.Draw(out).ellipse((x + 2, y + 2, out.width - x - 3, out.height - y - 3), 255)
        return out.resize(image.size, Image.BOX)
    out = Image.composite(image, image.convert('L').convert('RGBA'), disc(RIM))
    out.putalpha(ImageChops.multiply(image.getchannel('A'), disc(1)))
    return out


def pad_start():
    """START of a PlayStation controller, which EMPRESS has no picture of: a triangle, shaded as her others are."""
    import numpy as np
    from PIL import Image, ImageChops, ImageDraw
    size, fine = (22, 24), 8
    large = size[0] * fine, size[1] * fine
    corners = [(5 * fine, 6 * fine), (5 * fine, 18 * fine), (16.2 * fine, 12 * fine)]

    def shape(radius):
        out, r = Image.new('L', large), radius * fine
        draw = ImageDraw.Draw(out)
        draw.polygon(corners, 255)
        for a, b in zip(corners, corners[1:] + corners[:1]):
            draw.line((a, b), 255, round(2 * r))
            draw.ellipse((a[0] - r, a[1] - r, a[0] + r, a[1] + r), 255)
        return out

    def shade(top, foot):
        rows = np.linspace(top, foot, large[1]).astype('uint8')
        return Image.fromarray(np.repeat(rows[:, None], large[0], 1)).convert('RGBA')
    out = Image.new('RGBA', large)
    out.paste((12, 12, 14, 255), (0, 0), shape(4.6))
    out.paste(shade(236, 150), (0, 0), shape(3.4))
    out.paste(shade(118, 66), (0, 0), ImageChops.offset(shape(2), -fine // 2, fine // 2))
    return out.resize(size, Image.LANCZOS)


def named_start(start, options):
    """START of a beatmania controller over its name in the small letters of EMPRESS's OPTIONS."""
    from PIL import Image
    letters = [options.image(n).convert('RGBA').crop((x, 0, x + LETTER, 11)) for n, x in SMALL_START]
    out = Image.new('RGBA', (LETTER * len(letters), 34))
    image = start.resize((round(start.width * 22 / start.height), 22), Image.LANCZOS)
    out.alpha_composite(image, ((out.width - image.width) // 2, 0))
    for i, letter in enumerate(letters):
        out.alpha_composite(letter, (i * LETTER, out.height - letter.height))
    return out


def buttons(options, keypads, start, howto):
    """What moves, selects and goes back on the settings pages, of a PlayStation controller and then of a beatmania one, and START of each:
    options is EMPRESS's container of them, keypads her small ones with the white and the black keys lit."""
    from PIL import Image, ImageEnhance, ImageOps
    small = lambda image, height: image.resize((round(image.width * height / image.height), height), Image.LANCZOS)
    arrow = howto.image('TURN_R').convert('RGBA')
    arrow = arrow.crop((0, 0, arrow.width, ARROW))
    arrow = small(arrow.crop(arrow.getbbox()), 24)
    turn = button(arrow, small(howto.image('TURN_T').convert('RGBA'), BUTTON[1]), ImageOps.flip(ImageOps.mirror(arrow)))
    keys = [button(k.resize((k.width * 2, k.height * 2), Image.NEAREST)) for k in keypads]
    one = lambda n: button(round_only(options.image(n)))
    way = lambda n: ImageEnhance.Brightness(options.image(n)).enhance(1.7)
    return [directions(way(UP), way(DOWN)), one(CIRCLE), one(CROSS), turn, *keys, button(pad_start()), named_start(start.convert('RGBA'), options)]


def double(arcade):
    """DOUBLE's small letters."""
    small = lambda n: arcade.image('OP_MAIN_' + n)
    return word(SHORT['DOUBLE'], lambda n: lettering(small(n), small('EASY')), ARMS[1])


def keys(arcade):
    """The picture of the keys, with DOUBLE where the arcade has BATTLE: that is what this key does in the game."""
    from PIL import Image
    out, auto = arcade.image('OP_CW'), arcade.image('OP_WINDOW_AUTO')
    letters = [out.crop((a, 233, b, 243)) for a, b in ((240, 249), (37, 44), (66, 71), (72, 79))]
    letters[1:1] = [auto.crop((a, 4, b, 14)) for a, b in ((56, 66), (42, 50))]
    left, top, right, bottom = NAME
    out.paste((172, 172, 172, 255), (left, 233, right, 243))
    x = (left + right - sum(i.width for i in letters)) // 2
    for i in letters:
        out.paste(i, (x, 233))
        x += i.width
    out.paste((0, 0, 0, 255), NAME)
    mask = Image.fromarray((double(arcade) * 102).astype('uint8'))
    out.paste((255, 255, 255, 255), ((left + right - mask.width) // 2, top + 1), mask)
    return out.crop((KEYS[0], KEYS[1], KEYS[0] + KEYS[2], KEYS[1] + KEYS[3]))
