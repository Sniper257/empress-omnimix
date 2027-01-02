#!/usr/bin/env python3
"""EMPRESS's menus with the pictures and animations of the SIRIUS arcade -> MEGAMIX/skins/menus/sirius.

  py sirius_menus.py SIRIUS_FOLDER MEGAMIX

Song select here: stand-ins for the player's own data1 containers 303 (the screen), 302 (score window), 0 (song wheel)
and 461 (the 3D background: sirius_club.py); every other screen in sirius_screens.py, mode select's 3D background in
sirius_globe.py. The arcade's animations run where EMPRESS's did and carry the game's callbacks, so the game goes on drawing its
texts and numbers. Lettering of our own: LEGGENDARIA. Nothing of either game ships.
"""
import argparse
import hashlib
import itertools
import re
import struct
import sys
from dataclasses import replace
from functools import lru_cache
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import native_anim as N  # noqa: E402
import text_native as T  # noqa: E402
import sirius_club  # noqa: E402
import sirius_ending  # noqa: E402
import sirius_launcher  # noqa: E402
import sirius_pictures  # noqa: E402
import sirius_gallery  # noqa: E402
import sirius_party  # noqa: E402
import sirius_warning  # noqa: E402
import sirius_party_play  # noqa: E402
import sirius_globe  # noqa: E402
import sirius_rotation  # noqa: E402
import sirius_names  # noqa: E402
import sirius_icon  # noqa: E402
import sirius_play  # noqa: E402
import sirius_signs  # noqa: E402
import style_logos  # noqa: E402
import sirius_screens as screens  # noqa: E402
import sirius_sounds as sounds  # noqa: E402
from arcade_import import sirius_graphics  # noqa: E402
from arcade_voices import extents  # noqa: E402
from native_anim import ANIMATION, CALLBACK, SPRITE, Record, Sprite  # noqa: E402
import older_frames  # noqa: E402
from older_frames import sheet  # noqa: E402

OUT = 'skins/menus/sirius'
CONTAINERS = 0, 302, 303, sirius_club.CONTAINER
SUBTRACT, NORMAL = 1, 2                                 # blends; an opacity is the sprite's % and, from bit 8, the picture's
MAINS = 6, 7, 14, 15, 17                                # the screen itself
LAST = 180                                              # of the screen's animations
PINK, BLUE = (275, 352), 205                            # hues, degrees


@lru_cache(32)                                          # folders are read again and again
def gcz(path):
    return sheet(path.read_bytes())


