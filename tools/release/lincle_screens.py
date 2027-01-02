"""EMPRESS's screens in the look of the Lincle arcade, as resort_screens.py, whose makers it uses with this arcade's names."""
from functools import cached_property, partial

import afp_native
import lincle_courses
import lincle_credits
import lincle_play
import lincle_select
import resort_ending
import resort_letters
import resort_screens as R
import resort_timing
import sirius_menus as M
import sirius_screens as S
from native_anim import ANIMATION, CALLBACK, SPRITE, Animation, Sprite
from resort_screens import alone, endless, shown, trimmed

TEAL = 176                                              # its hue
TITLE = dict(halved=('lens_f',), smooth=('bg00',), login='logo_taiki', back=('bg00', 'bg01'),
             without=('txt_e_amu', 'coin', 'start', 'paseli_on', 'paseli_off', 'm_paseli', 'm_ketai', 'm_e_amu', 'event_mark', 'event_mark_open',
                      *('event_mark_p%d' % n for n in range(2, 7))))
STYLE_UP = -18                                          # the window for the style: over both lines of the text
LEAVES = 60                                             # frames
WORDS, COUNTED = (10, 11, 39), 107                       # the result's animations; frames
RESULT_HALVED = 'light_orange', 'orangeball', 'lostball', 'yellowball2'
RESULTS = [n.replace('goli', 'expert') for n in R.RESULT]
OPTIONS = {'EX_HARD': ('EXHARD', 2)}                     # START's window: that this arcade has and the older ones have not
GAME_OVER = dict(halved=('lens_f', 'big_ring', 'chara', 'chara_back'), smooth=('bg', 'bg_circle'))

# of a stage in EXPERT or CLASS, by what is left of the gauge: all that this arcade puts behind a result
WHOLE = {10 + k: ('result_gaugelevel%d' % (k + 1), 'bg00') for k in range(6)}

# Mode select: container 459. The ovals, the names on them and the light round the chosen one are the runtime's (select_badges.c, mode_ovals),
# by these animations after EMPRESS's: the light as it comes and goes; the ovals of the first and the second three, dark, lit and lit in halves; all
# names, lit and dark; then the big name of STEP UP, the signs, and the light and the two ovals as a mode is decided
MODE_ARCADE = {'STANDARD': 'standard', 'EXPERT': 'expert', 'DANI': 'class', 'FREE': 'free', 'PARTY': 'stepup'}
LISTED_AS = {'DANI': 'dani'}
SAYS = {'SAVE&LOAD': 'SAVE LOAD'}
RING_FROM = 60                                          # select_in stands still from here on
IDLE_FROM = 68                                          # m_change: all that flashes is over
STYLE_PICTURES = 25, 26, 82, *range(180, 204), *range(230, 236)          # PLAY STYLE's, which is always drawn, if not seen
NAME_MIDDLE, TEXT_AT, TEXT_SIZE = (320, 296), (122, 357), (397, 68)
HINT = 'button', 'button_d', 'shiro_decide'             # the arcade's white key; the PS2's signs stand there
SIGNS_AT = 320, 341
NAME_IN = S.NAME_AT[0] + 24, S.NAME_AT[1]               # the big name's middle in the game's window for it, which begins 24 px further left than EMPRESS's: these are wider
RINGS = {'mode': ('mode_sel_bg', 20), 'music': ('music_sel_bg', 20)}         # the movie, the second at which it stands
SAID = {99: 'co_ex', 133: 'co_dan', 90: 'co_tuto', 127: 'co_stan7k'}
FIRST_LINE = {123: ('co_beg1', 0), 124: ('co_free1', 113)}       # without what they say of the number of songs: from this column on


