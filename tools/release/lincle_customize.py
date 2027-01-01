"""What CUSTOMIZE offers in Lincle as a PS2 game, as resort_customize.py: the arcade's four play frames, the three explosions and turntables
and eighteen lane covers that EMPRESS has not, and its five other loops of song select. The first three are also packs for the launcher's
custom/catalog.txt."""
from functools import partial

import lincle_play
import older_frames
import resort_customize as R
import resort_items

PACK, COVER_PACK, MARK = 57, 472, 'lincle_'             # custom_art.h LINCLE_ART_ID, LINCLE_COVER_ID
SHARED = 6                                              # of Resort Anthem's covers in its order; the other four stand in place of EMPRESS's here too
COVERS = *R.COVERS[:SHARED], *range(41, 49), *R.COVERS[SHARED:]
NARRATORS = {162: 'Mirin Furukawa', 160: 'Mitsuru'}         # EMPRESS's navigators' plates, as resort_customize.NARRATORS
LED, TAKA, NINTH = 152, 154, 144                        # EMPRESS's plates
# The arcade has no pictures of its loops' and narrators' names. Those that EMPRESS has no plate for are set from the letters of hers: plate, columns
LETTERS = {'M': (148, 15, 23), 'Y': (151, 46, 55), 'S': (151, 61, 70), 'T': (155, 29, 37), 'I': (153, 7, 10), 'C': (145, 34, 43), 'O': (155, 48, 58), 'N': (158, 26, 35),
           'a': (156, 65, 72), 'e': (138, 68, 75), 'i': (156, 39, 41), 'r': (147, 45, 50), 's': (156, 22, 29), 't': (146, 50, 56), 'u': (146, 38, 45), 'y': (138, 56, 63), 'k': (156, 57, 65)}
# no plate has these: put together from parts of others, each with its rows and its place
PARTS = {'F': ((151, 7, 10, 5, 21, 0), (151, 9, 13, 12, 14, 2), (155, 31, 36, 6, 8, 2)), 'n': ((138, 28, 36, 10, 21, 0),), 'w': ((146, 38, 45, 5, 21, 0), (146, 38, 45, 5, 21, 4))}
ROWS, SPACE = (5, 21), 5
NAME, NAME_TOP = 150, 6


def written(native, name):
    out = R.empty(native)
    x = R.WORD[0] + 3
    for letter in name:
        end = SPACE - 1
        for plate, left, right, top, bottom, at in () if letter == ' ' else PARTS.get(letter) or ((*LETTERS[letter], *ROWS, 0),):
            image = native.image(plate).convert('RGB')
            ground = image.getpixel((R.WORD[0], 12))
            ink = image.crop((left, top, right, bottom)).convert('L').point(lambda v, g=sum(ground) / 3: max(0, min(255, round(255 - 255 * v / g))))
            out.paste((0, 0, 0, 255), (x + at, top), ink)
            end = at + right - left
        x += end + 1
    return out


def names(native, arts, titles):
    """In the order of the arcade's list (its program 101028f4)."""
    return [native.image(TAKA).convert('RGBA'), native.image(LED).convert('RGBA'), *(written(native, name) for name in ('Mitsuru', 'MYSTIC MOON', 'Seiya Murai'))]


def narrators(native, titles):
    return {n: written(native, name) for n, name in NARRATORS.items()}


def title(arts):
    """The arcade's name over the ground of its title, where a frame's icon shows what is behind the frame."""
    from PIL import Image
    from sirius_frame_icons import H, W
    art = arts('title')
    out, word = art.image('bg00').crop((60, 100, 318, 240)).resize((W, H), Image.LANCZOS), art.image('logo_m_eff')
    word = word.resize((NAME, word.height * NAME // word.width), Image.LANCZOS)
    out.alpha_composite(word, ((W - NAME) // 2, NAME_TOP))
    return out


OFFER = R.Offer({9: 'exp09_00', 10: 'exp10_12', 11: 'exp11_02'}, (9, 10, 11), COVERS, {**older_frames.LINCLE, **lincle_play.OTHERS}, title, names, 5,
                partial(R.own_plate, nearest=NINTH), narrators)
offered = partial(R.offered, offer=OFFER)
FILES = 'title', *OFFER.files


def build(folder, megamix, progress=print):
    from arcade_import import lincle_graphics
    if resort_items.made(lincle_graphics(folder), megamix, OFFER, MARK, PACK, COVER_PACK, 'LINCLE'):
        progress('Lincle\'s explosions, turntables and lane covers, light of held notes: made')
