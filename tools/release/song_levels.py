"""How loud an arcade song's keysounds and backing stream play: level with each other and, on the whole, with the discs'
own songs (nine of them and All My Turn: RMS 4,000 to 5,700 of 32,768 in autoplay, 4,500 on average).

The game plays a bank's sound at its row's volume (+0xc) * 89.3 / 16383 and a stream at its header's (+0x28) * 125 / 16383.
The arcade levels its songs by a volume of 0..127 each (music_data +0x680)."""
import os
import struct
from pathlib import Path

from song_pack import SECTOR

MARK = 'levelled'                       # song.txt line of a song with these levels
SOUND, STREAM = .935, .69               # of the arcade volume; a stream is stored at 0.965 (arcade_convert.NATIVE_STREAM_GAIN)
MIXED = 169, 120                        # (sound, stream) of a song whose sounds are stored at its volume (arcade_convert.streamed)
ROWS, VOLUME, HEADER_VOLUME = 0x8000, 0xc, 0x28


def of_volume(volume):
    """(sound, stream) for a song with every arcade sound as it is."""
    return round(volume * SOUND), round(volume * STREAM)


def stored(volume):
    """What a song's sounds are scaled by when they are stored for MIXED's volumes: then as loud as of_volume's."""
    return min(1.0, volume * SOUND / MIXED[0])


def earlier(stream, start_ms):
    """(sound, stream) for a converted song from before, whose sounds all had volume 76, by its stream's volume and the
    length of its bank's first sound. Song volume * 100 / 127 was the stream's; 127 was that of a silent one beside premixed
    BGM, and a silent first sound of 1 ms starts a stream of mixed BGM."""
    return MIXED if stream == 127 or start_ms == 1 else of_volume(stream * 1.27)


def files(folder, lines):
    """{record field: (path, offset)} of the banks and streams a song.txt names."""
    out = {}
    for line in lines:
        word = line.split(None, 3)
        if len(word) == 4 and word[0] == 'F' and 0xe8 <= int(word[1], 16) < 0x108 and not word[3].startswith('/'):
            name, _, member = word[3].strip().partition('#')
            out[int(word[1], 16)] = folder / name, int(member.split('+')[0]) * SECTOR if member else 0
    return out


def level(folder, lines):
    """Set the volumes of an installed song in place."""
    found, levels = files(folder, lines), {}
    banks = {}
    for field in sorted(found):
        if (field - 0xe8) % 8 < 4:                      # a premixed song has one stream for the banks of all difficulties
            banks.setdefault(found[field], found.get(field + 4) or found[0xec])
    for (path, at), stream in banks.items():
        with open(stream[0], 'r+b') as s, open(path, 'r+b') as b:
            b.seek(at)
            rows = bytearray(b.read(ROWS))
            if rows[:2] != b'wp':
                raise ValueError('no keysound bank')
            s.seek(stream[1] + HEADER_VOLUME)
            if stream not in levels:
                was = struct.unpack('<I', s.read(4))[0]
                levels[stream] = earlier(was, struct.unpack_from('<i', rows, 0x14)[0])
                s.seek(stream[1] + HEADER_VOLUME)
                s.write(struct.pack('<I', levels[stream][1]))
            for row in range(0x10, ROWS, 16):
                if rows[row + VOLUME]:
                    rows[row + VOLUME] = levels[stream][0]
            b.seek(at)
            b.write(rows)


def apply(root, progress=print):
    """Level the arcade songs converted before. Returns how many."""
    count = 0
    for path in sorted((Path(root) / 'songs').glob('*/*/song.txt')):
        try:
            text = path.read_text(encoding='utf-8')
            lines = text.splitlines()
            if MARK in lines or not any(l.startswith('arcade ') for l in lines):
                continue
            level(path.parent, lines)
            tmp = path.with_name('song.txt.tmp')
            tmp.write_text(text.rstrip('\n') + '\n' + MARK + '\n', encoding='utf-8')
            os.replace(tmp, path)
        except (OSError, KeyError, ValueError, struct.error) as e:
            progress('%s: volumes left as they are (%s)' % (path.parent.name, e))
            continue
        count += 1
        if count % 200 == 0:
            progress('Song volumes: %d songs' % count)
    if count:
        progress('Song volumes: %d arcade songs levelled, notes with their backing track and all with the disc songs' % count)
    return count