def cutter(folder, data, rects):
    """A function from a sprite's number to its image; its rectangles are in system.idx from `rects` on."""
    from PIL import Image
    sheets = [gcz(f) for f in sorted(folder.glob('*.gcz'), key=lambda f: int(f.stem))]

    def cut(n):
        x, y, w, h = struct.unpack_from('<4H', data, rects + 8 * n)
        out = Image.new('RGBA', (w, h))
        for k in range(y // 1024, (y + h - 1) // 1024 + 1):             # some run on into the next sheet
            part = sheets[k].crop((x, max(0, y - 1024 * k), x + w, min(sheets[k].height, y + h - 1024 * k)))
            out.paste(part, (0, max(0, 1024 * k - y)))
        return out
    return cut


class Arcade:
    """The sprites and animations of a folder with system.idx, by name."""
    def __init__(self, folder):
        self.folder, data = folder, (folder / 'system.idx').read_bytes()[4:]
        rects, at = struct.unpack_from('<I', data, 4)[0], struct.unpack_from('<I', data, 16)[0]
        end = max(m.end() for m in re.finditer(rb'\xff\xff\xff\xff.{32}', data, re.S))
        names = [(m[1].decode(), struct.unpack('<H', m[2])[0]) for m in re.finditer(rb'(\w+)\0(..)', data[end:], re.S)]
        count = next((n for n in range(1, len(names)) if names[n][1] != n), len(names))
        cut = cutter(folder, data, rects)
        self.sprites = {name: Sprite(cut(n)) for n, (name, _) in enumerate(names[:count])}
        read = N.records(data, lambda n: at + 36 * n, list(self.sprites.values()))
        self.animations = {name: read(at + 36 * n) for name, n in names[count:]}
        for animation in {id(a): a for a in self.reached()}.values():
            for r in animation.records:
                if r.keys[3]:                           # the turns stand one address further than on the PS2
                    r.keys[3] = N.key_list(data, struct.unpack('<I', struct.pack('<2h', *r.keys[3][0]))[0], N.KEYS[3])
                if r.blend in (SUBTRACT, 18):           # the game subtracts by a negative opacity
                    r.blend, r.keys[2] = SUBTRACT, [(t, 100 << 8 | -v & 255) for t, v in r.keys[2]]

    def reached(self):
        left, seen = list(self.animations.values()), []
        while left:
            a = left.pop()
            if not any(a is s for s in seen):
                seen.append(a)
                left += [r.what for r in a.records if r.kind == ANIMATION]
        return seen

    def image(self, name):
        return self.sprites[name].image.copy()

    def named(self, record):
        return next((n for n, s in (self.sprites if record.kind == SPRITE else self.animations).items() if s is record.what), None)

    def taken(self, animation, *names):
        """The records of an animation that show these."""
        return [r for r in self.animations[animation].records if r.kind != CALLBACK and self.named(r) in names]


def blue(colours, hue=BLUE):
    """EMPRESS's pinks as SIRIUS's blue, or another hue; every other colour as it is."""
    import colorsys
    out = colours.copy()
    for i, (r, g, b, _) in enumerate(colours.tolist()):
        h, s, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
        if s > .08 and PINK[0] <= h * 360 <= PINK[1]:
            out[i, :3] = [round(255 * c) for c in colorsys.hsv_to_rgb(hue / 360, min(1, s * 1.15), v)]
    return out


def bluer(image, change=blue):
    """An image with a change of its colours."""
    import numpy as np
    from PIL import Image
    a = np.asarray(image)
    colours, at = N.distinct_colours(a.reshape(-1, 4), return_inverse=True)
    return Image.fromarray(change(colours)[at.ravel()].reshape(a.shape))


def hued(image, hue, strength=1., only=.1):
    """An image's coloured parts in another hue (0..1)."""
    import numpy as np
    from PIL import Image
    a = np.asarray(image.convert('RGB').convert('HSV')).copy()
    lit = a[:, :, 1] > only * 255
    a[:, :, 0][lit] = round(hue * 255)
    a[:, :, 1] = np.minimum(a[:, :, 1] * strength, 255).astype(np.uint8)
    out = Image.fromarray(a, 'HSV').convert('RGB').convert('RGBA')
    out.putalpha(image.getchannel('A'))
    return out


# LEGGENDARIA in letters of our own, after the arcades' for the other difficulties: lines on a field of 1 x 1
LETTERS = {'L': ['0,0 0,1 1,1'], 'E': ['1,0 0,0 0,1 1,1', '0,.58 .8,.58'], 'G': ['1,0 .3,0 0,.17 0,1 1,1 1,.58 .6,.58'], 'N': ['0,1 0,0', '0,.17 1,.83', '1,1 1,0'],
           'D': ['0,0 .7,0 1,.22 1,.78 .7,1 0,1 0,0'], 'A': ['0,1 0,.17 .3,0 1,0 1,1', '0,.58 1,.58'], 'R': ['0,1 0,0 1,0 1,.58 0,.58', '.67,.58 1,.83 1,1'],
           'I': ['0,0 0,1']}
FOR_SIGNS = {'O': ['0,0 1,0 1,1 0,1 0,0'], 'K': ['0,0 0,1', '1,0 .1,.5 1,1'], 'X': ['0,0 1,1', '1,0 0,1'], 'T': ['0,0 1,0', '.5,0 .5,1']}      # OK, EXIT
LETTER, STROKE, FINE = (3, 6), 1.36, 25                # px: its field, its lines (a white pixel, a little of those beside it); how much finer it is drawn first
PURPLE, RED = .78, .985
GLOW = 176, 32, 255


def lettering(word, colour, round_, width=1.1, most=1.):
    """The word, smooth, seven rows high as the arcades', 3 px of room on every side for its soft edge (at most so opaque)."""
    from PIL import Image, ImageDraw, ImageFilter
    wide = [0 if c == 'I' else LETTER[0] for c in word]
    size = round(sum(wide) + 2 * len(word)) + 5, 13
    fine = Image.new('L', (size[0] * FINE, size[1] * FINE))
    draw, half = ImageDraw.Draw(fine), STROKE * FINE / 2
    x = 3.5                                             # the middle of a pixel, as all upright lines
    for c, w in zip(word, wide):
        for line in LETTERS.get(c) or FOR_SIGNS[c]:
            points = [((x + float(a) * w) * FINE, (3.5 + float(b) * LETTER[1]) * FINE) for a, b in (point.split(',') for point in line.split())]
            draw.line(points, 255, round(2 * half))
            for a, b in points:
                draw.ellipse((a - half, b - half, a + half, b + half), 255)
        x += w + 2
    mask = fine.resize(size, Image.BOX)
    out = Image.new('RGBA', size, round_ + (0,))
    out.putalpha(mask.filter(ImageFilter.GaussianBlur(width)).point(lambda v: min(int(255 * most), int(v * 3.2))))
    out.alpha_composite(Image.merge('RGBA', [Image.new('L', size, v) for v in colour] + [mask]))
    return out


# The difficulty panel: four boxes where the arcade has three, clear of the wheel's badges
BOX, PITCH, FIRST = 57, 62, 58                          # a box's width, from one to the next, the first one's x
ARCADE_BOX = 64
PANEL = 18, 247
BAR, BAR_LINE = 37, 57                                  # where its bar begins, where in that its blue line
RIGHT = 312                                             # where what stands beside the wheel ends
LINE = 294                                              # the information lines' length: they are shown a little larger
PANEL_DRAW = 96                                         # select_badges.c: the callback that draws the panel's changing parts
COMING = (0, -378), (16, 27), (20, 0)                   # how it comes in: the frame, px beside its place; opacities
COMING_LIGHT, COMING_FLASH = [(0, 0x6301), (20, 0x163)], [(16, 0x6464), (18, 0x6464), (20, 0x6401), (22, 0x6401), (24, 0x6464), (26, 0x6401)]
LEVELS = 'BLACK', 'NORMAL', 'HYPER', 'ANOTHER'          # then LEGGENDARIA's
FIRST_NEW = 246                                         # 303's own sprites end there: 5 x 12 levels, then the rest
# the arcade's own panel, for SIRIUS as a PS2 game: three boxes, 80 px apart (select_badges.c); its mark for charge notes
ARCADE_PANEL = 154, 278                                 # the first box's middle
LAUNCHER = 'launcher.bin'                               # logo and background of our launcher (sirius_launcher.py)
SAVE_ICON = 'save.ico'                                  # of its save file on the memory card
PS2 = '%dps2.if'                                        # a container's other version, for that
ALONE_2P, ALONE_DP = 40, 42                             # sprites: the left plate of a player on the 2P side, DOUBLE PLAY's
NAME_AT = 42, 16                                        # a player's name from the plate's place; how far above or below it may be
PLATES = {56: 'NORMAL', 55: 'HYPER', 53: 'ANOTHER', 52: 'VERY_EASY', 57: 'EASY', 58: 'HARD'}
LEGGENDARIA, DECIDE, BLACK, RIVALS = 54, 30, 233, 21


def panel(arcade, boxes):
    """The panel's bar with its boxes, from BAR px right of its left end on: the arcade's at our pitch, LEGGENDARIA's box ours."""
    from PIL import Image
    bar, begin = arcade.image('DIF_BAR_RIGHT'), arcade.image('DIF_BAR_RIGHT_BEGIN')
    out = Image.new('RGBA', (PITCH * (len(boxes) - 1) + BOX + 12, bar.height))
    x = FIRST - PANEL[0] - BAR
    out.paste(bar.crop((82, 0, 83, bar.height)).resize((out.width - 5, bar.height)), (0, 0))
    out.paste(bar.crop((247, 0, 252, bar.height)), (out.width - 5, 0))
    out.paste(bar.crop((0, 0, 2, BAR_LINE + 3)), (0, 0))    # its left edge, which parts it from DIFF
    for name in boxes:
        source, at = (begin, {'VERY_EASY': 0, 'EASY': 80, 'HARD': 160}[name]) if name in ('VERY_EASY', 'EASY', 'HARD') else \
            (bar, {'NORMAL': 14, 'HYPER': 94, 'ANOTHER': 174}.get(name, 174))
        box = narrow(source.crop((at, 0, at + ARCADE_BOX, BAR_LINE if source is bar else source.height)))
        if name == 'LEGGENDARIA':
            box.paste(box.crop((2, 43, 3, 56)).resize((BOX - 4, 13)), (2, 43))
            word = lettering(name, (255, 255, 255), (4, 14, 20), most=.72)
            box.alpha_composite(word, ((BOX - word.width) // 2, 42))
        out.paste(box, (x, 0 if source is bar else 9))
        x += PITCH
    end = bar.crop((220, BAR_LINE + 3, bar.width, bar.height))  # the blue line's
    out.paste(end, (out.width - end.width, BAR_LINE + 3))
    return out


def panel_left(arcade):
    """Its left end, which jumps out when the difficulty changes: narrower, without its joint to the bar."""
    from PIL import Image
    image = arcade.image('DIF_BAR_LEFT')
    out = Image.new('RGBA', (image.width - 21, image.height))
    for x, a, b in (0, 0, 7), (7, 11, 36), (32, 53, image.width):
        out.paste(image.crop((a, 0, b, image.height)), (x, 0))
    return out


def narrow(image):
    """A box or plate of the arcade's at our boxes' width."""
    from PIL import Image
    return image.resize((image.width - ARCADE_BOX + BOX, image.height), Image.LANCZOS)


def plate(arcade):
    """ANOTHER's plate in purple with our lettering."""
    out = narrow(hued(arcade.image('DIF_BAR_ANOTHER'), PURPLE, 1.1))
    out.paste((0, 0, 0, 255), (1, 37, BOX - 1, 48))
    word = lettering('LEGGENDARIA', (255, 255, 255), GLOW, most=.7)
    out.alpha_composite(word, ((BOX - word.width) // 2, 37))
    return out


def blackened(image):
    """What is light in a picture of ANOTHER's dark, its lettering, line and edge as they are: the black ANOTHER, as in the home versions."""
    from PIL import Image
    out = image.copy()
    band = image.crop((1, 3, image.width - 1, 37))
    grey = band.convert('L')
    out.paste(Image.merge('RGBA', [grey.point(lambda v, k=k: int((v / 255) ** 3 * k)) for k in (120, 44, 58)] + [band.getchannel('A')]), (1, 3))
    return out


def panel_parts(arcade):
    """What select_badges.c draws after the levels: the bar, BEGINNER's, their left end, the strip under it, then what colours
    a lit box (in the order of its plates)."""
    another = arcade.image('DIF_ANOTHER_BG')
    lit = [arcade.image('DIF_%s_BG' % n) for n in ('NORMAL', 'HYPER')] + [another, hued(another, PURPLE)] + [arcade.image('DIF_BAR_EASY_BG')] * 3
    return [panel(arcade, ('NORMAL', 'HYPER', 'ANOTHER', 'LEGGENDARIA')), panel(arcade, ('VERY_EASY', 'EASY', 'HARD')), panel_left(arcade),
            arcade.image('DIF_BAR_UNDER'), *map(narrow, lit)]


def arcade_parts(arcade):
    """The same of the arcade's own panel, and after them the mark for charge notes."""
    begin = arcade.image('DIF_BAR_RIGHT')
    begin.paste(arcade.image('DIF_BAR_RIGHT_BEGIN'), (14, 9))
    return [arcade.image('DIF_BAR_RIGHT'), begin, arcade.image('DIF_BAR_LEFT'), arcade.image('DIF_BAR_UNDER'),
            *(arcade.image('DIF_%s_BG' % n) for n in ('NORMAL', 'HYPER', 'ANOTHER')), hued(arcade.image('DIF_ANOTHER_BG'), RED), *[arcade.image('DIF_BAR_EASY_BG')] * 3, arcade.image('LIST_CN')]


def number(image):
    """A level, in the middle of the size they share."""
    from PIL import Image
    out = Image.new('RGBA', (46, 26))
    out.paste(image, ((46 - image.width) // 2, (26 - image.height) // 2))
    return out


def still(sprite, x, y, start=0, end=LAST, blend=0, alpha=(), zoom=(), kind=SPRITE, pivot=(0, 0), loop=0):
    return Record(kind, sprite, blend, start, end, pivot, [[(start, x, y, 0)], [(*z, 0) for z in zoom], list(alpha), []], loop)


BUTTON_SPRITES = 141, 142, 160, 161, 164, 165           # OK, EXIT and their keys
KEYPADS = 164, 165
HINT_SPRITES, HINT_ANIMATIONS, FIRST_HINT_SPRITES = (150, 151, 166), (26, 41), (154, 155)


def button(record, place):
    x, y, size = place
    t = record.start
    return still(record.what, x + (record.keys[0][0][1] - 436) * size // 100, y, t, record.end, zoom=((t, 100, 0), (t + 14, 100, 100)),
                 pivot=tuple(p * size // 100 for p in record.pivot))


def smaller(image, size):
    """OK, EXIT or one of their buttons at `size` %: shrunk by the game, thin lines go missing."""
    from PIL import Image
    return image.resize((round(image.width * size / 100), round(image.height * size / 100)), Image.LANCZOS)


def keypad(image):
    """The game's little keypad (a row of keys full, the other empty) smaller, drawn anew."""
    from PIL import Image, ImageDraw
    full = image.getpixel((5, 4))[3] > 128              # the upper row
    colour = image.getpixel((5, 4) if full else (2, 13))
    out = Image.new('RGBA', (19, 13))
    draw = ImageDraw.Draw(out)
    for x, y, lit in [(2 + 5 * k, 0, full) for k in range(3)] + [(5 * k, 7, not full) for k in range(4)]:
        draw.rectangle((x, y, x + 3, y + 5), fill=colour if lit else None, outline=colour)
    return out


def kept(native, old, buttons, hint=None, hint_first=None):
    """What stays of EMPRESS's main animation: (its buttons, hints and callbacks, the wheel's, whether it has the difficulties).
    The arcades have no OK and EXIT and speak of a VEFX button; without places for the hints they go."""
    n = {id(s): i for i, s in enumerate(native.sprites)}
    a = {id(x): i for i, x in enumerate(native.animations)}
    out, wheel = [], []
    panels = any(r.kind == CALLBACK and r.what == 12 for r in old)
    for r in old:
        what = n.get(id(r.what)) if r.kind == SPRITE else a.get(id(r.what)) if r.kind == ANIMATION else r.what
        if r.kind == SPRITE and what == 234:
            out.append(r)
        elif r.kind == SPRITE and what in BUTTON_SPRITES:
            out.append(button(r, buttons))
        elif r.kind == SPRITE and what in HINT_SPRITES or r.kind == ANIMATION and what in HINT_ANIMATIONS:
            out += [r.moved(*hint)] if hint else []
        elif r.kind == SPRITE and what in FIRST_HINT_SPRITES:
            out += [r.moved(*hint_first)] if hint_first else []
        elif r.kind == CALLBACK and 18 <= what <= 24:                           # the wheel, under the plates
            wheel.append(r)
        elif r.kind == CALLBACK and 74 <= what <= 81 or r.kind == ANIMATION and what == 43:
            out.append(r)
    return out, wheel, panels


def screen(native, arcade, old, begin, ps2=False, party=False):
    """EMPRESS's main animation (old) with the arcade's parts, front to back."""
    main = 'MUSIC_BEGIN_IN' if begin else 'MUSIC_IN'
    out, wheel, panels = kept(native, old, BUTTONS, *(() if party else (HINT, HINT_FIRST)))
    if panels:
        x, y = ARCADE_PANEL if ps2 else (FIRST + BOX // 2, PANEL[1] + 31)
        if ps2 and not party:                           # DIF_IN, and once it is there the levels
            come = [(t, x + by, y, 0) for t, by in COMING]
            out += [Record(CALLBACK, PANEL_DRAW, NORMAL, start, end, (coming, 0), [way, [(0, 100, 100, 0)], light, []]) for coming, start, end, way, light in (
                (1, 16, 26, come, COMING_FLASH), (1, 0, 60, come, COMING_LIGHT), (0, 60, LAST, [(60, x, y, 0)], []))]
        else:
            out.append(still(PANEL_DRAW, x, y, 16, zoom=((16, 100, 0), (30, 100, 100)), kind=CALLBACK, pivot=(0, 0)))
    skip = {'B_START', 'B_START_BG', 'B_VEFX', 'B_VEFX_BG', 'B_BEGIN', 'B_BEGIN_BG', 'BUTTON', 'SETSUMEI2', 'SETSUMEI2_BG',
            'SETSUMEI1A', 'SETSUMEI1_BG', 'LIFE_MU_TEX', 'X_START_FLASH', 'X_VEFX_FLASH', 'X_B_BEGIN_FLASH', 'FLASH', 'TIME_REMAIN_LINE'}
    if party:
        skip -= OWN_HINTS
    if not panels:
        skip |= {'INFORMATION', 'IN_FRAME_04', 'IN_FRAME_05'}
    for r in arcade.animations[main].records:
        name = arcade.named(r) if r.kind != CALLBACK else None
        if name and name not in skip:
            out.append(r)
    return out + wheel + arcade.animations['MUSIC_BEGIN_BG' if begin else 'MUSIC_BG'].records + ([] if arcade.club else [backdrop(native)])


def backdrop(native):
    """Black over EMPRESS's turning rings, where the club is missing."""
    return still(native.sprites[BLACK], 320, 240, zoom=((0, 8000, 6000),), pivot=(4, 4))


BUTTONS = 480, 39, 80                                   # OK and EXIT: x, y, %
HINT, HINT_FIRST, HINT_SELECT = (-37, 22), (-44, 22), (-37, 20)
OWN_HINTS = {'B_START', 'B_START_BG', 'BUTTON', 'LIFE_MU_TEX', 'X_START_FLASH'}       # PARTY MODE's, all true here too
UP = 0, -15                                             # what EMPRESS has lower beside the wheel
ARROWS = 49                                             # beside the wheel, over its badges


def halved(arcade, *names):
    """Soft pictures at half their size, shown at twice the zoom: a quarter of the memory."""
    from PIL import Image
    small = set()
    for name in names:
        s = arcade.sprites[name]
        s.image = s.image.resize((-(-s.image.width // 2), -(-s.image.height // 2)), Image.BOX)
        small.add(id(s))
    for r in {id(r): r for a in arcade.reached() for r in a.records if id(r.what) in small}.values():
        r.pivot = tuple(p // 2 for p in r.pivot)
        r.keys[1] = [(t, 2 * x, 2 * y, *rest) for t, x, y, *rest in r.keys[1] or [(0, 100, 100, 0)]]


def unlabelled(box):
    """The arcade's box for the remaining time, for OK and EXIT."""
    box.paste(box.crop((126, 4, 127, 20)).resize((78, 16)), (130, 4))


def own_places(native, recolour):
    """Where EMPRESS's own hints and texts go, and OK and EXIT at their size."""
    A, S = native.animations, native.sprites
    for n in BUTTON_SPRITES:
        image = native.image(S[n]).convert('RGBA')
        S[n].image = recolour(keypad(image) if n in KEYPADS else smaller(image, BUTTONS[2]))
    native.lent = 12,                                   # the folders' titles (arcade_style.py)
    for n in (5, 9, 10):
        A[n].records = [r.moved(*HINT_SELECT) for r in A[n].records]
    for n in (2, 3, 24):
        A[n].records = [r.moved(*UP) for r in A[n].records]
    A[25].records = [Record(**{**r.__dict__, 'keys': [[(t, 420, 56, 0) for t, *_ in r.keys[0]], *r.keys[1:]]})
                     for r in A[25].records if r.kind == CALLBACK]


# The song's or folder's texts beside the wheel: the arcade's animation for each of the game's, and the game's callbacks for
# the arcade's, under numbers of our own (LOOK_OWN in select_badges.c), as ReMOD moves the game's to the left
TEXTS = {2: 'BPM', 3: 'BPM2', 4: 'CATEGORY_CHANGE', 16: 'MUSIC_NUMBER', 24: 'SOUND_INFO'}
LOOK_OWN = 256
TEXT_CALLS = {LOOK_OWN + own: number for own, number in ((2, 40), (3, 41), (4, 42), (5, 43), (6, 44), (7, 45), (8, 109), (9, 110),
              (25, 46), (26, 47), (27, 48), (28, 49), (42, 102), (43, 101), (44, 103))}
FOLDER_PICTURE = 41                                     # the game's alone, in SOUND_INFO's place


def texts(native, arcade):
    """All where the arcade has them; in OMNIMIX the runtime moves them to the left (select_badges.c, info_shift)."""
    own, done = {number: n for n, number in TEXT_CALLS.items()}, {}

    def taken(animation):
        if id(animation) not in done:
            done[id(animation)] = out = replace(animation, records=[])
            out.records += [replace(r, what=own[r.what]) if r.kind == CALLBACK else replace(r, what=taken(r.what)) if r.kind == ANIMATION else r
                            for r in animation.records]
        return done[id(animation)]
    for n, name in TEXTS.items():
        old, new = native.animations[n], taken(arcade.animations[name])
        old.records = [r for r in old.records if r.kind == CALLBACK and r.what == FOLDER_PICTURE] + new.records
        old.length, old.middle = new.length, new.middle


def only_used(native):
    """Without EMPRESS's art that nothing shows any more."""
    from PIL import Image
    for n in NESTED:                                        # only parts of what was replaced
        native.animations[n].records = []
    used, blank = native.used(), Image.new('RGBA', (1, 1))
    place = set() if native.animations[PLACE[0]].records else PLACE_ONLY
    for n, sprite in enumerate(native.sprites):
        if n in EMPRESS_ONLY | place and id(sprite) not in used:
            sprite.image, sprite.sheet = blank, None


def one_plate(animations, S, plates, absent, blank, both):
    """One player has one plate, at the left, whichever side plays (the arcade's 0x418000, 0x47c280): EMPRESS's plate of the
    side nobody is on goes (`absent`: the 1P one, which becomes the 2P-side player's own; `blank`: DOUBLE PLAY's right one), and
    a 2P-side player's name stands in the left plate. `both`: the lit plates of two players, who keep theirs."""
    at = lambda r: r.keys[0][0][1:3]
    for a in animations:
        plate = lambda r: r.kind == SPRITE and any(r.what is S[n] for n in plates)
        shown = {n for n in plates if any(r.what is S[n] for r in a.records)}
        if not shown & {absent, absent + 1, blank} or set(both) <= shown:
            continue
        left, row = min(at(r) for r in a.records if plate(r))
        records = []
        for r in a.records:
            right = (plate(r) or r.kind == CALLBACK and r.keys[0] and abs(at(r)[1] - row) <= NAME_AT[1]) and at(r)[0] > 320
            if right and r.kind == CALLBACK and blank not in shown:
                r = r.moved(left + NAME_AT[0] - at(r)[0], 0)
            elif right:
                continue
            records.append(r)
        a.records = records


def song_select(native, arcade, ps2=False, party=False):
    """Container 303; ps2: with the arcade's own difficulty panel, whose ANOTHER turns black for the fourth."""
    from PIL import Image
    arcade.sprites['DE_BG'].alone = True                    # soft colours over the whole screen
    halved(arcade, 'DE_BG', 'DE_BG_2', 'IN_FRAME_GRADATION', *('3D_BIG_MARK%02d' % n for n in range(30)))
    A, S = native.animations, native.sprites
    screens.sirius_home.meant(native, 303)
    for name in () if ps2 else ('IN_FRAME_04', 'IN_FRAME_05'):
        shorten(arcade.sprites[name], arcade.sprites[name].image.width - LINE)
    if len(S) != FIRST_NEW:
        raise ValueError('unknown container 303')
    unlabelled(arcade.sprites['TIME_REMAIN1'].image)
    for n in MAINS:
        A[n].records = screen(native, arcade, A[n].records, n == 15, ps2, party)
    own_places(native, bluer)
    texts(native, arcade)
    A[ARROWS].records, A[ARROWS].length = arcade.animations['YAJI_LOOP'].records, arcade.animations['YAJI_LOOP'].length
    for n, shown in ((30, 12), (31, 13)):                   # one player, two; without EMPRESS's flash, zooms and fade over it
        A[n].records = chosen(arcade, n == 31)
        A[shown].records = A[shown].records[-1:]

    for n, name in PLATES.items():
        S[n].image = arcade.image('DIF_BAR_' + name) if ps2 else narrow(arcade.image('DIF_BAR_' + name))
    S[LEGGENDARIA].image = blackened(arcade.image('DIF_BAR_ANOTHER')) if ps2 else plate(arcade)
    S[DECIDE].image, S[RIVALS].image = arcade.image('DIF_BAR_DECIDE'), arcade.image('RIVAL_WINDOW')
    for n, name in ((185, 'BPM'), (167, 'BPM_NAMI')):
        S[n].image = centred(arcade.image(name), S[n].size)
    options = Arcade(arcade.folder.parent / 'opt_select')     # the program shows its plates, not song select's own
    for n, image in ((ALONE_2P, options.image('PLAYER_02_LEFT')), (ALONE_DP, options.image('PLAYER_DP')), (44, arcade.image('PLAYER01')),
                     (45, arcade.image('PLAYER02'))):
        S[n].image = Image.new('RGBA', S[n].size)
        S[n].image.paste(image, (2, 0))
    one_plate(A, S, range(40, 46), ALONE_2P, 43, (44, 45))
    S[41].image = S[43].image = Image.new('RGBA', (1, 1))
    for level in LEVELS + ('LEGGENDARIA',):
        for k in range(1, 13):
            img = arcade.image('DIF_%s_%02d' % (level if level in LEVELS else 'ANOTHER', k))
            S.append(Sprite(number(img if level in LEVELS or ps2 else hued(img, PURPLE))))
    for n in PLACE if ps2 else ():
        A[n].records = []
    S += [Sprite(image) for image in (arcade_parts if ps2 else panel_parts)(arcade)]
    sirius_signs.corner(native, 303, sys.modules[__name__])
    only_used(native)
    if ps2 and not party:
        for n, name in FAILED.items():
            native.sprites[n] = Sprite(arcade.image(name))
    for n in range(len(native.file.sizes)):
        native.palettes[n] = blue


NESTED = 11, 35, 36
PLACE = 1, 8                                            # the question before EMPRESS PLACE, its door: not in SIRIUS PS2
UNDER = 36                                              # select_badges.c: free for what moves under the menu
# sprites of EMPRESS's screen that nothing but its animations showed
FAILED = {28: 'SO_DEAD', 29: 'SS_MISS'}                  # the folder's row and its name when it is open, in places of EMPRESS_ONLY (launcher/main.c); the later arcades' too
PLACE_ONLY = {1, 9, 10, 19, 124, 125, 127, 134, 140, 143}
EMPRESS_ONLY = {2, 3, 8, 11, 14, 15, 18, 20, 22, 23, 24, 25, 26, 27, 28, 29, 36, 46, 47, 50, 51, 59, 60, 61, 62, 63, 64, 74, 138, 139,
                149, 158, 244, 31, 32, 33, 34, 35}


def centred(image, size):
    from PIL import Image
    out = Image.new('RGBA', size)
    out.paste(image, ((size[0] - image.width) // 2, (size[1] - image.height) // 2))
    return out


def shaded(image, by):
    from PIL import Image
    r, g, b, a = image.split()
    return Image.merge('RGBA', [c.point(lambda v: int(v * by)) for c in (r, g, b)] + [a])


# After a song was chosen. The arcade's callbacks and the game's: genre, title and artist centred, then the same from the
# left (LOOK_TEXT in select_badges.c), and the stage
LOOK_TEXT = 97
STAGE = 27
DECIDED = {91: 70, 92: 72, 93: 71, 1: LOOK_TEXT, 2: LOOK_TEXT + 1, 3: LOOK_TEXT + 2, STAGE: 46}


def chosen(arcade, two=False):
    """The screen after a song was chosen, as in the arcade; two: with two players the stage stands elsewhere."""
    records = arcade.animations['MUSIC_DECIDE'].records
    if two:
        records = [r for r in records if r.kind == CALLBACK and r.what != STAGE] + arcade.animations['MUSIC_DECIDE_2PP'].records
    return [replace(r, what=DECIDED[r.what]) if r.kind == CALLBACK else r for r in records]


def shorten(sprite, by):
    """A long line's picture without `by` columns of its middle."""
    from PIL import Image
    img = sprite.image
    out, at = Image.new('RGBA', (img.width - by, img.height)), (img.width - by) // 2
    out.paste(img.crop((0, 0, at, img.height)))
    out.paste(img.crop((at + by, 0, img.width, img.height)), (at, 0))
    sprite.image = out


def framed(window, size):
    """An arcade's score window, drawn out to another size."""
    from PIL import Image
    w, h = window.size
    out = Image.new('RGBA', size)
    e = 6
    xs, ys = ((0, 0, e, e), (e, e, w - 2 * e, size[0] - 2 * e), (w - e, size[0] - e, e, e)), \
             ((0, 0, e, e), (e, e, h - 2 * e, size[1] - 2 * e), (h - e, size[1] - e, e, e))
    for x, tx, sw, dw in xs:
        for y, ty, sh, dh in ys:
            out.paste(window.crop((x, y, x + sw, y + sh)).resize((dw, dh), Image.BILINEAR), (tx, ty))
    return out


def score_windows(native, window, title, level, gauge):
    """Container 302's: song select's with what never changes in it, the other one drawn out (launcher/main.c, SCORE_WINDOW)."""
    from PIL import Image
    S = native.sprites
    S[1].image = framed(window, S[1].size)
    out = Image.new('RGBA', S[0].size)
    for image, at in ((window, (0, 0)), (title, (7, 3)), (level, (137, 3)), (gauge, (8, 56))):
        out.alpha_composite(image, at)
    S[0].image = out


def see_through(native, boxes, shapes):
    """EMPRESS takes a box's shape from the screen and adds the box to it; ours says itself what shows through it."""
    boxes, shapes = ({id(native.sprites[n]) for n in numbers} for numbers in (boxes, shapes))
    for a in native.animations:
        a.records = [r for r in a.records if not (r.blend == SUBTRACT and id(r.what) in shapes)]
        for r in a.records:
            if r.blend == NORMAL and id(r.what) in boxes:
                r.keys[2] = [(t, 100 - (v & 255) << 8 | v & 255) for t, v in r.keys[2]]


STAGES = {8: '1ST', 5: '2ND', 4: 'FINAL', 3: 'EXTRA'}
BPM_DIGITS = 111


def score_window(native, arcade):
    """Container 302: the windows; the rest keeps its colours but for the pinks."""
    score_windows(native, *(arcade.image(n) for n in ('SCO_DATA_W', 'SCO_DATA_FONT', 'DJ_LEVEL', 'SCO_DATA_DJLV')))
    for n in (2, 122, 124):
        native.sprites[n].image = bluer(native.image(n))
    for n in screens.OPTIONS_ON:
        native.sprites[n].image = bluer(native.image(n), screens.lettered)
    for n, name in STAGES.items():
        native.sprites[n].image = centred(arcade.image('MU_' + name), (128, 48))
    for k in range(10):
        native.sprites[BPM_DIGITS + k].image = arcade.image('BPM%d' % k)


def added(image, under):
    """What has to be added to the picture under it for this one: the game adds the chosen row's light."""
    from PIL import ImageChops
    out = ImageChops.subtract(image.convert('RGB'), under.convert('RGB').crop((0, 0, *image.size))).convert('RGBA')
    out.putalpha(image.getchannel('A'))
    return out


# a row's level: BEGINNER's are signs in the arcade, digits on the PS2
WHEEL_LEVELS = {'BEG1': 125, 'BEG2': 126, 'BEG3': 127}


def wheel(native, arcade):
    """Container 0: the chosen row and its light, the lift of the scroll bar."""
    S = native.sprites
    native.lent = 0,                                    # the folders' names
    S[0].image = arcade.image('CA_WAKU').resize(S[0].size)
    S[55].image = added(arcade.image('LISTR'), arcade.image('LISTB'))
    S[20].image, S[64].image = arcade.image('Y_GAUGE2'), arcade.image('Y_GAUGE')            # where: launcher/main.c, SCROLL_BAR
    for level, digit in WHEEL_LEVELS.items():
        S[digit].image = arcade.image('LIST_' + level)
    for n in 172, 176, 177:                                  # SINGLE, DOUBLE, DJ POINT
        S[n].image = bluer(native.image(n))
    S[210].image = hued(native.image(210), BLUE / 360, 1.3, .02)


BUILD = {303: song_select, 302: score_window, 0: wheel}

# Song select on the EXTRA STAGE (event.c): PARALLEL ROTATION's five folders, then without one of them
EVENT, GATE = '303event%d.if', '303gate%d.if'
EVENT_VERSIONS = 11, 12, 13, 14, 15
NOTES = 'REMIX', 'CS_SONG_CONV', 'CHARGE_NOTE', 'BOSS'     # LOOK_NOTES there: NOTE INFORMATION's
NOTE_LINES = {7001: 250, 7002: 251}                     # the arcade's callbacks for them, and ours
KEYS = 'KEY_N', 'KEY_H', 'KEY_A'                         # LOOK_KEYS in select_badges.c: after the difficulty panel's
EVENT_TITLE, EVENT_BAR = 103, 54                        # sprites: an open folder's name, its row in the list
EVENT_FRAME, EVENT_PLACE, GATE_LOGO = 5000, 5001, 777   # the arcade's callbacks for a style's pictures


def borrowed(arcade, other, name, pictures):
    """Another folder's animation, its pictures in place of this one's of the same names; pictures: for callbacks."""
    def own(sprite):
        name = names[id(sprite)]
        if name not in arcade.sprites or arcade.sprites[name].size != sprite.size:
            arcade.sprites[name] = sprite
        elif id(sprite) not in taken_over:
            arcade.sprites[name].image = sprite.image
        taken_over.add(id(sprite))
        return arcade.sprites[name]
    taken_over = set()
    names, seen = {id(s): n for n, s in other.sprites.items()}, {}

    def taken(animation):
        if id(animation) not in seen:
            seen[id(animation)] = out = replace(animation, records=[])
            for r in animation.records:
                if r.kind == CALLBACK and r.what in pictures:
                    picture = pictures[r.what]
                    r = replace(r, kind=SPRITE, what=other.sprites[picture]) if picture in other.sprites else replace(r, kind=ANIMATION, what=other.animations[picture])
                out.records.append(r if r.kind == CALLBACK else replace(r, what=own(r.what) if r.kind == SPRITE else taken(r.what)))
        return seen[id(animation)]
    animation = taken(other.animations[name])
    for a in seen.values():
        arcade.animations.setdefault('%s %d' % (name, id(a)), a)
    return animation


def event_select(original, arcade, boss, version):
    """SIRIUS PS2's song select on the EXTRA STAGE, all of the arcade's; version: of the folder's style, or None for the first event's."""
    if version:
        place = 'BG_VER%d' % version
        pictures = {EVENT_FRAME: 'IN_FRAME1_VER%d' % version, EVENT_PLACE: place}
        ways = borrowed(arcade, boss, 'BOSS_IN', pictures), borrowed(arcade, boss, 'BOSS_BG', pictures)
        for name in 'MUSIC_DECIDE', 'MUSIC_DECIDE_2PP':
            arcade.animations[name] = borrowed(arcade, boss, name, pictures)
        title, bar = boss.image('SS_BOSS'), boss.image('SO_BOSS%d' % (version - 10))
        halved(arcade, place)
    else:
        ways = arcade.animations['EXTRA_IN'], arcade.animations['EXTRA_BG']
    arcade.animations['MUSIC_IN'], arcade.animations['MUSIC_BG'] = ways
    native = N.Native(original)
    song_select(native, arcade, True)
    if version:
        native.sprites[EVENT_TITLE].image, native.sprites[EVENT_BAR].image = title, bar
        note_information(native, arcade, boss)
        native.sprites += [Sprite(boss.image(name)) for name in (*KEYS, *('SONG_INFO_' + n for n in NOTES))]
    return native.packed()


def note_information(native, arcade, boss):
    """NOTE INFORMATION beside the difficulties, and what it says with the song's texts; no arrows: the gems turn instead."""
    parts = borrowed(arcade, boss, 'DIF_IN', {}).records, borrowed(arcade, boss, 'DIF_ROOP', {}).records
    name = {id(s): n for n, s in arcade.sprites.items()}
    come, stay = ([r for r in p if r.kind == SPRITE and name[id(r.what)] in NOTE_PLATE] for p in parts)
    plates = [replace(r, end=60) for r in come]
    for at in range(60, 180, 60):
        plates += [replace(r, start=at, end=at + 60, keys=[[(t + at, *v) for t, *v in k] for k in r.keys]) for r in stay]
    for n in MAINS:
        records = native.animations[n].records
        first = next((k for k, r in enumerate(records) if r.kind == CALLBACK and r.what == PANEL_DRAW), None)
        if first is not None:
            records[first:first] = plates
    texts = native.animations[next(n for n, name in TEXTS.items() if name == 'SOUND_INFO')]
    texts.records = [replace(r, what=NOTE_LINES[r.what]) for r in boss.animations['NOTE_INFO'].records] + texts.records
    native.animations[ARROWS].records = []


NOTE_PLATE = 'CYLINDER_GLOW', 'SONG_INFO_CYLINDER', 'CYLINDER_PLUG', 'LINE_W'


def gate_select(original, arcade, boss, version):
    """The ordinary one with PARALLEL ROTATION's row, its question and its gate, in the places of EMPRESS PLACE's."""
    native = N.Native(original)
    song_select(native, arcade, True)
    halved(boss, 'PR_WHITE_BG', 'BG_BREAK1', 'BG_BREAK2', 'BG_BREAK3', 'IN_FRAME_GRADATION', '2_BG_BLACK', 'ATTENTION_BG', 'BLUERING')
    for n, name, change in (PLACE[0], 'BOSS_ATTENTION', {951: 1, 952: 0}), (PLACE[1], 'GATE_OPEN', {}):
        way = borrowed(boss, boss, name, {GATE_LOGO: 'VER_LOGO%d' % version})
        native.animations[n].records = [replace(r, what=change[r.what]) if r.kind == CALLBACK else r for r in way.records]
        native.animations[n].length = way.length
    native.sprites[EVENT_TITLE].image, native.sprites[EVENT_BAR].image = boss.image('SS_BOSS'), boss.image('SO_BOSS%d' % (version - 10))
    return native.packed()


def event_selects(original, arcades, at):
    """{file: bytes}: for each of the styles' folders the one that leads to it and the one inside, and the first event's."""
    versions = EVENT_VERSIONS if arcades('boss', True) else ()
    out = {}
    for n, v in enumerate((*versions, None)):
        at('song select on the EXTRA STAGE, %d of %d' % (n + 1, len(versions) + 1))
        out[EVENT % (n if v else len(EVENT_VERSIONS))] = event_select(original, arcades('mselect'), v and arcades('boss'), v)
        if v:
            out[GATE % n] = gate_select(original, arcades('mselect'), arcades('boss'), v)
    return out


# Song select of PARTY MODE, one for each event: its background, the character who asks for songs, and what the player has of
# fans, whose digits select_badges.c puts in
PARTY_EVENT = '303party%d.if'
PARTY_RESULT = '2party.if'                              # a song's result
ACCURATE_RESULT, ACCURATE_PARTY = '2accurate.if', '2partyaccurate.if'     # both as the arcade has them, for ACCURACY MODE (offdisc/launcher/main.c)
PARTY_CHARACTER, PARTY_TITLE = 132, 231
LEVEL_BLACK = FIRST_NEW + 48                            # the black ANOTHER's levels, which PARTY MODE has not
LOOK_BAR = FIRST_NEW + 60


def party_select(original, arcade, life, event):
    from PIL import Image
    pictures = {PARTY_CHARACTER: 'LIFE_MU_CHARA_%d' % event, PARTY_TITLE: 'LIFE_EV_%d_TITLE' % event}
    for part, own in ('IN', 'LIFE_MUSIC_IN'), ('BG', 'LIFE_MUSIC_BG_%d' % event):
        arcade.animations['MUSIC_' + part] = arcade.animations['MUSIC_BEGIN_' + part] = borrowed(arcade, life, own, pictures)
    for name in TEXTS.values():
        arcade.animations[name] = borrowed(arcade, life, name, {})
    native = N.Native(original)
    song_select(native, arcade, True, True)
    for sprite in native.sprites[LOOK_BAR:LOOK_BAR + 11]:   # the difficulty panel's
        sprite.image = Image.new('RGBA', (1, 1))
    for n, digit in enumerate(sirius_party.DIGITS, LEVEL_BLACK):
        native.sprites[n].image = life.image(digit)
    return native.packed()


def party_selects(original, arcades, at):
    out = {}
    for event in sirius_party.EVENTS:
        at('PARTY MODE: song select %d of %d' % (event, len(sirius_party.EVENTS)))
        out[PARTY_EVENT % (event - 1)] = party_select(original, arcades('mselect'), arcades(sirius_party.MENU), event)
    return out


def evened(files):
    """SIRIUS CS's song selects with as many sprites each: what the launcher adds has one number in all of them."""
    made = {name: N.Native(data) for name, data in files.items()}
    most = max(len(native.sprites) for native in made.values())
    for native in made.values():
        native.sprites += [replace(native.sprites[0], size=(1, 1)) for _ in range(most - len(native.sprites))]
    return {name: native.packed() for name, native in made.items()}


DATA1, ENTRIES = 134588, 0x239c80                       # the containers' first sector; the game's {id, sector, sectors, ?}


def own_containers(megamix, numbers=CONTAINERS):
    """{number: bytes} of the player's own."""
    exe, files = (Path(megamix) / 'EMPRESS' / 'SLPM_552.21').read_bytes(), extents(megamix)
    sectors = {n: struct.unpack_from('<I', exe, ENTRIES - 0x100000 + 0x80 + n * 16 + 4)[0] for n in numbers}
    return {n: (Path(megamix) / files[DATA1 + at][1]).read_bytes() for n, at in sectors.items()}


FAILURES = ImportError, OSError, ValueError, KeyError, IndexError, StopIteration, struct.error


def converted(label, megamix, folder, files, scripts, models, make, progress, numbers=(), more=b''):
    """An arcade's look into MEGAMIX/folder, unless what it is made of is the same as last time. numbers: the containers
    it changes beside song select's; more: what else it is made of; make can give other files by their names. models: {container of a 3D background: what makes its model}, song select's among them;
    make(originals, whether that one was made) gives {container: bytes}."""
    originals = own_containers(megamix, {*CONTAINERS, *models, *numbers})
    parts = [part for p in map(Path, (*scripts, __file__, N.__file__, sirius_club.__file__, *files)) for part in (p.name.encode(), p.read_bytes())]
    stamp = hashlib.sha256(b''.join([*parts, *originals.values(), more])).hexdigest()
    out = Path(megamix) / folder
    known = (out / 'source.txt').read_text().split() if (out / 'source.txt').is_file() else []
    if known[:1] == [stamp] and all((out / name).is_file() for name in known[1:]):
        progress('%s menus: unchanged' % label)
        return
    try:
        made, note = {}, ''
        for number, model in models.items():
            try:
                made[number] = sirius_club.container(originals[number], model())
            except FAILURES as e:
                note += ', without the 3D background %d (%s)' % (number, str(e) or type(e).__name__)
        made.update(make(originals, sirius_club.CONTAINER in made))
    except FAILURES as e:
        progress('%s menus: skipped (%s)' % (label, str(e) or type(e).__name__))
        return
    out.mkdir(parents=True, exist_ok=True)
    for old in [out / 'source.txt', *out.glob('*.if'), *out.glob('*.snd'), *out.glob('*.ico'), *out.glob('*.bin'), *out.glob('*.spr')]:
        old.unlink(missing_ok=True)
    names = [n if isinstance(n, str) else '%d.if' % n for n in made]
    for name, data in zip(names, made.values()):
        (out / name).write_bytes(data)
    (out / 'source.txt').write_text(' '.join([stamp, *names]))
    progress('%s menus: made%s' % (label, note))


UNLOCKED = 'unlocked.bin'                               # the light in song select's row for songs that were unlocked (offdisc/select_badges.c, won_row)
ROW = 21                                                # container 0's
ROW_LIGHT = 53, 218, 255                                    # the blue of a row's bracket
ROW_REACH, ROW_GLOW = 9, .85                                    # how far in it goes, how strong it is at the edge


def glowing(sprite, colour=ROW_LIGHT):
    """Light from the edges of the grey row inwards, for over it; its black lines stay dark."""
    from PIL import Image
    wide, high, pixels = sprite
    out = Image.new('RGBA', (wide, high))
    for y in range(high):
        row = pixels[y * wide:(y + 1) * wide]
        left = next((x for x, p in enumerate(row) if p[3]), wide)
        for x in range(left, wide):
            edge = max(0, min(y - 1, high - 2 - y, x - left - 1))
            share = ROW_GLOW * max(0, 1 - edge / ROW_REACH) ** 1.6 * min(1, row[x][1] / 70)
            out.putpixel((x, y), (*colour, round(255 * share)))
    return out


ENDING = 'ending'                                       # sys/ending, the Japanese version's
PLAY = 'gameparts'


def credits(originals, arcades, data, globe, progress):
    """{file: bytes}, where the arcade's folder has them."""
    sound = Path(data) / 'sd_data' / 'sys_sd' / 'sys_ending.2dx'
    if not arcades(ENDING, True) or not sound.is_file():
        return {}
    try:
        return {PS2 % sirius_ending.CONTAINER: sirius_ending.container(N.Native(originals[sirius_ending.CONTAINER]), arcades(ENDING), halved, globe),
                '%dps2.snd' % sirius_ending.SOUND: sirius_ending.music(sound)}
    except FAILURES as e:
        progress('sirius menus: EMPRESS\'s credits (%s)' % (str(e) or type(e).__name__))
        return {}


def inside(folder):
    return sorted(folder.iterdir()) if folder.is_dir() else []


def counted(progress, total):
    """Says each part before it is made, as `[n/total] its name`: the Builder's bar follows."""
    numbers = itertools.count(1)
    return lambda name: progress('[%d/%d] %s' % (min(next(numbers), total), total, name))


def build(folder, megamix, progress=print, picture=None, sprites=None, disc=None, gallery=True):
    """Whether the folder is SIRIUS's. gallery: also its pictures; picture: the player's own for the gallery (sirius_gallery.py); sprites: a folder of them for PARTY MODE (sirius_party.py);
    disc: the image of EMPRESS's first disc (sirius_warning.py)."""
    source = sirius_graphics(folder)
    if not source:
        return False
    warning = sirius_warning.page(disc) if disc else None
    party, play = (all((source / name / 'system.idx').is_file() for name in part.FOLDERS) for part in (sirius_party, sirius_party_play))
    at = counted(progress, 2 + len(BUILD) + 1 + len(EVENT_VERSIONS) + 1 + 1 + screens.PARTS + 1 + gallery + (sirius_party.PARTS + len(sirius_party.EVENTS)) * party + sirius_party_play.PARTS * (party and play) + 2 + (source.parent / sirius_rotation.FOLDER).is_dir())

    def make(originals, club):
        def arcades(name):
            arcade = Arcade(source / name)
            arcade.club, arcade.logos = club, logos
            return arcade
        tools, made, arcade = sys.modules[__name__], {}, arcades('mselect')
        for number, change in BUILD.items():
            at(change.__name__.replace('_', ' '))
            container = N.Native(originals[number])
            change(container, arcade)
            made[number] = container.packed()
        at('song select of SIRIUS CS')
        arcade = arcades('mselect')
        container = N.Native(originals[303])
        song_select(container, arcade, True)
        made[PS2 % 303] = container.packed()
        there = lambda name, ask=False: (source / name / 'system.idx').is_file() if ask else arcades(name)
        made.update(event_selects(originals[303], there, at))
        if gems.is_dir():
            at('PARALLEL ROTATION: 3D background')
            try:
                made[sirius_rotation.FILE] = sirius_rotation.container(originals[sirius_club.CONTAINER], gems)
            except FAILURES as e:
                progress('sirius menus: PARALLEL ROTATION without its 3D background (%s)' % (str(e) or type(e).__name__))
        made.update(sirius_names.made(originals, arcades('mselect')))
        if warning:
            made[PS2 % sirius_warning.CONTAINER] = sirius_warning.container(originals[sirius_warning.CONTAINER], arcades, warning)
        at('ending and its music')
        made.update(credits(originals, there, source.parent.parent, sirius_globe.CONTAINER in models, progress))
        made.update(screens.made(originals, arcades, tools, progress, at))
        at('result pictures')
        try:
            results = sirius_pictures.every(source, tools)
            made.update(sirius_pictures.made(originals, results, tools))
            if gallery:
                at('gallery pictures')
                made.update({sirius_pictures.BEHIND_FILE % n: sirius_gallery.pictured(originals[sirius_gallery.MOULD], results[name], N)
                             for n, (_, name) in enumerate(sirius_pictures.BEHIND) if name in results})
            if gallery and all(there(name, True) for name in sirius_gallery.FOLDERS):
                made.update(sirius_gallery.made(made[sirius_gallery.CONTAINER], originals[sirius_gallery.MOULD], arcades, results, tools, picture))
        except FAILURES as e:
            progress('sirius menus: EMPRESS\'s pictures for results or the gallery (%s)' % (str(e) or type(e).__name__))
        if not gallery:
            made.pop(sirius_gallery.CONTAINER, None)
        if party:
            try:
                signs = screens.rest.sirius_signs.corner(N.Native(originals[305]), 305, tools)
                made.update(sirius_party.made(originals[sirius_party.MOULD], arcades, tools, signs, sprites, progress, at))
                made.update(party_selects(originals[303], arcades, at))
                for name, counts in (PARTY_RESULT, True), (ACCURATE_PARTY, False):
                    container = N.Native(originals[2])
                    screens.result(container, arcades, tools, True, counts)
                    made[name] = container.packed()
            except FAILURES as e:
                progress('sirius menus: without PARTY MODE (%s)' % (str(e) or type(e).__name__))
            if play:
                try:
                    made.update(sirius_party_play.made(originals[sirius_party_play.PLACE], arcades, tools, at))
                except FAILURES as e:
                    progress('sirius menus: EMPRESS\'s play screen in PARTY MODE (%s)' % (str(e) or type(e).__name__))
        made.update(evened({name: data for name, data in made.items() if str(name).startswith('303') and name != 303}))
        at('play screen and START page')
        made[UNLOCKED] = style_logos.packed([glowing(T.Container(made[0]).sprite(ROW))])
        made[SAVE_ICON] = sirius_icon.icon(arcade)
        if there(PLAY, True):
            made[sirius_play.CONTAINER] = sirius_play.container(N.Native(originals[sirius_play.CONTAINER]), arcades(PLAY), False)
            for number in sirius_play.NOTES:
                try:
                    made[number] = sirius_play.signs(number, N.Native(originals[number]), arcades(PLAY), tools)
                except FAILURES as e:
                    progress('sirius menus: EMPRESS\'s stage signs (%s)' % (str(e) or type(e).__name__))
        made.update((number, sirius_play.graph(number, N.Native(originals[number]))) for number in sirius_play.GRAPHS)
        made.update((PS2 % number, sirius_play.graph(number, N.Native(originals[number]), True)) for number in sirius_play.NOTCHED)
        if there('title', True):
            made[LAUNCHER] = sirius_launcher.picture(arcades('title'))
        at('sounds')
        try:
            made.update(('%s.snd' % n, data) for n, data in (sounds.made(ssp, megamix) if ssp else {}).items())
        except FAILURES as e:
            progress('sirius menus: EMPRESS\'s sounds (%s)' % (str(e) or type(e).__name__))
        return made
    ssp, signs = sounds.find(source.parent.parent), Path(megamix) / style_logos.FILE
    try:
        logos = style_logos.read(signs.read_bytes())
    except (OSError, ValueError, struct.error):
        logos = {}                                      # without the newest arcade's skins
    files = [f for name in ('mselect', 'boss', ENDING, PLAY, *screens.FOLDERS, *sirius_pictures.FOLDERS, *sirius_gallery.FOLDERS, *sirius_party.FOLDERS, *sirius_party_play.FOLDERS) if (source / name).is_dir()
             for f in sorted((source / name).iterdir()) if f.suffix in ('.gcz', '.idx')] + ([ssp] if ssp else [])
    files += [f for f in [source.parent.parent / 'sd_data' / 'sys_sd' / 'sys_ending.2dx'] if f.is_file()]
    files += [signs] if logos else []
    files += [picture] if picture and Path(picture).is_file() else []
    files += [f for part in sirius_party.own_sprites(sprites)[:2] for _, f in sorted(part.items())]
    club, globe, gems = source.parent / sirius_club.CLUB, source.parent / sirius_globe.FOLDER, source.parent / sirius_rotation.FOLDER

    def model(name, part, there):
        at('3D background: ' + name)
        return part.model(there)
    models = {sirius_club.CONTAINER: lambda: model('song select', sirius_club, club), sirius_globe.CONTAINER: lambda: model('mode select', sirius_globe, globe)}
    converted('sirius', megamix, OUT, [*files, *inside(club), *inside(globe), *inside(gems)],
              (*sorted(HERE.glob('sirius_*.py')), sounds.select_music.__file__, older_frames.__file__, style_logos.__file__), models, make, progress,
              (*screens.NUMBERS, *sirius_pictures.CHARACTERS, *sirius_pictures.CLASS, sirius_ending.CONTAINER, sirius_play.CONTAINER, *sirius_play.NOTES, *sirius_play.GRAPHS, sirius_party_play.PLACE, sirius_warning.CONTAINER), (b'' if gallery else b'no gallery') + (warning.tobytes() if warning else b''))
    return True


EMPRESS = 'skins/menus/empress'


EMPRESS_COLOURS = 48                                    # of a sheet, for the words


def empress(megamix, progress=print):
    """EMPRESS's own look, of her pictures: the boxes at the foot of START's window; the words for LIFT there and in TRAINING, in the free
    room of her sheets."""
    import sirius_boxes
    import sirius_options

    def make(originals, _):
        made = {}
        for number, words in (294, sirius_options.training_lift), (297, sirius_options.window_lift):
            native = N.Native(originals[number])
            pictures = words(native)
            if number == sirius_boxes.CONTAINER:
                sirius_boxes.added(native, N.Native(originals[sirius_boxes.SENTENCES]))
            first = len(native.sprites)
            native.sprites += [Sprite(None, 0, (0, 0), (1, 1)) for _ in pictures]
            native.tuck = dict(enumerate(pictures, first)), EMPRESS_COLOURS
            made[number] = native.packed()
        return made
    try:
        converted('empress', megamix, EMPRESS, (), (sirius_options.__file__, sirius_boxes.__file__), {}, make, progress, (294, sirius_boxes.CONTAINER, sirius_boxes.SENTENCES))
    except FAILURES as e:                               # without them her windows stay as they are
        progress('empress menus: skipped (%s)' % (str(e) or type(e).__name__))


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('arcade', type=Path)
    p.add_argument('megamix', type=Path)
    a = p.parse_args(argv)
    if not build(a.arcade, a.megamix):
        sys.exit('no SIRIUS song select in %s' % a.arcade)


if __name__ == '__main__':
    main()
