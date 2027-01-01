"""The open source projects behind SIRIUS PS2, and a disclaimer, in the SIRIUS arcade's credits before its copyright: headings and names
like the others, of letters taken from their pictures, on the player's machine."""
from dataclasses import replace

THANKS = (('LAUNCHER & EXTRA FEATURES', ('EMPRESS MEGAMIX (marysiamzawka)', 'PS2 IIDX ReMOD Patcher (RetroGamerMatsu)', 'MEGAMIX Fix Patcher (saboten731)')),
          ('CONSOLE TOOLS', ('ps2sdk, gsKit (ps2dev)', 'FatFs (ChaN)', 'mmceman', 'ps2-packer (Nicolas Noble)', '2dx-gsm (aixxe)')),
          ('IMPORT TOOLS', ('bemaniutils (DragonMinded)', 'blowfish (Jashandeep Sohi)')),
          ('', ('Not affiliated with or endorsed by', 'any of these projects', 'Please do not send them your bug reports', 'or your lawyers')))
ROLL, NEXT, STILL = 'X_STAFF', 'COPYRIGHT', 114         # the names' animation, what comes after them, and how far below the last one
NAME, ROW, HEADING = 37, 46, 124                        # rows from a heading to its first name, from name to name, from the last to a heading
# letter: a name's picture, the columns it is in, the row under its line
LETTERS = {'a': ('CS_TEAM', 105, 118), 'd': ('TOMOHIDE_IZUMI', 75, 88), 'o': ('TOMOHIDE_IZUMI', 44, 57), 'K': ('KAGEYAMA', 74, 85), 'g': ('RINA_YUGI', 75, 88),
           'e': ('CS_TEAM', 16, 29), 'y': ('TOMOKO_SHINODA_SLC', 419, 430, 21), 'm': ('KAGEYAMA', 154, 172), 's': ('ATSUSHI_KONDO', 45, 53), 'h': ('GYO_EGUCHI', 102, 113),
           'i': ('KOTERA', 15, 18), 't': ('CS_TEAM', 45, 52), 'k': ('FUKUTOMI_WAVE', 24, 33), 'N': ('AONISAI', 37, 50), 'u': ('FUKUTOMI_WAVE', 11, 22),
           'r': ('KOTERA', 74, 79), 'n': ('BAN', 30, 41), 'D': ('LED', 34, 48), 'c': ('GYO_EGUCHI', 88, 100), 'b': ('MANABU_KOMATSU', 62, 75), 'A': ('MAD_CHILD', 20, 35),
           'R': ('RINA_YUGI', 1, 12), 'j': ('WATANABE_K', 38, 43), 'J': ('TAKESHI_JONISHI', 80, 89), 'F': ('FUKUTOMI_WAVE', 1, 10), 'E': ('LED', 17, 26),
           'G': ('GYO_EGUCHI', 1, 18), 'O': ('AONISAI', 18, 35), 'I': ('MAD_CHILD', 89, 92), 'S': ('CS_TEAM', 183, 194), 'C': ('MAD_CHILD', 57, 73),
           'M': ('M_PROJECT', 1, 18), 'P': ('M_PROJECT', 27, 38), 'w': ('WAC', 2, 19, 16), 'X': ('CS_TEAM', 147, 160), 'l': ('TOMOKO_SHINODA_SLC', 201, 203, 21),
           'v': ('TOMOKO_SHINODA_SLC', 204, 216, 21), 'p': ('TOMOKO_SHINODA_SLC', 378, 391, 21), 'z': ('TOMOHIDE_IZUMI', 160, 169),
           '(': ('TOMOKO_SHINODA_SLC', 176, 183, 21), ')': ('TOMOKO_SHINODA_SLC', 432, 439, 21), '-': ('M_PROJECT', 19, 26), ',': ('SACHIKO_HANAI_YCO', 224, 228, 21),
           '2': ('COPYRIGHT', 39, 50, 21), '0': ('COPYRIGHT', 51, 62, 21), '1': ('2DX_STAFF', 166, 171)}
