"""TUTORIAL SELECT (container 437) of Resort Anthem as a PS2 game, from the arcade's clips. EMPRESS has its first four lessons, one stage each."""
import resort_home
import resort_screens as R
import resort_select
import sirius_menus as M
from native_anim import CALLBACK, Sprite

MAIN, DECIDED, INFO, ARROWS = 5, 4, 6, 12
FROM, LONG = 120, R.S.LONG
SIGNS = 66, 65                                          # the PS2's buttons for OK and EXIT
TITLE, WORDS, HARD, NAME, PANEL = 11, 12, 0, 1, 2      # callbacks: a lesson's name and text, its difficulty; the player's name and plate, as 1P: TUTORIAL is for one
ROWS = 7, 8, 9                                          # .. and a row's light, name and card. What EMPRESS puts under them to cut them out is not needed
LARGE, SMALL, SAID = (39, 41, 38, 40), (48, 49, 50, 51), (11, 12, 13, 14)       # sprites, by lesson
LEVELS, LIGHT, CARDS, PLATES, CLEARED, POINTS = (8, 9), 21, (28, 29, 30, 31), (24, 22), 74, (69, 70)
STAGES = 92                                             # below it a text speaks of the arcade's two more songs
HARD_AT = 271, 316                                      # the middle of the difficulty
CARD, CARD_LEFT, UPPER = (251, 62), 45, 27              # a card, lower than the arcade's as EMPRESS's rows are 68 apart; what stays of its upper part
LIGHT_LEFT, NAME_LOWER = 28, 8
ARROW_AT, MARK = 358, 63                                 # MARK: the light on her scroll bar
PAGE = (*CARDS, *SMALL, *PLATES, *POINTS, *LEVELS, LIGHT, MARK)    # what it shows at the same time; the rest by lesson
TITLES = 272, 46


def on(size, image, at):
    from PIL import Image
    out = Image.new('RGBA', size)
    out.paste(image, at)
    return out


def lower(image, height):
    """The arcade's card without some of its empty middle."""
    from PIL import Image
    out = Image.new('RGBA', (image.width, height))
    out.paste(image.crop((0, 0, image.width, UPPER)), (0, 0))
    out.paste(image.crop((0, image.height - height + UPPER, image.width, image.height)), (0, UPPER))
    return out


def tutorial(native, arts):
    from PIL import Image
    A, S, before = native.animations, native.sprites, native.used()
    if len(A) != 13 or len(S) != 88:
        raise ValueError('unknown container 437')
    pill = arts.home().pill(native, *SIGNS, resort_home.BETWEEN)
    common = arts('common')
    line = common.animation('player', only=('_player_line',))
    plates = [common.image('_player0%d_panel' % (n + 1)) for n in range(2)]
    art = arts('tutorial', ('orange_waku', 'wave_bottom', 'de_bg', 'de_maru2'))
    kept = {r.what: r for r in A[MAIN].records if r.kind == CALLBACK}
    for n in ROWS:
        kept[n].end, kept[n].blend, kept[n].keys[2] = LONG, M.NORMAL, [(0, 100)]
    kept[ROWS[1]].keys[0] = [(t, x, y + NAME_LOWER, z) for t, x, y, z in kept[ROWS[1]].keys[0]]
    plate = [M.still(NAME, *R.NAMES_AT[0], 28, LONG, kind=CALLBACK, pivot=(1, 1)),
             M.still(PANEL, *R.PLATES_AT[0], 28, LONG, M.NORMAL, kind=CALLBACK, pivot=kept[PANEL].pivot)]
    ground = R.endless(art, 'tutorial_in', FROM, without=('panel', 'button', 'b_tutorial', 'b_tutorial_flash', 'tu_01'))
    hard = M.still(HARD, *HARD_AT, 40, LONG, M.NORMAL, alpha=((40, 100 << 8), (54, 100 | 100 << 8)), kind=CALLBACK, pivot=(49, 66))
    under = M.still(Sprite(Image.new('RGBA', (16, 16), (0, 0, 0, 255))), 320, 240, end=LONG, zoom=((0, 4000, 3000),), pivot=(8, 8))
    R.shown(A[MAIN], ground, [pill, *(kept[n] for n in ROWS), *plate, hard, *line.records])
    A[MAIN].records.append(under)
    R.shown(A[INFO], R.endless(art, 'tutorial_info', FROM, lambda a: R.stand_in(art, a, {'tub_01': TITLE, 'tu_exp_01': WORDS})))
    R.shown(A[DECIDED], R.stand_in(art, art.animation('tutorial_decide'), {'tub_01': TITLE}))
    for r in A[ARROWS].records:
        r.keys[0] = [(t, ARROW_AT, y, z) for t, _, y, z in r.keys[0]]
    R.trimmed(native, before)
    for k in range(4):
        S[LARGE[k]].image, S[SMALL[k]].image = on(TITLES, art.image('tub_0%d' % (k + 1)), (0, 0)), art.image('tu_0%d' % (k + 1))
        said = art.image('tu_exp_0%d' % (k + 1))
        said.paste((0, 0, 0, 0), (0, STAGES, *said.size))
        S[SAID[k]].image = said
    for n, k in zip(LEVELS, (1, 2)):
        S[n].image = art.image('tuto_info_diff%d' % k)
    card = lower(art.image('panel'), CARD[1])
    size = lambda n: native.sprites[n].size
    for n in CARDS:
        S[n].image = on(size(n), card, (CARD_LEFT, 0))
    glow = art.image('panel_waku')
    S[LIGHT].image = on(size(LIGHT), resort_home.sliced(glow, (glow.width, size(LIGHT)[1]), 22), (LIGHT_LEFT, 0))
    S[MARK].image = Image.new('RGBA', (1, 1))
    S[CLEARED].image = art.image('clear')
    for n, turn in zip(POINTS, (180, 0)):
        S[n].image = art.image('yaji').rotate(turn)
    for n, plate in zip(PLATES, plates):
        S[n].image = on(size(n), plate, ((size(n)[0] - plate.width + 1) // 2, (size(n)[1] - plate.height + 1) // 2))
    resort_select.together(native, [*resort_home.drawn([pill, under, *line.records]), *(S[n] for n in PAGE)], 'page')
    for k in range(4):
        resort_select.together(native, [S[LARGE[k]], S[SAID[k]]], 'lesson %d' % k)


BUILD = {437: tutorial}
