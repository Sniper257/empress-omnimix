"""What SIRIUS PS2 shows after the results when a song or a play frame was won (offdisc/popup.c), as EMPRESS announces her secret
songs: a picture of the whole screen, the SIRIUS arcade's own, with the song's title and artist from its folder in MEGAMIX."""
import hashlib
from pathlib import Path

import arcade_text
import native_anim as N
import older_frames
import sirius_gallery
import sirius_globe
import sirius_items
import sirius_letters as L
import sirius_menus as M
import text_native as T
import title_colours
from wheel_titles import arcade_number

OUT, FILE = 'skins/popups', 'popup%d.if'
SIZE = 640, 480
# in the order of launcher/courses.h: the home version's songs, those of the events, the frames, PARTY MODE's, the rewards
HOME = {31233: ('life', 'LIFE_MUSIC_BG_5'), 31259: ('life', 'LIFE_MUSIC_BG_4'), 29217: ('life', 'LIFE_MUSIC_BG_3'), 27203: ('hiscore', 'ALL_BG02'),
        30017: ('expert', 'BG'), 21265: ('result', 'FAILEDBG'), 29068: ('tutorial', 'DE_BG'), 28210: ('life', 'LIFE_MUSIC_BG_6'),
        31257: ('life', 'LIFE_MUSIC_BG_1'), 31103: ('tu_total', 'LO_BG'), 33060: ('life', 'LIFE_MUSIC_BG_2')}
GLOBE = 27203, 30017                                    # plain ones: the star globe before them
GLOBE_VIEWS = 0, 90
STYLES = ('IIDX RED', 'iidx_red'), ('HAPPY SKY', 'happy_sky'), ('DISTORTED', 'distorted'), ('GOLD', 'gold'), ('DJ TROOPERS', 'dj_troopers')
EVENTS = 17048, 17055, 17056, 17017, 17047, 17057, 17058, 17009, 17050, 17059, 17060, 17006, 17049, 17061, 17062, 17044, 17040, 17063, 17064, 17024, 17016, 17041, 17022, 18032
LATE = {17016: 'ONE MORE EXTRA STAGE', 17041: 'EXTRA STAGE', 17022: 'EXTRA STAGE', 18032: 'ONE MORE EXTRA STAGE'}
# What winning PARTY MODE's last event opens, after the frames: its stage with the two who sing it and others from the story, from the back
PARTY, PARTY_FOLDER = 17001, 'life_end_ev6'
PARTY_CAST = ('CHARA_SAYA_1', 20, 60), ('CHARA_SHILOW_NIKKA', 420, 60), ('CHARA_ERIKA_WARAI_RYOME', 300, 40), ('CHARA_CELICA_OWARAI', 130, 40)
# CUSTOMIZE's that a song opens, last: its lane covers, the select musics
COVERS = (17033, 9), (17030, 12), (17025, 22), (17027, 23), (17000, 27)
MUSICS = (17004, 'TAKA'), (17008, 'L.E.D.'), (17013, 'SUPER STAR'), (17016, 'GALDEIRA')
TOP, SMALL = 322, 13                                    # of the words; the height of the small ones
CONTAINERS = {'title': 'title', 'artist': 'artist'}


def lettering(data, container):
    """A song's title picture (SPR1: size, sheet of the palette, the clear colour, pixels)."""
    from PIL import Image
    if data[:4] != b'SPR1':
        raise ValueError('not a title')
    wide, high, sheet = (int.from_bytes(data[k:k + 2], 'little') for k in (4, 6, 8))
    palette = container.palette(sheet)
    image = Image.frombytes('RGBA', (wide, high), b''.join(bytes((*palette[v][:3], min(palette[v][3] * 2, 255) if v != data[10] else 0)) for v in data[12:12 + wide * high]))
    return image.crop(image.getchannel('A').getbbox())


def small(words):
    from PIL import Image
    return L.written(words, [(255, 255, 255)] * L.HEIGHT, SMALL, 1.5).convert('RGBA')


