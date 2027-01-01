"""Words in the letters of the Resort Anthem arcade: its mode names (Letters), for the modes that it has no name of, and its screens'
titles (Titles), a thick word and a thin one. They are put together from the letters of the names it has; the few that no name holds
are made of others or drawn as thick as they are."""
from functools import lru_cache

NAMES = {'beginner': 'BEGINNER', 'expert': 'EXPERT', 'hazard': 'HAZARD', 'league': 'LEAGUE', 'premium_free': 'PREMIUMFREE', 'standard': 'STANDARD',
         'story': 'STORY', 'tutorial': 'TUTORIAL'}
DARK = 110                                              # brighter than this is a letter's white edge
WIDEST = 260                                            # a name beside the list: the arcade's PREMIUM FREE, whose letters are narrower too
GAP = 2.6                                               # between two letters, pixels
SPACE = .3                                              # of the height
LARGE, SMALL = 1, 21 / 51                               # the names beside the list, and in it
EDGE = {LARGE: (3, 2.2), SMALL: (2, 1.6)}               # the white edge round a word: how wide; its shadow


def parts(mask):
    """The connected parts of a mask, from left to right: [(x, y, part)]."""
    import numpy as np
    left, out = mask.copy(), []
    while left.any():
        y, x = np.argwhere(left)[0]
        seen, todo = np.zeros_like(left), [(y, x)]
        seen[y, x] = True
        while todo:
            y, x = todo.pop()
            for b, a in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1), (y - 1, x - 1), (y + 1, x + 1), (y - 1, x + 1), (y + 1, x - 1)):
                if 0 <= b < left.shape[0] and 0 <= a < left.shape[1] and left[b, a] and not seen[b, a]:
                    seen[b, a] = True
                    todo.append((b, a))
        left &= ~seen
        rows, columns = np.flatnonzero(seen.any(1)), np.flatnonzero(seen.any(0))
        out.append((columns[0], rows[0], seen[rows[0]:rows[-1] + 1, columns[0]:columns[-1] + 1]))
    return sorted(out, key=lambda p: p[0])


def core(image):
    """How much of each pixel is a letter's black, 0..1."""
    import numpy as np
    a = np.asarray(image.convert('RGBA')).astype(float)
    return np.where(a[:, :, 3] > 200, np.clip((255 - a[:, :, :3].max(2)) / 255, 0, 1), 0)


