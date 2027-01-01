"""Song wheel titles coloured by their style.

Every wheel title (container 0x12a, record b8) is drawn from one 256-colour palette, the sheet palette of a/40/29,
shared with EMPRESS's own titles. MEGAMIX renders the other styles' titles grey, as that palette holds only EMPRESS's
grey, pink and cyan. recolour() packs EMPRESS's colours into fewer entries (its texture is remapped to them), gives
every style a short gradient of its colour in the freed ones, and redraws each song's wheel title in its style's
gradient. EMPRESS's own songs filed under an older style (songs/<style>/id_N) have no title file: their sprite in the
container itself (the game's record of song N, field b8) is redrawn there; those in EMPRESS's folder keep its looks.
While the option is off, or their style is left grey, EMPRESS's pink and cyan titles are redrawn in its grey. Installed files keep their pinned identity: a file is changed only while it is the original, and
.megamix/title-colours.json records each (original, coloured) SHA256 pair, which accepted() honours. Originals are kept
under .megamix/title-colours/ (the container's for the tools that need its palette, arcade_text and deferred_text),
so the Builder's option can put them back: .megamix/title-colours.off asks for the grey titles, and
.megamix/title-colours-styles.json holds the colours chosen in its editor and the styles left grey (redrawn from the originals on a change).
Where the songs are those of SIRIUS as a PS2 game, SIRIUS's have the blue of the two SIRIUS songs EMPRESS has itself, also
the large titles of song select, and the older songs' are left grey."""
import hashlib
import json
import os
import struct
from pathlib import Path

CONTAINER = 'a/40/29'
CONTAINER_BYTES = 139264
CONTAINER_SHA = '7976575759d4fd1f4666899066a06c7145450cf1d13c97034d8c12fdfde15a18'
RECORD = '.megamix/title-colours.json'
KEPT = '.megamix/title-colours'
ORIGINAL = KEPT + '/' + CONTAINER
OFF = '.megamix/title-colours.off'
CHOSEN = '.megamix/title-colours-styles.json'
GREY = 'uncoloured'             # its list of styles left grey
APPLIED = '.megamix/title-colours-applied.json'
SEEN = '.megamix/title-colours-seen.txt'   # the song folders as last coloured (fingerprint)
EXE, EXE_TABLE, SONG_RECORD = 'EMPRESS/SLPM_552.21', 0x178bf0, 0x134    # sirius_probe: EMPRESS's song records
WHEEL = 0x12a                   # the wheel titles' container: a song record's +0xb8 is WHEEL << 16 | its sprite
SHADES = 4                      # entries per style: top and bottom of the gradient, then two dimmer ones for edges
GREY_TOP, GREY_BOTTOM = (234,) * 3, (167,) * 3       # the gradient of the grey titles EMPRESS has itself
BLUE = 'sirius'                 # the style with EMPRESS's blue (blue())
DRAWN = 'blue 4'                        # another name when the blue is drawn in another way: installed titles are done again
FAINT = .7                              # of a title's light: a row with no more has only the soft ends of letters
LINE = .35                              # of a title's widest row: fewer pixels are the tails of g, p and y
BLUE_WHEEL, BLUE_LARGE = 0x60, 0x4e     # DOMINION's title in the wheel's container, Bad Maniacs's in the large titles' one
LARGE_LINE = 'S', '12b', 'b0'   # a large title's line in song.txt
LARGE = 'a/21/41'               # the large titles' container
LARGE_BYTES = 505856
LARGE_SHA = '3ff0982c8f370388ab837280735f4e41b2e623026b78182cdca7302f365ef275'
LARGE_SHADES = 12               # entries of its palette for a colour that it does not hold, along the gradient
PREVIEW = {BLUE: (18, 'resort_anthem')}     # a style's songs from the next arcade version have that one's colour, as EMPRESS's home version gave SIRIUS's its blue
TEAL = 0x2fd3d8, ((243, 255, 254), (228, 252, 251), (203, 247, 246), (173, 241, 241), (139, 234, 233), (100, 225, 225), (52, 211, 213), (18, 197, 202),
                  (8, 165, 185), (8, 117, 170), (42, 157, 190), (126, 255, 245))      # that arcade's own: its wheel's, and the rows of its large titles
NATIVE_MIN = 72                 # EMPRESS's own titles keep at least this many; past it each style gets 3 entries

