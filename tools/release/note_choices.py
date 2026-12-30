"""NOTES as a category of CUSTOMIZE in the PS2 game of an arcade, and in Lincle's FULL COMBO as another (offdisc/custom_choices.c): SIRIUS and
Resort Anthem have one kind of notes, the Lincle arcade twelve. Lincle's eleven others are added to copies of the game's finished
containers, so that its own stay as they are and serve where there is no Lincle folder:

  skins/menus/<game>/notes/109.if, 146.if     the play screen's, with four pictures for each kind (Lincle's have them already)
                           453.if             CUSTOMIZE, with the categories' names, help and icons
                           numbers.txt        where the added ones begin: sprites in 109 and in 146, sprites and animations in 453"""
import hashlib
from pathlib import Path

import native_anim as N
import resort_play
import resort_screens
import sirius_customize
import sirius_menus as M

FOLDER, NUMBERS = 'notes', 'numbers.txt'
PLAY, SCREEN, OPTIONS = (109, 146), 453, 195
PICTURES, KINDS = ('_obj_siro', '_obj_ao', '_obj_turn', '_obj_atur'), 12        # white, blue, turntable and the one that plays itself
FILE = 'notes%02d'
WIDTHS = {109: (17, 13, 30, 30), 146: (26, 22, 49, 49)}
OWN = 606, 610, 601                                     # the game's own in 109
COMBOS, COMBO_CLIP = tuple('fcombo%02d' % n for n in range(10)), '1p_fullcombo'
COMBO_FRAMES = {2: 45, 8: 40, 9: 50}                    # the one that shows best which it is, FRAME for the others
COMBO_FRAME, COMBO_BOX = 25, (25, 195, 169, 275)        # and the part of the screen
ICON_ROWS = ((0, 1), 5), ((2,), 15)                     # of a kind's pictures, and how far down in the icon
GAP = 3
# Letters of CUSTOMIZE's own words: (sprite, first column, last), the lit words and the small ones; None = a space
LARGE, SMALL = (6, 0), (2, 1)                           # a space, and what is between two letters
LETTERS = {'N': ((614, 102, 116), (619, 73, 82)), 'O': ((614, 56, 70), (619, 40, 49)), 'T': ((613, 0, 14), (620, 0, 8)), 'E': ((614, 0, 14), (619, 0, 8)),
           'S': ((614, 70, 84), (619, 50, 59)), 'F': ((615, 0, 14), (623, 0, 8)), 'U': ((613, 14, 28), (620, 9, 17)), 'L': ((612, 0, 14), (619, 30, 39)),
           'C': ((612, 62, 76), (618, 41, 49)), 'M': ((615, 42, 56), (623, 29, 39)), 'B': ((613, 90, 104), (620, 56, 64))}
# The help: pieces of the game's own sentences, (container, sprite, first column, last, how far it moves down)
NOTE = (OPTIONS, 5, 390, 421, -1),
COMBO = (SCREEN, 135, 1, 14, 0), (SCREEN, 129, 88, 104, -1), (OPTIONS, 9, 58, 86, -1), (OPTIONS, 14, 208, 223, -1)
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
    return joined([cut(*LETTERS[c][small]) if c != ' ' else None for c in text], between, space)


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


def combo_icon(native, arts, kind):
    from bemani.format.afp.types import Color
    frames = arts(COMBOS[kind]).file.r.render_path(COMBO_CLIP, background_color=Color(0., 0., 0., 1.), only_frames=[COMBO_FRAMES.get(kind, COMBO_FRAME)])
    return sirius_customize.framed(native, sirius_customize.EXPLOSION_ICON, next(iter(frames)).convert('RGB').crop(COMBO_BOX))


def screen(natives, arts, combos):
    """CUSTOMIZE: for each category its icons, its name lit and small, two sentences; then for its animations the two again."""
    native = natives[SCREEN]
    own = [natives[PLAY[0]].image(n).convert('RGBA') for n in OWN]
    kinds = [own] + [[arts(FILE % k).image(name) for name in PICTURES] for k in range(1, KINDS)]
    categories = [('NOTES', NOTE, [note_icon(native, notes) for notes in kinds])]
    if combos:
        categories.append(('FULL COMBO', COMBO, [combo_icon(native, arts, k) for k in range(len(COMBOS))]))
    for name, about, icons in categories:
        native.sprites += [N.Sprite(image) for image in (*icons, word(native, name, False), word(native, name, True))]
        for what in CHANGE, CHOOSE:
            help_text(native, sentence(natives, (*about, what)))


def file_of(folder, number):
    """A home game's container: its version for that beside song select's, or the only one."""
    return next((f for f in (folder / (M.PS2 % number), folder / ('%d.if' % number)) if f.is_file()), None)


def build(source, megamix, look, label, progress=print):
    """source: the Lincle arcade's data/graphic, or None; look: the game's folder in skins/menus, whose containers are finished."""
    folder = Path(megamix) / 'skins/menus' / look
    out, lincle = folder / FOLDER, look == 'lincle'
    files = [source / (name + '.bin') for name in (*(FILE % k for k in range(1, KINDS)), *(COMBOS if lincle else ()))] if source else []
    if not files or not all(f.is_file() for f in files) or not file_of(folder, SCREEN):
        for old in out.glob('*') if out.is_dir() else ():
            old.unlink()
        return False
    empress = M.own_containers(megamix, (*PLAY, SCREEN, OPTIONS))
    data = {n: (f.read_bytes() if (f := file_of(folder, n)) else empress[n]) for n in empress}
    stamp = hashlib.sha256(b''.join([*(Path(f).read_bytes() for f in (__file__, N.__file__, *files)), *data.values()])).hexdigest()
    done = out / NUMBERS
    if done.is_file() and done.read_text().split()[-1:] == [stamp]:
        progress('%s: notes to choose from: unchanged' % label)
        return True
    arts, natives = resort_screens.Arts.of(source), {n: N.Native(d) for n, d in data.items()}
    first = [resort_play.NOTES[n][0] if lincle else len(natives[n].sprites) for n in PLAY] + [len(natives[SCREEN].sprites), len(natives[SCREEN].animations)]
    screen(natives, arts, lincle)
    if not lincle:
        for n in PLAY:
            added(natives[n], n, arts)
    made = {n: natives[n].packed() for n in ((SCREEN,) if lincle else (*PLAY, SCREEN))}
    out.mkdir(exist_ok=True)
    done.unlink(missing_ok=True)
    for n, d in made.items():
        (out / ('%d.if' % n)).write_bytes(d)
    done.write_text(' '.join(map(str, [*first, stamp])))
    progress('%s: notes to choose from: made' % label)
    return True
