"""The Qpros of Lincle's PS2 game (offdisc/qpro.c): the arcade's parts, qp_*.bin, freely mixed as there. A figure is a number
in each of five kinds. Every part is made into a sheet of its own with all its pictures at fixed places, so that dressing is
reading five pieces of one file; the arcade's one clip for all of them, qp_motion, becomes a table of corners, since its parts
are narrowed after they are turned and so are slanted, which the game's own drawing cannot do.

  qpro.bin                      what is there (a bit a place, in the order of KINDS), then from FIRST on every place's sheet
  dellar.if                     DELLAR's digits and word, from the kingdom's map (offdisc/dellar.c)
  shop.if, shop.bin             the same with an empty sheet, and the large pictures for it (lincle_shop.py)
  qproscreen.if                 the screen where a player dresses (lincle_qpro_screen.py)
  qpro1.if, qpro2.if            the empty sheets of one and of two figures with their sprites, and the table of corners
"""
import struct

import native_anim as N
from arcade_frame import encoded_chunk

KINDS = 'head', 'hair', 'face', 'hand', 'body'
# the program's tables of 2012-09-03 (10139ca0 on): the names of the files in the order of their numbers
PARTS = {
    'head': 'kihon oni ohinasama gakuran kodomo wedding bikini1 summer miko witch fall santa jirocho gosurori1 gosurori2 prince outerwall1 '
            'outerwall2 outerwall3 outerwall4 outerwall5 goyoku taida aegis army niso goman shitto cuvelia mermaid2 pinkrose gigadeli ameto2 '
            'hockeymask jubeat concierge',
    'hair': 'kihon yukidaruma oni ohinasama gakuran kodomo wedding bikini1 summer miko witch fall santa jirocho bushi1 gosurori1 gosurori2 '
            'butler prince darkknight superstar celica1 erika1 shikiyoku goyoku boshoku mermaid1 aegis anagrams meranko army niso goman1 goman2 '
            'stn1 stn2 beast cybele cuvelia mermaid2 gigadeli pumpkin ameto1 ameto2 tsugaru1 tsugaru2 celica2 erika2 uchusenso jubeat_m pastel',
    'face': 'b_kihon b_jirocho b_kiriri b_nirami g_fuan g_kihon g_taleme s_superstar s_celica s_erika s_shikiyoku s_goyoku s_mermaid1 s_aegis '
            's_meranko s_army1 s_army2 s_niso s_goman s_stn s_cuvelia s_gigadeli s_ameto1 s_ameto2 s_tsugaru s_uchusenso',
    'hand': 'kihon yukidaruma oni ohinasama gakuran kodomo wedding bikini1 summer miko witch fall santa jirocho bushi1 gosurori1 gosurori2 '
            'prince darkknight superstar ice gohei rod celica1 erika1 shikiyoku goyoku taida boshoku mermaid1 meranko anagrams army niso shitto '
            'stn beast cybele cuvelia mermaid2 pinkrose gigadeli manmos bat ameto1 ameto2 tsugaru1 tsugaru2 redhammer oden kyaronmace celica2 '
            'erika2 uchusenso tolance earth01 earth02 pastel',
    'body': 'kihon yukidaruma oni ohinasama gakuran kodomo wedding bikini1 summer miko witch fall santa jirocho bushi1 gosurori1 gosurori2 '
            'butler prince darkknight superstar celica1 erika1 shikiyoku goyoku taida boshoku mermaid1 aegis meranko anagrams army niso goman '
            'shitto stn beast cybele cuvelia mermaid2 pinkrose gigadeli ameto1 ameto2 tsugaru1 tsugaru2 celica2 erika2 uchusenso jubeat '
            'jubeat_m pastel'}
PARTS = {kind: tuple(names.split()) for kind, names in PARTS.items()}
# July's set and one costume of the kingdom are swimwear: never read. Their places stay for the player's own pictures.
LEFT_OUT = {'head': ('bikini1',), 'hair': ('bikini1',), 'hand': ('bikini1',), 'body': ('bikini1', 'shikiyoku')}
# each kind's sheet, 8-bit pages wide, and its pictures there: name in the clip: place, size
SHEETS = {
    'head': ((128, 96), {'head': (0, 0, 80, 83)}),                      # two are larger than the clip's 80 x 80
    'hair': ((128, 208), {'hair_b': (0, 0, 80, 120), 'hair_f': (0, 121, 80, 80)}),
    'face': ((256, 64), {'face_neutral': (0, 0, 56, 58), 'face_attack': (57, 0, 56, 58), 'face_damage': (114, 0, 56, 58)}),
    'hand': ((128, 112), {'hand_r': (0, 0, 50, 100), 'hand_l': (51, 0, 46, 100)}),
    'body': ((256, 80), {'body_b': (0, 0, 74, 80), 'body_f': (75, 0, 80, 64), 'arm_r': (156, 0, 30, 60), 'arm_l': (187, 0, 40, 60),
                         'leg_l': (228, 0, 24, 36), 'leg_r': (228, 37, 22, 34)})}