HEADINGS = {'E': ('EXECUTIV', 1, 12), 'X': ('EXECUTIV', 13, 25), 'C': ('EXECUTIV', 38, 49), 'U': ('EXECUTIV', 50, 61), 'T': ('EXECUTIV', 62, 74), 'I': ('EXECUTIV', 75, 77),
            'P': ('EXECUTIV', 108, 119), 'R': ('EXECUTIV', 120, 131), 'O': ('EXECUTIV', 132, 143), 'S': ('S_DESIGN', 1, 12), 'N': ('S_DESIGN', 37, 48),
            'A': ('PROGRAM', 61, 72), 'M': ('PROGRAM', 73, 85), 'H': ('M_ENGINE', 38, 49), 'L': ('M_ENGINE', 101, 112), '&': ('NEWSONG_COMP_REMIX_ARRANGE', 323, 330)}
SCREEN = 480
LINE, HIGH = 20, 26                                     # the row under the letters' line in a name's picture, its rows
SMALL = 6                                               # the first row of letters without anything above
UPRIGHT = 'adghilmnquHIMNUdJ', 'bhiklmnprBDEFHIKLMNPRuU'     # with an upright line at the right, at the left: two of them stand farther apart


def brightness(image):
    import numpy as np
    a = np.asarray(image.convert('RGBA')).astype(float)
    return a[:, :, :3].max(2) * a[:, :, 3] / 255


def alone(ink, first, last):
    """A letter between two columns, without what the ones beside it put there."""
    import numpy as np
    out, side = np.zeros((ink.shape[0], last - first + 2)), (last - first) // 3
    left = [(y, x + first + side) for y, x in zip(*np.nonzero(ink[:, first + side:last - side] > 110))]
    seen = set(left)
    while left:
        y, x = left.pop()
        out[y, x - first + 1] = ink[y, x]
        if ink[y, x] > 110:                             # softer points end it
            for at in ((y + a, x + b) for a in (-1, 0, 1) for b in (-1, 0, 1)):
                if at not in seen and 0 <= at[0] < ink.shape[0] and max(0, first - 1) <= at[1] < min(last + 1, ink.shape[1]):
                    seen.add(at)
                    left.append(at)
    return out


class Letters:
    """picture: gives one of the arcade's by its name; table: LETTERS, or another arcade's."""
    def __init__(self, picture, table=LETTERS):
        self.picture, self.table, self.kept = picture, table, {}

    def __getitem__(self, letter):
        if letter not in self.kept:
            self.kept[letter] = self.taken(*self.table[letter]) if letter in self.table else self.drawn(letter)
        return self.kept[letter]

    def taken(self, name, first, last, line=LINE):
        import numpy as np
        ink = brightness(self.picture(name))
        letter = alone(ink * 255 / np.maximum(ink.max(1, keepdims=True), 110), first, last)     # 2DX_STAFF gets darker further down
        out = np.zeros((HIGH, letter.shape[1]))
        top = LINE - line
        for y in range(letter.shape[0]):
            if 0 <= y + top < HIGH:
                out[y + top] = letter[y]
        return out

    def drawn(self, letter):
        """Those that no name has, of others: x is a small X, f a j the other way round with t's bar, 3 the top of 2 twice,
        7 the bar of 2 with a line as thick as it."""
        import numpy as np
        from PIL import Image, ImageDraw
        if letter == 'x':
            big = self['X'][1:LINE]
            wide = round(big.shape[1] * .8)
            small = np.asarray(Image.fromarray(big.astype('float32')).resize((wide, LINE - SMALL), Image.LANCZOS))
            out = np.zeros((HIGH, wide))
            out[SMALL:LINE] = np.where(small > 40, small * 1.25, 0).clip(0, 255)
            return out
        if letter == 'f':
            turned, bar = self['j'][SMALL:25][::-1, ::-1], self['t']
            out = np.zeros((HIGH, bar.shape[1] + 1))
            out[1:20, 1:1 + turned.shape[1]] = turned[:19, :out.shape[1] - 1]
            rows = slice(SMALL - 1, SMALL + 3)
            out[rows, :bar.shape[1]] = np.maximum(out[rows, :bar.shape[1]], bar[rows])
            return out
        if letter == '7':
            bar = self['2'][LINE - 3:LINE][::-1]
            wide, fine = bar.shape[1], 8
            shape, right, left = Image.new('L', (wide * fine, HIGH * fine)), wide - 1.3, 3.6
            ImageDraw.Draw(shape).polygon([(x * fine, y * fine) for x, y in ((right - 2.7, 2), (right, 2), (left + 2.7, LINE - .5), (left, LINE - .5))], fill=255)
            out = np.asarray(shape.resize((wide, HIGH), Image.BOX)).astype(float)
            out[1:4] = np.maximum(out[1:4], bar)
            return out
        two, half = self['2'], LINE // 2 + 1
        out = np.zeros_like(two)
        out[1:half] = two[1:half]
        out[half - 1:LINE] = np.maximum(out[half - 1:LINE], two[1:half][::-1])
        return out


