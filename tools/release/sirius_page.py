"""The page of the ISO that START opens (offdisc/launcher/disc_boot.c) as the SIRIUS arcade's song select: page.bin, what its
song wheel is made of from the player's own arcade data, and the words on it, drawn as the names of folders, songs and title
cards are. "PAG1", how many pictures; width, height and place of each; the pictures, 128 = opaque."""
import struct
from pathlib import Path

import arcade_style
import arcade_text as X
import folder_text as FT
import sirius_launcher
import text_native as T
import text_raster as R

FILE = 'skins/menus/%s/page.bin'
FOLDERS = 'RESOLUTION', 'USB CONTROLLERS', 'ACCURACY MODE', 'START GAME'
ACCURACY = [('ARCADE OPTIONS ONLY', FOLDERS[2], state) for state in ('OFF', 'ON')]     # its card, as a song's: what it does, whether it is on
# as cache_builder.c lists them: on the wheel; the title card's genre, title and artist
VALUES = ('480i', ('CLASSIC VIDEO OUTPUT', '480i', 'INTERLACED')), ('480p', ('COMPONENT OUTPUT FULL IMAGE', '480p', 'PROGRESSIVE SCAN')), \
    ('480p (448 lines)', ('COMPONENT OUTPUT CLASSIC IMAGE', '480p', 'PROGRESSIVE SCAN'))
PARTS = 'top', 'resolution', 'usb', 'accuracy', 'start', 'row', 'chosen', 'clear', 'full1', 'full2', 'full3', 'up', 'under', 'line', 'mark', 'logo'          # disc_game.h PG_TOP ..
LAMPS = ('BLUE',), ('BLUE', 'GREEN'), ('GREEN', 'ORANGE'), ('RED', 'BLUE')         # a cleared NORMAL's; a FULL COMBO's, two at a time as the game adds them
PLATES = 'SO_CLEAR', 'SO_B_DIFFICULTY', 'SO_B_DJLEVEL'  # of the first FOLDERS: the arcade's folders of cleared songs, of the difficulties and of the DJ LEVELs
BOSS = 'SO_BOSS2', 12, 281                              # of START GAME: PARALLEL ROTATION's, its left end, a column without a letter
FOLDER_EMPTY, FOLDER_CAP = 250, 14                      # a column of them without a letter; their left end
CELL, EMPTY = 14, 100                                   # of a song's row: its left end, a column beyond the place for its level
WIDE = 284                                              # rows reach the edge of the screen
CHOSEN = 284, 38
CARD = 272, 92
LOGO_SEEN, LOGO = (60, 0, 390, 215), (212, 138)          # the launcher's, as wide as START GAME; the PS2 only makes it jagged when it shrinks it
CARD_AT = 0, 24, 74                                     # the genre's, the title's and the artist's place in it


PICTURES = len(PARTS) + 2 * len(FOLDERS) + 1 + 2 * len(VALUES)


def current(page):
    """Whether page.bin is one that this version of the page is drawn with."""
    return page[:8] == b'PAG1' + struct.pack('<I', PICTURES)


def added(image):
    """What the arcade adds to the picture, as one that is laid over."""
    import numpy as np
    from PIL import Image
    a = np.asarray(image.convert('RGBA')).astype(float)
    light = a[..., :3] * a[..., 3:] / 255
    most = light.max(2, keepdims=True)
    return Image.fromarray(np.concatenate([light * 255 / np.maximum(most, 1), most], 2).round().astype('uint8'), 'RGBA')


def lamp(select, colours, name='CLEARLUMP_'):
    from PIL import Image, ImageChops
    out = None
    for colour in colours:
        image = select.image(name + (colour.lower() if name.islower() else colour)).convert('RGBA')
        light = Image.alpha_composite(Image.new('RGBA', image.size, (0, 0, 0, 255)), image).convert('RGB')
        out = ImageChops.add(out, light) if out else light
    return added(out)


def bar(image, end, empty):
    """A row of the wheel without a word on it."""
    image = image.convert('RGBA')
    out = image.crop((empty, 0, empty + 1, image.height)).resize((WIDE, image.height))
    out.paste(image.crop((0, 0, end, image.height)), (0, 0))
    return out


