import io
import struct
import sys
import tempfile
import unittest
import wave
from pathlib import Path
from unittest import mock

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import arcade_voices as V  # noqa: E402
import keysound_bank as K  # noqa: E402
import spu_adpcm as S  # noqa: E402

LEVEL_12, FULL_COMBO, RIVALS, EMPRESS, FIRST_STYLE = 46 - 15, 63 - 15, (71 - 15, 72 - 15), 2, 4


def sd9(seconds, freq=440, echo=0.0):
    t = np.arange(int(44100 * seconds)) / 44100
    tone = 20000 * np.sin(2 * np.pi * freq * t)
    n = int(44100 * echo)
    tail = 600 * np.sin(2 * np.pi * freq * np.arange(n) / 44100) * np.linspace(1, 0.05, n)
    pcm = np.concatenate([np.zeros(2000), tone, tail, np.zeros(4000)]).astype('<i2')
    buf = io.BytesIO()
    with wave.open(buf, 'wb') as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(44100)
        w.writeframes(np.repeat(pcm, 2).tobytes())
    return b'SD9\0' + bytes(28) + buf.getvalue()


def native_bank(extra):
    keys = [{'pcm': (24000, np.full((2, 600), 100 * (k + 1), np.int16))} for k in range(60 + extra)]
    return K.build('', list(range(1, 61 + extra)), keys, 76)[0]


def decoded(bank, slot):
    sample = bank['samples'][bank['slots'][slot]['sample']]
    return sample, np.array(S.decode(sample['frames'][0][16:]), float)


