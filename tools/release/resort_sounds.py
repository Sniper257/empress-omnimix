"""The Resort Anthem arcade's sounds for its PS2 game: EMPRESS's sound files with the arcade's in them, at the arcade's levels.
Lincle's are made by the same (lincle_sounds.py): a Game says which sound goes where.

Its program (bm2dx.dll 2011071200) names every sound of sys_sound.ssp; a slot is 80 * group + variant. How loud each one
plays is a byte of its .sd9 alone: 40 log10((128 - byte) / 127) dB (100a3a55). Song select's music is as loud here as
EMPRESS's, and everything else, the banks and the narrator too, stands to it as in the arcade.

A bank's sound is kept as recorded and its row's volume, a byte, makes the level (over 127 as song_levels.MIXED). It is in
stereo unless its sides are the same, and at 44.1 kHz when short, else 32; the bank stays as big as EMPRESS's, so the
sounds that lose the least treble by it get 24 kHz. The crowds of the results are the arcade's recordings in both games,
10 seconds here and 5 in EMPRESS: they are cut and repeated where EMPRESS's are.
"""
import math
from pathlib import Path
from typing import NamedTuple

import arcade_data
import keysound_bank
import older_sounds
import select_music
import sirius_ending
import spu_adpcm
from sirius_sounds import find  # noqa: F401

SELECT, MODE, TITLE, EXTRA, STORY = 1121, 1120, 1133, 1134, 1151
EXTRA_DECIDE = 1610
OK, BACK = 1920, 2000
BANKS = {0: {1: 2800},                                   # during a song: the shutter of STAGE FAILED
         1: {1: 1200, 2: 1280, 3: 1360, 4: 1440, 5: 1520, 6: 1840,      # file: {EMPRESS's sound: the arcade's slot}; crowds, ticks and steps of the results, GAME OVER
             7: OK, 17: OK, 8: BACK, 15: BACK, 9: 2080, 16: 2080, 18: OK,   # 16 a cursor of the menus that only the PS2 has, 18 a value's change
             10: 1760, 11: 2240, 12: 2320, 13: 2400, 19: 2560,          # the small menu after the results (launcher, RESULT_PICK), difficulty, a window, the option window, a hidden thing
             21: 3040, 22: 3840, 23: 4240, 24: 3120},                   # a folder closes; a page of a story, a song won (offdisc/popup.c), song select's small window.
                                                                        # Not 20: EMPRESS plays it for much more than that (launcher, RESORT_SCREENS)
         2: {1: 1131, 2: 1132, 3: 1600, 4: 1680,                        # the menus' two loops by their place in the list; a pick, START
             5: EXTRA_DECIDE, 6: 2720, 7: EXTRA_DECIDE,                 # the extra stage's; 2720 is silent in this arcade
             9: 2880, 10: 2960,                                          # the play style's panel in and chosen
             11: 6578, 12: 6658, 13: 6738, 14: 0}}                      # CUSTOMIZE's narrators, one of whom is chosen: each says RESORT ANTHEM
DECIDE = 3
CROWDS = 1, 2                                           # of file 1
STREAMS = {44: SELECT, 48: MODE, 'course': SELECT, 'event5': EXTRA,     # file: loop
           **{'party%d' % i: n for i, n in enumerate((STORY, *range(1139, 1144), STORY, *range(1144, 1150)))}}     # the choice, stories' music 1 to 5, the result, music 6 to 11
# the effects that STORY's scripts name, syssd_party_...; what its puzzle has beside the banks' own: a panel opens, all of them are
STORY_EFFECT = 'syssd_party_'
STORY_EFFECTS = {**dict(zip(('booing', 'gaya', 'kansei'), range(4320, 4323))),
                 **dict(zip(('aura', 'baban', 'bat', 'car', 'chuka', 'eyes', 'fanfare', 'hirameki', 'katana_chin', 'katana_kiru', 'katana_saya', 'kick', 'kick_l',
                             'laugh', 'punch', 'pyu', 'run_f', 'run_m', 'sand', 'shock', 'splash1', 'splash2', 'swing', 'tenkan', 'teppan', 'teppan_l', 'gake'),
                            range(4400, 6481, 80)))}
