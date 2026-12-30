"""The Resort Anthem arcade's play screen for its PS2 game: the lettering (container 183), FULL COMBO, STAGE FAILED and the stage's sign
(109 and 146, the notes' containers for narrow and wide lanes). Notes, explosions, READY and the hi-speed list are the same pictures in
EMPRESS already."""
import resort_screens as R
import sirius_menus as M
import sirius_play
from native_anim import ANIMATION, Record, Sprite

FILE = 'gameparts'
SOFT = '_close_bg_yashi', '_wave_bottom', '_sonic_wave', '_stage_failed_blue', '_stage_faild2', '_exp_effect', '_b_glow'
GLOW = 40, 215, 230
# 2DX18 from the letters of the stages: picture, its part (x, y, x, y; a line of its own for the feet of all), how far to the next
VERSION = ('_st_2nd', (20, 4, 29, 13), 10), ('_st_demo', (13, 4, 21, 13), 9), ('_st_extra', (21, 3, 33, 12), 11), ('_st_1st', (24, 3, 27, 12), 5), ('_sco08', (1, 1, 12, 12), 9)
INK = 170                                               # how light the letters themselves are
PLATE, PLATE_ENDS = '_ef_echo1', 12                     # columns of a plate before its lettering
SPEED = 0, 255, 254                                     # launcher/main.c, SPEED_TEAL


class Named:
    """The arcade's pictures under the names that the same ones have in SIRIUS's (sirius_play.py)."""
    def __init__(self, art):
        self.art = art

    def image(self, name):
        name = name.lower()
        return self.art.image('_' + (name[:3] + '0' + name[3:] if name.startswith('sco') else name))

    @property
    def sprites(self):
        return {'EF_OFF': Sprite(self.image('EF_OFF'))}


def version(arcade):
    from PIL import Image, ImageChops, ImageFilter
    letters = Image.new('L', (72, 16))
    x = (72 - sum(step for *_, step in VERSION)) // 2
    for name, part, step in VERSION:
        r, g, b, a = arcade.art.image(name).crop(part).split()
        core = Image.composite(ImageChops.darker(ImageChops.darker(r, g), b), Image.new('L', r.size), a.point(lambda v: 255 * (v > INK)))
        core = core.point(lambda v: 255 if v > INK else 0)
        if core.height > 9:
            core = core.resize((9, 9), Image.LANCZOS)
        letters.paste(255, (x, 4), core)
        x += step
    out = Image.new('RGBA', letters.size, (*GLOW, 0))
    out.putalpha(letters.filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.GaussianBlur(1.1)))
    out.paste((255, 255, 255, 255), (0, 0), letters)
    return out


def plate(arcade, image):
    """EMPRESS's words for an effect that the arcade has not, on the arcade's plate."""
    from PIL import Image
    out = arcade.image('EF_ECHO1')
    width = out.width - 2 * PLATE_ENDS
    out.paste(out.crop((PLATE_ENDS, 0, PLATE_ENDS + 1, out.height)).resize((width, out.height)), (PLATE_ENDS, 0))
    inside = image.crop((8, 2, image.width - 8, image.height - 2)).getchannel('G').point(lambda v: max(0, min(255, (190 - v) * 2)))
    at = (out.width - inside.width) // 2, out.getbbox()[1] + (out.getbbox()[3] - out.getbbox()[1] - inside.height) // 2
    out.paste(Image.new('RGBA', inside.size, (255, 255, 255, 255)), at, inside)
    return out


def lettering(native, art, framed):
    """framed: for the arcade's own frames, whose hi-speeds and effects are its own."""
    arcade = Named(art)
    sirius_play.lettered(native, arcade, framed, version, lambda image: plate(arcade, image))


# {container: (sprites, the stage's sign, FULL COMBO's words, STAGE FAILED, how much wider a lane is, FULL COMBO's lights: {animation: (clip,
# {the middle of a lane there: of the game's lane}, 1P's or the left one first)})}
SINGLE, SINGLE_2P, DOUBLE = ('1p_fullcombo', (97,)), ('2p_fullcombo', (543,)), ('dp_fullcombo', (225, 415))
NOTES = {109: (617, 122, 34, 23, 1., {0: (SINGLE, (97,)), 3: (SINGLE_2P, (543,)), 6: (DOUBLE, (225, 415)), 10: (DOUBLE, (98, 288))}),
         146: (618, 123, 30, 20, 1.3, {1: (SINGLE, (157,)), 4: (SINGLE_2P, (482,)), 7: (DOUBLE, (176, 463))})}


LANE, WIDE, WORDS = 144, 232, (136, 22)                 # pixels


