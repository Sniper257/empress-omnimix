"""EMPRESS's screens in the look of the Resort Anthem arcade, its animations as they are (afp_native.py); resort_menus.py builds them
with song select."""
import afp_native
import sirius_menus as M
from native_anim import ANIMATION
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
