"""The Lincle arcade's play screen for its PS2 game, as Resort Anthem's (resort_play.py), whose fourth frame it has too. Its FULL COMBO is
a file of its own, of ten the one that a player starts with."""
import resort_play as R
import sirius_play

COMBOS = ['fcombo%02d' % n for n in range(10)]
WORDLESS = 9
COMBO, BORROWED = COMBOS[0], '_exp_effect'              # and what STAGE FAILED takes from there
SOFT = '_close_grd', '_close_bg_dot', '_lane_ef', '_lens_f', '_miss_ring', '_close_en', '_stage_failed_blue', '_stage_failed_glow_1', BORROWED, '_b_glow', '_sonic_wave'
VERSION = *R.VERSION[:-1], ('_sco09', *R.VERSION[-1][1:])                # 2DX19

FRAMES = {'lincle': R.Numbers(((55, 416), (501, 416)), ((83, 430), (501, 430)), ((208, 423), (459, 423)), ((172, 350), (413, 350)), (296, 453)),
          'lincle_silver': R.Numbers(((55, 416), (502, 416)), ((83, 430), (502, 430)), ((207, 422), (456, 422)), ((172, 349), (413, 349)), (295, 453)),
          'lincle_purple': R.Numbers(((55, 416), (501, 416)), ((83, 430), (501, 430)), ((206, 422), (455, 422)), ((172, 349), (413, 349)), (294, 452))}
DOUBLES = {'lincle': R.Numbers(((55, 422),), ((503, 422),), ((459, 423),), ((296, 335),), (296, 453)),
           'lincle_silver': R.Numbers(((55, 423),), ((503, 423),), ((456, 422),), ((294, 326),), (295, 453)),
           'lincle_purple': R.Numbers(((55, 423),), ((504, 423),), ((454, 422),), ((294, 326),), (294, 452))}
PERCENT_STEPS, DOUBLE_STEPS, EFFECT = (0, 11, 25), (0, 10, 23), (320, 434)
CELL, WIDE_CELL = (4, 15), 7                            # two percent of the gauge
LIGHTS, BOX = {109: (131, 137), 146: (132, 138)}, (('_sp_bline', (8, 14)), ('_dp_bline', (-6, 14)))      # SINGLE's and DOUBLE's
NOTES, KINDS = ('_obj_siro', '_obj_ao', '_obj_turn', '_obj_atur'), 12
NOTE_WIDTHS = {109: (17, 13, 30, 30), 146: (26, 22, 49, 49)}
FAR, LANE, WIDE, WORDS = 1600, 144, 232, (136, 22)      # pixels
HIDDEN = 'bpm_min', 'bpm_max'
WIDE_EFFECT = {'lincle': 86, 'lincle_silver': 86, 'lincle_purple': 86, 'resort_anthem_silver': 80}
OTHERS = {'resort_anthem_silver': 3}                    # its number here


def gauge(art):
    """EX-HARD's: a cell and the mark at its end, and both for the wide lanes (offdisc/arcade_frame.c)."""
    from PIL import Image
    from native_anim import Sprite
    thin = [art.image('_gauge_exhard_1p').crop((0, 0, *CELL)), art.image('_gauge_y')]
    wide = [Image.new('RGBA', (WIDE_CELL, CELL[1])) for _ in thin]
    for new, old in zip(wide, thin):
        for x in range(WIDE_CELL):                      # the borders stay as thin as they are
            new.paste(old.crop((c := 0 if x == 0 else CELL[0] - 1 if x == WIDE_CELL - 1 else 1, 0, c + 1, CELL[1])), (x, 0))
    return [Sprite(image) for image in thin + wide]


def lettering(native, art, framed):
    R.lettering(native, art, framed, VERSION)
    cells = gauge(art)
    native.sprites += cells if framed else [cells[0], *cells]       # one more in place of EFFECTOR OFF, for the same numbers


def framed(native, arts):
    """With the digits and words for the lowest and the highest tempo, which the arcade shows only where it changes (offdisc/arcade_frame.c)."""
    from native_anim import Sprite
    art = arts(R.FILE)
    lettering(native, art, True)
    native.sprites += [Sprite(art.image('_bpm_m%02d' % n)) for n in range(10)]
    native.sprites += [Sprite(arts('gmframe%d' % n).image(word)) for n in (0, 1) for word in HIDDEN]     # the second's are the third's too


