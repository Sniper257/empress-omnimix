"""The song titles, genres, artists and title cards that the Resort Anthem and Lincle arcades have as pictures, in place of drawn ones.

Their mdata.bin holds them for every song up to their own: l_ (the wheel's), t_ (large), g_ and a_, the very ones
of EMPRESS's home version where a song is in both, and i_<name>.bin a card each. Which song a picture belongs to is in no
file that can be read: a picture is known by its likeness to the title that was drawn for the song, and by its name.
"""
import hashlib
import json
import os
import re
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from difflib import SequenceMatcher
from pathlib import Path

RESORT = Path('graph_data') / 'sys' / 'mdata.bin'
FILES = {Path('graphic') / 'mdata.bin': 19, RESORT: 18}   # in an arcade's data folder: the arcade's version, later songs are not in it
KINDS = {'wheel': 'l_', 'title': 't_', 'genre': 'g_', 'artist': 'a_'}
TALLEST = {'wheel': 24, 'title': 48, 'genre': 16, 'artist': 24}     # rows of the launcher's sprite slots
SOLID = {'wheel': 80, 'title': 60, 'genre': 80, 'artist': 60}         # the light from which a letter has an edge: from the arcade's 1,486 with hard ones, 95 to 98 % of whose edges this gives
SHAPE = 192, 20                                         # a title's likeness is looked at in this size
SAME, SAME_LINE = .8, .7                                # as alike as this needs no name
PASSES = (.65, .2, .05), (.55, .2, .15)                 # likeness and half the names' together, likeness alone, and more than the next picture's by
LONG = 8                                                # letters of a name that is enough by itself
NAMED, CLEARLY = .7, .05                                # how like a name has to be, and by how much more than any other
CARD = 298, 349
ARCADES = 200                                           # of a version's song numbers: from here on the omnimix's own, other versions' charts and INFINITAS's
AT_ONCE = 8                                             # songs: most of the time goes by waiting for the disk
DONE = '.megamix/older-titles.txt'                      # inputs() of the last time


def folder(older, files=(RESORT,)):
    """The data folder among the chosen ones with the first of these files that there is, None without one: of the Resort
    Anthem arcade, which has the movies too."""
    for file in files:
        for chosen in map(Path, older):
            for data in (chosen, chosen / 'data', chosen / 'contents' / 'data', *chosen.glob('*/contents/data')):
                if (data / file).is_file() and (data / file).open('rb').read(4) == b'TXP2':
                    return data
    return None


def titles(older):
    """(mdata.bin, its arcade's version) of the newest arcade among the chosen folders, None without one."""
    data = folder(older, FILES)
    return next(((data / file, last) for file, last in FILES.items() if (data / file).is_file()), None) if data else None


def pictures(file):
    """{sprite: {name: picture}}"""
    from older_frames import Txp2
    textures = Txp2(file.read_bytes()).r.textures
    return {kind: {name[2:]: image.convert('RGBA') for name, image in textures.items() if name.startswith(start)} for kind, start in KINDS.items()}


def light(image):
    import numpy as np
    a = np.asarray(image).astype(float)
    return a[:, :, :3].max(2) * (a[:, :, 3] > 0)


def coloured(image):
    """Which of the Resort Anthem arcade's other colours a title has (title_colours.OTHERS), None for its teal and for grey."""
    import numpy as np
    a = np.asarray(image).astype(float)
    lit = a[(a[:, :, 3] > 200) & (light(image) > 150)][:, :3]
    r, g, b = lit.mean(0) if len(lit) else (0, 0, 0)
    return None if r - b < 40 else 'red' if r - g > 70 else 'gold'


def shape(lit):
    """(a title's letters in one size for all, how wide they are for their height), None for an empty one."""
    import numpy as np
    from PIL import Image
    rows, columns = np.where(lit > 90)
    if not len(rows):
        return None
    box = lit[rows.min():rows.max() + 1, columns.min():columns.max() + 1]
    flat = np.asarray(Image.fromarray(box.astype(np.uint8)).resize(SHAPE, Image.BILINEAR)).astype(float).ravel()
    flat -= flat.mean()
    return flat / (np.linalg.norm(flat) or 1), box.shape[1] / box.shape[0]


