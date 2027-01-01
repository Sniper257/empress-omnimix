"""IFS reading and arcade -> EMPRESS chart/stream conversion on synthetic data."""
import struct
import unittest

import arcade_convert as C
import song_levels
import holds_format as H
import ifs

try:
    import numpy  # noqa: F401
    HAVE_NUMPY = True
except ImportError:
    HAVE_NUMPY = False


def sixbit(name):
    bits = 0
    for ch in name:
        bits = bits << 6 | ifs.SIXBIT.index(ch)
    n = (len(name) * 6 + 7) // 8
    return bytes([len(name)]) + (bits << (n * 8 - len(name) * 6)).to_bytes(n, 'big')


def tiny_ifs(files):
    """IFS v1 with one directory node holding files {escaped name: bytes}."""
    nodes = bytearray([1]) + sixbit('imgfs') + bytes([1]) + sixbit('song')
    data = bytearray()
    blobs = b''
    for name, body in files.items():
        nodes += bytes([31]) + sixbit(name) + bytes([190])
        data += struct.pack('>III', len(blobs), len(body), 0)
        blobs += body
    nodes += bytes([190, 190, 191])
    while len(nodes) % 4:
        nodes.append(0)
    kbin = bytes([0xa0, 0x42, 0x80, 0x7f]) + struct.pack('>I', len(nodes)) + nodes + struct.pack('>I', len(data)) + data
    start = 20 + len(kbin)
    return struct.pack('>IHHIII', ifs.MAGIC, 1, 0xfffe, 0, len(kbin), start) + kbin + blobs


class Ifs(unittest.TestCase):
    def test_manifest_and_names(self):
        files = ifs.read(tiny_ifs({'_23069_E1': b'chart', '_23069__pre_E2dx': b'pre'}))
        self.assertEqual(files, {'song/23069.1': b'chart', 'song/23069_pre.2dx': b'pre'})

    def test_rejects_other_files(self):
        with self.assertRaises(ifs.FormatError):
            ifs.read(b'\0' * 64)
        raw = bytearray(tiny_ifs({'_1_E1': b'x' * 8}))
        raw = raw[:-4]
        with self.assertRaisesRegex(ifs.FormatError, 'exceeds'):
            ifs.read(bytes(raw))

    def test_a_songs_file_is_read_alone_and_a_later_archive_counts(self):
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as d:
            song = Path(d) / '23069.ifs'
            song.write_bytes(tiny_ifs({'_23069_E1': b'chart', '_23069_E2dx': b'sounds' * 99}))
            (Path(d) / '23069-p0.ifs').write_bytes(tiny_ifs({'_23069_E1': b'later chart'}))
            (Path(d) / '23069-p1.ifs').write_bytes(b'')
            get, sid = C._song_files(song)
            self.assertEqual((sid, get('.1'), get('.2dx'), get('_pre.2dx')), ('23069', b'later chart', b'sounds' * 99, None))
            files, named = C.song_files(song)
            self.assertEqual((named, files['song/23069.1']), ('23069', get('.1')))
            (Path(d) / '1.ifs').write_bytes(bytes(64))
            with self.assertRaises(ValueError):
                C._song_files(Path(d) / '1.ifs')


def parse(ply):
    off, clock = struct.unpack_from('<II', ply)
    ev = []
    at = off
    while True:
        e = struct.unpack_from('<IBBH', ply, at)
        if e[0] == C.END:
            return clock, ev, ply[at + 8:]
        ev.append(e)
        at += 8