PUZZLE = 4000, 1611
STORY_BANK, TOGETHER, ROW = 'story%d', 255, 4           # a row that nothing else cuts short; one of EMPRESS's that is made like it
PICK_BANK = 3                                           # EMPRESS's bank with the pick of her second music alone, as its first sound
CHOICES = 9                                             # song select's other loops in CUSTOMIZE, after SELECT, each with its pick after 1600
NARRATOR, NARRATOR_STEP, VOICES = 6560, 80, 62          # the default one, MAKINO, MC MASSIVE-G; how many calls each has


class Game(NamedTuple):
    version: int                                        # older_sounds.SELECTS
    banks: dict
    streams: dict
    title: int                                          # played once
    choices: int
    narrator: int
    voices: int
    folder: int = 0                                     # what a folder without a voice opens with, 0 for nothing


RESORT = Game(18, BANKS, STREAMS, TITLE, CHOICES, NARRATOR, VOICES)

BANK_LEVEL, STREAM_LEVEL, CENTRE = 89.3, 125, 80 / 127  # song_levels.py; the game's pan table (0x23f560) for a sound in one channel
SIDES, MIDDLE = (1, 127), (64, 64)                      # a row's pan
WIDTH = .23                                             # sides that differ by less than this of what they share are one
SHORT = 1.0                                             # seconds
FULL = 28000                                            # the highest peak that is stored: room for what resampling and ADPCM add


class Levels:
    """How loud the arcade plays its sounds."""

    def __init__(self, ssp):
        self.ssp, self.unit = ssp, 1.0
        self.unit = select_music.exact_volume(self.pcm(SELECT)[1]) / self.stream(SELECT)

    def data(self, slot):
        return older_sounds.read(older_sounds.sound(self.ssp, slot))

    def pcm(self, slot):
        data = self.data(slot)
        rate, pcm = arcade_data.pcm(data[data.find(b'RIFF'):])
        return rate, pcm[:, :select_music.loop_points(older_sounds.sound(self.ssp, slot))[1]]

    def stream(self, slot):
        """The volume of a stream."""
        return self.unit * ((128 - self.data(slot)[0x12]) / 127) ** 2

    def row(self, slot):
        """The volume of a bank's row for a sound in two channels."""
        return self.stream(slot) * STREAM_LEVEL / BANK_LEVEL


