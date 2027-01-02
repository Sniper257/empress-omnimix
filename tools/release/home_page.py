"""The page of the ISO that START opens (sirius_page.py) as the song select of Resort Anthem and of Lincle, whose rows have SIRIUS's names;
the head of their other screens over it."""
from typing import NamedTuple

import resort_home as H
import sirius_page as P

ROW, CHOSEN = 28, (284, 38)                             # disc_boot.c's PITCH; the light round the chosen row
SEEN, HEAD = 16, 112                                    # the first row of a screen that a television shows; so many of the head from there
SOLID = 150                                             # opacity: less is the glow beside the frame
TITLE = 'SYSTEM', 'SETTINGS'
END, ASIDE = 50, 4                                       # the ends of the gauge's line: how high, how much further to the left they are drawn


class Look(NamedTuple):
    folders: tuple                                      # of RESOLUTION, USB CONTROLLERS, ACCURACY MODE, START GAME: the bar's name, a column without a letter
    cell: tuple                                         # of a song's row: its left end, a column beyond the place for its level
    clip: tuple                                         # of the screens' frame, a frame of it, what of it stands there
    head: int                                           # its rows
    title: tuple                                        # the title's corner
    gauge: callable                                     # the upper and the lower part, the line, the mark
    logo: str                                           # of the title screen


def lincle_gauge(arts):
    track = arts('common').image('_mselect_line').convert('RGBA')
    half = 164
    return track.crop((0, 0, track.width, half)), track.crop((0, track.height - half, *track.size)), nothing(), arts('common').image('_lane_light').convert('RGBA')


def resort_gauge(arts):
    track = arts('common').image('_mselect_line').convert('RGBA')
    middle = track.crop((0, track.height // 2, track.width, track.height // 2 + 1))     # a bow in the arcade; here it is straight
    line = middle.crop(middle.getbbox())
    return *faded(line), line, P.added(arts('mselect').image('mini_light').resize((17, 22)))


def faded(line):
    """Its two ends, above and below it (disc_boot.c): there it goes out of the screen in the arcade, here it goes out."""
    from PIL import Image, ImageChops
    end = Image.new('RGBA', (ASIDE + line.width, END))
    end.paste(line.resize((line.width, END)), (ASIDE, 0))
    out = []
    for first, last in (0, 255), (255, 0):
        shade = Image.new('L', (1, END))
        shade.putdata([first + (last - first) * y // (END - 1) for y in range(END)])
        out.append(end.copy())
        out[-1].putalpha(ImageChops.multiply(end.getchannel('A'), shade.resize(end.size)))
    return out


def nothing():
    from PIL import Image
    return Image.new('RGBA', (1, 1))


def bar(image, end, empty):
    """A row without words, as high as the page's."""
    from PIL import Image
    image = P.bar(image, end, empty)
    _, top, _, foot = image.getbbox()
    return image.crop((0, top, image.width, foot)).resize((image.width, ROW), Image.LANCZOS)


def head(home, look):
    """The frame over the page: what hides a black ground and a white one alike."""
    from PIL import Image, ImageChops
    clip, frame, without = look.clip
    dark, light = (H.picture(home.art, clip, frame, without, Image.new('RGB', (640, 480), c)).convert('RGB').crop((0, SEEN, 640, SEEN + look.head)) for c in ('black', 'white'))
    solid = ImageChops.invert(ImageChops.difference(light, dark).convert('L')).point(lambda v: max(0, v - SOLID) * 255 // (255 - SOLID))
    out = dark.convert('RGBA')
    out.putalpha(solid)
    title = home.titles.written(*TITLE)
    out.alpha_composite(title.convert('RGBA'), (look.title[0], look.title[1] - SEEN))
    return out


def logo(mark):
    """As wide as SIRIUS's, in the middle of its place."""
    from PIL import Image
    mark = mark.convert('RGBA').crop(mark.getbbox()).convert('RGBa')
    out, height = Image.new('RGBA', P.LOGO), round(mark.height * P.LOGO[0] / mark.width)
    out.paste(mark.resize((P.LOGO[0], height), Image.LANCZOS).convert('RGBA'), (0, (P.LOGO[1] - height) // 2))
    return out


def parts(arts, look):
    from PIL import Image
    select = arts('mlist')
    lamps = [P.lamp(select, colours, 'clearlump_') for colours in P.LAMPS]
    rows = [bar(select.image(name), look.cell[0], empty) for name, empty in look.folders]
    plain, chosen = bar(select.image('listb'), *look.cell), select.image('ca_waku').convert('RGBA').resize(CHOSEN, Image.LANCZOS)
    return [head(arts.home(), look), *rows, plain, chosen, *lamps, *look.gauge(arts), logo(arts('title').image(look.logo))]


def looks():
    import lincle_home as L
    resort = 'mode_in', H.R.FRAME_FROM + 1, (*H.BESIDE, *H.ASTERISKS, 'wave_bottom', 'bubble1', 'bubble2', 'information')
    folders = ('so_clear', 150), ('so_b_difficulty', 150), ('so_b_djlevel', 150), ('so_bemani', 150)
    return {'lincle': Look(folders, (10, 150), (L.FRAME, L.FRAME_FROM + 1, (*L.TITLED, *L.OTHERS, *L.INFORMATION, *L.MOVING)), HEAD, L.TITLE_AT, lincle_gauge, 'logo'),
            'resort_anthem': Look(folders, (10, 150), resort, 46, H.TITLE_AT, resort_gauge, 'rogo')}


def build(contents, arts, name, megamix, work, progress=print):
    P.write(contents, lambda: parts(arts, looks()[name]), name, megamix, work, progress)
