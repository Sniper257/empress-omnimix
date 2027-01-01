"""The credits of Lincle's PS2 game, in the place of EMPRESS's staff roll (container 1, offdisc/credits.c). The arcade has none, so these are
ours, and name nobody of its staff: the open source projects behind the game (sirius_thanks.py) over the ground of the arcade's mode select,
between its logo and a line of copyright, in the letters of the other titles, as long as the arcade's music of its title screen, which plays."""
import resort_screens as R
import sirius_ending as S
import sirius_menus as M
from native_anim import Sprite, Animation
from sirius_thanks import THANKS

LENGTH = 2550                                           # frames: 42.54 s
HEADING, WHITE = (242, 146, 82), (255, 255, 255)
LETTER, HEAD, ROW, SECTION = 17, 21, 34, 62             # heights; rows from name to name, and more before a heading
COPYRIGHT = 'beatmania IIDX 19 Lincle', '(c) 2027 Konmai'
LOGO_AT, LOGO, ROLLS, LAST, OUT = (320, 226), (30, 330), (300, 2130), 2170, 2490     # the logo's first and last frame, the roll's, from when the last lines stand, and go
FADE, DARK = 30, 45                                     # frames; how much of the ground is seen, percent


def shown(image, x, y, start, end, **more):
    """In and out in FADE frames, its middle at x, y."""
    alpha = [(t, v | 100 - v << 8) for t, v in ((start, 0), (start + FADE, 100), (end - FADE, 100), (end, 0))]
    return M.still(Sprite(image, alone='credits'), x, y, start, end, M.NORMAL, alpha, pivot=(image.width // 2, image.height // 2), **more)


def rolling(rows):
    """Pictures with the rows from the first one's top on: each while it is on the screen, all at one speed."""
    high = rows[-1][0] + rows[-1][1].height
    first, last = ROLLS
    at = lambda row, y: first + (480 + row - y) * (last - first) // (480 + high)
    out = []
    for n, (row, image) in enumerate(rows):
        r = M.still(Sprite(image, alone='roll %d' % (n // 8)), 320, 480, max(0, at(row, 480)), at(row, -image.height) + 1, M.NORMAL, pivot=(image.width // 2, 0))
        r.keys[0] = [(at(row, 480), 320, 480, 0), (at(row, -image.height), 320, -image.height, 0)]
        out.append(r)
    return out


def credits(native, arts):
    from PIL import Image
    if len(native.animations) <= S.PLAYED + len(S.LAYERS):
        raise ValueError('unknown staff roll')
    before, titles, rows, y = native.used(), arts.titles, [], -SECTION
    for title, names in THANKS:
        y += SECTION
        if title:
            rows.append((y, titles.set(title.title(), HEAD, HEADING)))
            y += ROW + 6
        for text in names:
            rows.append((y, titles.set(text, LETTER)))
            y += ROW
    logo = arts('title').image('logo')
    logo = logo.crop(logo.getbbox())
    ground = arts.rings('mode') or Image.new('RGBA', (320, 240), (0, 0, 0, 255))
    whole = [(t, v | 100 - v << 8) for t, v in ((0, 0), (FADE, DARK), (OUT, DARK), (LENGTH - 1, 0))]
    black = Sprite(Image.new('RGBA', (16, 16), (0, 0, 0, 255)))
    roll = Animation([shown(logo, *LOGO_AT, *LOGO), *rolling(rows), shown(logo, *LOGO_AT, LAST, LENGTH - 1),
                      *(shown(titles.set(text, LETTER), 320, 376 + 30 * n, LAST, LENGTH - 1) for n, text in enumerate(COPYRIGHT)),
                      M.still(Sprite(ground, alone=True), 0, 0, 0, LENGTH + 1, M.NORMAL, whole, zoom=((0, 200, 200),)),
                      M.still(black, 320, 240, end=LENGTH + 1, pivot=(8, 8), zoom=((0, 4000, 3000),), blend=0)], LENGTH)
    for a in native.animations:
        a.records = []
    native.animations[S.PLAYED] = roll
    R.trimmed(native, before)


BUILD = {S.CONTAINER: credits}
