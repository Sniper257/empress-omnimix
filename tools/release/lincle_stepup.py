"""STEP UP of Lincle's PS2 game (offdisc/stepup_screens.c): the choice of a level before the road from Nihonbashi to Sanjo
Ohashi, and what a game of three songs has brought, from the arcade's stepup.bin. The numbers of the sprites, animations and
callbacks are stepup_screens.c's. The rivals, who come from the network, are left out; the player is the figure that the file has for him."""
import struct
from dataclasses import replace

import native_anim as N
import resort_screens as R
import sirius_party
from native_anim import Sprite
from resort_story import container

FILE, SOURCE = 'party%d.if', 'stepup'
MOULD = sirius_party.MOULD
PLACES = ('nihonbashi shinagawa kawasaki kanagawa hodogaya totsuka fujisawa hiratsuka oiso odawara hakone mishima numadu hara yoshiwara '
          'kanbara yui okitsu ejiri fucyu marico okabe fujieda shimada kanaya nissaka kakegawa fukuroi mitsuke hamamatsu maisaka arai '
          'shirasuka futagawa yoshida goyu akasaka fujikawa okazaki chiryu narumi miya kuwana yokkaichi ishiyakushi syono kameyama seki '
          'sakashita tsuchiyama minakuchi ishibe kusatsu otsu sanjyoohashi').split()
MONTHS = 'april may june july august september october november december january february march'.split()
LEVELS = 'syoshin', 'syokyu', 'cyukyu', 'jyokyu', 'kaiden'
SEASONS = 'bg_spring', 'bg_spring2', 'bg_summer', 'bg_autumn', 'bg_winter'
NODE = 200
PLACE, PLACE_WAS, MONTH, MONTH_WAS, LEVEL, LEVEL_WAS, TEXT, TEXT_WAS, SMALL = range(NODE, NODE + 9)
PASS, GAUGE = SMALL + len(LEVELS), SMALL + len(LEVELS) + 3
WAS = ' before'                                         # what a clip shows of what goes
LINE = 'gauge line'                                     # an area without a name of its own
RED = 191, 0, 0, 255                                    # the player's, by the clip's colours
CIRCLE = 'm_stage'
SECTIONS, WIDE, REACH = 10, 640, 160                   # of the road; how far a picture may stand out of its piece
SOFT = 'bg', 'bg_mount', 'bg_grd', 'grd_bg', 'dif_bg_grd', 'diff_ef'
LOOP = 120                                              # frames: where the arcade's frames and grounds begin to go round


def told_apart(art, clip, names):
    """Pictures of a clip that are the same but stand for something else, by what they are in: {depth there: {name: new name}}.
    A card that is turned over is mirrored: a callback knows no turn."""
    from PIL import Image
    frames = art.clips.traced(clip)
    for frame in frames:
        for n, d in enumerate(frame):
            new = names.get(d.key[0][0], {}).get(d.name)
            if new:
                art.pictures.textures.setdefault(new, art.pictures.textures[d.name] if d.name else Image.new('RGBA', (16, 16), (255,) * 4))
                d = replace(d, name=new)
            if abs(d.turn) > 90 and d.name and d.name.startswith(('t_', 'y_')):
                d = replace(d, turn=0., zoom=(-d.zoom[0], -d.zoom[1]))
            frame[n] = d


def filled(art, callbacks):
    """What the program puts in, without the clip's light on it."""
    def change(animation):
        lit = {id(s) for key, s in art.pictures.made.items() if key[0] in callbacks and key[2]}
        animation.records = [r for r in animation.records if id(r.what) not in lit]
        return R.stand_in(art, animation, callbacks)
    return change


