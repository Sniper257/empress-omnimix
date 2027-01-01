"""What Lincle as a PS2 game shows after the results when something was won (offdisc/popup.c): the arcade's own window, `title` can now be
played in Lincle (lincle_5.bin, clip open), at its place over a picture of its results that is darkened by half, as there. What opens in
CUSTOMIZE, which the arcade leaves to its network, has the window without its words, and ours in it."""
from pathlib import Path

import lincle_customize
import lincle_screens
import lincle_titles
import older_frames
import resort_screens
import sirius_popups as P

# in the order of launcher/courses.h
EVENTS = 19026, 19009, 19004, 19042, 19016, 19030, 19033, 19007, 19002, 19061, 19062, 19063, 19064, 19065, 0, 0, 7013, 8019, 9046, 10005, 15030, 19031, 19008, 0
HOME_SONGS = 11                                         # places in front of them, for the home version's own
WINDOW, GROUNDS = 'lincle_5', ['result_gaugelevel%d' % n for n in range(1, 7)]
FILES = WINDOW, *GROUNDS, *('gmframe%d' % n for n in older_frames.LINCLE.values())
SHADE = .5
WINDOW_AT, TITLE_AT = (93, 197), (225, 257)             # as the clip stands; the middle of its title
TITLE_ROOM, GREY = (205, 14), (82, 82, 82)              # of the arcade's pictures of its titles
EDGES, INSIDE = 24, 240                                 # the window's ends, a column without a word
FRAME, FRAME_AT = (320, 240), 30                        # the picture of a frame, over the window when that stands at
LOWER = 290


def ground(arts, k):
    from PIL import Image
    back = P.whole(arts(GROUNDS[k % len(GROUNDS)]).image('bg00')).convert('RGB')
    return Image.blend(back, Image.new('RGB', back.size), SHADE).convert('RGBA')


def pressed(title):
    """A song's title as dark letters on the window: what is light in it, without its edge and shadow."""
    from PIL import Image, ImageChops
    ink = ImageChops.multiply(title.convert('RGB').convert('L'), title.getchannel('A'))
    ink = ink.crop(ink.point(lambda v: 255 * (v > 60)).getbbox())
    zoom = min(1, TITLE_ROOM[0] / ink.width, TITLE_ROOM[1] / ink.height)
    ink = ink.resize((max(1, round(ink.width * zoom)), max(1, round(ink.height * zoom))), Image.LANCZOS)
    out = Image.new('RGBA', ink.size, GREY + (0,))
    out.putalpha(ink)
    return out


def empty(window):
    """The window without its words."""
    out = window.copy()
    out.paste(window.crop((0, 0, EDGES, window.height)))
    column = window.crop((EDGES, 0, EDGES + 1, window.height))
    out.paste(column.resize((window.width - 2 * EDGES, window.height)), (EDGES, 0))
    return out


def pictures(arts, folders, containers):
    """(its number, picture), one after the other."""
    art, titles = arts(WINDOW), lincle_titles.Titles()
    window = art.image('open_bg_0').convert('RGBA')
    (x, y), (middle, line) = WINDOW_AT, TITLE_AT
    for k, number in enumerate(EVENTS):
        if number in folders:
            title = pressed(P.lettering((folders[number] / 'title.spr').read_bytes(), containers['title']))
            out = ground(arts, k)
            out.alpha_composite(window, (x, y))
            out.alpha_composite(title, (middle - title.width // 2, line - title.height // 2))
            yield HOME_SONGS + k, out
    frames = {name: older_frames.txp2([arts.read('gmframe%d' % n)], name)[0][0] for name, n in list(older_frames.LINCLE.items())[1:]}
    won = [(name, None) for name in lincle_customize.NARRATORS.values()] + [('Play Frame', picture) for picture in frames.values()]
    for k, (name, frame) in enumerate(won):
        out, top = ground(arts, k), LOWER if frame else y
        if frame:
            shown = P.whole(frame).resize(FRAME, 1)
            left = (out.width - FRAME[0]) // 2
            out.paste((255, 255, 255), (left - 1, FRAME_AT - 1, left + FRAME[0] + 1, FRAME_AT + FRAME[1] + 1))
            out.paste(shown, (left, FRAME_AT))
        out.alpha_composite(empty(window), (x, top))
        for word, height, down in (name, 20, 30), ('Customize', 11, 58):
            word = titles.written(word, height=height)
            out.alpha_composite(word, ((out.width - word.width) // 2, top + down - word.height // 2))
        yield HOME_SONGS + len(EVENTS) + k, out


def build(folder, megamix, progress=print):
    from arcade_import import lincle_graphics
    source = lincle_graphics(folder)
    if source:
        P.made(Path(megamix), {*EVENTS} - {0}, [source / (name + '.bin') for name in FILES],
               [m.__file__ for m in (lincle_customize, lincle_titles, older_frames, resort_screens)] + [__file__],
               lambda *found: pictures(lincle_screens.Arts.of(source), *found), progress)
