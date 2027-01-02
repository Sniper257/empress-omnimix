#!/usr/bin/env python3
"""EMPRESS's song select with the pictures of the Lincle arcade -> MEGAMIX/skins/menus/lincle.

  py lincle_menus.py LINCLE_FOLDER MEGAMIX

As resort_menus.py. The difficulties stand on slanted ribbons, so the runtime has other places for them (LOOK_BOX in
select_badges.c). The arcade's 3D rings are not among its files: two linked rings of our own turn there. Nothing of
either game ships.
"""
import argparse
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import arcade_frame as F  # noqa: E402
import resort_menus as R  # noqa: E402
import sirius_club as C  # noqa: E402
import sirius_menus as M  # noqa: E402
import sirius_warning  # noqa: E402
from arcade_import import older_graphics  # noqa: E402
from native_anim import CALLBACK, Sprite  # noqa: E402
from resort_menus import FILES, at  # noqa: E402
from sirius_menus import LAST, still  # noqa: E402

OUT = 'skins/menus/lincle'
AMBER = 32                                              # hue for EMPRESS's pinks
SETTLED = 330                                           # frame of the arcade's animations where all has arrived
HEAD = ('waku_top_grd01', 'waku_top_grd02', 'waku_top_grd03', 'waku_top', 'waku_top_f', 'waku_top_info', 'waku_top_info_yaji01',
        'waku_top_info_yaji02', 'select_music', 'select', 'waku_top_kazari01', 'waku_top_kazari02', 'waku_top_kazari03', 'waku_top_mark')
FOOT, SHADE = ('waku_under',), ('waku_under_grd1', 'waku_under_grd3', 'waku_under_grd4')
HEAD_BOX, FOOT_BOX, SHADE_BOX = (0, 0, 640, 140), (0, 424, 640, 480), (0, 369, 640, 480)   # the last goes under the wheel
TRACK = 616, 68
MODE_RINGS = 460                                        # the 3D background of mode select, as C.CONTAINER is song select's
TEXT_LOOP = 490                                         # frames for the small print to go by


def amber(colours):
    return M.blue(colours, AMBER)


# The rings
RING, WIDTH, THICK = 1., .27, .05                       # outer radius, width of the band, half its height
SIDES, LOOP = 72, 1800                                  # pieces of a ring; frames until all is as at the start
TURNS = 3, 2                                            # in a loop: over, and round
PLACE = .5, .1, -1.95                                  # the eye: the rings hang left, behind the song's title
SKY_RADIUS, SKY_SIDES = 7., 16
SKY = 74, 88, 94
GLASS, SHEEN = (118, 140, 146), 66
LIGHT = 34, 52, 0, 52, 20, 40, -14, 40                  # of the strips across a ring, from its outer edge over the top and back underneath
# as the arcade's film of them has them, for the PS2 game: nearer, of brighter glass with white edges, before a ground that darkens downwards
FILM = dict(glass=(166, 206, 216), light=(36, 88, 0, 88, 24, 88, -24, 88), sheen=56, thick=.03)
LEANING = 40, 25                                        # degrees that they lean, so that none lies level
FILM_PLACE, FILM_NEAR, GROUND, BANDS, FAR = (.35, .05, -1.72), .12, ((130, 149, 153), (70, 85, 92)), 32, 5.


def ring(glass=GLASS, light=LIGHT, sheen=SHEEN, thick=THICK):
    """(corners, colours) of a flat ring round the y axis, with a sheen that runs round it."""
    import numpy as np
    inner = RING - WIDTH
    outline = [(RING, -thick), (RING, thick), (RING - .035, thick + .012), (inner + .035, thick + .012), (inner, thick), (inner, -thick),
               (inner + .035, -thick - .012), (RING - .035, -thick - .012)]
    corners, colours = [], []
    turn = lambda r, y, k: (r * np.cos(2 * np.pi * k / SIDES), y, r * np.sin(2 * np.pi * k / SIDES))
    for n, more in enumerate(light):
        a, b = outline[n], outline[(n + 1) % len(outline)]
        for k in range(SIDES):
            p, q, r, s = turn(*a, k), turn(*b, k), turn(*b, k + 1), turn(*a, k + 1)
            shine = sheen / 2 * (np.sin(4 * np.pi * (k + .5) / SIDES + n) + np.sin(6 * np.pi * (k + .5) / SIDES)) / 2
            corners += [(p, q, r), (p, r, s)]
            colours += [[c + more + shine for c in glass]] * 2
    return np.array(corners), np.array(colours)


