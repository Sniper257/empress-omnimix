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
# names of ours: parts of others, (picture, from x, to x, down); the two halves of an X are the arms of a K
ARMS = ('5KEY', 41, 46), ('5KEYS', 21, 26)
LONG = {'R_RAN': [('RAN', 23, 30), ('SRAN', 22, 83)], 'R_RAN_MIR': [('RAN', 23, 30), ('SRAN_MIR', 20, 89)],
        'A_EASY': [('FULL_ASSIST', 45, 88, -1), 4, ('EASY', 33, 66)],
        'EX_HARD': [('EASY', 34, 41), 'X', ('SRAN', 22, 27), ('HARD', 34, 68)]}
SHORT = {'R_RAN': [('RANDOM', 6, 12), ('S_RANDOM', 10, 52)], 'R_RAN_MIR': [('RAN_MIR', 5, 11), ('S_RAN_MIR', 9, 53)],
         'A_EASY': [('SCRATCH', 11, 24), ('EASY', 15, 43)], 'EX_HARD': [('EASY', 15, 21), 'X', ('SCRATCH', 19, 23), ('HARD', 15, 46)],
         'DOUBLE': [('SUDDEN', 22, 29), ('RANDOM', 33, 42), ('SUDDEN', 14, 22), ('BATTLE', 10, 17), ('BATTLE', 38, 43), ('BATTLE', 43, 49)]}
NAME = 30, 210, 83, 230                                 # the room for what is chosen under the first white key
SIDES = (2, 58), 32, 55, 13                             # DOUBLE's two headings of STYLE in the arcade's picture of its keys: lefts, top, size
KEYS = 28, 17, 254, 242                                 # the arcade's picture of the keys where EMPRESS has its own


def lettering(image, plain):
    """How much of a yellow picture is letter; plain: one whose fifth column has none."""
    import numpy as np
    own, bar = (np.asarray(i.convert('RGBA')).astype(float) for i in (image, plain))
    light, under = own[:, :, :3].mean(2), bar[:, 5:6, :3].mean(2)
    return np.where(own[:, :, 3] > 200, (1 - light / under.clip(1)).clip(0, 1), 0)


def word(parts, pictures, plain, arms):
    """Letters of other names side by side."""
    import numpy as np
    out = []
    for part in parts:
        if isinstance(part, int):
            out.append(np.zeros((plain.height, part)))
        elif part == 'X':
            half = lettering(pictures(arms[0]), plain)[:, arms[1]:arms[2]]
            out += [half[:, ::-1], half]
        else:
            out.append(np.roll(lettering(pictures(part[0]), plain)[:, part[1]:part[2]], sum(part[3:]), axis=0))
    return np.concatenate(out, axis=1)


def yellow(letters, plain):
    """The letters in the middle of the yellow bar, with the light round them that the arcade's have."""
    import numpy as np
    from PIL import Image, ImageFilter
    own = np.asarray(plain.convert('RGBA')).copy()
    on = np.where((own[:, :, 3] > 200).any(0))[0]
    own[:, on] = own[:, on[2:3]]
    mask = np.zeros(own.shape[:2])
    left = (on[0] + on[-1] + 1 - letters.shape[1]) // 2
    mask[:, left:left + letters.shape[1]] = letters
    halo = np.asarray(Image.fromarray((mask * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.6))) / 255.
    colours = own[:, :, :3].astype(float)
    colours += (255 - colours) * (halo * 1.6).clip(0, .8)[:, :, None]
    own[:, :, :3] = (colours * (1 - mask[:, :, None])).round()
    return Image.fromarray(own)


def white(letters, row):
    """The letters in the middle of a list's empty row."""
    from PIL import Image
    out = row.copy()
    mask = Image.fromarray((letters * 255).astype('uint8'))
    out.paste((255, 255, 255, 255), ((row.width - mask.width) // 2, LIGHT), mask)
    return out


def pictures(arcade):
    """[the rows white on black, the same yellow, the small names yellow, DOUBLE's, the headings, STYLE-L and STYLE-R], the groups in order."""
    long, short = (lambda n: arcade.image('OP_GLOW_' + n)), (lambda n: arcade.image('OP_MAIN_' + n))
    plain, small = long('EASY'), short('EASY')
    lists = {name: arcade.image('OP_WINDOW_' + name) for name, _ in GROUPS}
    lists['BATTLE'] = arcade.image('OP_WINDOW_BATTLE')
    cut = lambda name, n: lists[name].crop((0, HEAD + ROW * n, lists[name].width, HEAD + ROW * (n + 1)))
    empty = cut('GAUGE', 0)
    empty.paste((0, 0, 0, 255), (8, 3, empty.width - 8, ROW - 4))
    rows, glows, names = [], [], []
    for group, options in GROUPS:
        for name, place, little in options:
            letters = word(LONG[name], long, plain, ARMS[0]) if name in LONG else None
            glows.append(long(name) if letters is None else yellow(letters, plain))
            rows.append(cut('BATTLE', 0) if name == 'BATTLE' else cut(group, place) if place is not None else
                        white(lettering(long(name), plain) if letters is None else letters, empty))
            names.append(short(little) if little else yellow(word(SHORT[name], short, small, ARMS[1]), small))
    sides = [arcade.image('OP_CW_DP1').crop((left, SIDES[1], left + SIDES[2], SIDES[1] + SIDES[3])) for left in SIDES[0]]
    return rows + glows + names + [yellow(double(arcade), small)] + [lists[name].crop((0, 0, lists[name].width, HEAD)) for name, _ in GROUPS] + sides


def double(arcade):
    """DOUBLE's small letters."""
    small = lambda n: arcade.image('OP_MAIN_' + n)
    return word(SHORT['DOUBLE'], small, small('EASY'), ARMS[1])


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
