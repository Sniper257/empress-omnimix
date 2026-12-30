"""SIRIUS PS2's black ANOTHERs: a song's fourth chart. Most are in the arcade's data, as LEGGENDARIA: where a black ANOTHER of the
home versions is there too, the notes are the same. Those that no arcade had come from the player's own discs, with their sounds."""
import hashlib
import json
import struct
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
UNLISTED = {14012: 10}                                  # charts of the arcade's data that its list has no level for: single play's, the home version's
# of a disc's: levels, charts (single and double play), then the keys' sounds and the music, by the names megamix.py gives its files
DISC = {
    15001: ('djt', (12, 12), ('a/1f/09', 'a/41/5d'), 'a/48/24', 'a/0c/0c'),
    15030: ('djt', (11, 0), ('a/33/40', None), 'a/10/00', 'a/51/31'),
    15032: ('djt', (12, 0), ('a/27/08', None), 'a/61/19', 'a/6e/13'),
    15020: ('djt', (0, 12), (None, 'a/25/41'), 'a/6b/1b', 'a/71/07'),
    16020: ('id', (12, 12), ('a/2d/3e', 'a/6b/23'), 'a/36/43', 'a/1b/55'),
    16024: ('id', (11, 0), ('a/77/0a', None), 'a/50/22', 'a/26/5e'),
    16000: ('id', (12, 12), ('a/7a/44', 'a/25/50'), 'a/09/18', 'a/14/24'),
    16016: ('id', (11, 12), ('a/54/04', 'a/5b/3e'), 'a/2d/07', 'a/7b/44'),
    16017: ('id', (12, 12), ('a/23/1e', 'a/1b/0c'), 'a/82/14', 'a/7d/3b'),
    4020: ('pb', (10, 0), ('a/39/12', None), 'a/22/17', 'a/6e/1a'),
    9001: ('pb', (10, 0), ('a/20/18', None), 'a/41/37', 'a/3d/3c'),
    9051: ('pb', (11, 11), ('a/2b/0b', 'a/85/0a'), 'a/6b/08', 'a/4f/47'),
    11028: ('pb', (10, 0), ('a/7d/24', None), 'a/0a/0c', 'a/01/1d'),
}
PACK, MUSIC = 'black.bin', 'black_music.bin'            # in the song's folder: charts and keys' sounds; the music
CHART_FIELDS, KEYS_FIELD, MUSIC_FIELD = (0xe0, 0xe4), 0x100, 0x104      # of a record (arcade_songfolder.py)
LEVEL_FIELDS, NOTE_FIELDS = (0x4e, 0x53), (0x110, 0x122)
SECTOR = 2048


def in_arcade(songs):
    """Levels for the arcade's unlisted ones; songs: as arcade_batch.py has them."""
    for song in songs:
        if song['id'] in UNLISTED:
            song['levels'] = dict(song['levels'], SPX=UNLISTED[song['id']])


class Disc:
    """The files of one of the player's discs, as megamix.py makes them."""

    def __init__(self, iso, source, bundle=HERE / 'release.mmr'):
        with zipfile.ZipFile(bundle) as z:
            recipes = next(d['recipes'] for d in json.loads(z.read('release.json'))['discs'] if d['source'] == source)
            recipe = json.loads(z.read(recipes.get('append') or recipes['console']))
        self.iso, self.source, self.made, self.files = Path(iso), source, recipe['files'], recipe['package']['files']
        self.songs, self.bundle = recipe['package'].get('songs', []), bundle

    def text(self, name):
        with zipfile.ZipFile(self.bundle) as z:
            return z.read('blobs/' + self.made[name]['blob']).decode('utf-8')

    def part(self, name):
        from disc_movies import Part
        return Part(self.iso, name.replace('/', '-'), self.made[name]['offset'], self.files[name]['bytes'])

    def read(self, name):
        how, wanted = self.made[name], self.files[name]
        with open(self.iso, 'rb') as f:
            def at(offset, size):
                f.seek(offset)
                return f.read(size)
            if how['op'] == 'edit':
                from source_edit import apply
                data = apply(how, at)
            elif how['op'] == 'bga':
                from bga_transform import from_iso
                data = from_iso(how, at)
            else:
                data = at(how['offset'], how.get('source_bytes', wanted['bytes']))
        if how['op'] == 'chart':
            from chart_transform import convert
            data = convert(how['transform'], data, wanted['bytes'])
        elif how['op'] == 'container':
            from source_edit import normalize_container
            data = normalize_container(data)
        return self.checked(name, data)

    def checked(self, name, data):
        if hashlib.sha256(data).hexdigest() != self.files[name]['sha256']:
            raise ValueError('%s: %s is not as on the disc this release knows' % (self.iso.name, name))
        return data


