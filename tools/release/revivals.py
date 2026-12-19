"""Console songs that a later arcade version brought back: the same song twice in the list once both are installed.

An imported arcade song revives a console one when their titles are the same (the arcade title or its ASCII form
against the console song's title in published_catalog.json, case, spacing and punctuation aside) and at least one
chart has the same note count (song record +0x108: a revival keeps or reworks the console charts; songs that only
share a title, such as SHOOTING STAR and Shooting Star, have none alike). A console song's record is its folder's
record.bin, or for EMPRESS's own songs (song.txt `id N`) record N of the game's table.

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
CATALOG = Path(__file__).resolve().with_name('published_catalog.json')
EXE, EXE_TABLE, SONG_RECORD = 'EMPRESS/SLPM_552.21', 0x178bf0, 0x134
COUNTS = 0x108, 22                       # the record's note counts (shorts)


def norm(title):
    return re.sub(r'[\W_]+', '', unicodedata.normalize('NFKC', title or '').casefold())


def counts(record):
    return struct.unpack_from('<%dh' % COUNTS[1], record, COUNTS[0]) if len(record) >= COUNTS[0] + 2 * COUNTS[1] else ()


def console_songs(megamix):
    """[(style, folder, title, record)] of the installed console songs."""
    m = Path(megamix)
    state = json.loads((m / '.megamix' / 'installed.json').read_text(encoding='utf-8'))
    titles = {(s['source'], s['sid']): s['name'] for s in json.loads(CATALOG.read_text(encoding='utf-8'))['sources']}
    exe = (m / EXE).read_bytes() if (m / EXE).is_file() else b''
    out = []
    for r in (r for p in state['packages'].values() for r in p['songs']):
        title = titles.get((r['source'], r['sid']))
        folder = m / 'songs' / r['style'] / r['dir']
        if not title:
            continue
        if (folder / 'record.bin').is_file():
            record = (folder / 'record.bin').read_bytes()
        elif r['source'] == 'id' and exe:
            record = exe[EXE_TABLE + r['sid'] * SONG_RECORD:EXE_TABLE + (r['sid'] + 1) * SONG_RECORD]
        else:
            continue
        out.append((r['style'], r['dir'], title, record))
    return out


def find(megamix, arcade):
    """[(arcade style/folder, console style/folder)]; arcade: [(style, folder, titles, record)]."""
    by_title = {}
    for style, folder, title, record in console_songs(megamix):
        by_title.setdefault(norm(title), []).append(('%s/%s' % (style, folder), counts(record)))
    pairs = []
    for style, folder, titles, record in arcade:
        mine = counts(record)
        for key in {norm(t) for t in titles if t}:
            for console, theirs in by_title.get(key, ()):
                if any(a and a == b for a, b in zip(mine, theirs)):
                    pairs.append(('%s/%s' % (style, folder), console))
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