def drawn(data, palette):
    """The light of a sprite file of ours."""
    import numpy as np
    import struct
    w, h, _, clear, _ = struct.unpack_from('<HHHBB', data, 4)
    levels = np.array([0 if i == clear else max(p[:3]) for i, p in enumerate(palette)], float)
    return levels[np.frombuffer(data, np.uint8, w * h, 12)].reshape(h, w)


def words(name):
    return re.sub(r'[^a-z0-9]', '', name.lower())


def called(name, title):
    """How much a picture's name is like a title's: the arcade's are its first letters, or its words."""
    a, b, parts, whole = words(name), words(title), name.lower().split('_'), re.split(r'[^a-z0-9]+', title.lower())
    if not a or not b:
        return 0
    return max(SequenceMatcher(None, a, b, False).ratio(), .95 * (len(a) >= 4 and b.startswith(a)), .95 * (len(parts) > 1 and set(parts) <= set(whole)))


def sounded(name):
    return words(name).replace('c', 'k')


def shortened(name, title):
    """Whether a picture's name is the beginnings of a title's words, one after the other from its first: lowill, iwto80."""
    parts = [sounded(w) for w in re.findall(r'[a-z]+|[0-9]+', title.lower().replace("'", ''))]
    ends = {0}                                              # how much of the name the words so far can give
    for i, part in enumerate(parts):
        ends = {e + n for e in ends for n in range(i == 0, len(part) + 1) if name.startswith(part[:n], e)}
    return len(name) in ends


def likely(name, title):
    """called() for pictures that are left over, by sound: also a short form, and a name that says more than the title."""
    a, b = sounded(name), sounded(title)
    if min(len(a), len(b)) < 4:
        return a == b != '' or .9 * (len(a) == 3 and a == ''.join(sounded(w)[:1] for w in title.split()))
    if a == b:
        return 1
    return max(SequenceMatcher(None, a, b, False).ratio(), .9 * (b.startswith(a) or a.startswith(b) or shortened(a, title)))


def by_name(songs, others, free):
    """{song: picture's name} where each is clearly the other's best. songs {song: title}; others: the titles that may be the pictures' too."""
    out = {}
    for song, title in songs.items():
        ranked = sorted(((likely(name, title), name) for name in free), reverse=True)[:2] + [(0, '')]
        good, name = ranked[0]
        if good >= NAMED and good - max(ranked[1][0], max((likely(name, t) for t in others if t != title), default=0)) >= CLEARLY:
            out[song] = name
    return out


def matched(shapes, titles, found, listed=()):
    """{song: picture's name}: shapes {song: shape}, titles {song: its name in Latin letters}, found {name: shape}; listed: the names of all the
    arcade's songs. A picture under the very name of one song is that song's, installed or not. Then the sure ones; of the pictures that
    are left, the rest have to choose less carefully."""
    known, own = Counter(map(words, listed)), {words(titles[song]): song for song in shapes}
    named = {n for n, s in found.items() if s and known[words(n)] == 1}
    out = {own[words(n)]: n for n in sorted(named) if words(n) in own}
    taken = set(named)
    for least, alike, apart in PASSES:
        free = {n: s for n, s in found.items() if s and n not in taken}
        scores = [best(shape, titles[song], free, least, alike, apart) + (song,) for song, shape in shapes.items() if shape and song not in out]
        for score, name, song in sorted(scores, reverse=True):
            if score and name not in taken:
                out[song] = name
                taken.add(name)
    left = {words(n): n for n, s in found.items() if s and n not in taken and len(words(n)) >= LONG}
    for song in shapes:
        name = left.pop(words(titles[song]), None) if song not in out else None
        if name:                                            # drawn otherwise, but under the very title
            out[song] = name
    free = [n for n, s in found.items() if s and n not in taken and n not in out.values()]
    done = {titles[song] for song in out} | {t for t in listed if words(t) in map(words, named)}
    return out | by_name({s: titles[s] for s in shapes if s not in out}, set(listed) - done, free) if listed else out


