"""The names of modes that the Lincle arcade has not, in the letters of those it has (resort_letters.py does it for Resort Anthem): cut out of
its big names, set upright, and the few that no name holds made of others: E without its bar is C, two ends of D are O, and so on."""
from functools import lru_cache

from resort_letters import parts

NAMES = {'standard': 'STANDARD', 'stepup': 'STEPUP', 'hazard': 'HAZARD', 'free': 'FREE', 'expert': 'EXPERT', 'plus_free': 'FREEPLUS', 'premium_free': 'PREMIUMFREE'}
LEAN = .23                                              # they lean so far to the right: px a row
GAP, SPACE = 3.2, .32                                   # between two letters, px; between two words, of the height
WIDEST = 296                                            # as PREMIUM FREE
FILL, INK, EDGE, GLOW = (24, 248, 255), (12, 24, 72), (255, 240, 0), (255, 255, 255)
LISTED = {'on': ((60, 232, 255), (20, 24, 96), (255, 255, 255)), 'of': ((255, 160, 96), (0, 0, 0), None)}     # its fill, its line, the edge round it
LIST_HIGH, LIST_LONG, LIST_TURN, LIST_SIZE = 14, 88, -53, (74, 90)
FINE = 4                                                # letters are put together so many times as large
THICKER = 5                                             # the small ones' strokes, at that size


def leaning(image, by):
    from PIL import Image
    w, h = image.size
    more = round(abs(by) * h) + 1
    return image.transform((w + more, h), Image.AFFINE, (1, by, -more if by > 0 else 0, 0, 1, 0), Image.BICUBIC)


