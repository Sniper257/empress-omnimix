"""NOTES as a category of CUSTOMIZE in the PS2 game of an arcade, and in Lincle's FULL COMBO as another (offdisc/custom_choices.c): SIRIUS and
Resort Anthem have one kind of notes, the Lincle arcade twelve. Lincle's eleven others are added to copies of the game's finished
containers, so that its own stay as they are and serve where there is no Lincle folder. Lincle's Qpro has a row there, too, which opens
offdisc/qpro_screen.c. In each of the three the length of the keybeams is a row, which needs no Lincle folder:

  skins/menus/<game>/notes/109.if, 146.if     the play screen's, with four pictures for each kind (Lincle's have them already)
                           453.if             CUSTOMIZE, with the categories' names, help and icons
                           numbers.txt        where the added ones begin: sprites in 109 and in 146 (0 without a Lincle folder), sprites and animations in
                                              453, sprites and animations of BEAM LENGTH there"""
import hashlib
from pathlib import Path

import lincle_qpro as Q
import native_anim as N
import resort_play
import resort_screens
import sirius_customize
import sirius_menus as M
from older_frames import Txp2

FOLDER, NUMBERS = 'notes', 'numbers.txt'
PLAY, SCREEN, OPTIONS = (109, 146), 453, 195
PICTURES, KINDS = ('_obj_siro', '_obj_ao', '_obj_turn', '_obj_atur'), 12        # white, blue, turntable and the one that plays itself
FILE = 'notes%02d'
WIDTHS = {109: (17, 13, 30, 30), 146: (26, 22, 49, 49)}
OWN = 606, 610, 601                                     # the game's own in 109
COMBOS, COMBO_CLIP = tuple('fcombo%02d' % n for n in range(10)), '1p_fullcombo'
COMBO_FRAMES = {2: 45, 8: 40, 9: 65}                    # the one that shows best which it is, FRAME for the others
COMBO_FRAME, COMBO_BOX = 25, (25, 195, 169, 275)        # and the part of the screen
QPRO_BOX = 1, 12, 95, 63                                # the part of a figure's box
ICON_ROWS = ((0, 1), 5), ((2,), 15)                     # of a kind's pictures, and how far down in the icon
GAP = 3
# Letters of CUSTOMIZE's own words: (sprite, first column, last), the lit words and the small ones; None = a space
LARGE, SMALL = (6, 0), (2, 1)                           # a space, and what is between two letters
LETTERS = {'A': ((612, 14, 28), (618, 9, 18)), 'N': ((614, 102, 116), (619, 73, 82)), 'O': ((614, 56, 70), (619, 40, 49)), 'T': ((613, 0, 14), (620, 0, 8)), 'E': ((614, 0, 14), (619, 0, 8)),
           'S': ((614, 70, 84), (619, 50, 59)), 'F': ((615, 0, 14), (623, 0, 8)), 'U': ((613, 14, 28), (620, 9, 17)), 'L': ((612, 0, 14), (619, 30, 39)),
           'C': ((612, 62, 76), (618, 41, 49)), 'M': ((615, 42, 56), (623, 29, 39)), 'B': ((613, 90, 104), (620, 56, 64)),
           'P': ((614, 28, 42), (619, 20, 28)), 'R': ((612, 118, 132), (618, 79, 88)), 'G': ((610, 56, 70), None), 'D': (None, (622, 30, 39)),
           'V': ((612, 90, 104), (618, 60, 69)), 'X': ((614, 14, 28), (619, 9, 19)), 'Y': ((610, 98, 112), None)}
