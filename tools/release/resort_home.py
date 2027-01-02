"""The screens that only the home version has, of the Resort Anthem arcade's parts: the frame, the sunset and the sea of its mode select
with the window made larger, its title letters, its white cards for buttons and their orange light, its song list's bars for the tabs.
EMPRESS's own animations and callbacks stay where they work; what she draws of a frame goes."""
from dataclasses import dataclass, field, replace
from functools import cached_property

import resort_customize
import resort_letters
import resort_screens as R
import sirius_menus as M
import sirius_traces
from native_anim import ANIMATION, CALLBACK, SPRITE, Sprite
from resort_screens import sliced
from sirius_screens import LONG, trimmed

SOFT = 'lens_flare', 'white_ring', 'mode_decide_bg', 'wave_bottom'      # as in mode select, whose file this is
BEGIN = 30                                              # where the arcade's frame has all but come in
BESIDE = 'title_mode', 'title_select', 'setsumei1a', 'setsumei2a', 'gameoption_glow', 'button', 'yaji', 'yaji_glow', *R.FLOWER, *R.LISTED, *R.PLACED
ASTERISKS = tuple('asterisk_m_%02d' % n for n in range(15))
TITLE_AT, TITLE_FROM, ASTERISK = (32, 30), 20, 13       # the title's corner; from its end to the middle of its asterisk
PRINTED_AT = 13, 8                                      # where the game draws the top left of one of its own
WINDOW = 36, 114, 632, 402                              # the outer edge of its grey rim
RIM, EDGE, ROUND = (5, 56, 591, 299), 34, 25            # in ui_waku2: the window with its rim; what stays of it at every side; its corners
HINTS_AT, LINE = (52, 79), 15                           # the first line's top left
PILL, PILL_AT, SIGN = (166, 28), (466, 30), 13          # OK and EXIT; their letters' height
BETWEEN = 243, 422                                      # .. between the players' plates, on the screens whose list fills the right side
INFO = (36, 407, 632, 437)                              # the bar with what a choice does
GOLD, AMBER, EMBER = (255, 198, 0), (255, 130, 0), (255, 84, 0)         # of the light round what is chosen
YELLOW = 255, 214, 0
PALE, NAVY, VIOLET = (240, 355, .27), (200, 300, .4), (232, 300)         # hues and how vivid or how bright at most: her white letters, their edges; her violet
AROUND = 7, 2                                           # how far the light of a row reaches over its end and its top
BARCODE = 168, 40, 206, 54                              # in list_panel_bottom
TRACK_AT = 2                                            # how much narrower a groove is than its picture
DIM = .46                                               # a card that is not chosen
FINE, ADDED = 4, 8                                      # how much finer shapes are drawn; Flash's blend


def picture(art, clip, frame, without=(), ground=None):
    """What a clip shows at a frame on a ground, but for what is turned or slanted."""
    from PIL import Image, ImageChops
    out = ground.convert('RGB') if ground else Image.new('RGB', (640, 480))
    for d in art.clips.traced(clip)[frame]:
        if d.name in without or not d.name:
            continue
        image = art.image(d.name)
        size = max(1, round(image.width * abs(d.zoom[0]))), max(1, round(image.height * abs(d.zoom[1])))
        image = image.resize(size, Image.LANCZOS) if image.size != size else image
        at = round(d.at[0] - size[0] / 2), round(d.at[1] - size[1] / 2)
        alpha = image.getchannel('A').point(lambda v, k=d.opacity: round(v * k))
        if d.blend == ADDED:
            layer = Image.new('RGB', out.size)
            layer.paste(image.convert('RGB'), at, alpha)
            out = ImageChops.add(out, layer)
        elif not d.blend:
            out.paste(image.convert('RGB'), at, alpha)
    return out.convert('RGBA')