def placed(calls, places, name):
    if name in OTHERS:
        one, two = R.FRAMES[name], R.DOUBLES[name]
    else:
        one, two = FRAMES[name], DOUBLES[name]
        calls, places = ({**c, own[1]: EFFECT} for c, own in ((calls, R.CALLS), (places, R.DOUBLE_CALLS)))
    return R.put(calls, R.CALLS, one, PERCENT_STEPS), R.put(places, R.DOUBLE_CALLS, two, DOUBLE_STEPS)


def light(art, name, at, size):
    """The light over the percentage's box, at its place on EMPRESS's picture of it."""
    from PIL import Image
    out = Image.new('RGBA', size)
    out.paste(art.image(name), at)
    return out


def width(record, middle):
    """On the wide lanes: what fills the arcade's lane fills them, the words stay as they are, and the rest is as EMPRESS's own lights."""
    size = record.what.image.size
    if size == WORDS:
        return 1
    fills = record.keys[0][0][1], size[0] * abs(record.keys[1][0][1] if record.keys[1] else 100) / 100
    return WIDE / LANE if abs(fills[0] - middle) < 8 and .85 * LANE < fills[1] < 1.1 * LANE else R.NOTES[146][4]


def near(record):
    """What flies out of the screen as far as the console can draw: it counts to 4096 pixels, and a picture larger than that comes back."""
    size, within = record.what.image.size, lambda v, most: max(-most, min(most, v))
    place = [(t, *(within(v, FAR) for v in at), *rest) for t, *at, rest in ((k[0], k[1], k[2], k[3:]) for k in record.keys[0])]
    zoom = [(t, *(within(v, FAR * 100 // side) for v, side in zip(at, size)), *rest) for t, *at, rest in ((k[0], k[1], k[2], k[3:]) for k in record.keys[1])]
    record.keys = [place, zoom, *record.keys[2:]]


def notes(native, number, arts):
    """The arcade's eleven other kinds of notes, four pictures each (white, blue, turntable and the one that plays itself) as wide as EMPRESS's
    in this container (offdisc/lincle_choices.c)."""
    from native_anim import Sprite
    for kind in range(1, KINDS):
        for name, width in zip(NOTES, NOTE_WIDTHS[number]):
            native.sprites.append(Sprite(longer(arts('notes%02d' % kind).image(name), width)))


def longer(image, width, end=2):
    """Its ends stay as they are."""
    from PIL import Image
    out, right = image.resize((width, image.height), Image.LANCZOS), image.width - end
    out.paste(image.crop((end, 0, right, image.height)).resize((width - 2 * end, image.height), Image.LANCZOS), (end, 0))
    out.paste(image.crop((0, 0, end, image.height)), (0, 0))
    out.paste(image.crop((right, 0, image.width, image.height)), (width - end, 0))
    return out


def signs(number, native, arts, kind=0):
    """kind: which of the arcade's FULL COMBOs."""
    art, combo = arts(R.FILE, SOFT), arts(COMBO, SOFT)
    for pictures in art.file.r.textures, art.pictures.textures:
        pictures.setdefault(BORROWED, combo.pictures.textures[BORROWED])
    R.signs(number, native, art, arts(COMBOS[kind], SOFT), kind != WORDLESS and 'fullcombo', width)
    for n in R.NOTES[number][-1]:
        for record in native.animations[n].records:
            near(record)
    for n, (name, at) in zip(LIGHTS[number], BOX):
        native.sprites[n].image = light(art, name, at, native.sprites[n].size)
    notes(native, number, arts)


BUILD = {sirius_play.CONTAINER: lambda native, arts: lettering(native, arts(R.FILE), False), **{n: lambda native, arts, n=n: signs(n, native, arts) for n in R.NOTES}}


def combos(originals, arts):
    """The containers with the arcade's other nine FULL COMBOs, one after the other: (file's name, its bytes). originals: {number: EMPRESS's}."""
    from native_anim import Native
    for kind in range(1, len(COMBOS)):
        for number in R.NOTES:
            native = Native(originals[number])
            signs(number, native, arts, kind)
            R.R.lighter(native)
            yield '%dcombo%d.if' % (number, kind), native.packed()
