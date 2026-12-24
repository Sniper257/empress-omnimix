"""The BPM a song starts at, in its record (+0x46). Until the first note the game goes by it, and ReMOD's floating
hi-speed sets the speed from it; a record without one gives the song's lowest (+0x42)."""
import json
import struct
from collections import Counter
from pathlib import Path

import title_colours
from song_pack import SECTOR

RECORD = '.megamix/start-bpm.json'      # {song folder: BPM} set in place (the launcher's cache key does not see records)
LOWEST, HIGHEST, START = 0x42, 0x44, 0x46
CHARTS = range(0xc0, 0xe8, 4)           # a song.txt `F <field> 4 <chart>` line's fields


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


def of_charts(charts):
    """What most of a song's charts (their bytes) start at."""
    found = Counter(b for b in map(opening, charts) if b)
    return found.most_common(1)[0][0] if found else 0


def missing(record):
    lowest, highest, start = struct.unpack_from('<3h', record, LOWEST)
    return highest > 0 and highest != lowest and start <= 0


def charts(folder):
    """The charts a song.txt names: files of their own, or members of pack.bin (song_pack.py)."""
    for line in (folder / 'song.txt').read_text(encoding='utf-8').splitlines():
        word = line.split(None, 3)
        if len(word) != 4 or word[0] != 'F' or int(word[1], 16) not in CHARTS:
            continue
        name, _, member = word[3].strip().partition('#')
        with open(folder / name, 'rb') as f:
            if member:
                sector, size = map(int, member.split('+'))
                f.seek(sector * SECTOR)
                yield f.read(size)
            else:
                yield f.read()


def apply(root, progress=print):
    """Into the records of installed songs with BPM changes that have none; song packs stay as released."""
    root = Path(root)
    try:
        packages = json.loads((root / '.megamix/installed.json').read_text(encoding='utf-8'))['packages']
    except FileNotFoundError:
        return 0
    released = {name for p in packages.values() for name in p.get('files', {}) if name.endswith('/record.bin')}
    done = {}
    for path in sorted((root / 'songs').glob('*/*/record.bin')):
        folder = path.parent.relative_to(root).as_posix()
        record = bytearray(path.read_bytes())
        if folder + '/record.bin' in released or len(record) != 0x134 or not missing(record):
            continue
        try:
            bpm = of_charts(charts(path.parent))
        except (OSError, ValueError):
            continue
        if bpm:
            struct.pack_into('<h', record, START, bpm)
            title_colours.write(path, bytes(record))
            done[folder] = bpm
    if done:
        try:
            done = {**json.loads((root / RECORD).read_text(encoding='utf-8')), **done}
        except (OSError, ValueError):
            pass
        title_colours.write(root / RECORD, (json.dumps(done, indent=0, sort_keys=True) + '\n').encode('utf-8'))
        progress('Start BPM: %d songs' % len(done))
    return len(done)