COLOURS = {   # style folder: default colour (a style not listed gets one far from these: auto())
    '1st_style': 0x2f9bff, 'substream': 0xc4c4e0, '2nd_style': 0x2ee6ff, '3rd_style': 0xe8476e,
    '4th_style': 0xff3a2e, '5th_style': 0x9cc4e8, '6th_style': 0xb896ff, '7th_style': 0xc8d4f0,
    '8th_style': 0xff8a1f, '9th_style': 0x3fd0e0, '10th_style': 0x3d66ff, 'red': 0xd81e3a, 'happy_sky': 0x8fd8ff,
    'distorted': 0xe3dc28, 'gold': 0xffd700, 'dj_troopers': 0xb0b84a, 'empress': 0xf58ad6, 'old_version': 0xa8b8d0, 'beatmania_usa': 0x5577ff,
    'sirius': 0x5cd2ff, 'resort_anthem': 0x2fe0c0, 'lincle': 0xffd43b, 'tricoro': 0xff5a4a, 'spada': 0xe0284a,
    'pendual': 0xf07aa8, 'copula': 0xd8f03c, 'sinobuz': 0xd4af37, 'cannon_ballers': 0x34c759, 'rootage': 0xe07b39,
    'heroic_verse': 0xa970ff, 'bistrover': 0xff9500, 'casthour': 0x1fb5c9, 'resident': 0x5ce1e6, 'epolis': 0xf2ff3d,
    'pinky_crush': 0xff4fb0, 'sparkle_shower': 0x9be15d, 'zinrai': 0xc060ff,
}


NAMES = {   # style folder: name, in the editor's order
    '1st_style': '1st style', 'substream': 'substream', '2nd_style': '2nd style', '3rd_style': '3rd style',
    '4th_style': '4th style', '5th_style': '5th style', '6th_style': '6th style', '7th_style': '7th style',
    '8th_style': '8th style', '9th_style': '9th style', '10th_style': '10th style', 'red': 'IIDX RED',
    'happy_sky': 'HAPPY SKY', 'distorted': 'DistorteD', 'gold': 'GOLD', 'dj_troopers': 'DJ TROOPERS',
    'empress': 'EMPRESS', 'old_version': 'OLD VERSION', 'beatmania_usa': 'beatmania (US)', 'sirius': 'SIRIUS', 'resort_anthem': 'Resort Anthem',
    'lincle': 'Lincle', 'tricoro': 'tricoro', 'spada': 'SPADA', 'pendual': 'PENDUAL', 'copula': 'copula',
    'sinobuz': 'SINOBUZ', 'cannon_ballers': 'CANNON BALLERS', 'rootage': 'Rootage', 'heroic_verse': 'HEROIC VERSE',
    'bistrover': 'BISTROVER', 'casthour': 'CastHour', 'resident': 'RESIDENT', 'epolis': 'EPOLIS',
    'pinky_crush': 'Pinky Crush', 'sparkle_shower': 'Sparkle Shower', 'zinrai': 'ZINRAI',
}


OWN = 'ac_'                      # before the folder of an older style's arcade songs, so that it is not the discs' one
# SIRIUS as a PS2 game: the folders of its older songs, one or each style's; grey unless the editor gave them a colour
LEFT_GREY = {'old_version', *(OWN + s for s in list(NAMES)[:list(NAMES).index('old_version')])}


def plain(style):
    return style.removeprefix(OWN)


def order(style):
    """Sort key: the styles named here in their order, then the others by their number (iidx_35) or name."""
    if plain(style) in NAMES:
        return (0, list(NAMES).index(plain(style)), style)
    digits = ''.join(c for c in style if c.isdigit())
    return (1, int(digits) if digits else 9999, style)


def detected(root):
    """The style folders of root whose songs have wheel titles (not custom), in order()."""
    found = {style for _, style in wheel_sprites(root)} | set(native_titles(root).values()) - {'empress'}
    return sorted(found - {'custom'}, key=order)


def auto(taken):
    """A colour as far as possible from taken (deterministic): for a style this table does not know yet."""
    import colorsys
    pool = [int(''.join('%02x' % round(v * 255) for v in colorsys.hls_to_rgb(h / 360, .62, .85)), 16) for h in range(0, 360, 5)]
    far = lambda c: min((sum((a - b) ** 2 for a, b in zip(rgb(c), rgb(t))) for t in taken), default=0)
    return max(pool, key=lambda c: (far(c), -c))


def defaults(styles):
    """{style: default colour} for styles, in order(): the table's, then auto() ones for the others."""
    out = {}
    for style in sorted(styles, key=order):
        out[style] = COLOURS.get(plain(style)) or auto(list(COLOURS.values()) + list(out.values()))
    return out


