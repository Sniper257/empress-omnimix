"""The screens that only the home version has, of the Lincle arcade's parts: the frame of its class select, its two rings, the class select's
bars for buttons. What is on them, and where, is resort_home.py's."""
from functools import cached_property, partial

import lincle_letters
import lincle_screens
import lincle_select
import resort_home as H
import resort_screens as R
import resort_tutorial as T
import sirius_menus as M
import sirius_page
from native_anim import ANIMATION, CALLBACK, SHEET, SPRITE, Sprite
from sirius_screens import LONG

FRAME, FRAME_FROM = 'dan_in', 130                       # of dan_select; from here on it only goes round
TITLED = 'select', 'select_class', 'waku_top_kazari01'
OTHERS = ('dec_sp', 'dec_dp', 'dec_2p', 'txt_option', 'txt_option_flash', 'txt_dan', 'txt_i', 'txt_nin', 'txt_tei', 'dot_shitajiki', 'list_dot_bg',
          *('sel_bn_' + c + k for c in ('yellow', 'red', 'green', 'blue') for k in ('', '_line', '_line2')))
INFORMATION = 'waku_top_info', 'waku_top_info_yaji01', 'waku_top_info_yaji02', 'waku_top_kazari03'
MOVING = 'waku_top_grd02', 'waku_top_grd03', 'waku_top_f'
TITLE_AT, MARK = (34, 10), 'waku_top_kazari01'          # the title's corner; the small mark after it
DECIDED = 'dan_decide', ('txt_dan', 'txt_i', 'txt_nin', 'txt_tei', 'dan_decide_miniring', 'dec_sp', 'dec_dp', 'dec_2p', 'dn_syo', 'dn_dan')
DARK, TEAL, ORANGE, PALE = (6, 14, 18, 224), (111, 194, 194), (242, 146, 82), (190, 228, 226)
BOX = (((0, 0, 0),) * 2, ((214, 246, 255), (96, 196, 240)), ((150, 224, 250), (24, 150, 214)), ((96, 196, 240), (0, 120, 190)), ((0, 0, 0),) * 2, ((22, 30, 40), (10, 14, 20)))        # from its edge in
SMALL = 32                                              # rows: a bar's ends leave no room for a word below that
AT_ENDS = .42                                           # of a bar, at most
ENDS = 66, 100                                          # of the class select's bar: what stays at its left and right, its height being 58


def drawn_out(bar, size):
    """Such a bar at another size: its ends as they are for its height, narrower where a word would have no room between them."""
    from PIL import Image
    k = min(size[1] / bar.height, size[0] * AT_ENDS / sum(ENDS))
    widths = [round(e * k) for e in ENDS]
    left, right = (bar.crop(box).resize((w, size[1]), Image.LANCZOS) for box, w in (((0, 0, ENDS[0], bar.height), widths[0]), ((bar.width - ENDS[1], 0, *bar.size), widths[1])))
    out = Image.new('RGBA', size)
    out.paste(bar.crop((ENDS[0], 0, bar.width - ENDS[1], bar.height)).resize((size[0] - sum(widths), size[1]), Image.LANCZOS), (widths[0], 0))
    out.paste(left, (0, 0))
    out.paste(right, (size[0] - widths[1], 0))
    return out


