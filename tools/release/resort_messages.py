"""The memory card's messages (container 198), the page for one player only, the page between the makers' logos and the small windows of
Resort Anthem as a PS2 game: EMPRESS's own lettering, before the sunset that the arcade has behind its WARNING, its own name in the messages."""
import native_anim as N
import resort_home
import sirius_traces
import sirius_warning

MESSAGES, NAME = 198, '8 RESORT ANTHEM'
SUNSET, DIM, BROWN, MARK = ('mode', 'mode_decide_bg'), (.54, .45, .39), (60, 24, 8), (255, 190, 40)
ABOVE = 52                                              # the exclamation mark over its WARNING
SMALL = 170                                             # rows down to the end of that page's small lettering
WINDOWS = 310, 438, 447                                 # the pause menu, TUTORIAL's window, texts


def sky(arts):
    return sirius_warning.dimmed(arts(SUNSET[0]).image(SUNSET[1]).crop((0, 0, 640, 480)), DIM)


def whole(words):
    """Lettering without the dots that EMPRESS's drawing behind it leaves."""
    from PIL import Image, ImageFilter
    near = words.filter(ImageFilter.BoxBlur(4)).point(lambda v: 255 * (v > 60))
    near.paste(255, (0, 0, words.width, SMALL))         # WARNING has thin letters
    return Image.composite(words, Image.new('L', words.size), near)


def dark(size):
    from PIL import Image
    return Image.new('RGBA', size)


def made(originals, arts, found=None):
    """{container: bytes}. found: the disc's page about a bright room, for the one between the makers' logos (sirius_warning.page)."""
    page = sky(arts)
    drawn = {0: sirius_traces.warning(page.copy, MARK, BROWN, whole, ABOVE),
             **{n: sirius_traces.renamed(at, n < 3, NAME) for n, at in sirius_traces.NAME_AT.items()}}
    out = {MESSAGES: N.repainted(originals[MESSAGES], resort_home.own_colours, drawn)}
    for number in WINDOWS:
        pictures = sirius_traces.painted(number, None, dark)
        out[number] = N.repainted(originals[number], resort_home.own_colours, pictures) if pictures else N.tinted(originals[number], resort_home.own_colours)
    if found:
        out[sirius_warning.CONTAINER] = sirius_warning.written(originals[sirius_warning.CONTAINER], page, found)
    return out
