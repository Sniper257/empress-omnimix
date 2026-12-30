"""Words in the letters of the Resort Anthem arcade's mode names, for the modes that it has no name of: put together from the letters of
the names it has. Of those that no name holds, C is made of an O; V and & are drawn as thick as they are."""
from functools import lru_cache

NAMES = {'beginner': 'BEGINNER', 'expert': 'EXPERT', 'hazard': 'HAZARD', 'league': 'LEAGUE', 'premium_free': 'PREMIUMFREE', 'standard': 'STANDARD',
         'story': 'STORY', 'tutorial': 'TUTORIAL'}
DARK = 110                                              # brighter than this is a letter's white edge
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
        if size != LARGE:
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