class Home(H.Home):
    pale, title_at, question = True, TITLE_AT, (TEAL, (8, 36, 42))

    def __init__(self, arts):
        self.arts, self.titles = arts, arts.titles
        self.art = arts('dan_select', ('waku_top_grd01', 'grd_bg', 'waku_top_grd02', 'waku_top_grd03'), full=('waku_top', 'waku_under'))

    @cached_property
    def behind(self):
        """The rings, a little darker than on mode select: a page is read on them."""
        from PIL import Image
        image = self.arts.rings() or Image.new('RGBA', (320, 240), (74, 88, 94, 255))
        return Image.blend(image, Image.new('RGBA', image.size, (20, 44, 54, 255)), .45)

    def ground(self, title=None, window=H.WINDOW, hints=True, info=True, without=()):
        front, name = [], title and Sprite(self.titles.written(*title))
        if title:
            front.append(M.still(name, *TITLE_AT, H.TITLE_FROM, LONG, M.NORMAL, H.fade(H.TITLE_FROM)))
        frame = R.endless(self.art, FRAME, FRAME_FROM, begin=H.BEGIN, without=(*TITLED, *OTHERS, *(() if hints else INFORMATION), *without))
        if info:
            front.append(M.still(Sprite(H.bar((H.INFO[2] - H.INFO[0], H.INFO[3] - H.INFO[1]))), *H.INFO[:2], 6, LONG, M.NORMAL, H.fade(6)))
        if window:
            front.append(M.still(Sprite(self.window(window)), max(0, window[0]), window[1], 6, LONG, M.NORMAL, H.fade(6)))
        return front + frame.records + lincle_screens.ground(self.behind)

    @staticmethod
    def few_sheets(records):
        left = list(records)
        while left:
            r = left.pop()
            if r.kind == ANIMATION:
                left += r.what.records
            elif r.kind == SPRITE:
                r.what.alone = 'frame'
        return {'back': 2, 'high': SHEET[1]}

    def window(self, box):
        """A dark window with the frame's teal and orange lines round it."""
        from PIL import Image
        size = box[2] - box[0], box[3] - box[1]
        out = Image.new('RGBA', size)
        for by, colour, round_ in (0, (*TEAL, 255), 16), (3, (*ORANGE, 255), 13), (4, DARK, 12):
            inner = Image.new('RGBA', (size[0] - 2 * by, size[1] - 2 * by), colour)
            out.paste(inner, (by, by), H.rounded(inner.size, round_))
        return out.crop((max(0, -box[0]), 0, min(size[0], 640 - box[0]), size[1]))

    def rest(self):
        ground = self.behind.resize((640, 480), 1)
        return H.picture(self.art, FRAME, FRAME_FROM + 1, (*TITLED, *OTHERS, *INFORMATION, *MOVING[:2]), ground)

    def page(self, title, window, buttons):
        out = self.rest()
        out.alpha_composite(self.window(window), (max(0, window[0]), window[1]))
        out.alpha_composite(self.starred(*title), TITLE_AT)
        signs = lincle_screens.pill(self.arts, *buttons)
        out.alpha_composite(signs, self.ending(signs, H.PILL_AT))
        return out

    def foot(self, y):
        return [M.still(Sprite(self.rest().crop((0, y, 640, 480))), 0, y, 6, LONG, M.NORMAL, H.fade(6))]

    def starred(self, *title):
        from PIL import Image
        name, mark = self.titles.written(*title), self.art.image(MARK)
        out = Image.new('RGBA', (name.width + 6 + mark.width, name.height))
        out.paste(name)
        out.paste(mark, (name.width + 6, 10))
        return out

    @staticmethod
    def shape(printed, name, at):
        """The frame is pale: all of it goes where the letters are."""
        from PIL import Image
        out = Image.new('RGBA', printed.size, (0, 0, 0, 255))
        out.paste((255, 255, 255, 255), at, name.getchannel('A'))
        return out

    def flower(self):
        return []

    def heading(self, *words):
        return self.titles.written(*words, height=17)

    def pill(self, native, circle, cross, at=H.PILL_AT):
        signs = lincle_screens.pill(self.arts, native, circle, cross)
        return M.still(Sprite(signs), *self.ending(signs, at), H.TITLE_FROM, LONG, M.NORMAL, H.fade(H.TITLE_FROM))

    @staticmethod
    def ending(signs, at):
        """Where Resort Anthem's end, which are less wide."""
        return at[0] + H.PILL[0] - signs.width, at[1]

    def card(self, size, light=1.):
        """The class select's blue bar at another size; for more than one line, or a small one, a plain box in its colours."""
        from PIL import Image
        if size[0] < 3 * size[1] or size[1] < SMALL:
            out = Image.new('RGBA', size)
            for by, (above, below) in enumerate(BOX):
                inner = H.shading((size[0] - 2 * by, size[1] - 2 * by), above, below)
                out.paste(inner, (by, by), H.rounded(inner.size, max(2, 8 - by)))
            return M.shaded(out, light)
        return M.shaded(drawn_out(self.art.image('sel_bn_blue'), size), light)

    def name_card(self, size):
        return drawn_out(self.arts('expert').image('ori_panel'), size)

    def course_names(self):
        letters = lincle_screens.CourseLetters(self.arts('expert'))
        return [letters.written(name) for name in lincle_screens.COURSES]

    def decided(self):
        return self.arts('expert').image('decide_bg').resize((640, 480))

    def panel(self, size, band):
        """The arcade's box for a score: black, a pale bar above with an orange line."""
        from PIL import Image
        out = H.bar(size, (16, 18, 24), 4)
        for top, low, colour in (0, band, PALE), (band, band + 2, ORANGE), (size[1] - 2, size[1], ORANGE):
            line = Image.new('RGBA', (size[0], low - top), (*colour, 255))
            out.paste(line, (0, top), out.getchannel('A').crop((0, top, size[0], low)))
        return out

    def words(self, native, *numbers):
        """The bars are dark: EMPRESS's pale letters stay."""

    @cached_property
    def letters(self):
        return lincle_letters.Letters(self.arts('mode'))

    def large(self, word):
        return self.letters.big(word)

    def leaving(self, clip, length):
        """The arcade's rings as a class is chosen."""
        made = self.art.animation(DECIDED[0], without=DECIDED[1])
        return H.quicker(made, length)