class Sound:
    """One of the arcade's as a bank's sample."""

    def __init__(self, levels, slot, own=None):
        import numpy as np
        self.source, pcm = levels.pcm(slot)
        sd9 = older_sounds.sound(levels.ssp, slot)
        self.first = select_music.loop_points(sd9)[0] if select_music.loop_points(sd9)[1] else None
        self.rate = 44100 if pcm.shape[1] < SHORT * self.source else 32000
        if own:
            self.first, end, self.rate = cut(own, self.source)
            pcm = pcm[:, :end]
        elif self.first is None:
            pcm = pcm[:, :1 + np.nonzero(np.abs(pcm).max(0) > keysound_bank.SILENCE)[0][-1]]
        left, right = pcm[0].astype(np.float64), pcm[-1].astype(np.float64)
        one = np.linalg.norm(left - right) <= WIDTH * np.linalg.norm(left + right)
        pcm = np.array([(left + right) / 2] if one else [left, right])
        self.scale = min(1.0, FULL / np.abs(pcm).max())
        self.pcm = pcm * self.scale
        self.volume = levels.row(slot) / self.scale / (CENTRE if one else 1)
        self.pan = MIDDLE if one else SIDES

    def length(self, rate):
        return round(self.pcm.shape[1] * rate / self.source)

    def size(self):
        return len(self.pcm) * keysound_bank.adpcm_bytes(self.length(self.rate)) // 2

    def lost(self):
        """What the next lower rate costs, for the choice of the sound that gets it."""
        lower = 32000 if self.rate == 44100 else 24000
        return keysound_bank.treble_lost(self.pcm, lower), -self.pcm.shape[1]

    def lowered(self):
        self.rate = 32000 if self.rate == 44100 else 24000

    def shortened(self):
        """One channel for two, and no end that is a hundredth as loud as the rest: whether there was anything to save."""
        import numpy as np
        if self.first is not None or len(self.pcm) == 1:
            return False
        self.pcm, self.volume, self.pan = self.pcm.mean(0, keepdims=True), self.volume / CENTRE, MIDDLE
        loud = np.abs(self.pcm[0])
        self.pcm = self.pcm[:, :1 + np.nonzero(loud > loud.max() / 100)[0][-1]]
        return True

    def sample(self):
        """(the bank's sample, its milliseconds, 0 for one that repeats)."""
        if self.first is None:
            pcm = keysound_bank.resample(self.pcm, self.source, self.rate)
            frames = [keysound_bank.channel_frames(whole(c)) for c in pcm]
        else:
            lead, pcm = looped(self.pcm, self.source, self.rate, self.first)
            frames = [bytes(16) + (spu_adpcm.encode(whole(c[:lead]), 0) if lead else b'') + keysound_bank.looped_frames(whole(c[lead:]))[16:] for c in pcm]
        return ({'bytes': len(frames[0]), 'channels': len(frames), 'rate_code': keysound_bank.RATE_CODES[self.rate], 'frames': frames},
                0 if self.first is not None else math.ceil(pcm.shape[1] * 1000 / self.rate))


def whole(samples):
    import numpy as np
    return samples.round().clip(-32768, 32767).astype(np.int64)


def cut(own, rate):
    """(first, end, rate) of the part of a repeating sample of EMPRESS's that repeats, first and end at another rate."""
    flags = own['frames'][0][1::16]
    first = next(i for i, f in enumerate(flags) if f & spu_adpcm.FLAG_START)
    return *(round((i - 1) * 28 * rate / own['rate']) for i in (first, len(flags))), own['rate']


def looped(pcm, source, rate, first):
    """(samples before the part that repeats from `first`, all of them at another rate), both parts in whole ADPCM frames."""
    import numpy as np
    loop = select_music.around(pcm[:, first:].astype(np.float64), source, rate)
    lead = math.ceil(round(first * rate / source) / 28) * 28
    before = pcm[:, :first + 100]
    if rate < source:
        before = keysound_bank.low_passed(before, source, rate)
    at = first - np.arange(lead, 0, -1) * source / rate
    return lead, np.hstack([[np.interp(at, np.arange(before.shape[1]), c, left=0) for c in before], loop])


def bank(own, slots, levels, crowds=(), filled=True):
    """A bank of EMPRESS's with the arcade's sounds, {its slot: the arcade's}, no bigger than it was; filled: as big."""
    was, table = keysound_bank.read(own), bytearray(own[:keysound_bank.TABLE])
    rows = was['slots']
    heard = {n: slot for n, slot in slots.items() if round(levels.row(slot))}
    sounds = {slot: Sound(levels, slot, was['samples'][rows[n]['sample']] if n in crowds else None) for n, slot in heard.items()}
    room = len(own) - keysound_bank.TABLE - 16 - 16 * len(sounds)
    while sum(s.size() for s in sounds.values()) > room:
        high = [s for s in sounds.values() if s.rate > 24000]
        if high:
            min(high, key=Sound.lost).lowered()
        elif not any(s.shortened() for s in sorted(sounds.values(), key=Sound.size, reverse=True)):
            raise ValueError('no room in the bank')
    made = {slot: s.sample() for slot, s in sounds.items()}
    order = list(made)
    for n in rows:
        row = memoryview(table)[n * 16:n * 16 + 16]
        if n in heard:
            sound, (sample, ms) = sounds[heard[n]], made[heard[n]]
            row[3], row[8], row[9], row[12] = sample['channels'], *sound.pan, min(255, round(sound.volume))
            row[4:8] = ms.to_bytes(4, 'little')
            row[10:12] = order.index(heard[n]).to_bytes(2, 'little')
        else:
            first = made[order[0]][0]
            row[3], row[10:12], row[12] = first['channels'], bytes(2), 0
    return select_music.packed(own, table, [made[slot][0] for slot in order], len(own), filled)