def announced(back, lines, top=TOP):
    """The picture with lines in the middle, (image, gap above it), a soft shadow behind them."""
    from PIL import Image, ImageFilter
    layer, y = Image.new('RGBA', SIZE), top
    for image, gap in lines:
        if image.width > SIZE[0] - 40:
            image = image.resize((SIZE[0] - 40, image.height), Image.LANCZOS)
        y += gap
        layer.alpha_composite(image, ((SIZE[0] - image.width) // 2, y))
        y += image.height
    shadow = Image.new('RGBA', SIZE)
    shadow.putalpha(layer.getchannel('A').filter(ImageFilter.MaxFilter(7)).filter(ImageFilter.GaussianBlur(5)))
    out = back.convert('RGBA')
    for part in shadow, shadow, layer:
        out.alpha_composite(part)
    return out


def whole(image):
    from PIL import Image
    out = Image.new('RGBA', SIZE, (0, 0, 0, 255))
    out.alpha_composite(image.convert('RGBA'), ((SIZE[0] - image.width) // 2, (SIZE[1] - image.height) // 2))
    return out


def songs(megamix, numbers):
    """{arcade number: its folder}"""
    return {n: song.parent for song in sorted((megamix / 'songs').glob('*/*/song.txt')) for n in [arcade_number(song)] if n in numbers}


def frame(source, name):
    folder = source / ('gmframe%d' % older_frames.SIRIUS[name])
    return older_frames.sirius([(folder / f).read_bytes() for f in ('0.gcz', 'system.idx')], name)[0][0].convert('RGBA')


def pictures(source, folders, containers):
    """(its number, picture), one after the other."""
    from PIL import Image, ImageChops, ImageEnhance, ImageFilter
    arcades = {}

    def art(folder, name):
        if folder not in arcades:
            arcades[folder] = M.Arcade(source / folder)
        return whole(arcades[folder].image(name))

    def song(back, head, number):
        title, artist = (lettering((folders[number] / (k + '.spr')).read_bytes(), containers[k]) for k in CONTAINERS)
        return announced(back, [(small(head), 0), (title, 7), (artist, 9)])
    styles = ['BG_VER%d' % n for n in sirius_gallery.VERSIONS]
    for k, (number, place) in enumerate(HOME.items()):
        if number in folders:
            back = art(*place)
            if number in GLOBE:
                light = sirius_globe.picture(source.parent / sirius_globe.FOLDER, GLOBE_VIEWS[GLOBE.index(number)])
                back = ImageChops.add(back.convert('RGB'), ImageEnhance.Brightness(light).enhance(sirius_globe.OPACITY * 1.15))
            yield k, song(back, 'SECRET MUSIC', number)
    for k, number in enumerate(EVENTS):
        if number in folders:
            yield len(HOME) + k, song(art('mselect', 'EXTRA_BG') if number in LATE else art('boss', styles[k // 4]), LATE.get(number, 'PARALLEL ROTATION'), number)
    for k, (style, name) in enumerate(STYLES):
        back = ImageEnhance.Brightness(art('boss', styles[k]).convert('RGB').filter(ImageFilter.GaussianBlur(2))).enhance(.6)
        shown = whole(frame(source, name)).convert('RGB').resize((380, 285), Image.LANCZOS)
        back.paste((255, 255, 255), (129, 27, 511, 314))
        back.paste(shown, (130, 28))
        plain = [(255, 255, 255)] * L.HEIGHT
        yield len(HOME) + len(EVENTS) + k, announced(back, [(small('NEW PLAY FRAME'), 10), (L.written(style, plain, 28).convert('RGBA'), 9), (small('CUSTOMIZE'), 12)])
    first = len(HOME) + len(EVENTS) + len(STYLES) + 1
    sky = art('hiscore', 'ALL_BG02')
    covers = M.Arcade(source / M.PLAY)
    for k, (number, cover) in enumerate(COVERS):
        if number in folders:
            back = sky.copy()
            back.paste((255, 255, 255), (253, 20, 387, 316))
            back.paste(covers.image(sirius_items.COVER % cover).convert('RGB').resize((132, 294), Image.LANCZOS), (254, 21))
            yield first + k, song(back, 'NEW LANE COVER', number)
    for k, (number, name) in enumerate(MUSICS):
        if number in folders:
            yield first + len(COVERS) + k, announced(sky, [(small('NEW SELECT MUSIC'), 0), (L.written(name, [(255, 255, 255)] * L.HEIGHT, 28).convert('RGBA'), 9), (small('CUSTOMIZE'), 12)], 200)
    if PARTY in folders:
        arcade = M.Arcade(source / PARTY_FOLDER)
        yield len(HOME) + len(EVENTS) + len(STYLES), song(sirius_gallery.drawn([(arcade.image('LIFE_DECIDE_BG'), 0, 0), *((arcade.image(name), x, y) for name, x, y in PARTY_CAST)]), 'PARTY MODE', PARTY)


def made(megamix, numbers, files, scripts, pictures, progress):
    """pictures(folders, title and artist containers) gives (its number, picture), one after the other; numbers: the songs in them."""
    try:
        folders = songs(megamix, numbers)
        containers = arcade_text.base_containers(megamix)
        containers = {k: T.Container(containers[arcade_text.SPRITES[name][0]]) for k, name in CONTAINERS.items()}
        mould = M.own_containers(megamix, [sirius_gallery.MOULD])[sirius_gallery.MOULD]
        used = [Path(p) for p in (__file__, N.__file__, *scripts)]
        used += [f / (k + '.spr') for _, f in sorted(folders.items()) for k in CONTAINERS] + files
        stamp = hashlib.sha256(b''.join([repr(sorted(folders)).encode(), *(p.read_bytes() for p in used)])).hexdigest()
        out = megamix / OUT
        known = out / 'source.txt'
        if known.is_file() and known.read_text() == stamp:
            return progress('unlock pop-ups: unchanged')
        out.mkdir(parents=True, exist_ok=True)
        for old in (known, *out.glob('*.if')):
            old.unlink(missing_ok=True)
        count = 0
        for count, (number, picture) in enumerate(pictures(folders, containers), 1):
            native = N.Native(mould)
            for sprite in native.sprites:
                sprite.image = picture
            (out / (FILE % number)).write_bytes(native.packed())
        known.write_text(stamp)
        progress('unlock pop-ups: %d pictures' % count)
    except M.FAILURES as e:
        progress('unlock pop-ups: left out (%s)' % (str(e) or type(e).__name__))


def build(folder, megamix, progress=print):
    megamix, source = Path(megamix), M.sirius_graphics(folder)
    if source and title_colours.is_sirius(megamix):
        made(megamix, {*HOME, *EVENTS, PARTY, *(n for n, _ in COVERS + MUSICS)}, [f for name in ('mselect', 'boss', 'life', M.PLAY, PARTY_FOLDER) for f in M.inside(source / name)],
             (L.__file__, sirius_globe.__file__), lambda *found: pictures(source, *found), progress)
