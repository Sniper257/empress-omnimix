import struct
import sys
import tempfile
import unittest
import wave
from io import BytesIO
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import older_sounds as O  # noqa: E402
import select_music as M  # noqa: E402
import spu_adpcm as S  # noqa: E402


def sd9(samples, rate=44100):
    raw = BytesIO()
    with wave.open(raw, 'wb') as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(b''.join(struct.pack('<hh', s, -s) for s in samples))
    return b'SD9\0' + bytes(28) + raw.getvalue()


def contents(root, version=34, track='syssd_bgm_default_l3'):
    folder = Path(root, 'data', 'sound', 'system', '0')
    folder.mkdir(parents=True)
    (folder / (track + '.sd9')).write_bytes(sd9([(i * (997 + version) % 4000) - 2000 for i in range(28 * 40)]))  # each version's own
    for n, v in ((0, version), (1, version - 1)):                  # info/1: the previous version's list
        info = Path(root, 'data', 'info', str(n))
        info.mkdir(parents=True)
        (info / 'music_data.bin').write_bytes(b'IIDX' + struct.pack('<IHHI', v, 1, 1, 0) + struct.pack('<h', 0) + bytes(0x7f8))
    return Path(root)


def system_bank(decide_bytes=4000, others=(800, 1600)):
    """An EMPRESS sound bank like file 2: slot 3 (sample 1) the decide sound, a level square wave in both channels."""
    import keysound_bank as K
    sizes = [others[0], decide_bytes, others[1]]
    table = bytearray(K.TABLE)
    table[:4], table[8:10] = K.MAGIC, b'ZZ'
    for slot, sample in ((1, 0), (2, 0), (3, 1), (4, 2)):
        struct.pack_into('<BBBBiBBHB', table, slot * 16, 0x50, 116, 0x81, 1, 1000, 1, 0x7f, sample, 0x55)
    loud = S.encode([4000 if i % 40 < 20 else -4000 for i in range(28 * 60)])
    entries, body = bytearray(), bytearray()
    for n in sizes:
        frames = bytes(16) + (loud * 9)[:n - 32] + K.END_FRAME
        entries += struct.pack('<IIBBHI', len(body), n, 2, 0, K.RATE_CODES[32000], 0)
        body += frames + frames
    return bytes(table) + struct.pack('<4I', len(sizes), len(body), 1, 0) + bytes(entries) + S.disguise(bytes(body), S.BANK_DELTA)