BYTES = {kind: 1024 + w * h for kind, ((w, h), _) in SHEETS.items()}
FIRST = 2048
SPRITES = tuple(name for kind in KINDS for name in SHEETS[kind][1])     # of a figure; qpro.c has their numbers
ORDER = 'hair_b', 'body_b', 'arm_r', 'hand_r', 'leg_r', 'leg_l', 'body_f', 'face_neutral', 'hair_f', 'head', 'arm_l', 'hand_l'     # back to front
MOTION, FRAMES, TURNS = 'qp_motion', 100, (59, 89, 99)                  # neutral 60, attack 30, damage 10; where its scripts go back to neutral
BOX = 90, 120                                                           # the clip is cut there in every pose
FIGURES = 2


def there(kind, name, read):
    """A part's pictures {name in the clip: image}, None = the arcade's folder has no such file."""
    from older_frames import Txp2
    if name in LEFT_OUT.get(kind, ()):
        return None
    try:
        data = read('qp_%s_%s' % (name, kind))
    except OSError:
        return None
    return {n[3:]: image.convert('RGBA') for n, image in Txp2(data).r.textures.items() if n.startswith('qp_')}


def sheet(kind, pictures):
    """A part as it lies in the game's memory: palette and pixels."""
    size, places = SHEETS[kind]
    images = [pictures[name].crop((0, 0, w, h)) if name in pictures else None for name, (_, _, w, h) in places.items()]
    shown = [(at[:2], image) for at, image in zip(places.values(), images) if image]
    if not shown:
        raise ValueError('unknown part')
    return N.sheet(size, [at for at, _ in shown], [image for _, image in shown])


def corners(file):
    """[[(three corners of the picture's sprite: 0,0  w,0  0,h) for each of ORDER] for each frame], in 1/16 pixel."""
    from afp_native import Clips
    clip = file.r.swfs[MOTION]
    for n in TURNS:
        clip.tags[clip.frames[n].start_tag_offset].bytecode.actions.clear()
    places = {name: at for _, pictures in SHEETS.values() for name, at in pictures.items()}
    out = []
    for frame in Clips(file).traced(MOTION):
        names = tuple(d.name[3:] for d in frame)
        if names != ORDER:
            raise ValueError('unknown ' + MOTION)
        out.append([])
        for d in frame:
            (ax, ay), (bx, by), (cx, cy), _ = d.corners
            w, h = file.r.textures[d.name].size
            _, _, own_w, own_h = places[d.name[3:]]     # the clip's picture may be smaller than what is put in: it grows from its corner
            right, down = own_w / w, own_h / h
            out[-1].append(tuple(round(16 * v) for v in (ax, ay, ax + (bx - ax) * right, ay + (by - ay) * right, ax + (cx - ax) * down, ay + (cy - ay) * down)))
    if len(out) != FRAMES:
        raise ValueError('unknown ' + MOTION)
    return out


def drawn(pictures, frame, zoom=1., face='neutral'):
    """A figure, or what of it these pictures are, in its box: frame of `corners`. For small pictures, the Builder's preview and tests."""
    from PIL import Image
    size = round(BOX[0] * zoom), round(BOX[1] * zoom)
    out = Image.new('RGBA', size)
    places = {name: at for _, shown in SHEETS.values() for name, at in shown.items()}
    for name, corner in zip(ORDER, frame):
        name = 'face_' + face if name.startswith('face') else name
        if name not in pictures:
            continue
        _, _, w, h = places[name]
        x, y, x1, y1, x2, y2 = (v * zoom / 16 for v in corner)
        a, b, c, d = (x1 - x) / w, (y1 - y) / w, (x2 - x) / h, (y2 - y) / h
        k = a * d - b * c
        layer = pictures[name].crop((0, 0, w, h)).transform(size, Image.AFFINE, (d / k, -c / k, (c * y - d * x) / k, -b / k, a / k, (b * x - a * y) / k), Image.BICUBIC)
        out.alpha_composite(layer)
    return out


