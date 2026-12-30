"""Keysounds -> EMPRESS keysound bank ("wp\\x03\\x00"), one bank per play side (SP, DP).

Layout, as EMPRESS's own banks and its play function 0x140260 in SLPM_552.21 use it:

  0x0000  header (where slot 0 would be): "wp\\x03\\x00", u32 0x10, name (8 bytes, "SP" / "DP")
  EMPRESS's own songs keysound the BGM from the bank too (events (tick, 0x87, 0, slot)). Banks above ~7 MB need
  the launcher's large-bank workspace (record byte 0xbd, launcher/main.c add_song).
  0x0010  slot entries 1..2047, 16 bytes each (play(slot | bank << 16) reads bank + slot * 16)
            +0 u8 priority (0)        +1 u8 exclusive group (0xff = none)   +2 u8 0
            +3 u8 2 (0 = empty slot)  +4 s32 length in ms                    +8 u8 1
            +9 u8 0x7f                +0xa u16 sample index                +0xc u8 volume (the discs set it by song or
            sound, 52 to 125; All My Turn 76, slot 1 has 0; song_levels.py)   +0xd..0xf 0
  0x8000  u32 sample count, u32 data bytes, u32 1, u32 0
  0x8010  sample entries, 16 bytes: u32 offset (from the data start), u32 bytes per channel,
            u8 channels (2), u8 0, u16 rate code, u32 0
  data    0x8010 + 16 * count. Per sample, channel 0 then channel 1. Each channel: a zero frame,
          the SPU ADPCM frames (the last one has flag 1), then 00 07 77 x14. Every frame is stored
          disguised: byte0 XOR 0xff, byte2 - 36 (spu_adpcm.BANK_DELTA).

Rate codes: 0x3e44 = 44100, 0x447d = 32000,
0x4800 = 24000. Other rates are resampled to 44100.
"""
import functools
import hashlib
import math
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import arcade_data as A  # noqa: E402
import spu_adpcm as S  # noqa: E402

MAGIC = b'wp\x03\x00'
TABLE = 0x8000
MAX_SLOT = TABLE // 16 - 1
RATE_CODES = {44100: 0x3e44, 32000: 0x447d, 24000: 0x4800}
RATES = tuple(RATE_CODES)
RATES_REVISION = 2      # 2: the sounds that lose the least treble are lowered first (before: the longest)
END_FRAME = bytes([0, 7]) + b'\x77' * 14
SILENCE = 64            # |sample| at or below this after the last loud sample is trimmed
LONG_SAMPLES = 6 * 44100   # sounds longer than this stay at 44.1 kHz: EMPRESS's own lower-rate samples are all
                           # short, and a long sound at a lower rate crashes the game's sound code (__divdi3 by 0)


class FormatError(ValueError):
    pass


def player_sounds(*event_lists):
    """Arcade keysound numbers that a note can play (type 2/3 sample changes), first use first."""
    seen = {}
    for events in event_lists:
        for t, kind, param, value in sorted(events):
            if kind in (2, 3) and value and value not in seen:
                seen[value] = len(seen)
    return sorted(seen, key=seen.get)


def identical(sounds, keys):
    """{sound: the first of sounds with byte-identical audio}: a song can repeat audio under other numbers
    (Lisa-RICCIA: 2,627 sounds in one difficulty group, over a bank's slots), and charts of one group whose
    premixed BGM is alike over a piece get identical pieces."""
    first, out = {}, {}
    for v in sounds:
        k = keys[v - 1] if 0 < v <= len(keys) else {}
        if k.get('wav'):
            h = hashlib.sha256(k['wav']).digest()
        elif hasattr(k.get('pcm', (0, None))[1], 'tobytes'):
            rate, pcm = k['pcm']
            h = hashlib.sha256(b'%d:%r:' % (rate, pcm.shape) + pcm.tobytes()).digest()
        else:
            out[v] = v
            continue
        out[v] = first.setdefault(h, v)
    return out