def best(own, title, found, least, alike, apart):
    """(how good, the picture's name), (0, '') when none is good enough: that together and in likeness, and better by `apart`."""
    import numpy as np
    names = list(found)
    if len(names) < 2:
        return 0, ''
    like = np.stack([found[n][0] for n in names]) @ own[0]
    like -= .5 * np.maximum(0, abs(np.log(np.array([found[n][1] for n in names]) / own[1])) - .1)
    both = like + .5 * np.array([called(n, title) for n in names])
    first, second = np.argsort(-both)[:2]
    good = like[first] >= SAME or both[first] >= least and like[first] >= alike and both[first] - both[second] >= apart
    return (float(both[first]), names[first]) if good else (0, '')


def same(own, found):
    """The name of the genre's or artist's picture that is the drawn one, None without one: many songs have the same."""
    import numpy as np
    like = {n: float(s[0] @ own[0]) - .5 * max(0, abs(np.log(s[1] / own[1])) - .1) for n, s in found.items() if s} if own else {}
    name = max(like, key=like.get, default=None)
    return name if name and like[name] >= SAME_LINE else None


def cards(file):
    return {p.stem[2:]: p for p in file.parent.glob('i_*.bin')}


def card(name, title, found):
    """The card of the song whose title's picture has this name; a few are called a little differently."""
    if name in found:
        return found[name]
    close = max(found, key=lambda n: max(called(n, name), called(n, title)), default=None)
    return found[close] if close and max(called(close, name), called(close, title)) >= .7 else None


def edged(image, solid):
    """A picture with the hard edge that most of the arcade's titles have: black round every point of a letter lighter than `solid`, corners
    too. The others' is see-through, which the home version's palettes have no colours for, and is cut off here and there."""
    from PIL import Image, ImageChops, ImageFilter, ImageOps
    if not any(image.getchannel('A').histogram()[1:255]):
        return image
    letters = Image.alpha_composite(Image.new('RGBA', image.size, (0, 0, 0, 255)), image).convert('RGB')
    letters = ImageOps.expand(letters, 1)
    light = ImageChops.lighter(ImageChops.lighter(*letters.split()[:2]), letters.getchannel('B'))
    edge = light.point(lambda v: 255 * (v > solid)).filter(ImageFilter.MaxFilter(3))
    letters.putalpha(edge)
    left, top, right, bottom = edge.getbbox() or (1, 1, 2, 2)
    return letters.crop((min(left, 1), min(top, 1), max(right, image.width + 1), max(bottom, image.height + 1)))


def sprite_file(kind, image, containers):
    """A picture as the game's own sprites are: in the greys of their container; colours come later (title_colours.py)."""
    import arcade_text as X
    import text_native as T
    size, _, reference = X.SPRITES[kind][:3]
    target = X.opened(containers[size])
    image = edged(image, SOLID[kind])
    box = image.getchannel('A').getbbox()
    image = image.crop((0, 0, image.width, box[3])) if box else image
    if not box or image.height > TALLEST[kind]:
        return None
    pixels = [(*p[:3], 255 if p[3] >= 128 else 0) for p in image.getdata()]
    sheet = target.rects[reference][1] >> 10
    return T.map_pixels(*image.size, pixels, target.palette(sheet), sheet, 'peak', set(target.sprite(reference)[2]))


def card_file(path):
    import text_native as T
    from older_frames import Txp2
    from PIL import Image
    image = next(iter(Txp2(path.read_bytes()).r.textures.values())).convert('RGB').convert('L')
    if image.size != CARD:
        return None
    sheet = Image.new('L', (T.CARD_SHEET, T.CARD_SHEET))
    sheet.paste(image, (0, 0))
    return T.card_container(sheet.tobytes())