def numbered(sizes, rects, sheets, more=b''):
    """A container of sprites alone: rects (x, y + 1024 * sheet, w, h); more: what comes where others have the table of their animations."""
    native = N.Native.__new__(N.Native)
    native.sprites = []
    chunks = [native.meta(sizes, rects, [], more), *sheets]
    packed = [encoded_chunk(chunk) for chunk in chunks]
    return (struct.pack('<2H', 4 + 8 * len(chunks), len(sizes)) + b''.join(struct.pack('<2I', len(c), len(p)) for c, p in zip(chunks, packed)) + b''.join(packed))


def container(figures, motion):
    """The sheets of so many figures, empty, their sprites, and the table of corners."""
    sizes = [SHEETS[kind][0] for _ in range(figures) for kind in KINDS]
    rects = [(x, y + 1024 * (f * len(KINDS) + k), w, h) for f in range(figures) for k, kind in enumerate(KINDS) for x, y, w, h in SHEETS[kind][1].values()]
    return numbered(sizes, rects, [bytes(1024 + w * h) for w, h in sizes], b''.join(struct.pack('<6h', *corner) for frame in motion for corner in frame))


def plus(digit):
    """A plus sign in the manner of the arcade's digits, which have none: white in a black border."""
    from PIL import Image, ImageDraw
    image = Image.new('RGBA', digit.size)
    draw = ImageDraw.Draw(image)
    w, h = digit.size
    x, y = w // 2, h // 2
    for grown, colour in (1, (0, 0, 0, 255)), (0, (255, 255, 255, 255)):
        draw.rectangle((x - 3 - grown, y - 1 - grown, x + 2 + grown, y + grown), colour)
        draw.rectangle((x - 1 - grown, y - 3 - grown, x + grown, y + 2 + grown), colour)
    return image


def purse(pictures, sheet=()):
    """The container of dellar.c: ten digits, the word, a plus sign; sheet: the size of an empty one behind them, a sprite as well."""
    digits = [pictures['cd_num%d' % n].convert('RGBA') for n in range(10)]
    images = [*digits, pictures['w_deraa'].convert('RGBA'), plus(digits[0])]
    w, h, places = N.packed(tuple(image.size for image in images))
    return numbered([(w, h), *sheet], [*((*at, *image.size) for at, image in zip(places, images)), *((0, 1024, *size) for size in sheet)],
                    [N.sheet((w, h), places, images), *(bytes(1024 + a * b) for a, b in sheet)])


def made(read, mould, play, arts, own=lambda kind, name: None, at=lambda name: None):
    """{file: bytes}. mould, play, arts: as lincle_shop.made. read: a file of the arcade's data/graphic by its name; own: the player's pictures for a part that is not there."""
    from concurrent.futures import ThreadPoolExecutor

    import lincle_qpro_screen
    import lincle_shop
    from older_frames import Txp2
    motion = corners(Txp2(read('qp_main')))
    places = [(kind, name) for kind in KINDS for name in PARTS[kind]]

    def part(place):
        pictures = there(*place, read) or own(*place)
        return pictures and (sheet(place[0], pictures), lincle_qpro_screen.small(pictures, place[0], motion[0]))
    at('Qpros: %d parts' % len(places))
    with ThreadPoolExecutor(2) as pool:
        parts = list(pool.map(part, places))
    sheets = [p and p[0] for p in parts]
    icons, views = lincle_shop.made(mould, play, arts)
    digits = Txp2(read('boss_phase1')).r.textures
    bits = sum(1 << n for n, s in enumerate(sheets) if s).to_bytes(FIRST, 'little')
    return {'qpro.bin': bits + b''.join(s or bytes(BYTES[kind]) for s, (kind, _) in zip(sheets, places)),
            lincle_qpro_screen.FILE: lincle_qpro_screen.made(mould, arts, [p and p[1] for p in parts], icons),
            'dellar.if': purse(digits), 'shop.if': purse(digits, (lincle_shop.VIEW,)), 'shop.bin': views,
            **{'qpro%d.if' % n: container(n, motion) for n in range(1, FIGURES + 1)}}