def megamix(root):
    """MEGAMIX with EMPRESS's file table giving file 2, the system bank."""
    root.mkdir()
    (root / 'EMPRESS').mkdir()
    exe = bytearray(M.FILE_TABLE - 0x100000 + 0x80 + 12 * 56)
    bank = system_bank()
    struct.pack_into('<3I', exe, M.FILE_TABLE - 0x100000 + 0x80 + 12 * M.SYSTEM_BANK, 0x40, -(-len(bank) // 2048), len(bank))
    (root / 'EMPRESS' / 'SLPM_552.21').write_bytes(bytes(exe))
    (root / 'EMPRESS' / 'base.txt').write_text('E %d 0 %d a/00/02\n' % (M.FILE_LBA0 + 0x40, len(bank)), encoding='utf-8')
    (root / 'a' / '00').mkdir(parents=True)
    (root / 'a' / '00' / '02').write_bytes(bank)
    return root


def adpcm(seconds, end=400, points=None, channels=2):
    """A .sd9 as the older arcades keep theirs: MS ADPCM, its blocks' step 400, end in the last half second."""
    rate, block = 44100, 128 * channels
    per = block // channels * 2 - 12
    count = round(seconds * rate / per)
    blocks = b''.join(bytes(channels) + struct.pack('<h', end if i >= count - rate // 2 // per else 400) * channels +
                      bytes(4 * channels) + bytes([0x17 + i % 5]) * (block - 7 * channels) for i in range(count))
    pairs = (256, 0, 512, -256, 0, 0, 192, 64, 240, 0, 460, -208, 392, -232)
    fmt = struct.pack('<HHIIHHHHH14h', 2, channels, rate, rate * block // per, block, 4, 32, per, 7, *pairs)
    wav = b'WAVEfmt ' + struct.pack('<I', len(fmt)) + fmt + b'data' + struct.pack('<I', len(blocks)) + blocks
    wav = b'RIFF' + struct.pack('<I', len(wav)) + wav
    start, stop = points or (0, 0)
    return b'SD9\0' + struct.pack('<IIHHHHIIHH', 32, len(wav), 0x3231, 1, 0x40, 0x30, start * 4, stop * 4, bool(points), 0) + wav


def older_arcade(root, sounds, place='data/sd_data/sys_sd', slots=1280):
    """An older arcade's sys_sound.ssp: {slot: .sd9}."""
    at = O.SLOTS + 4 * slots
    places, body = [0] * slots, b''
    for slot, data in sounds.items():
        places[slot] = at + len(body)
        body += data
    ssp = Path(root, place, O.FILE)
    ssp.parent.mkdir(parents=True)
    ssp.write_bytes(O.FILE.encode().ljust(16, b'\0') + struct.pack('<2I', at, len(sounds)).ljust(O.SLOTS - 16, b'\0') +
                    struct.pack('<%dI' % slots, *places) + body)
    return Path(root)


class Older(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.d = Path(d.name)
        self.sounds = {3: adpcm(1), 40: adpcm(6), 41: adpcm(6, end=16), 42: adpcm(6, end=16, points=(4000, 90000)),
                       50: adpcm(6, channels=1)}

    def test_the_loops_are_told_from_the_jingles_and_voices(self):
        arcade = older_arcade(self.d / 'JDJ', self.sounds)
        found = O.find(self.d)
        self.assertEqual(found, ('sirius', 'SIRIUS', arcade / 'data/sd_data/sys_sd' / O.FILE))
        self.assertEqual([(t, p.stem) for t, p in O.loops(found[2])], [('syssd_bgm_menu_01', '0040'), ('syssd_bgm_menu_02', '0042')])
        self.assertEqual(O.read(found[2] / '0042.sd9'), self.sounds[42])

    def test_a_song_select_loop_comes_first_with_its_own_jingle(self):
        jingle = adpcm(2, end=16)
        arcade, m = older_arcade(self.d / 'JDJ', {**self.sounds, 61: adpcm(7), 521: jingle, 62: adpcm(8)}), megamix(self.d / 'm')
        rows = M.offered(arcade)
        self.assertEqual([(r[2], r[4]) for r in rows], [('SIRIUS select 01', True), ('SIRIUS select 02', False),
                                                        ('SIRIUS menu 01', False), ('SIRIUS menu 02', False)])
        self.assertEqual(O.read(M.decide_of(rows[0][3])), jingle)
        M.write_wanted(m, {'sirius': {'syssd_bgm_select_01'}})
        M.build_all(m, [arcade], progress=lambda *_: None)
        (_, loop, bank), = M.read_list(m, 'decide')
        self.assertEqual(loop, M.read_list(m)[0][1])
        self.assertEqual((m / bank).read_bytes(), M.jingle_bank(M.empress(m, M.SYSTEM_BANK).read_bytes(), M.decide_of(rows[0][3])))

    def test_each_arcade_is_known_by_where_it_keeps_its_sounds(self):
        self.assertEqual(O.find(older_arcade(self.d / 'a', self.sounds, slots=20000))[0], 'resort_anthem')
        self.assertEqual(O.find(older_arcade(self.d / 'b', self.sounds, 'data/sound/sys_sd', 20000))[0], 'lincle')
        self.assertIsNone(O.find(older_arcade(self.d / 'LDJ-2013090900', self.sounds, 'data/sound/sys_sd', 20000)))
        self.assertIsNone(O.find(self.d / 'nowhere'))

    def test_a_ticked_loop_is_converted_and_none_is_before(self):
        arcade, m = older_arcade(self.d / 'JDJ', self.sounds), megamix(self.d / 'm')
        rows = M.offered(arcade)
        self.assertEqual([(r[0], r[2], r[5]) for r in rows], [('sirius', 'SIRIUS menu 01', True), ('sirius', 'SIRIUS menu 02', True)])
        self.assertEqual(M.contents_of(arcade), arcade)
        M.build_all(m, [arcade], progress=lambda *_: None)
        self.assertEqual(M.read_list(m), [])
        M.write_wanted(m, {'sirius': {'syssd_bgm_menu_02'}})
        M.build_all(m, [arcade], progress=lambda *_: None)
        (_, file, name), = M.read_list(m)
        self.assertEqual(name, 'SIRIUS menu 02')
        self.assertEqual((m / file).read_bytes(), M.stream(rows[1][3]))
        self.assertEqual(M.loop_points(rows[1][3]), (4000, 90000))
        with wave.open(str(M.preview(rows[1][3], self.d / 'x.wav'))) as w:
            self.assertEqual((w.getnchannels(), w.getframerate()), (2, 44100))


class Stream(unittest.TestCase):
    def test_a_looping_stream_is_laid_out_like_the_game_menu_music(self):
        data = S.stream([[1000] * 280, [-1000] * 280], 44100, volume=0x2a, loop=0)
        h = struct.unpack_from('<12I', data, 0)
        body = S.disguise(data[0x800:], S.STREAM_DELTA, reverse=True)
        self.assertEqual((h[3], h[4], h[5], h[10]), (len(body), 0x20, len(body) - 0x20, 0x2a))
        flags = [body[i + 1] for i in range(0, len(body), 16)]
        self.assertEqual(flags[:2] + flags[2:4] + flags[-2:], [0, 0, 6, 6, 3, 3])
        self.assertEqual(set(flags[4:-2]), {2})

    def test_an_intro_plays_once_and_the_loop_starts_on_a_frame(self):
        data = S.stream([[1000] * 600, [-1000] * 600], 44100, loop=100)
        h = struct.unpack_from('<12I', data, 0)
        body = S.disguise(data[0x800:], S.STREAM_DELTA, reverse=True)
        lead = 28 + -100 % 28                                       # silence, so sample 100 starts a frame
        first = (lead + 100) // 28
        self.assertEqual((h[4], h[5]), (32 * first, len(body) - 32 * first))
        flags = [body[i + 1] for i in range(0, len(body), 16)]
        self.assertEqual(set(flags[:2 * first]), {0})
        self.assertEqual(flags[2 * first:2 * first + 2] + flags[-2:], [6, 6, 3, 3])

    def test_a_song_stream_does_not_loop(self):
        h = struct.unpack_from('<12I', S.stream([[1000] * 280], 44100), 0)
        self.assertEqual((h[4], h[5]), (0, 0))


class Limit(unittest.TestCase):
    def test_the_builder_warns_at_the_launchers_own_limit(self):
        main = (Path(__file__).parents[1] / 'offdisc/launcher/main.c').read_text(encoding='utf-8')
        self.assertIn('#define MUSIC_MAX %d ' % M.LOOPS_MAX, main)


class Build(unittest.TestCase):
    def quiet(self):
        return lambda *_: None

    def test_each_arcade_version_adds_its_select_loop_and_a_reimport_replaces_it(self):
        with tempfile.TemporaryDirectory() as d:
            mm = Path(d, 'MEGAMIX')
            mm.mkdir()
            self.assertEqual(M.build(contents(Path(d, 'c34')), mm, self.quiet()), ['ZINRAI (AC)'])
            self.assertEqual(M.build(contents(Path(d, 'c33'), 33, 'syssd_bgm_default'), mm, self.quiet()),
                             ['SPARKLE SHOWER (AC)'])
            first = M.read_list(mm)
            self.assertEqual([e[2] for e in first], ['ZINRAI (AC)', 'SPARKLE SHOWER (AC)'])
            self.assertTrue(all((mm / e[1]).is_file() and e[1].startswith('music/') for e in first))
            (Path(d, 'c34') / 'data/sound/system/0/syssd_bgm_default_l3.sd9').write_bytes(sd9([500] * 28 * 40))
            M.build(Path(d, 'c34'), mm, self.quiet())                   # a new version of the same arcade's music
            again = M.read_list(mm)
            self.assertEqual([e[2] for e in again], ['SPARKLE SHOWER (AC)', 'ZINRAI (AC)'])
            self.assertFalse((mm / first[0][1]).exists())
            self.assertEqual(sorted(str(p.relative_to(mm)).replace('\\', '/') for p in mm.rglob('*.bin')),
                             sorted(e[1] for e in again))

    def test_the_picker_chooses_any_menu_loop_and_unticked_ones_go(self):
        with tempfile.TemporaryDirectory() as d:
            mm, c = megamix(Path(d, 'MEGAMIX')), contents(Path(d, 'c34'))
            folder = c / 'data/sound/system/0'
            for t in ('syssd_bgm_season', 'syssd_bgm_season_decide', 'syssd_bgm_arena_decide_bpl', 'syssd_bgm_default_l2'):
                (folder / (t + '.sd9')).write_bytes(sd9([300] * 28 * 40))
            self.assertEqual([t for t, _ in M.loops(c)], ['syssd_bgm_default_l3', 'syssd_bgm_season'])
            M.write_wanted(mm, {'zinrai': {'syssd_bgm_season', 'syssd_bgm_default_l3'}})
            self.assertEqual(M.build(c, mm, self.quiet()), ['ZINRAI (AC)', 'ZINRAI season'])
            (decide,) = M.read_list(mm, 'decide')                   # season has a decide jingle, the select loop none
            self.assertEqual(decide[1], M.read_list(mm)[1][1])
            self.assertTrue(decide[2].startswith('music/zinrai/season_decide-') and (mm / decide[2]).is_file())
            import keysound_bank as K
            made = (mm / decide[2]).read_bytes()                       # the system bank, its decide sound the jingle
            self.assertLessEqual(len(made), len((mm / 'a/00/02').read_bytes()))
            self.assertEqual(sorted(K.read(made)['slots']), [1, 2, 3, 4])
            M.write_wanted(mm, {'zinrai': {'syssd_bgm_season'}})
            self.assertEqual(M.build(c, mm, self.quiet()), ['ZINRAI season'])
            self.assertEqual([e[2] for e in M.read_list(mm)], ['ZINRAI season'])
            self.assertEqual(len(list(mm.rglob('*.bin'))), 2)
            M.write_wanted(mm, {'zinrai': set()})
            self.assertEqual(M.build(c, mm, self.quiet()), [])
            self.assertEqual(M.read_list(mm), [])
            self.assertEqual(M.read_wanted(mm), {'zinrai': set()})

    def test_other_arcade_folders_give_their_loops_too(self):
        with tempfile.TemporaryDirectory() as d:
            mm = Path(d, 'MEGAMIX')
            mm.mkdir()
            main, other = contents(Path(d, 'zinrai', 'contents')), contents(Path(d, 'pinky'), 32)
            self.assertEqual(M.contents_of(Path(d, 'zinrai')), main)            # the folder above contents/ will do
            self.assertIsNone(M.contents_of(d))
            self.assertEqual([x[2] for x in M.offered(other)], ['PINKY CRUSH (AC)'])
            M.add_source(mm, other)
            M.add_source(mm, other)
            self.assertEqual(M.read_sources(mm), [other])
            M.build_all(mm, [main], self.quiet())
            self.assertEqual([e[2] for e in M.read_list(mm)], ['ZINRAI (AC)', 'PINKY CRUSH (AC)'])
            M.build_all(mm, [other], self.quiet())                                # each version once
            self.assertEqual(len(M.read_list(mm)), 2)

    def test_an_sd9_loop_point_keeps_its_intro(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d, 'x.sd9')
            data = bytearray(sd9([100] * 28 * 40))
            struct.pack_into('<IIH', data, 0x14, 4 * 300, 4 * 1000, 1)
            p.write_bytes(bytes(data))
            self.assertEqual(M.loop_points(p), (300, 1000))
            h = struct.unpack_from('<12I', M.stream(p), 0)
            self.assertEqual(h[4], 32 * ((28 + -300 % 28 + 300) // 28))
            data[0x1c] = 0
            p.write_bytes(bytes(data))
            self.assertEqual(M.loop_points(p), (0, None))

    def test_a_jingle_takes_the_decide_sound_in_the_room_of_its_own(self):
        import keysound_bank as K
        bank = system_bank(decide_bytes=4000)
        native = K.read(bank)
        with tempfile.TemporaryDirectory() as d:
            short, long_ = Path(d, 'short.sd9'), Path(d, 'long.sd9')
            short.write_bytes(sd9([(i * 37 % 200 - 100) * 10 for i in range(3000)], 32000))
            long_.write_bytes(sd9([(i * 37 % 200 - 100) * 10 for i in range(20000)], 32000))
            for f, rate in ((short, 32000), (long_, 24000)):
                out = M.jingle_bank(bank, f)
                self.assertLessEqual(len(out), len(bank))
                got = K.read(out)
                three = got['slots'][3]
                sample = got['samples'][three['sample']]
                self.assertEqual((sample['rate'], sample['channels']), (rate, 2))
                self.assertLessEqual(sample['bytes'], 4000)
                self.assertEqual({n: s for n, s in got['slots'].items() if n != 3}.keys(), {1, 2, 4})
                self.assertEqual(got['samples'][got['slots'][4]['sample']]['frames'],
                                 native['samples'][native['slots'][4]['sample']]['frames'])
                rms = lambda fr: (sum(v * v for v in S.decode(fr)) / max(1, len(S.decode(fr)))) ** 0.5
                own = rms(native['samples'][1]['frames'][0])
                self.assertAlmostEqual(rms(sample['frames'][0]) / own, 1, delta=0.35)   # as loud as EMPRESS's

    def test_a_loop_is_whole_and_repeats(self):
        import keysound_bank as K
        import numpy as np
        bank = bytearray(system_bank(decide_bytes=8000))
        frames = K.read(bytes(bank))['samples'][0]['frames']
        body = len(bank) - sum(2 * n for n in (800, 8000, 1600))
        for side in range(len(frames)):                         # sample 0 repeats
            bank[body + 800 * (side + 1) - 15] = S.FLAG_REPEAT | S.FLAG_END
        wave_ = [round(6000 * np.sin(i * 2 * np.pi * 40 / 8820)) for i in range(8820)]
        with tempfile.TemporaryDirectory() as d:
            loop, short = Path(d, 'loop.sd9'), Path(d, 'short.sd9')
            loop.write_bytes(sd9(wave_))
            short.write_bytes(sd9([(i * 37 % 200 - 100) * 10 for i in range(500)], 32000))
            got = K.read(M.with_sounds(bytes(bank), {1: loop, 3: short}))
        row = got['slots'][1]
        sample = got['samples'][row['sample']]
        flags = [f[1::16] for f in sample['frames']]
        count = round(8820 * 32000 / 44100 / 28)
        self.assertEqual((row['ms'], sample['rate'], len(flags)), (0, 32000, 2))
        self.assertEqual(flags[0], bytes((0, 6)) + b'\2' * (count - 2) + b'\3')
        body = sample['frames'][0][16:]
        twice = S.decode(body * 2)
        self.assertEqual(list(twice[:len(twice) // 2]), list(twice[len(twice) // 2:]))
        steps = np.abs(np.diff(np.asarray(twice, float)))
        self.assertLess(steps[len(twice) // 2 - 1], steps.max() * 1.05)

    def test_one_that_ends_where_empress_s_repeats(self):
        import keysound_bank as K
        import sirius_sounds
        bank = bytearray(system_bank(decide_bytes=8000))
        frames = K.read(bytes(bank))['samples'][0]['frames']
        body = len(bank) - sum(2 * n for n in (800, 8000, 1600))
        for side in range(len(frames)):
            bank[body + 800 * (side + 1) - 15] = S.FLAG_REPEAT | S.FLAG_END
        with tempfile.TemporaryDirectory() as d:
            gate = Path(d, 'gate.sd9')
            gate.write_bytes(sd9([(i * 37 % 200 - 100) * 10 for i in range(1300)], 32000))
            got = K.read(M.with_sounds(bytes(bank), {1: gate}, most=len(bank) + 2000, once=(1,)))
        row = got['slots'][1]
        sample = got['samples'][row['sample']]
        self.assertEqual(row['ms'], round(1300 * 1000 / 32000))
        self.assertFalse([f for side in sample['frames'] for f in side[1:-16:16] if f & (S.FLAG_REPEAT | S.FLAG_START)])
        self.assertEqual(sirius_sounds.ONCE, {2: (6,)})                # PARALLEL ROTATION's gate

    def test_a_look_keeps_its_sounds_and_has_the_jingle(self):
        import keysound_bank as K
        with tempfile.TemporaryDirectory() as d:
            m = megamix(Path(d, 'm'))
            own = M.empress(m, M.SYSTEM_BANK).read_bytes()
            short, look = Path(d, 'short.sd9'), Path(d, 'look.sd9')
            short.write_bytes(sd9([(i * 37 % 200 - 100) * 10 for i in range(3000)], 32000))
            look.write_bytes(sd9([(i * 53 % 200 - 100) * 10 for i in range(500)], 32000))
            bank = M.with_sounds(own, {3: look, 4: look})
            menus, music = m / 'skins/menus/sirius', m / 'music'
            menus.mkdir(parents=True)
            music.mkdir(exist_ok=True)
            (menus / '2.snd').write_bytes(bank)
            (music / 'j.bin').write_bytes(M.jingle_bank(own, short))
            (music / 'music.txt').write_text('select music/a.bin A\ndecide music/a.bin music/j.bin\n')
            for _ in range(2):                                      # again: nothing added
                M.look_banks(m)
            (row,) = M.read_list(m, 'decide/sirius')
            self.assertEqual((row[1], len(M.read_list(m, 'decide')), len(list((music / 'looks').iterdir()))), ('music/a.bin', 1, 1))
            got, looks, jingle = K.read((m / row[2]).read_bytes()), K.read(bank), K.read((music / 'j.bin').read_bytes())
            frames = lambda b, n: b['samples'][b['slots'][n]['sample']]['frames']
            self.assertEqual((frames(got, 3), frames(got, 4)), (frames(jingle, 3), frames(looks, 4)))
            self.assertEqual(got['slots'][3]['ms'], jingle['slots'][3]['ms'])
            (menus / '2.snd').unlink()                              # the look gone: its copies too
            M.look_banks(m)
            self.assertEqual((M.read_list(m, 'decide/sirius'), list((music / 'looks').iterdir())), ([], []))

    def test_a_decide_jingle_is_found_by_either_name(self):
        with tempfile.TemporaryDirectory() as d:
            for n in ('syssd_bgm_arena_bpl_season3', 'syssd_bgm_arena_decide_bpl_season3', 'syssd_bgm_season',
                      'syssd_bgm_season_decide', 'syssd_bgm_opening', 'syssd_bgm_default_l3', 'syssd_music_decide_se'):
                Path(d, n + '.sd9').write_bytes(b'')
            self.assertEqual(M.decide_of(Path(d, 'syssd_bgm_arena_bpl_season3.sd9')).stem, 'syssd_bgm_arena_decide_bpl_season3')
            self.assertEqual(M.decide_of(Path(d, 'syssd_bgm_season.sd9')).stem, 'syssd_bgm_season_decide')
            self.assertIsNone(M.decide_of(Path(d, 'syssd_bgm_opening.sd9')))
            self.assertEqual(M.decide_of(Path(d, 'syssd_bgm_default_l3.sd9')).stem, 'syssd_music_decide_se')

    def test_names_fit_the_launcher_and_stay_apart(self):
        tracks = ['syssd_bgm_default_l3', 'syssd_bgm_event1_booth_select', 'syssd_bgm_event1_booth_select_main',
                  'syssd_bgm_bpls3_leisureland']
        named = M.labels('SPARKLE SHOWER', tracks)
        self.assertEqual(named['syssd_bgm_default_l3'], 'SPARKLE SHOWER (AC)')
        self.assertEqual(len(set(named.values())), len(tracks))
        self.assertTrue(all(len(n) <= M.NAME_MAX for n in named.values()))

    def test_no_select_music_is_no_choice(self):
        with tempfile.TemporaryDirectory() as d:
            c = contents(Path(d, 'c'))
            (c / 'data' / 'sound' / 'system' / '0' / 'syssd_bgm_default_l3.sd9').unlink()
            self.assertEqual(M.build(c, Path(d), self.quiet()), [])
            self.assertFalse(Path(d, 'music').exists())


if __name__ == '__main__':
    unittest.main()


def test_the_newest_versions_menu_sounds_are_used():
    import struct
    import tempfile
    import arcade_import
    with tempfile.TemporaryDirectory() as d:
        for n, version in ((0, 32), (1, 33)):
            (Path(d) / 'data' / 'sound' / 'system' / str(n)).mkdir(parents=True)
            (Path(d) / 'data' / 'info' / str(n)).mkdir(parents=True)
            (Path(d) / 'data' / 'info' / str(n) / 'music_data.bin').write_bytes(b'IIDX' + struct.pack('<I', version))
        assert [p.name for p in arcade_import.system_folders(d)] == ['1', '0']     # SPARKLE SHOWER beside PINKY CRUSH
        assert M.folder_of(d).name == '1'


def test_an_older_versions_differing_loops_come_beneath_unticked():
    import struct
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        for n, version, loops in ((0, 32, {'syssd_bgm_default_l3': b'old', 'syssd_bgm_season': b'same', 'syssd_bgm_bpls3': b'x',
                                           'syssd_bgm_result': b'x', 'syssd_bgm_arena': b'new'}),
                                  (1, 33, {'syssd_bgm_default_l3': b'new', 'syssd_bgm_season': b'same',
                                           'syssd_bgm_cardout': b'new'})):
            system = Path(d) / 'data' / 'sound' / 'system' / str(n)
            system.mkdir(parents=True)
            for name, data in loops.items():
                (system / (name + '.sd9')).write_bytes(data)
            (Path(d) / 'data' / 'info' / str(n)).mkdir(parents=True)
            (Path(d) / 'data' / 'info' / str(n) / 'music_data.bin').write_bytes(b'IIDX' + struct.pack('<I', version))
        style, M.style = M.style, lambda c: ('sparkle_shower', 'SPARKLE SHOWER')
        try:
            rows, parts = M.offered(d), M.parts(d)
        finally:
            M.style = style
        assert [(r[0], r[1], r[5]) for r in rows] == [
            ('sparkle_shower', 'syssd_bgm_default_l3', False), ('sparkle_shower', 'syssd_bgm_season', False),
            ('pinky_crush', 'syssd_bgm_default_l3', True), ('pinky_crush', 'syssd_bgm_bpls3', True)]
        assert M.chosen('pinky_crush', parts[1][2], d, newest=False) == []
        assert M.chosen('sparkle_shower', parts[0][2], d) == ['syssd_bgm_default_l3']


def test_a_loop_stays_with_the_newest_version_across_arcade_folders():
    with tempfile.TemporaryDirectory() as d:
        def sd9(name, data):
            (Path(d) / name).write_bytes(data)
            return Path(d) / name
        zinrai = ('zinrai', 'ZINRAI', [('syssd_bgm_default_l3', sd9('z', b'zinrai')), ('syssd_bgm_bpl', sd9('b1', b'bpl'))])
        sparkle = ('sparkle_shower', 'SPARKLE SHOWER', [('syssd_bgm_default_l3', sd9('s', b'sparkle')),
                                                        ('syssd_bgm_bpl', sd9('b2', b'bpl'))])
        merged = M.merge([[sparkle], [zinrai]])
        assert [(p[0], [t for t, _ in p[2]], p[-1]) for p in merged] == [
            ('sparkle_shower', ['syssd_bgm_default_l3'], True), ('zinrai', ['syssd_bgm_default_l3', 'syssd_bgm_bpl'], True)]
