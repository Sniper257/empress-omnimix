"""The older songs' background videos from the player's home version discs, for SIRIUS as a PS2 game.

A disc's video is as Konami made it for the PS2, and what moves over it is drawn by the game from containers of its own, by the
keys that are played: the song's charts and sounds stay the converted ones. sirius-discs.txt says which disc songs may be a
song; the one with the same chart is. A disc that is not there leaves its songs to the other sources (arcade_movie.py).
"""
import json
import struct
from pathlib import Path
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
LIST = 'sirius-discs.txt'
KEPT = '.megamix/disc-songs.json'
CHARTS = {0xc0, 0xc4, 0xc8, 0xcc, 0xd0, 0xd4}             # a record's NORMAL, HYPER and ANOTHER
MOVIE, START, SHAPE, BIG_BANK = 0x58, 0x60, 0x62, 0xbd      # of a record: file, first frame (s16), the picture's shape, workspace by the bank's size
SQUARE = 1                                                  # in SHAPE: with black sides, which the game shows beyond the window's
ANIMATIONS, CLIPS = (0x64, 8), (0x76, 8)                    # containers (u16), and each clip's in the high half of a u32
MOVING = slice(0x64, 0x94)
NONE = b'\xff' * 48
MARK = 0xff00                                               # + k: the container of the line `D k` (launcher main.c d1_place)
WORKSPACE = 0x708000                                        # what a song's bank has at least; larger ones say so in BIG_BANK
ROOM = WORKSPACE + 0x700000                                 # bank and unpacked containers that EMPRESS's own songs have together
SAME = .8                                                   # of a chart's notes in the same places: the same song
FILE_TABLE, FILES_AT = 0x23c2f0, ((926, 1219665), (0x38, 222701), (0, 0x1c7b1))    # the game's files; from which on they count from which sector
CONTAINERS, CONTAINERS_AT = 0x239c80, 134588
EXE, EXE_AT = 'EMPRESS/SLPM_552.21', 0x100000 - 0x80


class Part:
    """A file inside a disc image, as ffmpeg opens it."""

    def __init__(self, iso, name, offset, size):
        self.iso, self.name, self.offset, self.size = Path(iso), name, offset, size

    def __str__(self):
        return 'subfile,,start,%d,end,%d,,:%s' % (self.offset, self.offset + self.size, self.iso)

    def stat(self):
        return SimpleNamespace(st_size=self.size)

    def copy(self, path):
        with open(self.iso, 'rb') as f, open(path, 'wb') as out:
            f.seek(self.offset)
            left = self.size
            while left:
                data = f.read(min(left, 1 << 20))
                if not data:
                    raise OSError('%s ends early' % self.iso.name)
                out.write(data)
                left -= len(data)


def listed(path=HERE / LIST):
    """{arcade song: [disc songs that may be it]}, the newest disc first."""
    rows = [l.split() for l in path.read_text(encoding='utf-8').splitlines() if l and l[0] != '#']
    return {int(r[0]): r[1:] for r in rows}


def native(disc, name, exe):
    """(record, {its field: file}, {k: container}) of a disc's song."""
    style = next(s['style'] for s in disc.songs if s['dir'] == name)
    lines = [l.split() for l in disc.text('songs/%s/%s/song.txt' % (style, name)).splitlines()]
    if disc.source != 'id':
        files = {int(l[1], 16): l[3].lstrip('/') for l in lines if l[0] == 'F'}
        return disc.read('songs/%s/%s/record.bin' % (style, name)), files, {int(l[1]): l[2].lstrip('/') for l in lines if l[0] == 'D'}
    from sirius_probe import EXE_TABLE, RECORD
    at = {int(l[1]): l[4] for l in lines if l[0] == 'E'}
    sector = lambda table, row, size, field: struct.unpack_from('<I', exe, table - EXE_AT + row * size + field)[0]
    own_at = EXE_TABLE + int(name.partition('_')[2]) * RECORD
    record, files = bytearray(exe[own_at:own_at + RECORD]), {}
    for field in CHARTS | {MOVIE}:
        number = struct.unpack_from('<I', record, field)[0]
        if number:
            files[field] = at.get(sector(FILE_TABLE, number, 12, 0) + next(base for first, base in FILES_AT if number >= first))
    own = sorted({struct.unpack_from('<H', record, ANIMATIONS[0] + 2 * i)[0] for i in range(ANIMATIONS[1])} - {0xffff})
    for start, step, count in ((ANIMATIONS[0], 2, ANIMATIONS[1]), (CLIPS[0], 4, CLIPS[1])):
        for place in range(start, start + step * count, step):
            number = struct.unpack_from('<H', record, place)[0]
            if number in own:
                struct.pack_into('<H', record, place, MARK + own.index(number))
    return bytes(record), files, {k: at.get(sector(CONTAINERS, number, 16, 4) + CONTAINERS_AT) for k, number in enumerate(own)}


def notes(raw):
    from sirius_probe import empress_chart
    chart = empress_chart(raw)
    return {(t, command & 15, command >> 4) for t, command, _, _ in chart['events'] if command & 15 < 2} if chart else set()


def same(a, b):
    near = sum(any((t + e, side, lane) in b for e in (-1, 0, 1)) for t, side, lane in a)
    return min(len(a), len(b)) > 0 and near >= SAME * max(len(a), len(b))


