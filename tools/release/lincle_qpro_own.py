"""The player's own pictures for the Qpro parts that are left out (lincle_qpro.LEFT_OUT): five PNG files, each with the pieces of
one part at fixed places. With its file a part is in the game like any other, at its number and won as in the arcade; without one
its place is hidden. Used by the import and by the Builder, which writes the templates and shows the figure before building:

  lincle_qpro_own.py FOLDER [--write] [--graphic the arcade's data/graphic --out a folder for the figures]

says in JSON what was written, what each file is good for (found) and the figures' pictures."""
import argparse
import json
from functools import lru_cache
from pathlib import Path

from builder_text import TEXT

HEAD, HAIR = {'head': (0, 0, 80, 80)}, {'hair_b': (0, 0, 80, 120), 'hair_f': (80, 0, 80, 80)}
HAND = {'hand_r': (0, 0, 50, 100), 'hand_l': (50, 0, 46, 100)}
BODY = {'body_b': (0, 0, 74, 80), 'body_f': (74, 0, 80, 64), 'arm_r': (154, 0, 30, 60), 'arm_l': (184, 0, 40, 60), 'leg_l': (224, 0, 24, 36), 'leg_r': (224, 36, 22, 34)}
FILES = {                                               # file: part, its pieces; the Builder's words for them (q_files) are in this order
    'july-head.png': ('head', 'bikini1', HEAD), 'july-hair.png': ('hair', 'bikini1', HAIR), 'july-hand.png': ('hand', 'bikini1', HAND),
    'july-body.png': ('body', 'bikini1', BODY), 'boss-body.png': ('body', 'shikiyoku', BODY)}
PIECES = 'head', 'hair_b', 'hair_f', 'hand_r', 'hand_l', 'body_b', 'body_f', 'arm_r', 'arm_l', 'leg_l', 'leg_r'        # as q_pieces names them
NEEDED = {'body_f', 'arm_r', 'arm_l', 'leg_l', 'leg_r', 'head', 'hair_f', 'hand_r'}          # the others may be empty
JOINTS = {'head': (37, 60), 'hair_b': (37, 60), 'hair_f': (37, 60), 'arm_r': (26, 11), 'arm_l': (8, 11), 'hand_r': (48, 48), 'hand_l': (8, 47), 'leg_r': (15, 6), 'leg_l': (14, 5)}
GUIDE = 255, 0, 255                                     # a template's lines, which are taken out again
LARGEST = 8                                             # times the size
MOTIONS = ('neutral', 0, 60), ('attack', 60, 30), ('neutral', 0, 30), ('damage', 90, 10)        # a figure's, one after the other: its face, first frame, frames
STEP = 3                                                # frames between two pictures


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
    """({piece: picture} or None, 'used' or why it is not, what the words for that need)."""
    from PIL import Image
    pieces = FILES[file.name][2]
    size = sheet_size(pieces)
    try:
        with Image.open(file) as image:
            image.load()
            times = image.width // size[0]
            if image.size != (size[0] * times, size[1] * times) or not 1 <= times <= LARGEST:
                return None, 'size', {'size': '%dx%d' % image.size, 'need': '%dx%d' % size}
            image = without_guides(image)
    except (OSError, ValueError, Image.DecompressionBombError):
        return None, 'unreadable', {}
    if times > 1:
        image = smaller(image, size)
    out = {name: image.crop((x, y, x + w, y + h)) for name, (x, y, w, h) in pieces.items()}
    if not image.getchannel('A').getbbox():
        return None, 'blank', {}
    empty = [PIECES.index(n) for n in pieces if n in NEEDED and not out[n].getchannel('A').getbbox()]
    if empty:
        return None, 'empty', {'pieces': empty}
    return {n: i for n, i in out.items() if i.getchannel('A').getbbox()}, 'used', {}


def smaller(image, size):
    """Without the colour of what cannot be seen at the edges."""
    return image.convert('RGBa').resize(size, 1).convert('RGBA')


def said(name, state, values, text=TEXT['en']):
    """That of a file in a language of the Builder."""
    words = lambda key: text[key].split('|')
    if 'pieces' in values:
        values = {'pieces': ', '.join(words('q_pieces')[n] for n in values['pieces'])}
    return '%s: %s' % (name, text['q_' + state].format(what=words('q_files')[list(FILES).index(name)], **values))


class Own:
    """A folder of them: `parts` {(kind, name): pieces}, `found` [(file, state, values)] for `said`."""
    def __init__(self, folder):
        self.parts, self.found = {}, []
        for name, (kind, part, _) in FILES.items():
            file = folder / name if folder else None
            if file and file.is_file():
                pictures, state, values = read(file)
                self.found.append((name, state, values))
                if pictures:
                    self.parts[kind, part] = pictures

    def __call__(self, kind, name):
        return self.parts.get((kind, name))


@lru_cache(None)
def motion(file):
    """The corners of every frame, from the arcade's qp_main.bin."""
    from lincle_qpro import corners
    from older_frames import Txp2
    return corners(Txp2(file.read_bytes()))


def preview(graphic, own, boss=False, zoom=2):
    """The figure's pictures, standing, in attack and being hit, with the player's over the arcade's first set. graphic: the arcade's data/graphic."""
    from PIL import Image
    from lincle_qpro import KINDS, drawn, there
    read_ = lambda name: (graphic / (name + '.bin')).read_bytes()
    first = {'face': 'b_kihon'}
    pictures = {}
    for kind in KINDS:
        pictures.update(own(kind, 'shikiyoku' if boss else 'bikini1') or there(kind, first.get(kind, 'kihon'), read_) or {})
    frames, out = motion(graphic / 'qp_main.bin'), []
    for face, start, length in MOTIONS:
        for t in range(start, start + length, STEP):
            ground = Image.new('RGBA', (90 * zoom, 120 * zoom), (70, 84, 108, 255))
            ground.alpha_composite(drawn(pictures, frames[t], zoom, face))
            out.append(ground)
    return out


def main():
    p = argparse.ArgumentParser()
    p.add_argument('folder', type=Path)
    p.add_argument('--write', action='store_true', help='the templates that are not there yet')
    p.add_argument('--graphic', type=Path)
    p.add_argument('--out', type=Path)
    a = p.parse_args()
    written = write_templates(a.folder) if a.write else []
    own, figures = Own(a.folder), []
    if a.graphic and a.out:
        a.out.mkdir(parents=True, exist_ok=True)
        for boss in False, True:
            if any((part == 'shikiyoku') == boss for _, part in own.parts):
                figures.append([])
                for n, picture in enumerate(preview(a.graphic, own, boss)):
                    file = a.out / ('%s-%02d.png' % ('boss' if boss else 'july', n))
                    picture.save(file)
                    figures[-1].append(str(file))
    print(json.dumps({'written': written, 'found': own.found, 'figures': figures}))


if __name__ == '__main__':
    main()
