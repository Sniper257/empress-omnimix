"""What Resort Anthem as a PS2 game shows after the results when a song was won (offdisc/popup.c): the arcade's own pictures for its first
event's two songs, and for the others its landscapes with the song's title and artist over the arcade's SECRET MUSIC UNLOCKED. Narrators and frames, which the arcade
leaves to its network, are ours in the same way."""
from pathlib import Path

import older_frames
import resort_customize
import resort_letters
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
PRIZE, FRAME, FRAME_AT, NAME, SMALL = BACKS[3], (380, 285), (130, 20), 26, 14        # behind what opens in CUSTOMIZE; the picture of a frame
FILES = sorted({name for name, _ in (*OWN.values(), *BACKS)} | {'gmframe%d' % n for n in older_frames.RESORT.values()} | {*resort_letters.THICK, *resort_letters.THIN})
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
    titles, back = resort_letters.Titles(resort_screens.Arts.of(source)), art(*PRIZE)
    won = [(name, 'CATEGORY VOICE', None) for name in resort_customize.NARRATORS.values()]
    won += [('PLAY FRAME', 'CUSTOMIZE', n) for n in list(older_frames.RESORT.values())[1:]]
    for k, (name, where, frame) in enumerate(won):
        picture = back.copy()
        if frame:
            shown = P.whole(older_frames.txp2([(source / ('gmframe%d.bin' % frame)).read_bytes()], '')[0][0]).resize(FRAME, 1)
            picture.paste((255, 255, 255), (FRAME_AT[0] - 1, FRAME_AT[1] - 1, FRAME_AT[0] + FRAME[0] + 1, FRAME_AT[1] + FRAME[1] + 1))
            picture.paste(shown, FRAME_AT)
        yield len(HOME) + len(EVENTS) + k, P.announced(picture, [(titles.slim(name, NAME), 0), (titles.slim(where, SMALL), 9), (titles.slim('UNLOCKED', SMALL), 6)])


def build(folder, megamix, progress=print):
    source = resort_menus.resort_graphics(folder)
    if source:
        P.made(Path(megamix), {*HOME, *EVENTS} - {0}, [source / (name + '.bin') for name in FILES],
               (__file__, resort_screens.__file__, resort_screens.afp_native.__file__), lambda *found: pictures(source, *found), progress)
