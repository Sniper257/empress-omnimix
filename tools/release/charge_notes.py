"""Which charts have charge notes, for the CN / HCN / MSS badges of song select: read from the holds stored behind a
chart's events (holds_format.py). A chart has one kind; MSS (turntable holds back to back) goes before CN and HCN."""
import json
import struct
from pathlib import Path
from zlib import crc32

from start_bpm import charts, load, replace

RECORD = '.megamix/charge-notes.json'   # {song folder: [song.txt's crc, {chart: kind}]}
INDEX = 'catalog/charge-notes.txt'      # `<style>/<song> <kinds>`, for the launcher: 2 bits a chart, hexadecimal
CN, HCN, MSS = 1, 2, 3
MARK = b'holds/'                        # song.txt of a song with charge notes names their sprites


def kind(chart):
    """CN, HCN, MSS or 0 for a chart's bytes. Turntable holds alone count as CN, hell ones as HCN."""
    import holds_format as H
    from chart_transform import crypt, decode_lz
    data = decode_lz(crypt(chart, 'empress', True))
    at = data.rfind(H.MAGIC)
    if at < 0 or at % 8:
        return 0
    version, count = struct.unpack_from('<HH', data, at + 4)
    if version != H.VERSION or at + 8 + count * H.RECORD.size > len(data):
        return 0
    ends, found = {}, 0
    for start, end, lane, k, _ in H.RECORD.iter_unpack(data[at + 8:at + 8 + count * H.RECORD.size]):
        if k in (H.BSS, H.HBSS):
            if ends.get(lane) == start:
                return MSS
            ends[lane] = end
        found = max(found, HCN if k in (H.HCN, H.HBSS) else CN)
    return found


def apply(root, progress=print):
    """Read the songs with charge notes that are new or changed and list them for the launcher. Returns how many."""
    root = Path(root)
    known, songs, read = load(root / RECORD), {}, 0
    for path in sorted((root / 'songs').glob('*/*/song.txt')):
        folder = path.parent.relative_to(root / 'songs').as_posix()
        try:
            text = path.read_bytes()
            if MARK not in text:
                continue
            crc, old = crc32(text), known.get(folder)
            if isinstance(old, list) and old[0] == crc:
                songs[folder] = old
                continue
            found = {str(i): kind(c) for i, c in charts(path.parent, text.decode('utf-8'))}
        except (OSError, ValueError):
            continue
        read += 1
        songs[folder] = [crc, {i: k for i, k in sorted(found.items()) if k}]
        if read % 100 == 0:
            progress('Charge notes: %d songs read' % read)
    if not songs and not (root / RECORD).is_file():
        return 0
    replace(root / RECORD, json.dumps(songs, indent=0, sort_keys=True) + '\n')
    replace(root / INDEX, ''.join('%s %x\n' % (folder, sum(k << 2 * int(i) for i, k in own.items()))
                                  for folder, (_, own) in sorted(songs.items()) if own))
    if read:
        progress('Charge notes: %d songs read, %d have them' % (read, sum(bool(s[1]) for s in songs.values())))
    return read
