"""The pictures of what CUSTOMIZE offers in OMNIMIX beside EMPRESS's own choices (offdisc/choice_list.c), which are more than a
container's 32 sheets can hold: the lane covers, explosions, notes, judgements and keybeams that were imported.

Each is a data1 container in custom/catalog.txt, read while the screen is open:

  8 <ROW * 100 + page + 1>    twenty icons, the sprite is the place on the page; the pages are the screen's, so a place of EMPRESS's own is empty
  8 <LENGTHS>                 each keybeam, EMPRESS's first, at the three lengths, for the lower part of its page
  8 <LOOKS + look>            the rows' own: names, labels, sentences (offdisc/custom_choices.c), in each look's letters
  9 <kind * 100 + number + 1> what the lanes at the side show of a choice: kind 0 notes (white, blue, turntable, the one that plays itself),
                              kind 1 judgements (P-GREAT in three colours and GREAT, then the digits 0 to 9, each in P-GREAT's colours and GREAT's)

Lane covers, explosions and keybeams are shown from their own containers."""
import hashlib
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if not (HERE / 'hold_sprites.py').is_file():          # the repo: tools/holds beside tools/release
    sys.path.append(str(HERE.parent / 'holds'))

import explosion_packs as X
import native_anim as N
import note_choices as C
import sirius_customize

PAGES, VIEWS = 8, 9                                     # custom_art.h CHOICE_PAGE_KIND, CHOICE_VIEW_KIND
CELLS, STEP = 20, 100                                   # custom_art.h
COVER, BURST, NOTES, JUDGE, BEAMS = range(5)            # the rows with pages, and how many of EMPRESS's own come before
OWN = {COVER: 36, BURST: 9, NOTES: 0, JUDGE: 0, BEAMS: 0}
LOOKS, LOOK_FOLDERS = 501, ('', 'sirius', 'resort_anthem', 'lincle')
LENGTHS = 499
MARK = 'choice_'
PARTS = 'white', 'black', 'turn', 'auto'
NOTE_CONTAINER, NOTE_PARTS = 109, (606, 610, 601, 600)  # EMPRESS's
OWN_BEAMS = 0x19, 0x1a, 0x18                            # her keybeams there: turntable, white, blue (choice_list.c)
JUDGE_CONTAINER, WORDS, DIGITS = 183, 4, 40
BEAM_KIND = 4                                           # lane_beams.py
# Keybeams upright: turntable, white and blue key over the judgement line, all lengths at the same scale
BEAM_BOX, BEAM_HIGH, LINE_HIGH, EDGE = (62, 58), 54, 2, (112, 120, 112)
BEAM_PLACES, LINE = ((4, 24), (30, 15), (47, 11)), (230, 40, 40, 255)
SHARES = 1, .8, .33                                     # normal, short, very short: of the normal one where the arcade has no pictures (measured on its own)
SUFFIXES = '', '_short', '_veryshort'


def container(sprites, animations=()):
    """A container of these pictures."""
    import numpy as np
    native = N.Native(X.container([[(X.trimmed([np.full((8, 8, 3), 255, np.uint8)], (4, 4)), (4, 4), 1)]]))     # for its form
    native.sprites = [s if isinstance(s, N.Sprite) else N.Sprite(s) for s in sprites]
    native.animations = [*animations]
    return native.packed()