def coloured(sprite, container):
    """A sprite of a container as a picture."""
    import numpy as np
    from PIL import Image
    w, h, sheet, clear, _ = struct.unpack_from('<3H2B', sprite, 4)
    index = np.frombuffer(sprite, 'uint8', w * h, len(sprite) - w * h).reshape(h, w)
    palette = np.array(container.palette(sheet))
    palette[:, 3] = np.minimum(255, palette[:, 3] * 2)
    palette[clear] = 0
    return Image.fromarray(palette[index].astype('uint8'), 'RGBA')


def words(atlas, megamix):
    """The folders' names, small and large, ACCURACY MODE's card for its large one and when it is on, then of each value the name on the wheel and its card."""
    from PIL import Image
    folders, containers = arcade_style.base_containers(megamix), X.base_containers(megamix)
    label, caption = folders[arcade_style.LABEL_BYTES], folders[arcade_style.CAPTION_BYTES]
    of = lambda made, container: coloured(arcade_style.sprite(*made), container)
    song = lambda name, text: coloured(X.sprite(atlas, name, text, containers), T.Container(containers[X.SPRITES[name][0]]))

    def card(texts):
        picture = Image.new('RGBA', (CARD[0] + 16, CARD[1]))
        for part, text, y in zip(('genre', 'title', 'artist'), texts, CARD_AT):
            line = song(part, text)
            picture.alpha_composite(line, (CARD[0] - line.getbbox()[2], y))
        return picture.crop((0, 0, *CARD))
    off, on = map(card, ACCURACY)
    out = [of(FT.label(label, name), label) for name in FOLDERS]
    out += [off if name == FOLDERS[2] else of(FT.caption(caption, name), caption) for name in FOLDERS] + [on]
    return out + [picture for name, texts in VALUES for picture in (song('wheel', name), card(texts))]


def parts(select, boss, title):
    import sirius_letters
    from PIL import Image
    top = select.image('IN_FRAME1').convert('RGBA')
    top.alpha_composite(sirius_letters.heading('SYSTEM  SETTINGS', 400), (52, 13))
    return [top, *(bar(select.image(name), FOLDER_CAP, FOLDER_EMPTY) for name in PLATES), bar(boss.image(BOSS[0]), *BOSS[1:]), bar(select.image('LISTB'), CELL, EMPTY),
            added(select.image('CA_WAKU').resize(CHOSEN, Image.LANCZOS)), *(lamp(select, colours) for colours in LAMPS),
            *(select.image(name).convert('RGBA') for name in ('M_GAUGE_UP', 'M_GAUGE_UNDER', 'M_GAUGE')), added(select.image('Y_GAUGE')),
            sirius_launcher.logo(title).crop(LOGO_SEEN).convert('RGBa').resize(LOGO, Image.LANCZOS).convert('RGBA')]


def packed(pictures):
    head, pixels = b'PAG1' + struct.pack('<I', len(pictures)), b''
    start = -(-(len(head) + 12 * len(pictures)) // 128) * 128
    for image in pictures:
        head += struct.pack('<3I', image.width, image.height, start + len(pixels))
        pixels += sirius_launcher.ps2(image)
        pixels += bytes(-len(pixels) % 128)
    return head.ljust(start, b'\0') + pixels


def write(contents, pictures, look, megamix, work, progress):
    """contents: the arcade whose fonts the words are drawn with; pictures: gives PARTS."""
    import arcade_font
    said = [*FOLDERS, *(t for card in ACCURACY for t in card), *(t for name, card in VALUES for t in (name, *card))]
    atlas = R.Atlas(Path(arcade_font.atlas(contents, X.ATLAS, Path(work) / 'fonts' / 'page', said) or X.ATLAS).read_bytes())
    out = Path(megamix) / (FILE % look)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(packed(pictures() + words(atlas, megamix)))
    progress('page of the ISO: made')


def build(contents, folder, megamix, work, progress=print):
    import sirius_menus as M
    source = M.sirius_graphics(folder)
    if source:
        write(contents, lambda: parts(*(M.Arcade(source / name) for name in ('mselect', 'boss', 'title'))), 'sirius', megamix, work, progress)