class Home:
    """What these screens share. arts: a file of the arcade's by its name. pale: lines about the buttons are white."""
    pale, title_at, question = False, TITLE_AT, (AMBER, (40, 22, 4))     # the last: a question's lines, the light from below

    def __init__(self, arts):
        self.arts, self.titles, self.art = arts, arts.titles, arts('mode', SOFT)

    def ground(self, title=None, window=WINDOW, hints=True, info=True, without=()):
        """The arcade's frame, coming in and going round for ever, a title on it and a window in it: records, front to back."""
        front, name = [], title and Sprite(self.titles.written(*title))
        if title:
            front.append(M.still(name, *TITLE_AT, TITLE_FROM, LONG, M.NORMAL, fade(TITLE_FROM)))

        def beside(animation):
            for r in R.named(self.art, animation, ASTERISKS):
                if r.keys[0][0][2] < 100:               # the one of the title
                    if title:
                        r.keys[0] = [(t, TITLE_AT[0] + name.image.width + ASTERISK, y, z) for t, x, y, z in r.keys[0]]
                    else:
                        animation.records = [other for other in animation.records if other is not r]
            return animation
        frame = R.endless(self.art, 'mode_in', R.FRAME_FROM, beside, BEGIN, without=(*BESIDE, *without, *(() if hints else ('information',))))
        if info:
            front.append(M.still(Sprite(bar((INFO[2] - INFO[0], INFO[3] - INFO[1]))), *INFO[:2], 6, LONG, M.NORMAL, fade(6)))
        if window:
            front.append(M.still(Sprite(self.window(window)), max(0, window[0]), window[1], 6, LONG, M.NORMAL, fade(6)))
        return front + frame.records + [self.sea()]

    def sea(self):
        """What the 3D sea is behind mode select: what the frame lets through."""
        from PIL import Image
        return M.still(Sprite(self.sunset().resize((320, 240), Image.LANCZOS), alone=True), 0, 0, 0, LONG, zoom=((0, 200, 200),))

    def sunset(self):
        return self.art.image('mode_decide_bg').crop((0, 0, 640, 480))

    @staticmethod
    def few_sheets(records):
        """What may share a sheet in a container that has room for few; the rest is for sheets_for."""
        return {}

    def window(self, box):
        """The arcade's grey rim round a black window, drawn out."""
        from PIL import Image
        size = box[2] - box[0], box[3] - box[1]
        out = Image.new('RGBA', size, (0, 0, 0, 255))
        out.alpha_composite(sliced(self.art.image('ui_waku2').crop(RIM), size, EDGE))
        out.putalpha(rounded(size, ROUND))
        return out.crop((max(0, -box[0]), 0, min(size[0], 640 - box[0]), size[1]))

    def page(self, title, window, buttons):
        """A whole screen as one picture: the frame with its sea, a title, a window, OK and EXIT. buttons: a container and its sprites of the PS2's."""
        out = picture(self.art, 'mode_in', R.FRAME_FROM + 1, (*BESIDE, *ASTERISKS, 'information'), self.sunset())
        out.alpha_composite(self.window(window), (max(0, window[0]), window[1]))
        out.alpha_composite(self.starred(*title), TITLE_AT)
        pill = self.pill(*buttons)
        out.alpha_composite(pill.what.image, PILL_AT)
        return out

    def top(self, height):
        """The upper end of the screen as a picture, for what a list goes behind."""
        return self.rest().crop((0, 0, 640, height))

    def foot(self, y):
        """The lower end of the screen from a row on, its sea in motion, for what a list goes behind: records, front to back."""
        waves, cut = self.art.animation('mode_in', only=('wave_bottom',), first=R.FRAME_FROM), {}
        for r in waves.records:
            top = r.keys[0][0][2] - 2 * r.pivot[1]      # it is stored at half its size
            row = (y - top + 1) // 2
            image = r.what.image
            r.what = cut.setdefault(row, Sprite(image.crop((0, row, *image.size))))
            r.pivot, r.keys[0] = (r.pivot[0], 0), [(t, x, top + 2 * row, z) for t, x, _, z in r.keys[0]]
        return [R.afp_native.looped(waves, 0), M.still(Sprite(self.rest().crop((0, y, 640, 480))), 0, y, 6, LONG, M.NORMAL, fade(6))]

    def rest(self):
        """The arcade's frame without what moves in it."""
        return picture(self.art, 'mode_in', R.FRAME_FROM + 1, (*BESIDE, *ASTERISKS, 'wave_bottom', 'bubble1', 'bubble2', 'information'), self.sunset())

    def printed(self, *title):
        """A title for the game's own drawing, as wide as it is: letters to add to the screen, and their shape to take away from it first."""
        from PIL import Image
        name = self.starred(*title)
        x, y = self.title_at[0] - PRINTED_AT[0], self.title_at[1] - PRINTED_AT[1]
        out = Image.new('RGBA', (x + name.width, y + name.height), (0, 0, 0, 255))
        out.alpha_composite(name, (x, y))
        return out, self.shape(out, name, (x, y))

    @staticmethod
    def shape(printed, name, at):
        """What is taken away from a dark ground: the letters themselves."""
        return printed.copy()

    def starred(self, *title):
        """A title with its asterisk, which stands still."""
        from PIL import Image
        name, star = self.titles.written(*title), self.art.image('asterisk_m_00')
        out = Image.new('RGBA', (name.width + 6 + star.width, name.height + 4))
        out.paste(name)
        out.paste(star, (name.width + 6, 3))
        return out

    def flower(self):
        """The arcade's flower and its lines at the left of the window, turning for ever."""
        return [R.afp_native.looped(self.art.animation('m_change', only=R.FLOWER, first=R.FLOWER_FROM), BEGIN)]

    def pill(self, native, circle, cross, at=PILL_AT):
        """OK and EXIT with their buttons on a black bar; circle, cross: the sprites of the PS2's."""
        out = bar(PILL)
        x = 5
        for word, sprite, low in ('OK', circle, True), ('EXIT', cross, False):
            for image in self.titles.written(word, height=SIGN), hers(native, sprite), pad(low):
                image = seen(image)
                out.alpha_composite(image, (x, (PILL[1] - image.height) // 2))
                x += image.width + 4
            x += 6
        return M.still(Sprite(out), *at, TITLE_FROM, LONG, M.NORMAL, fade(TITLE_FROM))

    def card(self, size, light=1.):
        """The arcade's white card of its mode list at another size; a small one is white, with the barcode if it is wide enough."""
        from PIL import Image
        top, low = self.art.image('list_panel_top'), self.art.image('list_panel_bottom')
        if size[1] < 60:
            out = bar(size, (255, 255, 255), 5)
            if size[0] > 150:
                lines = low.crop(BARCODE)
                out.paste(lines.resize((lines.width * 5 // 8, lines.height * 5 // 8), Image.LANCZOS), (size[0] - 31, size[1] - 11))
            return M.shaded(out, light)
        whole = Image.new('RGBA', (top.width, top.height + low.height))
        whole.paste(top)
        whole.paste(low, (0, top.height))
        return M.shaded(sliced(whole, size, 22), light)

    def heading(self, *words):
        """A title within a window."""
        return self.titles.written(*words)

    def name_card(self, size):
        return name_card(self.arts('expert').image('user_p1'), size)

    def course_names(self):
        """Of EXPERT's ten courses."""
        art = self.arts('expert')
        return [art.image('co_%02d' % k) for k in R.EXPERTS]

    def decided(self):
        """The ground of what follows a choice."""
        return self.arts('expert').image('decide_bg1')

    def light(self, size, inside, radius=9):
        return light(size, inside, radius)

    def panel(self, size, band):
        return panel(size, band)

    def words(self, native, *numbers):
        black_words(native, *numbers)

    @cached_property
    def letters(self):
        return resort_letters.Letters(self.art)

    def large(self, word):
        """A word as large as the names beside the arcade's list of modes."""
        return self.letters.written(word)

    def leaving(self, clip, length):
        """The arcade's change to the next screen, in fewer frames."""
        return quicker(self.art.animation(clip), length)


def quicker(made, length):
    """An animation's records in so many frames."""
    t = lambda frame: frame * length // made.length
    return [replace(r, start=t(r.start), end=t(r.end), keys=[[(t(k[0]), *k[1:]) for k in keys] for keys in r.keys]) for r in made.records if t(r.end) > t(r.start)]


def tab(art, size, joined):
    """A bar of the arcade's song list that comes from an edge of the screen; joined: the side where it does."""
    whole = sliced(art.image('listb'), (size[0] + 14, size[1]), 12).crop((0, 0, *size))       # it is open there
    return beside(whole, joined)


def tab_light(native, number, art, bar, joined):
    """Its light on such a bar (left, top, right, bottom), over black, and where it is shown."""
    from PIL import Image
    left, top, right, bottom = bar
    size = right - left + AROUND[0], bottom - top + AROUND[1]
    out = Image.new('RGBA', size, (0, 0, 0, 255))
    out.alpha_composite(beside(sliced(art.image('ca_waku'), size, 14), joined))
    sprite = native.sprites[number]
    sprite.image = out
    at = left if joined == 'left' else left - AROUND[0], top - AROUND[1]
    for a in native.animations:
        a.records = [replace(r, pivot=(0, 0), keys=[[(t, *at, 0) for t, *_ in r.keys[0]], *r.keys[1:]]) if r.what is sprite else r for r in a.records]


def beside(image, joined):
    from PIL import Image
    return image.transpose(Image.Transpose.FLIP_LEFT_RIGHT) if joined == 'left' else image


def rounded(size, radius):
    from PIL import Image, ImageDraw
    shape = Image.new('L', (size[0] * FINE, size[1] * FINE))
    ImageDraw.Draw(shape).rounded_rectangle((0, 0, shape.width - 1, shape.height - 1), radius * FINE, 255)
    return shape.resize(size, Image.LANCZOS)


def bar(size, colour=(0, 0, 0), radius=8):
    from PIL import Image
    out = Image.new('RGBA', size, (*colour, 255))
    out.putalpha(rounded(size, radius))
    return out


def seen(image):
    """Without what is black around it: EMPRESS's buttons are added to the screen."""
    alpha = image.convert('RGB').convert('L').point(lambda v: 255 * (v > 24)) if image.getextrema()[3][0] > 250 else image.getchannel('A')
    box = alpha.getbbox()
    return image.crop(box)


def pad(low):
    """The keys, the lower or the upper row of them lit."""
    from PIL import Image, ImageDraw
    out = Image.new('RGBA', (19, 13))
    draw = ImageDraw.Draw(out)
    for x, y, lit in [(2 + 5 * k, 0, not low) for k in range(3)] + [(5 * k, 7, low) for k in range(4)]:
        draw.rectangle((x, y, x + 3, y + 5), fill=(255, 255, 255, 255) if lit else None, outline=(255, 255, 255, 255))
    return out


def light(size, inside, radius=9):
    """The orange light of the arcade's chosen mode round a box (left, top, right, bottom) in a picture of that size, over black: the game adds it."""
    from PIL import Image, ImageDraw, ImageFilter
    ring = Image.new('L', (size[0] * FINE, size[1] * FINE))
    draw, box = ImageDraw.Draw(ring), [v * FINE for v in inside]
    draw.rounded_rectangle((box[0] - 4 * FINE, box[1] - 4 * FINE, box[2] + 4 * FINE - 1, box[3] + 4 * FINE - 1), radius * FINE, 255)
    draw.rounded_rectangle((box[0], box[1], box[2] - 1, box[3] - 1), (radius - 4) * FINE, 0)
    ring = ring.resize(size, Image.LANCZOS)
    down = Image.new('RGB', size)
    for y in range(size[1]):
        k = min(1, max(0, (y - inside[1]) / max(1, inside[3] - inside[1])))
        down.paste(tuple(round(a + (b - a) * k) for a, b in zip(GOLD, AMBER)), (0, y, size[0], y + 1))
    out = Image.new('RGB', size)
    room = min(inside[0], inside[1], size[0] - inside[2], size[1] - inside[3]) - 4      # beside the ring: the glow ends there
    glow = ring.filter(ImageFilter.GaussianBlur(min(4, max(1, room / 2.5)))).point(lambda v: min(255, v * 3 // 2))
    out.paste(EMBER, (0, 0), glow)
    return Image.composite(down, out, ring).convert('RGBA')


def fade(start, time=12):
    return (start, 100 << 8), (start + time, 100)


def black_words(native, *numbers):
    """Names on white cards: their shape is taken away and nothing added. numbers: of the letters, which the shape follows."""
    from PIL import Image
    for n in numbers:
        image = native.image(n).convert('L')
        most = max(1, image.getextrema()[1])
        native.sprites[n].image = Image.new('RGBA', image.size, (0, 0, 0, 255))
        native.sprites[n + 1].image = Image.merge('RGBA', [image.point(lambda v: min(255, v * 255 // most))] * 3 + [Image.new('L', image.size, 255)])


def white(image):
    """EMPRESS's rose letters in white, what is dark in them black."""
    import numpy as np
    from PIL import Image
    a = np.asarray(image.convert('RGBA')).copy()
    a[..., :3] = np.clip((a[..., :3].max(2, keepdims=True).astype(int) - 70) * 255 // 150, 0, 255)
    return Image.fromarray(a)


def inked(image):
    """White letters with a black edge, in black without it."""
    from PIL import Image
    out = Image.new('RGBA', image.size, (0, 0, 0, 255))
    out.putalpha(Image.composite(image.convert('L'), Image.new('L', image.size), image.getchannel('A')))
    return out


def panel(size, band):
    """The arcade's box for a score: black, with an orange bar above."""
    from PIL import Image
    out = bar(size, (18, 12, 22), 6)
    line = Image.new('RGBA', (size[0], band), (*AMBER, 255))
    for y in range(band):
        line.paste((*(round(a + (b - a) * y / band) for a, b in zip(GOLD, AMBER)), 255), (0, y, size[0], y + 1))
    out.paste(line, (0, 0), out.getchannel('A').crop((0, 0, size[0], band)))
    return out


# MODE SELECT's window for the style, which slides in over the foot once a mode is chosen: its frames and grounds, its words dark and lit, its arrows
STYLE_WINDOW = range(26, 30)                            # its animations
STYLE_FRAMES, STYLE_GROUNDS, STYLE_ARROW = {26: ((374, 86), 19), 25: ((325, 81), 13)}, (78, 79), 233
STYLE_WORDS = *range(190, 203, 2), 230


def play_style(native, home, colour, ink=(0, 0, 0)):
    """The arcade asks for it at its entry; here its box for a score, its letters, what is chosen in colour. ink: the title's, or None for its own."""
    from PIL import Image
    S = native.sprites
    for n, shape in STYLE_FRAMES.items():
        S[n].image = home.panel(*shape)
    title = home.titles.written('PLAY', 'STYLE', height=11)
    S[26].image.paste(ink or title, (12, 4), title.getchannel('A'))
    blank(native, *STYLE_GROUNDS)
    for n in STYLE_WORDS:                               # the arcade's letters have no numbers: hers
        letters = native.image(n + 1).convert('HSV').getchannel('V')
        for k, ink in enumerate(((150, 150, 150), colour)):
            S[n + k].image = Image.new('RGBA', letters.size, (0, 0, 0, 255))
            S[n + k].image.paste(ink, (0, 0), letters)
    arrow = native.image(STYLE_ARROW).convert('RGBA')
    *_, shade = arrow.convert('RGB').convert('HSV').split()
    S[STYLE_ARROW].image = Image.merge('RGBA', [*(shade.point(lambda v, c=c: v * c // 255) for c in colour), arrow.getchannel('A')])


def hint(letters, shape):
    """A line about the buttons as the arcade has it on its white frame: black, the words that count yellow with a black edge."""
    import numpy as np
    from PIL import Image, ImageFilter
    a = np.asarray(letters.convert('RGB').crop((0, 0, *shape.size))).astype(int)      # some are a pixel wider than their shapes
    bright, colour = a.max(2), a.max(2) - a.min(2)
    vivid = Image.fromarray(np.uint8(255 * ((colour > 50) & (bright > 90)))).filter(ImageFilter.MaxFilter(5))
    vivid = np.asarray(vivid) > 0
    edge = np.asarray(shape.convert('L')).astype(int)
    out = np.zeros((*bright.shape, 4), np.uint8)
    out[..., 3] = np.where(vivid, edge, np.clip(bright * 5 // 4, 0, 255))
    share = np.where(vivid, bright / max(1, bright.max()), 0)[..., None]
    out[..., :3] = np.round(share * YELLOW)
    return Image.fromarray(out)


def white_line(letters):
    """Letters on black without what is black."""
    out, letters = letters.convert('RGBA'), letters.convert('RGB')
    out.putalpha(letters.convert('HSV').getchannel('V'))
    return out


def still_there(records, length):
    """Records of an animation that lasts longer now."""
    return [replace(r, end=LONG) if r.end >= length else r for r in records]


def numbered(native):
    sprites, animations = ({id(x): n for n, x in enumerate(xs)} for xs in (native.sprites, native.animations))
    return lambda r: ('S', sprites.get(id(r.what))) if r.kind == SPRITE else ('A', animations.get(id(r.what))) if r.kind == ANIMATION else ('C', r.what)




def moved(native, animation, moves, gone=()):
    """The records of an animation, each moved by what is said of it, ('S' sprite, 'A' animation or 'C' callback, its number)."""
    which = numbered(native)
    return [r.moved(*moves[which(r)]) if which(r) in moves else r for r in animation.records if which(r) not in gone]


def informed(animation, x=320, y=(INFO[1] + INFO[3]) // 2):
    """What a choice does, in the middle of the bar for it: EMPRESS's animation with the callback of the text, without her flashes."""
    text = [r for r in animation.records if r.kind == CALLBACK][-1]
    text = replace(text, keys=[[(text.start, x, y, 0)], [], [(0, 100 << 8), (10, 100)], []], end=LONG, blend=M.NORMAL)
    animation.records, animation.length = [text], LONG


def hinted(home, native, lines, at=HINTS_AT, pale=False):
    """Lines about the buttons: (letters, their shape, the picture of a button before them or None). pale: white, for a black window."""
    out = []
    for n, (letters, shape, button) in enumerate(lines):
        image = white_line(native.image(letters)) if pale or home.pale else hint(native.image(letters), native.image(shape))
        image = image.crop(image.getbbox())
        x, y = at[0], at[1] + LINE * n
        if button is not None:
            sign = seen(hers(native, button))
            out.append(M.still(Sprite(sign), x, y + 1, TITLE_FROM, LONG, M.NORMAL, fade(TITLE_FROM)))
            x += sign.width + 3
        out.append(M.still(Sprite(image), x, y, TITLE_FROM, LONG, M.NORMAL, fade(TITLE_FROM)))
    return out


def drawn(records):
    """The sprites that records and the animations in them show."""
    for r in records:
        if r.kind == ANIMATION:
            yield from drawn(r.what.records)
        elif r.kind == SPRITE:
            yield r.what


def blank(native, *numbers):
    from PIL import Image
    for n in numbers:
        native.sprites[n].image = Image.new('RGBA', (1, 1))


def strip(box):
    """A black bar from one side of the screen to the other."""
    from PIL import Image
    return Image.new('RGBA', (box[2], box[3] - box[1]), (0, 0, 0, 255))


def track(size):
    """Where a scroll marker goes: a black groove with a white edge."""
    from PIL import Image
    out = Image.new('RGBA', size)
    for by, colour in (TRACK_AT, (222, 222, 222)), (TRACK_AT + 1, (0, 0, 0)):
        groove = bar((size[0] - 2 * by, size[1] - 2 * by), colour, size[0] // 2 - by)
        out.alpha_composite(groove, (by, by))
    return out


def outline(size, colour):
    """A thin frame on black."""
    from PIL import Image, ImageDraw
    out = Image.new('RGBA', size, (0, 0, 0, 255))
    ImageDraw.Draw(out).rectangle((0, 0, size[0] - 1, size[1] - 1), outline=(*colour, 255), width=2)
    return out


def recoloured(native, colours):
    for n in range(len(native.file.sizes)):
        native.palettes.setdefault(n, colours)


def own_colours(colours, hue=R.ORANGE):
    """What is left of EMPRESS's rose and purple: her pale letters white, their dark edges black, the rest in the arcade's hue."""
    import colorsys
    out = M.blue(colours, hue)
    for i, (r, g, b, _) in enumerate(colours.tolist()):
        h, s, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
        if VIOLET[0] <= h * 360 <= VIOLET[1] and s > .4 and v > NAVY[2]:
            out[i, :3] = [round(255 * c) for c in colorsys.hsv_to_rgb(hue / 360, s, v)]
        elif PALE[0] <= h * 360 <= PALE[1] and s < PALE[2] or NAVY[0] <= h * 360 <= NAVY[1] and v <= NAVY[2]:
            out[i, :3] = max(r, g, b) if v > NAVY[2] else max(r, g, b) // 3
    return out


def hers(native, number):
    """A sprite in EMPRESS's own colours."""
    changed, native.palettes = native.palettes, {}
    try:
        return native.image(number).convert('RGBA')
    finally:
        native.palettes = changed


def kept_hers(native, *numbers):
    """Sprites that stay as EMPRESS has them."""
    for n in numbers:
        native.sprites[n].image = hers(native, n)


def begun(native, arts):
    """What EMPRESS shows, her colours changed."""
    recoloured(native, arts.colours)
    return native.used()


def finished(native, before):
    """Without what is not shown any more; and the pictures on few sheets: the game has room for 32 of a container."""
    trimmed(native, before)
    return {'back': 8}


# FREE: container 197
FREE_BACK, FREE_MAIN, FREE_TEXT = 0, 4, 3
FREE_PITCH, FREE_DOWN = (112, 112), 10                  # of the five boxes: the first one's middle; how much lower all is
FREE_FIRST = 6                                          # and the first row with its name more, clear of the panel's edge
FREE_SIZES = {51: (103, 52), 60: (119, 27)}              # the boxes by the middle of their light: the words stand in theirs
FREE_SIDE, FREE_SIDE_BY = (24, 25), -4                  # callbacks: COUNTER SIDE in its box
FREE_KEYS = 22, 24, 25, 28, 29, 30                      # NOW SETTING's keys and hand of who plays
FREE_BOXES = {17: 1, 18: 1, 20: DIM, 49: DIM, 50: 1}    # sprites and how bright; the white shapes under them
FREE_SHAPES = 19, 21, 51
FREE_LIGHTS = {13: (77, 26), 14: (51, 26), 32: (60, 13)}        # half the box that each goes round
FREE_WORDS = 40, 42, 44, 72, 88, 90, 92, 94, 96
FREE_HEADINGS = {64: ('PLAY', 'MODE'), 66: ('AUTO', 'PLAY'), 72: ('START', 'GAME')}
FREE_NOTES, FREE_MARK, FREE_NOW = (*range(52, 63),), 35, (9, 11, 107)      # what a choice does; beside the row; NOW SETTING's window, the height of its bar, its name
FREE_LESS = 6, 5                                        # rows: how much lower the window begins, clear of the boxes above it, and its name
FREE_SHUT = 98, 96                                      # COUNTER SIDE that cannot be chosen, and that can
FREE_START, FREE_SPLASH = (1, 35), 82                   # what leads to the songs, for so many frames
FREE_GONE = *(('S', n) for n in (8, 31, 33, 34, 65, 67, 68, 69, 70, 71, 73, 74, 75, 76, 77, 80, 81, 82, 83, 84, 85, 86, 87, 106, 113)), *(('A', n) for n in (2, 5, 34, 38, 46, 47))


def free_words(native):
    """The words in the middle of their boxes: EMPRESS's are slanted, with their middle further to the right."""
    words = {id(native.sprites[n + k]) for n in FREE_WORDS for k in (0, 1)}
    for a in native.animations:
        size = next((FREE_SIZES[r.pivot[0]] for r in a.records if r.kind == CALLBACK and r.pivot[0] in FREE_SIZES), None)
        if size:
            for r in a.records:
                if id(r.what) in words:
                    at = [(s - i) // 2 + p for s, i, p in zip(size, r.what.size, r.pivot)]
                    r.keys[0] = [(t, *at, *rest) for t, _, _, *rest in r.keys[0]]
                elif r.kind == CALLBACK and r.what in FREE_SIDE:
                    r.keys[0] = r.moved(FREE_SIDE_BY, 0).keys[0]


def free(native, arts):
    home, A = arts.home(), native.animations
    if len(A) != 48 or len(native.sprites) != 114:
        raise ValueError('unknown container 197')
    before = begun(native, arts)
    main = A[FREE_MAIN]
    across = [FREE_PITCH[0] + FREE_PITCH[1] * k - 74 - 125 * k for k in range(5)]
    first = FREE_DOWN + FREE_FIRST
    moves = {('C', 2 + n): (across[n % 5], first) for n in range(10)}
    moves.update({('C', n): (40 + (n - 15) % 3 * -20, FREE_DOWN) for n in range(15, 21)})
    moves.update({("C", n): (42 if n < 21 else 44, first if n in (12, 21) else FREE_DOWN) for n in (12, 13, 14, 21, 22, 23)})
    moves.update({('S', n): (40, first if word[0] == 'PLAY' else FREE_DOWN) for n, word in FREE_HEADINGS.items()})
    moves['C', 1] = -6, 0
    which, headings = numbered(native), {}
    records = still_there(moved(native, main, moves, FREE_GONE), main.length)
    for r in records:
        if which(r)[0] == 'S' and which(r)[1] in FREE_HEADINGS:
            word = FREE_HEADINGS[which(r)[1]]
            r.what = headings.setdefault(word, Sprite(home.heading(*word)))
            r.pivot, r.blend = (0, r.what.image.height // 2), M.NORMAL
    lines = hinted(home, native, ((83, 84, None), (75, 76, 87)))
    main.records = [home.pill(native, 82, 81), *lines, *records, *home.ground(('FREE',))]
    main.length = LONG
    A[FREE_BACK].records = []
    for n, bright in FREE_BOXES.items():
        size = native.sprites[n].size
        native.sprites[n].image = home.card((size[0], min(size[1], FREE_SIZES[51][1])), bright).crop((0, 0, *size))
    M.see_through(native, FREE_BOXES, FREE_SHAPES)
    for n in FREE_KEYS:
        native.sprites[n].image = M.hued(native.image(n), arts.hue / 360, 2)
    for n, (w, h) in FREE_LIGHTS.items():
        size = native.sprites[n].size
        x, y = size[0] // 2, size[1] // 2
        native.sprites[n].image = home.light(size, (x - w, y - h, x + w, y + h))
    shut, plain = FREE_SHUT
    native.sprites[shut].image = M.shaded(native.image(plain), .3)
    native.sprites[shut].image.putalpha(255)
    home.words(native, *FREE_WORDS)
    free_words(native)
    for n in FREE_NOTES:
        native.sprites[n].image = white(native.image(n))
    native.sprites[FREE_MARK].image = M.hued(native.image(FREE_MARK), 30 / 360)
    window, name = (native.sprites[n] for n in (FREE_NOW[0], FREE_NOW[2]))
    window.image = home.panel((window.size[0], window.size[1] - FREE_LESS[0]), FREE_NOW[1])
    name.image = inked(native.image(FREE_NOW[2]))
    for a in A:
        for r in a.records:
            if r.what is window or r.what is name:
                r.keys[0] = r.moved(0, FREE_LESS[r.what is name]).keys[0]
            if r.what is window:
                r.keys[2] = [(r.start, 100)]
    for n in FREE_START:
        A[n].records = home.leaving('decide_free', FREE_SPLASH)
    informed(A[FREE_TEXT])
    return finished(native, before)


# SAVE & LOAD (container 196) and the menu of STATISTICS (307): a column of buttons. EMPRESS made both alike
@dataclass
class Column:
    """main, text, back: animations: the screen, what a choice does, her backdrop; rows: {callback of a button's light: of the button};
    first, pitch: the first button's place and how far apart they are; card, light, inside: sprites of the button and its light, where the button is
    in the light's picture; by: from a light to its button, words: the names on the buttons; notes: what a choice does; gone: her flourishes on the
    buttons; more: other callbacks of the screen, which move down with the rest."""
    sprites: int
    main: int
    text: int
    back: int
    title: tuple
    buttons: tuple                                      # the PS2's
    hints: tuple
    rows: dict
    first: tuple
    pitch: int
    card: int
    light: int
    inside: tuple
    by: tuple
    words: tuple
    notes: tuple
    gone: tuple
    more: dict = field(default_factory=dict)


DOWN = 10                                               # how much lower than hers all of it is
SAVE = Column(70, 3, 2, 0, ('SAVE', '& LOAD'), (50, 49), (51, 52, None), {1: 2, 3: 4, 5: 6, 7: 8}, (227, 165), 56, 19, 9, (26, 11), (11, 33),
              (39, 41, 43, 46), (22, 23, 24, 25, 26, 29), (15, 16, 27), {9: (0, DOWN)})
RECORDS_MENU = Column(63, 3, 2, 0, ('STATISTICS',), (52, 51), (48, 53, None), {1: 2, 3: 4}, (486, 204), 84, 17, 9, None, (-6, -1), (34, 36), (32, 33),
                      (14, 15, 19, 20, 38))
RECORDS_WIDE = 262
SAVE_STATE, SAVE_STATES = 4, {36: AMBER, 38: (70, 70, 70)}               # the animation with ON and OFF; their boxes
RECORDS_NAME, RECORDS_NAMES, RECORDS_HEAD = (4, 48, 0), {23: 'MUSIC RECORDS', 25: 'STATISTICS'}, 11    # the large name beside the buttons, which moves; the frame alone


def column(home, native, look):
    A, S_, which = native.animations, native.sprites, numbered(native)
    main, card = A[look.main], S_[look.card].size
    records = {which(r)[1]: r for r in main.records if r.kind == CALLBACK}
    kept = []
    x, y = look.inside or ((S_[look.light].size[0] - card[0]) // 2, (S_[look.light].size[1] - card[1]) // 2)
    for n, (a, b) in enumerate(look.rows.items()):
        for number, by in (a, look.by or (0, 0)), (b, (0, 0)):
            at = look.first[0] - by[0], look.first[1] + look.pitch * n - by[1]
            r = records[number]
            kept.append(replace(r, keys=[[(t, *at, z) for t, *_, z in r.keys[0]], *r.keys[1:]]))
    kept += [records[n].moved(*by) for n, by in look.more.items()]
    main.records = [home.pill(native, *look.buttons), *hinted(home, native, (look.hints,)), *still_there(kept, main.length), *home.flower(), *home.ground(look.title)]
    main.length = LONG
    A[look.back].records = []
    S_[look.card].image = home.card(card)
    M.see_through(native, (look.card,), (look.card + 1,))
    S_[look.light].image = home.light(S_[look.light].size, (x, y, x + card[0], y + card[1]))
    home.words(native, *look.words)
    for n in look.notes:
        S_[n].image = white(native.image(n))
    gone = {('S', n) for n in look.gone}
    for a in A:
        a.records = [r for r in a.records if which(r) not in gone]
    informed(A[look.text])


def save_and_load(native, arts):
    if len(native.animations) != 24 or len(native.sprites) != SAVE.sprites:
        raise ValueError('unknown container 196')
    before = begun(native, arts)
    column(arts.home(), native, SAVE)
    state = native.animations[SAVE_STATE]               # the callback only says where it begins
    state.records = [r.moved(0, DOWN) for r in state.records]
    for n, colour in SAVE_STATES.items():
        native.sprites[n].image = outline(native.sprites[n].size, colour)
    return finished(native, before)


def records_menu(native, arts):
    if len(native.animations) != 17 or len(native.sprites) != RECORDS_MENU.sprites:
        raise ValueError('unknown container 307')
    before, home = begun(native, arts), arts.home()
    column(home, native, RECORDS_MENU)
    for n, word in RECORDS_NAMES.items():
        native.sprites[n].image = R.shrunk(home.large(word), (RECORDS_WIDE, native.sprites[n].size[1]))
        blank(native, n + 1)
    n, *by = RECORDS_NAME
    native.animations[n].records = [r.moved(*by) for r in native.animations[n].records]
    head = native.animations[RECORDS_HEAD]
    head.records, head.length = home.ground(RECORDS_MENU.title, hints=False, info=False), LONG
    return finished(native, before)


# STATISTICS (container 306) and MUSIC RECORDS (305): pages that the game writes all over, so the arcade's frame is a picture behind them
PAGE_WINDOW = -40, 50, 680, 470
STATISTICS_BACK, STATISTICS_NOTE = 0, (13, 432, 626, 462)
STATISTICS_GONE = (*range(264, 267), *range(310, 314), *range(340, 345), 370, 371)
STATISTICS_NAMES, STATISTICS_BY = 8, (66, -15)          # the animation with the name of what is counted, beside a wider title now
STATISTICS_RING = 5, 6, 263                             # the judgements' ring, its shade and its button in greys: some of them are as dark blue as her edges (own_colours)
DATA = (48, 46, 52), (24, 22, 28)                       # the colours of its windows, above and below
RECORDS_BACK, RECORDS_TOP, RECORDS_GONE = 0, 22, (15, 26, 67, 68, 95, 96, 127, 128)
RECORDS_HINTS, RECORDS_LINES, RECORDS_DOWN = 38, (88, 89, 141), 4
RECORDS_STRIP, RECORDS_TRACK = 225, 6                   # behind the hints; of the scroll marker
SCORE_DATA, SCORE_BAND = (6, 2, 74, 9), 13              # the arcade's lettering for such a window


def shading(size, above, below):
    from PIL import Image
    down = Image.linear_gradient('L').resize(size)
    return Image.composite(Image.new('RGBA', size, (*below, 255)), Image.new('RGBA', size, (*above, 255)), down)


def statistics(native, arts):
    import sirius_home
    import sirius_traces
    if len(native.sprites) != 454:
        raise ValueError('unknown container 306')
    before, home = begun(native, arts), arts.home()
    page = home.page(('STATISTICS',), PAGE_WINDOW, (native, 341, 340))
    page = sirius_home.panels(page, shading((64, 64), *DATA), sirius_traces.PANELS, sirius_traces.ROW)
    left, top, right, bottom = STATISTICS_NOTE
    page.alpha_composite(bar((right - left, bottom - top), (52, 50, 56), 6), (left, top))
    page.alpha_composite(bar((right - left - 2, bottom - top - 2), (0, 0, 0), 5), (left + 1, top + 1))
    native.sprites[STATISTICS_BACK].image, native.sprites[STATISTICS_BACK].alone = page, True
    names = native.animations[STATISTICS_NAMES]
    names.records = [r.moved(*STATISTICS_BY) if r.kind == CALLBACK else r for r in names.records]
    blank(native, *STATISTICS_GONE)
    kept_hers(native, *STATISTICS_RING)
    sirius_home.statistics(native, None, M)
    return finished(native, before)


def music_records(native, arts):
    import sirius_home
    S_ = native.sprites
    if len(S_) != 226 or len(native.animations) != 44:
        raise ValueError('unknown container 305')
    before, score = begun(native, arts), arts('expert').image('ex_score_waku').crop(SCORE_DATA)
    plain = arts('mlist').image('listb').crop((120, 2, 121, 30))
    home = arts.home()
    page = home.page(('RECORDS',), PAGE_WINDOW, (native, 96, 95))
    S_[RECORDS_BACK].image, S_[RECORDS_BACK].alone = page, True
    S_[RECORDS_TOP].image = page.crop((0, 0, *S_[RECORDS_TOP].size))
    _, high = S_[RECORDS_STRIP].size
    S_[RECORDS_STRIP].image = strip((0, 0, 640, high))
    for r in (r for a in native.animations for r in a.records if r.what is S_[RECORDS_STRIP]):
        r.pivot = 320, high // 2
    S_[RECORDS_TRACK].image = track(S_[RECORDS_TRACK].size)
    lit = shading((1, 28), GOLD, AMBER)
    sirius_home.list_rows(native, plain, lit)
    window = home.panel(S_[sirius_home.SCORES].size, SCORE_BAND)
    window.paste((0, 0, 0, 255), (10, 2), score.convert('L').point(lambda v: 255 - min(255, v * 2)))
    S_[sirius_home.SCORES].image = window
    hints = native.animations[RECORDS_HINTS]
    lines = {id(S_[n]) for n in RECORDS_LINES}
    hints.records = [r.moved(0, RECORDS_DOWN) if r.kind == ANIMATION or id(r.what) in lines else r for r in hints.records]
    blank(native, *RECORDS_GONE)
    sirius_home.without_rivals(native)
    return finished(native, before)


# The course editor: container 296
EDITOR_HEAD, EDITOR_PLATES, EDITOR_WINDOW, EDITOR_FOOT = 19, (21, 22, 23, 24), (-40, 60, 680, 404), 392
EDITOR_NAME, EDITOR_DIALOG, EDITOR_BELOW, EDITOR_GONE = 20, 1, 13, (0, 27, 216, 217, 218, 267)       # below the dialog: rows down to the screen's foot
EDITOR_BUTTON, EDITOR_LIGHT, EDITOR_WORDS, EDITOR_ROWS = 221, 23, (288, 290, 300), {219: False, 220: True}      # a row and the chosen one
CARD_HEAD = 24, 20                                      # rows of that banner's bars: there, and here
EDITOR_LIST = 3                                         # the animation behind all others: the five rows
EDITOR_CHOICES = 26, 27, 28                             # the animations with the buttons
EDITOR_COURSE = 3                                       # the card with the course's name


def course_editor(native, arts):
    S_, A = native.sprites, native.animations
    if len(S_) != 344 or len(A) != 58:
        raise ValueError('unknown container 296')
    before, which = begun(native, arts), numbered(native)
    rows = arts('mlist')
    for n, chosen in EDITOR_ROWS.items():
        S_[n].image = tab(rows, S_[n].size, 'left')
        if chosen:
            S_[n].image.alpha_composite(beside(sliced(rows.image('ca_waku'), S_[n].size, 14), 'left'))
    arts.plates([A[n] for n in EDITOR_PLATES])
    home = arts.home()
    S_[EDITOR_COURSE].image = home.name_card(S_[EDITOR_COURSE].size)
    S_[EDITOR_BUTTON].image = home.card(S_[EDITOR_BUTTON].size)
    M.see_through(native, (EDITOR_COURSE, EDITOR_BUTTON), (EDITOR_COURSE + 1, EDITOR_BUTTON + 1))
    (w, h), (W, H) = S_[EDITOR_BUTTON].size, S_[EDITOR_LIGHT].size
    S_[EDITOR_LIGHT].image = home.light((W, H), ((W - w) // 2, (H - h) // 2, (W + w) // 2, (H + h) // 2))
    home.words(native, *EDITOR_WORDS)
    for r in (r for n in EDITOR_CHOICES for r in A[n].records if which(r)[0] == 'S' and which(r)[1] in {n + k for n in EDITOR_WORDS for k in (0, 1)}):
        r.pivot, r.keys[0] = tuple(v // 2 for v in r.what.size), [(t, w // 2, h // 2, 0) for t, *_ in r.keys[0]]
    name = M.centred(home.titles.written('ORIGINAL', 'COURSE SETTING'), S_[EDITOR_NAME].size)
    S_[EDITOR_NAME].image, S_[EDITOR_NAME + 1].image = resort_customize.on_black(name), resort_customize.on_black(name)
    S_[EDITOR_DIALOG].image = dialog(S_[EDITOR_DIALOG].size, EDITOR_BELOW, *home.question)
    page = home.page(('ORIGINAL', 'COURSE SETTING'), EDITOR_WINDOW, (native, 270, 269))
    head = A[EDITOR_HEAD]
    hints = hinted(home, native, ((272, 273, None),), at=(52, 78), pale=True)
    over = [r for r in head.records if which(r) == ('S', 341)]
    top, low = Sprite(page.crop((0, 0, 640, 72))), Sprite(page.crop((0, EDITOR_FOOT, 640, EDITOR_WINDOW[3])))
    head.records = [*over, *hints, M.still(top, 0, 0, 6, LONG, M.NORMAL, fade(6)), M.still(low, 0, EDITOR_FOOT, 6, LONG, M.NORMAL, fade(6)), *home.foot(EDITOR_WINDOW[3])]
    head.length = LONG
    top, foot = EDITOR_WINDOW[1], EDITOR_FOOT
    A[EDITOR_LIST].records.append(M.still(Sprite(strip((0, top, 640, foot))), 0, top, 0, A[EDITOR_LIST].length, M.NORMAL, fade(0)))
    blank(native, *EDITOR_GONE)
    return finished(native, before)


def name_card(card, size):
    """The banner of a player's course with room for the large letters of the name."""
    from PIL import Image
    above, head = CARD_HEAD
    out = Image.new('RGBA', size)
    out.paste(card.crop((0, 0, card.width, above)).resize((size[0], head), Image.LANCZOS))
    out.paste(sliced(card.crop((0, above, card.width, card.height)), (size[0], size[1] - head), 20), (0, head))
    return out


def dialog(size, below, line, glow):
    """The ground of a question over a screen: black between two lines, some light from below; and so many black rows below it."""
    from PIL import Image, ImageDraw
    out = Image.new('RGBA', (size[0], size[1] + below), (0, 0, 0, 255))
    out.paste(shading(size, (0, 0, 0), glow), (0, 0))
    draw = ImageDraw.Draw(out)
    for y in 0, size[1] - 3:
        draw.rectangle((0, y, size[0], y + 2), fill=(*line, 255))
    return out


# The rankings: container 194's pages with a password, whole pictures; container 451, the best of each course, as the arcade shows them
RANKING_CLASS, RANKING_SCORE = range(2), range(2, 8)
RANKING_HEAD, RANKING_FOOT = (0, 0, 300, 84), (400, 412)                # of the arcade's page: its name, and where its address begins, which goes
RANKING_LINE, RANKING_LINE_AT = (150, 425, 490, 450), (150, 430)        # EMPRESS's line about START
BEST_BACK, BEST_TOP, BEST_PLAYERS, BEST_MARKS = 0, 3, 250, {5: '1st', 7: '2nd', 9: '3rd', 11: '4th', 13: '5th'}
BEST_COURSES, BEST_ORIGINAL = (33, 27, 39, 19, 29, 37, 25, 23, 41, 35), 31
BEST_NAMES = {21: 'sco_t00', 17: 'sco_t99', BEST_ORIGINAL: 'sco_or', **{n: 'sco_t%02d' % (k + 1) for n, k in zip(BEST_COURSES, R.EXPERTS)}}
BEST_DIFFICULTIES = {235: 'dif_another', 237: 'dif_normal', 239: 'dif_hyper'}
BEST_LETTERS, BEST_NAME, BEST_HEAD = range(47, 169, 2), (0, 0, 19), (2, 0, -26)        # animations of the name and of what is above it now: by how much they move
BEST_STYLES = {233: 'dp_bumon', 241: 'sp_bumon'}
BEST_SIGNS = (3, 271, 'play_style', (433, 58), (530, 36)), (1, 272, 'difficulty', (552, 58), (616, 56))        # animation, its sign, the arcade's, where that is, where the word's corner is
BEST_TOP_AT, BEST_MARK = 20, 55                         # where the arcade's band is in the bar; a mark's height


def pair(image):
    """A picture for the game's way to draw one: what is added to the screen, and the shape that is taken away from it first."""
    from PIL import Image
    alpha = image.getchannel('A')
    return resort_customize.on_black(image), Image.merge('RGBA', [alpha] * 3 + [Image.new('L', image.size, 255)])


def ranking_pages(native, arts, page, score):
    """Both pages with EMPRESS's line about START."""
    for numbers, picture_ in (RANKING_CLASS, page), (RANKING_SCORE, score):
        for n in numbers:
            line = native.image(n).crop(RANKING_LINE).convert('L').point(lambda v: max(0, min(255, (170 - v) * 2)))
            native.sprites[n].image, native.sprites[n].alone = picture_.copy(), True
            native.sprites[n].image.paste((255, 255, 255, 255), RANKING_LINE_AT, line)
    recoloured(native, arts.colours)


def rankings(native, arts):
    from PIL import Image, ImageFilter
    if len(native.sprites) != 9:
        raise ValueError('unknown container 194')
    art = arts('regist_confirm')
    page = art.image('danpass')
    alpha = Image.new('L', page.size)
    top, full = RANKING_FOOT
    for y in range(top, page.height):
        alpha.paste(min(255, 255 * (y - top) // (full - top)), (0, y, page.width, y + 1))
    page.paste((0, 0, 0, 255), (0, 0), alpha)
    score = page.copy()                                 # the arcade's other page is of people in little; its name on this one
    soft = Image.new('L', RANKING_HEAD[2:])
    soft.paste(255, (0, 0, RANKING_HEAD[2] - 40, RANKING_HEAD[3] - 8))
    score.paste(art.image('expassb1').crop(RANKING_HEAD), (0, 0), soft.filter(ImageFilter.GaussianBlur(6)))
    ranking_pages(native, arts, page, score)


def best_of_courses(native, arts):
    from PIL import Image
    S_, A = native.sprites, native.animations
    if len(S_) != 274 or len(A) != 8:
        raise ValueError('unknown container 451')
    before, art = begun(native, arts), arts('hiscore')
    S_[BEST_BACK].image, S_[BEST_BACK].alone = art.image('bg'), True
    top = art.image('waku')
    band = Image.new('RGBA', (top.width, BEST_TOP_AT + top.height))
    band.paste(top, (0, BEST_TOP_AT))
    S_[BEST_TOP].image = band
    marks = {n: art.image(name) for n, name in BEST_MARKS.items()}
    marks = {n: i.resize((round(i.width * BEST_MARK / i.height), BEST_MARK), Image.LANCZOS) for n, i in marks.items()}
    for n, image in {**marks, BEST_PLAYERS: art.image('top_player'), **{n: art.image(name) for n, name in BEST_NAMES.items()}}.items():
        S_[n].image, S_[n + 1].image = pair(image)
    for n, name in BEST_DIFFICULTIES.items():
        S_[n].image, S_[n + 1].image = pair(art.image(name))
    for n, name in BEST_STYLES.items():
        S_[n].image, S_[n + 1].image = pair(art.image(name))
    for a, sign, name, at, corner in BEST_SIGNS:
        S_[sign].image = art.image(name)
        for r in A[a].records:
            x, y = at if r.what is S_[sign] else corner
            _, was, high, _ = r.keys[0][-1]
            r.keys[0] = [(t, x + left - was, y + top - high, z) for t, left, top, z in r.keys[0]]
    arts.home().words(native, *BEST_LETTERS)
    for (n, *by), those in (BEST_NAME, None), (BEST_HEAD, {id(S_[BEST_PLAYERS]), id(S_[BEST_PLAYERS + 1])}):
        A[n].records = [r.moved(*by) if those is None or id(r.what) in those else r for r in A[n].records]
    return finished(native, before)


# The first setup: container 309, on the ground of the arcade's name entry; the controllers (22 to 24) stay as EMPRESS draws them
SETUP_BACKS, SETUP_TITLES = (0, 1), {88: ('NAME', 'ENTRY'), 90: ('CONTROLLER', 'SETUP'), 92: ('SCREEN', 'SETTING')}
SETUP_PANEL, SETUP_HEART = 10, (270, 303, 288, 322)     # EMPRESS's sign in a corner of the panels
SETUP_HINT, SETUP_FLIGHT, SETUP_SIGNS, SETUP_STAR = 220, 37, (0, *range(82, 88)), 52                # her butterfly and turning letters on the way into the game; her stars
SETUP_VIEWS = {19: ('single', 320), 20: ('wide', 439)}  # the two ways to play: a play frame, the middle of its movie


def first_setup(native, arts):
    from PIL import Image
    S_, A = native.sprites, native.animations
    if len(S_) != 249 or len(A) != 91:
        raise ValueError('unknown container 309')
    before, frames, title = begun(native, arts), play_frames(arts), title_picture(arts)
    for n, (name, middle) in SETUP_VIEWS.items():
        scene = Image.new('RGBA', title.size, (0, 0, 0, 255))
        scene.paste(title, (middle - 320, 0))
        S_[n].image = Image.alpha_composite(scene, frames[name]).resize(S_[n].size, Image.LANCZOS)
    art = arts('name', ('wave_bottom', 'blue_ring'))
    ground = art.image('name_bg')
    for n in SETUP_BACKS:
        S_[n].image, S_[n].alone = ground, True
    panel_ = native.image(SETUP_PANEL)
    left, top, right, bottom = SETUP_HEART
    panel_.paste(panel_.crop((left - 1, top, left, bottom)).resize((right - left, bottom - top)), (left, top))
    S_[SETUP_PANEL].image = panel_
    S_[SETUP_HINT].image = R.shrunk(art.image('turn_de'), S_[SETUP_HINT].size)
    flight = art.animation('game_start')
    A[SETUP_FLIGHT].records = [replace(r, end=min(r.end, A[SETUP_FLIGHT].length)) for r in flight.records]
    for n in SETUP_SIGNS:
        A[n].records = []
    blank(native, SETUP_STAR)
    home = arts.home()
    for n, words in SETUP_TITLES.items():
        S_[n].image, S_[n + 1].image = pair(home.starred(*words))
        for r in (r for a in A for r in a.records if r.kind == SPRITE and (r.what is S_[n] or r.what is S_[n + 1])):
            r.pivot, r.keys[1] = (0, 0), []
            r.keys[0] = [(t, x - r.keys[0][-1][1] + TITLE_AT[0], TITLE_AT[1], z) for t, x, _, z in r.keys[0]]
    return finished(native, before)


# OPTIONS: container 193
OPTIONS_BACK, OPTIONS_FRAMES, OPTIONS_TITLES, OPTIONS_TEXT = 3, (109, 129), 108, 120
OPTIONS_WINDOW, OPTIONS_BAR = (-40, 50, 680, 419), (0, 418, 640, 448)     # the game itself says where the text on the bar is
OPTIONS_CORNER = 154, 155, 160, 161, 274, 275, 276, 284, 285
OPTIONS_TOP, OPTIONS_LOW, OPTIONS_WHOLE = 42, 74, (1, 2, 3, 4)          # the ends of the frame; whole play frames
OPTIONS_HINTS, OPTIONS_LABEL, OPTIONS_LEFT = 119, (100, 167), 48        # the lines about the buttons; the sign beside them, which goes; how far left they come
OPTIONS_HEADINGS = {84: ('VIBRATION', 'SETTINGS'), 86: ('CONTROLLER', 'SETUP'), 88: ('DISPLAY', 'SETTINGS'), 90: ('MOVIE', 'SETTINGS'), 92: ('EXTRA', 'SETTINGS'),
                    94: ('SOUND', 'SETTINGS'), 96: ('GAME', 'LEVEL'), 98: ('OPTIONS',)}
OPTIONS_TAB, OPTIONS_LIGHT, OPTIONS_CHOSEN = 54, 45, (-28, 207, 244, 263)      # the chosen one's place
OPTIONS_TOGETHER = {'page': (*OPTIONS_LABEL, 41, 42, 45, 54, 55, 74, 98, 99, 127, 164, 165, 166, 280, 281, 298, 315, 321, 322, 323, 326, 327, 328, 330, 336, 339, 364, 372),
                    'rows': (*range(56, 62), *range(77, 84), 277, 278)}         # what it shows at the same time
OPTIONS_MOVIE, OPTIONS_TORN, OPTIONS_TITLE, OPTIONS_SMALL = 13, 15, 14, 33
MOVIE_AT, SMALL_MARK = (200, 25, 440, 265), (64, 68, 134, 112)
KEYS_AT = 9, 22, 23                                     # the option window's keys: alone, and one for each side


def options_screen(native, arts):
    import resort_select
    import sirius_home
    import sirius_rest
    from PIL import Image
    S_, A = native.sprites, native.animations
    if len(A) != 214 and len(S_) < 376:
        raise ValueError('unknown container 193')
    before = begun(native, arts)
    frames, title = play_frames(arts), title_picture(arts)
    keys = option_keys(arts)
    rows = arts('mlist')
    for n in sirius_rest.PAD_BUTTONS:
        S_[n].image = hers(native, n)
    S_[OPTIONS_TAB].image = tab(rows, S_[OPTIONS_TAB].size, 'left')
    tab_light(native, OPTIONS_LIGHT, rows, OPTIONS_CHOSEN, 'left')
    sirius_home.framed_previews(native, frames)
    S_[sirius_home.KEY_CONFIG].image = sirius_home.nine_lanes(S_[sirius_home.KEY_CONFIG].image)
    for n in OPTIONS_WHOLE:                             # over the page, which would show between the lanes
        S_[n].image = Image.alpha_composite(Image.new('RGBA', S_[n].size, (0, 0, 0, 255)), S_[n].image)
    home, which = arts.home(), numbered(native)
    S_[OPTIONS_MOVIE].image = S_[OPTIONS_TITLE].image = title.crop(MOVIE_AT)
    S_[OPTIONS_TORN].image = sirius_home.torn(S_[OPTIONS_TITLE].image)
    small = Image.alpha_composite(title, frames['single']).resize(S_[OPTIONS_SMALL].size, Image.LANCZOS)
    mark = native.image(OPTIONS_SMALL).crop(SMALL_MARK).convert('RGB')
    orange = Image.eval(mark.convert('HSV').getchannel('S'), lambda v: 255 * (v > 120))
    small.paste(mark, SMALL_MARK[:2], orange)
    S_[OPTIONS_SMALL].image = small
    for n, image in zip(KEYS_AT, keys):
        S_[n].image = fitted(image, S_[n].size)

    A[OPTIONS_BACK].records, A[OPTIONS_BACK].length = home.ground(None, OPTIONS_WINDOW, hints=False, info=False, without=('wave_bottom',)), LONG
    S_[OPTIONS_TOP].image = home.top(S_[OPTIONS_TOP].size[1])
    low = OPTIONS_BAR
    S_[OPTIONS_LOW].image = strip(low)
    pill, foot = home.pill(native, 275, 274), home.foot(low[3])
    for n in OPTIONS_FRAMES:
        a = A[n]
        a.records = still_there([r for r in a.records if which(r) not in {('S', k) for k in OPTIONS_CORNER}], a.length)
        for r in a.records:
            if r.what is S_[OPTIONS_LOW]:
                r.pivot, r.keys[0] = (0, 0), [(6, 0, low[1] + 40, 0), (24, 0, low[1], 0)]
        a.records, a.length = [pill, *a.records, *foot], LONG
    for n, word in OPTIONS_HEADINGS.items():
        S_[n].image, S_[n + 1].image = home.printed(*word)
    for r in A[OPTIONS_TITLES].records:                 # EMPRESS ends at 91 %
        r.keys[1] = [(6, 100, 0, 0), (14, 100, 100, 0)]
    informed(A[OPTIONS_TEXT], y=(low[1] + low[3]) // 2)
    for r in A[OPTIONS_HINTS].records:
        r.keys[0] = [(t, x - OPTIONS_LEFT, y, z) for t, x, y, z in r.keys[0]]
    blank(native, *OPTIONS_LABEL)
    resort_select.together(native, drawn([pill, *foot, *A[OPTIONS_BACK].records]), 'page')
    for name, sprites in OPTIONS_TOGETHER.items():
        resort_select.together(native, [S_[n] for n in sprites], name)
    return finished(native, before)


def play_frames(arts):
    """The arcade's play frame in all its widths, windows and all, as MEGAMIX has it."""
    import older_frames
    import sirius_home
    return sirius_home.frames_of(older_frames.txp2([arts.read('gmframe0')], arts.key), arts.key)


def title_picture(arts):
    """The arcade's title without what it says about coins."""
    return picture(arts('title'), 'logo_taiki', 240, arts.coins)


def option_keys(arts):
    """The option window's keys alone, with the bar of the left side and with that of the right one."""
    from PIL import Image
    art = arts('opt_select')
    keys = art.image('op_cw')
    keys = keys.crop(keys.getbbox())
    out = [keys]
    for name in 'op_w1', 'op_w2':
        bar_ = art.image(name)
        bar_ = bar_.crop((0, 0, bar_.width, 20))
        side = Image.new('RGBA', (bar_.width, 20 + keys.height), (0, 0, 0, 255))
        side.alpha_composite(bar_)
        side.alpha_composite(keys, ((bar_.width - keys.width) // 2, 20))
        out.append(side)
    return out


def fitted(image, size):
    """An image as large as it goes in the middle of a size, on black."""
    from PIL import Image
    out = Image.new('RGBA', size, (0, 0, 0, 255))
    image = R.shrunk(image, size)
    out.alpha_composite(image, ((size[0] - image.width) // 2, (size[1] - image.height) // 2))
    return out


def letters_only(native, arts):
    """A container of EMPRESS's lettering and small windows: her colours alone change."""
    recoloured(native, arts.colours)


# CUSTOMIZE: container 453. What it offers is resort_customize.py's
CUSTOMIZE_BACK, CUSTOMIZE_COMES, CUSTOMIZE_STAYS = 10, 81, 69           # her header coming in, and there, begun anew every ten frames
CUSTOMIZE_WINDOW, CUSTOMIZE_BAR = (-40, 62, 680, 412), (0, 411, 640, 441)
CUSTOMIZE_GONE = 44, 45, 46, 47, 48, 56, 57, 58, 124, 168, 626, 627, 628, 629
CUSTOMIZE_UNKNOWN = 111, 157                            # the question marks
CUSTOMIZE_LABELS = {**dict.fromkeys((606, 607, *range(618, 624)), 2), **dict.fromkeys(range(610, 616), 1)}      # the names, small and large: how much lower, off the pictures over them
CUSTOMIZE_CELL, CUSTOMIZE_TALLER = 51, 3                # the light round a picture with its name
CUSTOMIZE_LINES, CUSTOMIZE_WORDS = (606, 607), 114      # the names below the plates, in two lines there; how wide a plate is
CUSTOMIZE_PAGE = 8, 49, 52, 123, 125, 135, 161, 610, 612, 613, 614, 615                # what it shows at the same time, whatever is chosen
CUSTOMIZE_SIGNS, CUSTOMIZE_LARGE = ((54, 33), (114, 25)), (173, 480)      # sizes: a choice's little picture and its kind; the picture of the chosen one
CUSTOMIZE_NUMBERS = range(172, 604)
CUSTOMIZE_TAB, CUSTOMIZE_SHORT, CUSTOMIZE_LIGHT, CUSTOMIZE_CHOSEN, OPEN_FROM = 52, 53, 49, (286, 176, 640, 226), 271


def lowered(image, by):
    from PIL import Image
    out = Image.new('RGBA', (image.width, image.height + by))
    out.paste(image, (0, by))
    return out


def taller(image, by):
    """A frame with its middle row so many times more."""
    from PIL import Image
    middle, out = image.height // 2, Image.new('RGBA', (image.width, image.height + by))
    out.paste(image.crop((0, middle, image.width, middle + 1)).resize((image.width, by)), (0, middle))
    out.paste(image.crop((0, 0, image.width, middle)), (0, 0))
    out.paste(image.crop((0, middle, *image.size)), (0, middle + by))
    return out


def one_line(image, width):
    """Lettering of two lines as one, no wider than that."""
    from PIL import Image
    image, middle = image.convert('RGBA'), image.height // 2
    lines = [line.crop(line.getbbox()) for line in (image.crop((0, 0, image.width, middle)), image.crop((0, middle, *image.size)))]
    out = Image.new('RGBA', (lines[0].width + image.height // 2 + lines[1].width, max(line.height for line in lines)))
    out.paste(lines[0], (0, 0))
    out.paste(lines[1], (out.width - lines[1].width, 0))
    return out.resize((min(width, out.width), out.height), Image.LANCZOS)


def customize(native, arts):
    import resort_select
    from PIL import Image
    S_, A = native.sprites, native.animations
    if (len(S_), len(A)) != resort_customize.FIRST:
        raise ValueError('unknown container 453')
    before = begun(native, arts)
    for n in resort_customize.CHOICES:                  # their colours are the choices'
        native.palettes[n] = lambda colours: colours
    rows = arts('mlist')
    S_[CUSTOMIZE_TAB].image = tab(rows, S_[CUSTOMIZE_TAB].size, 'right')
    S_[CUSTOMIZE_SHORT].image = Image.new('RGBA', S_[CUSTOMIZE_SHORT].size)
    S_[CUSTOMIZE_SHORT].image.paste(S_[CUSTOMIZE_TAB].image.crop((OPEN_FROM, 0, *S_[CUSTOMIZE_TAB].size)), (OPEN_FROM, 0))
    tab_light(native, CUSTOMIZE_LIGHT, rows, CUSTOMIZE_CHOSEN, 'right')
    if arts.offers:
        arts.offered(native)
    home = arts.home()
    A[CUSTOMIZE_BACK].records, A[CUSTOMIZE_BACK].length = home.ground(None, CUSTOMIZE_WINDOW, hints=False, info=False, without=('wave_bottom',)), LONG
    low, name = CUSTOMIZE_BAR, Sprite(home.starred('CUSTOMIZE'))
    top, bar_, pill, foot = Sprite(home.top(63)), Sprite(strip(low)), home.pill(native, 170, 169), home.foot(low[3])
    for number, start in (CUSTOMIZE_COMES, 6), (CUSTOMIZE_STAYS, 0):
        comes = fade(start) if start else ()
        shown_ = [M.still(sprite, x, y, start, LONG, M.NORMAL if start else 0, comes) for sprite, x, y in ((name, *home.title_at), (top, 0, 0), (bar_, *low[:2]))]
        A[number].records = [pill if start else replace(pill, start=0, blend=0, keys=[*pill.keys[:2], [], []]), *shown_, *foot[start > 0:]]
        A[number].length = LONG
    few = home.few_sheets([*A[CUSTOMIZE_BACK].records[:-1], *A[CUSTOMIZE_COMES].records])      # the last is what turns behind it
    blank(native, *CUSTOMIZE_GONE)
    for n in CUSTOMIZE_LINES:
        S_[n].image = one_line(native.image(n), CUSTOMIZE_WORDS)
    for n, by in CUSTOMIZE_LABELS.items():
        S_[n].image = lowered(S_[n].image or native.image(n), by)
    S_[CUSTOMIZE_CELL].image = taller(native.image(CUSTOMIZE_CELL).convert('RGBA'), CUSTOMIZE_TALLER)
    for n in CUSTOMIZE_UNKNOWN:
        S_[n].image = M.bluer(native.image(n).convert('RGBA'), arts.colours)
    resort_select.together(native, [*drawn([pill, *foot, *A[CUSTOMIZE_STAYS].records, *A[CUSTOMIZE_BACK].records]), *(S_[n] for n in CUSTOMIZE_PAGE)], 'page')
    resort_select.together(native, [s for s in S_ if (s.image.size if s.image else s.size) in CUSTOMIZE_SIGNS], 'signs')
    resort_select.together(native, [S_[n] for n in CUSTOMIZE_NUMBERS], 'numbers')
    for s in S_[resort_customize.FIRST[0]:]:
        s.alone = s.alone or s.image.size == CUSTOMIZE_LARGE
    return {**finished(native, before), 'high': 512, **few}


RECORD_COURSES, CREST = (25, 18, 31, 12, 20, 29, 16, 14, 33, 27), 1    # of 312: the names in the courses' order, each with its shape after it; her gem


def new_records(native, arts):
    before = begun(native, arts)
    if len(native.sprites) < 100:
        raise ValueError('unknown container 312')
    for n, image in zip(RECORD_COURSES, arts.home().course_names()):
        native.sprites[n].image = fitted(image.crop(image.getbbox()), native.sprites[n].size)
    blank(native, CREST, *(n + 1 for n in RECORD_COURSES))
    finished(native, before)


TRAINING_STARS, TRAINING_WINGS, TRAINING_GEM, TRAINING_BACK, TRAINING_LISTS, TRAINING_TITLE = (48, 49), (48, 49, 50, 51), 17, 0, (15, 16), (286, 287)   # animations; sprites: beside her title, a window's, the lists' frames, the title and its shape


def training(native, arts):
    from PIL import Image, ImageFilter
    before, S = begun(native, arts), native.sprites
    stars, wings = ({id(o[n]) for n in numbers} for o, numbers in ((native.animations, TRAINING_STARS), (S, TRAINING_WINGS)))
    for a in native.animations:
        a.records = [r for r in a.records if id(r.what) not in stars | wings]
    gem = hers(native, TRAINING_GEM)
    S[TRAINING_GEM].image = M.hued(sirius_traces.cleared(gem, (4, 4, gem.width - 4, gem.height - 4), 3), R.ORANGE / 360)
    size = S[TRAINING_TITLE[0]].size
    title, rim = Image.new('RGBA', size), Image.new('RGBA', size)
    word = arts.titles.written('TRAINING', height=13)
    title.paste(word, ((size[0] - word.width) // 2, 2))
    rim.putalpha(title.getchannel('A').filter(ImageFilter.MaxFilter(3)))
    rim.alpha_composite(title)
    for n, image in zip(TRAINING_TITLE, pair(rim)):
        S[n].image = image
    for n in TRAINING_LISTS:
        S[n].image = M.hued(hers(native, n), R.ORANGE / 360)
    S[TRAINING_BACK].image = arts.home().decided()
    finished(native, before)


FILES = 'mode', 'title', 'mlist', 'expert', 'common', 'opt_select', 'name', 'hiscore', 'regist_confirm', 'gmframe0', *resort_customize.FILES
BUILD = {193: options_screen, 194: rankings, 195: letters_only, 196: save_and_load, 197: free, 294: training, 296: course_editor, 305: music_records, 306: statistics,
         307: records_menu, 309: first_setup, 312: new_records, 450: letters_only, 451: best_of_courses, 453: customize}