def read_editor(root):
    try:
        chosen = json.loads((Path(root) / CHOSEN).read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return {}
    return chosen if isinstance(chosen, dict) else {}


def read_grey(root):
    """The style folders whose titles the editor leaves grey."""
    grey = read_editor(root).get(GREY)
    out = {s for s in grey if isinstance(s, str)} if isinstance(grey, list) else set()
    return out | older(root) - set(read_chosen(root))


def older(root):
    """The folders of older songs that SIRIUS as a PS2 game has here."""
    return {s for s in LEFT_GREY if (Path(root) / 'songs' / s / 'index.txt').is_file()}


def is_sirius(root):
    """Whether its songs are those of SIRIUS as a PS2 game."""
    return bool(older(root))


def blue(root):
    """Whether SIRIUS's titles get EMPRESS's own blue."""
    return is_sirius(root) and BLUE not in read_chosen(root) and BLUE not in read_grey(root)


def read_chosen(root):
    out = {}
    for style, value in read_editor(root).items():
        if isinstance(value, str) and len(value) == 7 and value[0] == '#':
            try:
                out[style] = int(value[1:], 16)
            except ValueError:
                pass
    return out


def colours(root, styles=None):
    """{style folder: colour} for styles (root's detected() ones by default): defaults() with the editor's choices."""
    out = defaults(detected(root) if styles is None else styles)
    out.update({k: v for k, v in read_chosen(root).items() if k in out})
    return out


def choose(root, chosen, grey=()):
    """The editor's {style folder: colour} and the styles of it left grey; only what differs from defaults() is kept
    (with the choices for styles not shown now, for when they come back)."""
    base = defaults(chosen)
    keep = {k: v for k, v in read_chosen(root).items() if k not in chosen}
    keep.update({k: v for k, v in chosen.items() if v != base[k] or k in LEFT_GREY and k not in grey and is_sirius(root)})
    for style in LEFT_GREY & set(grey):
        keep.pop(style, None)
    out = {k: '#%06x' % v for k, v in sorted(keep.items())}
    grey = sorted(((read_grey(root) - set(chosen)) | (set(grey) & set(chosen))) - LEFT_GREY)
    if grey:
        out[GREY] = grey
    path = Path(root) / CHOSEN
    if out:
        path.parent.mkdir(parents=True, exist_ok=True)
        write(path, (json.dumps(out, indent=1) + '\n').encode('utf-8'))
    else:
        path.unlink(missing_ok=True)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def rgb(colour):
    return colour >> 16, colour >> 8 & 255, colour & 255


def shades(colour, n=SHADES):
    """Top (lighter) and bottom of the gradient, then the bottom dimmed for antialiased edges (n entries, 3 or 4)."""
    c = rgb(colour)
    top = tuple(round(v + (255 - v) * .45) for v in c)
    dim = (.55, .25) if n == 4 else (.4,)
    return [top, c] + [tuple(round(v * d) for v in c) for d in dim]


def shades_per(styles):
    """Entries per style: SHADES while EMPRESS keeps NATIVE_MIN, else 3."""
    return SHADES if 255 - SHADES * styles >= NATIVE_MIN else 3


def median_cut(colours, n):
    """n weighted means of {rgb: count}, splitting the box with the widest channel spread first (deterministic)."""
    boxes = [sorted(colours.items())]
    while len(boxes) < n:
        spread = lambda b: max(max(c[k] for c, _ in b) - min(c[k] for c, _ in b) for k in range(3))
        b = max((b for b in boxes if len(b) > 1), key=spread, default=None)
        if b is None:
            break
        k = max(range(3), key=lambda k: max(c[k] for c, _ in b) - min(c[k] for c, _ in b))
        b.sort(key=lambda e: (e[0][k], e[0]))
        total, run = sum(w for _, w in b), 0
        for cut, (_, w) in enumerate(b[:-1], 1):
            run += w
            if run * 2 >= total:
                break
        boxes.remove(b)
        boxes += [b[:cut], b[cut:]]
    return [tuple(round(sum(c[k] * w for c, w in b) / sum(w for _, w in b)) for k in range(3)) for b in boxes]


def redraw(px, w, h, clear, palette, stops, near, even=False):
    """Pixels of palette in a gradient through stops over the letters' rows; near finds a colour's entry. even: without
    the letters' own gradient, for stops that are a whole title's rows; the last is at the line the letters stand on."""
    lum = [0 if i == clear else max(palette[i][:3]) for i in px]
    lit = sorted(v for v in lum if v > 96)
    peak = lit[len(lit) * 9 // 10] if lit else 255
    count = [sum(lum[y * w + x] > peak * (.4 if even else .6) for x in range(w)) for y in range(h)]
    rows = [y for y in range(h) if count[y] > (max(count) * LINE if even and y > h // 2 else 0)] or [0]
    cache, out, whole = {}, bytearray(), peak
    for y in range(h):
        if even:
            peak = max(lum[y * w:(y + 1) * w])
            peak = peak if peak > whole * FAINT else whole
        f = max((y - rows[0]) / max(rows[-1] - rows[0], 1), 0)
        if f > 1:                             # tails below the line: its last colour, else back through the gradient
            f = 1 if even else max(2 - f, 0)
        n = min(int(f * (len(stops) - 1)), len(stops) - 2)
        part = f * (len(stops) - 1) - n
        grad = [a + (b - a) * part for a, b in zip(stops[n], stops[n + 1])]
        for x in range(w):
            i = px[y * w + x]
            if i != clear and (y, i) not in cache:
                t = min(lum[y * w + x] / peak, 1)
                cache[y, i] = near([v * t for v in grad])
            out.append(clear if i == clear else cache[y, i])
    return bytes(out)


def pixels_at(container, number):
    """Where a sprite's pixels are in the container's texture chunk, and its size."""
    from text_native import offset
    x0, y0, w, h = container.rects[number]
    return [1024 + offset(x0 + x, y0 + y, container.sizes[0][0]) for y in range(h) for x in range(w)], w, h


def grey_titles(container, raw, numbers=None):
    """Redraw EMPRESS's pink and cyan titles (those of numbers, or all) in its own grey, in raw, the texture chunk."""
    old = container.palette(0)
    clear = next(i for i, p in enumerate(old) if p[3] == 0)
    greys = [i for i, p in enumerate(old) if i != clear and max(p[:3]) - min(p[:3]) <= 8]
    near = lambda c: min(greys, key=lambda i: (abs(old[i][0] - c[0]), i))
    for number in range(len(container.rects)) if numbers is None else numbers:
        at, w, h = pixels_at(container, number)
        px = bytes(raw[a] for a in at)
        bright = [old[i] for i in px if i != clear and max(old[i][:3]) > 150]
        if sum(max(p[:3]) - min(p[:3]) for p in bright) > 12 * len(bright):
            for a, v in zip(at, redraw(px, w, h, clear, old, (GREY_TOP, GREY_BOTTOM), near)):
                raw[a] = v


def blue_rows(container, number):
    """The colours of a title's rows, from its first to its last: those inside its letters, not of their dark edges."""
    w, h, px = container.sprite(number)
    rows = []
    for y in range(h):
        inside = [p[:3] for p in px[y * w:(y + 1) * w] if p[3] and sum(p[:3]) > 250]
        full = max(map(max, inside), default=0) * .75
        inside = [p for p in inside if max(p) >= full]
        if inside:
            rows.append(tuple(sorted(c)[len(inside) // 2] for c in zip(*inside)))
    least = max(map(max, rows)) * FAINT
    return [row for row in rows if max(row) > least]


def toned(stops, colour):
    """A gradient's rows in another colour: its hue, and the colour itself where the gradient is strongest."""
    import colorsys
    hue, strength, light = colorsys.rgb_to_hsv(*(v / 255 for v in (colour >> 16, colour >> 8 & 255, colour & 255)))
    rows = [colorsys.rgb_to_hsv(*(v / 255 for v in stop)) for stop in stops]
    most = max(s for _, s, _ in rows) or 1
    return [tuple(round(v * 255) for v in colorsys.hsv_to_rgb(hue, s * strength / most, v * (1 - (1 - light) * s / most))) for _, s, v in rows]


class Large:
    """Large titles in EMPRESS's blue, which their sheet's palette holds beside the grey, and in `colours` ({style: colour}):
    each of those has LARGE_SHADES entries of the palette, the twins of its closest pairs, so `data` is the container to use."""
    def __init__(self, original, colours=None):
        from text_native import Container, swizzle
        container = Container(original)
        self.sheet = container.rects[BLUE_LARGE][1] >> 10
        self.palette = container.palette(self.sheet)
        self.stops = {BLUE: blue_rows(container, BLUE_LARGE)}
        self.data, self.table, shades = original, bytes(range(256)), {}
        solid = [i for i, p in enumerate(self.palette) if p[3]]
        if colours:
            apart = lambda pair: sum((self.palette[pair[0]][k] - self.palette[pair[1]][k]) ** 2 for k in range(4))
            pairs, twins = sorted(((i, j) for n, i in enumerate(solid) for j in solid[n + 1:]), key=lambda p: (apart(p), p)), {}
            for stays, twin in pairs:
                if len(twins) == LARGE_SHADES * len(colours):
                    break
                if not {stays, twin} & (set(twins) | set(twins.values())):
                    twins[twin] = stays
            self.table = bytes(twins.get(i, i) for i in range(256))
            raw, free = bytearray(container.chunk(self.sheet + 1)), sorted(twins)
            raw[1024:] = raw[1024:].translate(self.table)
            for n, (style, colour) in enumerate(sorted(colours.items())):
                rows = self.stops[style] = TEAL[1] if colour == TEAL[0] else toned(self.stops[BLUE], colour)
                shades[style] = free[n * LARGE_SHADES:(n + 1) * LARGE_SHADES]
                for k, entry in enumerate(shades[style]):
                    shade = rows[round(k * (len(rows) - 1) / (LARGE_SHADES - 1))]
                    raw[swizzle(entry) * 4:swizzle(entry) * 4 + 3] = bytes(shade)
                    self.palette[entry] = (*shade, self.palette[entry][3])
            self.data = with_sheet(original, self.sheet, raw)
        others = lambda style: {i for s, entries in shades.items() if s != style for i in entries}
        nearest = lambda among: lambda c: min(among, key=lambda i: (sum((self.palette[i][k] - c[k]) ** 2 for k in range(3)), i))
        self.near = {style: nearest([i for i in solid if i not in others(style)]) for style in self.stops}

    def sprite(self, data, style=None):
        """A title in its style's colour; one of no such style only without the palette's entries that are other colours now."""
        w, h, sheet, clear, _ = struct.unpack_from('<HHHBB', data, 4)
        if data[:4] != b'SPR1' or sheet != self.sheet or len(data) != 12 + w * h:
            raise ValueError('Not a large title')
        pixels = data[12:].translate(self.table)
        if style in self.stops:
            pixels = redraw(pixels, w, h, clear, self.palette, self.stops[style], self.near[style], even=True)
        elif pixels == data[12:]:
            raise ValueError('Nothing to change')
        return data[:12] + pixels


def with_sheet(original, sheet, raw):
    """A container with another texture for one of its sheets, at the original's size."""
    from bga_codec import lzss_encode
    end, sheets = struct.unpack_from('<2H', original)
    table, head, parts, at = end - 8 * (sheets + 1), bytearray(original[:end]), [], end
    for n in range(sheets + 1):
        count = struct.unpack_from('<I', original, table + 8 * n + 4)[0]
        parts.append(lzss_encode(bytes(raw), 48) if n == sheet + 1 else original[at:at + count])
        struct.pack_into('<I', head, table + 8 * n + 4, len(parts[-1]))
        at += count
    out = bytes(head) + b''.join(parts)
    if len(out) > len(original):
        raise ValueError('The large titles with more colours do not fit their container')
    return out + bytes(len(original) - len(out))


def repacked(original, container, raw):
    """The original container with another texture chunk, at its size."""
    from bga_codec import lzss_encode
    off, n = struct.unpack_from('<HH', original)
    _, meta_at, meta_packed = container.chunks[0]
    packed = lzss_encode(bytes(raw), 48)
    out = original[:off - 8] + struct.pack('<II', len(raw), len(packed)) + original[meta_at:meta_at + meta_packed] + packed
    if n != 1 or len(out) > len(original):
        raise ValueError('Recoloured wheel container does not fit its slot')
    return out + bytes(len(original) - len(out))


def grey_container(original):
    """The original container with every title grey."""
    from text_native import Container
    container = Container(original)
    raw = bytearray(container.chunk(1))
    grey_titles(container, raw)
    return repacked(original, container, raw)


class Plan:
    """The new palette of the original container: EMPRESS's colours, then SHADES entries per style."""
    def __init__(self, original, colours=COLOURS, natives=None, grey=(), blue=()):
        if 255 - 3 * len(colours) < NATIVE_MIN:
            raise ValueError('Too many styles for one wheel palette')
        self.n = shades_per(len(colours))
        from text_native import Container
        self.container = Container(original)
        old = self.container.palette(0)
        w, h = self.container.sizes[0]
        texture = self.container.chunk(1)[1024:1024 + w * h]
        self.clear = next(i for i, p in enumerate(old) if p[3] == 0)
        used = {}
        for i in texture:
            used[i] = used.get(i, 0) + 1
        weights = {}
        for i, p in enumerate(old):
            if i != self.clear:
                weights[p[:3]] = weights.get(p[:3], 0) + used.get(i, 0) + 1
        keep = 255 - self.n * len(colours)
        native = median_cut(weights, keep - 1)
        native = [(0, 0, 0)] + [c for c in native if c != (0, 0, 0)][:keep - 1]
        self.palette = [None] * 256
        free = [i for i in range(256) if i != self.clear]
        for i, c in zip(free, native):
            self.palette[i] = c
        self.style = {}
        rest = free[len(native):]
        self.colours = colours
        for k, name in enumerate(sorted(colours, key=order)):
            self.style[name] = rest[k * self.n:(k + 1) * self.n]
            for i, c in zip(self.style[name], shades(colours[name], self.n)):
                self.palette[i] = c
        for i in rest[len(colours) * self.n:]:
            self.palette[i] = (0, 0, 0)
        self.palette[self.clear] = (0, 0, 0)
        self.old = old
        self.lut = [self.clear if i == self.clear else self.near(p[:3], free[:len(native)]) for i, p in enumerate(old)]
        self.black = free[0]
        self.native = free[:len(native)]
        self.blue = dict.fromkeys(blue, blue_rows(self.container, BLUE_WHEEL) if blue else None)
        self.natives = {k: v for k, v in (natives or {}).items() if v in self.style and k < len(self.container.rects)}
        self.grey = [k for k, v in (natives or {}).items() if v in grey and k < len(self.container.rects)]

    def near(self, c, pool):
        return min(pool, key=lambda i: (sum((self.palette[i][k] - c[k]) ** 2 for k in range(3)), i))

    def container_bytes(self, original):
        from text_native import swizzle
        c = self.container
        raw = bytearray(c.chunk(1))
        grey_titles(c, raw, self.grey)
        for i, p in enumerate(self.palette):
            raw[swizzle(i) * 4:swizzle(i) * 4 + 4] = bytes((*p, 0 if i == self.clear else 128))
        for at in range(1024, len(raw)):
            raw[at] = self.lut[raw[at]]
        old = c.chunk(1)
        for number, style in sorted(self.natives.items()):
            at, w, h = pixels_at(c, number)
            for a, v in zip(at, self.paint(bytes(old[a] for a in at), w, h, self.clear, style)):
                raw[a] = v
        return repacked(original, c, raw)

    def sprite(self, data, style):
        """A wheel title drawn in the original palette, redrawn in style's gradient (or only remapped)."""
        if data[:4] != b'SPR1':
            raise ValueError('Not a wheel sprite')
        w, h, sheet, clear, _ = struct.unpack_from('<HHHBB', data, 4)
        px = data[12:]
        if sheet != 0 or clear != self.clear or len(px) != w * h:
            raise ValueError('Wheel sprite of another palette')
        return data[:12] + self.paint(px, w, h, clear, style)

    def paint(self, px, w, h, clear, style):
        """Pixels of the original palette in style's gradient (or only remapped, for a style without one)."""
        if style in self.blue:
            return redraw(px, w, h, clear, self.old, self.blue[style], lambda c: self.near(c, self.native), even=True)
        entries = self.style.get(style)
        if entries is None:
            return bytes(self.lut[i] for i in px)
        return redraw(px, w, h, clear, self.old, shades(self.colours[style], self.n)[:2], lambda c: self.near(c, entries + [self.black]))


_record = {}


def load(root):
    """Read root's record of coloured files (for accepted)."""
    global _record
    try:
        _record = json.loads((Path(root) / RECORD).read_text(encoding='utf-8'))
    except (OSError, ValueError):
        _record = {}


def accepted(name, row):
    """The coloured SHA256 of a file recorded as row, if this installation coloured it."""
    pair = _record.get(name)
    return (pair[1],) if pair and pair[0] == row['sha256'] else ()


def original(root, name=CONTAINER):
    """The original bytes of the wheel container, or of the large titles', wherever this installation keeps them, or None."""
    size, digest = (CONTAINER_BYTES, CONTAINER_SHA) if name == CONTAINER else (LARGE_BYTES, LARGE_SHA)
    for p in (Path(root) / KEPT / name, Path(root) / '.megamix/title-colours-a-40-29', Path(root) / name, Path(root) / 'EMPRESS' / name):
        if p.is_file() and p.stat().st_size == size:
            data = p.read_bytes()
            if sha(data) == digest:
                return data
    return None


def fingerprint(root):
    """Every song folder's files (name, size, time) and the files colouring reads: unchanged means nothing to do.
    The folder listings carry the sizes and times, so no file is opened."""
    h = hashlib.sha256(DRAWN.encode())
    songs = Path(root) / 'songs'
    try:
        styles = sorted(e.name for e in os.scandir(songs) if e.is_dir())
    except OSError:
        return None
    for style in styles:
        for song in sorted((e.name for e in os.scandir(songs / style) if e.is_dir()), key=str):
            for e in sorted(os.scandir(songs / style / song), key=lambda e: e.name):
                if e.is_file():
                    st = e.stat()
                    h.update(b'%s/%s/%s %d %d\n' % (style.encode(), song.encode(), e.name.encode(), st.st_size, st.st_mtime_ns))
    for name in (CONTAINER, EXE, RECORD, CHOSEN, APPLIED, OFF):
        try:
            st = (Path(root) / name).stat()
            h.update(b'%s %d %d\n' % (name.encode(), st.st_size, st.st_mtime_ns))
        except OSError:
            h.update(name.encode() + b' -\n')
    return h.hexdigest()


def as_last_coloured(root, now=None):
    """Whether the song folders are as they were after the last recolour()."""
    now = now or fingerprint(root)
    try:
        return bool(now) and (Path(root) / SEEN).read_text(encoding='utf-8').strip() == now
    except OSError:
        return False


def wheel_sprites(root, wanted=('S', '12a', 'b8')):
    """[(name, style)] of every song's wheel title (its song.txt "S 12a b8" line), or of those another line names."""
    out = []
    for song in sorted(Path(root).glob('songs/*/*/song.txt')):
        lines = [line.split() for line in song.read_text(encoding='utf-8', errors='replace').splitlines()]
        style = song.parent.parent.name
        version, other = PREVIEW.get(style, (None, None))
        if any(len(f) == 2 and f[0] == 'arcade' and f[1].isdigit() and int(f[1]) // 1000 == version for f in lines):
            style = other
        for f in lines:
            if len(f) == 4 and f[:3] == [*wanted] and '/' not in f[3] and '\\' not in f[3]:
                out.append(((song.parent / f[3]).relative_to(root).as_posix(), style))
    return out


def large_titles(root, colours=None):
    """What draws the large titles, in blue and in `colours`; None without EMPRESS's container of them."""
    data = original(root, LARGE)
    return Large(data, colours) if data else None


def native_titles(root):
    """{container sprite: style} of EMPRESS's own songs, by the style they are filed under (song.txt "id N")."""
    try:
        exe = (Path(root) / EXE).read_bytes()
    except OSError:
        return {}
    out = {}
    for song in sorted(Path(root).glob('songs/*/*/song.txt')):
        for line in song.read_text(encoding='utf-8', errors='replace').splitlines():
            f = line.split()
            if len(f) == 2 and f[0] == 'id' and f[1].isdigit():
                at = EXE_TABLE + int(f[1]) * SONG_RECORD + 0xb8
                handle = struct.unpack_from('<I', exe, at)[0] if at + 4 <= len(exe) else 0
                if handle >> 16 == WHEEL:
                    out[handle & 0xffff] = song.parent.parent.name
    return out


def uncoloured(root, name):
    """A song's file as it was before it got its colour (load first), None if it is not there."""
    path = Path(root) / name
    try:
        data = path.read_bytes()
        return (Path(root) / KEPT / name).read_bytes() if _record.get(name, [None, None])[1] == sha(data) else data
    except OSError:
        return None


def write(path, data):
    tmp = path.with_name(path.name + '.colouring')
    tmp.write_bytes(data)
    os.replace(tmp, path)


def enabled(root):
    return not (Path(root) / OFF).exists()


def enable(root, on):
    """The Builder's option: coloured titles (the default) or MEGAMIX's grey ones from the next recolour()."""
    off = Path(root) / OFF
    if on:
        off.unlink(missing_ok=True)
    else:
        off.parent.mkdir(parents=True, exist_ok=True)
        off.write_bytes(b'')


def save_record(root, record):
    write(Path(root) / RECORD, (json.dumps(record, indent=1, sort_keys=True) + '\n').encode('utf-8'))


def restore(root, progress=print):
    """Put every coloured file back to its kept original."""
    root = Path(root)
    load(root)
    record, done, lost = dict(_record), 0, 0
    for name in sorted(record, key=lambda n: n == CONTAINER):     # the container last: sprites may read its palette
        before, after = record[name]
        if name == CONTAINER and lost:          # titles still coloured need the coloured palette
            continue
        path, kept = root / name, root / KEPT / name
        try:
            now = sha(path.read_bytes())
        except OSError:
            now = None
        if now == after:
            data = (original(root) or b'') if name == CONTAINER else kept.read_bytes() if kept.is_file() else b''
            if sha(data) != before:
                lost += 1
                continue
            write(path, data)
            done += name != CONTAINER
        del record[name]
    save_record(root, record)
    load(root)
    if done:
        progress('Title colours: %d wheel titles back to grey' % done)
    if lost:
        progress('Title colours: %d titles were coloured by a test build that kept no originals; they stay coloured'
                 % lost)
    return done


def looked(root):
    """Remember that nothing is left to do until a song or a choice changes."""
    seen = fingerprint(root)
    if seen:
        write(root / SEEN, (seen + '\n').encode('utf-8'))


def all_grey(root, progress=print):
    """No colours: MEGAMIX's grey titles again, and EMPRESS's own pink and cyan ones grey like them."""
    load(root)
    data, now = original(root), (root / CONTAINER).read_bytes() if (root / CONTAINER).is_file() else b''
    pair = _record.get(CONTAINER)
    done = 0
    if len(_record) > 1 or pair and pair[1] != sha(now) or not pair:
        done = restore(root, progress)
        now = (root / CONTAINER).read_bytes() if now else now
    if data and sha(now) == CONTAINER_SHA:
        grey = grey_container(data)
        (root / ORIGINAL).parent.mkdir(parents=True, exist_ok=True)
        write(root / ORIGINAL, data)
        save_record(root, dict(_record, **{CONTAINER: [CONTAINER_SHA, sha(grey)]}))
        write(root / CONTAINER, grey)
    looked(root)
    load(root)
    return done


def recolour(root, progress=print, batch=64):
    """Colour the wheel titles of the installation at root (again after anything restored originals), or put them
    back while the option is off. Each batch's pairs are recorded and its originals kept before its files change, so a
    stopped run never leaves a coloured file unrecorded."""
    root = Path(root)
    if as_last_coloured(root):
        return 0
    progress('Title colours: checking the wheel titles')
    if not enabled(root):
        return all_grey(root, progress)
    grey = read_grey(root)
    blues = {BLUE} if blue(root) else set()
    chosen = {k: v for k, v in colours(root).items() if k not in grey | blues}
    if blues:
        chosen.update({k: TEAL[0] for _, k in PREVIEW.values() if chosen.get(k) == COLOURS[k]})
    wanted = dict({k: '#%06x' % v for k, v in chosen.items()}, **dict.fromkeys(blues, DRAWN))
    try:
        applied = json.loads((root / APPLIED).read_text(encoding='utf-8'))
    except (OSError, ValueError):
        applied = None
    load(root)
    if _record and applied != wanted:            # other colours chosen: from the originals again
        restore(root, progress)
        load(root)
    record = dict(_record)
    data = original(root)
    if data is None:
        progress('Title colours: the original wheel container is missing; titles left as they are')
        return 0
    try:
        natives = native_titles(root)
        plan = Plan(data, chosen, {k: v for k, v in natives.items() if v != 'empress' or v in grey}, grey, blues)
        tones = {style: chosen[style] for _, style in PREVIEW.values() if blues and style in chosen}
        large = large_titles(root, tones) if blues else None
    except ImportError:
        progress('Title colours: text_native.py / bga_codec.py missing beside megamix.py; titles left as they are')
        return 0
    jobs = []
    container = root / CONTAINER
    now = sha(container.read_bytes()) if container.is_file() else None
    if now == CONTAINER_SHA:
        (root / ORIGINAL).parent.mkdir(parents=True, exist_ok=True)
        write(root / ORIGINAL, data)
    elif record.get(CONTAINER, [None, None])[1] != now:
        progress('Title colours: %s is neither the original nor its coloured form; titles left as they are' % CONTAINER)
        return 0
    coloured = plan.container_bytes(data)          # new colours, or EMPRESS songs filed under another style
    if sha(coloured) != now:
        jobs.append((CONTAINER, CONTAINER_SHA, coloured))
    sprites = [(name, style, plan.sprite) for name, style in wheel_sprites(root)]
    if large:
        if large.data != original(root, LARGE):         # the palette with the other colours: before the titles that use it
            now = sha((root / LARGE).read_bytes()) if (root / LARGE).is_file() else None
            if now not in (LARGE_SHA, record.get(LARGE, [None, None])[1]):
                progress('Title colours: %s is neither the original nor its coloured form; large titles stay blue' % LARGE)
                large = Large(original(root, LARGE))
            elif now != sha(large.data):
                jobs.append((LARGE, LARGE_SHA, large.data))
        sprites += [(name, style, large.sprite) for name, style in wheel_sprites(root, LARGE_LINE) if style in large.stops or large.data != original(root, LARGE)]
    done = 0
    for at in range(0, len(sprites) or 1, batch):
        for name, style, draw in sprites[at:at + batch]:
            try:
                before = (root / name).read_bytes()
            except OSError:
                continue
            digest = sha(before)
            if record.get(name, [None, None])[1] != digest:
                try:
                    jobs.append((name, digest, draw(before, style)))
                except ValueError:
                    pass
        if jobs:
            for name, before, after in jobs:
                record[name] = [before, sha(after)]
                if name != CONTAINER:
                    kept = root / KEPT / name
                    kept.parent.mkdir(parents=True, exist_ok=True)
                    write(kept, (root / name).read_bytes())
            save_record(root, record)
            for name, _, after in jobs:
                write(root / name, after)
            done += sum(name != CONTAINER for name, _, _ in jobs)
            jobs = []
    (root / APPLIED).parent.mkdir(parents=True, exist_ok=True)
    write(root / APPLIED, (json.dumps(wanted, indent=1, sort_keys=True) + '\n').encode('utf-8'))
    looked(root)
    load(root)
    if done:
        progress('Title colours: %d wheel titles coloured by style' % done)
    return done
