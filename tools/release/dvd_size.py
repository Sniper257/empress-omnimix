"""SIRIUS as a PS2 game on one DVD: without the EMPRESS disc's own songs, its movies as good as the space allows.

The songs of the EMPRESS disc (in its folder and in older versions') leave the lists, and what only they use is deleted.
.megamix/dvd.json holds {"limit": the DVD's bytes, "dropped": files that are missing on purpose, "movies": {movie: bits a second}, "plan": PLAN they
were made with, "samples": {movie: what its movie takes at QUALITIES}}. The other songs, the game's own files and the preview's stay.
"""
import json
import math
import os
import re
import shutil
from pathlib import Path

from title_colours import is_sirius

RECORD = '.megamix/dvd.json'
LIMIT, DUAL_LAYER = 4_700_000_000, 8_500_000_000        # bytes on a DVD; with two layers some room is lost, as no song may lie on both
SECTOR = 2048
CACHE = 60_000_000                     # what the launcher's cache takes, made last
PLAN = 3                                # raised when the room is shared out in another way: the movies are made again
QUALITIES = 2, 5, 12, 31                # MPEG-2 quantisers a movie is sampled with
ASSET = re.compile(r'\ba/[0-9a-f]{2}/[0-9a-f]{2}\b')


def load(root):
    try:
        record = json.loads((Path(root) / RECORD).read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return {}
    return record if isinstance(record, dict) else {}


def save(root, record):
    path = Path(root) / RECORD
    tmp = path.with_suffix('.tmp')
    tmp.write_text(json.dumps(record, sort_keys=True, separators=(',', ':')) + '\n', encoding='utf-8')
    os.replace(tmp, path)


def limit(root):
    return load(root).get('limit', LIMIT)


def enabled(root):
    return (Path(root) / RECORD).is_file()


def dropped(root):
    return frozenset(load(root).get('dropped', ()))


def disc_songs(state):
    """[(style, folder)] of the EMPRESS disc's songs."""
    return [(r['style'], r['dir']) for r in state['packages']['id']['songs']]


def hidden(root, state):
    return frozenset(disc_songs(state)) if enabled(root) else frozenset()


def assets(path):
    return set(ASSET.findall(path.read_text(encoding='utf-8', errors='replace')))


def twice(files):
    """The disc's large files as files of their own: the game reads its copies in a/."""
    kept = {row['sha256'] for name, row in files.items() if name.startswith('a/')}
    return {name for name, row in files.items() if re.fullmatch(r'EMPRESS/\w+\.DAT', name) and row['sha256'] in kept}


def drop(root, progress=print, limit=None):
    """Take the EMPRESS disc's songs out; limit: of the DVD from now on. Returns the bytes freed."""
    import megamix as M
    root = Path(root).absolute()
    state = json.loads((root / '.megamix/installed.json').read_text(encoding='utf-8'))
    if not is_sirius(root):
        progress('DVD size: only for SIRIUS as a PS2 game; nothing left out')
        return 0
    record, songs = load(root), disc_songs(state)
    if limit and record and record.get('limit', LIMIT) != limit:
        record = dict(record, limit=limit, movies={} if limit > record.get('limit', LIMIT) else record.get('movies', {}))    # with more room they are made better
        save(root, record)
    folders = {root / 'songs' / style / name for style, name in songs}
    theirs = set().union(*(assets(f / 'song.txt') for f in folders if (f / 'song.txt').is_file()))
    if theirs or not record:
        kept = [p for p in root.glob('songs/*/*/song.txt') if p.parent not in folders]
        kept += [root / 'EMPRESS/base.txt', *(root / 'launcher/preview').glob('*.txt')]
        spare = theirs - set().union(*map(assets, kept))
        own = tuple('songs/%s/%s/' % s for s in songs)
        gone = {n for n in state['packages']['id']['files'] if n in spare or n.startswith(own)}
        record = dict(record, limit=limit or record.get('limit', LIMIT), dropped=sorted(gone | set(record.get('dropped', ()))))
        save(root, record)                                                  # first: a stopped run goes on
        M.reindex(root, lambda *a: None)
    spare = twice(state['packages']['id']['files']) - set(record['dropped'])
    if spare:
        save(root, dict(record, dropped=sorted(spare | set(record['dropped']))))
    freed = 0
    for name in load(root)['dropped']:
        path = root / name
        if path.is_file():
            freed += path.stat().st_size
            path.unlink()
    for folder in folders:
        shutil.rmtree(folder, ignore_errors=True)
    if freed:
        progress('DVD size: without the EMPRESS disc\'s %d songs and files that are there twice, %.1f GB less' % (len(songs), freed / 1e9))
    return freed


def size(root, without=()):
    """What the folder takes on a disc, its files in whole sectors."""
    without = {Path(p) for p in without}
    total = 0
    for folder, _, names in os.walk(root):
        for name in names:
            path = Path(folder) / name
            if path not in without:
                total += -(-path.stat().st_size // SECTOR) * SECTOR
    return total


def bits(sample, quality):
    """What a movie takes at a quantiser, between the sampled ones (sizes fall as a power of it)."""
    points = list(zip(QUALITIES, sample))
    for (a, x), (b, y) in zip(points, points[1:]):
        if quality <= b:
            break
    return x * (quality / a) ** (math.log(y / x) / math.log(b / a))


def quantiser(sample, bits_wanted):
    """The quantiser at which a movie takes so many bits (bits falls as it rises)."""
    low, high = QUALITIES[0], QUALITIES[-1]
    for _ in range(30):
        middle = (low + high) / 2
        low, high = (middle, high) if bits(sample, middle) > bits_wanted else (low, middle)
    return high


def share(samples, seconds, budget, highest, least=QUALITIES[0]):
    """{movie: bits a second}: every movie at the same quantiser, the lowest from `least` on with which all fit the budget (bytes)."""
    def rates(quality):
        return {k: min(highest, bits(samples[k], quality) / seconds[k]) for k in samples}

    def fits(quality):
        return sum(r * seconds[k] for k, r in rates(quality).items()) <= budget * 8
    low, high = least, QUALITIES[-1]
    if fits(low):
        return rates(low)
    if not fits(high):
        raise ValueError('The movies do not fit on a DVD beside the songs, not even at their smallest')
    for _ in range(30):
        middle = (low + high) / 2
        low, high = (low, middle) if fits(middle) else (middle, high)
    return rates(high)