class Letters:
    def __init__(self, art):
        import numpy as np
        self.of, tops, ends = {}, [], []
        for name, word in NAMES.items():
            ink = core(art.image('bn_' + name))
            found = [p for p in parts(ink > 1 - DARK / 255) if p[2].sum() > 12]
            if len(found) != len(word):
                continue
            for letter, (x, y, shape) in zip(word, found):
                h, w = shape.shape
                y0, x0 = max(0, y - 1), max(0, x - 1)
                room = np.zeros((ink.shape[0] + 2, w + 2))
                around = np.zeros((h + 2, w + 2), bool)     # with the grey of its own edge, not its neighbours'
                for dy in range(3):
                    for dx in range(3):
                        around[dy:dy + h, dx:dx + w] |= shape
                near = ink[y0:y + h + 1, x0:x + w + 1]
                near = near * around[y0 - y + 1:, x0 - x + 1:][:near.shape[0], :near.shape[1]]
                room[y0:y0 + near.shape[0], :near.shape[1]] = near
                self.of.setdefault(letter, room)
                tops.append(y)
                ends.append(y + h)
        self.top, self.end = min(tops), max(ends)
        self.made()

    def made(self):
        import numpy as np
        o = self.of['O'].copy()
        h, w = o.shape
        middle, x = (self.top + self.end) / 2, np.arange(w)[None] - w / 2
        y = np.arange(h)[:, None] - middle
        o[(x > 0) & (np.abs(y) < x * .72)] = 0
        self.of['C'] = o
        self.of['V'] = self.drawn('V')
        self.of['&'] = self.drawn('&')

    def drawn(self, letter):
        import numpy as np
        import sirius_letters
        stem = np.median([(row > .5).sum() for row in self.of['I'][self.top + 4:self.end - 4]])
        high = self.end - self.top
        mask = np.asarray(sirius_letters.mask(letter, high, stem * sirius_letters.HEIGHT / high / sirius_letters.STROKE)).astype(float) / 255
        mask = mask[np.flatnonzero(mask.any(1))[0]:][:high]
        out = np.zeros((self.of['O'].shape[0], mask.shape[1]))
        out[self.top:self.top + mask.shape[0]] = mask
        return out

    @lru_cache(None)
    def written(self, word, size=LARGE):
        """A name as the arcade's are: black with a white edge and a soft shadow, cut to what it covers."""
        import numpy as np
        from PIL import Image, ImageFilter
        from sirius_letters import CLOSER, HEIGHT
        x, places = 6., []
        for k, c in enumerate(word):
            x -= CLOSER.get(word[k - 1:k + 1], 0) * .6 * (self.end - self.top) / HEIGHT if k else 0
            if c == ' ':
                x += (self.end - self.top) * SPACE
                continue
            places.append((round(x), self.of[c]))
            x += self.of[c].shape[1] - 2 + (GAP if size == LARGE else 2 * GAP)
        h = next(iter(self.of.values())).shape[0] + 8
        ink = np.zeros((h, round(x) + 10))
        for at, letter in places:
            part = ink[4:4 + letter.shape[0], at:at + letter.shape[1]]
            np.maximum(part, letter, out=part)
        black = Image.fromarray(np.uint8(ink * 255))
        if size == LARGE and black.width > WIDEST:
            black = black.resize((WIDEST, h), Image.LANCZOS)
        elif size != LARGE:
            small = black.resize((round(black.width * size), round(black.height * size)), Image.LANCZOS)
            black = Image.new('L', (small.width + 8, small.height + 8))
            black.paste(small, (4, 4))
        wide, soft = EDGE[size]
        edge = black.filter(ImageFilter.MaxFilter(2 * (wide // 2) + 3)).filter(ImageFilter.GaussianBlur(.6)).point(lambda v: min(255, v * 3 // 2))
        shadow = edge.filter(ImageFilter.GaussianBlur(soft)).point(lambda v: v * 2 // 3)
        out = Image.new('RGBA', black.size)
        out.putalpha(shadow)
        out = Image.composite(Image.new('RGBA', black.size, (255, 255, 255, 255)), out, edge)
        out.paste((0, 0, 0, 255), (0, 0), black)
        return out.crop(out.getchannel('A').point(lambda v: 255 * (v > 24)).getbbox())


LINES, PITCH, AS_HIGH = (0, 27), 21, .86                # EMPRESS's text beside the list: where its lines begin; the arcade's, and how high it is to hers


def plain(own):
    """A text of EMPRESS's beside the list as this arcade's are, in the same typeface: smaller, white with a black edge and a soft shadow."""
    from PIL import Image, ImageChops, ImageFilter
    own = own.convert('RGBA')
    ink = ImageChops.multiply(own.getchannel('G').point(lambda v: min(255, v * 255 // 195)), own.getchannel('A'))
    high = LINES[1] - 2
    lines = [line for line in (ink.crop((0, y, own.width, y + high)) for y in LINES if y < own.height) if line.getbbox()]
    white = Image.new('L', (round(own.width * AS_HIGH) + 4, PITCH * len(lines) + 6))
    for n, line in enumerate(lines):
        white.paste(line.resize((round(own.width * AS_HIGH), round(high * AS_HIGH)), Image.LANCZOS), (1, 1 + PITCH * n))
    edge = white.filter(ImageFilter.MaxFilter(3))
    shadow = ImageChops.offset(edge, 1, 1).filter(ImageFilter.GaussianBlur(1.2)).point(lambda v: v * 3 // 4)
    return Image.merge('RGBA', (*[white] * 3, ImageChops.lighter(edge, shadow)))


THICK = {'dan_select': {'title_dan': 'CLASS'}, 'mode': {'title_mode': 'MODE'}, 'mselect': {'title_music': 'MUSIC'}, 'story_result': {'title_story': 'STORY'},
         'league': {'title_league': 'LEAGUE'}, 'tour': {'t_world': 'WORLD', 't_japan': 'JAPAN'}}
THIN = {'mode': {'title_select': 'SELECT'}, 'story_result': {'title_result': 'RESULT'}, 'league': {'title_status': 'STATUS'}, 'tour': {'t_tour': 'TOUR'}}
CAP = 18                                                # a title letter's height
PART = .55                                              # more of a pixel than this is a letter
NEARER = {'TA': 2, 'AT': 2, 'AV': 2, 'VA': 2, 'AY': 2, 'LY': 2, 'RY': 1, 'LT': 1}
DRAWN = {                                               # width and lines, as parts of the height, for thick and thin alike
    'V': (.76, (((0, 0), (.5, 1)), ((1, 0), (.5, 1)))),
    'K': (.62, (((0, 0), (0, 1)), ((.95, 0), (.05, .62)), ((.3, .42), (1, 1)))),
    'X': (.64, (((0, 0), (1, 1)), ((1, 0), (0, 1)))),
    'Z': (.56, (((0, 0), (1, 0)), ((1, 0), (0, 1)), ((0, 1), (1, 1)))),
    '-': (.4, (((0, .5), (1, .5)),)), 'F': (.5, (((0, 0), (0, 1)), ((0, 0), (1, 0)), ((0, .48), (.85, .48))))}
FINE = 8


def cut(ink, count):
    """The letters of a word: `count` parts, each with the grey of its own edge."""
    import numpy as np
    mask = ink > PART
    found = [p for p in parts(mask) if p[2].sum() > 12]
    while len(found) < count:                           # two that touch: apart where there is least of them
        x, _, part = max(found, key=lambda p: p[2].shape[1])
        wide = part.shape[1]
        mask[:, x + wide // 4 + int(ink[:, x + wide // 4:x + wide - wide // 4].sum(0).argmin())] = False
        found = [p for p in parts(mask) if p[2].sum() > 12]
    solid = np.zeros((count, *ink.shape))
    for n, (x, y, part) in enumerate(found):
        solid[n, y:y + part.shape[0], x:x + part.shape[1]] = part
    out = []
    for n, letter in enumerate(solid):
        near = np.lib.stride_tricks.sliding_window_view(np.pad(letter, 1), (3, 3)).max((2, 3))
        others = np.delete(solid, n, 0).max(0) if count > 1 else 0
        own = ink * (near > 0) * (others == 0)
        columns = np.flatnonzero(own.max(0) > .08)
        out.append(own[:, columns[0]:columns[-1] + 1])
    return out


class Titles:
    """The two words of a screen's title. arts: a file of the arcade's by its name (resort_screens.py)."""
    def __init__(self, arts):
        import numpy as np
        self.thick, self.thin = {}, {}
        for file in dict.fromkeys((*THICK, *THIN)):
            art = arts(file)
            for letters, names in (self.thick, THICK), (self.thin, THIN):
                for picture, word in names.get(file, {}).items():
                    a = np.asarray(art.image(picture)).astype(float) / 255
                    light = a[:, :, 0] if (a[:, :, 0] * a[:, :, 3]).max() > .5 else 1      # white or orange letters, or black ones
                    for c, letter in zip(word, cut(a[:, :, 3] * light, len(word))):
                        letters.setdefault(c, level(letter))
            if file == 'mode':
                modes = Letters(art)
        for c in 'BDGHIMNPVY&':
            if c not in self.thin and c in modes.of:
                self.thin[c] = level(modes.of[c][modes.top:modes.end], sharp=True)
        bold = self.thick
        bold['F'], bold['B'] = bold['E'].copy(), np.maximum(bold['P'], bold['P'][::-1])
        stem = self.stem = stroke(bold['I']), stroke(self.thin['I'])
        bold['F'][int(CAP * .66):, round(stem[0]) + 1:] = 0
        for c, (wide, lines) in DRAWN.items():
            for letters, thickness in zip((bold, self.thin), stem):
                letters.setdefault(c, drawn(wide, lines, thickness))

    def word(self, text, letters, gap):
        import numpy as np
        out, x = np.zeros((CAP, 40 * len(text))), 0
        for before, c in zip(' ' + text, text):
            if c == ' ':
                x += round(CAP * .28)
                continue
            x -= NEARER.get(before + c, 0)
            part = out[:, x:x + letters[c].shape[1]]
            np.maximum(part, letters[c], out=part)
            x += part.shape[1] + gap
        return out[:, :x - gap]

    def ink(self, thick, thin=''):
        """How much of each pixel is a letter."""
        import numpy as np
        words = [self.word(thick, self.thick, 1)] + ([np.zeros((CAP, 5)), self.word(thin, self.thin, 2)] if thin else [])
        return np.concatenate(words, 1)

    @lru_cache(None)
    def written(self, thick, thin='', height=CAP):
        return white(self.ink(thick, thin), height)

    def slim(self, text, height=CAP):
        """A word in the thin letters alone."""
        return white(self.word(text, self.thin, 2), height)


def white(ink, height):
    import numpy as np
    from PIL import Image
    ink = Image.fromarray(np.uint8(ink.clip(0, 1) * 255))
    if height != CAP:
        ink = ink.resize((round(ink.width * height / CAP), height), Image.LANCZOS)
    out = Image.new('RGBA', ink.size, (255, 255, 255, 0))
    out.putalpha(ink)
    return out


def level(letter, sharp=False):
    """A letter as high as all; sharp: one that was made much smaller."""
    import numpy as np
    from PIL import Image
    rows = np.flatnonzero(letter.max(1) > .3)
    letter = letter[rows[0]:rows[-1] + 1]
    if letter.shape[0] == CAP:
        return letter
    size = max(2, round(letter.shape[1] * (CAP / letter.shape[0] if sharp else 1))), CAP
    return np.asarray(Image.fromarray(np.uint8(letter * 255)).resize(size, Image.LANCZOS)) / 255


def stroke(stem):
    import numpy as np
    return float(np.median(stem.sum(1)))


def drawn(wide, lines, thickness):
    """Lines between points of a box, inside it."""
    import numpy as np
    from PIL import Image, ImageDraw
    w, h, t = round(wide * CAP) * FINE, CAP * FINE, thickness * FINE
    out = Image.new('L', (w, h))
    draw = ImageDraw.Draw(out)
    for a, b in lines:
        a, b = ((t / 2 + x * (w - t), t / 2 + y * (h - t)) for x, y in (a, b))
        if a[1] == b[1]:
            draw.rectangle((0, a[1] - t / 2, w, a[1] + t / 2), 255)
        elif a[0] == b[0]:
            draw.rectangle((a[0] - t / 2, 0, a[0] + t / 2, h), 255)
        else:                                           # level ends: a slanted stroke is cut by the top and the bottom
            reach = [0 if y < h * .2 else h if y > h * .8 else y for y in (a[1], b[1])]
            slant = t / 2 * (1 + ((b[0] - a[0]) / (b[1] - a[1])) ** 2) ** .5
            draw.polygon([(a[0] - slant, reach[0]), (a[0] + slant, reach[0]), (b[0] + slant, reach[1]), (b[0] - slant, reach[1])], 255)
    return np.asarray(out.resize((w // FINE, CAP), Image.BOX)) / 255
