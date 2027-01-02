"""EMPRESS's song select and the screen after the choice as the Lincle arcade's, by resort_select.py: the wheel's bars (container 0), the
screen (303), what the game puts into both (302). The runtime draws the difficulty panel (offdisc/select_badges.c, lincle_panel)."""
from functools import partial

import resort_screens as R
import resort_select as W
import sirius_menus as M
from lincle_menus import KANJI, kanji
from native_anim import CALLBACK, SPRITE, Native, Sprite

MARKER, ARROW = (17, 22), 20                          # the wheel's marker as the game has it, the arcade's in its middle
SOFT = 'de_ling01', 'de_ling02', 'de_light', 'de_dot_bg'
EVEN = 'decide_bg',
FROM, THERE, FADED = 122, 80, 120                       # frames from which the frame and the print behind it go round; all of the frame is there
PLATES = 'player_1p', None, 'player_1p_2p', 'player_dp' # one player's, both, 2P alone (at the left as well), DOUBLE
NAME_AT = {'player_1p': (175, 434), 'player_2p': (544, 434), 'player_1p_2p': (183, 434), 'player_dp': (175, 434)}
SIGNS_AT = 297, 17                                      # beside the screen's name, above DOUBLE Play and EXTRA STAGE: with two players there is no room between the plates
# under INFORMATION, where the arcade has nothing in this version: its own lines for that place, which its files still have, without the keys of its cabinet
LINES_AT, LINES_APART, EDGE = (36, 80), 22, 3
KEY_ENDS, KEY_ROOM = 29, 38                             # the columns of the cabinet's key in the line for SELECT, and those for the word in its place
SAYS, CYAN = (100, 166), (40, 236, 255)                 # the columns that are not black with a white edge; the other line's colour there
TRACK, TRACK_FROM = (611, 61), 20
# the runtime's: the corner of the panel's clips, the first frame out of sight, which says that all begins; then the arcade's mark of the
# chosen difficulty, an animation after EMPRESS's
PANEL, PANEL_BEGINS = 96, -640
QPRO = 94                                               # the player's figure
ROAD, STEPUP_FILE = 95, '303party0.if'                  # STEP UP's road behind it all
# the texts: right ends, tops, where they come from, when they come, in how many frames
TEXTS = (293, 140, -10, 0, 21), (293, 159, -10, 5, 16), (293, 202, -10, 10, 11)
DIGITS_FROM, LOW, HIGH, NUMBER = 21, (156, 222), (214, 222), (224, 212)
AFTER = (152, 186, 65, 15), (189, 214, 65, 10), (231, 267, 65, 5)
FADE = 30
RIBBONS_COME, LEVELS = (16, 30), 60                  # OMNIMIX's panel opens; the pictures of levels among panel_pictures
NAMES = 'normal', 'hyper', 'another'
PLAYERS = 'd_player01', 'd_player02'                    # its program asks for decide_player02, which its file has not: one who plays alone there reads 01
CARD_BAR = 2, 57


def marker(arts):
    return M.centred(arts('common').image('_lane_light'), MARKER)


def wheel(native, arts, four=False):
    W.wheel(native, arts, marker, four)
    native.sprites[W.EX_HARD].image = arts('mlist').image('so_exhclear')
    native.sprites[ARROW].image = arts('common').image('_lane_yaji')


def black(start, frames):
    """What covers the screen in so many frames."""
    from PIL import Image
    shade = Sprite(Image.new('RGBA', (16, 16), (0, 0, 0, 255)))
    return M.still(shade, 320, 240, start, start + frames + 1, M.NORMAL, ((start, 100 << 8), (start + frames - 1, 100)), ((start, 4000, 3000),), pivot=(8, 8))


def into_black(a):
    """A chosen song's clip ends in white; then the arcade fades to black (10053620)."""
    for r in a.records:
        r.end += FADE * (r.end > a.length)
    a.records.insert(0, black(a.length, FADE))
    a.length += FADE


