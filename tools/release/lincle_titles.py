"""The titles of screens in letters of our own after the Lincle arcade's (Mode Select): one thickness, round bowls, blue with a white edge."""
from functools import lru_cache

BLUE, STROKE, FINE = (19, 137, 198), 3.2, 8             # their colour; their lines, px; how much finer they are drawn first
EDGE, BLUR = 3, .8                                     # the white edge: the filter's size; the shadow's softness
TOP, END = -4, 34                                       # rows, from a capital's top on; the baseline's middle is 20
SPACE, GAP = 9, 1.6                                     # px between two words, two letters
CURVE = (14.6, 3.6), (12.2, 2), (8.4, 1.2), (4.6, 2.6), (3.1, 6), (5.4, 9.3), (10.4, 11.7), (13.4, 14.9), (12.6, 18.7), (8.4, 20.6), (4.2, 19.4), (2, 16)       # of an S


def line(*points):
    return points


def arc(x, y, across, down, start, end):
    """Of an ellipse round x, y; degrees from the right, clockwise."""
    from math import cos, radians, sin
    steps = max(2, abs(end - start) // 6)
    return tuple((x + across * cos(a), y + down * sin(a)) for a in (radians(start + (end - start) * k / steps) for k in range(steps + 1)))


def bowl(x):
    return arc(x, 14.5, 5.6, 5.6, 0, 360)


LETTERS = {                                             # width and lines
    'A': (18, line((1.8, 21.6), (9, 1.5), (16.2, 21.6)), line((4.8, 14.6), (13.2, 14.6))), 'C': (18, arc(11, 11, 9, 9, 48, 312)),
    'D': (18, line((2, .1), (2, 21.9)), line((2, 2), (7.6, 2)), arc(7.6, 11, 8.6, 9, -90, 90), line((7.6, 20), (2, 20))),
    'E': (12, line((2, .1), (2, 21.9)), *(line((2, y), (11.6, y)) for y in (2, 10.6, 20))), 'F': (11, line((2, .1), (2, 21.9)), *(line((2, y), (11, y)) for y in (2, 10.6))),
    'G': (21, arc(11, 11, 9, 9, 0, 312), line((21.8, 12), (12, 12))), 'I': (4, line((2, .1), (2, 21.9))), 'L': (11, line((2, .1), (2, 20), (11, 20))),
    'M': (24, line((1.8, 21.9), (5, 1.5), (12, 17), (19, 1.5), (22.2, 21.9))), 'N': (19, line((2, 21.9), (2, 2), (17, 20), (17, .1))),
    'O': (22, arc(11, 11, 9, 9, 0, 360)), 'Q': (22, arc(11, 11, 9, 9, 0, 360), line((13, 14), (20.4, 22))),
    'P': (13, line((2, .1), (2, 21.9)), line((2, 2), (6, 2)), arc(6, 7.2, 5.2, 5.2, -90, 90), line((6, 12.4), (2, 12.4))),
    'R': (14, line((2, .1), (2, 21.9)), line((2, 2), (6, 2)), arc(6, 7.2, 5.2, 5.2, -90, 90), line((6, 12.4), (2, 12.4)), line((5.6, 12.4), (12, 21.9))),
    'S': (16, CURVE), 'T': (13, line((6.5, .1), (6.5, 21.9)), line((0, 2), (13, 2))), 'V': (17, line((1.4, .1), (8.5, 20.6), (15.6, .1))),
    'a': (15, bowl(7.5), line((13, 7), (13, 21.9))), 'b': (15, bowl(7.6), line((2, -2), (2, 21.9))), 'c': (12, arc(7.5, 14.5, 5.6, 5.6, 48, 312)),
    'd': (15, bowl(7.5), line((13, -2), (13, 21.9))), 'e': (15, arc(7.5, 14.5, 5.6, 5.6, 38, 360), line((2, 14.9), (14.9, 14.9))),
    'g': (15, bowl(7.5), line((13, 7), (13, 21)), arc(7.5, 21, 5.5, 5, 0, 165)), 'i': (4, line((2, 7), (2, 21.9)), line((2, .2), (2, 4))), 'j': (7, line((5, 7), (5, 23)), arc(1, 23, 4, 4.6, 0, 100), line((5, .2), (5, 4))), 'l': (4, line((2, -2), (2, 21.9))),
    'k': (12, line((2, -2), (2, 21.9)), line((10.8, 7), (2, 15.6)), line((5, 12.9), (11, 21.9))),
    'm': (21, line((2, 7), (2, 21.9)), arc(6.3, 13, 4.3, 4.2, 180, 360), line((10.6, 13), (10.6, 21.9)), arc(14.9, 13, 4.3, 4.2, 180, 360), line((19.2, 13), (19.2, 21.9))),
    'n': (13, line((2, 7), (2, 21.9)), arc(6.6, 13.4, 4.6, 4.6, 180, 360), line((11.2, 13.4), (11.2, 21.9))), 'o': (15, bowl(7.5)),
    'p': (15, bowl(7.6), line((2, 7), (2, 28))), 'r': (9, line((2, 7), (2, 21.9)), arc(6.6, 13, 4.6, 4.2, 180, 300)),
    's': (10, tuple((x * .6, 8.2 + y * .59) for x, y in CURVE)), 't': (9, line((4.5, 2.6), (4.5, 21.9)), line((0, 8.8), (9, 8.8))),
    'u': (13, line((2, 7), (2, 15.4)), arc(6.6, 15.4, 4.6, 4.6, 180, 0), line((11.2, 7), (11.2, 21.9))), 'v': (12, line((1.4, 7), (6, 20.4), (10.6, 7))),
    'w': (20, line((1.4, 7), (5.8, 20.4), (10, 8), (14.2, 20.4), (18.6, 7))),
    'x': (12, line((1.4, 7), (10.6, 21.9)), line((10.6, 7), (1.4, 21.9))), 'y': (13, line((1.4, 7), (7, 19.6)), line((11.8, 7), (3.4, 28))),
    'z': (11, line((.6, 8.9), (9.4, 8.9), (1.6, 20), (10.4, 20))),
    'H': (17, line((2, .1), (2, 21.9)), line((15, .1), (15, 21.9)), line((2, 10.6), (15, 10.6))), 'J': (11, line((9, .1), (9, 15.4)), arc(5, 15.4, 4, 4.8, 0, 170)),
    'K': (15, line((2, .1), (2, 21.9)), line((13.4, .1), (2, 12.6)), line((5.6, 9), (13.8, 21.9))),
    'U': (16, line((2, .1), (2, 14.4)), arc(8, 14.4, 6, 5.8, 180, 0), line((14, .1), (14, 14.4))), 'X': (16, line((1.4, .1), (14.6, 21.9)), line((14.6, .1), (1.4, 21.9))),
    'f': (9, line((3.6, 3.6), (3.6, 21.9)), arc(7.2, 3.4, 3.6, 3.6, 180, 290), line((0, 8.8), (8.4, 8.8))),
    'h': (13, line((2, -2), (2, 21.9)), arc(6.6, 13.4, 4.6, 4.6, 180, 360), line((11.2, 13.4), (11.2, 21.9))),
    '0': (15, arc(7.5, 11, 5.6, 9, 0, 360)), '1': (8, line((1, 4.4), (5.4, 2), (5.4, 21.9))), '7': (13, line((.6, 2), (11.4, 2), (4, 21.9))),
    '2': (14, arc(6.8, 6.9, 5, 4.9, 190, 375), line((11.6, 8.2), (1.6, 20), (12.6, 20))),
    '3': (13, arc(6, 6.4, 4.6, 4.4, 200, 440), arc(6, 15.2, 5, 4.9, -80, 160)), '9': (15, arc(7.5, 7.4, 5.4, 5.4, 0, 360), line((12.9, 7.4), (7.6, 21.9))),
    '(': (7, arc(9, 12, 7, 13.4, 135, 225)), ')': (7, arc(-2, 12, 7, 13.4, -45, 45)), ',': (5, line((3, 19.6), (1.6, 24.4))), '-': (9, line((1, 13.4), (8, 13.4))),
    '&': (18, line((16, 21.9), (5, 7.6)), arc(7.6, 5.4, 3.6, 3.8, 145, 385), line((10.9, 7.2), (4, 12.4)), arc(7, 16, 5, 4.4, 20, 230))}


@lru_cache(None)
def drawn(letter):
    """How much of each pixel it covers, at so many times its size."""
    from PIL import Image, ImageDraw
    wide, *strokes = LETTERS[letter]
    out = Image.new('L', (round((wide + 4) * FINE), (END - TOP) * FINE))
    draw, half = ImageDraw.Draw(out), STROKE * FINE / 2
    for points in strokes:
        points = [((x + 2) * FINE, (y - TOP) * FINE) for x, y in points]
        for (x, y), (a, b) in zip(points, points[1:]):
            long = ((a - x) ** 2 + (b - y) ** 2) ** .5 or 1
            dx, dy = (b - y) / long * half, (x - a) / long * half
            draw.polygon([(x + dx, y + dy), (a + dx, b + dy), (a - dx, b - dy), (x - dx, y - dy)], 255)
        for x, y in points[1:-1]:
            draw.ellipse((x - half, y - half, x + half, y + half), 255)
    return out


class Titles:
    """As resort_letters.Titles: written('SAVE', '& LOAD')."""
    def __init__(self, arts=None):
        pass

    @lru_cache(None)
    def written(self, *words, height=None):
        return self.set(' '.join(words).replace('& ', '').title(), height)

    def set(self, text, height=None, colour=BLUE):
        """As it is."""
        from PIL import Image, ImageChops, ImageFilter
        wide = sum(SPACE if c == ' ' else LETTERS[c][0] + GAP for c in text)
        ink = Image.new('L', (round((wide + 8) * FINE), (END - TOP) * FINE))
        x = 2.
        for c in text:
            if c != ' ':
                ink.paste(255, (round(x * FINE), 0), drawn(c))
            x += SPACE if c == ' ' else LETTERS[c][0] + GAP
        size = ink.width // FINE, END - TOP
        scale = height / 22 if height else 1
        ink = ink.resize((round(size[0] * scale), round(size[1] * scale)), Image.LANCZOS)
        edge = ink.filter(ImageFilter.MaxFilter(EDGE)).filter(ImageFilter.GaussianBlur(.45)).point(lambda v: min(255, v * 5 // 4))
        shadow = ImageChops.offset(edge, 1, 1).filter(ImageFilter.GaussianBlur(BLUR)).point(lambda v: v // 3)
        out = Image.new('RGBA', ink.size, (0, 0, 0, 0))
        out.putalpha(shadow)
        out.alpha_composite(Image.merge('RGBA', [Image.new('L', ink.size, 255)] * 3 + [edge]))
        out.alpha_composite(Image.merge('RGBA', [Image.new('L', ink.size, v) for v in colour] + [ink]))
        return out