def pill(arts, native, circle, cross):
    """OK and EXIT with the PS2's buttons in one row on black, as high as Resort Anthem's."""
    import resort_home
    parts = [resort_home.seen(i) for word, sign, low in (('OK', circle, True), ('EXIT', cross, False))
             for i in (arts.home().letters.plain(word, resort_home.SIGN), resort_home.hers(native, sign), resort_home.pad(low))]
    out = resort_home.bar((sum(i.width + 4 for i in parts) + 14, resort_home.PILL[1]))
    x = 7
    for n, image in enumerate(parts):
        out.alpha_composite(image, (x, (out.height - image.height) // 2))
        x += image.width + (10 if n == 2 else 4)
    return out


# The courses of EXPERT as the launcher has them (courses_lincle.h), in the letters that the arcade has for the names of players' own
COURSES = 'VOCAL', 'CHARGE', 'LINCLE', 'DIVA', 'BEMANI', 'ELECTRO', 'DRUM&BASS', 'SELECTION', 'DEVIL', 'KINGDOM'
OTHER_LETTERS = '-$.&!?#*'


class CourseLetters:
    """small: white, 12 x 22 each; the large ones orange, 19 x 46."""
    def __init__(self, art, small=True):
        self.art, self.name = art, ('co_ori%d' if small else 'asc_ori%d')

    def written(self, word):
        from PIL import Image
        images = []
        for c in word:
            image = self.art.image(self.name % (ord(c) - 65 if c.isalpha() else 26 + int(c) if c.isdigit() else 36 + OTHER_LETTERS.index(c)))
            left, _, right, _ = image.getbbox()
            images.append(image.crop((left, 0, right, image.height)))
        out = Image.new('RGBA', (sum(i.width for i in images), images[0].height))
        x = 0
        for image in images:
            out.paste(image, (x, 0))
            x += image.width
        return out


class Arts(R.Arts):
    """Lincle's files, and what is its own in the screens that are made as Resort Anthem's."""
    key, coins, named, marks = 'lincle', TITLE['without'], '9 LINCLE', ((242, 146, 82), (6, 30, 38))

    def home(self):
        import lincle_home
        return lincle_home.Home(self)

    def warned(self):
        return self.home().behind.resize((640, 480), 1)

    def offered(self, native):
        import lincle_customize
        lincle_customize.offered(native, self)

    def plates(self, animations, *front):
        lincle_select.plates(self('common'), animations, *front)

    hue = TEAL

    @staticmethod
    def colours(colours):
        import resort_home
        return resort_home.own_colours(colours, TEAL)

    @cached_property
    def titles(self):
        import lincle_titles
        return lincle_titles.Titles()

    def rings(self, screen='mode'):
        """The arcade's movie of two turning rings behind its menus, standing: at half its size, or None."""
        return self.still(*RINGS[screen], (320, 240))


def ground(image):
    """Such a picture as the last thing of a screen: records."""
    return [M.still(Sprite(afp_native.dithered(image), alone=True), 0, 0, 0, S.LONG, zoom=((0, 200, 200),))] if image else []


def lines(image):
    """The one or two lines of a text, each as wide as it is: they part where the least is written."""
    import numpy as np
    image = image.crop(image.getbbox())
    written = np.asarray(image.getchannel('A')).astype(int).sum(1)
    if image.height < 32:
        return [image]
    third = image.height // 3
    cut = third + int(written[third:2 * third].argmin())
    halves = image.crop((0, 0, image.width, cut)), image.crop((0, cut, image.width, image.height))
    return [half.crop(half.getbbox()) for half in halves]


def centred(images, size):
    """Lines of text under each other in the middle of a picture."""
    from PIL import Image
    out, high = Image.new('RGBA', size), sum(i.height for i in images)
    y = max(0, (46 - high) // 2)
    for image in images:
        out.alpha_composite(image, ((size[0] - image.width) // 2, y))
        y += image.height
    return out


def decided_oval(art, shape):
    made, lit = art.animation('panel_decide', hold=False), Sprite(art.image('panel%d_on' % shape))
    for r in made.records:
        r.what = lit
    return made


def listed(art, names):
    """The names on the ovals, lit and dark, as list_change moves them: a dark one turns away in 20 frames, a lit one springs in."""
    def moving(name, first, last, stands):
        clip = art.animation('list_change', first=first, last=last, only=(name,))
        (record,), (_, x, y, _) = clip.records, clip.records[0].keys[0][stands]
        record = record.moved(160 - x, 90 - y)
        return lambda s: Animation([record.moved(0, 0, what=s, pivot=(s.image.width // 2, s.image.height // 2))], clip.length)
    lit, dark = moving('list_free_on', 40, None, -1), moving('list_standard_of', 0, 20, 0)
    return [(lit if n < len(names) // 2 else dark)(s) for n, s in enumerate(names)]


def drawn(animation):
    """Its pictures, those of the animations in it too."""
    return [s for r in animation.records for s in ([r.what] if r.kind == SPRITE else drawn(r.what) if r.kind == ANIMATION else [])]


def together(native, large, names, ovals, signs):
    """What mode select shows at the same time shares its sheets, of which the game sends the whole; of the names and texts it shows one."""
    import resort_select
    size = lambda s: s.image.size if s.image else s.size
    share = lambda sprites, name: resort_select.together(native, sprites, name)
    for kind, sprites, most in ('name', [*large], 4), ('text', [s for s in native.sprites if size(s) == TEXT_SIZE], 2):
        for n, s in enumerate(sprites):
            share([s], '%s %d' % (kind, n // most))
    share(names, 'list')
    share([*ovals, *drawn(native.animations[R.MODE_ANIMATIONS])], 'ovals')
    share(drawn(native.animations[S.MODE_BACK]), 'circles')
    share([signs, *(s for s in native.sprites if size(s) == (1, 1))], R.STAYS)
    share([native.sprites[n] for n in STYLE_PICTURES], 'style')
    share(native.sprites, 'seldom')
    for s in {id(s): s for a in native.animations for s in drawn(a) if s.alone is True}.values():
        s.alone = 'frame'


def mode(native, arts):
    import lincle_home
    import lincle_letters
    import resort_home
    art = arts('mode', ('waku_top_grd01', 'grd_bg'), full=('waku_top', 'waku_under'))
    A, before = native.animations, native.used()
    if len(A) != R.MODE_ANIMATIONS or len(native.sprites) != R.MODE_SPRITES:
        raise ValueError('unknown container 459')
    letters = lincle_letters.Letters(art)
    large = {w: Sprite(art.image('bn_' + MODE_ARCADE[w]) if w in MODE_ARCADE else letters.big(SAYS.get(w, w))) for w in S.WHEEL}
    names = [Sprite(art.image('list_%s_%s' % (LISTED_AS.get(w, MODE_ARCADE[w]), state)) if w in MODE_ARCADE else letters.listed(SAYS.get(w, w).replace(' ', '/'), state))
             for state in ('on', 'of') for w in S.WHEEL]
    signs = Sprite(pill(arts, native, *R.SIGNS[459]))
    number = {id(s): n for n, s in enumerate(native.sprites)}
    named = {n: w for w, n in zip(S.MODES, S.MODE_NAMES)}
    labels = {n + k for n in S.MODE_LABELS for k in (0, 1)} | set(S.TABS)
    middle = lambda s: (s.image.width // 2, s.image.height // 2)
    big = lambda w: alone(large[w], middle(large[w]), NAME_IN, 120)
    for a in A:
        there = {number.get(id(r.what)) for r in a.records if r.kind == SPRITE}
        word = next((named[n] for n in there if n in named), None)
        if word:
            a.records = big(word).records
        elif there & labels:
            a.records = []
    for n in (*S.MODE_LIST, *S.MODE_BIG[1:], S.MODE_ARROWS):
        A[n].records = []

    def name(clip):
        """The big name as it moves in this clip, by the game's callback."""
        made = art.animation(clip, only=('bn_standard',))
        for r in made.records:
            r.kind, r.what, r.pivot = CALLBACK, 0, NAME_IN
        return made.records
    turned = name('title_change')
    turned[0].end = max(turned[0].end, A[S.MODE_BIG[0]].length)
    A[S.MODE_BIG[0]].records = turned
    A[S.MODE_TEXT].records = [M.still(2, *TEXT_AT, start=6, end=A[S.MODE_TEXT].length, kind=CALLBACK, blend=M.NORMAL, alpha=((6, 100 << 8), (20, 100)))]
    come, idle = art.animation('mode_in', without=HINT, hold=False), art.animation('m_change', first=IDLE_FROM, without=HINT)
    for r in idle.records:
        if r.kind == SPRITE and not r.what.alone:
            r.what.alone = R.STAYS
    shown(A[S.MODE_MAIN], Animation([afp_native.looped(idle, come.length), *come.records], S.LONG))
    A[S.MODE_BACK].records, A[S.MODE_BACK].length = [afp_native.looped(art.animation('under_maru'))], S.LONG
    decided = art.animation('m_decide', without=HINT)
    shown(A[S.MODE_DECIDED], decided, name('title_decide'))
    for r in A[S.MODE_DECIDED].records:
        r.end += (LEAVES - decided.length) * (r.end > decided.length)
    A[S.MODE_DECIDED].length = LEAVES                   # meanwhile the screen goes to black (offdisc/select_badges.c, mode_ovals)
    ovals = [Sprite(art.image('panel%d_%s' % (n, state))) for state in ('of', 'on', 'on_o', 'on_y') for n in (1, 2)]
    A += [endless(art, 'select_in_stepup', RING_FROM), art.animation('select_out_stepup', hold=False),
          *(alone(s, middle(s), (160, 90)) for s in ovals), *listed(art, names), big('PARTY'),
          alone(signs, middle(signs), SIGNS_AT), art.animation('select_decide_stepup', hold=False), *(decided_oval(art, n) for n in (1, 2))]
    plates = [Animation() for _ in lincle_select.PLATES]
    arts.plates(plates)
    A += plates
    resort_home.play_style(native, arts.home(), lincle_home.ORANGE, None)
    for n in resort_home.STYLE_WINDOW:
        A[n].records = [r.moved(0, STYLE_UP) for r in A[n].records]
    trimmed(native, before)
    text = lambda n, *images: native.sprites.__setitem__(n, native.sprites[n]) or setattr(native.sprites[n], 'image', centred(images, TEXT_SIZE))
    for n, own in SAID.items():
        text(n, art.image(own))
    for n, (own, left) in FIRST_LINE.items():
        line = art.image(own).crop((left, 0, 397, 23))
        text(n, line.crop(line.getbbox()))
    for n in R.MODE_OWN_TEXTS:
        text(n, *lines(resort_letters.plain(native.image(n))))
    native.sprites.insert(R.MODE_SPRITES, Sprite(centred([art.image('co_stepup')], TEXT_SIZE)))
    together(native, large.values(), names, ovals, signs)


def title(native, arts):
    """After START the arcade fades the screen as it is (10063110)."""
    R.title(native, arts, **TITLE)
    for a in (native.animations[n] for n in S.LOGIN):
        a.records, a.length = [lincle_select.black(0, LEAVES), *(r.moved(0, 0, end=min(r.end, LEAVES + 1)) for r in a.records if r.start <= LEAVES)], LEAVES


def result(native, arts, plates=partial(resort_timing.plates, where=resort_timing.LINCLE)):
    """CLEAR, FAILED and FULL COMBO go as the count ends (1005ff3f)."""
    R.result(native, arts, halved=RESULT_HALVED, clips=RESULTS, plates=plates)
    for a in (native.animations[n] for n in WORDS):
        a.records, a.length = [r.moved(0, 0, end=min(r.end, COUNTED + 1)) for r in a.records if r.start <= COUNTED], COUNTED
    R.record_lines(native, arts('result', RESULT_HALVED), [*R.RECORD_LINES, 'ec_exhcle'])


BUILD = {3: title, 459: mode, 297: partial(R.options, there=OPTIONS, howto='tutorial'), 2: result, 308: partial(R.game_over, **GAME_OVER),
         192: partial(resort_ending.how_to_play, file='tutorial', clip='howto', halved=('lens_f',), without=()),
         **{n: R.whole(name) for n, name in WHOLE.items()}, **lincle_play.BUILD, **lincle_select.BUILD, **lincle_courses.BUILD, **lincle_credits.BUILD}


def builders(home=True):
    """{container: what changes it}; home: of the PS2 game, else of OMNIMIX"""
    import lincle_home
    made = {**lincle_home.BUILD, **BUILD}
    return made if home else R.in_omnimix(made, lincle_select, lincle_play)


def more(originals, arts, page, home=True):
    import lincle_gallery
    import lincle_play
    import resort_messages
    import resort_names
    shared = ('messages', lambda: resort_messages.made(originals, arts, page)), ('names', lambda: resort_names.made(arts, originals, {'lincle': '19th'}))
    return shared if not home else (*shared, ('results of ACCURACY MODE', lambda: R.accurate_result(originals, arts, result)), ('gallery', lambda: lincle_gallery.made(originals, arts)), ('FULL COMBOs', lambda: dict(lincle_play.combos(originals, arts))),
                                    ('other song selects', lambda: lincle_select.others(originals[303], arts)))
