#!/usr/bin/env python3
"""Arcade folder voices ("SIRIUS!", "SPADA!") for the music-select style folders.

  py arcade_voices.py CONTENTS MEGAMIX

EMPRESS says a style's name when its folder opens: folder voice n plays sound n of the music-select bank, which the
game builds from three files at boot (SLPM_552.21 file table 0x23c2f0: files 1 and 3, then the voice bank, file 39,
or 40..42 with another navigator). The voice bank's slot k is sound 15 + k. The whole bank must end below the
preview stream the select screen loads at +0x4a9000 of the sound work area (0x13a630; the game stops otherwise).

This writes MEGAMIX/voices/: each voice bank with the arcade's voices (CONTENTS/data/sound/system/0/
syssd_category_voice_<style>.sd9) added after its own sounds: mono, at its own voices' loudness, at 32 kHz
(24 kHz, the bank's own rate, for the last ones when room runs short), every ADPCM shift tried. And voices.txt, which
the launcher reads:
  bank <file id> voices/<file>         the launcher puts the file at fresh sectors and points the file table at it
  style <style folder> <folder voice>  the arcade voice of that style
Styles newer than EMPRESS always get theirs; the launcher's "Folder voices: Arcade" setting uses the arcade's for
the older ones and EMPRESS too.
"""
import argparse
import hashlib
import math
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import arcade_data as A  # noqa: E402
import keysound_bank as K  # noqa: E402
import spu_adpcm as S  # noqa: E402

TABLE_VA, LBA_BASE = 0x23c2f0, 0x1c7b1        # file table, and the sector its first 0x38 files count from
BANK_IDS = (39, 40, 41, 42)
FIRST_SOUND = 15                               # sounds 1..15 come from files 1 and 3
SELECT_ROOM = 0x4a9000 - 0x21b0e0 - 0x10000    # the voice bank's share of the work area, less a 64 KB margin
RATES = (32000, 24000)                         # the first that fits; the bank's own voices are 24 kHz
TARGET_DB = 75.2                               # RMS (dB re 1) of EMPRESS's own style voices
QUIET = 64
OLD = {'2dx1': '1st_style', '2dxss': 'substream', '2dx2': '2nd_style', '2dx3': '3rd_style', '2dx4': '4th_style',
       '2dx5': '5th_style', '2dx6': '6th_style', '2dx7': '7th_style', '2dx8': '8th_style', '2dx9': '9th_style',
       '2dx10': '10th_style', '2dxred': 'red', 'happy': 'happy_sky', 'dist': 'distorted', 'gold': 'gold',
       'troopers': 'dj_troopers', 'empress': 'empress'}
RENAMED = {'resort': 'resort_anthem'}


def style_of(name):
    return OLD.get(name) or RENAMED.get(name) or name


def find_voices(contents, styles):
    """{style folder: .sd9 path} for the given styles, newest-first order kept; EMPRESS-era styles last."""
    found = {}
    for sub in ('0', '1'):
        for f in sorted((Path(contents) / 'data' / 'sound' / 'system' / sub).glob('syssd_category_voice_*.sd9')):
            style = style_of(f.stem[len('syssd_category_voice_'):])
            if style in styles:
                found.setdefault(style, f)
    return {s: found[s] for s in sorted(found, key=lambda s: (s in OLD.values(), styles.index(s)))}


def voice_pcm(sd9):
    """(rate, mono float samples): silence trimmed, at EMPRESS's loudness."""
    import numpy as np
    data = Path(sd9).read_bytes()
    at = data.find(b'RIFF')
    if at < 0:
        raise ValueError('%s holds no WAV' % sd9)
    rate, a = A.pcm(data[at:])
    mono = a.astype(np.float64).mean(0)
    loud = np.nonzero(np.abs(mono) > QUIET)[0]
    if not len(loud):
        raise ValueError('%s is silent' % sd9)
    mono = mono[loud[0]:loud[-1] + 1]
    return rate, mono * (10 ** (TARGET_DB / 20) / math.sqrt(float((mono ** 2).mean())))


def at_rate(voice, rate):
    import numpy as np
    src, mono = voice
    return np.clip(np.round(K.resample(mono[None], src, rate)[0]), -32768, 32767).astype(np.int16)


def stored(voice, rate):
    """Bytes one voice takes in the bank at rate."""
    return K.adpcm_bytes(round(len(voice[1]) * rate / voice[0])) // 2 + 16


def fit(voices, room):
    """(styles kept, {style: rate}, bytes): as many voices as fit, the newest at the higher rate."""
    order = list(voices)
    for n in range(len(order), 0, -1):
        for high in range(n, -1, -1):
            rates = {s: RATES[0] if k < high else RATES[-1] for k, s in enumerate(order[:n])}
            used = sum(stored(voices[s], r) for s, r in rates.items())
            if used <= room:
                return order[:n], rates, used
    return [], {}, 0