def width(record, middle):
    """On the wide lanes: what fills the arcade's lane fills them, the words stay as they are, and the rest is as EMPRESS's own lights."""
    size = record.what.image.size
    if size == WORDS:
        return 1
    fills = record.keys[0][0][1], size[0] * abs(record.keys[1][0][1] if record.keys[1] else 100) / 100
    return WIDE / LANE if abs(fills[0] - middle) < 8 and .85 * LANE < fills[1] < 1.1 * LANE else NOTES[146][4]


def over(records, lanes, game, width):
    """The lights over the game's lanes. width(record, the middle of its lane): how many times as wide."""
    out = []
    for r in records:
        middle, there = min(zip(lanes, game), key=lambda lane: abs(lane[0] - r.keys[0][0][1]))
        by = width(r, middle)
        place = [(t, round(there + (x - middle) * by), *rest) for t, x, *rest in r.keys[0]]
        zoom = r.keys[1] if by == 1 else [(t, round(x * by), *rest) for t, x, *rest in r.keys[1] or [(r.start, 100, 100, 0)]]
        out.append(Record(**{**r.__dict__, 'keys': [place, zoom, *r.keys[2:]]}))
    return out


def signs(number, native, art, combo, word='fullcombo', width=None):
    """The stage's sign and STAGE FAILED of one file, FULL COMBO of this or another. word: its words' clip, or none if they are in its lights.
    width: as in `over`, for the wide lanes."""
    count, at, words, failed, by, lights = NOTES[number]
    A, S = native.animations, native.sprites
    if len(S) != count:
        raise ValueError('unknown container %d' % number)
    before = native.used()
    inside = {id(r.what) for a in A for r in a.records if r.kind == ANIMATION}
    S[at].image = M.centred(sirius_play.sign(Named(art)), S[at].size)
    for n, ((clip, lanes), game) in lights.items():
        made = combo.animation(clip)
        A[n].records, A[n].length = over(made.records, lanes, game, width if width and by != 1 else lambda *_: by), made.length
    if word:
        R.shown(A[words], combo.animation(word))
    else:
        A[words].records = []
    R.shown(A[failed], art.animation('miss'))
    shown = {id(r.what) for a in A for r in a.records if r.kind == ANIMATION}
    for a in A:                                         # EMPRESS's sparks and rays, parts of what is gone
        if id(a) in inside - shown:
            a.records = []
    R.trimmed(native, before)


# Where the arcade's frames have the numbers: the first digit of the score, of the combo, the hi-speed; the digits of the gauge's percentage and
# of the BPM (how far apart the first two's are: launcher/main.c, RESORT_PLAY)
PERCENT_STEPS, BPM_AT, EFFECT_PIVOT = (0, 12, 27), ((296, 453), (313, 453), (330, 453)), (67, 11)
FRAMES = {'resort_anthem': (415, 429, (207, 459), 422), 'resort_anthem_red': (416, 430, (207, 459), 423), 'resort_anthem_blue': (416, 430, (208, 459), 423),
          'resort_anthem_silver': (416, 430, (207, 459), 422)}
DOUBLES = {'resort_anthem': ((53, 417), (503, 417), 293, 422)}
DOUBLES.update({name: ((55, 426), (559, 426), 294, 422 if 'silver' in name else 423) for name in FRAMES if name not in DOUBLES})


def placed(calls, places, name):
    """The game's callbacks for one player a side and for DOUBLE, at those places (older_frames.RESORT_CALLS, RESORT_DOUBLE)."""
    score, combo, speed, high = FRAMES[name]
    digits = lambda first, x, y: {first + k: (x + step, y, 0, 0) for k, step in enumerate(PERCENT_STEPS)}
    bpm = lambda first: {first + k: (*at, 0, 0) for k, at in enumerate(BPM_AT)}
    calls = {**calls, 11: (55, score, 0, 0), 5: (501, score, 0, 0), 10: (83, combo, 0, 0), 4: (501, combo, 0, 0), 13: (speed[0], high, 0, 0), 3: (speed[1], high, 0, 0),
             **digits(15, 170, 350), **digits(7, 410, 350), **bpm(18), 21: (*calls[21][:2], *EFFECT_PIVOT)}
    score, combo, percent, high = DOUBLES[name]
    places = {**places, 3: (459, high, 0, 0), 4: (*score, 0, 0), 5: (*combo, 0, 0), **digits(7, percent, 335), **bpm(10), 13: (*places[13][:2], *EFFECT_PIVOT)}
    return calls, places


BUILD = {sirius_play.CONTAINER: lambda native, arts: lettering(native, arts(FILE), False), **{n: lambda native, arts, n=n: signs(n, native, *[arts(FILE, SOFT)] * 2, width=width) for n in NOTES}}