def told(arts, native, key=None):
    """START's line, and with the sprite of EMPRESS's line about it SELECT's, in the same colours."""
    from PIL import Image, ImageFilter, ImageOps
    art = arts('mselect')
    lines = [art.image('setsumei2a')]
    if key:
        old, letters = art.image('b_vefx'), native.image(key).convert('L').crop(R.KEY_LETTERS)
        high = old.height
        letters = letters.crop(letters.point(lambda v: 255 * (v > 60)).getbbox()).resize((KEY_ROOM - 4, high - 4), Image.LANCZOS)
        word, line = Image.new('L', (KEY_ROOM, high)), Image.new('RGBA', (KEY_ROOM + old.width - KEY_ENDS, high))
        word.paste(letters.point(lambda v: min(255, v * 3 // 2)), (2, 2))
        line.paste((0, 0, 0, 255), (0, 0), word.filter(ImageFilter.MaxFilter(EDGE)))
        line.paste((255, 255, 255, 255), (0, 0), word)
        for left, right, lit in (KEY_ENDS, SAYS[0], False), (*SAYS, True), (SAYS[1], old.width, False):
            *rgb, clear = old.crop((left, 0, right, high)).split()
            rgb = [c.point(lambda v, full=full: v * full // 255) for c, full in zip(rgb, CYAN)] if lit else [*map(ImageOps.invert, rgb)]
            line.paste(Image.merge('RGBA', [*rgb, clear]), (KEY_ROOM + left - KEY_ENDS, 0))
        lines.append(line)
    return [M.still(Sprite(line, alone=R.STAYS), LINES_AT[0], LINES_AT[1] + n * LINES_APART, start=TRACK_FROM, end=R.S.LONG) for n, line in enumerate(lines)]


def plates(art, animations, *front):
    """The players' plates at the foot, with the names as the game writes them."""
    for own, clip in zip(animations, PLATES):
        names = sorted((r for r in own.records if r.kind == CALLBACK), key=lambda r: r.keys[0][0][1])
        clips = [clip] if clip else ['player_1p', 'player_2p']
        made = [art.animation(c) for c in clips]
        for a in made:
            for r in a.records:
                r.what.alone = R.STAYS
        R.shown(own, R.Animation([r for a in made for r in a.records], made[0].length),
                [*front, *(M.still(r.what, *NAME_AT[c], start=80, end=made[0].length + 1, pivot=(1, 1), kind=CALLBACK) for r, c in zip(names, clips))])


def texts(native, art):
    """The song's and the folder's texts, where the arcade has them."""
    A = native.animations

    def come(number, x, y, dx, t, frames):
        r = M.still(number, x, y, start=t, end=61, kind=CALLBACK, blend=M.NORMAL, alpha=((t, 100 << 8), (t + frames, 100)))
        r.keys[0] = [(t, x + dx, y, 0), (t + frames, x, y, 0)]
        return r
    digits = lambda first, at, pitch: [M.still(M.LOOK_OWN + first + k, at[0] + pitch * k, at[1], start=DIGITS_FROM, end=61, kind=CALLBACK, blend=M.NORMAL, alpha=((DIGITS_FROM, 100),)) for k in range(3)]
    shown = lambda n, records: R.shown(A[n], R.Animation(length=60), records)
    word, dash = (R.named(art, art.animation('bpm'), (name,)) for name in ('bpm', 'bpm_kara'))
    for r in (*word, *dash):
        r.end = 61
    shown(W.BPM, [*digits(2, HIGH, W.BPM_PITCH), *word])
    shown(W.BPMS, [*digits(2, LOW, W.BPM_PITCH), *digits(5, HIGH, W.BPM_PITCH), *dash, *word])
    shown(W.NUMBER, digits(26, NUMBER, W.PITCH))
    folder = art.animation('category_change')
    for n, name in enumerate(('ss_playdata', 'ss_lv_aaa')):
        for r in R.named(art, folder, (name,)):
            width = r.what.image.width
            r.keys[0] = [(t, x + width - r.pivot[0], y - r.pivot[1], z) for t, x, y, z in r.keys[0]]
            r.kind, r.what, r.pivot = CALLBACK, W.LEFT + n, (0, 0)
    shown(W.FOLDER, folder.records)
    own = [r for r in A[W.SONG].records if r.kind == CALLBACK and r.what == 41]
    shown(W.SONG, [*own, *(come(W.LEFT + 2 + k, *text) for k, text in enumerate(TEXTS))])


def panel_pictures(art):
    """What the runtime draws: the levels in white, then as the chosen one of each difficulty; the names lit and dark, the black ANOTHER's with
    them; BEGINNER's three signs, the charge notes' mark; what stands for a folder's level; on STEP UP's rows: played, cleared."""
    levels = lambda form: [art.image(form % k) for k in W.LEVELS]
    lit, dark = ([art.image('%s_%s' % (n, state)) for n in NAMES] for state in ('on', 'of'))
    black = lambda images: [*images, M.shaded(images[-1].convert('LA').convert('RGBA'), .6)]
    return [*levels('n_w%02d'), *levels('n_n%02d'), *levels('n_h%02d'), *levels('n_a%02d'), *map(M.blackened, levels('n_a%02d')), *black(lit), *black(dark),
            *(kanji(art, n) for n in KANJI), art.image('list_cn'), *(art.image('n_' + n) for n in NAMES), *(art.image('su_' + n) for n in ('failed', 'clear'))]


def screen(native, arts, kind='', four=False):
    """Container 303; kind: 'ex' on the EXTRA STAGE that the event gives, 'stepup' in STEP UP, whose road comes with its frame; four: OMNIMIX's,
    with four difficulties."""
    import lincle_menus as look
    from lincle_screens import pill
    A, S = native.animations, native.sprites
    if len(S) != M.FIRST_NEW:
        raise ValueError('unknown container 303')
    before, nested = native.used(), [a for a in A if id(a) in W.shown_in(native)]
    signs, lines = Sprite(pill(arts, native, *W.SIGNS), alone=R.STAYS), told(arts, native, W.SELECT_LINE)
    arts.plates([A[n] for n in W.PLATES], M.still(signs, *SIGNS_AT, start=TRACK_FROM, end=R.S.LONG, pivot=tuple(v // 2 for v in signs.image.size)), *lines)
    track = Sprite(arts('common').image('_mselect_line'), alone=R.STAYS)
    art = arts('mselect', SOFT, EVEN)
    frame = R.endless(art, 'music_in_under' + ('_ex' if kind == 'ex' else ''), FROM, lambda a: R.stand_in(art, a, {'stage_extra': W.STAGE}),
                      begin=THERE if kind == 'stepup' else 0)
    ground = [M.still(ROAD, 0, 0, 0, R.S.LONG, kind=CALLBACK)] if kind == 'stepup' else R.endless(art, 'music_bg', FADED).records
    after = W.decided(art, 'stage_decideex', AFTER, PLAYERS[:1])
    for a in after.values():
        into_black(a)
    players = [Sprite(art.image(n), alone='after the choice') for n in PLAYERS]
    art = arts('mlist')
    if four:
        begins, chooses = (W.four_bar(art, look.panel_at, names, RIBBONS_COME[0], zoom=((RIBBONS_COME[0], 100, 0), (RIBBONS_COME[1], 100, 100))) for names in (look.BEGINS, W.FOUR))
    else:
        drawn = M.still(PANEL, 0, 0, 0, R.S.LONG, kind=CALLBACK)
        drawn.keys[0] = [(0, PANEL_BEGINS, 0, 0), (1, 0, 0, 0)]
        begins = chooses = [drawn, *R.endless(art, 'diff_base', 120).records] if kind != 'stepup' else []   # the arcade's list there has none (10023da0)
    for n in W.MAINS:
        rows = [r for r in A[n].records if r.kind == CALLBACK and r.what in W.WHEEL]
        for r in rows:
            r.end = R.S.LONG
        R.shown(A[n], frame, [M.still(QPRO, 0, 0, 0, R.S.LONG, kind=CALLBACK), M.still(track, *TRACK, TRACK_FROM, R.S.LONG)])
        A[n].records += [*rows, *((begins if n == W.BEGINNER else chooses) if n in (6, 14, 15) else []), *ground]
    texts(native, art)
    for n in W.HINTS:
        A[n].records, A[n].length = [], 60
    W.chosen(native, after)
    A[M.UNDER].records = []
    W.emptied(native, before, nested)
    A.append(art.animation('select_diff'))
    for r in A[-1].records:
        r.what.alone = R.STAYS
    W.titled(native, art, '19th')
    pictures = panel_pictures(art)
    S += map(Sprite, [*map(look.small, pictures[:LEVELS]), *W.unseen(pictures[LEVELS:])] if four else pictures)
    if four:
        W.four_lit(native, look, art)
        S[M.DECIDE].image = look.decide(art)
    W.together(native, S[M.FIRST_NEW:], 'panel')
    S += players
    W.together(native, [S[n] for n in (W.GROUND, *W.WINDOW, *range(W.NUMBER_DIGITS, W.NUMBER_DIGITS + 10), *M.BUTTON_SPRITES)], R.STAYS)
    W.together(native, [r.what for n in (W.BPM, W.BPMS) for r in A[n].records if r.kind == SPRITE], R.STAYS)
    W.orange(native)


def shown_in_both(native, arts, four=None):
    W.shown_in_both(native, arts, (), CARD_BAR, four)


def in_omnimix(native, arts):
    import lincle_menus
    shown_in_both(native, arts, lincle_menus)


def others(original, arts):
    """{file: bytes}: song select on the event's EXTRA STAGE and in STEP UP."""
    out = {}
    for name, kind in (W.EVENT_FILE, 'ex'), (STEPUP_FILE, 'stepup'):
        native = Native(original)
        screen(native, arts, kind)
        R.lighter(native)
        out[name] = native.packed()
    return out


BUILD = {0: wheel, 303: screen, 302: shown_in_both}
OMNIMIX = {0: partial(wheel, four=True), 303: partial(screen, four=True), 302: in_omnimix}