def fitted_icon(native, image):
    """The whole of a picture in an icon's border, on black."""
    from PIL import Image
    left, top, right, bottom = sirius_customize.INSIDE
    out, room = native.image(sirius_customize.EXPLOSION_ICON).convert('RGBA'), (right - left, bottom - top)
    image = image.crop(image.getbbox())
    zoom = min(1, (room[0] - 2) / image.width, (room[1] - 2) / image.height)
    image = image.resize((max(1, round(image.width * zoom)), max(1, round(image.height * zoom))), Image.LANCZOS)
    inside = Image.new('RGBA', room, (0, 0, 0, 255))
    inside.alpha_composite(image, ((room[0] - image.width) // 2, (room[1] - image.height) // 2))
    out.paste(inside, (left, top))
    return out


def listed(megamix, kind):
    """[(number, path)] of the catalogue, in its order, which is the screen's."""
    path = Path(megamix) / X.CATALOG
    rows = [l.split() for l in path.read_text(encoding='utf-8').splitlines()[1:]] if path.is_file() else []
    return [(int(r[1]), Path(megamix) / r[5]) for r in rows if r and r[0] == str(kind)]


def skins(megamix, kind):
    """The folders of skins/<kind>/list.txt, as the launcher reads them."""
    folder = Path(megamix) / 'skins' / kind
    names = (folder / 'list.txt').read_text(encoding='utf-8').split('\n') if (folder / 'list.txt').is_file() else []
    return [folder / n.strip() for n in names if n.strip() and (folder / n.strip() / 'skin.txt').is_file()]


def note_pictures(folder):
    from hold_sprites import decode
    return [decode((folder / ('narrow_%s.spr' % part)).read_bytes()) for part in PARTS]


def judge_numbers():
    """Of the 47 sprites of a judgement (holds/judge_skins.py) the words and digits that a view shows."""
    return [*range(WORDS), *range(7, 7 + DIGITS)]


def judge_pictures(folder):
    from hold_sprites import decode
    return [decode((folder / ('%02d.spr' % n)).read_bytes()) for n in judge_numbers()]


def cover_icon(native, path):
    return sirius_customize.cover_icon(native, N.Native(path.read_bytes()).image(0).convert('RGB'))


def burst_icon(native, path):
    """The explosion at its brightest, its middle in the icon's."""
    from PIL import Image
    pack = N.Native(path.read_bytes())
    animation = pack.animations[0]
    r = max(animation.records, key=lambda r: sum(pack.image(r.what).convert('L').histogram()[k] * k for k in range(256)))
    image, (x, y) = pack.image(r.what).convert('RGB'), r.pivot
    half = min(40, max(20, x, y, image.width - x, image.height - y))
    tall = half * 25 // 46
    out = Image.new('RGB', (2 * half, 2 * tall))
    out.paste(image, (half - x, tall - y))
    return sirius_customize.framed(native, sirius_customize.EXPLOSION_ICON, out)


def own_pictures(megamix):
    """EMPRESS's CUSTOMIZE, and her notes and judgement."""
    from sirius_menus import own_containers
    data = own_containers(megamix, (NOTE_CONTAINER, JUDGE_CONTAINER, C.SCREEN))
    notes, judge = (N.Native(data[n]) for n in (NOTE_CONTAINER, JUDGE_CONTAINER))
    return N.Native(data[C.SCREEN]), notes, [notes.image(n).convert('RGBA') for n in NOTE_PARTS], [judge.image(n).convert('RGBA') for n in judge_numbers()]


def beam_column(pack, number):
    """The tallest picture of a beam's animation, as light on black, 256 rows over the judgement line."""
    from PIL import Image
    image = pack.image(max((r.what for r in pack.animations[number].records), key=lambda s: pack.image(s).height)).convert('RGBA')
    column = Image.new('RGB', (image.width, 256))
    column.paste(image.convert('RGB'), (0, 256 - image.height), image.getchannel('A'))
    return column


def beam_columns(path):
    """[turntable, white, blue] of an imported one"""
    pack = N.Native(path.read_bytes())
    return [beam_column(pack, n) for n in range(3)]


def arcade_beam(contents, number, suffix):
    """The columns of the newest arcade's own picture at that length, None without it or for an animated one."""
    import lane_beams
    from PIL import Image
    path = Path(contents or '') / 'data/graphic' / ('beam%02d%s.ifs' % (number, suffix))
    images = lane_beams.pictures(path) if contents and path.is_file() else None
    if not images:
        return None
    full = max(i.height for i in images)
    return [Image.composite(i, Image.new('RGB', i.size), i.convert('L').point(lambda v: 255)).crop((0, full - lane_beams.STAGE, i.width, full)).resize((w, round(lane_beams.STAGE * lane_beams.LANE)), Image.LANCZOS).crop((0, 321 - 256, w, 321))
            for i, (_, w, _, _) in zip(images, lane_beams.PARTS)]


def upright(columns, share, box=BEAM_BOX, high=BEAM_HIGH, places=BEAM_PLACES, edge=EDGE):
    """Beams on black over the judgement line; share: squeezed to that much."""
    from PIL import Image, ImageDraw
    out, tall = Image.new('RGB', box), max(1, round(high * share))
    for image, (x, wide) in zip(columns, places):
        out.paste(image.resize((wide, tall), Image.LANCZOS), (x, high - tall))
    out.paste(LINE[:3], (0, high, box[0], high + LINE_HIGH))
    if edge:
        ImageDraw.Draw(out).rectangle((0, 0, box[0] - 1, box[1] - 1), outline=edge)
    return out


def lengths(columns, contents, number):
    """A beam at the three lengths, normal first."""
    out = []
    for share, suffix in zip(SHARES, SUFFIXES):
        arcade = None if number is None else arcade_beam(contents, number, suffix)
        out.append(upright(arcade or columns, 1 if arcade else share).convert('RGBA'))
    return out


def beam_icon(native, columns):
    left, top, right, bottom = sirius_customize.INSIDE
    size = right - left, bottom - top
    return fitted_icon(native, upright(columns, 1, size, size[1] - 2, ((6, 14), (23, 9), (34, 7)), None).convert('RGBA'))


LENGTH_NAMES = 'NORMAL', 'SHORT', 'VERY SHORT'
NAMES = 'NOTES', 'JUDGEMENT', 'KEYBEAMS'                # the rows, in custom_choices.c's order
BEAM_LENGTH = 'BEAM LENGTH'


def row_art(look, options):
    """look, options: the finished containers 453 and 195 of a look."""
    natives, O = {C.SCREEN: look, C.OPTIONS: options}, C.OPTIONS
    judgement = (O, 29, 0, 62, -1),
    keybeams = (O, 14, 170, 200, -1), (O, 24, 0, 29, -1), (O, 42, 0, 16, -1)            # pieces of the game's own sentences, as note_choices.NOTE
    sprites = [*(C.word(look, n, False) for n in NAMES), *(C.word(look, n, True) for n in NAMES), C.word(look, BEAM_LENGTH, False), *(C.word(look, n, True) for n in LENGTH_NAMES)]
    sentences = [C.sentence(natives, (*about, what)) for about in (C.NOTE, judgement, keybeams) for what in (C.CHANGE, C.CHOOSE)]
    model = look.animations[C.HELP]
    sprites = [N.Sprite(image) for image in (*sprites, *sentences)]
    return container(sprites, [N.Animation([N.Record(**{**r.__dict__, 'what': s, 'pivot': (s.image.width // 2, r.pivot[1])}) for r in model.records], model.length, model.middle)
                               for s in sprites[-len(sentences):]])


def made(megamix, contents, progress):
    """(kind, number, label, pictures)"""
    from PIL import Image
    native, play, notes, judge = own_pictures(megamix)
    covers, bursts, packs = listed(megamix, 3), listed(megamix, 1), listed(megamix, BEAM_KIND)
    note_all, judge_all = [None, *skins(megamix, 'notes')], [None, *skins(megamix, 'judge')]
    beams = [(None, [beam_column(play, n) for n in OWN_BEAMS]), *((n - 1, beam_columns(p)) for n, p in packs)]
    rows = {COVER: [lambda p=p: cover_icon(native, p) for _, p in covers], BURST: [lambda p=p: burst_icon(native, p) for _, p in bursts],
            NOTES: [lambda f=f: C.note_icon(native, [i.resize((i.width, 6)) for i in (note_pictures(f) if f else notes)]) for f in note_all],
            JUDGE: [lambda f=f: fitted_icon(native, (judge_pictures(f) if f else judge)[3]) for f in judge_all],
            BEAMS: [lambda b=b: beam_icon(native, b) for _, b in beams]}
    for row, icons in rows.items():
        places = [None] * OWN[row] + icons
        for page in range(OWN[row] // CELLS, -(-len(places) // CELLS) if icons else 0):
            yield PAGES, row * STEP + page + 1, 'PAGE', [make() if make else Image.new('RGBA', (1, 1)) for make in places[page * CELLS:(page + 1) * CELLS]]
        progress('CUSTOMIZE: %d icons' % len(icons))
    yield PAGES, LENGTHS, 'LENGTHS', [image for number, columns in beams for image in lengths(columns, contents, number)]
    for kind, folders, read, own in (0, note_all, note_pictures, notes), (1, judge_all, judge_pictures, judge):
        for k, folder in enumerate(folders):
            yield VIEWS, kind * STEP + k + 1, 'VIEW', read(folder) if folder else own


def finished(megamix, look, number):
    """A look's container, the whole game's version first."""
    folder = Path(megamix) / 'skins/menus' / look
    return next((f.read_bytes() for f in (folder / ('%dps2.if' % number), folder / ('%d.if' % number)) if look and f.is_file()), None)


def catalogued(megamix, containers):
    out, lines, names = Path(megamix) / X.COMPILED, [], set()
    out.mkdir(parents=True, exist_ok=True)
    for kind, number, label, data in containers:
        name = '%s%d_%d-%s.bin' % (MARK, kind, number, hashlib.sha256(data).hexdigest()[:12])
        if not (out / name).is_file():
            (out / name).write_bytes(data)
        names.add(name)
        lines.append('%d %d 1 0 0 %s%s %s' % (kind, number, X.COMPILED, name, label))
    for old in out.glob(MARK + '*.bin'):
        if old.name not in names:
            old.unlink()
    path = Path(megamix) / X.CATALOG
    kept = [l for l in path.read_text(encoding='utf-8').splitlines()[1:] if l.strip() and X.COMPILED + MARK not in l] if path.is_file() else []
    lines = sorted(kept + sorted(lines, key=lambda l: [int(v) for v in l.split()[:2]]), key=lambda l: int(l.split()[0]))
    path.write_text('MMCA1\n' + ''.join(l + '\n' for l in lines), encoding='utf-8', newline='\n')


def build(contents, megamix, progress=print):
    """Made anew when something that it shows, or this, has changed. contents: the newest arcade's folder, None = without its short keybeams"""
    import lane_beams
    from sirius_menus import own_containers
    megamix = Path(megamix)
    looks = [(k, *(finished(megamix, look, n) or own_containers(megamix, (n,))[n] for n in (C.SCREEN, C.OPTIONS))) for k, look in enumerate(LOOK_FOLDERS)
             if not look or finished(megamix, look, C.SCREEN)]
    folders = [*skins(megamix, 'notes'), *skins(megamix, 'judge')]
    seen = hashlib.sha256(b''.join([*(Path(f).read_bytes() for f in (__file__, C.__file__, N.__file__, lane_beams.__file__)), *(d for _, *data in looks for d in data),
                                    *(p.name.encode() for k in (1, 3, BEAM_KIND) for _, p in listed(megamix, k)), *(f.name.encode() + (f / 'skin.txt').read_bytes() for f in folders)])).hexdigest()
    stamp = megamix / X.COMPILED / '.choices.txt'
    if stamp.is_file() and stamp.read_text() == seen and len(listed(megamix, PAGES)) > len(looks):
        progress('CUSTOMIZE\'s pictures: unchanged')
        return
    rows = [(PAGES, LOOKS + k, 'ROWS', row_art(N.Native(screen), N.Native(options))) for k, screen, options in looks]
    catalogued(megamix, [*((kind, number, label, container(pictures)) for kind, number, label, pictures in made(megamix, contents, progress)), *rows])
    stamp.write_text(seen)
    progress('CUSTOMIZE\'s pictures: made')


if __name__ == '__main__':
    build(*sys.argv[1:3])