def stream(levels, slot, repeats=True):
    """One that repeats does so without a gap: a stream's end would be filled up to a whole ADPCM frame with silence."""
    rate, pcm = levels.pcm(slot)
    first = None
    if repeats:
        first, pcm = looped(pcm, rate, rate, select_music.loop_points(older_sounds.sound(levels.ssp, slot))[0])
        pcm = whole(pcm)
    return spu_adpcm.stream(pcm, rate, volume=min(127, round(levels.stream(slot))), loop=first)


MENUS = 44, 48                                          # of a Game's streams: what every menu has


def made(ssp, megamix, game=RESORT, home=True):
    """{file, or the name of a list's or story's music: bytes}. home: with what only the PS2 game has: the lists' and events' music, the choices
    of CUSTOMIZE, the ending's."""
    levels = Levels(ssp)
    out = {file: bank(select_music.empress(megamix, file).read_bytes(), slots, levels, CROWDS if file == 1 else ()) for file, slots in game.banks.items()}
    out.update((file, stream(levels, slot)) for file, slot in game.streams.items() if home or file in MENUS)
    out[52] = stream(levels, game.title, repeats=False)
    if not home:
        return out
    if select_music.empress(megamix, PICK_BANK).is_file():
        for n in range(1, game.choices + 1):
            out.update(zip(choice_files(n), choice(levels, megamix, n, game)))
    ending = Path(ssp).with_name('sys_ending.2dx')
    if ending.is_file():
        out['%dps2' % sirius_ending.SOUND] = sirius_ending.music(ending)
    return out


def effects(own, slots, levels):
    """A bank of its own with these of the arcade's sounds, from 1 on, made like EMPRESS's."""
    table = bytearray(own)
    for k in range(1, len(slots) + 1):
        row = bytearray(own[ROW * 16:ROW * 16 + 16])
        row[1] = TOGETHER
        table[k * 16:k * 16 + 16] = row
    return bank(bytes(table), dict(enumerate(slots, 1)), levels, filled=False)


def story(ssp, megamix, named):
    """{file: bank}: STORY's effects, for its puzzle and then for each story, whose names are its sounds from 1 on."""
    levels, own = Levels(ssp), select_music.empress(megamix, 2).read_bytes()
    lists = PUZZLE, *([STORY_EFFECTS[name.removeprefix(STORY_EFFECT)] for name in names] for names in named)
    return {STORY_BANK % n: effects(own, slots, levels) for n, slots in enumerate(lists) if slots}


def choice(levels, megamix, n, game=RESORT):
    """(song select's music, a small bank with the pick that goes with it) of the nth of CHOICES, from 1."""
    return stream(levels, SELECT + n), bank(select_music.empress(megamix, PICK_BANK).read_bytes(), {1: older_sounds.SELECTS[game.version][SELECT + n]}, levels)


def choice_files(n):
    """The game's files for them. Its fifth has no pick: the tenth's stand in for it (launcher/main.c, resort_music)."""
    return (22, 21) if n == 5 else (2 * n + 2, 2 * n + 1)


def narrator(ssp, which=0, game=RESORT):
    """(the sounds of one of the narrators in the program's order, the one of a folder without a voice and how loud it is beside
    them, or None, the volume of a bank's row for them)."""
    levels, first = Levels(ssp), game.narrator + NARRATOR_STEP * which
    volume = levels.row(first)
    return ([levels.data(first + n) for n in range(game.voices)],
            (levels.data(game.folder), levels.row(game.folder) / volume) if game.folder else None, round(volume))
