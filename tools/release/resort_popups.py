"""What Resort Anthem as a PS2 game shows after the results when a song was won (offdisc/popup.c): the arcade's own pictures for its first
event's two songs, and for the others its landscapes with the song's title and artist over the arcade's SECRET MUSIC UNLOCKED."""
from pathlib import Path

import resort_menus
import resort_screens
import sirius_popups as P

# in the order of launcher/courses.h: the home version's songs, the events'
HOME = 31249, 33312, 31234, 31246, 28207, 31104, 33284, 33315, 33302, 33313, 33309
JAPAN, WORLD = (18033, 18058, 18057, 18007, 18017), (18047, 18038, 18046, 18021, 18008, 18044, 18009, 18004)
LANDING, MORE, SAMPLING = 18051, 18032, 19026
EVENTS = *JAPAN, *WORLD, *[0] * 8, LANDING, MORE, SAMPLING
OWN = {LANDING: ('result_boss_extra', 'bg00'), MORE: ('result_boss_onemore_basic', 'bg00')}      # whole, their words are in them
BACKS = (('tutorial', 'de_bg'), ('mission_result', 'dj_mission_result_bg'), ('tu_total', 'bg'), ('title', 'title_bg'), ('league', 'bg_image2'), ('djlevel', 'bg'))
GROUPS = {**dict.fromkeys(JAPAN, BACKS[1]), **dict.fromkeys(WORLD, BACKS[4]), SAMPLING: BACKS[0]}
FILES = sorted({name for name, _ in (*OWN.values(), *BACKS)})
UNLOCKED = 233, 360, 405, 384                           # the words in the picture of ANTHEM LANDING, which is dark there
WHITE = 150                                             # of their rim: what it goes round is the letters' black


def words(picture):
    """SECRET MUSIC UNLOCKED: black letters with a white rim."""
    from PIL import Image, ImageDraw
    cut = picture.convert('RGB').crop(UNLOCKED)
    light = cut.convert('L')
    around = Image.new('L', (cut.width + 2, cut.height + 2))
    around.paste(light.point(lambda v: 255 if v >= WHITE else 0), (1, 1))
    ImageDraw.floodfill(around, (0, 0), 128)
    outside = around.crop((1, 1, cut.width + 1, cut.height + 1))
    alpha = Image.composite(light.point(lambda v: 0 if v < 70 else min(255, (v - 70) * 255 // 140)), Image.new('L', cut.size, 255), outside.point(lambda v: 255 if v == 128 else 0))
    white = Image.new('RGB', cut.size, (255, 255, 255))
    out = Image.composite(white, cut, outside.point(lambda v: 255 if v == 128 else 0)).convert('RGBA')
    out.putalpha(alpha)
    return out.crop(alpha.getbbox())


def pictures(source, folders, containers):
    """(its number, picture), one after the other."""
    files = {}

    def art(name, picture):
        if name not in files:
            files[name] = resort_screens.Art((source / (name + '.bin')).read_bytes())
        return P.whole(files[name].image(picture))
    unlocked = words(art(*OWN[LANDING]))
    for k, number in enumerate((*HOME, *EVENTS)):
        if number not in folders:
            continue
        if number in OWN:
            yield k, art(*OWN[number])
            continue
        title, artist = (P.lettering((folders[number] / (name + '.spr')).read_bytes(), containers[name]) for name in P.CONTAINERS)
        yield k, P.announced(art(*GROUPS.get(number, BACKS[k % len(BACKS)])), [(title, 0), (artist, 9), (unlocked, 10)])


def build(folder, megamix, progress=print):
    source = resort_menus.resort_graphics(folder)
    if source:
        P.made(Path(megamix), {*HOME, *EVENTS} - {0}, [source / (name + '.bin') for name in FILES],
               (__file__, resort_screens.__file__, resort_screens.afp_native.__file__), lambda *found: pictures(source, *found), progress)