# The rankings, on the ground of the arcade's own: container 194's pages with a password, and 451, the best of each course
RANKED = 'rank_in', 100, ('sco_hit_m', 'sco_exp_m', 'waku_top_txt1', 'waku_top_yellow', 'waku_top_info_yaji01', 'waku_top_info_yaji02', 'waku_top_kazari01', 'waku_top_kazari02')
RANKED_AT = 34, 24
PLACES = {5: 'asc_al_t1', 7: 'asc_al_t2', 9: 'asc_al_t3', 11: 'asc_al4', 13: 'asc_al5'}
PLACES_AT = 14, 94, 72                                  # the first one's corner, from one to the next
PLACE = 32                                              # so high, over EMPRESS's DJ
ONLY_STYLE = {21: 'SINGLE', 17: 'DOUBLE'}               # EMPRESS's two standard courses
DIFFICULTIES = {235: 'decide_another', 237: 'decide_normal', 239: 'decide_hyper'}
STYLES, STYLE_MOVES = {233: 'dec_dp', 241: 'dec_sp'}, ((3, 0, -6), (1, 0, 2))       # the course select's words; {animation: how it moves}


def ranked(arts):
    return H.picture(arts('ranking'), *RANKED)


def rankings(native, arts):
    pages = [ranked(arts) for _ in range(2)]
    for page, word in zip(pages, ('CLASS', 'INTERNET')):
        page.alpha_composite(arts.titles.written(word, 'RANKING'), RANKED_AT)
    H.ranking_pages(native, arts, *pages)


def best_of_courses(native, arts):
    from lincle_screens import COURSES, CourseLetters
    S, A = native.sprites, native.animations
    if len(S) != 274 or len(A) != 8:
        raise ValueError('unknown container 451')
    before, page = H.begun(native, arts), ranked(arts)
    S[H.BEST_BACK].image, S[H.BEST_BACK].alone = page, True
    S[H.BEST_TOP].image = page.crop((0, 0, *S[H.BEST_TOP].size))
    names = CourseLetters(arts('expert'))
    words = {**dict(zip(H.BEST_COURSES, COURSES)), **ONLY_STYLE, H.BEST_ORIGINAL: 'ORIGINAL'}
    marks = {n: sirius_page.added(arts('ranking').image(name)) for n, name in PLACES.items()}
    marks = {n: i.resize((round(i.width * PLACE / i.height), PLACE), 1) for n, i in marks.items()}
    for n, image in {**{n: names.written(word) for n, word in words.items()}, **marks, H.BEST_PLAYERS: arts.titles.written('TOP', 'PLAYERS', height=12)}.items():
        S[n].image, S[n + 1].image = H.pair(image)
    for k, n in enumerate(PLACES):                      # the game draws these without a hole: on what is behind them
        x, y = PLACES_AT[0], PLACES_AT[1] + k * PLACES_AT[2]
        S[n].image = page.crop((x, y, x + marks[n].width, y + PLACE))
        S[n].image.alpha_composite(marks[n])
    for n, name in DIFFICULTIES.items():
        S[n].image, S[n + 1].image = H.pair(M.centred(arts('expert').image(name), S[n].size))
    for n, name in STYLES.items():
        S[n].image, S[n + 1].image = H.pair(arts('expert').image(name))
    for n, *by in STYLE_MOVES:
        A[n].records = [r.moved(*by) for r in A[n].records if r.kind == CALLBACK]
    arts.home().words(native, *H.BEST_LETTERS)
    for (n, those), by in zip(((H.BEST_NAME[0], None), (H.BEST_HEAD[0], {id(S[H.BEST_PLAYERS]), id(S[H.BEST_PLAYERS + 1])})), ((20, 8), (20, -2))):        # beside the arcade's mark
        A[n].records = [r.moved(*by) if those is None or id(r.what) in those else r for r in A[n].records]
    return H.finished(native, before)



