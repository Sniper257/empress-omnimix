import struct
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import arcade_voices as V  # noqa: E402
import keysound_bank as K  # noqa: E402
import older_sounds as O  # noqa: E402
import resort_sounds as R  # noqa: E402
import select_music as M  # noqa: E402
import spu_adpcm as S  # noqa: E402
from test_select_music import older_arcade, sd9  # noqa: E402

LOUD = 0x24
FIRST, LENGTH = 100, 240                                # frames of EMPRESS's crowds, with the silent one


def sound(seconds, volume=0x30, loop=None, freq=400, wide=False):
    t = np.arange(round(44100 * seconds)) / 44100
    left = 9000 * np.sin(2 * np.pi * freq * t)
    data = bytearray(sd9([0]))[:32]
    pcm = np.stack([left, 9000 * np.sin(2 * np.pi * freq * 1.5 * t) if wide else left], 1).round().astype('<i2').tobytes()
    wav = b'WAVEfmt ' + struct.pack('<IHHIIHH', 16, 1, 2, 44100, 44100 * 4, 4, 16) + b'data' + struct.pack('<I', len(pcm)) + pcm
    wav = b'RIFF' + struct.pack('<I', len(wav)) + wav
    struct.pack_into('<2I', data, 4, 32, len(wav))
    data[0x12] = volume
    if loop:
        struct.pack_into('<IIH', data, 0x14, loop[0] * 4, loop[1] * 4, 1)
    return bytes(data) + wav


def empress_bank(slots, frames):
    """A bank of so many sounds of its own, the first two repeating as the crowds do."""
    rng = np.random.default_rng(1)
    bank, _, _ = K.build('', list(range(1, slots + 1)), [{'pcm': (24000, rng.integers(-3000, 3000, (2, 28 * frames)))}] * slots, 76)
    parsed, table = K.read(bank), bytearray(bank[:K.TABLE])
    for s in parsed['samples'][:2]:
        loop = bytearray(s['frames'][0][:16 * LENGTH])
        loop[1::16] = bytes(FIRST) + b'\6' + bytes([2]) * (LENGTH - FIRST - 2) + b'\3'
        s.update(bytes=len(loop), frames=[bytes(loop)] * 2)
    return M.packed(bank, table, parsed['samples'], len(bank))


def played(bank, slot):
    """(row, sample, its channels as heard: at the row's volume and pan)."""
    row = bank['slots'][slot]
    sample = bank['samples'][row['sample']]
    pan = 1 if sample['channels'] == 2 else 80 / 127
    return row, sample, np.array([S.decode(f) for f in sample['frames']], float) * row['volume'] * pan * R.BANK_LEVEL / 16383


def rms(x):
    return float(np.sqrt((np.asarray(x, float) ** 2).mean()))


