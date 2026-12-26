"""The BPM a song starts at, in its record (+0x46), and the charts that start at another. Until the first note the game
goes by it, and ReMOD's floating hi-speed sets the speed from it; a record without one gives the song's lowest (+0x42)."""
import json
import struct
from collections import Counter
from pathlib import Path
from zlib import crc32

import title_colours
from song_pack import SECTOR

RECORD = '.megamix/start-bpm.json'      # {song folder: [song.txt's crc, start BPM, {chart: its own}]}
INDEX = 'catalog/start-bpm.txt'         # `<style>/<song> <chart> <BPM>`, for the launcher: only charts unlike their record
LOWEST, HIGHEST, START = 0x42, 0x44, 0x46
CHARTS = (0xd0, 0xc0, 0xc8, 0xd8, 0xe0, 0xd4, 0xc4, 0xcc, 0xdc, 0xe4)   # song.txt `F` fields: SP N/H/A/B/X, DP N/H/A/B/X


def opening(chart):
    """The BPM in force at a chart's first tick, 0 if it has none."""
    from sirius_probe import empress_chart
    bpm = 0
    for tick, command, low, _ in (empress_chart(chart) or {'events': ()})['events']:
        if tick:
            break
        if command & 15 == 4:
            bpm = (command >> 4) << 8 | low or bpm
    return bpm


def most(bpms):
    found = Counter(b for b in bpms if b)
    return found.most_common(1)[0][0] if found else 0


def of_charts(charts):
    """What most of a song's charts (their bytes) start at."""
    return most(map(opening, charts))


def charts(folder, text):
    """(index in CHARTS, bytes) of the charts a song.txt names: files of their own, or members of pack.bin (song_pack.py)."""
    for line in text.splitlines():
        word = line.split(None, 3)
        if len(word) != 4 or word[0] != 'F' or int(word[1], 16) not in CHARTS:
            continue
        name, _, member = word[3].strip().partition('#')
        with open(folder / name, 'rb') as f:
            size = -1
            if member:
                sector, size = map(int, member.split('+'))
                f.seek(sector * SECTOR)
            yield CHARTS.index(int(word[1], 16)), f.read(size)


def load(path):
    try:
        return json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return {}


def replace(path, text):
    data = text.encode('utf-8')
    if not path.is_file() or path.read_bytes() != data:
        path.parent.mkdir(parents=True, exist_ok=True)
        title_colours.write(path, data)


def apply(root, progress=print):
    """Read songs with BPM changes that are new or changed: a missing start BPM goes into the record (not a song pack's,
    which stays as released), charts that start at another into INDEX. Returns how many were read."""
    root = Path(root)
    packages = load(root / '.megamix/installed.json').get('packages')
    if packages is None:
        return 0
    released = {name for p in packages.values() for name in p.get('files', {}) if name.endswith('/record.bin')}
    known, songs, read = load(root / RECORD), {}, 0
    for path in sorted((root / 'songs').glob('*/*/record.bin')):
        folder = path.parent.relative_to(root).as_posix()
        record = bytearray(path.read_bytes())
        if len(record) != 0x134:
            continue
        lowest, highest, start = struct.unpack_from('<3h', record, LOWEST)
        if highest <= 0 or highest == lowest:
            continue
        start = max(start, 0)
        try:
            text = (path.parent / 'song.txt').read_bytes()
            old = known.get(folder)
            if isinstance(old, list) and old[:2] == [crc32(text), start]:
                songs[folder] = old
                continue
            found = {i: opening(c) for i, c in charts(path.parent, text.decode('utf-8'))}
        except (OSError, ValueError):
            continue
        read += 1
        if not start and folder + '/record.bin' not in released and most(found.values()):
            start = most(found.values())
            struct.pack_into('<h', record, START, start)
            title_colours.write(path, bytes(record))
        songs[folder] = [crc32(text), start, {str(i): b for i, b in sorted(found.items()) if b and b != start}]
    if not songs and not (root / RECORD).is_file():
        return 0
    replace(root / RECORD, json.dumps(songs, indent=0, sort_keys=True) + '\n')
    replace(root / INDEX, ''.join('%s %s %d\n' % (folder.partition('/')[2], i, b)
                                  for folder, (_, _, own) in sorted(songs.items()) for i, b in own.items()))
    if read:
        progress('Start BPM: %d songs read, %d have charts that start at another' % (read, sum(bool(s[2]) for s in songs.values())))
    return read