def add(folder, number, disc):
    """A song folder of the converted songs gets its black ANOTHER from the disc."""
    import arcade_songfolder as F
    _, levels, charts, keys, music = DISC[number]
    parts = [(field, 4, disc.read(name)) for field, name in zip(CHART_FIELDS, charts) if name] + [(KEYS_FIELD, 2, disc.read(keys))]
    record, lines, pack = bytearray((folder / 'record.bin').read_bytes()), [], b''
    for field, size, data in parts:
        lines.append('F %x %d %s#%d+%d' % (field, size, PACK, len(pack) // SECTOR, len(data)))
        pack += data + bytes(-len(data) % SECTOR)
    names = []
    for play, (level, name) in enumerate(zip(levels, charts)):
        if name:
            record[LEVEL_FIELDS[play]] = level
            notes = F.ply_counts(parts[len(names)][2])
            struct.pack_into('<HH' if play else '<H', record, NOTE_FIELDS[play], *(notes if play else [sum(notes)]))
            names.append(('SPX', 'DPX')[play])
    sounds = disc.read(music)
    text = (folder / 'song.txt').read_text(encoding='utf-8').splitlines()
    at = text.index('arcade %d' % number)
    said = ['catalog ' + l for l in F.catalog_lines(folder.name, names, number).splitlines() if l.startswith('C ')]
    (folder / MUSIC).write_bytes(sounds)
    (folder / 'record.bin').write_bytes(record)
    (folder / 'song.txt').write_text('\n'.join(text[:at] + said + text[at:] + lines + ['F %x 2 %s' % (MUSIC_FIELD, MUSIC)]) + '\n', encoding='utf-8')
    (folder / PACK).write_bytes(pack)                   # last: with it the song has its black ANOTHER (from_discs)


def fourth(folder):
    """A song's fourth charts from the arcade's data: {field: (file, sector, bytes; 0 = the whole file)}."""
    out = {}
    for line in (folder / 'song.txt').read_text(encoding='utf-8').splitlines():
        f = line.split()
        if len(f) == 4 and f[0] == 'F' and int(f[1], 16) in CHART_FIELDS and not f[3].startswith(PACK):
            name, _, place = f[3].partition('#')
            out[int(f[1], 16)] = name, *(int(v or 0) for v in place.partition('+')[::2])
    return out


def without_disc(folder, levels):
    """A song with the arcade's fourth chart that got the disc's on top (the release of 29 December 2026 did that, and
    the launcher takes no song with a chart listed twice): the arcade's alone again."""
    import arcade_songfolder as F
    own, record = fourth(folder), bytearray((folder / 'record.bin').read_bytes())
    for play, field in enumerate(CHART_FIELDS):
        level, notes = 0, (0, 0)
        if field in own:
            name, sector, size = own[field]
            data = (folder / name).read_bytes()
            level, notes = levels.get(('SPX', 'DPX')[play], 0), F.ply_counts(data[sector * SECTOR:sector * SECTOR + size] if size else data)
        record[LEVEL_FIELDS[play]] = level
        struct.pack_into('<HH' if play else '<H', record, NOTE_FIELDS[play], *(notes if play else [sum(notes)]))
    kept = []
    for line in (folder / 'song.txt').read_text(encoding='utf-8').splitlines():
        f = line.split()
        if not (f[:1] == ['F'] and f[-1].startswith((PACK, MUSIC)) or f[:1] == ['catalog'] and line in kept):
            kept.append(line)
    (folder / 'record.bin').write_bytes(record)
    (folder / 'song.txt').write_text('\n'.join(kept) + '\n', encoding='utf-8')
    for name in (PACK, MUSIC):
        (folder / name).unlink(missing_ok=True)


def from_discs(songs, iso, progress=print, levels=()):
    """songs: {number: its folder among the converted songs}; iso: EMPRESS's, with the others beside it; levels: {number: the
    arcade's}. A song that has the arcade's fourth chart keeps that one. Returns the songs whose folders changed."""
    import discs
    mended = {n for n, folder in songs.items() if n in DISC and (folder / PACK).is_file() and fourth(folder)}
    for n in mended:
        without_disc(songs[n], dict(levels).get(n, {}))
    wanted = {n: folder for n, folder in songs.items() if n in DISC and not (folder / PACK).is_file() and not fourth(folder)}
    if not wanted:
        return mended
    try:
        known = discs.supported()
    except (OSError, KeyError, ValueError) as e:
        progress('black ANOTHERs from your discs left out: %s' % e)
        return mended
    images = {source: path for source, (_, path) in discs.beside(iso, known).items()}
    done, missing, disc = set(), {}, None
    for source in sorted({DISC[n][0] for n in wanted}):
        numbers = sorted(n for n in wanted if DISC[n][0] == source)
        if source not in images:
            missing[source] = len(numbers)
            continue
        for number in numbers:
            try:
                disc = disc if disc and disc.source == source else Disc(images[source], source)
                add(wanted[number], number, disc)
                done.add(number)
            except (OSError, ValueError, KeyError, StopIteration) as e:
                progress('black ANOTHER of %d left out: %s' % (number, e))
    names = {source: name for source, name, _ in known}
    progress('black ANOTHERs from your discs: %d' % len(done) + ''.join('; %d more with %s beside the EMPRESS ISO' % (n, names[source]) for source, n in missing.items()))
    return done | mended
