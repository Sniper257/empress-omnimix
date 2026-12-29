import unittest

import sirius_levels as L


class Levels(unittest.TestCase):
    def test_the_table_reads(self):
        table = L.table()
        self.assertEqual(table[17016, 'SPN'], (6, True))                # Almagest: rated 7 with new notes in Resort Anthem
        self.assertEqual(table[17000, 'SPB'], (3, False))
        self.assertTrue(all(1 <= level <= 12 and name in ('SPB', 'SPN', 'SPH', 'SPA', 'DPN', 'DPH', 'DPA') for (_, name), (level, _) in table.items()))

    def test_a_level_goes_back_with_its_chart(self):
        table = L.table('7 SPN 5\n7 SPA 9 *\n7 SPB 2\n8 SPH 4 *  # a note\n')
        songs = [{'id': 7, 'levels': {'SPB': 0, 'SPN': 6, 'SPH': 8, 'SPA': 10}}, {'id': 8, 'levels': {'SPH': 5}}, {'id': 9, 'levels': {'SPN': 3}}]
        said = []
        self.assertEqual(L.applied(songs, {8: {'SPH'}}, said.append, table), 2)
        self.assertEqual([s['levels'] for s in songs], [{'SPB': 0, 'SPN': 5, 'SPH': 8, 'SPA': 10}, {'SPH': 4}, {'SPN': 3}])
        self.assertEqual(len(said), 1)
        self.assertEqual(L.applied(songs, {7: {'SPA'}}, said.append, table), 1)
        self.assertEqual(songs[0]['levels']['SPA'], 9)


if __name__ == '__main__':
    unittest.main()
