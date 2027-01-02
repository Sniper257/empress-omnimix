#!/usr/bin/env python3
"""EMPRESS's menus with the pictures, animations and sounds of the Lincle arcade -> MEGAMIX/skins/menus/lincle.

  py lincle_menus.py LINCLE_FOLDER MEGAMIX

As resort_menus.py. OMNIMIX's four difficulties stand on slanted ribbons, so the runtime has other places for them (LOOK_BOX in
select_badges.c). The arcade's 3D rings are not among its files: two linked rings of our own turn there. Nothing of
either game ships.
"""
import argparse
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import resort_menus as R  # noqa: E402
import sirius_club as C  # noqa: E402
import sirius_menus as M  # noqa: E402
import sirius_warning  # noqa: E402
from arcade_import import older_graphics  # noqa: E402
from resort_menus import FILES  # noqa: E402

OUT = 'skins/menus/lincle'
MODE_RINGS = 460                                        # the 3D background of mode select, as C.CONTAINER is song select's


# The rings, as the arcade's film of them has them: of bright glass with white edges, before a ground that darkens downwards
RING, WIDTH, THICK = 1., .27, .03                       # outer radius, width of the band, half its height
SIDES, LOOP = 72, 1800                                  # pieces of a ring; frames until all is as at the start
TURNS = 3, 2                                            # in a loop: over, and round
GLASS, SHEEN = (166, 206, 216), 56
LIGHT = 36, 88, 0, 88, 24, 88, -24, 88                  # of the strips across a ring, from its outer edge over the top and back underneath
LEANING = 40, 25                                        # degrees that they lean, so that none lies level
PLACE, NEAR, GROUND, BANDS, FAR = (.35, .05, -1.72), .12, ((130, 149, 153), (70, 85, 92)), 32, 5.


def ring():
    """(corners, colours) of a flat ring round the y axis, with a sheen that runs round it."""
    import numpy as np
    inner = RING - WIDTH
    outline = [(RING, -THICK), (RING, THICK), (RING - .035, THICK + .012), (inner + .035, THICK + .012), (inner, THICK), (inner, -THICK),
               (inner + .035, -THICK - .012), (RING - .035, -THICK - .012)]
    corners, colours = [], []
    turn = lambda r, y, k: (r * np.cos(2 * np.pi * k / SIDES), y, r * np.sin(2 * np.pi * k / SIDES))
    for n, more in enumerate(LIGHT):
        a, b = outline[n], outline[(n + 1) % len(outline)]
        for k in range(SIDES):
            p, q, r, s = turn(*a, k), turn(*b, k), turn(*b, k + 1), turn(*a, k + 1)
            shine = SHEEN / 2 * (np.sin(4 * np.pi * (k + .5) / SIDES + n) + np.sin(6 * np.pi * (k + .5) / SIDES)) / 2
            corners += [(p, q, r), (p, r, s)]
            colours += [[c + more + shine for c in GLASS]] * 2
    return np.array(corners), np.array(colours)


def ground():
    """Bands across the view, each of one colour."""
    import numpy as np
    high = FAR * np.tan(np.radians(C.VIEW / 2)) * 1.05
    wide, edges, (top, foot) = high * C.WIDTH / C.HEIGHT, np.linspace(high, -high, BANDS + 1), np.array(GROUND, float)
    eye, out = np.array(PLACE), []
    for a, b in zip(edges, edges[1:]):
        p, q, r, s = (eye + (x, y, FAR) for x, y in ((-wide, a), (wide, a), (wide, b), (-wide, b)))
        out += [(p, q, r), (p, r, s)]
    share = np.repeat((np.arange(BANDS) + .5) / BANDS, 2)[:, None]
    return np.array(out), top + (foot - top) * share


