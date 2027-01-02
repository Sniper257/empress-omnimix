"""What CUSTOMIZE (container 453) offers in Resort Anthem as a PS2 game after EMPRESS's own choices: the arcade's four play frames, the ten
lane covers, two explosions and two turntables that EMPRESS has not, and the names of the arcade's nine other loops of song select.
They follow EMPRESS's sprites and animations in the order of `offered`; Offer.sprites and Offer.animations say where each group begins.
Lincle's are made by the same (lincle_customize.py)."""
from itertools import accumulate
from typing import Callable, NamedTuple

import native_anim as N
import older_frames
import sirius_customize as sirius
import sirius_menus as M

FIRST = sirius.FIRST
CHOICES = sirius.CHOICES                                # the sheets with EMPRESS's choices, in their own colours
COVERS = 9, 22, 23, 38, 39, 40, 12, 27, 36, 37           # the last four in place of pictures that are not offered: the arcade's 14, 25, 34 and 35 (offdisc/custom_art.h)
EXPLOSIONS = {9: 'exp09_00', 10: 'exp10_12'}             # and the picture for their icons
TURNTABLES = 9, 10
MUSIC = 'dj_taka', 'led', 'dj_yoshitaka', None, 'mystic_moon', 'seiya_murai', 'wac', 'ryu', 'korsk'     # resort_sounds.choice(1) and on
CAPACITY_GATE = 'CAPACITY GATE'                         # no name of the staff's, in the same letters
NAMES = 146, 161                                        # 'Default' of the music and of the voices
NARRATORS = {162: 'MAKINO', 160: 'MC MASSIVE-G'}            # EMPRESS's navigators' plates (launcher/main.c, narrator_rows)
TENTH, EIGHTH, ONE, WORD = 138, 143, (6, 11), (5, 5, 109, 20)           # plates that say 10th style and 8th style, the 1 in one; the room for a name
PLAIN = 100                                             # a column of a plate without lettering
SKY = 130, 30, 298, 122                                 # of the arcade's sunset, behind a frame's icon


def empty(native):
    """EMPRESS's plate without a word."""
    out = native.image(TENTH).convert('RGBA')
    out.paste(out.crop((PLAIN, 0, PLAIN + 1, out.height)).resize((WORD[2] - WORD[0], out.height)), (WORD[0], 0))
    return out


