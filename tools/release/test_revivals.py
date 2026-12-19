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
        songs = [('distorted', 'distorted_85', 'distorted', 85, record('QUELL', (490, 926, 1646))),
                 ('10th_style', 'tenth_8', 'tenth', 8, record('SHOOTING STAR', (651, 855, 1146))),
                 ('empress', 'id_98', 'id', 98, None)]
        (m / '.megamix').mkdir()
        (m / '.megamix' / 'installed.json').write_text(json.dumps({'packages': {'id': {'songs': [
            {'style': st, 'dir': d, 'source': src, 'sid': sid} for st, d, src, sid, _ in songs]}}}), encoding='utf-8')
        for st, d, _, _, rec in songs:
            (m / 'songs' / st / d).mkdir(parents=True)
            if rec:
                (m / 'songs' / st / d / 'record.bin').write_bytes(rec)
        exe = bytearray(R.EXE_TABLE + 100 * R.SONG_RECORD)
        exe[R.EXE_TABLE + 98 * R.SONG_RECORD:R.EXE_TABLE + 99 * R.SONG_RECORD] = record('DOMINION', (635, 1194, 1636))
        (m / 'EMPRESS').mkdir()
        (m / R.EXE).write_bytes(bytes(exe))
        catalog = m / 'catalog.json'
        catalog.write_text(json.dumps({'sources': [
            {'source': 'distorted', 'sid': 85, 'name': 'quell～the seventh slave～'},
            {'source': 'tenth', 'sid': 8, 'name': 'SHOOTING STAR'},
            {'source': 'id', 'sid': 98, 'name': 'DOMINION'}]}, ensure_ascii=False), encoding='utf-8')
        self.catalog, R.CATALOG = R.CATALOG, catalog

    def tearDown(self):
        R.CATALOG = self.catalog
        self.tmp.cleanup()

    def test_a_revival_shares_the_title_and_a_chart(self):
        arcade = [('sirius', 'quell', ('quell～the seventh slave～', 'quell-the seventh slave-'), record('Q', (490, 926, 1700))),
                  ('sirius', 'dominion', ('DOMINION', 'DOMINION'), record('D', (635, 1194, 1636))),
                  ('sparkle_shower', 'shooting_star', ('Shooting Star', 'Shooting Star'), record('S', (700, 900, 1200))),
                  ('zinrai', 'other', ('Other', 'Other'), record('O', (490, 926, 1646)))]
        self.assertEqual(R.find(self.m, arcade), [('sirius/dominion', 'empress/id_98'),
                                                  ('sirius/quell', 'distorted/distorted_85')])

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
        self.assertEqual([r['dir'] for r in MM.indexed_songs(state, MM.revived_hidden(self.m))], ['tenth_8', 'id_98'])


if __name__ == '__main__':
    unittest.main()
