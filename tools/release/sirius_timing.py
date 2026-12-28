"""FAST and SLOW beside the judgements on the result screen. The arcade counts neither: plates of its own (1P_GOOD ..) with the
words set in its letters. The numbers are drawn by the runtime (result_timing in fast_slow.c)."""
from dataclasses import replace

from sirius_rows import spread
from sirius_traces import cleared

WIDTH, TOP, SIZE = 130, 6, 10                           # of a plate; where its word stands, its rows
WORD, PLAIN, GAP = (6, 3, 86, 20), 90, 3                # on 1P_GOOD: around its word, a column without
STEP, EDGE = 161, 7                                     # from a judgement's plate to the one beside it; before its word
ROWS = {'FAST': 'GOOD', 'SLOW': 'BAD'}                  # beside which


def strokes(image, box):
    """The shape of an arcade word's letters, without what is behind them."""
    from PIL import Image, ImageChops
    part = image.crop(box)
    r, g, b = part.convert('RGB').split()
    light = ImageChops.darker(r, ImageChops.darker(g, b)).point(lambda v: max(0, min(255, (v - 100) * 255 // 150)))
    return ImageChops.multiply(light, part.getchannel('A')) if part.mode == 'RGBA' else light


def letters(art):
    """F, A, S, T, L, O and W. F and L are parts of the E in GREAT, W is the M of MISS COUNT upside down."""
    from PIL import Image
    great, good, miss = art.image('1P_GRE'), art.image('1P_GOOD'), art.image('NR_MISSCOUNT')
    e = strokes(great, (39, TOP, 50, TOP + SIZE))
    f, l = e.copy(), e.copy()
    f.paste(0, (2, 6, 11, SIZE))
    l.paste(0, (2, 0, 11, SIZE - 2))
    return {'A': strokes(great, (51, TOP, 62, TOP + SIZE)), 'T': strokes(great, (62, TOP, 76, TOP + SIZE)), 'O': strokes(good, (27, TOP, 38, TOP + SIZE)),
            'S': strokes(miss, (15, 1, 27, 1 + SIZE)), 'W': strokes(miss, (1, 1, 11, 1 + SIZE)).transpose(Image.Transpose.FLIP_TOP_BOTTOM), 'F': f, 'L': l}


def word(text, shapes):
    from PIL import Image
    out, x = Image.new('L', (100, SIZE)), 0
    for c in text:
        shape = shapes[c].crop(shapes[c].getbbox())
        out.paste(shape, (x, shapes[c].getbbox()[1]))
        x += shape.width + GAP - 1
    return out.crop((0, 0, x - GAP + 1, SIZE))


def plate(image, shape, second):
    """An arcade plate with this word for its own; second: the right player's, whose words stand at the other end."""
    from PIL import Image, ImageChops
    left, top, right, bottom = WORD
    box, plain = ((image.width - right, top, image.width - left, bottom), image.width - PLAIN) if second else (WORD, PLAIN)
    out = spread(cleared(image.copy(), box, plain), WIDTH, image.width // 2)
    x = WIDTH - EDGE - shape.width if second else EDGE
    out.paste((0, 0, 0, 255), (x + 1, TOP + 1), shape.point(lambda v: v // 2))
    out.paste((255, 255, 255, 255), (x, TOP), shape)
    return out


def plates(arcade, tools):
    """Beside each GOOD and BAD plate that slides in, FAST and SLOW with it."""
    shapes = letters(arcade)
    made = {}
    for failed in '', 'FAILED_':
        for player in '1P_', '2P_':
            for text, beside in ROWS.items():
                own = arcade.sprites[failed + player + beside]
                name = failed + player + text
                arcade.sprites[name] = tools.Sprite(plate(own.image, word(text, shapes), player == '2P_'))
                made[id(own)] = arcade.sprites[name], player == '2P_'
    for a in arcade.reached():
        new = []
        for r in a.records:
            new.append(r)
            if id(r.what) in made:
                sprite, second = made[id(r.what)]
                new.append(replace(r, what=sprite, keys=[list(k) for k in r.keys]).moved(r.what.image.width - STEP - WIDTH if second else STEP, 0))
        a.records = new