def ours(folder):
    """({chart field: (file, place, size)}, the largest bank) of an installed song."""
    charts, bank = {}, 0
    for line in (folder / 'song.txt').read_text(encoding='utf-8').splitlines():
        f = line.split()
        if len(f) != 4 or f[0] != 'F' or f[3].startswith('/'):
            continue
        field, (name, _, place) = int(f[1], 16), f[3].partition('#')
        first, _, size = place.partition('+')
        sounds = 0xe8 <= field < 0x108 and (field - 0xe8) % 8 < 4
        if field not in CHARTS and not sounds:
            continue
        size = int(size or (folder / name).stat().st_size)
        if field in CHARTS:
            charts[field] = folder / name, int(first or 0) * 2048, size
        else:
            bank = max(bank, size)
    return charts, bank


def part_of(path, at, size):
    with open(path, 'rb') as data:
        data.seek(at)
        return data.read(size)


def unpacked(container):
    """What a container takes in memory: the sizes in its header, unpacked and packed by turns."""
    count = struct.unpack_from('<H', container, 2)[0]
    return sum(struct.unpack_from('<%dI' % (2 * count + 2), container, 8)[::2])


def find(songs, iso, exe, kept=None, progress=print):
    """songs: {arcade song: its installed folder}; iso: EMPRESS's, with the other discs beside it; kept: a file with which disc song each
    was the last time, for songs and discs that have not changed. Returns {song: its video (movie:
    Part, start, square) and what moves over it (moving: bytes of the record, containers: {k: bytes}, big: whether the record says a large bank)}."""
    import black_anothers
    import discs
    wanted = {number: names for number, names in listed().items() if number in songs}
    known = discs.supported()
    images = {source: path for source, (_, path) in discs.beside(iso, known).items()}
    try:
        before = json.loads(kept.read_text(encoding='utf-8'))
    except (AttributeError, OSError, ValueError):
        before = {}
    dated = lambda path: (path.name, path.stat().st_size, path.stat().st_mtime_ns)
    dates, now = {source: dated(Path(path)) for source, path in images.items()}, {}
    opened, out, crowded, unlike = {}, {}, [], []
    for number, names in sorted(wanted.items()):
        charts, bank = ours(songs[number])
        there = [n for n in names if n.partition('_')[0] in images]
        state = repr([there, sorted({dates[n.partition('_')[0]] for n in there}), [(f, *dated(path), at) for f, (path, at, _) in sorted(charts.items())]])
        known_as = before.get(str(number), [None])
        again = known_as[0] != state
        mine = {field: notes(part_of(*place)) for field, place in charts.items()} if again else {}
        now[number] = [state, None]
        for name in there if again else known_as[1:] if known_as[1] else ():
            source = name.partition('_')[0]
            disc = opened.get(source) or opened.setdefault(source, black_anothers.Disc(images[source], source))
            record, files, moving = native(disc, name, exe)
            if again and not (files.get(MOVIE) and any(files.get(f) and same(notes(disc.read(files[f])), mine[f]) for f in mine)):
                continue
            now[number][1] = name
            containers = {k: disc.read(file) for k, file in moving.items()}
            if containers and max(bank, WORKSPACE) + sum(map(unpacked, containers.values())) > ROOM and bank > WORKSPACE:
                crowded.append(number)
                break
            out[number] = SimpleNamespace(movie=disc.part(files[MOVIE]), start=struct.unpack_from('<h', record, START)[0], square=record[SHAPE] & SQUARE, containers=containers,
                                          moving=record[MOVING] if containers else NONE, big=not containers or bank > WORKSPACE)
            break
        else:
            unlike += [number] * bool(there)
    if kept and now != {int(n): row for n, row in before.items()}:
        kept.parent.mkdir(parents=True, exist_ok=True)
        kept.write_text(json.dumps(now, indent=0) + '\n', encoding='utf-8')
    names = {source: name for source, name, _ in known}
    absent = sorted({names[n.partition('_')[0]] for number, of in wanted.items() if number not in out for n in of} - {names[s] for s in images})
    progress('videos from your discs: %d songs, %d with what moves over them' % (len(out), sum(bool(v.containers) for v in out.values()))
             + ('; more with these ISOs beside the EMPRESS one: %s' % ', '.join(absent) if absent else ''))
    if crowded:
        progress('these songs\' videos come from the arcade data, as the PS2 has not enough memory for their disc version with its moving graphics: %s' % ', '.join(map(str, crowded)))
    if unlike:
        progress('these songs\' videos come from the arcade data, as the song on your disc has other charts: %s' % ', '.join(map(str, unlike)))
    return out


def dress(folder, found=None):
    """An installed song's record for its video's shape, and its own files and record for what moves over it; as they were without `found`."""
    from title_colours import write
    path, text = folder / 'record.bin', folder / 'song.txt'
    lines = text.read_text(encoding='utf-8').splitlines()
    had = {l.split()[2] for l in lines if l.startswith('D ')}
    record = bytearray(path.read_bytes())
    record[SHAPE] = record[SHAPE] & ~SQUARE | (found.square if found else 0)
    if had or found and found.containers:
        record[MOVING] = found.moving if found else NONE
        record[BIG_BANK] = found.big if found else 1
    made = {'layer_%d.bin' % k: data for k, data in found.containers.items()} if found else {}
    for name, data in {**made, 'record.bin': bytes(record)}.items():
        if not (folder / name).is_file() or (folder / name).read_bytes() != data:
            write(folder / name, data)
    kept = [l for l in lines if not l.startswith('D ')] + ['D %d layer_%d.bin' % (k, k) for k in sorted(found.containers if found else ())]
    if kept != lines:
        write(text, ('\n'.join(kept) + '\n').encode())
    for name in had - set(made):
        (folder / name).unlink(missing_ok=True)
