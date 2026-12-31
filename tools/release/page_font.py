"""The letters of the ISO's page for USB controllers (offdisc/launcher/disc_boot.c): sirius_letters' headings, small, on one sheet for the PS2."""
import struct

SHEET, CELL, FONT_AT = 512, 32, 1024                    # disc_game.h DG_FONT_W, DG_FONT_CELL, DG_FONT_AT
HIGH, WIDE = 12, .98                                    # the capitals; how wide against the headings'
SPACE, EDGE = 2, 2
FIRST, LAST = 32, 126
TOP, FOOT = (255, 255, 255), (150, 196, 232)            # from the top of a letter to its foot
DARK = 8, 22, 46


def letter(c):
    """A character's picture in a cell, with room for its dark edge; how far the next one is."""
    import numpy as np
    from PIL import Image, ImageFilter
    import sirius_letters as L
    c = c.upper()
    shape = L.head(c if c in L.HEADS else ' ')
    size = max(1, round(shape.width / L.FINE * HIGH / L.HEADING * WIDE)), HIGH
    if not shape.getbbox():
        return Image.new('RGBA', (1, CELL)), size[0]
    solid = Image.new('L', (size[0] + 2 * EDGE, CELL))
    solid.paste(shape.resize(size, Image.LANCZOS), (EDGE, (CELL - HIGH) // 2))
    around = solid.filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.GaussianBlur(.7))
    at = np.clip((np.arange(CELL) - (CELL - HIGH) // 2) / (HIGH - 1), 0, 1)[:, None, None]
    colour = np.array(TOP) * (1 - at) + np.array(FOOT) * at
    ink, edge = (np.asarray(i, float)[..., None] / 255 for i in (solid, around))
    edge = edge * .85 * (1 - ink)
    alpha = ink + edge
    out = np.concatenate([(colour * ink + np.array(DARK) * edge) / np.maximum(alpha, 1e-6), alpha * 255], 2)
    return Image.fromarray(out.round().clip(0, 255).astype('uint8'), 'RGBA'), size[0] + SPACE


def packed():
    """The file in GAME.BIN, disc_game.h's struct dg_font: the sheet's height; x, y, width, where it starts and how far the
    next one is of every character; from FONT_AT on the pixels with the GS's opacity."""
    from PIL import Image
    from sirius_launcher import ps2
    x = y = 0
    placed, table = [], b''
    for code in range(FIRST, LAST + 1):
        image, step = letter(chr(code))
        if x + image.width > SHEET:
            x, y = 0, y + CELL
        placed.append((image, (x, y)))
        table += struct.pack('<5h', x, y, image.width, -EDGE if image.width > 1 else 0, step)
        x += image.width
    sheet = Image.new('RGBA', (SHEET, y + CELL))
    for image, at in placed:
        sheet.paste(image, at)
    return (struct.pack('<I', sheet.height) + table).ljust(FONT_AT, b'\0') + ps2(sheet)