TAIL = (7, 7, 9, 9), (10, 9, 12, 12)                    # what makes a large O a Q, white
JOINED = {'H': ('U', 'A', (0, 4, 14, 28)), 'D': ('O', 'B', (0, 0, 3, 28)), 'K': ('X', 'L', (0, 0, 5, 14))}      # large letters that none of the words has: one with a part of another,
JOINED_SMALL = {'H': ('U', 'A', (0, 3, 8, 8)), 'G': ('C', 'O', (6, 4, 9, 8)), 'K': ('X', 'L', (0, 0, 3, 6))}    # and small ones, from their first row on
SMALL_Y = 'FGBCD'                                       # bars of a small Y, as the game's own in CATEGORY, which the looks have drawn anew
TURNED = {'J': 'L'}                                     # one seen in a mirror
STROKE = 619, 60, 62                                    # an I in the small letters, which have no digits: a digit has its strokes, height and colours
DIGIT, TURNS = 6, 3                                     # columns; rows from a digit's bar to the next
BARS = {'0': 'ABCDEF', '1': '', '2': 'ABGED', '3': 'ABGCD', '4': 'FGBC', '5': 'AFGCD', '6': 'AFGECD', '7': 'ABC', '8': 'ABCDEFG', '9': 'ABCDFG'}        # as a clock's: from the top round to the left, G in the middle
# The help: pieces of the game's own sentences, (container, sprite, first column, last, how far it moves down)
NOTE = (OPTIONS, 5, 390, 421, -1),
COMBO = (SCREEN, 135, 1, 14, 0), (SCREEN, 129, 88, 104, -1), (OPTIONS, 9, 58, 86, -1), (OPTIONS, 14, 208, 223, -1)
QPRO = (OPTIONS, 11, 316, 330, -1), (OPTIONS, 12, 167, 182, -1), (OPTIONS, 18, 39, 54, -1)
BEAM = (OPTIONS, 14, 170, 200, -1), (OPTIONS, 24, 0, 29, -1), (OPTIONS, 42, 0, 16, -1)
CHANGE, CHOOSE = (SCREEN, 137, 32, 131, 0), (SCREEN, 136, 32, 151, 0)
HELP = 44                                               # FRAME's, whose times the new ones have


def longer(image, width, end=2):
    """Its ends stay as they are."""
    from PIL import Image
    out, right = image.resize((width, image.height), Image.LANCZOS), image.width - end
    out.paste(image.crop((end, 0, right, image.height)).resize((width - 2 * end, image.height), Image.LANCZOS), (end, 0))
    out.paste(image.crop((0, 0, end, image.height)), (0, 0))
    out.paste(image.crop((right, 0, image.width, image.height)), (width - end, 0))
    return out


def added(native, number, arts):
    """The eleven kinds at the end of a container of the play screen, as wide as the game's own notes there."""
    for kind in range(1, KINDS):
        art = arts(FILE % kind)
        native.sprites += [N.Sprite(longer(art.image(name), width)) for name, width in zip(PICTURES, WIDTHS[number])]


def joined(pieces, between, space=0):
    """Pictures in a row; None = a space."""
    from PIL import Image
    wide = sum(p.width + between if p else space for p in pieces) - between
    out, x = Image.new('RGBA', (wide, max(p.height for p in pieces if p))), 0
    for p in pieces:
        if p:
            out.alpha_composite(p, (x, 0))
        x += p.width + between if p else space
    return out


def word(native, text, small):
    space, between = SMALL if small else LARGE
    cut = lambda n, left, right: native.image(n).convert('RGBA').crop((left, 0, right, native.sprites[n].size[1]))
    lent = JOINED_SMALL if small else JOINED

    def letter(c):
        if c in BARS:
            return digit(cut(*STROKE), BARS[c])
        if c == 'Y' and small:
            return digit(cut(*STROKE), SMALL_Y)
        if c == 'Q':
            return tailed(cut(*LETTERS['O'][small]))
        if c in TURNED:
            from PIL import ImageOps
            return ImageOps.mirror(letter(TURNED[c]))
        if c not in lent:
            return cut(*LETTERS[c][small])
        one, other = (cut(*LETTERS[k][small]) for k in lent[c][:2])
        top = one.getbbox()[1] if small else 0
        left, first, right, last = lent[c][2]
        if right > one.width:
            one = one.crop((0, 0, right, one.height))
        return patched(one, other, (left, first + top, right, last + top))
    return joined([None if c == ' ' else letter(c) for c in text], between, space)


def patched(letter, other, box):
    letter.paste(other.crop(box), box)
    return letter