def rings():
    """The model of two linked rings for club.c."""
    import numpy as np
    corners, colours = ring()
    other = corners[:, :, [0, 2, 1]] * (1, 1, -1)           # upright
    far = (RING - WIDTH / 2) / 2
    behind, plain = ground()
    (a, b), (c, d) = ((np.cos(v), np.sin(v)) for v in np.radians(LEANING))
    linked = np.concatenate([corners - (far, 0, 0), other + (far, 0, 0)]) @ np.array(((a, b, 0), (-b, a, 0), (0, 0, 1))) @ np.array(((1, 0, 0), (0, c, d), (0, -d, c)))
    corners = np.concatenate([linked, behind]).astype(float)
    colours = np.concatenate([(np.rint(np.concatenate([colours, colours]) / 4) * 4), plain]).clip(0, 255).astype(np.uint8)
    angle = np.pi * np.arange(LOOP + 1) / LOOP              # half of it, for a quaternion
    (over, side), (up, round_) = ((np.cos(n * angle), np.sin(n * angle)) for n in TURNS)
    turned = np.column_stack([over * up, side * up, over * round_, side * round_])
    still = np.tile((1., 0, 0, 0), (LOOP + 1, 1))
    place = np.tile(np.array(PLACE, float), (LOOP + 1, 1))
    return C.packed(corners, colours, np.zeros(len(corners), bool), (C.views(still, place, still), [turned, still]), 20, NEAR,
                    (np.arange(len(corners)) >= len(corners) - len(behind)).astype(int))      # the ground stands still


# The difficulties: the arcade's ribbons, from where its first one starts, smaller
SCALE, RIBBON = .775, (41, 271, 171, 351)
NUMBER = 155, 328                                       # there: the middle of the first level
AT = M.FIRST + M.BOX // 2 + 10, M.PANEL[1] + 45         # here
PIECES = ('waku02', 89, 271), ('waku01', 41, 285)
LABEL = 84, 275
BEGINS = 'easy', 'plain', 'hard'                        # BEGINNER's three
PLATES = {56: 'normal', 55: 'hyper', 53: 'another', **dict(zip((52, 57, 58), BEGINS))}
KANJI = {'easy': 1, 'plain': 2, 'hard': 3}              # BEGINNER's instead of a level
LIT, LIT_AT = (80, 74), (55, 41)                        # a lit plate; the level's middle in it