def sections(animation):
    """The long road in pieces as wide as the screen, so that only what is near is drawn."""
    of = lambda r: min(SECTIONS - 1, max(0, r.keys[0][0][1] // WIDE))
    return [N.Animation([r.moved(REACH - WIDE * n, 0) for r in animation.records if of(r) == n], animation.length, (WIDE // 2 + REACH, 240)) for n in range(SECTIONS)]


def passes(art, animation):
    """The three signs, the first at the right."""
    signs = R.named(art, animation, ('tegata',))
    order = sorted({r.keys[0][-1][1] for r in signs}, reverse=True)
    if len(order) != 3:
        raise ValueError('unknown tegata_in')
    for r in signs:
        r.kind, r.what = N.CALLBACK, PASS + order.index(r.keys[0][-1][1])
    return animation


def places(art):
    """Where the road has them, from its beginning on."""
    at = {}
    for d in art.clips.traced('stage53')[0]:
        if d.name == CIRCLE:
            at[round(d.at[0]), round(d.at[1])] = d
    if len(at) != len(PLACES):
        raise ValueError('unknown stage53')
    names = {d.name: d.at for d in art.clips.traced('stage53')[0] if d.name.startswith('m_')}
    near = lambda name: min(at, key=lambda p: abs(p[0] - names[name][0]) + abs(p[1] + 12 - names[name][1]))
    return [near('m_' + (name if name != 'maisaka' else 'misaka')) for name in PLACES]


def pictures(art):
    of = lambda form, names: [Sprite(art.image(form % n)) for n in names]
    from PIL import Image
    return [*of('t_%s', PLACES), *of('y_%s', MONTHS), *of('dif_%s', LEVELS), *of('dif_tx_sp_%s', LEVELS), *of('dif_%s_mini', LEVELS),
            *of('%s', ('q_payer', 'gauge_player')), Sprite(Image.new('RGBA', (16, 16), RED)), *of('%s', ('tegata',))]


def framed(art, frame):
    """The clip round a screen, with the player's gauge as the program's."""
    first = min(n for n, d in enumerate(art.clips.traced(frame)) if any(p.name == 'gauge_line' for p in d))
    areas = sorted({d.key[0][0] for f in art.clips.traced(frame)[first:] for d in f if d.name is None})
    if len(areas) not in (6, 7):                        # five rivals', the player's; before them the track, which the result has not
        raise ValueError('unknown ' + frame)
    told_apart(art, frame, {**{n: {None: 'rival'} for n in areas[-6:-1]}, areas[-1]: {None: LINE}})
    return R.endless(art, frame, LOOP, filled(art, {LINE: GAUGE}), without=('gauge_rival', 'gauge_player', 'rival'))


def road(art, frame):
    """What all screens have; frame: the clip round it, None behind song select."""
    turned = {'t_sanjyoohashi': PLACE, 'y_december': MONTH, 't_sanjyoohashi' + WAS: PLACE_WAS, 'y_december' + WAS: MONTH_WAS}
    for clip in 'stage_change', 'stage_month_change':
        told_apart(art, clip, {2: {'t_sanjyoohashi': 't_sanjyoohashi' + WAS}, 6: {'y_december': 'y_december' + WAS}})
    fill = filled(art, turned)
    return [R.endless(art, 'stepup_bg', LOOP), *(art.animation(clip, hold=False) for clip in SEASONS), *sections(art.animation('stage53', last=60)),
            framed(art, frame) if frame else N.Animation(length=LOOP),
            *(fill(art.animation(clip, last=last)) for clip, last in (('stage_in_under', LOOP + 1), ('stage_month_change', None), ('stage_change', None))),
            passes(art, art.animation('tegata_in', last=LOOP + 2))]


def choice(art):
    level, text = 'dif_syoshin', 'dif_tx_sp_cyukyu'
    told_apart(art, 'diff_change_waku', {2: {level: level + WAS}})
    told_apart(art, 'diff_change', {10: {text: text + WAS}})
    fill = filled(art, {level: LEVEL, level + WAS: LEVEL_WAS, text: TEXT, text + WAS: TEXT_WAS, **{'dif_%s_mini' % n: SMALL + k for k, n in enumerate(LEVELS)}})
    clips = 'diff_in', 'diff_in_waku', 'diff_change', 'diff_change_waku', 'diff_decide', 'diff_decide_waku'
    return [*(fill(art.animation(clip)) for clip in clips), art.animation('introduction', last=25)]


def outcome(art):
    return [R.endless(art, 'clear', 30), R.endless(art, 'goal', 60), art.animation('add_customize')]


def screen(mould, arts, frame, own):
    art = arts(SOURCE, SOFT)
    animations = [*road(art, frame), *own(art)]
    at = places(art)
    return container(mould, animations, pictures(art), struct.pack('<%dH' % (2 * len(at)), *(v for p in at for v in p)))


SCREENS = ('stepup_in_under', choice), ('stepup_in_reselt', outcome), (None, lambda art: [])


def made(mould, arts, at=lambda name: None):
    """{file: bytes}. mould: container MOULD; arts: a file of the arcade's by its name (resort_screens.Arts)."""
    out = {}
    for n, (frame, own) in enumerate(SCREENS):
        at('STEP UP: screen %d of %d' % (n + 1, len(SCREENS)))
        out[FILE % n] = screen(mould, arts, frame, own)
    return out