class Voices(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.megamix, self.contents = root / 'MEGAMIX', root / 'contents'
        exe = bytearray(0x200000)
        struct.pack_into('<60I', exe, V.FOLDER_VOICES_VA - 0x100000 + 0x80, 16, 17, 18, *range(35, 75), 74,
                         *range(13, 29))
        base = []
        for k, i in enumerate(V.BANK_IDS):
            data = native_bank(k % 2)
            rel = 'a/%02x/00' % k
            (self.megamix / rel).parent.mkdir(parents=True)
            (self.megamix / rel).write_bytes(data)
            off = 0x100 * (k + 1)
            struct.pack_into('<3I', exe, V.TABLE_VA - 0x100000 + 0x80 + i * 12, off, -(-len(data) // 2048), len(data))
            base.append('E %d %d %d %s' % (V.LBA_BASE + off, -(-len(data) // 2048), len(data), rel))
        (self.megamix / 'EMPRESS').mkdir()
        (self.megamix / 'EMPRESS' / 'SLPM_552.21').write_bytes(bytes(exe))
        (self.megamix / 'EMPRESS' / 'base.txt').write_text('\n'.join(base) + '\n')
        (self.megamix / 'songs').mkdir()
        (self.megamix / 'songs' / 'styles.txt').write_text('sirius\nresort_anthem\nempress\n1st_style\n')
        for narrator, freq in (('0', 440), ('1', 300)):
            folder = self.contents / 'data' / 'sound' / 'system' / narrator
            folder.mkdir(parents=True)
            for name in ('2dx1', 'empress', 'resort', 'sirius', 'lv12', 'full', 'rival'):
                (folder / ('syssd_category_voice_%s.sd9' % name)).write_bytes(sd9(0.8, freq, echo=0.6 * int(narrator)))
        (self.contents / 'data' / 'sound' / 'system' / '1' / 'syssd_category_voice_resort.sd9').unlink()

    def tearDown(self):
        self.tmp.cleanup()

    def banks(self):
        lines = (self.megamix / 'voices' / 'voices.txt').read_text().splitlines()
        out = {}
        for p in (l.split() for l in lines if l.startswith('bank ')):
            out[int(p[1]), int(p[2])] = K.read((self.megamix / p[3]).read_bytes())
        return out, [l for l in lines if l.startswith('style ')]

    def test_three_variants_share_the_added_slots(self):
        done = V.build(self.contents, self.megamix, progress=lambda *_: None)
        banks, styles = self.banks()
        self.assertEqual(styles, ['style sirius 77', 'style resort_anthem 78'])
        self.assertEqual(done, {0: 2, 1: 8, 2: 8})
        replaced = {LEVEL_12, FULL_COMBO, *RIVALS, EMPRESS, FIRST_STYLE}
        for (variant, i), bank in banks.items():
            native = K.read((self.megamix / ('a/%02x/00' % V.BANK_IDS.index(i))).read_bytes())
            self.assertEqual(sorted(bank['slots']), list(range(1, 64)))                  # contiguous, same slots
            for s in (62, 63):                                     # the game plays both channels of every sample
                sample = decoded(bank, s)[0]
                self.assertEqual((sample['channels'], sample['frames'][0]), (2, sample['frames'][1]))
            for slot, row in native['slots'].items():
                same = bank['samples'][bank['slots'][slot]['sample']]['frames'] == native['samples'][row['sample']]['frames']
                self.assertEqual(same, not (variant and slot in replaced), (variant, i, slot))
        sirius, resort = ([decoded(banks[v, 39], s)[1] for v in (1, 2)] for s in (62, 63))
        self.assertFalse(np.array_equal(sirius[0][:2000], sirius[1][:2000]))
        self.assertTrue(np.array_equal(*resort))                    # narrator 2 has none: narrator 1's keeps the slot

    def test_ex_hard_clear_gets_a_voice_of_its_own(self):
        folder = self.contents / 'data' / 'sound' / 'system' / '0'
        (folder / 'syssd_category_voice_exhard.sd9').write_bytes(sd9(0.5, 600))
        V.build(self.contents, self.megamix, progress=lambda *_: None)
        banks, _ = self.banks()
        self.assertIn('folder exhard 79', (self.megamix / 'voices' / 'voices.txt').read_text().splitlines())
        for bank in banks.values():
            self.assertEqual(sorted(bank['slots']), list(range(1, 65)))

    def test_folders_with_the_same_voice_store_it_once(self):
        V.build(self.contents, self.megamix, progress=lambda *_: None)
        slots = self.banks()[0][1, 39]['slots']
        self.assertEqual(len({slots[n]['sample'] for n in RIVALS}), 1)

    def test_rate_codes_are_the_games(self):
        self.assertEqual({r: V.rate_code(r) for r in K.RATE_CODES}, K.RATE_CODES)

    def test_echo_tail_and_loudness(self):
        rate, clean = V.voice_pcm(self.contents / 'data/sound/system/0/syssd_category_voice_lv12.sd9', V.TAIL_DB['0'])
        _, echo = V.voice_pcm(self.contents / 'data/sound/system/1/syssd_category_voice_lv12.sd9', V.TAIL_DB['1'])
        self.assertAlmostEqual(len(clean) / rate, 0.8, delta=0.02)
        self.assertLess(len(echo) / rate, 0.8 + 0.6)
        self.assertEqual(echo[-1], 0)                                                      # faded out
        for x in (clean, echo):
            loud = x[np.abs(x) > np.abs(x).max() / 10]
            self.assertAlmostEqual(20 * np.log10(np.sqrt((loud ** 2).mean())), V.TARGET_DB, delta=1.5)

    def test_the_three_banks_end_below_the_stream(self):
        import select_music
        self.assertLess(V.SYSTEM_BANK + select_music.LARGEST_BANK + V.SELECT_ROOM, 0x4a9000)
        largest = 4886656 - 1994736 - 279744                # Lincle's first narrator as 5cae4c9 made it: 128 bytes too many, the title crashed
        self.assertLess(V.SELECT_ROOM, largest)

    def test_room_keeps_added_voices_first(self):
        old = V.SELECT_ROOM
        try:
            V.SELECT_ROOM = max(len(p.read_bytes()) for p in self.megamix.glob('a/*/00')) + 3 * (K.adpcm_bytes(24000) + 16)
            done = V.build(self.contents, self.megamix, progress=lambda *_: None)
        finally:
            V.SELECT_ROOM = old
        self.assertEqual(done[0], 2)
        self.assertTrue(all(2 <= n < 8 for n in done.values()))
        self.assertEqual(len(self.banks()[1]), 2)

    def test_sirius_narrator_is_silent_where_it_has_no_call(self):
        self.assertEqual(len(V.SIRIUS_CALLS), 61)
        folder = Path(self.tmp.name) / 'JDJ' / 'data' / 'sd_data' / 'sys_sd'
        folder.mkdir(parents=True)
        count, pick = 55 * 20, sd9(.6)
        head = 0x48 + 4 * count
        pick = struct.pack('<4s2I', b'SD9\0', 32, len(pick) - 32) + pick[12:]
        (folder / 'sys_sound.ssp').write_bytes(struct.pack('<16s2I48x', b'sys_sound.ssp', head, count) + struct.pack(
            '<%dI' % count, *(head if n in range(1000, 1100, 20) else 0 for n in range(count))) + pick)
        sounds = [sd9(.4, 300 + 10 * n)[32:] for n in range(61)]
        at, places = 0x48 + 4 * 61, []
        for s in sounds:
            places.append(at)
            at += 24 + len(s)
        voices = folder / 'sys_voice.2dx'
        voices.write_bytes(struct.pack('<16s2I48x', b'sys_voice', 0, 61) + struct.pack('<61I', *places) +
                           b''.join(struct.pack('<4s2I12x', b'2DX9', 24, len(s)) + s for s in sounds))
        done = V.build(self.contents, self.megamix, [folder.parents[2]], progress=lambda *_: None)
        self.assertEqual(sorted(done), [0, 1, 2, 3])
        slots = self.banks()[0][3, 39]['slots']
        self.assertEqual(sorted(slots), list(range(1, 70)))
        bank = self.banks()[0][3, 39]
        for slot in range(65, 70):                                 # the sounds of a choice, in its own variant alone
            self.assertTrue(decoded(bank, slot)[1].any())
            self.assertFalse(decoded(self.banks()[0][0, 39], slot)[1][:-28].any())
        self.assertEqual(slots[1]['sample'], slots[3]['sample'])   # OLD VERSION says ALL VERSION
        for slot in (1, 62):                                       # SIRIUS
            self.assertGreater(np.abs(decoded(bank, slot)[1]).max(), 1000)
        for slot in (54, 55, 59, 63):                              # FAVORITE, PARALLEL ROTATION, RESORT ANTHEM
            self.assertFalse(decoded(bank, slot)[1][:-28].any())       # all but the frame that ends a sound
        self.assertTrue(decoded(self.banks()[0][1, 39], 63)[1].any())
        voices.write_bytes(b'%iO0' + bytes(400))                   # not a file it can read: the others still come
        self.assertEqual(sorted(V.build(self.contents, self.megamix, [folder.parents[2]], progress=lambda *_: None)), [0, 1, 2])

    def test_a_ps2_games_narrators_have_a_bank_each(self):
        own = {'2dx1': sd9(.4), 'lv12': sd9(.5), 'resort': sd9(.6), V.SILENT: None}
        calls = {'resort': (own, 100), 'second': ({'lv12': sd9(.5, 700), 'sirius': sd9(.3), V.SILENT: None}, 200)}
        for there, banks, line in ((calls, 2, ['narrators 4 2']), ({**calls, 'second': ({}, None)}, 4, [])):
            with mock.patch.multiple(V, HOME_NARRATORS={'resort': ('resort', 'second')}, OWN_CALLS=calls, home_calls=lambda older, name: there[name]):
                V.build(self.contents, self.megamix, progress=lambda *_: None)
            lines = (self.megamix / 'voices' / 'voices.txt').read_text().splitlines()
            self.assertEqual([l for l in lines if l.startswith('narrators')], line)
            files = [l.split()[3] for l in lines if l.startswith('bank 4 ')]
            self.assertEqual((len(files), len(set(files)), files[0] == files[3]), (4, banks, banks == 2))
            first, second = (self.banks()[0][4, i] for i in (39, 40))
            self.assertTrue(decoded(first, FIRST_STYLE)[1].any() and decoded(first, 63)[1].any())
            self.assertFalse(decoded(first, 62)[1][:-28].any())    # SIRIUS: only the second names it
            self.assertEqual(bool(decoded(second, 62)[1][:-28].any()), banks == 2)
            self.assertEqual((first['slots'][LEVEL_12]['volume'], second['slots'][LEVEL_12]['volume']), (100, 200 if banks == 2 else 100))

    def test_rerun_replaces_old_banks(self):
        V.build(self.contents, self.megamix, progress=lambda *_: None)
        (self.megamix / 'songs' / 'styles.txt').write_text('sirius\nempress\n')
        V.build(self.contents, self.megamix, progress=lambda *_: None)
        self.assertEqual(len(list((self.megamix / 'voices').glob('*.bin'))), 3 * len(V.BANK_IDS))

    def test_no_voices_writes_nothing(self):
        for f in (self.contents / 'data' / 'sound' / 'system').rglob('*.sd9'):
            f.unlink()
        self.assertEqual(V.build(self.contents, self.megamix, progress=lambda *_: None), {})
        self.assertFalse((self.megamix / 'voices').exists())


class Encoder(unittest.TestCase):
    def test_thorough_encoding_is_cleaner_and_plays_the_same_way(self):
        t = np.arange(4000)
        x = (12000 * np.sin(t / 3.1) + 6000 * np.sin(t / 1.3)).astype(np.int16)
        noise = lambda data: float(((x - np.array(S.decode(data)[:len(x)])) ** 2).mean())
        self.assertLess(noise(S.encode(x, thorough=True)), noise(S.encode(x)))
        self.assertEqual(S.encode_python([int(v) for v in x[:600]], thorough=True), S.encode(x[:600], thorough=True))


if __name__ == '__main__':
    unittest.main()