def plate(native, name):
    """A name of the arcade's staff list, black on one of EMPRESS's plates."""
    import resort_home
    import resort_screens
    out, room = empty(native), (WORD[2] - WORD[0] - 4, WORD[3] - WORD[1])
    name = resort_screens.shrunk(resort_home.inked(name.crop(name.getbbox())), room)
    out.alpha_composite(name, (WORD[0] + 3, (WORD[1] + WORD[3] - name.height) // 2))
    return out


def own_plate(native, nearest=EIGHTH):
    """EMPRESS's plate for a style, for the one ten after it."""
    out, one = native.image(nearest).convert('RGBA'), native.image(TENTH).convert('RGBA')
    word = out.crop((WORD[0], 4, WORD[2] - 5, 23))
    out.paste(word, (WORD[0] + 5, 4))
    out.paste(one.crop((ONE[0], 4, ONE[1], 23)), (ONE[0], 4))
    return out


def frame_icon(native, sky, frame):
    from PIL import Image
    import sirius_frame_icons as icons
    border = native.image(sirius.FRAME_ICON)
    out = sky.convert('RGB').resize((icons.W, icons.H), Image.LANCZOS)
    icons.before(out, frame, 20)
    border.paste(out.resize(icons.SIZE, Image.LANCZOS), sirius.VIEW_AT)
    return border


def sunset(arts):
    return arts('mode').image('mode_decide_bg').crop(SKY)


def names(native, arts, titles):
    staff = arts('ending')
    return [plate(native, staff.image(name) if name else titles.slim(CAPACITY_GATE)) for name in MUSIC]


class Offer(NamedTuple):
    """What an arcade adds to EMPRESS's choices."""
    explosions: dict                                    # its number: the picture for its icon
    turntables: tuple
    covers: tuple
    frames: dict                                        # name: gmframe*
    sky: Callable                                       # what is behind a frame in its icon
    names: Callable                                     # the plates for the other loops of song select,
    musics: int                                         # so many, and
    plate: Callable                                     # for its own; those of its narrators but the default one, by EMPRESS's navigators' (launcher/main.c, narrator_rows)
    narrators: Callable

    @property
    def files(self):
        return *('gmframe%d' % n for n in self.frames.values()), *('exp%02d' % n for n in self.explosions), *('turn%02d' % n for n in self.turntables), \
            *('lane%03d' % n for n in self.covers)

    @property
    def sprites(self):
        groups = ('explosion_icons', self.explosions), ('disc_icons', self.turntables), ('covers', self.covers), ('cover_icons', self.covers), \
            ('frames', self.frames), ('frame_icons', self.frames), ('music', range(self.musics))
        return dict(zip((name for name, _ in groups), accumulate((len(n) for _, n in groups[:-1]), initial=FIRST[0])))

    @property
    def animations(self):
        return {'explosions': FIRST[1], 'turntables': FIRST[1] + len(self.explosions)}


def offered(native, arts, titles=None, offer=None):
    from PIL import Image
    offer = offer or RESORT
    S, A = native.sprites, native.animations
    bursts, burst_icons = [], []
    for n, picture in offer.explosions.items():
        bursts.append(burst(arts, n))
        burst_icons.append(sirius.framed(native, sirius.EXPLOSION_ICON, on_black(arts('exp%02d' % n).image(picture))))
    turning = [[N.Sprite(image) for image in discs(arts, n)] for n in offer.turntables]
    covers = [cover(arts, n).convert('RGB').resize(sirius.COVER, Image.LANCZOS).convert('RGBA') for n in offer.covers]
    frames = [older_frames.txp2([arts.read('gmframe%d' % n)], name)[0][0].convert('RGBA') for name, n in offer.frames.items()]
    sky = offer.sky(arts)
    S += map(N.Sprite, [*burst_icons, *(sirius.disc_icon(native, d[0].image.convert('RGBA')) for d in turning), *covers, *(sirius.cover_icon(native, c) for c in covers),
                        *(sirius.framed_view(f) for f in frames), *(frame_icon(native, sky, f) for f in frames), *offer.names(native, arts, titles)])
    A += [*bursts, *(sirius.turning(N, M.still, d) for d in turning)]
    for n, image in {**offer.narrators(native, titles), **{n: offer.plate(native) for n in NAMES}}.items():        # made first: they take letters from each other's plates
        S[n].image = image


def burst(arts, n):
    """An explosion of the arcade's, its middle at 0, 0: the game puts that on the key."""
    animation = arts('exp%02d' % n).animation('exp%02d' % n, hold=False)
    animation.middle = middle = tuple(round(max(r.keys[0][0][k] for r in animation.records if r.start == 0)) for k in (1, 2))
    animation.records = [r.moved(-middle[0], -middle[1]) for r in animation.records]
    return animation


def discs(arts, n):
    return [image for _, image in sorted(arts('turn%02d' % n).pictures.textures.items())]


def cover(arts, n):
    return arts('lane%03d' % n).image('lane%03d' % n)


def on_black(image):
    from PIL import Image
    return Image.alpha_composite(Image.new('RGBA', image.size, (0, 0, 0, 255)), image.convert('RGBA'))


def narrators(native, titles):
    return {n: plate(native, titles.slim(name)) for n, name in NARRATORS.items()}


RESORT = Offer(EXPLOSIONS, TURNTABLES, COVERS, older_frames.RESORT, sunset, names, len(MUSIC), own_plate, narrators)
FILES = 'ending', *RESORT.files