def bgm_sounds(*event_lists):
    """Arcade keysound numbers the BGM (type 7) plays, first use first."""
    seen = {}
    for events in event_lists:
        for t, kind, param, value in sorted(events):
            if kind == 7 and value and value not in seen:
                seen[value] = len(seen)
    return sorted(seen, key=seen.get)


def slot_map(sounds):
    if len(sounds) > MAX_SLOT:
        raise ValueError('%d player keysounds; an EMPRESS bank has %d slots' % (len(sounds), MAX_SLOT))
    return {s: i + 1 for i, s in enumerate(sounds)}


def remap(events, slots, bgm=False):
    """Events with type 2/3 (and with bgm=True type 7) values changed from arcade keysound numbers to slots."""
    kinds = (2, 3, 7) if bgm else (2, 3)
    return [(t, k, p, slots.get(v, 0) if k in kinds else v) for t, k, p, v in events]


def stereo(wav):
    """(rate, int16 array [2, n]) with trailing silence removed; mono is duplicated."""
    import numpy as np
    rate, a = A.pcm(wav)
    if a.shape[0] == 1:
        a = np.vstack([a, a])
    loud = np.nonzero(np.abs(a).max(0) > SILENCE)[0]
    a = a[:, :loud[-1] + 1] if len(loud) else a[:, :0]
    return rate, a


def low_passed(samples, src, dst):
    """Without what a lower rate cannot hold (windowed sinc)."""
    import numpy as np
    taps = 63
    k = np.arange(taps) - (taps - 1) / 2
    h = np.sinc(k * 0.9 * dst / src) * np.hamming(taps)
    h /= h.sum()
    return np.vstack([np.convolve(c.astype(np.float64), h, mode='same') for c in samples])


def resample(samples, src, dst):
    import numpy as np
    if src == dst or samples.shape[-1] == 0:
        return samples
    if dst < src:
        samples = low_passed(samples, src, dst)
    n = max(1, int(round(samples.shape[-1] * dst / src)))
    x = np.arange(n) * (src / dst)
    idx = np.arange(samples.shape[-1])
    return np.vstack([np.interp(x, idx, c.astype(np.float64)) for c in samples])


def channel_frames(samples, thorough=False):
    """Zero frame + ADPCM (flag 1 on the last frame) + end frame; plain, not disguised."""
    if S._njit is not None:                         # compiled encoder: the array as is (int() truncation)
        import numpy as np
        return bytes(16) + S.encode(np.asarray(samples).astype(np.int64), S.FLAG_END, thorough=thorough) + END_FRAME
    return bytes(16) + bytes(S.encode([int(v) for v in samples], S.FLAG_END, thorough=thorough)) + END_FRAME