def put(megamix, path, data):
    """Writes a song's file unless it is this one, coloured since or not. Returns whether it was written."""
    import title_colours as TC
    if TC.uncoloured(megamix, path.relative_to(megamix).as_posix()) == data:
        return False
    TC.write(path, data)
    return True


def inputs(file, last, work, songs):
    """What the songs' pictures come from, in short: the arcade's files and the drawn titles by size and date, the songs' names, this code."""
    import arcade_text
    import arcade_titles
    import text_native
    h = hashlib.sha256(json.dumps([last, sorted((n, s['title'], s.get('ascii_title')) for n, s in songs['songs'].items())]).encode())
    for code in (__file__, arcade_text.__file__, arcade_titles.__file__, text_native.__file__):
        h.update(Path(code).read_bytes())
    for folder in (file.parent, *sorted((Path(work) / 'songs').glob('*/*/'))):
        for f in sorted(os.scandir(folder), key=lambda f: f.name):
            if f.name.endswith(('.spr', '.if', '.bin')) and f.is_file():
                h.update(('%s/%s %d %d\n' % (folder.name, f.name, f.stat().st_size, f.stat().st_mtime_ns)).encode())
    return h.hexdigest()


def apply(found, megamix, work, songs, later=None, progress=print):
    """The arcade's pictures for the installed songs that it has. found: titles(), later: the same of the next arcade, for the songs
    that came after the first; songs: the arcade song list; work: its songs folder has the titles as they were drawn, which the
    pictures are known by."""
    import title_colours as TC
    sources = [found] + [later] * bool(later and later[1] > found[1])
    done, now = Path(megamix) / DONE, ' '.join(inputs(*source, work, songs) for source in sources)
    if done.is_file() and done.read_text(encoding='ascii').strip() == now and TC.as_last_coloured(megamix):
        progress("the arcade's own titles: unchanged")
        return 0
    count = applied(sources, megamix, work, songs, progress)
    done.parent.mkdir(parents=True, exist_ok=True)
    done.write_text(now + '\n', encoding='ascii')
    return count