# TUTORIAL SELECT, container 437, which the arcade has not: EMPRESS's lessons and words in a window, her rows on the class select's bars
LESSON_WINDOW, LESSON_CARD, LESSON_LIGHT, LESSON_ARROWS = (20, 150, 322, 380), (300, 54), 8, 338
LESSON_SIGNS = 262                                      # where OK and EXIT begin: beside the plate
PLAYER_AT, PLAYER_IN = (80, 436), (84, 27)              # PLAYER 01 or 02 on the plate; where it is in the game's picture


def lessons_plate(native, arts):
    """The plate at the foot as class select's, which player's by the game's callback."""
    art, at = arts('common'), lincle_select.NAME_AT['player_1p']
    clip = art.animation('player_1p', without=('_player01',))
    for n, player in zip(T.PLATES, ('_player01', '_player02')):
        native.sprites[n].image = T.on(native.sprites[n].size, art.image(player), PLAYER_IN)
    for r in clip.records:
        r.end = LONG if r.end > clip.length else r.end
        r.what.alone = 'plate'
    return [M.still(T.NAME, *at, 80, LONG, kind=CALLBACK, pivot=(1, 1)), M.still(T.PANEL, *PLAYER_AT, 30, LONG, M.NORMAL, kind=CALLBACK, pivot=(124, 32)), *clip.records]


def lessons(native, arts):
    S, A = native.sprites, native.animations
    if len(A) != 13 or len(S) != 88:
        raise ValueError('unknown container 437')
    before, home = H.begun(native, arts), arts.home()
    kept = {r.what: r for r in A[T.MAIN].records if r.kind == CALLBACK and r.what in (*T.ROWS, T.HARD)}
    for r in kept.values():
        r.end = LONG
    light, name, card = (kept[n] for n in T.ROWS)
    for r in name, card:
        r.blend, r.keys[2] = M.NORMAL, [(0, 100)]
    signs = home.pill(native, *T.SIGNS, (LESSON_SIGNS, H.BETWEEN[1]))
    A[T.MAIN].records = [signs, light, name, kept[T.HARD], card, *lessons_plate(native, arts), *home.ground(('TUTORIAL', 'SELECT'), LESSON_WINDOW, hints=False, info=False)]
    A[T.MAIN].length = LONG
    title = M.still(T.TITLE, 320, 240, end=A[T.DECIDED].length, kind=CALLBACK, pivot=(136, 23))
    A[T.DECIDED].records = [title, *home.leaving(None, A[T.DECIDED].length)]
    H.trimmed(native, before)
    size = S[T.CARDS[0]].size
    bar = T.on(size, home.card(LESSON_CARD), tuple((a - b) // 2 for a, b in zip(size, LESSON_CARD)))
    for n in T.CARDS:
        S[n].image = bar
    wide, high = S[T.LIGHT].size
    inside = (wide - LESSON_CARD[0]) // 2, (high - LESSON_CARD[1]) // 2
    S[T.LIGHT].image = H.light((wide, high), (*inside, wide - inside[0], high - inside[1]), LESSON_LIGHT)
    native.image(T.MARK)
    S[T.MARK].image = S[T.MARK].image.point(lambda v: 0)
    for r in A[T.ARROWS].records:
        r.keys[0] = [(t, LESSON_ARROWS, y, z) for t, _, y, z in r.keys[0]]
    return {'back': 8}


# {container: {a word on a button (and what is taken off below it): where it stands in its own picture}}: between the bar's arrow and its blue
WITHIN = {296: {288: (3, 0, 81, 14), 290: (3, 0, 81, 14)}, 307: dict.fromkeys((34, 35), (14, 1, 146, 25))}


def within(number, native, arts):
    from PIL import Image
    made = H.BUILD[number](native, arts)
    for n, (left, top, right, low) in WITHIN[number].items():
        word = native.image(n).convert('RGBA')
        native.sprites[n].image = Image.new('RGBA', word.size, (0, 0, 0, 0 if word.getextrema()[3][0] < 255 else 255))
        native.sprites[n].image.paste(word.resize((right - left, low - top), Image.LANCZOS), (left, top))
    return made


BUILD = {n: H.BUILD[n] for n in (193, 195, 196, 197, 294, 296, 305, 306, 307, 309, 312, 450, 453)}
BUILD.update({194: rankings, **{n: partial(within, n) for n in WITHIN}, 437: lessons, 451: best_of_courses})
