"""SIRIUS PS2's gallery (offdisc/gallery.c): 50 of the arcade's pictures for EMPRESS's 40, in its order there.

The three of good results, the title, the staff's wolf, the backgrounds of PARALLEL ROTATION's five styles and of the EXTRA
STAGE, those of SP's ranks and of DP's dans, and ten scenes of PARTY MODE. Its events (sys/life_end_ev1 .. 6) hold each step
of the story as an animation, TEXT_001 and on: the background, who stands where with which face, and the text. The pictures
are those without the text; one is of event 4's people together, or one of the player's own. PARTY MODE is to unlock each
with the event that it is from (SCENES).
"""
import sirius_pictures
from native_anim import CALLBACK
from sirius_moment import moment

FOLDER = 'life_end_ev%d'
SCENES = (1, 7), (2, 6), (3, 7), (3, 10), (3, 15), (4, 3), (4, 15), (4, None), (5, 22), (6, 27)
FOLDERS = 'title', 'howto', 'boss', *dict.fromkeys(FOLDER % event for event, _ in SCENES)
OWN = SCENES.index((4, None))                           # the place that the player can give a picture for
FILE = 'gallery%d.if'
CONTAINER, MOULD = 199, 31                              # the gallery's; one that is only a picture of the whole screen
SHEET, THUMB, ROW = 3, (58, 45), 274                    # of its small pictures, and where they leave a row free
EMPRESS = range(40)                                     # her places
LAST, MORE = 105, 10                                     # the ten small ones in that row (launcher/main.c, gallery_places)
SMALL, UNUSED = 13, range(55, 69)                       # its first small one; those that are second versions in EMPRESS's
FURTHER, MARK = 80, 6                                   # the new places' callbacks (offdisc/gallery.c); what shines as a cell comes
COMING, STANDING, LISTS, COUNT, SWEEP = 0, 1, (9, 12), 15, 16   # animations: the screen, the list in both, the number below, the light over it
COLUMN, LATER = 60, 4                                   # to the next column, and how much later its cells come
CELLS = 53, 54                                          # what the screen itself has on that sheet: the edges of a cell
VERSIONS = range(11, 16)
RANKS = *range(31, 49), *range(55, 66)                  # the containers of SP's ranks and DP's dans
BACKGROUND = 'LIFE_DECIDE_BG'
TITLE = 'TITLE_TAIKI', 165, ('CREDIT', 'X_COIN_BRINK')      # while it waits: the star map over the darkness, a streak behind the logo (user's pick)
TOGETHER = (                                            # from the back; the last number: how much of it is drawn, from its top
    (BACKGROUND + '2', 0, 0, 480), ('CHARA_IROHA_KIHON', 152, 86, 150), ('CHARA_LILINA_KIHON', 326, 96, 140), ('CHARA_CELICA_WARAI', -2, 112, 480),
    ('CHARA_ERIKA_WARAI_RYOME', 322, 150, 480), ('CHARA_SHILOW_NIKKA', 256, 92, 480), ('CHARA_QJACK_KIHON', 138, 95, 480))


def drawn(pictures):
    """The screen with these (image, x, y) on it, from the back."""
    from PIL import Image
    out = Image.new('RGBA', sirius_pictures.SIZE, (0, 0, 0, 255))
    for image, x, y in pictures:
        layer = Image.new('RGBA', out.size)
        layer.paste(image, (x, y))
        out.alpha_composite(layer)
    return out


def scene(arcade, step):
    """What a step of the story shows at its end, without its text and signs."""
    from PIL import Image
    shown, animation = [], arcade.animations['TEXT_%03d' % step]
    for r in reversed(animation.records):
        name = arcade.named(r) if r.end >= animation.length else None
        if not name or not name.startswith((BACKGROUND, 'CHARA_')) or name.startswith(('CHARA_NAME', 'CHARA_00')):
            continue
        image, (_, x, y, _), left = arcade.image(name), r.keys[0][-1], r.pivot[0]
        if r.keys[1][-1][1] < 0:
            image, left = image.transpose(Image.Transpose.FLIP_LEFT_RIGHT), image.width - left
        shown.append((image, x - left, y - r.pivot[1]))
    return drawn(shown)


def staff(image):
    """The wolf of HOW TO PLAY, as wide as the screen."""
    from PIL import Image
    width, height = sirius_pictures.SIZE
    return drawn([(image.resize((width, round(image.height * width / image.width)), Image.Resampling.LANCZOS), 0, -60)])


def together(arcade):
    image = arcade.image
    return drawn([(image(name).crop((0, 0, image(name).width, min(rows, image(name).height))), x, y) for name, x, y, rows in TOGETHER])


