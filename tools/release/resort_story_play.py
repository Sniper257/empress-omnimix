"""STORY's play screen of Resort Anthem's PS2 game (offdisc/party_play.c), as sirius_party_play.py makes PARTY MODE's: the
arcade's gmframe_story for either side, with its opening, and in its window one of the two characters of story_anime_01 and 02
who react to the judgements. All of it is there before the song begins."""
from dataclasses import replace

import afp_native
import native_anim as N
import sirius_party_play as P
from native_anim import CALLBACK, SPRITE, Animation, Record, Sprite
from older_frames import KEYS, KEYS_2P, LANE, SIDE

FRAME, STAGES = 'gmframe_story', ('story_anime_01', 'story_anime_02')
FILES = FRAME, *STAGES
OPENED = 101                                            # frames of its opening
GAUGE, GAUGE_BOTTOM = 'st_gauge', ('st_gauge.frame_bottom', 'st_gauge.frame_bottom2')      # the reader ends that name at the dot
LANES, KEY_PICTURES = ('st_lane', 'st_lane2'), ('sp_1pkey_white', 'sp_1pkey_brack', 'st_turn_table', 'st_turn_table2')
# The game's displays, x, y and pivot: where the arcade's marks are, as those of its other frames stand to older_frames.RESORT_CALLS.
# The effect, the gauge, the song's place, score and MAX COMBO, HI-SPEED, %, BPM
CALLS = ({1: (196, 337, 46, 30), 12: (416, 436, 1, 1), 13: (297, 356, 0, 0), 11: (54, 427, 0, 0), 10: (214, 428, 0, 0), 14: (23, 381, 0, 0),
          15: (178, 351, 0, 0), 16: (187, 351, 0, 0), 17: (200, 351, 0, 0), 18: (316, 429, 0, 0), 19: (331, 429, 0, 0), 20: (346, 429, 0, 0), 21: (543, 430, 52, 6)},
         {0: (444, 337, 46, 30), 2: (224, 436, 1, 1), 3: (378, 356, 0, 0), 5: (522, 427, 0, 0), 4: (411, 428, 0, 0), 6: (613, 381, 0, 0),
          7: (418, 351, 0, 0), 8: (427, 351, 0, 0), 9: (440, 351, 0, 0), 18: (303, 429, 0, 0), 19: (318, 429, 0, 0), 20: (333, 429, 0, 0), 21: (97, 430, 52, 6)})
KEYS_COME, LANE_COMES = 50, 30                          # frames
REACTIONS = tuple('dj_' + name.lower() for name in P.REACTIONS)
LIGHTS = tuple('flash_blue_' + name + side for name in ('bottom', 'gg', 'side_frame') for side in ('', '_2p'))      # soft, and in its opening alone
SLOW = 2                                                # those clips are for 30 frames a second


def drawn(art, clip, names):
    """The pictures of these names at the clip's end, where they stand."""
    from PIL import Image
    out = Image.new('RGBA', (640, 480))
    for d in art.clips.traced(clip)[-1]:
        if d.name in names:
            image = art.image(d.name)
            layer = Image.new('RGBA', out.size)
            layer.paste(image, (round(d.at[0] - image.width / 2), round(d.at[1] - image.height / 2)))
            out.alpha_composite(layer)
    return out


def keys(art, side):
    """The turntable and keys as the game places them, and with the turntable at the other side."""
    from PIL import Image
    clip, left = 'single_%dp' % (side + 1), (KEYS[0], KEYS_2P)[side]
    box = left, KEYS[1], left + KEYS[2], KEYS[1] + KEYS[3]
    plain = drawn(art, clip, KEY_PICTURES).crop(box)
    table, row = (drawn(art, clip, names).crop(box) for names in (KEY_PICTURES[2:], KEY_PICTURES[:2]))
    turned = Image.new('RGBA', plain.size)
    for picture, right in ((table, side == 0), (row, side == 1)):
        x0, y0, x1, y1 = picture.getbbox()
        edge = min(plain.getbbox()[0], plain.width - plain.getbbox()[2])
        turned.paste(picture.crop((x0, y0, x1, y1)), (plain.width - edge - (x1 - x0) if right else edge, y0))
    return plain, turned


def display(number, x, y, start, pivot=(0, 0)):
    return Record(CALLBACK, number, 0, start, OPENED + 1, pivot, [[(start, x, y, 0)], [(start, 100, 100, 0)], [], []])


def frame(art, native, side, black):
    from PIL import Image
    textures = art.pictures.textures
    textures[GAUGE] = textures[GAUGE_BOTTOM[side]]
    blank = Sprite(Image.new('RGBA', (1, 1)))
    fixed = [blank] * P.FIRST
    fixed[P.LANE_SPRITE] = Sprite(Image.new('RGBA', LANE[2:], (0, 0, 0, 255)) if black else art.image(LANES[side]).crop((0, 0, *LANE[2:])))
    fixed[12 + 2 * side], fixed[13 + 2 * side] = map(Sprite, keys(art, side))
    whole = art.animation('single_%dp' % (side + 1), last=OPENED, without=(*KEY_PICTURES, *LANES))
    records = [display(n, x, y, OPENED - 1, pivot) for n, (x, y, *pivot) in sorted(CALLS[side].items())]
    records.append(display(P.KEY_CALLBACK[side], (KEYS[0], KEYS_2P)[side], KEYS[1], KEYS_COME))
    records.append(display(P.BEHIND, 0, 0, 0))         # the character: in the arcade one layer nearer than the frame, whose window is black
    records += whole.records
    records.append(display(P.LANE_CALLBACK[side], LANE[0] + SIDE * side, LANE[1], LANE_COMES))
    return P.container(native, fixed, [Animation(records, OPENED)], P.WHOLE, P.SHEETS)


def slowed(animation):
    """At half the speed, and each record with its zoom, which the Cutter reads."""
    whole = lambda r: [r.keys[0], r.keys[1] or [(r.start, 100, 100, 0)], *r.keys[2:]]
    return Animation([replace(r, start=r.start * SLOW, end=r.end * SLOW, keys=[[(k[0] * SLOW, *k[1:]) for k in part] for part in whole(r)])
                      for r in animation.records], animation.length * SLOW)


def stage(art, native):
    from PIL import Image
    window = P.Cutter(N, P.WINDOW)
    animations = [window.animation(slowed(art.animation(name))) for name in REACTIONS]
    nothing = Sprite(Image.new('RGBA', (1, 1)))         # PARTY MODE has its ground there
    first = Animation([Record(SPRITE, nothing, 0, 0, 60, (0, 0), [[(0, 0, 0, 0)], [], [], []])], 60)
    return P.container(native, [nothing, *window.order.values()], [first, *animations], P.SIZES, P.BACK)


def made(original, arts):
    """original: EMPRESS's narrow frame, whose container it becomes."""
    out = {}
    for side in (0, 1):
        for black, mark in ((False, ''), (True, '_black')):
            out[P.FRAME_FILE % (side, mark)] = frame(arts(FRAME, LIGHTS), N.Native(original), side, black)
    for n, name in enumerate(STAGES):
        out[P.STAGE_FILE % n] = stage(arts(name), N.Native(original))
    return out