def native_banks(megamix):
    """{file id: (container path, bytes)} of the game's voice banks, found through its file table and base.txt."""
    megamix = Path(megamix)
    exe = (megamix / 'EMPRESS' / 'SLPM_552.21').read_bytes()
    extents = {}
    for line in (megamix / 'EMPRESS' / 'base.txt').read_text().splitlines():
        p = line.split(None, 4)
        if len(p) == 5 and p[0] == 'E':
            extents[int(p[1])] = (int(p[3]), p[4])
    out = {}
    for i in BANK_IDS:
        off, sectors, size = struct.unpack_from('<3I', exe, TABLE_VA - 0x100000 + 0x80 + i * 12)
        bytes_, rel = extents.get(LBA_BASE + off, (None, None))
        if bytes_ != size:
            raise ValueError('voice bank %d not found in EMPRESS/base.txt' % i)
        data = (megamix / rel).read_bytes()
        K.read(data)
        out[i] = (rel, data)
    return out


def last_slot(bank):
    return max(n for n in range(1, K.MAX_SLOT + 1) if bank[n * 16 + 3])


def extend(bank, voices, first):
    """bank with each voice ((rate, int16 mono)) as a new sound in slots first, first + 1, ...: (bytes, [slots])."""
    count, size, one, zero = struct.unpack_from('<4I', bank, K.TABLE)
    if first <= last_slot(bank) or first + len(voices) - 1 > K.MAX_SLOT:
        raise ValueError('no room in the voice bank')
    table = bytearray(bank[:K.TABLE])
    entries = bytearray(bank[K.TABLE + 16:K.TABLE + 16 + 16 * count])
    data, slots = bytearray(), []
    for k, (rate, pcm) in enumerate(voices):
        frames = K.channel_frames(pcm, thorough=True)
        entries += struct.pack('<IIBBHI', size + len(data), len(frames), 1, 0, K.RATE_CODES[rate], 0)
        data += frames
        slot = first + k
        ms = math.ceil(len(pcm) * 1000 / rate)
        table[slot * 16:slot * 16 + 16] = struct.pack('<BBBBiBBHB3x', 0x50, 5, 0x81, 2, ms, 1, 0x7f, count + k, 0x55)
        slots.append(slot)
    added = S.disguise(bytes(data), S.BANK_DELTA)
    head = struct.pack('<4I', count + len(voices), size + len(data), one, zero)
    return bytes(table) + head + bytes(entries) + bank[K.TABLE + 16 + 16 * count:] + added, slots


def installed_styles(megamix):
    path = Path(megamix) / 'songs' / 'styles.txt'
    return [l.strip() for l in path.read_text(encoding='utf-8').splitlines() if l.strip() and not l.startswith('#')]


def build(contents, megamix, progress=print):
    megamix = Path(megamix)
    styles = installed_styles(megamix)
    found = find_voices(contents, styles)
    out = megamix / 'voices'
    if not found:
        progress('no folder voices under %s/data/sound/system' % contents)
        return {}
    banks = native_banks(megamix)
    voices = {s: voice_pcm(f) for s, f in found.items()}
    room = min(SELECT_ROOM - len(b) for _, b in banks.values())
    kept, rates, used = fit(voices, room)
    for s in list(voices)[len(kept):]:
        progress('folder voices: no room left for %s' % s)
    pcms = {s: at_rate(voices[s], rates[s]) for s in kept}
    out.mkdir(exist_ok=True)
    lines, written = [], set()
    first = 1 + max(last_slot(b) for _, b in banks.values())     # the same sound in every navigator's bank
    for i, (rel, native) in banks.items():
        data, slots = extend(native, [(rates[s], pcms[s]) for s in kept], first)
        name = '%d-%s.bin' % (i, hashlib.sha256(data).hexdigest()[:12])
        if not (out / name).is_file() or (out / name).read_bytes() != data:
            tmp = out / (name + '.tmp')
            tmp.write_bytes(data)
            tmp.replace(out / name)
        written.add(name)
        lines.append('bank %d voices/%s' % (i, name))
    lines += ['style %s %d' % (s, FIRST_SOUND + slot) for s, slot in zip(kept, slots)]
    tmp = out / 'voices.txt.tmp'
    tmp.write_text('\n'.join(lines) + '\n', encoding='utf-8', newline='\n')
    tmp.replace(out / 'voices.txt')
    for old in out.glob('*.bin'):
        if old.name not in written:
            old.unlink()
    low = sum(rates[s] != RATES[0] for s in kept)
    progress('folder voices: %d styles%s (%d KB per bank)' % (len(kept), ', %d at 24 kHz' % low if low else '', used >> 10))
    return dict(zip(kept, (FIRST_SOUND + s for s in slots)))


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('contents', type=Path, help="the arcade's contents folder")
    p.add_argument('megamix', type=Path, help='your MEGAMIX folder')
    a = p.parse_args(argv)
    build(a.contents, a.megamix)


if __name__ == '__main__':
    main()
