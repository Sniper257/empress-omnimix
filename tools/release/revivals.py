"""Console songs that a later arcade version brought back: the same song twice in the list once both are installed.

Everything comes from the user's own files: the console songs' names (song.txt `name`, often cut short on the discs:
GOLDEN for GOLDEN CROSS) and records (record.bin, or for EMPRESS's own songs, song.txt `id N`, record N of the game's
table), indexed once into the arcade work folder (index(): rebuilt when the MEGAMIX install or the game changes).
An imported arcade song revives a console one (case, spacing and punctuation aside, against the arcade title or its
ASCII form) when the names are the same and a chart has the same note count (song record +0x108), when the console
name starts the arcade title and two charts are alike, or when six are: a revival keeps or reworks the console charts,
while songs that only share a title (SHOOTING STAR, Shooting Star) have none alike.

MEGAMIX/songs/revived.txt keeps the pairs and which side stays (the Builder's choice):
  keep console|arcade
  <arcade style>/<folder> <console style>/<folder>
arcade_batch.py leaves out the arcade songs for `keep console`; megamix.py leaves the console songs out of the song
lists for `keep arcade` (hidden()).
"""
import json
import re
import struct
import unicodedata
from pathlib import Path

FILE = 'songs/revived.txt'
KEEP = ('console', 'arcade')
INDEX = 'console_songs.json'
EXE, EXE_TABLE, SONG_RECORD = 'EMPRESS/SLPM_552.21', 0x178bf0, 0x134
COUNTS = 0x108, 22                       # the record's note counts (shorts)


def norm(title):
    return re.sub(r'[\W_]+', '', unicodedata.normalize('NFKC', title or '').casefold())


def counts(record):
    return struct.unpack_from('<%dh' % COUNTS[1], record, COUNTS[0]) if len(record) >= COUNTS[0] + 2 * COUNTS[1] else ()


def console_songs(megamix):
    """[(style/folder, name, note counts)] of the installed console songs."""
    m = Path(megamix)
    state = json.loads((m / '.megamix' / 'installed.json').read_text(encoding='utf-8'))
    exe = (m / EXE).read_bytes() if (m / EXE).is_file() else b''
    out = []
    for r in (r for p in state['packages'].values() for r in p['songs']):
        folder = m / 'songs' / r['style'] / r['dir']
        try:
            name = next((l[5:].strip() for l in (folder / 'song.txt').read_text(encoding='utf-8').splitlines()
                         if l.startswith('name ')), '')
        except OSError:
            continue
        if (folder / 'record.bin').is_file():
            record = (folder / 'record.bin').read_bytes()
        elif r['source'] == 'id' and exe:
            record = exe[EXE_TABLE + r['sid'] * SONG_RECORD:EXE_TABLE + (r['sid'] + 1) * SONG_RECORD]
        else:
            continue
        out.append(('%s/%s' % (r['style'], r['dir']), norm(name), counts(record)))
    return out


def index(megamix, cache):
    """console_songs(), kept in cache/INDEX until the MEGAMIX install (its installed.json) or the game changes."""
    m = Path(megamix)
    stamp = ' '.join('%d %d' % (f.stat().st_size, f.stat().st_mtime_ns) if f.is_file() else '-'
                     for f in (m / '.megamix' / 'installed.json', m / EXE))
    path = Path(cache) / INDEX
    try:
        kept = json.loads(path.read_text(encoding='utf-8'))
        if kept['stamp'] == stamp:
            return [(f, n, tuple(c)) for f, n, c in kept['songs']]
    except (OSError, ValueError, KeyError):
        pass
    songs = console_songs(m)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({'stamp': stamp, 'songs': songs}, ensure_ascii=False), encoding='utf-8')
    return songs


def revives(names, mine, name, theirs):
    same = sum(1 for a, b in zip(mine, theirs) if a and a == b)
    return (name in names and same >= 1) or (len(name) >= 2 and same >= 2 and any(n.startswith(name) for n in names)) \
        or same >= 6


def find(megamix, arcade, cache):
    """[(arcade style/folder, console style/folder)]; arcade: [(style, folder, titles, record)]."""
    console = index(megamix, cache)
    pairs = []
    for style, folder, titles, record in arcade:
        names, mine = {norm(t) for t in titles if t}, counts(record)
        pairs += [('%s/%s' % (style, folder), c) for c, name, theirs in console if revives(names, mine, name, theirs)]
    return sorted(set(pairs))


def write(megamix, pairs, keep):
    path = Path(megamix) / FILE
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix('.tmp')
    tmp.write_text('keep %s\n' % keep + ''.join('%s %s\n' % p for p in pairs), encoding='utf-8')
    tmp.replace(path)


def read(megamix):
    """(keep, pairs) of songs/revived.txt; ('console', []) without one."""
    path = Path(megamix) / FILE
    keep, pairs = KEEP[0], []
    if path.is_file():
        for line in path.read_text(encoding='utf-8').splitlines():
            p = line.split()
            if len(p) == 2 and p[0] == 'keep' and p[1] in KEEP:
                keep = p[1]
            elif len(p) == 2 and p[0].count('/') == 1 and p[1].count('/') == 1:
                pairs.append((p[0], p[1]))
    return keep, pairs


def hidden(megamix):
    """{(style, folder)} of the console songs the song lists leave out."""
    keep, pairs = read(megamix)
    return {tuple(c.split('/')) for _, c in pairs} if keep == 'arcade' else set()
