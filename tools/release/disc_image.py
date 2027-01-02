"""An ISO of an arcade as a PS2 game (home_games.py), from the player's own folder: no launcher, ReMOD in it, for PCSX2 or a PS2 that starts copies.

  py disc_image.py MEGAMIX OUTPUT.iso

The cache engine gives the game's memory as the launcher would start it (offdisc/cache_builder.c `image`). Every file that
memory names goes onto the disc, and its name there gives way to its sector (offdisc/vdisc.c); the small ones that song select
asks for all the time stay in memory. SLPM_573.17 (Resort Anthem's: .18) is a small program (offdisc/launcher/disc_boot.c) that loads GAME.BIN:
the memory, and what the page behind START changes in it. The game's own modules are the EMPRESS disc's.
"""
import argparse
import bisect
import os
import re
import shutil
import struct
import sys
import tempfile
import uuid
import zlib
from collections import deque
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from itertools import chain
from pathlib import Path

import dvd_size
import home_games
import page_font
import sirius_launcher
import sirius_page

SECTOR = 2048
REMOD = 'remod/SLPM-55221_44111A43.pnach'
DRIVERS = 'IOPRP310.IMG'
MODULES = DRIVERS, 'LIBSD.IRX', 'SDDRVIOP.IRX', 'SIO2MAN.IRX', 'MCMAN.IRX', 'MCSERV.IRX', 'PADMAN.IRX', 'CDVDSTM.IRX'
STARTUP = range(0x12f790, 0x12f920)                     # where the game loads its modules: as on its own disc
RESIDENT = 'cache/records_', 'cache/chart_ids_'         # read a little at a time while songs are chosen
RECORD, NAME = 0x134, 0x38                              # of a song in the first: its size, and its title's room before the pictures of its held notes (holds_draw.c HD_REC_SP)
IN_MEMORY = 0x80000000                                  # vdisc.c VD_RESIDENT
EXTENT = 12                                             # vdisc.c ext_t
DISC_WORDS = 40                                         # vdisc.c vd.disc, .disc_sectors, .disc_bind, .disc_layer
LAYER_WORD = DISC_WORDS + 12
ROOM = 32                                               # sectors at a time for what is not read whole
SPARE_LEFT = 256 * 1024                                 # of the texture reserve, that has to be left
MAGIC, VERSION, PARTS, OPTIONS, VALUES, PICTURES = 0x44373153, 8, 4, 4, 4, 3 + 8     # launcher/disc_game.h
TITLE, TITLE_BREAK = ('２ＤＸ%s　Ｓｙｓｔｅｍ', 'Ｃｏｎｆｉｇｕｒａｔｉｏｎ'), 13     # its two lines on the memory card's screen; disc_game.h DG_TITLE_BREAK
ART = 'skins/menus/%s/launcher.bin'                     # sirius_launcher.py
ART_SKY = 4 + 4 * sirius_launcher.LOGO[0] * sirius_launcher.LOGO[1]      # where its sky is, which the page has too
ART_BYTES = ART_SKY + 4 * sirius_launcher.SKY[0] * sirius_launcher.SKY[1]
ICON = 'skins/menus/%s/save.ico'
BIND = 'launcher/bind-ui-portable.bin'                  # the screen for USB controllers in the settings menu
PADS = 309, (23, 24, 22)                                # container; its pictures of the 7KEYS, DUAL SHOCK and 5KEYS controllers
BUTTONS = 297, range(-8, 0)                             # and of the buttons its page is used with: sirius_options.buttons()
USB_ABI = 2                                             # usb_hid/native.h
# With USB drivers of ours the console's part is started before the game, which must not start it again
USB_WORDS = {0x12f7bc: 0x24020001, 0x12f7d8: 0x24020001}
CONTAINERS, FIRST_CONTAINER, CONTAINER_COUNT = 0x239c80, 134588, 463     # the game's {id, sector, sectors, ?}; where its disc has them
ADDED = 0x400000                                        # launcher/main.c VBASE: from here on what its disc has not
NUMBERED = re.compile(r'(?:cache/d|skins/menus/[^/]+/(?:notes/)?)(\d+)[^/]*\.(?:bin|if)')     # a container's stand-in
FILE_MOST = 1 << 30                                     # of the disc's data files
SINGLE, LAYER = 2_295_104, 2_085_856                    # sectors of a DVD with one layer; of each layer of one with two, whichever kind
FAST = 0x128000, 0x165000                               # as far out as older consoles read at full speed, with one layer and with two (cdvdman)
BLOCK = 16                                              # sectors that a DVD has as one; a layer ends with a whole one
VOLUME_AT, PATHS, FOLDERS = 16, (257, 259), 261         # a DVD's file system; the console looks for the paths at 257, whatever the volume says
ROOT = 2                                                # sectors of the first folder: PCSX2 takes a disc on which it has one for a CD, without a second layer
# cdvdman and cdvdfsv compare each sector's number with the one asked for. Pressed discs count the second layer up again, burned
# ones count it from the outside in, which they do not know: the numbers of a burned disc's second layer are not compared.
BURNED = ((bytes.fromhex('04004014 01000224 02008214 00000000 21882302'), 8, 0x14820015),
          (bytes.fromhex('01000224 04006214 00000000 8800828c 00000000 21800202'), 4, 0x14620006))