def empress_folder(folder):
    """A MEGAMIX folder with those of EMPRESS's banks that the sounds go into."""
    (folder / 'EMPRESS').mkdir(parents=True)
    exe, base = bytearray(M.FILE_TABLE - 0x100000 + 0x80 + 12 * 60), []
    for file, bank in {0: empress_bank(1, 1300), 1: empress_bank(24, 400), 2: empress_bank(14, 700), R.PICK_BANK: empress_bank(2, 1200)}.items():
        struct.pack_into('<3I', exe, M.FILE_TABLE - 0x100000 + 0x80 + 12 * file, 0x1000 * file, -(-len(bank) // 2048), len(bank))
        (folder / str(file)).write_bytes(bank)
        base.append('E %d 0 %d %d\n' % (M.FILE_LBA0 + 0x1000 * file, len(bank), file))
    (folder / 'EMPRESS' / 'SLPM_552.21').write_bytes(bytes(exe))
    (folder / 'EMPRESS' / 'base.txt').write_text(''.join(base), encoding='utf-8')
    return folder


class Resort(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        d = tempfile.TemporaryDirectory()
        cls.addClassCleanup(d.cleanup)
        root = Path(d.name)
        slots = {n: sound(.3, 0x40) for bank in R.BANKS.values() for n in bank.values()}
        slots.update({n: sound(.5, 0x24, (4410, 18003)) for n in R.STREAMS.values()})
        slots.update({R.SELECT + n: sound(.4 + n / 100, 0x20, (0, 15000)) for n in range(1, 11)})
        slots.update({1600 + n: sound(.3 + n / 50, LOUD) for n in range(10)})
        slots.update({1200: sound(1.2, 0x38, (20000, 50000)), 1280: sound(1.2, 0x3c, (20000, 50000), wide=True), 2720: sound(.3, 0x7f), R.TITLE: sound(.6, 0x22)})
        slots.update({R.NARRATOR + R.NARRATOR_STEP * k + n: sound(.2, 0x30, freq=300 + 10 * n + k) for k in range(3) for n in range(R.VOICES)})
        cls.ssp = older_arcade(root / 'JDZ', slots, slots=20000) / 'data/sd_data/sys_sd' / O.FILE
        cls.megamix = root / 'm'
        empress_folder(cls.megamix)
        cls.own = {file: M.empress(cls.megamix, file).read_bytes() for file in (0, 1, 2, R.PICK_BANK)}
        cls.made = R.made(cls.ssp, cls.megamix)
        cls.banks = {file: K.read(cls.made[file]) for file in R.BANKS}

    def test_the_banks_are_as_big_and_have_the_same_slots(self):
        for file, bank in self.banks.items():
            self.assertEqual(len(self.made[file]), len(self.own[file]))
            self.assertEqual(set(bank['slots']), set(K.read(self.own[file])['slots']))
            self.assertEqual(len(bank['samples']), len({bank['slots'][n]['sample'] for n in bank['slots']}))

    def test_every_sound_stands_to_the_select_music_as_in_the_arcade(self):
        head = struct.unpack_from('<I', self.made[44], 0x28)[0]
        select = head * R.STREAM_LEVEL / 16383
        for slot, volume in (7, 0x40), (9, 0x40), (1, 0x38), (2, 0x3c):
            row, sample, heard = played(self.banks[1], slot)
            decibels = 20 * np.log10(rms(heard[:, 28:-28]) / (9000 / 2 ** .5 * select))
            self.assertAlmostEqual(decibels, 40 * np.log10((128 - volume) / (128 - LOUD)), delta=.4)

    def test_what_the_arcade_plays_silently_is_silent(self):
        self.assertEqual([n for n, r in self.banks[2]['slots'].items() if not r['volume']], [6, 8])
        self.assertEqual([n for n, r in self.banks[1]['slots'].items() if not r['volume']], [14, 20])

    def test_equal_sides_are_one_channel_in_the_middle(self):
        for slot, channels, pan in (1, 1, (64, 64)), (2, 2, (1, 127)):
            row = self.banks[1]['slots'][slot]
            self.assertEqual((row['used'], (row['b8'], row['b9']), self.banks[1]['samples'][row['sample']]['channels']), (channels, pan, channels))

    def test_the_crowds_repeat_where_empress_does(self):
        for slot in R.CROWDS:
            row, sample, _ = played(self.banks[1], slot)
            flags = list(sample['frames'][0][1::16])
            self.assertEqual((row['ms'], sample['rate'], len(flags), flags.index(6), flags[-1]), (0, 24000, LENGTH, FIRST, 3))

    def test_a_stream_has_its_intro_and_repeats_without_a_gap(self):
        data = self.made['event5']
        size, first, length, rate = struct.unpack_from('<4I', data, 12)
        body = S.disguise(data[0x800:0x800 + size], S.STREAM_DELTA, reverse=True)
        left = np.array(S.decode(b''.join(body[i:i + 16] for i in range(0, size, 32))), float)
        start = first // 32 * 28
        self.assertEqual((first + length, rate), (size, 44100))
        self.assertAlmostEqual((len(left) - start) / (18003 - 4410), 1, delta=.0011)
        self.assertGreater(rms(left[-28:]), 3000)
        self.assertLess(rms(left[:start - 4410 - 1]), 50)
        self.assertGreater(rms(left[start - 4300:start]), 5500)

    def test_the_title_plays_once_and_the_story_has_all_its_music(self):
        self.assertEqual(struct.unpack_from('<2I', self.made[52], 16), (0, 0))
        self.assertEqual({k for k in self.made if str(k).startswith('party')}, {'party%d' % n for n in range(13)})
        self.assertEqual(self.made['party0'], self.made['party6'])

    def test_too_little_room_lowers_the_rates_and_then_fails(self):
        levels, slots = R.Levels(self.ssp), {n: 1600 + n for n in range(1, 5)}
        rates = []
        for frames in 600, LENGTH:
            made = K.read(R.bank(empress_bank(4, frames), slots, levels))
            rates.append(sorted(s['rate'] for s in made['samples']))
        self.assertEqual(rates[0], [44100] * 4)
        self.assertLess(sum(rates[1]), 4 * 44100)
        with self.assertRaises(ValueError):
            R.bank(empress_bank(4, LENGTH), {3: 1200, 4: 1280}, levels)

    def test_a_choice_has_its_own_pick(self):
        self.assertEqual(O.SELECTS[18], {**{R.SELECT + n: 1600 + n for n in range(R.CHOICES + 1)}, R.EXTRA: R.EXTRA_DECIDE})
        music, bank = R.choice(R.Levels(self.ssp), self.megamix, 9)
        self.assertNotEqual(music, self.made[44])
        self.assertAlmostEqual(K.read(bank)['slots'][1]['ms'], 480, delta=2)
        files = [f for n in range(1, R.CHOICES + 1) for f in R.choice_files(n)]
        self.assertEqual((len(set(files)), min(files), [f for f in files if f in (11, 12)]), (18, R.PICK_BANK, []))
        self.assertEqual([self.made[f] for f in R.choice_files(9)], [music, bank])
        self.assertAlmostEqual(self.banks[2]['slots'][R.DECIDE]['ms'], 300, delta=2)

    def test_the_narrator_has_a_call_for_every_folder_of_the_arcade(self):
        calls, volume = V.home_calls([self.ssp.parents[3]], 'resort')
        self.assertEqual((len(V.RESORT_CALLS), volume), (R.VOICES, round(R.Levels(self.ssp).row(R.NARRATOR))))
        for name, slot in (('2dx1', 6560), ('sirius', 6577), ('resort', 6578), ('lv12', 6590), ('others', 6605), ('allver', 6609), ('aeasy', 6619)):
            self.assertEqual(calls[name], O.read(O.sound(self.ssp, slot)))
        for n, name in enumerate(V.HOME_NARRATORS['resort']):
            self.assertEqual(V.home_calls([self.ssp.parents[3]], name)[0]['resort'], O.read(O.sound(self.ssp, R.BANKS[2][11 + n])))
        rate, kept = V.voice_pcm(calls['aaa'], 36, levelled=False)
        self.assertAlmostEqual(np.abs(kept).max(), 9000, delta=5)


if __name__ == '__main__':
    unittest.main()
