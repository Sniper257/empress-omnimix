"""Which of the newest arcade's lane covers are pictures that EMPRESS or an older arcade has at the PS2's own size.

The newest arcade drew them anew for its longer lanes: larger, cut elsewhere, other lettering. So the middle of an old picture is looked
for in the new one at several widths and heights, first small, then finer round the best places; what decides is how alike the details are
(without the plain colours) where it was found."""

GRID = 18, 40                                           # an old cover when looked for, and at DETAIL times as much when compared
MARGIN = 3, 7                                           # so much of its edges may be missing in the new one
WIDTHS, HEIGHTS = (.72, .85, 1, 1.12, 1.25, 1.38, 1.54), (.9, 1, 1.12, 1.24)
TRIED, STEPS, PLACES = 4, (.08, .04), 3
DETAIL, BLUR = 4, 3
SAME = .24                                              # likeness in the details; of 154 covers 24 are above it, all of them right, and the next two at .21 and .19
PLAIN = 20                                              # keeps pictures with nothing in them from being like each other


def _pixels(image, size, colours='RGB'):
    import numpy as np
    from PIL import Image
    return np.asarray(image.convert(colours).resize(size, Image.BOX), np.float32).reshape(size[1], size[0], len(colours))


def _unit(rows):
    """Each row's colours about their mean, of length 1."""
    import numpy as np
    rows = rows.reshape(len(rows), -1, rows.shape[-1])
    rows = (rows - rows.mean(1, keepdims=True)).reshape(len(rows), -1)
    return rows / (np.linalg.norm(rows, axis=1, keepdims=True) + PLAIN)


def _middle(image, zoom, colours):
    w, h, x, y = (v * zoom for v in (*GRID, *MARGIN))
    return _pixels(image, (w, h), colours)[y:h - y, x:w - x]


def _found(image, middles, zoom, colours, wide, high):
    """(likeness, x, y) of each old middle at its best place in the new picture, that one so many times as wide and high; None = too small."""
    import numpy as np
    size, (w, h) = (round(GRID[0] * zoom * wide), round(GRID[1] * zoom * high)), ((g - 2 * m) * zoom for g, m in zip(GRID, MARGIN))
    if size[0] < w or size[1] < h:
        return None
    places = np.lib.stride_tricks.sliding_window_view(_pixels(image, size, colours), (h, w, len(colours)))[:, :, 0]
    rows, columns = places.shape[:2]
    alike = _unit(places.reshape(rows * columns, h, w, len(colours))) @ middles.T
    best = alike.argmax(0)
    return alike.max(0), best % columns, best // columns


def _details(image, size):
    import numpy as np
    from PIL import Image, ImageFilter
    image = image.convert('L').resize(size, Image.LANCZOS)
    return np.asarray(image, np.float32) - np.asarray(image.filter(ImageFilter.GaussianBlur(BLUR)), np.float32)


def _alike(new, old, wide, high, x, y):
    """How alike the details are, the old middle at x, y (in GRID's double steps) of the new one; the best of a few pixels round there."""
    import numpy as np
    k, (left, top) = DETAIL // 2, (m * DETAIL for m in MARGIN)
    a = _details(new, (round(GRID[0] * 2 * wide) * k, round(GRID[1] * 2 * high) * k))
    b = _details(old, (GRID[0] * DETAIL, GRID[1] * DETAIL))[top:-top, left:-left]
    b, best = b - b.mean(), -1.
    for top in range(max(0, y * k - k), min(a.shape[0] - b.shape[0], y * k + k) + 1):
        for left in range(max(0, x * k - k), min(a.shape[1] - b.shape[1], x * k + k) + 1):
            c = a[top:top + b.shape[0], left:left + b.shape[1]]
            c = c - c.mean()
            best = max(best, float((b * c).sum() / (np.linalg.norm(b) * np.linalg.norm(c) + PLAIN)))
    return best


class Finder:
    """For the old pictures given."""
    def __init__(self, old):
        import numpy as np
        self.old = old
        self.coarse = _unit(np.stack([_middle(i, 1, 'RGB') for i in old]))
        self.fine = [_unit(_middle(i, 2, 'L')[None]) for i in old]

    def _finer(self, image, n, wide, high):
        """[(likeness, wide, high, x, y)] round there, the best ones."""
        seen = {}
        for step in STEPS:
            for w in (wide - step, wide, wide + step):
                for h in (high - step, high, high + step):
                    alike = (w, h) not in seen and _found(image, self.fine[n], 2, 'L', w, h)
                    if alike:
                        seen[w, h] = float(alike[0][0]), w, h, int(alike[1][0]), int(alike[2][0])
            _, wide, high, *_ = max(seen.values())
        return sorted(seen.values(), reverse=True)[:PLACES]

    def best(self, image):
        """[old one, likeness] of the picture most like it."""
        import numpy as np
        score, at = np.full(len(self.old), -1.), [None] * len(self.old)
        for wide in WIDTHS:
            for high in HEIGHTS:
                alike = _found(image, self.coarse, 1, 'RGB', wide, high)
                for n in np.flatnonzero(alike[0] > score) if alike else ():
                    score[n], at[n] = alike[0][n], (wide, high)
        likeness, n = max((max(_alike(image, self.old[n], *p[1:]) for p in self._finer(image, n, *at[n])), int(n)) for n in np.argsort(-score)[:TRIED])
        return [n, likeness]


def chosen(found):
    """{new: old} of {new: (old, likeness)}: an old picture is only one of the new ones, the most like it."""
    out = {}
    for number, (old, likeness) in sorted(found.items(), key=lambda f: f[1][1]):
        if likeness >= SAME:
            out[old] = number
    return {number: old for old, number in out.items()}