# launcher.cfg as the arcade has it; what is not here has its default
HOW_TO = '''{name}

To burn:
1. Disc: a {disc}.
2. In ImgBurn (free): "Write image file to disc", and choose {open}{why}
3. Write speed: the slowest your burner offers, 4x or less.
4. Leave "Verify" ticked.
{book}'''
BOOK_TYPE = '''5. With a DVD+R, set the book type to DVD-ROM if your burner can
   (ImgBurn: Tools > Drive > Change Book Type).
'''
SETTINGS = '''gamepath host:
video 0
%s
liftclassic 1
foldervoice %d
remodgas 0
settings 1
gas 0
gas2 0
fscounters 0
fscounters2 0
bpmnotice1 0
bpmnotice2 0
quickretry1 0
quickretry2 0
saveformat 2
saveuuid %s
'''


class Problem(ValueError):
    pass


def sectors(size):
    return -(-size // SECTOR)


# ---- the game's memory

@dataclass
class Image:
    memory: bytearray
    start: int
    entry: int
    vdisc: int
    spare: tuple                                        # what nothing needs, the texture reserve: (where its place and size are, its place, its size)
    options: list = field(default_factory=list)         # [(key, label, [(key, label, [(address, word)])])]

    def word(self, at, value=None):
        if value is None:
            return struct.unpack_from('<I', self.memory, at - self.start)[0]
        struct.pack_into('<I', self.memory, at - self.start, value)

    def put(self, at, data):
        self.memory[at - self.start:at - self.start + len(data)] = data


def read_image(folder):
    """What the engine wrote: image.bin and image.txt."""
    facts, options = {}, []
    for line in (folder / 'image.txt').read_text(encoding='ascii').splitlines():
        what, _, rest = line.partition(' ')
        if what == 'option':
            key, label = rest.split(' ', 1)
            options.append((key, label, []))
        elif what == 'value':
            key, label = rest.split(' ', 1)
            options[-1][2].append((key, label, []))
        elif what == 'word':
            options[-1][2][-1][2].append(tuple(int(v, 16) for v in rest.split()))
        else:
            facts[what] = rest.split()
    version, start, size = facts['image']
    memory = bytearray((folder / 'image.bin').read_bytes())
    if version != '1' or len(memory) != int(size, 16):
        raise Problem('Unknown game image')
    first, end = 0x100000, int(start, 16) + len(memory)         # what is below is put in place last, over any change
    if any(not first <= at < end or at & 3 for o in options for v in o[2] for at, _ in v[2]):
        raise Problem('Unknown option in the game image')
    return Image(memory, int(start, 16), int(facts['entry'][0], 16), int(facts['vdisc'][0], 16), tuple(int(v, 16) for v in facts['spare']), options)


def path_names():
    """offdisc/path_names.h's names, as the pack has them beside this file."""
    here = Path(__file__).resolve().parent
    for p in (here / 'path_names.h', here.parent / 'offdisc' / 'path_names.h'):
        if p.is_file():
            return re.findall(r'"([^"]*)"', p.read_text(encoding='utf-8').split('path_names[', 1)[1])
    raise Problem('path_names.h is missing; extract the complete tools again')


def strings_of(image, at):
    """The addresses of what a file's name is put together from, itself first, then its folders (vdisc.c vd_extent_path)."""
    byte, out = lambda a: image.memory[a - image.start], [at]
    while byte(at) in (2, 3):
        at -= byte(at + 1) & 127 | (byte(at + 2) & 127) << 7 | (byte(at + 3) & 127) << 14
        out.append(at)
    if byte(at) != 1:
        raise Problem('A file of the game has no name')
    return out


def spelled(image, strings, offset, names):
    """A file's name, without the folder's prefix."""
    byte = lambda a: image.memory[a - image.start]
    text = lambda a: bytes(image.memory[a - image.start:image.memory.index(0, a - image.start)])
    part = lambda a: text(a + 1) if byte(a) == 1 else names[byte(a + 4) & 127].encode() if byte(a) == 3 else text(a + 4)
    return b''.join(map(part, reversed(strings_of(image, strings + offset)))).decode('utf-8')


def extents(image):
    """[(address of the entry, its virtual sector, bytes, file)]"""
    n_base, n_mod, base, mod, strings = (image.word(image.vdisc + 4 * i) for i in range(1, 6))
    names, out = path_names(), []
    for table, count in ((base, n_base), (mod, n_mod)):
        for i in range(count):
            at = table + EXTENT * i
            lba, size, path = (image.word(at + 4 * k) for k in range(3))
            out.append((at, lba, size, spelled(image, strings, path, names)))
    return out


def nameless_songs(cache):
    """The songs' records without their titles but for the first letter, which folders and codes go by: the wheel's are pictures."""
    for path in cache.glob(RESIDENT[0].rpartition('/')[2] + '*'):
        data = bytearray(path.read_bytes())
        if len(data) % RECORD:
            raise Problem('Unknown song records')
        for at in range(0, len(data), RECORD):
            data[at + 1:at + NAME] = bytes(NAME - 1)
        path.write_bytes(data)


# ---- the disc

@dataclass
class File:
    name: str                                           # on the disc, '/' between folders
    size: int
    write: object                                       # (output file) -> None
    lba: int = 0


def tree(files):
    """{folder: ([folders in it], [files])} of names."""
    out = {'': ([], [])}
    for f in files:
        folder, _, name = f.name.rpartition('/')
        if folder and folder not in out:
            out[folder] = ([], [])
            out[''][0].append(folder)
        out[folder][1].append(f)
    return out


def record(name, lba, size, folder):
    both = lambda v: struct.pack('<I', v) + struct.pack('>I', v)
    length = 33 + len(name) + (len(name) + 1) % 2
    when = bytes((110, 1, 1, 0, 0, 0, 0))
    out = bytes((length, 0)) + both(lba) + both(size) + when + bytes((2 if folder else 0, 0, 0)) + struct.pack('<H', 1) + struct.pack('>H', 1)
    return (out + bytes((len(name),)) + name).ljust(length, b'\0')


def directory(own, root, entries):
    size, data = SECTOR * (ROOT if own == root else 1), b''
    for r in (record(b'\0', own, size, True), record(b'\1', root, ROOT * SECTOR, True), *(record(*e) for e in entries)):
        data += r
    if len(data) > SECTOR:
        raise Problem('Too many files in a folder of the disc')
    return data.ljust(size, b'\0')


def layout(files, start=0, sectors_in=None, volume=home_games.SIRIUS.volume):
    """A volume's first sectors (ISO 9660, folders one deep), counted from `start`; gives every file its sector on the disc.
    (bytes, the sector after its last file). sectors_in: how long it says it is."""
    folders = tree(files)
    order = [''] + sorted(f for f in folders if f)
    at = {f: FOLDERS + (ROOT - 1 + i if i else 0) for i, f in enumerate(order)}
    end = FOLDERS + ROOT - 1 + len(order)
    for f in files:
        f.lba, end = start + end, end + sectors(f.size)
    both = lambda v, k='I': struct.pack('<' + k, v) + struct.pack('>' + k, v)
    text = lambda s, n: s.encode('ascii').ljust(n)
    tables = [b''.join(bytes((max(1, len(f)), 0)) + struct.pack(e + 'IH', at[f], 1) + (f.encode() or b'\0') + b'\0' * (max(1, len(f)) % 2) for f in order) for e in '<>']
    when = b'2010010100000000\0'
    about = (b'\1CD001\1\0' + text('PLAYSTATION', 32) + text(volume, 32) + bytes(8) + both(sectors_in or end) + bytes(32) + both(1, 'H') + both(1, 'H') + both(SECTOR, 'H') +
              both(len(tables[0])) + struct.pack('<II', PATHS[0], 0) + struct.pack('>II', PATHS[1], 0) + record(b'\0', at[''], ROOT * SECTOR, True) +
              text('', 128) + text('', 128) + text('', 128) + text('PLAYSTATION', 128) + text('', 37) * 3 + when + b'0' * 16 + b'\0' + b'0' * 16 + b'\0' + when + b'\1\0')
    out = bytearray(FOLDERS * SECTOR)
    for where, data in ((VOLUME_AT, about), (VOLUME_AT + 1, b'\xffCD001\1'), *zip(PATHS, tables)):
        out[where * SECTOR:where * SECTOR + len(data)] = data
    for f in order:
        inside, own = folders[f]
        entries = [(d.encode(), at[d], SECTOR, True) for d in inside] + [(x.name.rpartition('/')[2].encode() + b';1', x.lba - start, x.size, False) for x in own]
        out += directory(at[f], at[''], sorted(entries))
    return bytes(out), start + end


@dataclass
class Layer:
    files: list
    start: int = 0
    head: bytes = b''
    end: int = 0


def layers(first, second, volume=home_games.SIRIUS.volume):
    """The volumes of a disc with one layer or two, each layer with its own as the console and PCSX2 expect it: [Layer]. The
    first one is never the shorter one and ends with a whole block; the second one's first 16 sectors are not on the disc."""
    if not second:
        head, end = layout(first, volume=volume)
        return [Layer(first, 0, head, end)]
    end = max(layout(first)[1], layout(second)[1] - VOLUME_AT)
    change = -(-end // BLOCK) * BLOCK
    if change > LAYER:
        raise Problem('The songs do not fit on the two layers of a DVD')
    out = [Layer(first, 0, *layout(first, 0, change, volume)), Layer(second, change, *layout(second, change - VOLUME_AT, volume=volume))]
    out[1].head = out[1].head[VOLUME_AT * SECTOR:]
    return out


def whole(data):
    return lambda out: out.write(data)


def ahead(items, most=8):
    """What a generator gives, made by a thread of its own while the last ones are still used: one drive reads as the other writes."""
    end = object()
    with ThreadPoolExecutor(1) as pool:
        waiting = deque(pool.submit(next, items, end) for _ in range(most))
        while (item := waiting.popleft().result()) is not end:
            waiting.append(pool.submit(next, items, end))
            yield item


def blocks(path, size):
    with open(path, 'rb') as f:
        while size:
            block = f.read(min(size, 1 << 22))
            if not block:
                raise Problem('%s became shorter while the ISO was made' % path)
            size -= len(block)
            yield block


def copied(paths, sums, progress=None):
    """The files one after the other, each from a sector on. sums: gets {path: its CRC}."""
    def write(out):
        crc = 0
        for path, size, block in ahead((path, size, block) for path, size in paths for block in chain(blocks(path, size), (None,))):
            if block:
                out.write(block)
                crc = zlib.crc32(block, crc)
                continue
            sums[path], crc = crc, 0
            out.write(bytes(-size % SECTOR))
            if progress:
                progress(out.tell())
    return write


# ---- putting the game on it

def found(root, cache, name):
    """A file of the game: the engine's own products first."""
    made = cache / name[len('cache/'):] if name.startswith('cache/') else None
    path = made if made and made.is_file() else root / name
    if not path.is_file():
        raise Problem('Missing in the game folder: ' + name)
    return path


def shared_movies(root, song):
    """The movies in movies/ that a song's folder plays."""
    try:
        text = (root / song / 'song.txt').read_text(encoding='utf-8', errors='replace')
    except OSError:
        return []
    return sorted(set(re.findall(r'(?m)^F .*\s/(movies/\S+)\s*$', text)))


def listed_songs(home=home_games.SIRIUS):
    """The arcade numbers of its one-layer song list."""
    path = Path(__file__).resolve().with_name(home.songs)
    return {int(m[1]) for m in re.finditer(r'(?m)^\s*(\d+)', path.read_text(encoding='utf-8-sig'))}


def reading_order(image, root):
    """The extents' files as they are read, like on EMPRESS's own disc: (its start and sounds, then the containers by number and
    what else the menus and PLAY load, then groups of songs in their folders' order). A song is keys, title card, music and movie
    side by side. Songs that share a movie are one group with the movie halfway, so that it is near all of them and on their layer."""
    first = {}
    for _, lba, _, name in extents(image):
        first[name] = min(lba, first.get(name, lba))
    numbers = [(image.word(CONTAINERS + 16 * i + 4) + FIRST_CONTAINER, i) for i in range(CONTAINER_COUNT)]
    numbers = sorted(n for n in numbers if n[0] < ADDED)
    songs = {}
    for name in first:
        folder = name.rpartition('/')[0]
        if name.startswith('songs/') and folder.count('/') == 2:
            songs.setdefault(folder, []).append(name)
    home = home_games.home_of(root) or home_games.SIRIUS
    main = listed_songs(home)

    def rank(folder):
        """The game's own songs first, then the older ones of the one-layer list: what is added for two layers comes last, on
        the layer that a burned disc's drive reads worst."""
        if folder.split('/')[1] == home.style:
            return 0
        try:
            number = re.search(r'(?m)^arcade (\d+)$', (root / folder / 'song.txt').read_text(encoding='utf-8', errors='replace'))
        except OSError:
            number = None
        return 1 if not number or int(number[1]) in main else 2
    by_folder = sorted(songs, key=lambda f: (rank(f), min(first[n] for n in songs[f])))
    users = {}
    for f in by_folder:
        for movie in shared_movies(root, f):
            if movie in first:
                users.setdefault(movie, []).append(f)
    group = {f: {f} for f in by_folder}
    for folders in users.values():
        one = set().union(*(group[f] for f in folders))
        for f in one:
            group[f] = one

    def place(name):
        lba, stand_in = first[name], NUMBERED.fullmatch(name)
        if stand_in:
            return 1, int(stand_in[1]), 1, lba
        if lba < FIRST_CONTAINER:
            return 0, lba
        if lba < ADDED:
            return 1, numbers[bisect.bisect(numbers, (lba, CONTAINER_COUNT)) - 1][1] if numbers else 0, 0, lba
        return 2, lba

    def of_song(name):
        end = name.rpartition('/')[2]
        return end != 'pack.bin', end != 'card.if', first[name]
    in_groups = {n for names in songs.values() for n in names} | set(users)
    rest = sorted((n for n in first if n not in in_groups), key=place)
    groups, seen = [], set()
    for f in by_folder:
        if f in seen:
            continue
        folders = [x for x in by_folder if x in group[f]]
        seen.update(folders)
        at = {x: i for i, x in enumerate(folders)}
        parts = [(i, sorted(songs[x], key=of_song)) for x, i in at.items()]
        parts += [(sum(at[u] for u in who) / len(who) + .25, [movie]) for movie, who in sorted(users.items()) if who[0] in at]
        groups.append([n for _, names in sorted(parts) for n in names])
    return [n for n in rest if place(n)[0] == 0], [n for n in rest if place(n)[0]], groups


def split(start, menus, groups, size, used):
    """([names on the first layer], [names on the second]); used: sectors before them, size: a name's sectors.
    What is read after each song, the menus and PLAY, lies in the middle where the disc is read faster than inside and no song is far
    away. The first layer has the first folders and at least half of all; a group of songs is never on both."""
    room = lambda names: sum(map(size, names))
    used += room(start)
    shared, sizes = room(menus), [room(g) for g in groups]
    total = used + shared + sum(sizes)
    dual = total > SINGLE
    half, fast = (total + 1) // 2 if dual else total, FAST[dual]
    here, later, place, full = [], [], None, used + shared
    for g, sectors_of in zip(groups, sizes):
        if dual and (full >= half or full + sectors_of > LAYER - BLOCK):
            later += g
            continue
        if place is None and full + sectors_of > fast:
            place = len(here)
        here += g
        full += sectors_of
    place = len(here) if place is None else place
    return start + here[:place] + menus + here[place:], later


def data_files(image, root, cache, sums, used=0, progress=None):
    """The extents' files as the disc's DATA files, one after the other as they are read:
    ([[File] of each layer], {name: (its File, sector in it)}, {name: path})"""
    start, menus, groups = reading_order(image, root)
    paths = {name: found(root, cache, name) for name in (*start, *menus, *(n for g in groups for n in g))}
    size = {name: path.stat().st_size for name, path in paths.items()}
    placed, files, number = {}, ([], []), 0
    for names, out in zip(split(start, menus, groups, lambda n: sectors(size[n]), used), files):
        at, inside = FILE_MOST, []
        for name in names:
            if at + sectors(size[name]) > FILE_MOST // SECTOR:
                inside, at = [], 0
                out.append(File('DATA%d.BIN' % number, 0, copied(inside, sums, progress)))
                number += 1
            placed[name] = out[-1], at
            inside.append((paths[name], size[name]))
            at += sectors(size[name])
            out[-1].size = at * SECTOR
    return files, placed, paths


def onto_disc(image, placed, paths, bind):
    """The game's list of files as sectors of the disc, and the memory it needs for that."""
    note, at, room = image.spare
    end = at + room
    aligned = lambda a: (a + 63) & ~63
    kept = {}
    first = aligned(at)
    at = first + ROOM * SECTOR
    for name in sorted(n for n in placed if n.startswith(RESIDENT)):
        data = paths[name].read_bytes()
        kept[name] = aligned(at)
        at = kept[name] + len(data)
    left = (at + 127) & ~127
    if end - left < SPARE_LEFT:
        raise Problem('No room in the PS2\'s memory for the disc\'s tables')
    for name, to in kept.items():
        image.put(to, paths[name].read_bytes())
    files, strings = extents(image), image.word(image.vdisc + 20)
    spelling = {at for entry, *_ in files for at in strings_of(image, strings + image.word(entry + 8))}
    for entry, _, size, name in files:
        file, sector = placed[name]
        if size > paths[name].stat().st_size:
            raise Problem('Changed since the game was put together: ' + name)
        image.word(entry + 8, IN_MEMORY | kept[name] if name in kept else file.lba + sector)
    for at in spelling:                                 # a song's folder is called after it, and no name is needed any more
        image.put(at, bytes(image.memory.index(0, at - image.start) + image.start - at))
    for n, value in enumerate((first, ROOM, bind, 0xffffffff)):
        image.word(image.vdisc + DISC_WORDS + 4 * n, value)
    image.word(note, left)
    image.word(note + 4, (end - left) & ~127)


def page_container(root, look, number):
    """A container as this game has it: its look's, or EMPRESS's own."""
    import sirius_menus
    made = (root / 'skins' / 'menus' / look / name for name in (sirius_menus.PS2 % number, '%d.if' % number))
    path = next((p for p in made if p.is_file()), None)
    return path.read_bytes() if path else sirius_menus.own_containers(root, [number])[number]


def page_pictures(container, sprites, trim):
    """[(width, height, pixels with the GS's opacity)]; trim: without what is empty at their sides."""
    import numpy as np
    from native_anim import Native
    native, out = Native(container), []
    for sprite in sprites:
        image = native.image(range(len(native.sprites))[sprite])
        if trim:                                        # but for a clear pixel on each side, which smooth drawing needs
            box = image.getbbox()
            image = image.crop((box[0] - 1, 0, box[2] + 1, image.height))
        pixels = np.asarray(image).copy()
        pixels[..., 3] = (pixels[..., 3].astype(int) + 1) // 2
        out.append((pixels.shape[1], pixels.shape[0], pixels.tobytes()))
    return out


def usb_places(image, runtime):
    """Where the runtime has its USB controllers' settings and frames."""
    abi, config, frames = next(line.split()[1:4] for line in runtime.splitlines() if line.startswith('usb_hid '))
    if int(abi) != USB_ABI or image.word(int(config, 16)) != USB_ABI or any(image.word(at) == new for at, new in USB_WORDS.items()):
        raise Problem('Unknown USB part of the runtime')
    return int(config, 16), int(frames, 16)


def own_startup(image, runtime):
    """The game's own words where it starts the PS2's modules: here they are loaded from the disc again."""
    for line in runtime.splitlines():
        if line.startswith('W '):
            at, was, now = (int(v, 16) for v in line.split()[1:4])
            if at in STARTUP:
                if image.word(at) != now:
                    raise Problem('Unknown start of the game')
                image.word(at, was)


def for_burned(drivers):
    """The disc drivers, that also take a burned disc's second layer."""
    out = bytearray(drivers)
    for words, at, now in BURNED:
        if drivers.count(words) != 1:
            raise Problem('Unknown disc driver in the EMPRESS folder: ' + DRIVERS)
        struct.pack_into('<I', out, drivers.index(words) + at, now)
    return bytes(out)


def game_bin(image, art, icon, page=b'', pads=(), usb=(0, 0), version=home_games.SIRIUS.version, second=0):
    """GAME.BIN: launcher/disc_game.h, then the memory, the changes, the page's pictures, the card's icon."""
    out, places = bytearray(SECTOR), []

    def add(data):
        out.extend(bytes(-len(out) % SECTOR))
        places.append((len(out) // SECTOR, len(data)))
        out.extend(data)
        return places[-1]
    words, options = [], b''
    text = lambda s, n: s.encode('ascii')[:n - 1].ljust(n, b'\0')
    for key, label, values in image.options:
        options += text(key, 12) + text(label, 20) + struct.pack('<II', len(values), 0)
        for value, name, change in values:
            options += text(value, 12) + text(name, 20) + struct.pack('<II', len(words), len(change))
            words += change
        options += bytes(40 * (VALUES - len(values)))
    options += bytes(200 * (OPTIONS - len(image.options)))
    parts = [(image.start, bytes(image.memory[:0x100000 - image.start])), (0x100000, bytes(image.memory[0x100000 - image.start:]))]
    places_of = [(to, *add(data)) for to, data in parts]
    change = add(b''.join(struct.pack('<II', *w) for w in words))
    pictures, shape, wheel, font = add(art), add(icon), add(page), add(page_font.packed())
    sizes, pixels = b'', b''
    for w, h, rgba in pads or [(0, 0, b'')] * PICTURES:
        sizes += struct.pack('<3I', w, h, len(pixels))
        pixels += rgba + bytes(-len(rgba) % 128)
    pads = add(pixels)
    usb = *usb, add(b''.join(struct.pack('<II', *w) for w in USB_WORDS.items()))[0], len(USB_WORDS)
    head = struct.pack('<5I', MAGIC, VERSION, image.entry, len(parts), len(image.options))
    head += struct.pack('<12I', *change, *pictures, *shape, *pads, *wheel, *font) + sizes + struct.pack('<6I', *usb, image.vdisc + LAYER_WORD, second)
    head += b''.join(struct.pack('<3I', *p) for p in places_of) + bytes(12 * (PARTS - len(parts)))
    title = TITLE[0] % ''.join(chr(0xff10 + int(d)) for d in str(version))
    head += (title.ljust(TITLE_BREAK, '\u3000') + TITLE[1]).encode('shift_jis').ljust(68, b'\0') + options
    out[:len(head)] = head
    out.extend(bytes(-len(out) % SECTOR))
    return bytes(out)


def checked(root, output):
    """What an ISO needs, before anything slow starts."""
    home = home_games.home_of(root)
    if not (root / '.megamix' / 'installed.json').is_file():
        raise Problem('Not a MEGAMIX folder: %s' % root)
    if not home:
        raise Problem("An ISO can be made of a %s folder only (the Builder's tabs of those names make one)" % ' or '.join(h.tab for h in home_games.HOMES))
    if not (root / REMOD).is_file():
        raise Problem('ReMOD is not in this folder yet: choose its zip in the Builder and update the folder first')
    missing = [n for n in (*('EMPRESS/MODULES/' + m for m in MODULES), ART % home.look, sirius_page.FILE % home.look, ICON % home.look, BIND) if not (root / n).is_file()]
    if missing:
        raise Problem('Missing in the game folder: ' + ', '.join(missing))
    if output.is_dir() or output.suffix.lower() != '.iso':
        raise Problem('Not the name of an ISO: %s' % output)
    if root.resolve() in output.resolve().parents:
        raise Problem('The ISO cannot be inside the game folder')
    return home


def numbered(data, home):
    """A program of ours with the game's own number: disc_boot.c and vdisc.c have SIRIUS's."""
    was = home_games.SIRIUS.boot.replace('_', '-').replace('.', '')
    now = home.boot.replace('_', '-').replace('.', '')
    return bytes(data).replace(home_games.SIRIUS.boot.encode(), home.boot.encode()).replace(b'BI%sOPTION' % was.encode(), b'BI%sOPTION' % now.encode())


def boot_program():
    here = Path(__file__).resolve().parent
    data = (here / 'cache-engine' / 'disc-boot.elf').read_bytes()
    if data[:4] != b'\x7fELF':
        raise Problem('Damaged disc-boot.elf; extract the complete tools again')
    return data


def readme_text(path):
    """The user's own text with Windows line ends, as it is read on a PC."""
    data = Path(path).read_bytes()
    return data if b'\0' in data else data.replace(b'\r\n', b'\n').replace(b'\n', b'\r\n')


def build(root, output, temp_dir=None, progress=print, engine=None, boot=None, readme=None):
    import cache_builder
    root, output = Path(root).absolute(), Path(output).absolute()
    home = checked(root, output)
    boot = numbered(boot or boot_program(), home)
    with tempfile.TemporaryDirectory(prefix='megamix-iso-', dir=temp_dir, ignore_cleanup_errors=True) as tmp:
        folder = Path(tmp)
        progress('Putting the game together for the disc...')
        image = read_image(cache_builder.game_image(root, folder, SETTINGS % ('\n'.join(home.options), home.voice, uuid.uuid4().hex), engine))
        image.memory[:] = numbered(image.memory, home)
        cache = folder / 'output' / 'cache'
        nameless_songs(cache)
        runtime = (root / 'launcher' / 'vdisc-portable.txt').read_text(encoding='ascii')
        own_startup(image, runtime)
        usb = usb_places(image, runtime)
        art = (root / (ART % home.look)).read_bytes()
        if art[:4] != b'MLK1' or len(art) != ART_BYTES:
            raise Problem('Unknown picture: ' + ART % home.look)
        page = (root / (sirius_page.FILE % home.look)).read_bytes()
        if not sirius_page.current(page):
            raise Problem('The settings page is an older version\'s: update the game folder in the Builder first')
        total = [1]                                     # sectors of the disc, once known

        def written(at):
            now = at // SECTOR * 100 // total[0]
            if now > written.last:
                written.last = now
                progress('[%d/100]' % now)
        written.last = 0
        pictures = [p for number, sprites in (PADS, BUTTONS) for p in page_pictures(page_container(root, home.look, number), sprites, number == BUTTONS[0])]
        extras = art[ART_SKY:], (root / (ICON % home.look)).read_bytes(), page, pictures, usb, home.version
        game = File('GAME.BIN', len(game_bin(image, *extras)), None)
        cnf = ('BOOT2 = cdrom0:\\%s;1\r\nVER = 1.00\r\nVMODE = NTSC\r\n' % home.boot).encode()
        modules = {m: (root / 'EMPRESS' / 'MODULES' / m).read_bytes() for m in MODULES}
        modules[DRIVERS] = for_burned(modules[DRIVERS])
        bind = (root / BIND).read_bytes()
        bind = File('BIND.BIN', len(bind), whole(bind))
        files = [File('SYSTEM.CNF', len(cnf), whole(cnf)), File(home.boot, len(boot), whole(boot)), game,
                 *(File('MODULES/' + m, len(data), whole(data)) for m, data in modules.items()), bind]
        if readme:
            text = readme_text(readme)
            files.append(File('README.TXT', len(text), whole(text)))
        sums = {}
        (first, second), placed, paths = data_files(image, root, cache, sums, layout(files)[1], written)
        disc = layers(files + first, second, home.volume)
        end = disc[-1].end
        apart = lambda name: name.startswith(('songs/', 'movies/'))
        progress('On the disc: %d MB of menus and what every song loads, %d song files%s' % (
            sum(paths[n].stat().st_size for n in placed if not apart(n)) >> 20, sum(map(apart, placed)),
            ', %d of them on the second layer' % sum(apart(n) and placed[n][0] in second for n in placed) if second else ''))
        most = dvd_size.limit(root) if dvd_size.enabled(root) else dvd_size.DUAL_LAYER
        if sum(layer.end - layer.start for layer in disc) * SECTOR > most:
            raise Problem('The ISO would be %.2f GB; the DVD holds %.2f. Make the folder with "fit on a DVD"' % (end * SECTOR / 1e9, most / 1e9))
        output.parent.mkdir(parents=True, exist_ok=True)
        free = shutil.disk_usage(output.parent).free
        if end * SECTOR > free:
            raise Problem('The ISO needs %.1f GB on %s; %.1f GB is free' % (end * SECTOR / 1e9, output.parent, free / 1e9))
        total[0] = end
        onto_disc(image, placed, paths, bind.lba)
        game.write = whole(game_bin(image, *extras, disc[1].start if second else 0))
        def check(image):
            progress('Reading the ISO back...')
            written.last = 0
            read_back(image, disc, {name: (*at, paths[name].stat().st_size, sums[paths[name]]) for name, at in placed.items()}, lambda percent: written(percent * total[0] // 100 * SECTOR))
        wanted, output = output, write(output, disc, check)
        if output != wanted:
            progress('%s is open in PCSX2, so the new ISO has a name of its own: %s' % (wanted.name, output.name))
        burning_note(output, disc)
        progress('How to burn it: ' + beside(output, '.txt').name)
    if second:
        progress('To burn it on a dual-layer DVD, open %s in ImgBurn' % beside(output, '.dvd').name)
    progress('ISO ready: %s (%.2f GB)' % (output, end * SECTOR / 1e9))
    return output


def read_back(image, disc, placed, progress):
    """The written ISO read as a console finds its files: each layer's folders, then every byte of every file.
    placed: {name: (its File, sector in it, size, CRC)}"""
    def listed(f, base, at, folder=''):
        f.seek((base + at) * SECTOR)
        data, i = f.read(SECTOR), 0
        while i < SECTOR and data[i]:
            lba, size = struct.unpack_from('<I', data, i + 2)[0], struct.unpack_from('<I', data, i + 10)[0]
            name = data[i + 33:i + 33 + data[i + 32]]
            if data[i + 25] & 2:
                if name not in (b'\0', b'\1'):
                    yield from listed(f, base, lba, name.decode('ascii') + '/')
            else:
                yield folder + name.decode('ascii').partition(';')[0], (base + lba, size)
            i += data[i]
    with open(image, 'rb') as f:
        for n, layer in enumerate(disc):
            base = layer.start - VOLUME_AT if n else 0
            f.seek((base + VOLUME_AT) * SECTOR)
            volume = f.read(SECTOR)
            if volume[:6] != b'\1CD001' or dict(listed(f, base, struct.unpack_from('<I', volume, 158)[0])) != {x.name: (x.lba, x.size) for x in layer.files}:
                raise Problem('The ISO\'s list of files does not read back right')
        total, done = sum(size for *_, size, _ in placed.values()) or 1, 0
        for name, (file, sector, size, wanted) in placed.items():
            f.seek((file.lba + sector) * SECTOR)
            crc, left = 0, size
            while left and (block := f.read(min(left, 1 << 22))):
                crc, left, done = zlib.crc32(block, crc), left - len(block), done + len(block)
                progress(done * 100 // total)
            if left or crc != wanted:
                raise Problem('The ISO does not read back right at %s: the drive it is written to may be failing' % name)


def write(output, disc, check=None):
    """Where the ISO is. Beside its place first, so that one with the final name is whole and has been read back (check); under another
    name when the old one was opened (PCSX2) in the meantime."""
    partial = output.with_name(output.name + '.part')
    try:
        with open(partial, 'wb') as out:
            for layer in disc:
                out.write(bytes(layer.start * SECTOR - out.tell()))
                out.write(layer.head)
                for f in layer.files:
                    if out.tell() != f.lba * SECTOR:
                        raise Problem('The disc\'s layout is wrong at ' + f.name)
                    f.write(out)
                    out.write(bytes(-out.tell() % SECTOR))
                if out.tell() != layer.end * SECTOR:
                    raise Problem('The disc\'s size is wrong')
        if check:
            check(partial)
        try:
            os.replace(partial, output)
        except PermissionError:
            output = next(o for o in (output.with_name('%s (%d)%s' % (output.stem, n, output.suffix)) for n in range(2, 1000)) if not o.exists())
            os.replace(partial, output)
        return output
    finally:
        partial.unlink(missing_ok=True)


def beside(iso, ending):
    """A note's name: the ISO's with another ending, in capitals if its own is."""
    return iso.with_suffix(ending.upper() if iso.suffix.isupper() else ending)


def made_here(note):
    """Whether a note may be written: there is none of this name yet, or one of ours and no text of the player's own."""
    return not note.is_file() or note.read_bytes().split(b'\r\n')[0].lower().endswith(b'.iso') or note.read_bytes()[:11] == b'LayerBreak='


def burning_note(output, disc):
    """NAME.TXT beside NAME.ISO: how to burn it; and for two layers NAME.DVD: opened in ImgBurn instead of the ISO, it burns that with
    the layers' change in its place."""
    how, note, dual = beside(output, '.txt'), beside(output, '.dvd'), len(disc) > 1
    if made_here(how):
        how.write_text(HOW_TO.format(
            name=output.name, open=note.name if dual else output.name, disc='DVD+R DL (8.5 GB)' if dual else 'DVD-R (4.7 GB)',
            why='\n   Open the %s file, not the ISO: it tells ImgBurn where the two layers change.' % note.suffix if dual else '', book=BOOK_TYPE if dual else ''), encoding='utf-8', newline='\r\n')
    if dual:
        note.write_text('LayerBreak=%d\r\n%s\r\n' % (disc[1].start, output.name), encoding='utf-8', newline='')
    elif note.is_file() and note.read_bytes()[:11] == b'LayerBreak=':
        note.unlink()


def moved(made, wanted):
    """The ISO under the name that was asked for, now that the old one is closed, with its notes; PermissionError while it is not."""
    os.replace(made, wanted)
    for old, new in ((beside(made, ending), beside(wanted, ending)) for ending in ('.dvd', '.txt')):
        if made_here(new):
            new.unlink(missing_ok=True)
            if old.is_file():
                new.write_bytes(old.read_bytes().replace(made.stem.encode(), wanted.stem.encode()))
        old.unlink(missing_ok=True)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('megamix', type=Path, help='your %s folder' % ' or '.join(h.tab for h in home_games.HOMES))
    p.add_argument('output', type=Path, help='the ISO to make')
    p.add_argument('--work', type=Path, help='a folder for temporary files')
    p.add_argument('--readme', type=Path, help='a text file of your own to put on the disc as README.TXT')
    a = p.parse_args(argv)
    try:
        build(a.megamix, a.output, a.work, readme=a.readme)
    except (Problem, ValueError, OSError) as e:
        sys.exit('ISO not made: %s' % e)


if __name__ == '__main__':
    main()