def label(arcade, name, on):
    """A difficulty's name along its ribbon."""
    from PIL import Image
    if name in KANJI:
        return Image.new('RGBA', (1, 1))
    if name != 'leggendaria':
        return arcade.image('%s_%s' % (name, 'on' if on else 'of'))
    word = M.lettering('LEGGENDARIA', (236, 160, 255) if on else (255,) * 3, (48, 0, 64) if on else (24, 60, 60), 1.)
    word = word.resize((word.width * 4 * 5 // 4, word.height * 5), Image.BICUBIC).rotate(-53, Image.BICUBIC, expand=True)
    word = word.crop(word.getbbox())
    word = word.resize((word.width // 4, word.height // 4), Image.LANCZOS)
    size = arcade.image('another_on').size
    return M.centred(word, (max(size[0], word.width), max(size[1], word.height)))


def kanji(arcade, name):
    from PIL import Image, ImageChops
    image = arcade.image('list_beg%d' % KANJI[name])
    letter = ImageChops.multiply(image.getchannel('G'), image.getchannel('A'))      # green on black
    dark = Image.new('RGBA', letter.size, (16, 40, 40, 255))
    dark.putalpha(letter)
    return dark.resize((letter.width * 2, letter.height * 2), Image.LANCZOS)


def ribbons(arcade, names):
    """All ribbons but for the levels, as the arcade lays them over each other."""
    from PIL import Image
    x0, y0, x1, y1 = RIBBON
    step = M.PITCH / SCALE
    out = Image.new('RGBA', (round(step * (len(names) - 1)) + x1 - x0 + 4, y1 - y0))

    def put(image, n, x, y):
        out.alpha_composite(image, (round(step * n) + x - x0, y - y0))
    colour = {'easy': 'n', 'plain': 'h', 'hard': 'a'}
    for n, name in enumerate(names):
        for part, x, y in PIECES:
            image = arcade.image('dif_pane_%s_%s' % (colour.get(name) or ('a' if name == 'leggendaria' else name[0]), part))
            put(M.hued(image, M.PURPLE, 1.) if name == 'leggendaria' else image, n, x, y)
    for n in range(len(names)):
        put(arcade.image('dif_panel'), n, 45, 276)
        put(arcade.image('dif_panel_line'), n, 47, 277)
    for n, name in enumerate(names):
        put(label(arcade, name, False), n, *LABEL)
        if name in KANJI:
            image = kanji(arcade, name)
            put(image, n, NUMBER[0] - image.width // 2, NUMBER[1] - image.height // 2)
    return out.resize((round(out.width * SCALE), round(out.height * SCALE)), Image.LANCZOS)


def lit(arcade, name):
    """What the chosen difficulty has more: its name in colour, and the yellow disc for the level."""
    from PIL import Image
    w, h = (round(v / SCALE) for v in LIT)
    x, y = (round(v / SCALE) for v in LIT_AT)
    out = Image.new('RGBA', (w, h))
    out.alpha_composite(label(arcade, name, True), (x + LABEL[0] - NUMBER[0], y + LABEL[1] - NUMBER[1]))
    for part, dx in (('dif_select02', 0), ('dif_select01', 1)):
        disc = arcade.image(part)
        out.alpha_composite(disc, (max(0, min(x - disc.width // 2 + dx, w - disc.width)), max(0, y - disc.height // 2)))
    if name in KANJI:
        image = kanji(arcade, name)
        out.alpha_composite(image, (x - image.width // 2, y - image.height // 2))
    return out.resize(LIT, Image.LANCZOS)


def chosen_word(arts, size):
    """LEGGENDARIA as the arcade writes a difficulty after the choice: small letters with a dark edge."""
    from PIL import Image, ImageFilter, ImageOps
    wide, high = size
    word = arts.titles.set('LEGGENDARIA', colour=(0, 0, 0))         # black in a white edge
    word = Image.composite(ImageOps.invert(word.getchannel('R')), Image.new('L', word.size), word.getchannel('A').point(lambda v: 255 * (v > 200)))
    word = word.crop(word.getbbox()).resize((wide - 2, high - 4), Image.LANCZOS)
    mask = Image.new('L', size)
    mask.paste(word, (1, 1))
    out = Image.new('RGBA', size, (30, 20, 40, 0))
    out.putalpha(mask.filter(ImageFilter.MaxFilter(3)))
    out.paste((226, 92, 255, 255), (0, 0), mask)
    return out


def small(image):
    """A level."""
    from PIL import Image
    return M.number(image.resize((36, 30), Image.LANCZOS))


def decide(arcade):
    from PIL import Image
    return arcade.image('difficulty_name').resize((57, 9), Image.LANCZOS)


def panel_at(arcade, names):
    return ribbons(arcade, names), tuple(round(a - (n - r) * SCALE) for a, n, r in zip(AT, NUMBER, RIBBON))


def files(source, originals, megamix, progress, page, home, own):
    """{file: bytes}. source: the arcade's data/graphic; page: the disc's about a bright room (sirius_warning.py); home: with what the PS2 game has
    besides; own: the player's folder of pictures for the Qpro (lincle_qpro_own.py)."""
    import lincle_screens
    import lincle_sounds
    import resort_screens as screens
    arts, data = lincle_screens.Arts.of(source), source.parent
    out = screens.made(originals, arts, progress, page, 'lincle', lincle_screens.builders, lincle_screens.more, home)
    out[M.PS2 % MODE_RINGS] = C.container(originals[MODE_RINGS], rings())
    ssp = lincle_sounds.find(data)

    def sounds():
        if not ssp:
            raise FileNotFoundError('no sys_sound.ssp in %s' % data)
        return {'%s.snd' % n: sound for n, sound in lincle_sounds.made(ssp, megamix, home).items()}
    for what, make in (("the arcade's sounds", sounds), *(home_files(out, source, originals, arts, progress, own) if home else ())):
        try:
            out.update(make())
        except M.FAILURES as e:
            progress('lincle menus: without %s (%s)' % (what, str(e) or type(e).__name__))
    return out


def home_files(out, source, originals, arts, progress, own):
    """What the PS2 game has besides, into out; then the rest as (what it is, what makes its files)."""
    import lincle_icon
    import lincle_kingdom
    import lincle_qpro
    import lincle_qpro_own
    import lincle_screens
    import lincle_select
    import lincle_shop
    import lincle_stepup
    import resort_home
    at, data = lambda step: progress('lincle menus: ' + step), source.parent
    selects = M.PS2 % 303, lincle_select.W.EVENT_FILE, lincle_select.STEPUP_FILE
    out.update(M.evened({name: out[name] for name in selects if name in out}))
    out[M.UNLOCKED] = M.style_logos.packed([M.glowing(M.T.Container(out[M.PS2 % 0]).sprite(M.ROW), R.ROW_LIGHT)])
    program = data.parent / 'modules' / 'bm2dx.dll'

    def title():
        art = arts('title')
        ground = resort_home.picture(art, 'logo_taiki', 240, (*lincle_screens.TITLE['without'], *(n for n in art.pictures.textures if n.startswith(('logo', 'rogo')))))
        return {M.SAVE_ICON: lincle_icon.icon(art), M.LAUNCHER: lincle_icon.picture(art, ground)}
    pictures = lincle_qpro_own.Own(own)
    for found in pictures.found:
        progress(lincle_qpro_own.said(*found))
    return (("the save file's icon and the START page", title), ('STEP UP', lambda: lincle_stepup.made(originals[lincle_stepup.MOULD], arts, at)),
            ('LINCLE KINGDOM', lambda: lincle_kingdom.made(originals[lincle_stepup.MOULD], arts, program.read_bytes() if program.is_file() else b'', data, at)),
            ('the Qpros', lambda: lincle_qpro.made(arts.read, originals[453], originals[lincle_shop.PLAY], arts, pictures, at)))


def build(folder, megamix, progress=print, home=False, disc=None, own=None):
    """Whether the folder is Lincle's. home: as its PS2 game, with what OMNIMIX does without."""
    import lincle_qpro_own
    import lincle_screens
    import lincle_shop
    import lincle_stepup
    import resort_gallery
    import resort_messages
    source = older_graphics(folder)
    if not source or source.name != 'graphic' or not all((source / f).is_file() for f in FILES):
        return False
    page = sirius_warning.page(disc) if disc else None
    made_of = [p for p in sorted(source.glob('*.bin')) if not p.name.startswith('i_')]
    scripts = (*sorted(HERE.glob('lincle_*.py')), *sorted(HERE.glob('resort_*.py')), *sorted(HERE.glob('sirius_*.py')))
    numbers = (*lincle_screens.builders(home), MODE_RINGS, lincle_shop.PLAY, lincle_stepup.MOULD, resort_gallery.CONTAINER, resort_gallery.MOULD, resort_messages.MESSAGES, *resort_messages.WINDOWS, sirius_warning.CONTAINER)
    more = b'home' * home + (page.tobytes() if page else b'') + b''.join(str(p.relative_to(own)).encode() + p.read_bytes() for p in (lincle_qpro_own.sources(Path(own)) if own else ()))
    M.converted('lincle', megamix, OUT, made_of, scripts, {C.CONTAINER: rings}, lambda originals, _: files(source, originals, megamix, progress, page, home, own), progress, numbers, more)
    return True


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('arcade', type=Path)
    p.add_argument('megamix', type=Path)
    a = p.parse_args(argv)
    if not build(a.arcade, a.megamix):
        sys.exit('no Lincle song select in %s' % a.arcade)


if __name__ == '__main__':
    main()
