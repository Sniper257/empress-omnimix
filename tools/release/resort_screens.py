"""EMPRESS's screens in the look of the Resort Anthem arcade, its animations as they are (afp_native.py); resort_menus.py builds them
with song select."""
import afp_native
import sirius_menus as M
from native_anim import ANIMATION, CALLBACK
from older_frames import Txp2
from sirius_screens import trimmed


class Art:
    """The pictures and clips of one of the arcade's files."""
    def __init__(self, data, halved=()):
        self.file = Txp2(data)
        self.clips, self.pictures = afp_native.Clips(self.file), afp_native.Pictures(self.file.r.textures, halved)

    def image(self, name):
        return self.pictures.textures[name].convert('RGBA').copy()

    def animation(self, clip, **part):
        return afp_native.animation(self.clips, self.pictures, clip, **part)


def shown(own, new, more=()):
    """EMPRESS's animation with the arcade's records, for as long as the longer one lasts."""
    own.records = [*more, *new.records]
    own.length = new.length


# Title: container 3's logo coming in and staying, for both discs and at both heights; the change to the next screen
LOGO_IN, LOGO, LOGIN, TITLE_BACKS = (3, 4, 5, 6), (8, 9, 10, 11), (1, 2), (7, 18)
PRESS_START, PRESS_START_ANIMATION = 56, 12
COINS = 'coin', 't_swipe_card', 't_insert_tokens', 't_insert_key', 't_insert_card', 'start', 'paseli_on', 'paseli_off', 'event_mark'
TITLE_BACK = 'title_bg', 'title_grd1'
START_AT = 218, 418                                     # the blinking line of the arcade's x_coin_brink


def title(native, arts):
    art = arts('title', ('lens_flare', 'login_flare', 'login_flare_orange', 'white_ring', 'title_bg', 'login_bg', 'wave_bottom'))
    if len(native.animations) != 25:
        raise ValueError('unknown container 3')
    before, A = native.used(), native.animations
    for numbers, clip in (LOGO_IN, 'logo_in'), (LOGO, 'logo_taiki'), (LOGIN, 'login'):
        made = art.animation(clip, without=COINS)
        for n in numbers:
            shown(A[n], made, [r for r in A[n].records if r.kind == ANIMATION and r.what is A[PRESS_START_ANIMATION]])
    back = art.animation('logo_taiki', only=TITLE_BACK)
    for n in TITLE_BACKS:
        shown(A[n], back)
    native.sprites[PRESS_START].image = M.centred(art.image('start'), native.sprites[PRESS_START].size)
    trimmed(native, before)


# Results: container 2's animations and the arcade's of the same names (sirius_screens.RESULT); the game's numbers and texts stay its
# callbacks, moved to where the arcade has them (CALLBACK_AT: number, side)
RESULT = ('1p_aa 1p_aaa 1p_abcdef 1p_local_win - 2p_aa 2p_aaa 2p_abcdef 2p_local_win - clear failed new_rec_1p new_rec_2p '
          'result_clearbg result_clearbg_1p result_clearbg_2p result_golibg result_golibg_1p result_golibg_2p '
          'result_failedbg result_failedbg_1p result_failedbg_2p result_golibg result_golibg_1p result_golibg_2p').split()


# what the game puts into them: the clips have a picture of each to show where
FILLED = 'rank_a', 'win', 'lose', *('re_diff_' + d for d in ('beginner', 'tutorial', 'normal', 'hyper', 'another'))
RESULT_SPRITES = {
    **{30 + i: 'rank_' + c for i, c in enumerate('abcdef')}, 43: 'lose', 44: 'win', **{117 + i: 'score%d' % i for i in range(10)},
    78: 'bonus11900', 79: 'bonus4620', 80: 'bonus19990', 81: 'bonus5730', 82: 'bonus3110', 99: 'score19990', 100: 'score11900', 101: 'score4620',
    102: 'score5730', 103: 'score3110', 110: 're_graph_max', **{111 + i: 're_graph_' + c for i, c in enumerate('abcdef')},
    **{128 + 2 * i + red: 'graph_%d%s' % (i, '_r' * red) for i in range(10) for red in (0, 1)}, 150: 'nr_ano', 152: 'nr_normal', 153: 'nr_hyper',
    197: 're_diff_beginner', 198: 're_diff_tutorial', 199: 're_diff_another', 201: 're_diff_normal', 202: 're_diff_hyper',
    206: 'graph_minus', 207: 'graph_minus_r', 208: 'graph_plus', 209: 'graph_plus_r'}


def pictured(native, art, names):
    """EMPRESS's sprites that her program shows, as the arcade has them."""
    for n, name in names.items():
        image, size = art.image(name), native.sprites[n].size
        if image.width > size[0] or image.height > size[1]:
            raise ValueError('%s is larger than sprite %d' % (name, n))
        native.sprites[n].image = image if image.size == size else M.centred(image, size)


def result(native, arts):
    art = arts('result', ('light_orange', 'orangeball', 'lostball', 'yellowball2', 'wave_bottom', 'red_wave_bottom', 'blue_wave_bottom'))
    if len(native.animations) != 39:
        raise ValueError('unknown container 2')
    before = native.used()
    for own, clip in zip(native.animations, RESULT):
        if clip != '-':
            shown(own, art.animation(clip, without=FILLED), [r for r in own.records if r.kind == CALLBACK])
    trimmed(native, before)
    pictured(native, art, RESULT_SPRITES)


# GAME OVER: container 308
GAME_OVER = 2


def game_over(native, arts):
    art = arts('gameover', ('lens_flare', 'white_ring', 'bg_bottom', 'bg_top', 'wave_top_white', 'wave_line', 'top_2wave', 'loca_bg'))
    if len(native.animations) != 14:
        raise ValueError('unknown container 308')
    before = native.used()
    shown(native.animations[GAME_OVER], art.animation('gameover'))
    trimmed(native, before)