class Letters:
    def __init__(self, art):
        import numpy as np
        from PIL import Image
        self.of, high = {}, []
        for name, word in NAMES.items():
            a = np.asarray(art.image('bn_' + name)).astype(int)
            near = np.abs(a[:, :, :3] - FILL).max(2)
            fill = np.where(a[:, :, 3] > 200, np.clip(1.3 - near / 160, 0, 1), 0)
            found = [p for p in parts(fill > .5) if p[2].sum() > 40]
            if len(found) != len(word):
                continue
            for letter, (x, y, shape) in zip(word, found):
                if letter in self.of:
                    continue
                h, w = shape.shape
                own = np.pad(fill, 2)[y:y + h + 4, x:x + w + 4] * (np.pad(shape, 2) | np.pad(shape, ((1, 3), (2, 2))) | np.pad(shape, ((3, 1), (2, 2)))
                                                                   | np.pad(shape, ((2, 2), (1, 3))) | np.pad(shape, ((2, 2), (3, 1))))
                image = Image.fromarray(np.uint8(own * 255)).resize(((w + 4) * FINE, (h + 4) * FINE), Image.BICUBIC)
                image = leaning(image, -LEAN)
                self.of[letter] = image.crop(image.getbbox())
                high.append(self.of[letter].height)
        self.high = round(float(np.median(high)))
        self.of = {c: i.resize((i.width, self.high), Image.BICUBIC) for c, i in self.of.items()}
        self.made()

    def plain(self, word, height):
        """White, without an edge."""
        from PIL import Image
        ink = self.set(word)
        ink = ink.resize((round(ink.width * height / ink.height), height), Image.LANCZOS)
        out = Image.new('RGBA', ink.size, (255, 255, 255, 0))
        out.putalpha(ink)
        return out

    def made(self):
        import numpy as np
        from PIL import Image, ImageDraw, ImageFilter
        array = lambda c: np.asarray(self.of[c]).copy()
        put = lambda c, a: self.of.__setitem__(c, Image.fromarray(a.astype(np.uint8)))
        high = self.high
        thick = int(np.median([(row > 127).sum() for row in array('I')[high // 4:-high // 4]]))
        d = array('D')
        d = np.maximum(d, d[::-1])
        end = d[:, d.shape[1] - round(high * .46):]
        put('O', np.hstack([end[:, ::-1], end]))
        o = array('O')
        w, x = o.shape[1], np.arange(o.shape[1])
        c = o.copy()
        c[high // 2 - round(high * .2):high // 2 + round(high * .2), w // 2:] = 0
        put('C', c)
        g = o.copy()
        g[round(high * .28):high // 2 - thick // 2, w // 2:] = 0
        g[high // 2 - thick // 2:high // 2 + thick // 2, w // 2:w - 2] = 255
        put('G', g)
        p = array('P')
        loop = p[:round(high * .56)]
        b = np.zeros((high, p.shape[1]))
        b[:len(loop)] = loop
        b[high - len(loop):] = np.maximum(b[high - len(loop):], loop[::-1])
        put('B', b)
        for letter, lines in {'V': ((0, 0, .5, 1), (1, 0, .5, 1)), 'Y': ((0, 0, .5, .55), (1, 0, .5, .55), (.5, .5, .5, 1)),
                              'K': ((0, 0, 0, 1), (1, 0, 0, .62), (.34, .42, 1, 1))}.items():
            wide = round(high * .84)
            image = Image.new('L', (wide, high))
            draw, r = ImageDraw.Draw(image), thick / 2
            at = lambda u, v: (r + u * (wide - 2 * r), r + v * (high - 2 * r))
            for x0, y0, x1, y1 in lines:
                draw.line([at(x0, y0), at(x1, y1)], 255, thick)
                for x_, y_ in (at(x0, y0), at(x1, y1)):
                    draw.ellipse((x_ - r, y_ - r, x_ + r, y_ + r), 255)
            self.of[letter] = image.filter(ImageFilter.GaussianBlur(1))

    @lru_cache(None)
    def set(self, word):
        """A word upright, FINE times as large: how much of each pixel is letter."""
        from PIL import Image, ImageChops
        x, places = 0, []
        for c in word:
            if c == ' ':
                x += round(self.high * SPACE)
                continue
            places.append((x, self.of[c]))
            x += self.of[c].width + round(GAP * FINE)
        out = Image.new('L', (x - round(GAP * FINE), self.high))
        for at, letter in places:
            out.paste(ImageChops.lighter(letter, out.crop((at, 0, at + letter.width, self.high))), (at, 0))
        return out

    def big(self, word, size=(318, 59)):
        """As the arcade's bn_ pictures: bright with a dark line, a yellow edge and a white glow."""
        from PIL import Image, ImageFilter
        letters = leaning(self.set(word), LEAN)
        w, h = min(letters.width // FINE, WIDEST), letters.height // FINE
        image = Image.new('L', size)
        image.paste(letters.resize((w, h), Image.LANCZOS), ((size[0] - w) // 2, (size[1] - h) // 2))
        grown = lambda i, by: i.filter(ImageFilter.MaxFilter(2 * by + 1)).filter(ImageFilter.GaussianBlur(.7)).point(lambda v: min(255, v * 8 // 5))
        line, edge = grown(image, 1), grown(image, 3)
        glow = grown(image, 4).filter(ImageFilter.GaussianBlur(2.5)).point(lambda v: v * 9 // 10)
        return layered(size, (glow, GLOW), (edge, EDGE), (line, INK), (image, FILL))

    def listed(self, word, state):
        """As the names on the ovals: small, along the turned axis."""
        from PIL import Image, ImageFilter
        fill, ink, edge = LISTED[state]
        rows = [self.set(part) for part in word.split('/')]
        high = LIST_HIGH if len(rows) == 1 else LIST_HIGH - 1
        rows = [r.resize((min(LIST_LONG - 14 * k, round(r.width * high / r.height)), high), Image.LANCZOS) for k, r in enumerate(rows)]
        w = max(r.width + 16 * k for k, r in enumerate(rows)) + 8
        flat = Image.new('L', (w * FINE, (len(rows) * (high + 2) + 6) * FINE))
        for k, r in enumerate(rows):
            flat.paste(r.resize((r.width * FINE, r.height * FINE), Image.BICUBIC), ((4 + 16 * k) * FINE, (3 + k * (high + 2)) * FINE))
        flat = flat.filter(ImageFilter.MaxFilter(THICKER))
        turned = flat.rotate(LIST_TURN, Image.BICUBIC, expand=True)
        turned = turned.crop(turned.getbbox())
        turned = turned.resize((max(1, turned.width // FINE), max(1, turned.height // FINE)), Image.LANCZOS)
        image = Image.new('L', LIST_SIZE)
        image.paste(turned, (4, 4))
        grown = lambda i, by: i.filter(ImageFilter.MaxFilter(2 * by + 1)).filter(ImageFilter.GaussianBlur(.5)).point(lambda v: min(255, v * 8 // 5))
        return layered(LIST_SIZE, *([(grown(image, 3), edge)] if edge else []), (grown(image, 1), ink), (image, fill))


def layered(size, *layers):
    from PIL import Image
    out = Image.new('RGBA', size)
    for mask, colour in layers:
        layer = Image.new('RGBA', size, colour + (0,))
        layer.putalpha(mask)
        out.alpha_composite(layer)
    return out
