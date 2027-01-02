"""The boxes at the foot of START's window on song select (container 297), as narrow as the arcades' three: the score graph's stays as it is,
SELECT's with the ghost score or without words for ReMOD's, and the third for FAST and SLOW, which SELECT pressed twice steps through
(offdisc/timing_box.c). SIRIUS, Resort Anthem and Lincle have a picture of each (SCG_WIND2, SCG_WIND3, their headings name the
arcade's buttons); EMPRESS's own look has hers made of her wider one and of a sentence of her OPTIONS (container 195)."""
from pathlib import Path

CONTAINER, SENTENCES, FOLDER = 297, 195, 'skins/menus/empress'
GHOST, WIDTH = 4, 177
PHOTO, SEAM = (19, 30, 49, 70), 21                      # the two buttons; the row between them
WORDS, FRAMED = (50, 29, 164, 71), (53, 51)             # the room beside the photo; where the plates stand there
PLATE = (53, 51, 162, 69)
LABEL = 57, 31, 161, 48
TWO, TAG = ((70, 42), (70, 57)), 53                     # with two players: each one's plate, the place of its 1P or 2P
SMALL = .85, .72                                        # of a plate there, timing_box.c TB_WIDE, TB_HIGH
NAVY, BLACK = (0, 24, 56, 255), (0, 0, 0, 255)
# EMPRESS's heading and label, by columns
SELECT, WITH, CHOOSE = (17, 67), (17, 75), (134, 194)   # the button; with its particle; what it does there
HEADING = 3, 19                                         # rows
OFF = 85, 51, 192, 67                                   # her plate
ALONE = 64, 0, 88, 16                                   # the word OFF on it
BUTTON = 30, 30, 60, 70                                 # the button in her wider photo
EDGE = 13, 30, 18, 70                                   # the bar beside it
JUDGE_TIMING = (44, 0, 31), (44, 46, 114), (43, 1, 29)  # of her sentences: judgement, timing, display


def letters(image, least=120):
    """How white each point of a dark picture is."""
    return image.convert('L').point(lambda v: min(255, max(0, v - least) * 2))


def laid(out, mask, at, edge):
    """White letters with their edge."""
    from PIL import Image, ImageFilter
    whole = Image.new('L', out.size)
    whole.paste(mask, at)
    out.paste(edge, (0, 0), whole.filter(ImageFilter.MaxFilter(3)))
    out.paste((255, 255, 255, 255), (0, 0), whole)