def name(letters, text):
    """A name's picture: white, with the dark edge that theirs have."""
    import numpy as np
    from PIL import Image
    placed, x, last = [], 1, ''
    for letter in text:
        if letter == ' ':
            x, last = x + 8, ''
            continue
        ink = letters[letter]
        x += 0 if not last else 2 if last in UPRIGHT[0] and letter in UPRIGHT[1] else 1
        placed.append((x - 1, ink))
        x, last = x + ink.shape[1] - 2, letter
    line = np.zeros((HIGH, x + 1))
    for at, ink in placed:
        line[:, at:at + ink.shape[1]] = np.maximum(line[:, at:at + ink.shape[1]], ink[:, :line.shape[1] - at])
    around = np.pad(line, 1)
    edge = np.max([around[1 + a:HIGH + 1 + a, 1 + b:line.shape[1] + 1 + b] for a in (-1, 0, 1) for b in (-1, 0, 1)], 0)
    alpha = np.where(line > 0, 255, edge)
    return Image.fromarray(np.dstack([line] * 3 + [alpha]).round().clip(0, 255).astype(np.uint8))


def heading(picture, text, table=HEADINGS):
    from PIL import Image
    parts, x = [], 0
    for letter in text:
        if letter == ' ':
            x += 6
            continue
        sprite, first, last = table['E' if letter == 'F' else letter]
        part = picture(sprite).convert('RGBA').crop((first - 1, 0, last + 1, 12))
        if letter == 'F':                               # no heading has one: E without its lower line
            part.paste(0, (0, 8, part.width, 12))
            for y in 8, 9, 10:
                part.paste(part.crop((0, 4, 4, 5)), (0, y))
            part.paste(part.getpixel((3, 3)), (0, 11, 4, 12))
        parts.append((x, part))
        x += last - first + 1
    out = Image.new('RGBA', (x + 1, 12))
    for at, part in parts:
        out.alpha_composite(part, (at, 0))
    return out


def lines(picture, letters, headings=HEADINGS):
    """Their pictures, each with how far its first row is below the last name's."""
    y = 0
    for title, names in THANKS:
        y += HEADING
        if title:
            yield heading(picture, title, headings), y
        for n, text in enumerate(names):
            y += ROW if n else NAME if title else 0
            yield name(letters, text), y


def added(arcade, sprite):
    """The roll with them in it, as long as before and so a little faster. sprite: makes one of a picture."""
    roll = arcade.animations[ROLL]
    top = lambda r: r.keys[0][0][2] - r.pivot[1]
    after = next(r for r in roll.records if arcade.named(r) == NEXT)
    mould, last = roll.records[0], top(after) - STILL
    new = []
    for image, more in lines(arcade.image, Letters(arcade.image)):
        middle = image.width // 2, image.height // 2
        new.append(replace(mould, what=sprite(image), pivot=middle, keys=[[(mould.start, 320, last + more + middle[1], 0)], *mould.keys[1:]]))
    first = top(after)
    roll.records = [r.moved(0, more) if top(r) >= first else r for r in roll.records] + new
    middle = roll.middle = roll.middle[0], roll.middle[1] + (more + 1) // 2
    way = next(r for a in arcade.animations.values() for r in a.records if r.what is roll)
    (start, x, y0, z), (end, _, y1, _) = way.keys[0]
    begin, far = y0 - way.pivot[1], y0 - y1 + more      # where it starts under the screen, how far it goes: past the new ones too
    way.pivot = way.pivot[0], middle[1]
    way.keys[0] = [(start, x, begin + middle[1], z), (end, x, begin + middle[1] - far, z)]
    for r in roll.records:                              # each only while it is on the screen
        at = lambda y: round((begin + top(r) - y) * (end - start) / far)
        r.start, r.end = max(r.start, at(SCREEN) - 4), min(r.end, at(-r.what.image.height) + 4)