def tailed(letter):
    from PIL import ImageDraw
    for box in TAIL:
        ImageDraw.Draw(letter).rectangle(box, (255, 255, 255, 255))
    return letter


def digit(stroke, bars):
    """One in the manner of the small letters: two pixels thick, its outer corners cut."""
    from PIL import Image
    if not bars:
        return stroke
    wide, top, low = stroke.width, *stroke.getbbox()[1::2]
    out, right, middle = Image.new('RGBA', (DIGIT, stroke.height)), DIGIT - stroke.width, top + TURNS
    for bar, y in ('A', top), ('G', middle), ('D', low - wide):
        if bar in bars:
            out.paste(stroke.crop((0, y, 1, y + wide)).resize((DIGIT, wide)), (0, y))
    for bar, x, y, end in ('F', 0, top, middle + wide), ('E', 0, middle, low), ('B', right, top, middle + wide), ('C', right, middle, low):
        if bar in bars:
            out.paste(stroke.crop((0, y, wide, end)), (x, y))
    for corner, at in ('AF', (0, top)), ('AB', (DIGIT - 1, top)), ('ED', (0, low - 1)), ('CD', (DIGIT - 1, low - 1)):
        if set(corner) <= set(bars):
            out.putpixel(at, (0, 0, 0, 0))
    return out


def sentence(natives, pieces):
    height = natives[SCREEN].sprites[CHANGE[1]].size[1]
    cut = [natives[c].image(n).convert('RGBA').crop((left, -down, right, height - down)) for c, n, left, right, down in pieces]
    return joined(cut, 0)


def help_text(native, image):
    """As FRAME's comes, glows and goes."""
    model, sprite = native.animations[HELP], N.Sprite(image)
    native.sprites.append(sprite)
    middle = image.width // 2
    native.animations.append(N.Animation([N.Record(**{**r.__dict__, 'what': sprite, 'pivot': (middle, r.pivot[1])}) for r in model.records], model.length, model.middle))


