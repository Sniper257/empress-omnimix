"""The names of the styles' folders in Resort Anthem as a PS2 game, on the wheel's bar and beside it: the arcade's own pictures. OLD VERSION,
which it has not, is set from the letters of others; SORT BY STYLE is in EMPRESS's, as her other orders are. They bring their colours with them, as the sheets of these containers are made anew."""
import struct

import arcade_style
import sirius_names

FILE, OLD = 'mlist', 'old_version'
STYLES = {**{style: name.lower() for style, name in sirius_names.STYLES.items()}, 'resort_anthem': '18th'}
KINDS = {'label': 'so_', 'caption': 'ss_'}
# {kind: the word's letters: (picture, its letters, those taken)}; how light and full a letter's body is
SET = {'label': ((('so_14th', 'GOLD', 'OLD'),), (('so_all_v', 'ALLVERSION', 'VERSION'),)),
       'caption': ((('ss_14th', 'GOLD', 'OLD'),), (('ss_dif1', 'LEVEL1', 'V'), ('ss_other', 'OTHERS', 'ERS'), ('ss_i_l', 'IJKL', 'I'), ('ss_14th', 'GOLD', 'O'), ('ss_m_p', 'MNOP', 'N')))}
WORDS, BODY = ('OLD', 'VERSION'), 150
EDGE, SPACE = {'label': 1, 'caption': 2}, {'label': 10, 'caption': 12}         # columns round a letter, between the words
OWN = 0xffff                                            # a sprite with its own colours (launcher/main.c, spr_file)


def letters(image, word, edge):
    """{letter: its picture with the edge}: a word whose letters stand apart but for their edges."""
    import numpy as np
    from PIL import Image, ImageFilter
    a = np.asarray(image.convert('RGBA'))
    body = (a[:, :, :3].max(2) > BODY) & (a[:, :, 3] > BODY)
    ends = np.flatnonzero(np.diff(np.concatenate([[0], body.any(0).astype(int), [0]])))
    if len(ends) != 2 * len(word):
        raise ValueError('unknown letters of %s' % word)
    out = {}
    for c, x0, x1 in zip(word, ends[::2], ends[1::2]):
        own = np.zeros(body.shape, np.uint8)
        own[:, x0:x1] = body[:, x0:x1] * 255
        near = Image.fromarray(own).filter(ImageFilter.MaxFilter(5))         # without its neighbours' edges
        out[c] = Image.composite(image, Image.new('RGBA', image.size), near).crop((x0 - edge, 0, x1 + edge, image.height))
    return out


def old_version(art, kind):
    from PIL import Image
    edge, height = EDGE[kind], art.image(KINDS[kind] + '14th').height
    out, x = Image.new('RGBA', (640, height)), 0
    for word, sources in zip(WORDS, SET[kind]):
        have = {c: i for name, of, take in sources for c, i in letters(art.image(name), of, edge).items() if c in take}
        for c in word:
            part = Image.new('RGBA', out.size)
            part.paste(have[c], (x, 0))
            out = Image.alpha_composite(out, part)
            x += have[c].width - edge
        x += SPACE[kind]
    return out.crop((0, 0, x - SPACE[kind] + edge, height))


def sprites(images):
    """Launcher sprites that share one set of colours."""
    import native_anim
    import numpy as np
    import text_native
    colours, index = native_anim.quantized(np.concatenate([np.asarray(i.convert('RGBA')).reshape(-1, 4) for i in images]))
    colours, index = colours.astype(int), index.astype(np.uint8)
    clear = int(np.flatnonzero(colours[:, 3] == 0)[0])
    colours[:, 3] = (colours[:, 3] * 128 + 127) // 255
    stored = np.empty((256, 4), np.uint8)
    stored[[text_native.swizzle(i) for i in range(256)]] = colours
    out, at = [], 0
    for image in images:
        w, h = image.size
        out.append(b'SPR1' + struct.pack('<3H2B', w, h, OWN, clear, 0) + index[at:at + w * h].tobytes() + stored.tobytes())
        at += w * h
    return out


def sort_by_style(originals, art):
    """Its row on the arcade's bar, and its title."""
    import resort_select
    from PIL import Image
    from text_native import Container

    def coloured(cont, data):
        w, h, sheet = struct.unpack_from('<3H', data, 4)
        palette = [(*c[:3], min(255, 2 * c[3])) for c in cont.palette(sheet)]
        image = Image.new('RGBA', (w, h))
        image.putdata([palette[i] for i in data[12:12 + w * h]])
        return image
    wheel, screen = Container(originals[0]), Container(originals[303])
    row = coloured(wheel, arcade_style.sort_row(wheel))
    return resort_select.bar(row, art.image('so_' + resort_select.OWN_BARS[arcade_style.SORT_BAR])), coloured(screen, arcade_style.sort_title(screen))


def made(arts, originals, own={}):
    """{file: bytes}. own: {a later style: its picture's name}."""
    art, out = arts(FILE), {}
    for kind, prefix in KINDS.items():
        images = {style: art.image(prefix + name) for style, name in {**STYLES, **own}.items()}
        images[OLD] = old_version(art, kind)
        out.update(zip((sirius_names.FILE % (style, kind) for style in images), sprites(list(images.values()))))
    out.update((name, *sprites([image])) for name, image in zip(arcade_style.SORT_FILES, sort_by_style(originals, art)))
    return out
