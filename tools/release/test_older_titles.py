import struct
import unittest
from pathlib import Path
from unittest import mock

import numpy as np

import home_games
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

    def test_a_picture_under_another_songs_name_is_not_taken(self):
        """V2 had the title of G2, which was not installed."""
        found = {'g2': O.shape(bars(5, 9, 3)), 'v2': O.shape(bars(1, 1, 30)), 'smile': O.shape(bars(5, 5, 20))}
        own = {1: O.shape(bars(5, 9, 3))}
        self.assertEqual(O.matched(own, {1: 'V2'}, found), {1: 'g2'})
        self.assertEqual(O.matched(own, {1: 'V2'}, found, ['G2', 'V2', 'smile']), {1: 'v2'})
        self.assertEqual(O.matched(own, {1: 'V2'}, {'g2': found['g2'], 'smile': found['smile']}, ['G2', 'V2']), {})

    def test_names(self):
        self.assertGreater(O.called('scripted_a_mix', 'Scripted Connection=> A mix'), O.called('scripted_n_mix', 'Scripted Connection=> A mix'))
        self.assertGreater(O.called('voltag', 'Voltage (feat.Hidemaru)'), .9)
        self.assertEqual(O.called('mei', ''), 0)

    def test_what_is_left_is_known_by_its_name(self):
        """Resort Anthem's own KAGENUI and ten of older arcades were drawn: a subtitle in small letters is not like ours."""
        other, left = O.shape(bars(1, 1, 1, 1, 30, 1, 1)), O.shape(bars(5, 5, 20))
        titles = {1: 'KAGENUI', 2: 'LOVE WILL ...', 3: "I Was The One (80's EUROBEAT STYLE)", 4: 'RISLIM -Remix-', 5: 'CURU CURU LOVE', 6: 'LOVE AGAIN TONIGHT'}
        names = ['kagenui_ver_benibotan', 'lowill', 'iwto80', 'rismix', 'kurukuru', 'lat']
        found = dict.fromkeys(names + ['rislim', 'love_shine'], left)
        self.assertEqual(O.matched(dict.fromkeys(titles, other), titles, found, ['RISLIM', 'LOVE SHINE', *titles.values()]), dict(zip(titles, names)))

    def test_a_name_that_two_songs_could_have_is_nobodys(self):
        other, left = O.shape(bars(1, 1, 1, 1, 30, 1, 1)), O.shape(bars(5, 5, 20))
        self.assertEqual(O.matched({1: other}, {1: 'spiral galaxy'}, {'spiral_galaxy_led': left, 'smile': left}, ['spiral galaxy', 'spiral galaxy -L.E.D. STYLE-']), {})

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

    def test_a_soft_edge_becomes_a_hard_one(self):
        from PIL import Image
        hard = Image.new('RGBA', (5, 5), (0, 0, 0, 0))
        hard.paste((0, 0, 0, 255), (0, 0, 5, 5))
        hard.putpixel((2, 2), (255, 255, 255, 255))
        self.assertIs(O.edged(hard, 80), hard)
        soft = Image.new('RGBA', (5, 5), (0, 0, 0, 0))
        soft.putpixel((2, 4), (200, 200, 200, 255))                         # the end of a tail, its edge cut off
        soft.putpixel((4, 0), (0, 0, 0, 200))                               # a dot of a see-through edge
        out = O.edged(soft, 80)
        self.assertEqual(out.size, (5, 6))
        self.assertEqual([[out.getpixel((x, y))[3] for x in range(5)] for y in range(6)], [[0] * 5] * 3 + [[0, 255, 255, 255, 0]] * 3)
        self.assertEqual(out.getpixel((2, 4)), (200, 200, 200, 255))

    def test_the_arcades_other_colours(self):
        from PIL import Image
        colour = lambda *c: O.coloured(Image.new('RGBA', (20, 10), (*c, 255)))
        self.assertEqual([colour(226, 120, 126), colour(249, 209, 102), colour(70, 210, 212), colour(200, 200, 200)], ['red', 'gold', None, None])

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

    def test_whose_large_titles_are_the_arcades_as_they_are(self):
        root = Path('/r')
        songs = {root / 'songs' / 'x' / str(n): n for n in (5001, 17003, 18004, 19001)}
        of = {f: ({kind: {f.name: f.name} for kind in ('title', 'wheel')}, {}, {}, f.name) for f in songs}
        with mock.patch('title_colours.uncoloured', lambda *_: b'grey'):
            took = {home and home.key: sorted(songs[f] for f in O.as_they_are(home, root, of, songs, {})[1]) for home in (None, *home_games.HOMES)}
            self.assertEqual(O.as_they_are(None, root, of, songs, {})[0], {})            # the wheel keeps its colours by style
        self.assertEqual(took, {None: [5001, 18004, 19001], 'sirius': [18004, 19001], 'resort_anthem': [5001, 17003, 18004, 19001], 'lincle': [5001, 17003, 18004, 19001]})

    def test_unchanged_songs_are_left_alone(self):
        import tempfile
        from pathlib import Path
        from unittest import mock
        import title_colours as TC
        with tempfile.TemporaryDirectory() as d:
            root, work, arcade = (Path(d) / n for n in ('m', 'work', 'arcade'))
            title, drawn = root / 'songs/a/x/wheel.spr', work / 'songs/a/x/wheel.spr'
            for f in (title, drawn, arcade / 'mdata.bin', root / TC.SEEN):
                f.parent.mkdir(parents=True, exist_ok=True)
                f.write_bytes(b'1')
            songs = {'songs': {'17000': {'title': 'A'}}}
            with mock.patch.object(O, 'applied', return_value=1) as applied:
                def times(coloured=True):
                    O.apply((arcade / 'mdata.bin', 19), root, work, songs, progress=lambda *_: None)
                    if coloured:                                        # the cache step
                        (root / TC.SEEN).write_text(TC.fingerprint(root))
                    return applied.call_count
                self.assertEqual([times(), times(), times()], [1, 1, 1])
                title.write_bytes(b'copied again')
                self.assertEqual([times(False), times(), times()], [2, 3, 3])
                drawn.write_bytes(b'drawn anew')
                self.assertEqual([times(), times()], [4, 4])
                songs['songs']['17000']['title'] = 'B'
                (arcade / 'i_b.bin').write_bytes(b'card')
                self.assertEqual([times(), times()], [5, 5])


if __name__ == '__main__':
    unittest.main()