def own(path):
    """The player's picture, whole in the middle of the screen."""
    from PIL import Image, ImageOps
    with Image.open(path) as image:
        size = sirius_pictures.SIZE
        return Image.alpha_composite(Image.new('RGBA', size, (0, 0, 0, 255)), ImageOps.pad(ImageOps.exif_transpose(image).convert('RGBA'), size, Image.Resampling.LANCZOS))


def pictures(arcades, results, picture=None):
    """(those that no result has, all by their places); results: {name: image} of sirius_pictures.py's folders."""
    title, boss = arcades('title'), arcades('boss')
    events = {event: arcades(FOLDER % event) for event in dict.fromkeys(event for event, _ in SCENES)}
    whole = lambda image: drawn([(image, (sirius_pictures.SIZE[0] - image.width) // 2, (sirius_pictures.SIZE[1] - image.height) // 2)])
    first = [moment(title, *TITLE), staff(arcades('howto').image('GOLI_CHARA'))]
    first += [whole(boss.image('BG_VER%d' % n)) for n in VERSIONS] + [whole(arcades('mselect').image('EXTRA_BG'))]
    scenes = [scene(events[event], step) if step else together(events[event]) for event, step in SCENES]
    if picture:
        scenes[OWN] = own(picture)
    return first + scenes, [results[name] for name in ('RE_00', 'RE_10', 'RE_06')] + first + [results[sirius_pictures.CLASS[n]] for n in RANKS] + scenes


def with_row(gallery, N):
    """Container 199 with empty places for the small pictures of the last row, before anything else is added to it, and a list of ten columns."""
    from PIL import Image
    return N.reanimated(N.extended(gallery, SHEET, {}, [((THUMB[0] * n, ROW), Image.new('RGBA', THUMB)) for n in range(MORE)], LAST), wider)


def wider(sprites, animations):
    """Two more columns: cells, places and what shines as they come. The list begins a column further left."""
    first = len(EMPRESS) - MORE
    for list_ in map(animations.__getitem__, LISTS):
        cells, places = ([r for r in list_.records if test(r)][first:] for test in (lambda r: r.what is sprites[CELLS[0]], lambda r: r.kind == CALLBACK))
        if len(cells) != MORE or [r.what for r in places] != [*EMPRESS][first:]:
            raise ValueError('unknown container %d' % CONTAINER)
        new = [r.moved(2 * COLUMN, 0) for r in cells] + [r.moved(2 * COLUMN, 0, what=FURTHER + n) for n, r in enumerate(places)]
        for r in new:
            r.keys[2] = [(t + 2 * LATER, *rest) for t, *rest in r.keys[2]]
        list_.records += new
    coming = animations[COMING].records
    last = [r for r in coming if r.what is sprites[MARK]][-MORE:]
    x = max(r.keys[0][0][1] for r in last)
    coming += [r.moved(n * COLUMN, 0).later(n * LATER) for n in (1, 2) for r in last if r.keys[0][0][1] == x]
    moves = {id(animations[n]): -COLUMN for n in (*LISTS, SWEEP)} | {id(sprites[MARK]): -COLUMN, id(animations[COUNT]): COLUMN}
    for screen in (animations[COMING], animations[STANDING]):
        screen.records = [r.moved(moves[id(r.what)], 0) if id(r.what) in moves else r for r in screen.records]
    for r in animations[STANDING].records:
        if r.what is animations[SWEEP]:
            r.keys[1] = [(t, wide * 5 // 4, *rest) for t, wide, *rest in r.keys[1]]


def made(gallery, mould, arcades, results, tools, picture=None):
    """{file or container: bytes}; gallery: container 199 as the look has it."""
    return filled(gallery, mould, *pictures(arcades, results, picture), tools.N, tools.bluer)


def pictured(mould, image, N):
    """A container that is this picture of the whole screen."""
    native = N.Native(mould)
    for sprite in native.sprites:
        if sprite.size != sirius_pictures.SIZE:
            raise ValueError('unknown picture %d' % MOULD)
        sprite.image = image
    return native.packed()


def filled(gallery, mould, files, places, N, edge):
    """The same of (those that no result has, all by their places); edge: what changes the colours of a cell's."""
    from PIL import Image
    out = {FILE % n: pictured(mould, image, N) for n, image in enumerate(files)}
    small = [image.convert('RGB').resize(THUMB, Image.Resampling.LANCZOS).convert('RGBA') for image in places]
    room = UNUSED.start - len(CELLS) - SMALL
    drawn_there = {**{SMALL + n: image for n, image in enumerate(small[:room])}, **{LAST + n: image for n, image in enumerate(small[room:])}, **dict.fromkeys(CELLS, edge), **dict.fromkeys(UNUSED)}
    return {CONTAINER: N.extended(gallery, SHEET, drawn_there, []), **out}