def sky():
    """A ball round it all, of one colour."""
    import numpy as np
    dot = lambda i, j: SKY_RADIUS * np.array((np.sin(np.pi * j / SKY_SIDES * 2) * np.cos(2 * np.pi * i / SKY_SIDES), np.cos(np.pi * j / SKY_SIDES * 2),
                                              np.sin(np.pi * j / SKY_SIDES * 2) * np.sin(2 * np.pi * i / SKY_SIDES)))
    out = []
    for i in range(SKY_SIDES):
        for j in range(SKY_SIDES // 2):
            p, q, r, s = dot(i, j), dot(i, j + 1), dot(i + 1, j + 1), dot(i + 1, j)
            out += ([(p, q, r)] if j < SKY_SIDES // 2 - 1 else []) + ([(p, r, s)] if j else [])
    return np.array(out), np.array([SKY] * len(out), float)


def ground():
    """The film's: bands across the view, each of one colour."""
    import numpy as np
    high = FAR * np.tan(np.radians(C.VIEW / 2)) * 1.05
    wide, edges, (top, foot) = high * C.WIDTH / C.HEIGHT, np.linspace(high, -high, BANDS + 1), np.array(GROUND, float)
    eye, out = np.array(FILM_PLACE), []
    for a, b in zip(edges, edges[1:]):
        p, q, r, s = (eye + (x, y, FAR) for x, y in ((-wide, a), (wide, a), (wide, b), (-wide, b)))
        out += [(p, q, r), (p, r, s)]
    share = np.repeat((np.arange(BANDS) + .5) / BANDS, 2)[:, None]
    return np.array(out), top + (foot - top) * share


def rings(film=False):
    """The model of two linked rings for club.c."""
    import numpy as np
    corners, colours = ring(**FILM) if film else ring()
    other = corners[:, :, [0, 2, 1]] * (1, 1, -1)           # upright
    far = (RING - WIDTH / 2) / 2
    ball, plain = ground() if film else sky()
    linked = np.concatenate([corners - (far, 0, 0), other + (far, 0, 0)])
    if film:
        (a, b), (c, d) = ((np.cos(v), np.sin(v)) for v in np.radians(LEANING))
        linked = linked @ np.array(((a, b, 0), (-b, a, 0), (0, 0, 1))) @ np.array(((1, 0, 0), (0, c, d), (0, -d, c)))
    corners = np.concatenate([linked, ball]).astype(float)
    colours = np.concatenate([(np.rint(np.concatenate([colours, colours]) / 4) * 4), plain if film else np.rint(plain / 4) * 4]).clip(0, 255).astype(np.uint8)
    angle = np.pi * np.arange(LOOP + 1) / LOOP              # half of it, for a quaternion
    (over, side), (up, round_) = ((np.cos(n * angle), np.sin(n * angle)) for n in TURNS)
    turned = np.column_stack([over * up, side * up, over * round_, side * round_])
    still_ = np.tile((1., 0, 0, 0), (LOOP + 1, 1))
    place = np.tile(np.array(FILM_PLACE if film else PLACE, float), (LOOP + 1, 1))
    flat = np.zeros(len(corners), bool)
    if film:                                            # its ground stands still
        return C.packed(corners, colours, flat, (C.views(still_, place, still_), [turned, still_]), 20, FILM_NEAR, (np.arange(len(corners)) >= len(corners) - len(ball)).astype(int))
    return C.packed(corners, colours, flat, C.views(still_, place, turned), 20, .2)


# The difficulties: the arcade's ribbons, from where its first one starts, smaller
SCALE, RIBBON = .775, (41, 271, 171, 351)
NUMBER = 155, 328                                       # there: the middle of the first level
AT = M.FIRST + M.BOX // 2 + 10, M.PANEL[1] + 45         # here
PIECES = ('waku02', 89, 271), ('waku01', 41, 285)
LABEL = 84, 275
PLATES = {56: 'normal', 55: 'hyper', 53: 'another', 52: 'easy', 57: 'plain', 58: 'hard'}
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


BUTTONS = 470, 23, 80                                   # OK and EXIT
HINT, HINT_FIRST = (M.HINT[0], M.HINT[1] + 1), (M.HINT_FIRST[0] + 25, M.HINT_FIRST[1] + 1)
WIDE = 16000                                            # % that make 4 px fill the screen


def screen(native, parts, old, begin):
    """EMPRESS's main animation (old) with the arcade's parts, front to back."""
    out, wheel, panels = M.kept(native, old, BUTTONS, HINT, HINT_FIRST)
    out.append(still(parts['pill'], BUTTONS[0] - 22, BUTTONS[1] - 16, 16, zoom=((16, 100, 0), (28, 100, 100))))
    if panels:
        middle, opened = M.PANEL[1] + 31, ((16, 100, 0), (30, 100, 100))
        x, y = (round(a - (n - r) * SCALE) for a, n, r in zip(AT, NUMBER, RIBBON))
        out.append(still(M.PANEL_DRAW, M.FIRST + M.BOX // 2, middle, 16, zoom=opened, kind=CALLBACK))
        out.append(still(parts['bars'][begin], x, middle, 16, zoom=opened, pivot=(0, middle - y)))
    out.append(still(parts['track'], *TRACK, 20, alpha=((20, 100 << 8), (34, 100))))
    for (sprite, x, y), start, dy in ((parts['head'], 0, -140), (parts['foot'], 4, 60), (parts['shade'], 8, 111)):
        r = still(sprite, x, y, start)
        r.keys[0] = [(start, x, y + dy, 0), (start + 8, x, y + dy // 8, 0), (start + 16, x, y, 0)]
        if sprite is parts['shade'][0]:
            out += wheel
        out.append(r)
    side = still(parts['side'], 320, 0, zoom=((0, 100, 12000),), blend=M.NORMAL)
    left = still(parts['left'], 0, 0, zoom=((0, 100, 12000),), blend=M.NORMAL, alpha=((0, 60 | 40 << 8),))
    lines = still(parts['lines'], 0, 0, zoom=((0, WIDE, 100),), blend=M.NORMAL, alpha=((0, 30 | 70 << 8),))
    dusk = [still(parts['dusk'], 0, y, zoom=((0, WIDE, size),), blend=M.NORMAL) for y, size in ((0, 100), (480, -100))]
    return out + dusk + [left, side, lines] + ([] if parts['rings'] else [M.backdrop(native)])


# After a song was chosen: the runtime's texts, x, y, their middle row and when they come
TEXTS = (M.LOOK_TEXT, 152, 194, 7, 66), (M.LOOK_TEXT + 1, 189, 236, 18, 64), (M.LOOK_TEXT + 2, 231, 275, 9, 62)
STAGE, LEVEL = (46, 313, 56, 76), (47, 548, 121, 72)
ADDED = 100 | 100 << 8                                  # an opacity: the picture stays whole, the sprite is added
RINGS = ('de_ling01', (52, 45, 692, 540), 0, -15, 41), ('de_ling02', (31, 0, 671, 453), 0, 42, 58)
GLOW_AT = 96                                            # when they start to float
# the lights that draw the rings: [(frame, x, y)], how large (%) from when to when
LIGHTS = (
    ([(32, 430, 11)], ((32, 0), (40, 90)), 41),
    ([(41, 420, 12), (42, 384, 17), (44, 297, 41), (46, 216, 83), (48, 145, 138), (50, 88, 209), (52, 58, 293), (54, 62, 351), (56, 110, 415),
      (58, 320, 440)], ((41, 90), (56, 90), (60, 0)), 60),
    ([(41, 440, 12), (42, 459, 13), (44, 517, 29), (46, 564, 64), (48, 587, 118), (50, 580, 177), (52, 560, 235), (54, 518, 278), (56, 480, 320),
      (58, 433, 335)], ((41, 90), (56, 90), (60, 0)), 60),
    ([(50, 160, 120)], ((50, 0), (58, 110)), 58),
    ([(58, 160, 120), (60, 72, 163), (62, 120, 247), (64, 207, 313), (66, 330, 380), (70, 470, 400)], ((58, 100), (64, 90), (70, 0)), 70),
    ([(58, 160, 120), (60, 293, 147), (62, 420, 193), (64, 533, 267), (66, 570, 330), (70, 520, 390)], ((58, 100), (64, 90), (70, 0)), 70))


def soft(image, over):
    """A picture without hard edges, smaller by `over`, for a memory's sake: (sprite, the zoom that undoes it)."""
    from PIL import Image
    return Sprite(image.resize((round(image.width / over), round(image.height / over)), Image.LANCZOS)), round(100 * over)


def chosen(native, arcade):
    """The arcade's two rings of light, drawn one after the other."""
    from PIL import Image
    image = lambda name: arcade.image(name, 'mselect.bin')
    fade = lambda t: ((t, 100 << 8), (t + 10, 100))
    plain = lambda sprite, t, end, *alpha: still(sprite, 320, 240, t, end, M.NORMAL, alpha, ((0, 8000, 6000),), pivot=(4, 4))
    out = [plain(native.sprites[234], 152, LAST, (152, 100 << 8), (174, 100))]
    for kind, x, y, pivot, t in TEXTS:
        r = still(kind, x, y, t, kind=CALLBACK, blend=M.NORMAL, alpha=fade(t), pivot=(0, pivot))
        r.keys[0] = [(t, x + 40, y, 0), (t + 10, x, y, 0)]
        out.append(r)
    for kind, x, y, t in (STAGE, LEVEL):
        out.append(still(kind, x, y, t, kind=CALLBACK, blend=M.NORMAL, alpha=fade(t)))
    for name, x, y, t, seen in (('de_lets', 413, 100, 68, 100), ('d_dot03', 170, 196, 68, 100), ('de_dot_bg', 300, 48, 68, 60)):
        out.append(still(Sprite(image(name)), x, y, t, blend=M.NORMAL, alpha=((t, 100 << 8), (t + 10, seen | 100 - seen << 8))))
    light, twice = soft(image('de_light'), 2)
    w, h = (v // 2 for v in light.image.size)
    for path, sizes, end in LIGHTS:
        r = still(light, 0, 0, path[0][0], end, alpha=((path[0][0], ADDED),), pivot=(w, h),
                  zoom=[(t, size * twice // 100, size * twice // 100) for t, size in sizes])
        r.keys[0] = [(*p, 0) for p in path]
        out.append(r)
    for name, box, x, y, t in reversed(RINGS):
        sprite, zoom = soft(image(name).crop(box), 1.5)
        sprite.alone = True
        r = still(sprite, x, y, t, alpha=((t, 90 | 100 << 8), (t + 6, ADDED)), zoom=((t, zoom, zoom),))
        r.keys[0] = [(t, x, y, 0), (GLOW_AT, x, y, 0), (LAST, x, y + (12 if name == 'de_ling01' else -12), 0)]
        out.append(r)
    ground = Sprite(image('decide_bg').crop((158, 0, 162, 480)).resize((4, 480), Image.LANCZOS))
    return out + [still(ground, 0, 0, blend=M.NORMAL, alpha=((0, 100 << 8), (30, 100)), zoom=((0, WIDE, 100),)),
                  plain(native.sprites[M.BLACK], 0, LAST, (0, 100))]


def players(native, arcade):
    """The plates at the foot, cut from the arcade's screen where the game puts them."""
    left, right = (9, 416, 256, 479), (367, 416, 614, 479)
    parts = '_p_00part', '_p_02part', '_p_04part', '_p_01part', '_p_03part', '_p_00part1', '_p_00part2', '_p_02part1', '_p_02part2', '_p_02part3'
    for n, clip, box, name in ((40, 'player_1p', left, '_absence'), (41, 'player_2p', right, '_absence'), (42, 'player_dp', left, '_player_dp'),
                               (43, 'player_2p', right, None), (44, 'player_1p', left, '_player01'), (45, 'player_2p', right, '_player02')):
        plate = arcade.drawn(clip, 160, parts, 'common.bin')
        if name:
            plate.alpha_composite(arcade.image(name, 'common.bin'), (40 if box is left else 521, 431))     # beside the game's DJ and ES
        native.sprites[n].image = plate.crop(box)


def song_select(native, arcade, rings_):
    """Container 303."""
    from PIL import Image
    A, S = native.animations, native.sprites
    if len(S) != M.FIRST_NEW:
        raise ValueError('unknown container 303')
    image = lambda name, box: Sprite(arcade.image(name, 'mselect.bin').crop(box))
    parts = dict(head=at(arcade.drawn('music_in_under', SETTLED, HEAD), HEAD_BOX), foot=at(arcade.drawn('music_in_under', SETTLED, FOOT), FOOT_BOX),
                 shade=at(arcade.drawn('music_in_under', SETTLED, SHADE), SHADE_BOX),
                 track=Sprite(arcade.image('mselect_line', 'common.bin')), rings=rings_,
                 pill=Sprite(R.sliced(arcade.image('e_panel_bg', 'common.bin'), (186, 30), 9)),
                 side=image('list_bg', (0, 100, 320, 104)), left=image('waku_under_grd2', (0, 200, 70, 204)), lines=image('hareline', (100, 0, 104, 480)),
                 dusk=Sprite(arcade.image('grd_bg', 'mselect.bin').crop((158, 28, 162, 227)).resize((4, 100), Image.LANCZOS)),
                 bars=[Sprite(ribbons(arcade, names)) for names in (('normal', 'hyper', 'another', 'leggendaria'), ('easy', 'plain', 'hard'))])
    for n in (6, 7, 14, 15, 17):
        A[n].records = screen(native, parts, A[n].records, n == 15)
    M.own_places(native, lambda image: M.bluer(image, amber))
    A[30].records = A[31].records = chosen(native, arcade)

    for n, name in PLATES.items():
        S[n].image = lit(arcade, name)
    S[M.LEGGENDARIA].image = lit(arcade, 'leggendaria')
    S[M.DECIDE].image = arcade.image('difficulty_name').resize((57, 9), Image.LANCZOS)
    for n, name in ((185, 'bpm'), (167, 'bpm_kara')):
        S[n].image = arcade.image(name).resize(S[n].size, Image.LANCZOS)
    players(native, arcade)
    small = lambda name: M.number(arcade.image(name).resize((36, 30), Image.LANCZOS))
    for level in ('n_w%02d', 'n_n%02d', 'n_h%02d', 'n_a%02d'):              # white, then as the chosen of each difficulty
        S.extend(Sprite(small(level % k)) for k in range(1, 13))
    S.extend(Sprite(M.hued(small('n_a%02d' % k), M.PURPLE)) for k in range(1, 13))
    M.only_used(native)
    print_ = Sprite(arcade.image('moji', 'mselect.bin'))
    A[M.UNDER].records, A[M.UNDER].length = [], TEXT_LOOP
    for y in (0, print_.image.height):
        r = still(print_, 0, y, 0, TEXT_LOOP, blend=M.NORMAL, alpha=((0, 70 | 30 << 8),))
        r.keys[0] = [(0, 0, y, 0), (TEXT_LOOP, 0, y - print_.image.height, 0)]
        A[M.UNDER].records.append(r)


STAGES = {8: '1st', 5: '2nd', 4: 'final', 3: 'ex'}


def score_window(native, arcade):
    """Container 302: as Resort Anthem's, and the stage for the screen after a song was chosen."""
    from PIL import Image
    R.score_window(native, arcade)
    for n, name in STAGES.items():
        image = arcade.image('stage_decide' + name, 'mselect.bin')
        native.sprites[n].image = M.centred(image.resize((128, 34), Image.LANCZOS), (128, 48))


def wheel(native, arcade):
    """Container 0: the rows, the chosen one's light, the marker on the track."""
    from PIL import Image
    S = native.sprites
    R.rows(native, arcade)
    S[55].image = Image.new('RGBA', S[55].size, (56, 34, 0, 255))
    marker = arcade.image('line_light', 'common.bin')
    S[64].image = marker.crop((marker.width // 2 - 9, marker.height // 2 - 11, marker.width // 2 + 8, marker.height // 2 + 11))


def home_files(source, originals, megamix, progress, page, own):
    """{file or container: bytes}: what the PS2 game has beside OMNIMIX's song select. source: the arcade's data/graphic; page: the disc's
    about a bright room (sirius_warning.py); own: the player's folder of pictures for the Qpro (lincle_qpro_own.py)."""
    import lincle_icon
    import lincle_kingdom
    import lincle_qpro
    import lincle_qpro_own
    import lincle_screens
    import lincle_select
    import lincle_shop
    import lincle_sounds
    import lincle_stepup
    import resort_home
    import resort_screens as screens
    arts, data = lincle_screens.Arts.of(source), source.parent
    at = lambda step: progress('lincle menus: ' + step)
    out = screens.made(originals, arts, progress, page, 'lincle', lincle_screens.builders, lincle_screens.more)
    selects = M.PS2 % 303, lincle_select.W.EVENT_FILE, lincle_select.STEPUP_FILE
    out.update(M.evened({name: out[name] for name in selects if name in out}))
    out[M.PS2 % MODE_RINGS] = C.container(originals[MODE_RINGS], rings(True))
    out[M.UNLOCKED] = M.style_logos.packed([M.glowing(M.T.Container(out[M.PS2 % 0]).sprite(M.ROW), R.ROW_LIGHT)])
    ssp, program = lincle_sounds.find(data), data.parent / 'modules' / 'bm2dx.dll'

    def title():
        art = arts('title')
        ground = resort_home.picture(art, 'logo_taiki', 240, (*lincle_screens.TITLE['without'], *(n for n in art.pictures.textures if n.startswith(('logo', 'rogo')))))
        return {M.SAVE_ICON: lincle_icon.icon(art), M.LAUNCHER: lincle_icon.picture(art, ground)}

    def sounds():
        if not ssp:
            raise FileNotFoundError('no sys_sound.ssp in %s' % data)
        return {'%s.snd' % n: sound for n, sound in lincle_sounds.made(ssp, megamix).items()}
    pictures = lincle_qpro_own.Own(own)
    for found in pictures.found:
        progress(lincle_qpro_own.said(*found))
    parts = (("the save file's icon and the START page", title), ("the arcade's sounds", sounds), ('STEP UP', lambda: lincle_stepup.made(originals[lincle_stepup.MOULD], arts, at)),
             ('LINCLE KINGDOM', lambda: lincle_kingdom.made(originals[lincle_stepup.MOULD], arts, program.read_bytes() if program.is_file() else b'', data, at)),
             ('the Qpros', lambda: lincle_qpro.made(arts.read, originals[453], originals[lincle_shop.PLAY], arts, pictures, at)))
    for what, make in parts:
        try:
            out.update(make())
        except M.FAILURES as e:
            progress('lincle menus: without %s (%s)' % (what, str(e) or type(e).__name__))
    return out


def build(folder, megamix, progress=print, home=False, disc=None, own=None):
    """Whether the folder is Lincle's. home: also what its PS2 game needs (home_files)."""
    source = older_graphics(folder)
    if not source or source.name != 'graphic' or not all((source / f).is_file() for f in FILES):
        return False

    page = sirius_warning.page(disc) if home and disc else None

    def make(originals, rings_):
        made = R.remade(originals, amber, lambda c, a: song_select(c, a, rings_), score_window, wheel, R.Arcade(source))
        if home:
            made.update(home_files(source, originals, megamix, progress, page, own))
        return made
    files, scripts, numbers, more = [source / f for f in FILES], (__file__, R.__file__, F.__file__), (), b''
    if home:
        import lincle_qpro_own
        import lincle_screens
        import lincle_shop
        import lincle_stepup
        import resort_gallery
        import resort_messages
        files += [p for p in sorted(source.glob('*.bin')) if p not in files and not p.name.startswith('i_')]
        scripts += (*sorted(HERE.glob('lincle_*.py')), *sorted(HERE.glob('resort_*.py')), *sorted(HERE.glob('sirius_*.py')))
        numbers = (*lincle_screens.builders(), MODE_RINGS, lincle_shop.PLAY, lincle_stepup.MOULD, resort_gallery.CONTAINER, resort_gallery.MOULD, resort_messages.MESSAGES, *resort_messages.WINDOWS, sirius_warning.CONTAINER)
        more = b'home' + (page.tobytes() if page else b'') + b''.join(str(p.relative_to(own)).encode() + p.read_bytes() for p in (lincle_qpro_own.sources(Path(own)) if own else ()))
    M.converted('lincle', megamix, OUT, files, scripts, {C.CONTAINER: lambda: rings(home)}, make, progress, numbers, more)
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
