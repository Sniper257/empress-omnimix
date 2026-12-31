import struct
import unittest

import numpy as np

import older_titles as O


def bars(*widths):
    """A title of upright bars, as light."""
    out = np.zeros((14, sum(widths) + 3 * len(widths)))
    x = 0
    for w in widths:
        out[1:13, x:x + w] = 255
        x += w + 3
    return out


class Matching(unittest.TestCase):
    found = {'elisha': O.shape(bars(3, 9, 3, 12, 4)), 'dominion': O.shape(bars(12, 3, 3, 20, 3, 3)), 'smile': O.shape(bars(5, 5, 20))}

    def test_a_title_is_known_by_its_shape(self):
        songs = {1: O.shape(bars(3, 9, 3, 12, 4)), 2: O.shape(bars(12, 3, 3, 20, 3, 3))}
        self.assertEqual(O.matched(songs, {1: 'Something', 2: 'Else'}, self.found), {1: 'elisha', 2: 'dominion'})

    def test_one_that_the_arcade_has_not_is_left(self):
        self.assertEqual(O.matched({1: O.shape(bars(1, 1, 1, 1, 30, 1, 1))}, {1: 'Kid-R'}, self.found), {})

    def test_a_picture_is_one_songs(self):
        both = {1: O.shape(bars(5, 5, 20)), 2: O.shape(bars(5, 5, 20))}
        self.assertEqual(len(O.matched(both, {1: 'smile', 2: 'smile (long)'}, self.found)), 1)

    def test_the_very_name_is_enough_if_it_is_long(self):
        other = O.shape(bars(1, 1, 1, 1, 30, 1, 1))
        self.assertEqual(O.matched({1: other, 2: other}, {1: 'Dominion', 2: 'smile'}, self.found), {1: 'dominion'})

    def test_names(self):
        self.assertGreater(O.called('scripted_a_mix', 'Scripted Connection=> A mix'), O.called('scripted_n_mix', 'Scripted Connection=> A mix'))
        self.assertGreater(O.called('voltag', 'Voltage (feat.Hidemaru)'), .9)
        self.assertEqual(O.called('mei', ''), 0)

    def test_genres_and_artists_are_many_songs(self):
        own = O.shape(bars(3, 9, 3, 12, 4))
        self.assertEqual(O.same(own, self.found), 'elisha')
        self.assertIsNone(O.same(O.shape(bars(1, 1, 1, 1, 30, 1, 1)), self.found))
        self.assertIsNone(O.same(None, self.found))

    def test_a_card_called_a_little_differently(self):
        cards = {'elisha': 1, 'beach_side_bunny': 2}
        self.assertEqual(O.card('elisha', 'Elisha', cards), 1)
        self.assertEqual(O.card('syakunetu_side_bunny', 'Shakunetsu Beach Side Bunny', cards), 2)
        self.assertIsNone(O.card('kid', 'KID-R', cards))


class Files(unittest.TestCase):
    def test_the_light_of_a_sprite(self):
        data = b'SPR1' + struct.pack('<HHHBB', 2, 2, 0, 0, 0) + bytes((0, 1, 2, 0))
        self.assertEqual(O.drawn(data, [(9, 9, 9), (5, 200, 3), (7, 8, 90)]).tolist(), [[0, 200], [90, 0]])

    def test_only_hard_edges_are_kept(self):
        from PIL import Image
        hard = Image.new('RGBA', (4, 4), (0, 0, 0, 0))
        hard.paste((255, 255, 255, 255), (1, 1, 3, 3))
        soft = hard.copy()
        soft.putpixel((0, 1), (0, 0, 0, 90))
        self.assertTrue(O.crisp(hard))
        self.assertFalse(O.crisp(soft))

    def test_the_folder(self):
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as d:
            sys = Path(d) / 'contents' / 'data' / 'graph_data' / 'sys'
            sys.mkdir(parents=True)
            self.assertIsNone(O.folder([d]))
            (sys / 'mdata.bin').write_bytes(b'something else')
            self.assertIsNone(O.folder([d]))
            (sys / 'mdata.bin').write_bytes(b'TXP2')
            self.assertEqual(O.folder([d]), Path(d) / 'contents' / 'data')

    def test_the_newest_arcade_has_the_titles(self):
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as d:
            files = [Path(d) / arcade / 'contents' / 'data' / file for arcade, file in (('ra', O.RESORT), ('lincle', Path('graphic') / 'mdata.bin'))]
            self.assertIsNone(O.titles([]))
            for file, last in zip(files, (18, 19)):
                file.parent.mkdir(parents=True)
                file.write_bytes(b'TXP2')
                self.assertEqual(O.titles([Path(d) / 'ra', Path(d) / 'lincle']), (file, last))
            self.assertIsNone(O.folder([Path(d) / 'lincle']))


if __name__ == '__main__':
    unittest.main()