def beside(*masks, gap=0):
    from PIL import Image
    out, x = Image.new('L', (sum(m.width for m in masks) + gap * (len(masks) - 1), max(m.height for m in masks))), 0
    for m in masks:
        out.paste(m, (x, (out.height - m.height) // 2))
        x += m.width + gap
    return out


def times():
    from PIL import Image, ImageDraw
    big = Image.new('L', (32, 32))
    for line in (3, 3, 28, 28), (28, 3, 3, 28):
        ImageDraw.Draw(big).line(line, fill=255, width=7)
    return big.resize((8, 8), Image.BOX)


def heading(own, *parts):
    """A heading of parts of EMPRESS's, (first column, last)."""
    return beside(*(letters(own.crop((a, HEADING[0], b, HEADING[1]))) for a, b in parts))


def twice(native, own):
    """SELECT x 2, the 2 of RIVAL 2's name, whose letters are the same."""
    from PIL import Image
    two = letters(native.image(69)).crop((42, 1, 51, 15)).resize((8, 12), Image.LANCZOS)
    return beside(heading(own, SELECT), times(), two, gap=1)


def headed(box, mask, edge=NAVY):
    out = box.convert('RGBA')
    laid(out, mask, ((out.width - mask.width) // 2, HEADING[0]), edge)
    return out


def blank(box):
    """Without what is beside the photo, for ReMOD's texts (option_box in select_badges.c)."""
    out = box.convert('RGBA')
    out.paste(BLACK, WORDS)
    return out


def dark(photo, least=4):
    """Without its red light."""
    import numpy as np
    from PIL import Image
    p = np.asarray(photo.convert('RGBA')).astype(int).copy()
    red = p[..., 0] - p[..., 1:3].max(-1) > least
    p[red, :3] = p[red, 1:3].max(-1)[:, None].clip(0, 205)
    return Image.fromarray(p.astype(np.uint8))


def both_dark(two, three):
    """The third box with the lower button as the second has it: each has the other one lit."""
    out, lower = three.convert('RGBA'), (PHOTO[0], PHOTO[1] + SEAM, PHOTO[2], PHOTO[3] + 3)
    out.paste(two.convert('RGBA').crop(lower), lower[:2])
    out.paste(dark(out.crop(PHOTO)), PHOTO[:2])
    return out


def plates(native, off):
    """Two players' box: each one's tag and plate. off: the plate that says so."""
    from PIL import Image
    small = off.resize((round(off.width * SMALL[0]), round(off.height * SMALL[1])), Image.LANCZOS)
    of_two, one = letters(native.image(22)), letters(native.image(10))
    p = of_two.crop((36, 6, 47, 20))
    return small, [beside(n, p, gap=1).resize((15, 11), Image.LANCZOS) for n in (one.crop((145, 6, 151, 20)), of_two.crop((22, 6, 33, 20)))]


def timing(native, box, light, heading, edge=NAVY):
    """[the box, the same for two players, its button lit]; box: with its label and OFF"""
    from PIL import Image
    one = headed(box, heading, edge)
    two, label, off = one.copy(), letters(one.crop(LABEL)), one.crop(PLATE)
    small, tags = plates(native, off)
    two.paste(BLACK, WORDS)
    label = label.resize((label.width * 7 // 8, 14), Image.LANCZOS)
    laid(two, label, (sum(PLATE[::2]) // 2 - label.width // 2, 27), BLACK)
    for (x, y), tag in zip(TWO, tags):
        two.paste(small, (x, y))
        laid(two, tag, (TAG, y + 1), BLACK)
    return [one, two, light]


def arcade(native, two, three):
    """SELECT's box, ReMOD's, [the third's], of an arcade's two without their headings."""
    own = native.image(GHOST).convert('RGBA')
    return headed(two, heading(own, WITH, CHOOSE)), blank(two), timing(native, both_dark(two, three), two.crop((*PHOTO[:3], PHOTO[1] + SEAM)).convert('RGBA'), twice(native, own))


def narrowed(own):
    """EMPRESS's box without its words, as wide as the arcades', with only the button of her photo."""
    from PIL import Image
    end = 12
    out = Image.new('RGBA', (WIDTH, own.height))
    out.paste(own.crop((84, 0, 85, own.height)).resize((WIDTH, own.height)), (0, 0))
    out.paste(own.crop((0, 0, end, own.height)), (0, 0))
    out.paste(own.crop((own.width - end, 0, own.width, own.height)), (WIDTH - end, 0))
    out.paste(own.crop((9, 0, 10, 21)).resize((WIDTH - 18, 21)), (9, 0))
    out.paste(own.crop(EDGE), EDGE[:2])
    out.paste(own.crop(BUTTON), PHOTO[:2])
    return out


def label(sentences):
    from PIL import Image
    words = beside(*(letters(sentences.image(n).crop((a, 0, b, sentences.sprites[n].size[1])), 90) for n, a, b in JUDGE_TIMING))
    words = words.crop(words.getbbox())
    return words.resize((LABEL[2] - LABEL[0] - 8, 14), Image.LANCZOS)


def empress(native, sentences):
    """The same three of her own pictures; the ghost score's keeps its label and its plate."""
    own = native.image(GHOST).convert('RGBA')
    empty, edge = narrowed(own), own.getpixel((16, 16))
    off = own.crop(OFF)
    ghost = headed(empty, heading(own, WITH, CHOOSE), edge)
    ghost.paste(off, (PLATE[0] + 1, PLATE[1]))
    ghost.paste(own.crop((96, 30, 186, 48)), (sum(PLATE[::2]) // 2 - 45, 30))
    box, words = empty.copy(), label(sentences)
    plate = off.copy()
    plate.paste(off.crop((6, 0, 7, off.height)).resize((off.width - 12, off.height)), (6, 0))
    plate.paste(off.crop(ALONE), ((off.width - ALONE[2] + ALONE[0] + 1) // 2, 0))
    box.paste(plate, (PLATE[0] + 1, PLATE[1]))
    box.paste(dark(box.crop(PHOTO), 12), PHOTO[:2])
    laid(box, words, (sum(PLATE[::2]) // 2 - words.width // 2, LABEL[1]), BLACK)
    return ghost, blank(empty), timing(native, box, empty.crop(PHOTO), twice(native, own), edge)


def build(megamix, progress=print):
    """Her look's, in OMNIMIX."""
    import native_anim as N
    import sirius_menus as M

    def make(originals, _):
        native = N.Native(originals[CONTAINER])
        ghost, remod, third = empress(native, N.Native(originals[SENTENCES]))
        native.sprites[GHOST].image = ghost
        native.sprites += [N.Sprite(i) for i in (remod, *third)]
        return {CONTAINER: native.packed()}
    M.converted('EMPRESS', megamix, FOLDER, (), (Path(__file__),), {}, make, progress, (CONTAINER, SENTENCES))