def looped_frames(samples):
    """Zero frame + ADPCM that repeats for ever (whole frames of samples). Its first frame needs nothing of what came
    before, so the join is as clean as the sound itself."""
    import numpy as np
    samples = [int(v) for v in samples]
    peak = max(map(abs, samples[:28]))
    shift = max(0, 12 - next(k for k in range(13) if k == 12 or peak <= 7 << k))
    _, nibbles, *state = S._try(samples[:28], 0, shift, 0, 0)
    out = bytearray(16) + bytes([shift, 0]) + bytes(nibbles[i] | nibbles[i + 1] << 4 for i in range(0, 28, 2))
    out += S.encode(np.asarray(samples[28:], np.int64), 0, tuple(state))
    out[17::16] = bytes([S.FLAG_REPEAT]) * (len(out) // 16 - 1)
    out[17], out[-15] = S.FLAG_REPEAT | S.FLAG_START, S.FLAG_REPEAT | S.FLAG_END
    return bytes(out)


def adpcm_bytes(n):
    """Stored size of one stereo sound of n samples per channel."""
    return 2 * (16 + -(-max(n, 1) // 28) * 16 + 16)


def full_bytes(sounds, keys):
    """The size of a bank of these sounds, none at a lower rate."""
    same = identical(sounds, keys)
    lengths = []
    for s in sounds:
        if same[s] == s:
            rate, pcm = keys[s - 1]['pcm'] if 'pcm' in keys[s - 1] else stereo(keys[s - 1]['wav'])
            lengths.append(pcm.shape[1] if rate in RATE_CODES else round(pcm.shape[1] * 44100 / rate))
    return TABLE + 16 + sum(16 + adpcm_bytes(n) for n in lengths)


def treble_lost(pcm, rate):
    """How much of a 44.1 kHz sound a lower rate cannot hold: 0 for none, then a step per 3 dB of its energy
    above half the rate."""
    import numpy as np
    power = (np.abs(np.fft.rfft(pcm.astype(np.float64), axis=1)) ** 2).sum(axis=0)
    share = power[int(len(power) * rate / 44100):].sum() / (power.sum() or 1)
    return 0 if share < 1e-5 else 17 + math.ceil(10 * math.log10(share) / 3)


def fit_rates(lengths, budget, fixed=0, lost=lambda index, rate: 1):
    """{index: rate} for sounds of the given lengths at 44.1 kHz so the total stays within budget. Real EMPRESS
    banks mix 44.1, 32 and 24 kHz; a sound goes down a step at a time, the ones that lose the least of their
    treble by it first (lost(index, rate): treble_lost), 32 kHz before 24, the longest before the shorter.
    Indices left out stay at 44.1 kHz."""
    import heapq
    out = {}
    size = lambda i, rate: adpcm_bytes(round(lengths[i] * rate / 44100))
    total = fixed + sum(size(i, 44100) for i in range(len(lengths)))
    if total <= budget:
        return out
    step = lambda i, n: (lost(i, RATES[n]), n, -lengths[i], i)
    steps = [step(i, 1) for i in range(len(lengths))]
    heapq.heapify(steps)
    while steps and total > budget:
        _, n, _, i = heapq.heappop(steps)
        out[i] = RATES[n]
        total += size(i, RATES[n]) - size(i, RATES[n - 1])
        if n + 1 < len(RATES):
            heapq.heappush(steps, step(i, n + 1))
    return out


def soft_limit(pcm, knee=0.8, full=32767.0):
    """Premixed BGM over full scale, bent smoothly instead of clipped: unchanged up to knee x full scale,
    then a tanh curve that reaches full scale only at infinity. Memoryless, so the 0.5 s pieces of one
    mix still join without a seam."""
    import numpy as np
    x = np.asarray(pcm, dtype=np.float64)
    t = knee * full
    over = np.abs(x) > t
    if not over.any():
        return x
    y = x.copy()
    room = full - t
    y[over] = np.sign(x[over]) * (t + room * np.tanh((np.abs(x[over]) - t) / room))
    return y


def build(name, sounds, keys, volume, gain=1.0, budget=None, aliases=None):
    """(bank bytes, {arcade keysound: slot}, info) for the given arcade keysound numbers.
    volume: of every sound (song_levels.py).
    budget: largest bank size in bytes; sounds up to LONG_SAMPLES are stored at 32 or 24 kHz to fit (fit_rates;
    longer ones always stay at 44.1 kHz).
    aliases: {sound: other sound}: the sound keeps its slot but stores no sample of its own; its row points
    at the other's sample with volume 0, as the CS disc's banks do for sound 1, the backing track the
    stream plays (its chart events stay, and land on that row)."""
    import numpy as np
    sounds = [s for s in sounds if 0 < s <= len(keys)]
    slots = slot_map(sounds)
    aliases = {a: b for a, b in (aliases or {}).items() if a in slots and b in slots and b not in (aliases or {})}
    own_sounds = sounds
    sounds = [s for s in sounds if s not in aliases]
    entries, data, table = [], bytearray(), bytearray(TABLE)
    table[:16] = MAGIC + struct.pack('<I', 0x10) + name.encode('ascii')[:8].ljust(8, b'\0')
    rates = {}
    pcms = []
    for s in sounds:
        rate, pcm = keys[s - 1]['pcm'] if 'pcm' in keys[s - 1] else stereo(keys[s - 1]['wav'])
        if rate not in RATE_CODES:
            pcm, rate = resample(pcm, rate, 44100), 44100
        pcms.append((rate, pcm))
    lower = {}
    if budget:                                     # only 44.1 kHz sounds are lowered; others are fixed cost
        full = [n for n, (r, p) in enumerate(pcms) if r == 44100 and p.shape[1] <= LONG_SAMPLES]
        fixed = TABLE + 16 + 16 * len(sounds) + sum(adpcm_bytes(pcms[n][1].shape[1]) for n in range(len(pcms)) if n not in set(full))
        lost = functools.lru_cache(None)(lambda k, rate: treble_lost(pcms[full[k]][1], rate))
        lower = {full[k]: r for k, r in fit_rates([pcms[n][1].shape[1] for n in full], budget, fixed, lost).items()}
    for n, s in enumerate(sounds):
        rate, pcm = pcms[n]
        if n in lower:
            pcm, rate = resample(pcm, 44100, lower[n]), lower[n]
        if gain != 1.0:
            pcm = pcm * gain
        if 'pcm' in keys[s - 1]:                   # premixed BGM: what is over full scale, bent, not clipped
            pcm = soft_limit(pcm)
        pcm = np.clip(np.round(pcm), -32768, 32767).astype(np.int16)
        left, right = channel_frames(pcm[0]), channel_frames(pcm[1])
        index = len(entries)
        entries.append(struct.pack('<IIBBHI', len(data), len(left), 2, 0, RATE_CODES[rate], 0))
        data += left + right
        ms = math.ceil(pcm.shape[1] * 1000 / rate)
        struct.pack_into('<BBBBiBBHB3x', table, slots[s] * 16, 0, 0xff, 0, 2, ms, 1, 0x7f, index, volume)
        rates[rate] = rates.get(rate, 0) + 1
    for a, b in aliases.items():
        row = bytearray(table[slots[b] * 16:slots[b] * 16 + 16])
        row[12] = 0
        table[slots[a] * 16:slots[a] * 16 + 16] = row
    sounds = own_sounds
    head = struct.pack('<4I', len(entries), len(data), 1, 0) + b''.join(entries)
    bank = bytes(table) + head + bytes(S.disguise(bytes(data), S.BANK_DELTA))
    info = {'name': name, 'sounds': len(sounds), 'bytes': len(bank), 'rates': rates, 'lowered': len(lower), 'gain': gain}
    if budget and len(bank) > budget:
        info['warning'] = 'over the %d-byte budget even with every sound at 24 kHz' % budget
    return bank, slots, info


def read(bank):
    """Parse a bank: {'name', 'slots': {slot: dict}, 'samples': [dict with plain 'frames']}."""
    if len(bank) < TABLE + 16 or bank[:4] != MAGIC:
        raise FormatError('Not an EMPRESS keysound bank')
    count, size, one, _ = struct.unpack_from('<4I', bank, TABLE)
    base = TABLE + 16 + 16 * count
    if count > MAX_SLOT * 2 or base + size != len(bank):
        raise FormatError('Bank sizes do not add up')
    codes = {v: k for k, v in RATE_CODES.items()}
    samples = []
    plain = bytes(S.disguise(bank[base:], S.BANK_DELTA, reverse=True))
    for i in range(count):
        off, per, ch, _, code, _ = struct.unpack_from('<IIBBHI', bank, TABLE + 16 + 16 * i)
        if off + per * ch > size:
            raise FormatError('Sample %d runs past the data' % i)
        samples.append({'offset': off, 'bytes': per, 'channels': ch, 'rate_code': code, 'rate': codes.get(code),
                        'frames': [plain[off + c * per:off + (c + 1) * per] for c in range(ch)]})
    slots = {}
    for n in range(1, MAX_SLOT + 1):
        row = struct.unpack_from('<BBBBiBBHB', bank, n * 16)
        if row[3]:
            slots[n] = dict(zip(('priority', 'group', 'b2', 'used', 'ms', 'b8', 'b9', 'sample', 'volume'), row))
    return {'name': bank[8:16].rstrip(b'\0').decode('latin-1'), 'slots': slots, 'samples': samples}
