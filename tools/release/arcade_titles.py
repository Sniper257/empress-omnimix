"""An arcade's titles as they are, in the PS2 games: no colouring, each point the arcade's own, soft edges too.

A sprite has 256 colours. A large title brings its own (the runtime puts them on the sheet, offdisc/songdb.c spr_ensure); the wheel's
titles are shown together and share the best 256 for all of them, songs/wheel.pal. Made with the import beside the songs' drawn titles
(older_titles.py), and put in their place by title_colours.py, which can take them out again.
"""
import hashlib
import shutil
import struct
from pathlib import Path

FOLDER = '.megamix/arcade-titles'       # <style>/<song>/wheel.spr, title.spr; the wheel's palette; ID
WHEEL = 'songs/wheel.pal'
PALETTE, ID = 'wheel.pal', 'id'
COLOURS = 255                           # and the clear one
OWN = 1                                 # in a sprite's header: a palette follows its pixels
ROUNDS = 12
LOOK = 2                                # a point's transparency counts as much as this times its light


def points(image):
    """A picture's points as the PS2 mixes them: light times opacity, and opacity (128 = solid)."""
    import numpy as np
    a = np.asarray(image.convert('RGBA')).astype(np.float32)
    solid = np.round(a[:, :, 3:] * 128 / 255)
    return np.concatenate([a[:, :, :3] * solid / 128, solid * LOOK], 2)


def nearest(points, palette):
    import numpy as np
    out = np.empty(len(points), int)
    for at in range(0, len(points), 4096):
        part = points[at:at + 4096]
        out[at:at + 4096] = ((part[:, None] - palette[None]) ** 2).sum(2).argmin(1)
    return out


def palette_for(points):
    """The COLOURS best colours for these points: all of them where there are no more, else their groups' means."""
    import numpy as np
    colours, count = np.unique(np.round(points), axis=0, return_counts=True)
    if len(colours) <= COLOURS:
        return colours
    weight = np.sqrt(count)                                 # so that a few points of a rare colour are not lost
    found = colours[np.argsort(-weight, kind='stable')[:1]]
    far = ((colours - found[0]) ** 2).sum(1)
    while len(found) < COLOURS:                             # the next is the one worst served so far
        found = np.concatenate([found, colours[[(far * weight).argmax()]]])
        far = np.minimum(far, ((colours - found[-1]) ** 2).sum(1))
    for _ in range(ROUNDS):
        group = nearest(colours, found)
        total = np.bincount(group, weight, len(found))
        means = np.stack([np.bincount(group, weight * colours[:, k], len(found)) for k in range(4)], 1)
        found = np.where(total[:, None] > 0, means / np.maximum(total, 1e-9)[:, None], found)
    return found


def stored(palette, clear):
    """A palette as a sheet of the game has it."""
    import numpy as np
    from text_native import swizzle
    solid = np.clip(np.round(palette[:, 3] / LOOK), 1, 128)
    light = np.clip(np.round(palette[:, :3] * 128 / solid[:, None]), 0, 255)
    out = bytearray(1024)
    for i, entry in zip((i for i in range(256) if i != clear), np.concatenate([light, solid[:, None]], 1).astype(int).tolist()):
        out[swizzle(i) * 4:swizzle(i) * 4 + 4] = bytes(entry)
    return bytes(out)


def sprite(image, like, palette=None):
    """A picture as the title `like` is stored; with a palette of its own unless one is given."""
    import numpy as np
    box = image.getchannel('A').getbbox()
    image = image.crop((0, 0, image.width, box[3]))
    sheet, clear = struct.unpack_from('<HB', like, 8)
    all_, own = points(image).reshape(-1, 4), palette is None
    seen = all_[:, 3] > 0
    palette = palette_for(all_[seen]) if own else palette
    entry = np.array([i for i in range(256) if i != clear], np.uint8)
    out = np.full(len(all_), clear, np.uint8)
    out[seen] = entry[nearest(all_[seen], palette)]
    return b'SPR1' + struct.pack('<HHHBB', *image.size, sheet, clear, OWN * own) + out.tobytes() + (stored(palette, clear) if own else b'')


def build(megamix, wheel, large):
    """wheel, large: {song folder: (picture, its drawn title)}; no wheel: these keep their colouring."""
    import numpy as np
    to = Path(megamix) / FOLDER
    shutil.rmtree(to, ignore_errors=True)
    if not (wheel or large):
        return
    made = {}
    if wheel:
        every = [p[p[:, 3] > 0] for p in (points(image).reshape(-1, 4) for image, _ in wheel.values())]
        shared = palette_for(np.concatenate(every))
        made[PALETTE] = stored(shared, next(iter(wheel.values()))[1][10])
    for kind, pictures in (('wheel', wheel), ('title', large)):
        for folder, (image, like) in pictures.items():
            made['%s/%s/%s.spr' % (*folder.parts[-2:], kind)] = sprite(image, like, shared if kind == 'wheel' else None)
    digest = hashlib.sha256()
    for name, data in sorted(made.items()):
        path = to / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        digest.update(name.encode() + data)
    (to / ID).write_text(digest.hexdigest() + '\n', encoding='ascii')       # last: a folder without it is not whole


class Made:
    """What build() left in an installation."""
    def __init__(self, root):
        self.root = Path(root)
        try:
            self.id = (self.root / FOLDER / ID).read_text(encoding='ascii').strip()
        except OSError:
            self.id = ''

    def file(self, name):
        """The arcade's own for songs/<style>/<song>/<sprite>, None without one."""
        path = self.root / FOLDER / Path(name).relative_to('songs')
        return path.read_bytes() if self.id and path.is_file() else None

    def wheel(self, names):
        """The palette for all of these wheel titles, None unless each of them is the arcade's or made for it."""
        path = self.root / FOLDER / PALETTE
        whole = self.id and path.is_file() and all((self.root / FOLDER / Path(n).relative_to('songs')).is_file() for n in names)
        return path.read_bytes() if whole else None