class Chart(unittest.TestCase):
    def test_event_encoding(self):
        events = [(0, 4, 1, 300), (0, 5, 4, 4), (0, 7, 0, 5), (500, 7, 0, 6), (0, 16, 0, 2), (0, 8, 2, 255),
                  (1000, 2, 3, 12), (1000, 0, 3, 0), (2000, 1, 7, 0), (0, 12, 1, 0), (3000, 6, 0, 0)]
        ply, warnings = C.empress_events(events)
        clock, ev, rest = parse(ply)
        self.assertEqual((clock, rest, warnings), (16683, b'', []))
        self.assertIn((0, 4 | 1 << 4, 300 & 0xff, 0), ev)          # BPM 300 = 0x12c: high nibble 1, c2 0x2c
        self.assertEqual([e for e in ev if e[1] & 15 == 7], [(0, 7, 0, 1)])   # one stream start, BGM dropped
        self.assertIn((60, 0 | 3 << 4, 0, 0), ev)                  # 1000 ms = 60 ticks, column 3
        self.assertIn((60, 2 | 3 << 4, 0, 0), ev)                  # keysound slot 0 until banks exist
        self.assertIn((120, 1 | 7 << 4, 0, 0), ev)                 # P2 scratch
        self.assertIn((0, 8 | 2 << 4, 255, 0), ev)
        self.assertEqual(ev[-1][1] & 15, 6)
        self.assertFalse(any(e[1] & 15 == 0 and e[1] >> 4 == 0 and e[0] == 0 for e in ev))
        self.assertEqual(sum(1 for e in ev if e[1] == 16), 0)

    def test_hold_trailer_follows_terminator(self):
        events = [(0, 4, 1, 120), (1000, 0, 2, 500), (2000, 6, 0, 0)]
        holds = H.from_events(events, hell=True, time=C.tick, ticks_per_ms=1000 / C.CLOCK)
        ply, _ = C.empress_events(events, holds)
        _, ev, rest = parse(ply)
        self.assertEqual(H.unpack(rest), holds)
        self.assertEqual([e for e in ev if e[1] & 15 == 0], [(60, 2 << 4, 0, 0), (90, 2 << 4, 0, 0)])   # head + tail note
        self.assertEqual(holds[0][:4], (60, 90, 2, H.HCN))
        _, out, _ = parse(ply)
        self.assertIn((90, 0x20, 0, 0), out)                    # the tail note, P1 lane 2
        ply, _ = C.empress_events(events, holds, tail_notes=False)
        self.assertNotIn((90, 0x20, 0, 0), parse(ply)[1])

    def test_tail_note_leaves_a_shared_row(self):
        # hold on column 2 ends on the tick a hold on column 4 starts: the tail goes one tick earlier
        events = [(0, 4, 1, 120), (1000, 0, 2, 500), (1500, 0, 4, 500), (3000, 6, 0, 0)]
        holds = H.from_events(events, hell=True, time=C.tick, ticks_per_ms=1000 / C.CLOCK)
        self.assertEqual([h[:3] for h in holds], [(60, 90, 2), (90, 120, 4)])
        _, ev, _ = parse(C.empress_events(events, holds)[0])
        notes = sorted(e[:2] for e in ev if e[1] & 15 == 0)
        self.assertEqual(notes, [(60, 0x20), (89, 0x20), (90, 0x40), (120, 0x40)])
        self.assertEqual(C.tail_tick(60, 90, {89, 90, 91}), 88)
        self.assertEqual(C.tail_tick(89, 90, {90, 91, 92}), 90)       # nothing free after the head: stays
        self.assertEqual(C.tail_tick(60, 90, {90}, after=True), 91)    # MSS joint: after the next section's head

    def test_bank_budget_lowers_the_longest_first(self):
        import keysound_bank as KB
        L = [441000, 44100, 441000, 4410]
        full = sum(KB.adpcm_bytes(n) for n in L)
        self.assertEqual(KB.fit_rates(L, full), {})
        r = KB.fit_rates(L, full - 1)
        self.assertEqual(r, {0: 32000})                                   # one long sound is enough
        r = KB.fit_rates(L, full // 2)
        self.assertEqual(r[0], 24000)
        self.assertEqual(set(r), {0, 1, 2, 3} if len(r) == 4 else set(r))
        self.assertNotIn(3, KB.fit_rates(L, int(full * 0.75)))         # short sounds stay at 44.1 kHz

    def test_bank_budget_lowers_what_loses_the_least_treble_first(self):
        import numpy as np
        import keysound_bank as KB
        t = np.arange(44100) / 44100
        bass, hat = (np.vstack([np.sin(2 * np.pi * f * t)] * 2) * 20000 for f in (200, 14000))
        self.assertEqual([KB.treble_lost(bass, r) for r in (32000, 24000)], [0, 0])
        self.assertEqual(KB.treble_lost(hat, 32000), 0)                     # 14 kHz fits under 16
        self.assertGreater(KB.treble_lost(hat, 24000), 10)
        L, lost = [44100, 441000, 44100], lambda i, rate: (0, 9, 0)[i]      # the long one would lose most
        full = sum(KB.adpcm_bytes(n) for n in L)
        self.assertEqual(KB.fit_rates(L, full - 1, 0, lost), {0: 32000})
        self.assertEqual(KB.fit_rates(L, full - 40000, 0, lost), {0: 24000, 2: 24000})    # both the whole way before the long one
        made = {'banks': {'N': {'rates': {'44100': 3, '32000': 2}}}}
        import json, tempfile
        from pathlib import Path
        import arcade_batch as B
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'convert.json'
            for report, old in ((made, True), ({**made, 'rates_revision': KB.RATES_REVISION}, False),
                                ({'banks': {'N': {'rates': {'44100': 3}}}}, False), ({'banks': {'N': {'rates': {'32000': 1}, 'lowered': 0}}}, False)):
                p.write_text(json.dumps(report))
                self.assertEqual(bool(B.old_rates(p)), old)

    def test_keysound_slots_and_bgm_only(self):
        import keysound_bank as KB
        ev = [(0, 2, 1, 7), (0, 2, 3, 9), (500, 0, 1, 0), (900, 2, 1, 9), (1000, 0, 1, 0), (0, 7, 0, 5)]
        self.assertEqual(KB.player_sounds(ev), [7, 9])
        slots = KB.slot_map(KB.player_sounds(ev))
        self.assertEqual(slots, {7: 1, 9: 2})
        ply, _ = C.empress_events(KB.remap(ev, slots), [], keysounds=True)
        _, out, _ = parse(ply)
        self.assertEqual(sorted(e[3] for e in out if e[1] & 15 == 2), [1, 2, 2])
        ply, _ = C.empress_events(ev, [])
        self.assertEqual({e[3] for e in parse(ply)[1] if e[1] & 15 == 2}, {0})

    def test_bgm_from_bank(self):
        import keysound_bank as KB
        ev = [(0, 7, 0, 5), (0, 2, 1, 7), (500, 7, 0, 7), (1000, 0, 1, 0)]
        sounds = KB.player_sounds(ev) + [v for v in KB.bgm_sounds(ev) if v not in KB.player_sounds(ev)]
        slots = KB.slot_map(sounds)
        self.assertEqual(slots, {7: 1, 5: 2})
        ply, _ = C.empress_events(KB.remap(ev, slots, bgm=True), [], keysounds=True, bgm_slots=True)
        bgm = [e for e in parse(ply)[1] if e[1] & 15 == 7]
        self.assertEqual([(e[1], e[3]) for e in bgm], [(0x87, 2), (0x87, 1)])

    def test_soft_limit(self):
        import keysound_bank as KB
        import numpy as np
        x = np.array([0.0, 1000.0, -26000.0, 30000.0, 40000.0, -90000.0, 1e9])
        y = KB.soft_limit(x)
        self.assertTrue(np.array_equal(y[:3], x[:3]))                  # untouched below the knee
        self.assertTrue((np.abs(y) < 32767.5).all())                   # never over full scale
        self.assertTrue(30000 > y[3] > 28000 and 32767 > y[4] > y[3] and y[5] < -y[4])   # bent, still monotone

    def test_bank_round_trip(self):
        import io, wave, math
        import keysound_bank as KB
        def wav(rate, n):
            b = io.BytesIO()
            with wave.open(b, 'wb') as w:
                w.setnchannels(2); w.setsampwidth(2); w.setframerate(rate)
                w.writeframes(b''.join(struct.pack('<hh', int(9000 * math.sin(i / 5)), int(-9000 * math.sin(i / 5))) for i in range(n)))
            return b.getvalue()
        keys = [{'wav': wav(44100, 4410)}, {'wav': wav(24000, 100)}, {'wav': wav(22050, 2205)}]
        data, slots, info = KB.build('SP', [2, 1, 3], keys, 76)
        self.assertEqual(slots, {2: 1, 1: 2, 3: 3})
        self.assertEqual(data[:16], b'wp\x03\x00\x10\x00\x00\x00SP' + bytes(6))
        b = KB.read(data)
        self.assertEqual(b['name'], 'SP')
        self.assertEqual([b['slots'][n]['sample'] for n in (1, 2, 3)], [0, 1, 2])
        self.assertEqual(b['slots'][2]['ms'], 100)                       # 4410 samples at 44.1 kHz
        self.assertEqual([x['rate'] for x in b['samples']], [24000, 44100, 44100])   # 22050 resampled
        for x in b['samples']:
            for ch in x['frames']:
                self.assertEqual(ch[:16], bytes(16))
                self.assertEqual(ch[-16:], bytes([0, 7]) + b'\x77' * 14)
                self.assertEqual(ch[-31], 1)                              # flag 1 on the last audio frame
        self.assertEqual(b['slots'][1]['volume'], 76)
        data, slots, info = KB.build('SP', [1, 2, 3], keys, 76, aliases={1: 2})      # --native: the stream's sound
        b = KB.read(data)
        self.assertEqual(len(b['samples']), 2)
        self.assertEqual((b['slots'][1]['sample'], b['slots'][1]['volume']), (b['slots'][2]['sample'], 0))
        self.assertEqual(b['slots'][1]['ms'], b['slots'][2]['ms'])

    def test_native_timing_and_backing_track(self):
        try:
            C.native_timing = True
            self.assertEqual([C.tick(m) for m in (0, 6000, 6882, 7059)], [0, 361, 414, 424])   # All My Turn's CS charts
        finally:
            C.native_timing = False
        self.assertEqual(C.tick(6000), 360)
        for ms in 0, 51, 676, 107065:                       # the track sounds at its time after the start of a stream that begins with it
            head = C.track_head(ms)
            self.assertTrue(0 <= head < C.CLOCK / 1000 + C.STREAM_EARLY)
            self.assertAlmostEqual(C.track_tick(ms, head) * C.CLOCK / 1000 + head, ms + (C.STREAM_EARLY if ms else 0))
        ply, _ = C.empress_events([(676, 7, 0, 1), (676, 7, 0, 2)], bgm_slots=True, head=C.track_head(676))
        self.assertEqual([ply[8 + 8 * i] for i in (0, 1)], [40, 41])
        charts = {0: [(0, 2, 0, 3), (0, 7, 0, 1), (10, 7, 0, 2), (20, 0, 0, 0)],
                  2: [(0, 2, 0, 2), (0, 7, 0, 1), (10, 7, 0, 2), (30, 0, 0, 0)]}
        self.assertEqual(C.keyed_sounds(charts), {2, 3})
        long, short = {'wav': self.wav(1000)}, {'wav': self.wav(10)}
        self.assertEqual(C.backing_track(charts, [long, short, short]), 1)

    @staticmethod
    def wav(n):
        import io, wave
        b = io.BytesIO()
        with wave.open(b, 'wb') as w:
            w.setnchannels(2); w.setsampwidth(2); w.setframerate(44100); w.writeframes(bytes(4 * n))
        return b.getvalue()

    def test_hcn_flag_event(self):
        # 18102 Kailua (HCN Ver.) = 18021's notes plus (0, 13, 0, 0) in every chart
        plain = [(0, 4, 1, 146), (1000, 0, 2, 500), (2000, 6, 0, 0)]
        self.assertFalse(C.is_hell(plain))
        self.assertTrue(C.is_hell([(0, 13, 0, 0)] + plain))
        _, warnings = C.empress_events([(0, 13, 0, 0)] + plain, [])
        self.assertEqual(warnings, [])

    def test_fractional_bpm_rounds_quietly_and_long_chart_fails(self):
        out, warnings = C.empress_events([(0, 4, 100, 15050)])
        self.assertEqual(warnings, [])                  # 150.5 BPM: scroll speed only, note times stay exact
        self.assertIn(b'\x04\x96', out)                 # tempo event, 150
        with self.assertRaisesRegex(ValueError, 'longer'):
            C.empress_events([(10 * 60 * 1000, 0, 0, 0)])

    @unittest.skipUnless(HAVE_NUMPY, 'numpy not installed')
    def test_render_places_note_and_bgm_sounds(self):
        import arcade_data as A
        from test_sirius_import import pcm_wav
        keys = [{'wav': pcm_wav([1000] * 10)}, {'wav': pcm_wav([-500] * 5)}]
        events = [(0, 2, 0, 1), (100, 0, 0, 0), (200, 7, 0, 2)]
        rate, (left, right), info = C.render(events, keys)
        at = 100 * 44100 // 1000
        self.assertEqual((left[at], left[at + 9], left[at + 10]), (1000, 1000, 0))
        self.assertEqual(left[200 * 44100 // 1000], -500)
        self.assertEqual((left.tolist(), info['keysounds_played']), (right.tolist(), 2))
        self.assertTrue(A)


if __name__ == '__main__':
    unittest.main()


class KeysoundFileTests(unittest.TestCase):
    def test_chart_codes(self):
        names = ['SPN', 'SPH', 'SPA', 'DPN', 'DPH', 'DPA']
        self.assertEqual(C.chart_codes('000a0000a0', names),                    # quell: both Another charts
                         {'SPN': '0', 'SPH': '0', 'SPA': 'a', 'DPN': '0', 'DPH': '0', 'DPA': 'a'})
        self.assertEqual(C.chart_codes('0512005340', names),                    # crew: SPH and DPH differ
                         {'SPN': '5', 'SPH': '1', 'SPA': '2', 'DPN': '5', 'DPH': '3', 'DPA': '4'})
        self.assertEqual(C.chart_codes('0000a0000b', ['SPA', 'SPL', 'DPL']), {'SPA': '0', 'SPL': 'a', 'DPL': 'b'})      # LEGGENDARIA
        self.assertEqual(set(C.chart_codes('', names).values()), {'0'})
        self.assertEqual((C.GROUP_FIELD['H'], C.GROUP_FIELD['L'], C.GROUP_FIELD['A'], C.GROUP_FIELD['B']), (0xe8, 0x100, 0xf0, 0xf8))


def test_voice_peaks():
    import io
    import wave
    import arcade_convert as C

    def wav(ms):
        b = io.BytesIO()
        with wave.open(b, 'wb') as w:
            w.setnchannels(2); w.setsampwidth(2); w.setframerate(44100)
            w.writeframes(b'\x00\x40' * 2 * (44100 * ms // 1000))
        return b.getvalue()
    keys = [{'wav': wav(1000)}, {'wav': wav(500)}, {'wav': wav(5000)}]
    # lane 0 plays sound 1 three times 200 ms apart (3 overlap); BGM sound 2 at 250 ms (+1); sound 3 is the track
    ev = [(0, 2, 0, 1), (10, 0, 0, 0), (210, 0, 0, 0), (410, 0, 0, 0), (250, 7, 0, 2), (0, 7, 0, 3)]
    assert C.voice_peaks({0: ev}, lambda s: keys, lambda s: 3) == {0: 4}
    assert C.voice_peaks({0: ev}, lambda s: keys) == {0: 5}                 # the track counted too
    assert C.voice_peaks({0: [(0, 0, 0, 0)]}, lambda s: keys) == {0: 0}     # a note with no sound


def test_chart_load_starts():
    import io
    import wave
    import arcade_convert as C

    def wav(ms):
        b = io.BytesIO()
        with wave.open(b, 'wb') as w:
            w.setnchannels(2); w.setsampwidth(2); w.setframerate(44100)
            w.writeframes(b'\x00\x40' * 2 * (44100 * ms // 1000))
        return b.getvalue()
    keys = [{'wav': wav(100)}, {'wav': wav(100)}, {}]                        # sound 3 has no sample: skipped
    ev = [(0, 2, 0, 1)] + [(10 + 100 * i, 0, 0, 0) for i in range(5)] + [(50 + 300 * i, 7, 0, 2) for i in range(5)] \
        + [(0, 7, 0, 3)]
    load = C.chart_load({0: ev}, lambda s: keys)[0]
    assert load['starts'] == 5 + 4 and load['bgm_starts'] == 4                # notes 10..410, BGM 50..950 in 1 s
    assert load['voices'] == 2
    assert load['kbps'] == round(9 * 4410 * 2 * 16 / 28 / 1024)


def test_chart_timeline():
    import io
    import wave
    import arcade_convert as C

    def wav(ms):
        b = io.BytesIO()
        with wave.open(b, 'wb') as w:
            w.setnchannels(2); w.setsampwidth(2); w.setframerate(44100)
            w.writeframes(b'\x00\x40' * 2 * (44100 * ms // 1000))
        return b.getvalue()
    keys = [{'wav': wav(2500)}, {'wav': wav(100)}]
    ev = [(0, 7, 0, 1), (100, 7, 0, 2), (200, 7, 0, 2), (1500, 7, 0, 2)]
    line = C.chart_timeline(ev, keys, None, 1000)
    assert [r[1] for r in line] == [2, 2, 1]        # sound 1 holds through the second and third steps
    assert [r[2] for r in line] == [3, 1, 0] and [r[3] for r in line] == [3, 1, 0]


def test_busy_load():
    import io
    import wave
    import arcade_convert as C

    def wav(ms):
        b = io.BytesIO()
        with wave.open(b, 'wb') as w:
            w.setnchannels(2); w.setsampwidth(2); w.setframerate(44100)
            w.writeframes(b'\x00\x40' * 2 * (44100 * ms // 1000))
        return b.getvalue()
    keys = [{'wav': wav(2000)}]
    ev = [(i * 10, 7, 0, 1) for i in range(13)]       # 13 copies of a 2 s sound within 0.12 s: above 11 for ~2 s
    busy, rush = C.busy_load({0: ev}, lambda s: keys)
    assert 1.8 <= busy[0] <= 2.1 and rush[0] == 0
    assert C.busy_load({0: ev}, lambda s: keys, level=13)[0][0] == 0
    short = [{'wav': wav(5)}]
    ev = [(i * 12, 7, 0, 1) for i in range(250)]      # 83 starts a second for 3 s: above 70 for about 2 s
    busy, rush = C.busy_load({0: ev}, lambda s: short)
    assert busy[0] == 0 and 1.5 <= rush[0] <= 2.5
    assert C.busy_load({0: ev}, lambda s: short, rush=90)[1][0] == 0


def test_main_resets_native_timing(tmp_path):
    import arcade_convert as C
    C.native_timing = True
    try:
        C.main([str(tmp_path / 'missing'), str(tmp_path / 'out')])
    except Exception:  # noqa: BLE001 - no song there; only the reset matters
        pass
    assert C.native_timing is False
    # the tick each 0.5 s piece of the legacy layout starts on survives the ms rounding with the arcade clock
    for k in range(0, 600):
        ms = round(k * C.PIECE_TICKS * C.CLOCK / 1000)
        assert C.tick(ms) == k * C.PIECE_TICKS


def test_identical_sounds_share_a_slot():
    import keysound_bank as KB
    keys = [{'wav': b'a'}, {'wav': b'b'}, {'wav': b'a'}, {'pcm': (44100, None)}]
    assert KB.identical([1, 2, 3, 4], keys) == {1: 1, 2: 2, 3: 1, 4: 4}


def test_another_songs_chart_is_left_out_and_a_stray_sound_is_silent():
    keys = [{'wav': b'x'}] * 20
    own = [(n, 2, 0, n) for n in range(1, 21)] + [(30, 4, 1, 150)]
    charts = {0: own, 1: own + [(25, 7, 0, 21)], 3: own + [(n, 7, 0, n) for n in range(21, 31)]}
    out = C.own_charts(charts, keys)
    assert sorted(out) == [0, 1] and out[0] is own and out[1] == own + [(25, 7, 0, 0)]
    assert C.own_charts(charts, []) == charts                                 # no sound file at all
    assert 3 in C.own_charts(charts, keys, '1000000000')                      # its sounds are in a file of its own


def test_one_numbering(monkeypatch):
    files = {'1': [{'wav': b'h1'}, {'wav': b'h2'}], '3': [{'wav': b'd1'}]}
    monkeypatch.setattr(C, 'load_keys', lambda song, c: files[c])
    keys = [{'wav': b'own'}]
    charts = {1: [(0, 2, 0, 1)], 0: [(0, 2, 0, 2), (5, 7, 0, 1), (9, 4, 1, 150)], 6: [(0, 3, 0, 1), (1, 2, 0, 0)]}
    out, combined = C.one_numbering('song', charts, keys, '0010000300')      # crew-like: SPH file 1, DPH file 3
    assert [k['wav'] for k in combined] == [b'own', b'h1', b'h2', b'd1']
    assert out[1] == [(0, 2, 0, 1)]                                          # SPN: the song's own file
    assert out[0] == [(0, 2, 0, 3), (5, 7, 0, 2), (9, 4, 1, 150)]            # SPH: file 1 after it, BPM untouched
    assert out[6] == [(0, 3, 0, 4), (1, 2, 0, 0)]                            # DPH: file 3 last; no-sound kept 0
    assert C.one_numbering('song', charts, keys, '') == (charts, keys)


def test_shared_bgm_and_group_stream():
    import struct
    import numpy as np
    charts = {0: [(0, 7, 0, 1), (500, 7, 0, 2), (500, 2, 0, 3)], 6: [(0, 7, 0, 1), (500, 7, 0, 2), (900, 7, 0, 3)],
              4: [(10, 7, 0, 5), (20, 7, 0, 6), (30, 7, 0, 7), (40, 7, 0, 8), (50, 7, 0, 9)]}
    assert C.stream_charts(charts, [0, 6]) == ([0, 6], {(0, 1), (500, 2)})     # same sound at the same time
    chosen, shared = C.stream_charts(charts, [0, 6, 4])           # sharing nothing with them, 4 streams alone
    assert chosen == [4] and len(shared) == 5
    tone = (np.sin(np.arange(4410) / 10) * 10000).astype(np.int16)
    keys = [{'pcm': (44100, np.vstack([tone, tone]))}]
    data, seconds = C.group_stream({(0, 1)}, keys, 0.5, 1.0)
    head = struct.unpack_from('<12I', data, 0)
    assert head[6] == 44100 and head[7] == 2 and head[10] == song_levels.MIXED[1]       # rate, channels, header volume
    assert seconds == round((C.NATIVE_STREAM_LEAD + 44100) / 44100, 2)  # padded to the song's length
    silent, _ = C.group_stream(set(), keys, 1.0, 0.5)            # no shared BGM: silence, still a stream
    assert struct.unpack_from('<12I', silent, 0)[3] > 0


def test_sp_and_dp_share_a_bank_only_at_full_quality():
    import numpy as np
    import keysound_bank as KB
    keys = [{'pcm': (44100, np.full((2, 28000), n, np.int16))} for n in range(1, 4)]
    sides = [(0xe8, [0]), (0xea, [6])]
    sounds = {0: [1, 2], 6: [2, 3]}
    of = lambda members: sorted({v for m in members for v in sounds[m]})
    need = KB.full_bytes([1, 2, 3], keys)
    data = KB.build('SP', [1, 2, 3], keys, 76)[0]
    assert need == len(data)
    assert C.bank_shares(sides, of, keys, need) == [sides]
    assert C.bank_shares(sides, of, keys, need - 1) == [[sides[0]], [sides[1]]]
    assert C.bank_shares(sides[:1], of, keys, 1) == [sides[:1]]


def test_identical_premixed_pieces():
    import numpy as np
    import keysound_bank as KB
    a = np.ones((2, 100), np.int16)
    keys = [{'pcm': (44100, a)}, {'pcm': (44100, a.copy())}, {'pcm': (24000, a)}, {'wav': b'x'}, {'pcm': (44100, a * 2)}]
    assert KB.identical([1, 2, 3, 4, 5], keys) == {1: 1, 2: 1, 3: 3, 4: 4, 5: 5}


def test_eased_events():
    """What every chart starts as BGM at the same time, from the track on, is the stream's; a note's sound counts."""
    a = [(0, 7, 0, 9), (100, 7, 0, 1), (200, 7, 0, 2), (300, 7, 0, 3), (300, 2, 0, 2), (400, 0, 0, 0)]
    b = [(0, 7, 0, 9), (100, 7, 0, 1), (200, 7, 0, 2), (300, 2, 0, 3), (300, 0, 0, 0)]
    assert C.eased_events({0: a, 1: b}, 1) == {(200, 2)}


def test_a_track_started_twice_is_none(monkeypatch):
    """The game starts the stream at each event of its track: a second one would hang it."""
    import keysound_bank as KB
    monkeypatch.setattr(KB, 'stereo', lambda wav: (44100, [wav]))
    chart = [(0, 7, 0, 1), (500, 7, 0, 1), (0, 7, 0, 2)]
    assert C.backing_track({0: chart, 1: chart}, [{'wav': b'longest'}, {'wav': b'long'}]) == 2


def test_a_track_that_a_chart_starts_at_another_time(monkeypatch):
    """Blue Rain: LEGGENDARIA starts its music a frame before the other charts."""
    import keysound_bank as KB
    monkeypatch.setattr(KB, 'stereo', lambda wav: (44100, __import__('numpy').zeros((2, len(wav)), 'int16')))
    keys = [{'wav': b'longest'}, {'wav': b'long'}]
    chart = lambda at: [(at, 7, 0, 1), (at + 200, 7, 0, 2), (at + 600, 7, 0, 2)]
    charts = {0: chart(1684), 4: chart(1667)}
    assert C.backing_track(charts, keys) == 1
    monkeypatch.setattr(C, 'load_song', lambda source, variants='': (charts, keys, '15004'))
    stream = {'streams': {'stream.bin': {'sound': 1}}}
    assert C.track_missed({'voices': {'SPN': 9}}, '') and not C.track_missed({'voices': {'SPN': 9}, **stream}, '')
    assert C.track_missed({'voices': {'SPN': 21}, **stream}, '') and not C.track_missed({'voices': {'SPN': 21}, 'eased': {}, **stream}, '')


def test_music_the_console_cannot_hold():
    """B4U: 39 s in two channels is what the sound chip's memory takes; a longer sound of the bank is never heard."""
    frames = {1: 124 * 44100, 2: 30 * 44100}
    keys = [{'wav': b'a'}, {'wav': b'b'}]
    unheard = lambda track, v: C.unheard_music({0: [(7, 7, 0, v)]}, lambda slot: keys, lambda slot: track, {'SPH': '0'}, {0: 'SPH'}, {'0': keys}, {'0': track},
                                               {(id(keys), s): (n * 1000 // 44100, n) for s, n in frames.items()})
    assert unheard(None, 1) == ['SPH'] and unheard(1, 1) == [] and unheard(None, 2) == []


def test_parts_of_music_that_do_not_fit_together(monkeypatch):
    """abstract: two parts of 32 s play at once, of which the sound chip's memory takes one; its NORMAL has a keysound file of its own."""
    import keysound_bank as KB
    monkeypatch.setattr(KB, 'stereo', lambda wav: (44100, __import__('numpy').zeros((2, wav), 'int16')))
    monkeypatch.setattr(KB, 'adpcm_bytes', lambda n: n * 32 // 28)
    keys = [{'wav': n * 44100} for n in (32, 32, 34)]
    both, apart = [(0, 7, 0, 1), (9, 7, 0, 2), (50000, 7, 0, 3)], [(0, 7, 0, 1), (40000, 7, 0, 2), (80000, 7, 0, 3)]
    monkeypatch.setattr(C, 'load_keys', lambda source, code='0': keys)
    for chart, missed in ((both, True), (apart, False)):
        monkeypatch.setattr(C, 'load_song', lambda source, variants='': ({0: chart, 1: chart}, keys, '8000'))
        assert C.track_missed({'streams': {'s': {'sound': 3}}}, '', '0e00000000') is missed


def test_a_song_in_two_pieces(monkeypatch):
    """R5: the stream starts with its opening, so that its longer main part can come after it."""
    import keysound_bank as KB
    monkeypatch.setattr(KB, 'stereo', lambda wav: (44100, [range(wav)]))
    keys = [{'wav': 18 * 44100}, {'wav': 60 * 44100}, {'wav': 400}]
    chart = [(0, 7, 0, 3), (1667, 7, 0, 1), (22334, 7, 0, 2)]
    charts = {0: chart, 1: chart}
    assert C.backing_track(charts, keys) == 2 and C.opening_track(charts, keys) == (1, [1, 2])
    assert C.eased_events(charts, 1) == {(22334, 2)}


def test_a_sound_has_its_own_level_and_place():
    """Voltage: the arcade takes .375 dB for every step above 1 (bm2dx.exe 0x493d40, 0x493e30)."""
    import numpy as np
    wav = lambda ch: struct.pack('<4sI4s4sIHHIIHH4sI', b'RIFF', 36 + 200 * ch, b'WAVE', b'fmt ', 16, 1, ch, 44100, 88200 * ch, 2 * ch, 16,
                                 b'data', 200 * ch) + np.full(100 * ch, 10000, '<i2').tobytes()
    level = lambda attenuation, place=64: C.own_level({'attenuation': attenuation, 'place': place})
    assert level(1) == level(0) == (1, 1) and abs(level(17)[0] - 10 ** -.3) < 1e-9 and level(17)[0] == level(17)[1]
    assert level(1, 96) == (.5, 1) and level(1, 32) == (1, .5) and level(1, 0) == (1, .02)
    plain = {'attenuation': 1, 'place': 64, 'wav': wav(2)}
    assert C.levelled(plain) is plain
    for channels in (1, 2):
        rate, pcm = C.A.pcm(C.levelled({'attenuation': 17, 'place': 96, 'wav': wav(channels)})['wav'])
        assert rate == 44100 and pcm.shape == (2, 100) and set(pcm[0]) == {2506} and set(pcm[1]) == {5012}


def test_misplaced_streams():
    ok = {'banks': {'keys.bank': {'files': ['0']}}, 'streams': {'stream.bin': {'sound': 1}}}
    assert not C.misplaced(ok)
    assert C.misplaced({**ok, 'streams': {'stream.bin': {'sound': 668}}}) and C.misplaced({**ok, 'streams': {}})
    assert C.misplaced({**ok, 'banks': {'keys.bank': {'files': ['0', '1']}}})