def note_icon(native, notes):
    from PIL import Image
    left, top, right, bottom = sirius_customize.INSIDE
    out, inside = native.image(sirius_customize.EXPLOSION_ICON).convert('RGBA'), Image.new('RGBA', (right - left, bottom - top), (0, 0, 0, 255))
    for row, y in ICON_ROWS:
        shown = joined([notes[k] for k in row], GAP)
        inside.alpha_composite(shown, ((inside.width - shown.width) // 2, y))
    out.paste(inside, (left, top))
    return out


def combo_picture(arts, kind, box):
    from bemani.format.afp.types import Color
    frames = arts(COMBOS[kind]).file.r.render_path(COMBO_CLIP, background_color=Color(0., 0., 0., 1.), only_frames=[COMBO_FRAMES.get(kind, COMBO_FRAME)])
    return next(iter(frames)).convert('RGB').crop(box)


def combo_icon(native, arts, kind):
    return sirius_customize.framed(native, sirius_customize.EXPLOSION_ICON, combo_picture(arts, kind, COMBO_BOX))


def qpro_icon(native, arts):
    """The face of the arcade's first figure, on black."""
    from PIL import Image
    pictures = {name: image for kind in Q.KINDS for name, image in Q.there(kind, Q.PARTS[kind][0], arts.read).items()}
    figure = Q.drawn(pictures, Q.corners(Txp2(arts.read('qp_main')))[0])
    return sirius_customize.framed(native, sirius_customize.EXPLOSION_ICON, Image.alpha_composite(Image.new('RGBA', figure.size, (0, 0, 0, 255)), figure).crop(QPRO_BOX))


def icons(native, arts, combos=True, own=None):
    """Of the kinds of notes, and of Lincle's FULL COMBOs; own: the pictures of the first kind, where they are not the arcade's."""
    kinds = [own or [arts(FILE % 0).image(name) for name in PICTURES]] + [[arts(FILE % k).image(name) for name in PICTURES] for k in range(1, KINDS)]
    return [note_icon(native, notes) for notes in kinds], [combo_icon(native, arts, k) for k in range(len(COMBOS) if combos else 0)]


def length_row(natives, native):
    """BEAM LENGTH: an icon, its name, the game's own keybeams at each length and their names; the two sentences."""
    import beam_pictures as B
    columns = [B.beam_column(natives[PLAY[0]], n) for n in B.OWN]
    native.sprites += [N.Sprite(image) for image in (B.beam_icon(native, columns), word(native, 'BEAM LENGTH', False), *B.lengths([columns, None, None]), *(word(native, n, True) for n in B.LENGTH_NAMES))]
    for what in CHANGE, CHOOSE:
        help_text(native, sentence(natives, (*BEAM, what)))


def screen(natives, arts, combos):
    """CUSTOMIZE: for each category its icons, its name, the same small with each icon's number, two sentences; then for its animations the
    two again. The Qpro, one icon, is no choice."""
    native = natives[SCREEN]
    own = [natives[PLAY[0]].image(n).convert('RGBA') for n in OWN]
    notes, full = icons(native, arts, combos, own)
    categories = [('NOTES', NOTE, notes)]
    if combos:
        categories.append(('FULL COMBO', COMBO, full))
        categories.append(('DELLAR SHOP', QPRO, [qpro_icon(native, arts)]))
    for name, about, shown in categories:
        native.sprites += [N.Sprite(image) for image in (*shown, word(native, name, False), *(word(native, '%s %d' % (name, n + 1), True) for n in range(len(shown)) if len(shown) > 1))]
        for what in CHANGE, CHOOSE:
            help_text(native, sentence(natives, (*about, what)))


def file_of(folder, number):
    """A home game's container: its version for that beside song select's, or the only one."""
    return next((f for f in (folder / (M.PS2 % number), folder / ('%d.if' % number)) if f.is_file()), None)


def build(source, megamix, look, label, progress=print):
    """source: the Lincle arcade's data/graphic, or None: no notes to choose; look: the game's folder in skins/menus, whose containers are finished."""
    import beam_pictures
    folder = Path(megamix) / 'skins/menus' / look
    out, lincle = folder / FOLDER, look == 'lincle'
    files = [source / (name + '.bin') for name in (*(FILE % k for k in range(1, KINDS)), *((*COMBOS, 'qp_main', *('qp_%s_%s' % (Q.PARTS[kind][0], kind) for kind in Q.KINDS)) if lincle else ()))] if source else []
    files = files if all(f.is_file() for f in files) else []
    if not file_of(folder, SCREEN):
        for old in out.glob('*') if out.is_dir() else ():
            old.unlink()
        return False
    empress = M.own_containers(megamix, (*PLAY, SCREEN, OPTIONS))
    data = {n: (f.read_bytes() if (f := file_of(folder, n)) else empress[n]) for n in empress}
    stamp = hashlib.sha256(b''.join([*(Path(f).read_bytes() for f in (__file__, beam_pictures.__file__, N.__file__, Q.__file__, *files)), *data.values()])).hexdigest()
    done = out / NUMBERS
    if done.is_file() and done.read_text().split()[-1:] == [stamp]:
        progress('%s: rows of CUSTOMIZE: unchanged' % label)
        return True
    natives = {n: N.Native(d) for n, d in data.items()}
    native = natives[SCREEN]
    end = lambda: [len(native.sprites), len(native.animations)]
    first = [resort_play.NOTES[n][0] if lincle else len(natives[n].sprites) for n in PLAY] if files else [0, 0]
    first += end()
    if files:
        arts = resort_screens.Arts.of(source)
        screen(natives, arts, lincle)
        if not lincle:
            for n in PLAY:
                added(natives[n], n, arts)
    first += end()
    length_row(natives, native)
    made = {n: natives[n].packed() for n in (*(PLAY if files and not lincle else ()), SCREEN)}
    out.mkdir(exist_ok=True)
    for old in out.glob('*'):
        old.unlink()
    for n, d in made.items():
        (out / ('%d.if' % n)).write_bytes(d)
    done.write_text(' '.join(map(str, [*first, stamp])))
    progress('%s: rows of CUSTOMIZE: made%s' % (label, '' if files else ', without kinds of notes: they need the Lincle arcade\'s folder'))
    return True
