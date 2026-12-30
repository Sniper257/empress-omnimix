"""The player's own pictures for the Qpro parts that are left out (lincle_qpro.LEFT_OUT): five PNG files, each with the pieces of
one part at fixed places. With its file a part is in the game like any other, at its number and won as in the arcade; without one
its place is hidden. Used by the import and by the Builder, which writes the templates and shows the figure before building."""
from functools import lru_cache

HEAD, HAIR = {'head': (0, 0, 80, 80)}, {'hair_b': (0, 0, 80, 120), 'hair_f': (80, 0, 80, 80)}
HAND = {'hand_r': (0, 0, 50, 100), 'hand_l': (50, 0, 46, 100)}
BODY = {'body_b': (0, 0, 74, 80), 'body_f': (74, 0, 80, 64), 'arm_r': (154, 0, 30, 60), 'arm_l': (184, 0, 40, 60), 'leg_l': (224, 0, 24, 36), 'leg_r': (224, 36, 22, 34)}
FILES = {                                               # file: part, its pieces, what it is
    'july-head.png': ('head', 'bikini1', HEAD, "July's outfit: head"), 'july-hair.png': ('hair', 'bikini1', HAIR, "July's outfit: hair"),
    'july-hand.png': ('hand', 'bikini1', HAND, "July's outfit: hands"), 'july-body.png': ('body', 'bikini1', BODY, "July's outfit: clothes"),
    'boss-body.png': ('body', 'shikiyoku', BODY, "the second boss's clothes")}
NAMES = {'head': 'head', 'hair_b': 'hair behind', 'hair_f': 'hair in front', 'hand_r': 'right hand', 'hand_l': 'left hand', 'body_b': 'body behind', 'body_f': 'body in front',
         'arm_r': 'right arm', 'arm_l': 'left arm', 'leg_l': 'left leg', 'leg_r': 'right leg'}
NEEDED = {'body_f', 'arm_r', 'arm_l', 'leg_l', 'leg_r', 'head', 'hair_f', 'hand_r'}          # the others may be empty
JOINTS = {'head': (37, 60), 'hair_b': (37, 60), 'hair_f': (37, 60), 'arm_r': (26, 11), 'arm_l': (8, 11), 'hand_r': (48, 48), 'hand_l': (8, 47), 'leg_r': (15, 6), 'leg_l': (14, 5)}
GUIDE = 255, 0, 255                                     # a template's lines, which are taken out again
LARGEST = 8                                             # times the size


def sheet_size(pieces):
    return max(x + w for x, _, w, _ in pieces.values()), max(y + h for _, y, _, h in pieces.values())


def template(name):
    """Frames round the pieces and a cross where each turns; bodies have room to be drawn over them."""
    from PIL import Image, ImageDraw
    pieces = FILES[name][2]
    out = Image.new('RGBA', sheet_size(pieces))
    draw = ImageDraw.Draw(out)
    for piece, (x, y, w, h) in pieces.items():
        draw.rectangle((x, y, x + w - 1, y + h - 1), outline=(*GUIDE, 255))
        if piece in JOINTS:
            jx, jy = x + JOINTS[piece][0], y + JOINTS[piece][1]
            draw.line((jx - 3, jy, jx + 3, jy), (*GUIDE, 255))
            draw.line((jx, jy - 3, jx, jy + 3), (*GUIDE, 255))
    return out


def write_templates(folder):
    """The files that are not there yet; a player's own is never written over. Returns the names of those written."""
    folder.mkdir(parents=True, exist_ok=True)
    out = []
    for name in FILES:
        if not (folder / name).exists():
            template(name).save(folder / name)
            out.append(name)
    return out


def without_guides(image):
    import numpy as np
    from PIL import Image
    a = np.asarray(image.convert('RGBA')).copy()
    a[(abs(a[:, :, :3].astype(int) - GUIDE).max(2) < 8)] = 0
    return Image.fromarray(a)


def read(file):
    """({piece: picture}, None), or (None, what is wrong with it in plain words); an empty template is neither: (None, None)."""
    from PIL import Image
    pieces = FILES[file.name][2]
    size = sheet_size(pieces)
    try:
        with Image.open(file) as image:
            image.load()
            times = image.width // size[0]
            if image.size != (size[0] * times, size[1] * times) or not 1 <= times <= LARGEST:
                return None, '%s is %dx%d, it must be %dx%d' % (file.name, *image.size, *size)
            image = without_guides(image)
    except (OSError, ValueError, Image.DecompressionBombError):
        return None, '%s is not a picture that can be read' % file.name
    if times > 1:
        image = smaller(image, size)
    out = {name: image.crop((x, y, x + w, y + h)) for name, (x, y, w, h) in pieces.items()}
    if not image.getchannel('A').getbbox():
        return None, None
    empty = [NAMES[n] for n in pieces if n in NEEDED and not out[n].getchannel('A').getbbox()]
    if empty:
        return None, '%s: the %s is empty' % (file.name, empty[0]) if len(empty) == 1 else '%s: these are empty: %s' % (file.name, ', '.join(empty))
    return {n: i for n, i in out.items() if i.getchannel('A').getbbox()}, None


def smaller(image, size):
    """Without the colour of what cannot be seen at the edges."""
    return image.convert('RGBa').resize(size, 1).convert('RGBA')


class Own:
    """A folder of them: `parts` {(kind, name): pieces}, `messages` for the player."""
    def __init__(self, folder):
        self.parts, self.messages = {}, []
        for name, (kind, part, _, what) in FILES.items():
            file = folder / name if folder else None
            if not file or not file.is_file():
                continue
            pictures, wrong = read(file)
            if pictures:
                self.parts[kind, part] = pictures
                self.messages.append('%s: used for %s' % (name, what))
            elif wrong:
                self.messages.append(wrong + '. Not used.')
            else:
                self.messages.append(name + ': nothing drawn yet. Not used.')

    def __call__(self, kind, name):
        return self.parts.get((kind, name))


@lru_cache(None)
def motion(file):
    """The corners of every frame, from the arcade's qp_main.bin."""
    from lincle_qpro import corners
    from older_frames import Txp2
    return corners(Txp2(file.read_bytes()))


def preview(graphic, own, boss=False, zoom=3, still=False):
    """[(picture, milliseconds)]: the figure standing, in attack and being hit, with these pictures over the arcade's first set. graphic: the arcade's data/graphic."""
    from PIL import Image
    from lincle_qpro import KINDS, drawn, there
    read_ = lambda name: (graphic / (name + '.bin')).read_bytes()
    first = {'face': 'b_kihon'}
    pictures = {}
    for kind in KINDS:
        pictures.update(own(kind, 'shikiyoku' if boss and kind == 'body' else 'bikini1') or there(kind, first.get(kind, 'kihon'), read_) or {})
    frames, out = motion(graphic / 'qp_main.bin'), []
    for face, start, length in ('neutral', 0, 60), ('attack', 60, 30), ('neutral', 0, 30), ('damage', 90, 10):
        for t in range(start, start + length, 60 if still else 3):
            ground = Image.new('RGBA', (90 * zoom, 120 * zoom), (70, 84, 108, 255))
            ground.alpha_composite(drawn(pictures, frames[t], zoom, face))
            out.append((ground, 50))
    return out
