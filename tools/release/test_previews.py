import sys
import tempfile
import unittest
from unittest import mock
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import previews as P  # noqa: E402
import revivals as R  # noqa: E402
import spu_adpcm as S  # noqa: E402


def stream(seconds):
    silence = [0] * int(P.RATE * seconds) + [0] * P.TAIL
    return S.stream([silence, silence], P.RATE)


class Banks(unittest.TestCase):
    def test_a_clip_lasts_until_its_sound_ends(self):
        self.assertEqual(P.frames(stream(2)), 2 * P.FPS)

    def test_clips_start_on_sectors_and_unchanged_banks_stay(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            clips = {}
            for name, seconds in (('gold/a', 1), ('gold/b', 0.25), ('red/c', 0.5)):
                clips[name] = d / name.replace('/', '_')
                clips[name].write_bytes(stream(seconds))
            sizes = {n: -(-c.stat().st_size // 2048) for n, c in clips.items()}
            P.write_banks(d / 'mm', clips)
            lines = (d / 'mm' / P.INDEX).read_text(encoding='utf-8').split('\n')
            a, b, c = sizes['gold/a'], sizes['gold/b'], sizes['red/c']
            self.assertEqual(lines[:3], ['gold/a previews/gold.bin 0 %d 60' % a, 'gold/b previews/gold.bin %d %d 15' % (a, b),
                                         'red/c previews/red.bin 0 %d 30' % c])
            gold = (d / 'mm' / 'previews' / 'gold.bin').read_bytes()
            self.assertEqual((len(gold), gold[a * 2048:a * 2048 + 4]), ((a + b) * 2048, clips['gold/b'].read_bytes()[:4]))
            before = (d / 'mm' / 'previews' / 'gold.bin').stat().st_mtime_ns
            del clips['red/c']
            P.write_banks(d / 'mm', clips)
            self.assertEqual((d / 'mm' / 'previews' / 'gold.bin').stat().st_mtime_ns, before)
            self.assertFalse((d / 'mm' / 'previews' / 'red.bin').exists())


class Resuming(unittest.TestCase):
    def test_a_run_cut_short_goes_on_where_it_was(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            sources = {n: d / ('%d.ifs' % n) for n in range(1, 4)}
            for f in sources.values():
                f.write_bytes(b'x' * 9)
            asked = []

            def clip(source):
                asked.append(source.name)
                if len(asked) == 3:
                    raise SystemExit
                return stream(1), None
            songs = {'s/%d' % n: n for n in sources}
            with mock.patch.multiple(P, safe_clip=clip, EVERY=1, arcade_songs=lambda m: songs, console_sources=lambda *a: {}), \
                    mock.patch('arcade_batch.find_sources', lambda c: sources), mock.patch('arcade_songdb.build', lambda l: {}):
                with self.assertRaises(SystemExit):
                    P.build(d, d / 'm', d / 'w', lambda s: None)
                P.build(d, d / 'm', d / 'w', lambda s: None)
            self.assertEqual(asked, ['1.ifs', '2.ifs', '3.ifs', '3.ifs'])
            self.assertEqual(len((d / 'm' / P.INDEX).read_text().splitlines()), 3)


class ArcadeSongs(unittest.TestCase):
    def test_the_arcade_id_is_found_after_the_catalog_lines(self):
        with tempfile.TemporaryDirectory() as d:
            song = Path(d) / 'songs' / 'sirius' / 'almagest'
            song.mkdir(parents=True)
            (song / 'song.txt').write_text('name Almagest\r\nrecord record.bin\r\n' +
                                           'catalog C arcade 17016 0 1 x\r\n' * 8 + 'arcade 17016\r\nF d0 4 pack.bin\r\n')
            self.assertEqual(P.arcade_songs(d), {'sirius/almagest': 17016})


class ConsoleSources(unittest.TestCase):
    def test_a_console_song_takes_the_arcade_song_its_name_and_charts_match(self):
        console = [('1st_style/first_0', '511', (83, 99, 511, 786)),           # names as R.norm leaves them
                   ('gold/gold_1', '511', (1, 2, 3)),
                   ('9th_style/ninth_5', 'thel', (559, 1072, 1765)),
                   ('red/red_1', 'x', (1, 2, 3))]
        counts = {'a': [83, 99, 511, 786], 'b': [559, 1072, 1765], 'c': [559, 9]}
        db = {'songs': {'1000': {'title': '5.1.1.', 'ascii_title': '511'},
                        '9000': {'title': 'THE LAST STRIKER', 'ascii_title': 'THE LAST STRIKER'},
                        '9001': {'title': 'THE LEGEND', 'ascii_title': 'THE LEGEND'}}}
        index, note_counts = R.index, P.note_counts
        R.index = lambda m, w: console
        P.note_counts = lambda source: counts[Path(source).name]
        try:
            with tempfile.TemporaryDirectory() as d:
                sources = {sid: Path(d, n) for sid, n in ((1000, 'a'), (9000, 'b'), (9001, 'c'))}
                for f in sources.values():
                    f.write_bytes(b'x')
                found = P.console_sources(d, d, db, sources, lambda *a: None)
        finally:
            R.index, P.note_counts = index, note_counts
        self.assertEqual(found, {'1st_style/first_0': 1000, '9th_style/ninth_5': 9000})


if __name__ == '__main__':
    unittest.main()
