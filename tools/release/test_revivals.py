import json
import struct
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import megamix as MM  # noqa: E402
import revivals as R  # noqa: E402


def record(title, counts):
    data = bytearray(R.SONG_RECORD)
    data[:len(title)] = title.encode('latin-1')
    struct.pack_into('<%dh' % len(counts), data, R.COUNTS[0], *counts)
    return bytes(data)


class Revivals(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.m = m = Path(self.tmp.name)
        songs = [('distorted', 'distorted_85', 'distorted', 85, 'QUELL -THE SEVENTH SLAVE-', record('Q', (490, 926, 1646))),
                 ('10th_style', 'tenth_8', 'tenth', 8, 'SHOOTING STAR', record('S', (651, 855, 1146))),
                 ('gold', 'gold_85', 'gold', 85, 'GOLDEN', record('G', (559, 1072, 1765))),
                 ('dj_troopers', 'djt_78', 'djt', 78, 'KODO', record('K', (1, 2, 3, 4, 5, 6))),
                 ('empress', 'id_98', 'id', 98, 'DOMINION', None)]
        (m / '.megamix').mkdir()
        (m / '.megamix' / 'installed.json').write_text(json.dumps({'packages': {'id': {'songs': [
            {'style': st, 'dir': d, 'source': src, 'sid': sid} for st, d, src, sid, _, _ in songs]}}}), encoding='utf-8')
        for st, d, src, sid, name, rec in songs:
            (m / 'songs' / st / d).mkdir(parents=True)
            (m / 'songs' / st / d / 'song.txt').write_text('name %s\n%s %d\n' % (name, src, sid), encoding='utf-8')
            if rec:
                (m / 'songs' / st / d / 'record.bin').write_bytes(rec)
        exe = bytearray(R.EXE_TABLE + 100 * R.SONG_RECORD)
        exe[R.EXE_TABLE + 98 * R.SONG_RECORD:R.EXE_TABLE + 99 * R.SONG_RECORD] = record('DOMINION', (635, 1194, 1636))
        (m / 'EMPRESS').mkdir()
        (m / R.EXE).write_bytes(bytes(exe))
        self.work = m / 'work'

    def tearDown(self):
        self.tmp.cleanup()

    def test_a_revival_shares_the_name_or_its_start_and_charts(self):
        arcade = [('sirius', 'quell', ('quell～the seventh slave～', 'QUELL -THE SEVENTH SLAVE-'), record('Q', (490, 926, 1700))),
                  ('sirius', 'dominion', ('DOMINION', 'DOMINION'), record('D', (635, 1194, 1636))),
                  ('sirius', 'golden_cross', ('GOLDEN CROSS', 'GOLDEN CROSS'), record('G', (559, 1072, 1))),
                  ('lincle', 'sketchbook', ('子供の落書き帳', "Children's Sketchbook"), record('C', (1, 2, 3, 4, 5, 6))),
                  ('sparkle_shower', 'shooting_star', ('Shooting Star', 'Shooting Star'), record('S', (700, 900, 1200))),
                  ('zinrai', 'other', ('Other', 'Other'), record('O', (490, 926, 1646))),
                  ('zinrai', 'golden_age', ('GOLDEN AGE', 'GOLDEN AGE'), record('A', (559, 9, 9)))]
        self.assertEqual(R.find(self.m, arcade, self.work), [
            ('lincle/sketchbook', 'dj_troopers/djt_78'), ('sirius/dominion', 'empress/id_98'),
            ('sirius/golden_cross', 'gold/gold_85'), ('sirius/quell', 'distorted/distorted_85')])

    def test_the_index_is_built_once_and_again_when_the_install_changes(self):
        first = R.index(self.m, self.work)
        self.assertTrue((self.work / R.INDEX).is_file())
        (self.m / 'songs' / 'gold' / 'gold_85' / 'song.txt').write_text('name CHANGED\ngold 85\n', encoding='utf-8')
        self.assertEqual(R.index(self.m, self.work), first)                  # kept: the install did not change
        state = self.m / '.megamix' / 'installed.json'
        state.write_text(state.read_text(encoding='utf-8') + ' ', encoding='utf-8')
        self.assertIn(('gold/gold_85', 'changed', (559, 1072, 1765) + (0,) * 19), R.index(self.m, self.work))

    def test_the_choice_hides_the_console_songs_from_the_lists(self):
        pairs = [('sirius/quell', 'distorted/distorted_85')]
        R.write(self.m, pairs, 'console')
        self.assertEqual(R.read(self.m), ('console', pairs))
        self.assertEqual((R.hidden(self.m), MM.revived_hidden(self.m)), (set(), frozenset()))
        R.write(self.m, pairs, 'arcade')
        self.assertEqual(R.hidden(self.m), {('distorted', 'distorted_85')})
        self.assertEqual(MM.revived_hidden(self.m), frozenset({('distorted', 'distorted_85')}))
        state = json.loads((self.m / '.megamix' / 'installed.json').read_text(encoding='utf-8'))
        state['packages']['id']['selection'] = None
        self.assertEqual([r['dir'] for r in MM.indexed_songs(state, MM.revived_hidden(self.m))], ['tenth_8', 'gold_85', 'djt_78', 'id_98'])


if __name__ == '__main__':
    unittest.main()
