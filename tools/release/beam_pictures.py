"""Keybeams as small pictures, for CUSTOMIZE: in an icon, and upright at the three lengths (choice_art.py for OMNIMIX, note_choices.py for an arcade
as a PS2 game)."""
import sirius_customize

OWN = 0x19, 0x1a, 0x18                                  # the game's own in container 109: turntable, white, blue (offdisc/custom_choices.c)
# Turntable, white and blue key over the judgement line, all lengths at the same scale
BEAM_BOX, BEAM_HIGH, LINE_HIGH, EDGE = (62, 58), 54, 2, (112, 120, 112)
BEAM_PLACES, LINE = ((4, 24), (30, 15), (47, 11)), (230, 40, 40, 255)
SHARES = 1, .8, .33                                     # normal, short, very short: of the normal one where the arcade has no pictures (measured on its own)
LENGTH_NAMES = 'NORMAL', 'SHORT', 'VERY SHORT'


def fitted_icon(native, image):
    """The whole of a picture in an icon's border, on black."""
    from PIL import Image
    left, top, right, bottom = sirius_customize.INSIDE
    out, room = native.image(sirius_customize.EXPLOSION_ICON).convert('RGBA'), (right - left, bottom - top)
    image = image.crop(image.getbbox())
    zoom = min(1, (room[0] - 2) / image.width, (room[1] - 2) / image.height)
    image = image.resize((max(1, round(image.width * zoom)), max(1, round(image.height * zoom))), Image.LANCZOS)
    inside = Image.new('RGBA', room, (0, 0, 0, 255))
    inside.alpha_composite(image, ((room[0] - image.width) // 2, (room[1] - image.height) // 2))
    out.paste(inside, (left, top))
    return out


def beam_column(pack, number):
    """The tallest picture of an animation of EMPRESS's keybeams, as high as lane_beams.held gives the others."""
    import lane_beams
    from PIL import Image
    image = pack.image(max((r.what for r in pack.animations[number].records), key=lambda s: pack.image(s).height)).convert('RGBA')
    column = Image.new('RGBA', (image.width, lane_beams.TALLEST))
    column.paste(image, (0, lane_beams.TALLEST - image.height))
    return column


def upright(columns, share, box=BEAM_BOX, high=BEAM_HIGH, places=BEAM_PLACES, edge=EDGE):
    """Beams on black over the judgement line; share: squeezed to that much."""
    from PIL import Image, ImageDraw
    out, tall = Image.new('RGB', box), max(1, round(high * share))
    for image, (x, wide) in zip(columns, places):
        image = image.resize((wide, tall), Image.LANCZOS)
        out.paste(image.convert('RGB'), (x, high - tall), image.getchannel('A'))
    out.paste(LINE[:3], (0, high, box[0], high + LINE_HIGH))
    if edge:
        ImageDraw.Draw(out).rectangle((0, 0, box[0] - 1, box[1] - 1), outline=edge)
    return out


def lengths(kinds):
    """A keybeam at the three lengths, normal first; kinds: its columns at each, None = squeezed"""
    return [upright(columns or kinds[0], 1 if columns else share).convert('RGBA') for columns, share in zip(kinds, SHARES)]


def beam_icon(native, columns):
    left, top, right, bottom = sirius_customize.INSIDE
    size = right - left, bottom - top
    return fitted_icon(native, upright(columns, 1, size, size[1] - 2, ((6, 14), (23, 9), (34, 7)), None).convert('RGBA'))
