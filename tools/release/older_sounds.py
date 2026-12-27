#!/usr/bin/env python3
"""The menu music of the SIRIUS, Resort Anthem and Lincle arcades, for select_music.py.

Those games keep all their menu sounds in one sys_sd/sys_sound.ssp: a name, the first sound's place (+0x10), how many
there are (+0x14), then from +0x48 the place of each slot's sound, 0 for an empty slot. A sound is a .sd9 like the
later games' files, so a loop is named as one: sys_sound.ssp/<slot>.sd9, which read() takes out of the file.

The slots have numbers only, and the menus' loops are not told apart from the jingles beside them: loops() takes the
stereo sounds of LONGEST_JINGLE and more that have loop points, or that are as loud at their end as elsewhere (the game
repeats those whole).
"""
import struct
from pathlib import Path

FILE = 'sys_sound.ssp'
SLOTS = 0x48
LONGEST_JINGLE = 5.0      # seconds
TAIL, FADED = 0.2, 0.3   # a sound whose last TAIL seconds are under FADED of its loudness dies away: a jingle
# where each game keeps the file, and its slots' first place: SIRIUS's list is short, the later two's 20000 long
PLACES = ('data/sd_data/sys_sd', 'data/sound/sys_sd')


def find(folder):
    """(style folder, style name, sys_sound.ssp) of the older arcade in or just below the folder given, or None."""
    import arcade_batch as B
    folder = Path(folder)
    if any(p.upper().startswith('LDJ') for p in folder.parts):      # tricoro and later: another game's layout
        return None
    for above in ('', '*/', '*/*/'):
        for place in PLACES:
            for ssp in sorted(folder.glob(above + place + '/' + FILE)):
                slots = table(ssp)
                if slots:
                    version = 19 if place == PLACES[1] else 18 if len(slots) > 5000 else 17
                    return (*B.BUILT_IN_STYLES[version][:2], ssp)
    return None


def table(ssp):
    """Where each slot's sound starts, 0 for none ([] if it is no such file)."""
    with open(ssp, 'rb') as f:
        head = f.read(SLOTS)
        first = struct.unpack_from('<I', head, 0x10)[0] if len(head) == SLOTS else 0
        if not head.startswith(FILE.encode()) or not SLOTS < first < 1 << 20:
            return []
        places = f.read(first - SLOTS)
    return struct.unpack('<%dI' % (len(places) // 4), places[:len(places) & ~3])


def file_of(sd9):
    """The file on disk that holds the sound."""
    sd9 = Path(sd9)
    return sd9.parent if sd9.parent.name == FILE else sd9


def read(sd9):
    """A .sd9's bytes, taken out of its sys_sound.ssp when it is in one."""
    ssp = file_of(sd9)
    if ssp == Path(sd9):
        return ssp.read_bytes()
    at = table(ssp)[int(Path(sd9).stem)]
    with open(ssp, 'rb') as f:
        f.seek(at)
        head = f.read(12)
        magic, header, size = struct.unpack('<4s2I', head)
        if not at or magic != b'SD9\0':
            raise ValueError('%s holds no sound' % sd9)
        return head + f.read(header + size - len(head))


def loops(ssp):
    """[(track, its .sd9)] of the menu loops, numbered in the game's order."""
    found = [Path(ssp, '%04d.sd9' % slot) for slot, at in enumerate(table(ssp)) if at]
    return [('syssd_bgm_menu_%02d' % n, sd9) for n, sd9 in enumerate((s for s in found if is_loop(read(s))), 1)]


def is_loop(data):
    at = data.find(b'WAVEfmt ')
    body = data.find(b'data', at)
    if at < 0 or body < 0:
        return False
    kind, channels, rate, _, block = struct.unpack_from('<HHIIH', data, at + 12)
    if kind != 2 or channels != 2 or not block:
        return False
    # the step an MS ADPCM block starts with follows how loud it is: no need to decode the sound here
    steps = [max(struct.unpack_from('<2h', data, o + 2)) for o in range(body + 8, len(data) - block + 1, block)]
    second = rate / (block - 12)                       # blocks: two samples in the header, one per nibble pair after it
    if len(steps) < LONGEST_JINGLE * second:
        return False
    tail = steps[-max(1, round(TAIL * second)):]
    return bool(struct.unpack_from('<H', data, 0x1c)[0]) or sum(tail) / len(tail) > FADED * sum(steps) / len(steps)
