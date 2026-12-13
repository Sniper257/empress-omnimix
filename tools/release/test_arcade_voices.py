import io
import struct
import sys
import tempfile
import unittest
import wave
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import arcade_voices as V  # noqa: E402
import keysound_bank as K  # noqa: E402
import spu_adpcm as S  # noqa: E402


def sd9(seconds, amplitude=20000):
    t = np.arange(int(44100 * seconds)) / 44100
    tone = (amplitude * np.sin(2 * np.pi * 440 * t)).astype('<i2')
    pcm = np.concatenate([np.zeros(2000, '<i2'), tone, np.zeros(4000, '<i2')])
    buf = io.BytesIO()
    with wave.open(buf, 'wb') as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(44100)
        w.writeframes(np.repeat(pcm, 2).tobytes())
    return b'SD9\0' + bytes(28) + buf.getvalue()


def native_bank(sounds):
    keys = [{'pcm': (24000, np.full((2, 2400), 1000 * (k + 1), np.int16))} for k in range(sounds)]
    return K.build('', list(range(1, sounds + 1)), keys)[0]


class Encoder(unittest.TestCase):
    def test_thorough_encoding_is_cleaner_and_plays_the_same_way(self):
        t = np.arange(4000)
        x = (12000 * np.sin(t / 3.1) + 6000 * np.sin(t / 1.3)).astype(np.int16)
        noise = lambda data: float(((x - np.array(S.decode(data)[:len(x)])) ** 2).mean())
        self.assertLess(noise(S.encode(x, thorough=True)), noise(S.encode(x)))
        self.assertEqual(S.encode_python([int(v) for v in x[:600]], thorough=True), S.encode(x[:600], thorough=True))


class Voices(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.megamix, self.contents = root / 'MEGAMIX', root / 'contents'
        exe = bytearray(0x200000)
        base = []
        for k, i in enumerate(V.BANK_IDS):
            data = native_bank(3 + k)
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
        voices = self.contents / 'data' / 'sound' / 'system' / '0'
        voices.mkdir(parents=True)
        for name in ('2dx1', 'empress', 'resort', 'sirius', 'spada'):
            (voices / ('syssd_category_voice_%s.sd9' % name)).write_bytes(sd9(1.0))

    def tearDown(self):
        self.tmp.cleanup()

    def test_banks_keep_their_sounds_and_share_the_new_slots(self):
        got = V.build(self.contents, self.megamix, progress=lambda *_: None)
        self.assertEqual(list(got), ['sirius', 'resort_anthem', 'empress', '1st_style'])   # newer styles first
        self.assertEqual(sorted(got.values()), list(range(V.FIRST_SOUND + 7, V.FIRST_SOUND + 11)))
        lines = (self.megamix / 'voices' / 'voices.txt').read_text().splitlines()
        banks = [l.split() for l in lines if l.startswith('bank ')]
        self.assertEqual([int(b[1]) for b in banks], list(V.BANK_IDS))
        for k, (_, i, rel) in enumerate(banks):
            new = K.read((self.megamix / rel).read_bytes())
            old = K.read((self.megamix / ('a/%02x/00' % k)).read_bytes())
            self.assertEqual({n: old['slots'][n] for n in old['slots']}, {n: new['slots'][n] for n in old['slots']})
            self.assertEqual([s['frames'] for s in old['samples']], [s['frames'] for s in new['samples'][:len(old['samples'])]])
            for style, voice in got.items():
                slot = new['slots'][voice - V.FIRST_SOUND]
                sample = new['samples'][slot['sample']]
                self.assertEqual((sample['channels'], sample['rate']), (1, 32000))
                x = np.array(S.decode(sample['frames'][0][16:]), float)
                self.assertAlmostEqual(20 * np.log10(np.sqrt((x ** 2).mean())), V.TARGET_DB, delta=0.5)
                self.assertAlmostEqual(slot['ms'], 1000, delta=15)                   # silence trimmed
        self.assertIn('style sirius %d' % got['sirius'], lines)

    def test_rerun_replaces_old_banks(self):
        V.build(self.contents, self.megamix, progress=lambda *_: None)
        (self.megamix / 'songs' / 'styles.txt').write_text('sirius\nempress\n')
        V.build(self.contents, self.megamix, progress=lambda *_: None)
        self.assertEqual(len(list((self.megamix / 'voices').glob('*.bin'))), len(V.BANK_IDS))

    def test_stops_at_the_select_screen_room(self):
        old = V.SELECT_ROOM
        try:
            size = max(len((self.megamix / ('a/%02x/00' % k)).read_bytes()) for k in range(4))
            one = {r: K.adpcm_bytes(r) // 2 + 16 for r in V.RATES}          # a 1 s voice at each rate
            V.SELECT_ROOM = size + 2 * one[32000] + one[24000]
            got = V.build(self.contents, self.megamix, progress=lambda *_: None)
            rates = [K.read(f.read_bytes())['samples'][-2:] for f in (self.megamix / 'voices').glob('39-*.bin')][0]
            self.assertEqual([x['rate'] for x in rates], [32000, 24000])   # the oldest one kept steps down
            V.SELECT_ROOM = size + 2 * one[24000]
            got = V.build(self.contents, self.megamix, progress=lambda *_: None)
        finally:
            V.SELECT_ROOM = old
        self.assertEqual(list(got), ['sirius', 'resort_anthem'])

    def test_no_voices_writes_nothing(self):
        for f in (self.contents / 'data' / 'sound' / 'system' / '0').iterdir():
            f.unlink()
        self.assertEqual(V.build(self.contents, self.megamix, progress=lambda *_: None), {})
        self.assertFalse((self.megamix / 'voices').exists())


if __name__ == '__main__':
    unittest.main()