def applied(sources, megamix, work, songs, progress):
    import arcade_batch as B
    import arcade_text as X
    import arcade_titles
    import title_colours as TC
    from home_games import home_of
    from wheel_titles import arcade_number
    TC.load(megamix)
    megamix, containers = Path(megamix), X.base_containers(megamix)
    palettes = {kind: X.opened(containers[size]).palette(X.opened(containers[size]).rects[reference][1] >> 10)
                for kind, (size, _, reference, *_) in X.SPRITES.items() if size in containers}
    if not {'wheel', 'title'} <= set(palettes):
        return 0

    def drawn_as(song):
        number = arcade_number(song)
        info = B.song_info(songs, number) if number else None
        first = Path(work) / 'songs' / song.parent.relative_to(megamix / 'songs') / 'wheel.spr'
        if info and number // 1000 <= sources[-1][1] and first.is_file():
            return song.parent, number, info['texts'].get('ascii_title') or info['title'], shape(drawn(first.read_bytes(), palettes['wheel']))

    with ThreadPoolExecutor(AT_ONCE) as pool:
        known = [found for found in pool.map(drawn_as, sorted((megamix / 'songs').glob('*/*/song.txt'))) if found]
    titles, own, numbers = ({entry[0]: entry[i] for entry in known} for i in (2, 3, 1))
    of = {}                                                 # {song: (its arcade's pictures, cards, the picture's name)}
    before = -1
    for file, last in sources:
        found, every = pictures(file), cards(file)
        mine = {folder: lit for folder, lit in own.items() if before < numbers[folder] // 1000 <= last}
        listed = [s.get('ascii_title') or s['title'] for n, s in songs['songs'].items() if int(n) // 1000 <= last and int(n) % 1000 < ARCADES]
        wheel = {name: shape(light(image)) for name, image in found['wheel'].items()}
        lines = {kind: {name: shape(light(image)) for name, image in found[kind].items()} for kind in ('genre', 'artist')}
        of.update({folder: (found, lines, every, name) for folder, name in matched(mine, titles, wheel, listed).items()})
        before = last

    relative = lambda folder: folder.relative_to(megamix / 'songs')
    colours = {relative(f).as_posix(): coloured(found['wheel'][name]) for f, (found, _, _, name) in of.items()}
    put(megamix, megamix / TC.OTHER_SONGS, json.dumps({f: c for f, c in sorted(colours.items()) if c}, indent=1).encode())

    def dressed(folder):                                    # without a picture as it was drawn, also where an earlier import had one
        found, lines, every, name = of.get(folder, ({}, {}, {}, None))
        first, files = Path(work) / 'songs' / relative(folder), {}
        for kind in palettes:
            path = first / (kind + '.spr')
            if path.is_file():
                ours = path.read_bytes()
                picture = name if kind in ('wheel', 'title') or not name else same(shape(drawn(ours, palettes[kind])), lines[kind])
                files[path.name] = name and picture in found[kind] and sprite_file(kind, found[kind][picture], containers) or ours
        path = card(name, titles[folder], every) if name else None
        files['card.if'] = card_file(path) if path else (first / 'card.if').read_bytes() if (first / 'card.if').is_file() else None
        return any([put(megamix, folder / file, made) for file, made in files.items() if made and (folder / file).is_file()])

    with ThreadPoolExecutor(AT_ONCE) as pool:
        count = sum(pool.map(dressed, own))
    arcade_titles.build(megamix, *as_they_are(home_of(megamix), megamix, of, numbers, palettes))
    progress("the arcade's own titles: %d of %d songs, %d changed%s" % (len(of), len(own), count, '; drawn as before: ' + ', '.join(
        sorted(titles[f] for f in own if f not in of)) if len(of) < len(own) else ''))
    return count


def as_they_are(home, megamix, of, numbers, palettes):
    """The pictures for arcade_titles.build: a PS2 game's that is this arcade's, its drawn wheel titles in its colour among them. Of SIRIUS's
    own songs the arcades have no blue ones: in its PS2 game only the next arcade's large titles, in OMNIMIX all others. OMNIMIX's wheel
    keeps its colours by style, since the wheel's titles share one palette."""
    from home_games import SIRIUS
    import title_colours as TC
    grey = lambda folder, kind: TC.uncoloured(megamix, (folder / (kind + '.spr')).relative_to(megamix).as_posix())
    picture = lambda folder, kind: (of[folder][0][kind][of[folder][3]], grey(folder, kind))
    large = {f: picture(f, 'title') for f in of
             if home not in (None, SIRIUS) or numbers[f] // 1000 > SIRIUS.version or not home and numbers[f] // 1000 < SIRIUS.version}
    if not home or home is SIRIUS:
        return {}, large
    wheel = {f: picture(f, 'wheel') for f in of}
    for path in sorted((Path(megamix) / 'songs').glob('*/*/wheel.spr')):
        if path.parent not in wheel:
            data = grey(path.parent, 'wheel')
            wheel[path.parent] = tinted(data, palettes['wheel'], path.parent.parent.name == home.style), data
    return wheel, large


def tinted(data, palette, own):
    """A drawn wheel title as a picture: in the arcade's teal for its own songs, else grey."""
    import struct
    import title_colours as TC
    from PIL import Image
    w, h, _, clear, _ = struct.unpack_from('<HHHBB', data, 4)
    light = lambda c: tuple(round(v) for v in c) + (255,)
    points = TC.redraw(data[12:], w, h, clear, palette, TC.TEAL[2], light, even=True) if own else [clear if i == clear else palette[i][:3] + (255,) for i in data[12:]]
    image = Image.new('RGBA', (w, h))
    image.putdata([(0, 0, 0, 0) if p == clear else p for p in points])
    return image
