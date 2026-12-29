"""SIRIUS PS2's black ANOTHERs: a song's fourth chart. Most are in the arcade's data, as LEGGENDARIA: where a black ANOTHER of the
home versions is there too, the notes are the same. Those that no arcade had come from the player's own discs, with their sounds;
one is made from its ANOTHER (kiraku.py)."""
import hashlib
import json
import struct
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
SINGLE, DOUBLE = 4, 10                                  # the slots of a .1 file
MADE = {17016: 12}                                      # song: its level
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
OVER = struct.pack('<iI', 0x7fffffff, 0)                # what ends a chart of the arcade's


def in_arcade(songs, sources, folder, progress=print):
    """Levels for the arcade's unlisted ones, and the made ones among each song's charts; songs, sources: as arcade_batch.py has them."""
    import arcade_convert as C
    import arcade_data as A
    from kiraku import harder
    from sirius_charts import with_charts
    for song in songs:
        number = song['id']
        if number in UNLISTED:
            song['levels'] = dict(song['levels'], SPX=UNLISTED[number])
        if number in MADE and not song['levels']['SPX']:
            data = C._song_files(sources[number])[0]('.1')
            another = next((data[at:at + size] for slot, at, size in A.chart_directory(data) if C.SLOTS.get(slot) == 'SPA'), None)
            if another:
                sources[number] = with_charts(sources[number], number, {SINGLE: harder(another) + OVER}, folder)
                song['levels'] = dict(song['levels'], SPX=MADE[number])
                progress('black ANOTHER made from ANOTHER: %d %s' % (number, song['title']))


class Disc:
    """The files of one of the player's discs, as megamix.py makes them."""

    def __init__(self, iso, source, bundle=HERE / 'release.mmr'):
        with zipfile.ZipFile(bundle) as z:
            recipes = next(d['recipes'] for d in json.loads(z.read('release.json'))['discs'] if d['source'] == source)
            recipe = json.loads(z.read(recipes.get('append') or recipes['console']))
        self.iso, self.made, self.files = Path(iso), recipe['files'], recipe['package']['files']

    def read(self, name):
        from chart_transform import convert
        how, wanted = self.made[name], self.files[name]
        with open(self.iso, 'rb') as f:
            f.seek(how['offset'])
            data = f.read(how.get('source_bytes', wanted['bytes']))
        if how['op'] == 'chart':
            data = convert(how['transform'], data, wanted['bytes'])
        if hashlib.sha256(data).hexdigest() != wanted['sha256']:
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
    (folder / PACK).write_bytes(pack)
    (folder / MUSIC).write_bytes(disc.read(music))
    (folder / 'record.bin').write_bytes(record)
    text = (folder / 'song.txt').read_text(encoding='utf-8').splitlines()
    at = text.index('arcade %d' % number)
    said = ['catalog ' + l for l in F.catalog_lines(folder.name, names, number).splitlines() if l.startswith('C ')]
    (folder / 'song.txt').write_text('\n'.join(text[:at] + said + text[at:] + lines + ['F %x 2 %s' % (MUSIC_FIELD, MUSIC)]) + '\n', encoding='utf-8')


def from_discs(songs, iso, progress=print):
    """songs: {number: its folder among the converted songs}; iso: EMPRESS's, with the others beside it. Returns the songs that got one."""
    import discs
    wanted = {n: folder for n, folder in songs.items() if n in DISC and not (folder / PACK).is_file()}
    if not wanted:
        return set()
    images = {source: path for source, (_, path) in discs.beside(iso, discs.supported()).items()}
    done, missing = set(), {}
    for source in sorted({DISC[n][0] for n in wanted}):
        numbers = sorted(n for n in wanted if DISC[n][0] == source)
        if source not in images:
            missing[source] = len(numbers)
            continue
        disc = Disc(images[source], source)
        for number in numbers:
            try:
                add(wanted[number], number, disc)
                done.add(number)
            except (OSError, ValueError, KeyError) as e:
                progress('black ANOTHER of %d left out: %s' % (number, e))
    names = {source: name for source, name, _ in discs.supported()}
    progress('black ANOTHERs from your discs: %d' % len(done) + ''.join('; %d more with %s beside the EMPRESS ISO' % (n, names[source]) for source, n in missing.items()))
    return done
