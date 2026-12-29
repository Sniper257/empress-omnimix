import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import arcade_batch as B  # noqa: E402
import prepare_text_fonts as P  # noqa: E402
import text_raster as R  # noqa: E402
import wheel_titles as W  # noqa: E402


class WheelTitles(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root, self.work = Path(folder.name) / 'm', Path(folder.name) / 'w'
        self.songs = {'songs': {str(n): dict(title=t, ascii_title=a, genre='G', artist='A', entry='', version=30, levels=[])
                                for n, t, a in ((30001, 'Title', 'TITLE'), (30002, '\u9fa5', 'ASCII'))}}
        for name, lines in (('new/one', 'name One\narcade 30001\nS 12a b8 wheel.spr\n'),
                            ('new/two', 'name Two\narcade 30002\nS 12a b8 wheel.spr\n'),
                            ('new/gone', 'name Gone\narcade 39999\nS 12a b8 wheel.spr\n'),
                            ('gold/disc', 'name Disc\nS 12a b8 t12a_b8.spr\n')):
            for base in (self.root, self.work):
                song = base / 'songs' / name
                song.mkdir(parents=True)
                (song / 'song.txt').write_text(lines)
                for sprite in ('wheel.spr', 'title.spr')[:1 if name == 'new/two' else 2]:
                    (song / sprite).write_bytes(b'old')
        sizes = {W.X.SPRITES[n][0]: b'c' for n in W.SPRITES}
        for target, value in (('X.base_containers', lambda root: sizes), ('X.sprite', lambda a, name, text, *rest: (text if name == 'wheel' else 'large ' + text).encode())):
            p = mock.patch('wheel_titles.' + target, value)
            p.start()
            self.addCleanup(p.stop)
        p = mock.patch.object(B, 'style_atlases', lambda out, texts, contents: dict.fromkeys(texts))
        p.start()
        self.addCleanup(p.stop)

    def run_it(self, **more):
        return W.redraw(self.root / 'arcade', self.root, self.work, self.songs, lambda s: None, **more)

    def test_what_the_import_just_drew_is_not_drawn_again(self):
        number = W.arcade_number(self.root / 'songs/new/one/song.txt')
        self.assertEqual(self.run_it(made={number}), 1)
        self.assertEqual((self.root / 'songs/new/one/wheel.spr').read_bytes(), b'old')
        self.assertEqual(self.run_it(), 0)

    def test_only_ours_once_and_in_both_places(self):
        self.assertEqual(self.run_it(), 2)
        for base in (self.root, self.work):
            got = {n: (base / 'songs' / n / 'wheel.spr').read_bytes() for n in ('new/one', 'new/two', 'new/gone', 'gold/disc')}
            self.assertEqual(got, {'new/one': b'Title', 'new/two': b'ASCII', 'new/gone': b'old', 'gold/disc': b'old'})
            self.assertEqual((base / 'songs/new/one/title.spr').read_bytes(), b'large Title')
            self.assertFalse((base / 'songs/new/two/title.spr').exists())
            self.assertEqual((base / 'songs/new/gone/title.spr').read_bytes(), b'old')
        self.assertEqual(self.run_it(), 0)
        self.songs['songs']['30001']['title'] = 'Other'
        self.assertEqual(self.run_it(), 1)

    def test_an_earlier_drawing_of_the_same_pixels_stays(self):
        self.run_it()
        record = self.root / W.RECORD
        drawn = {n: 'earlier12345' + key[12:] for n, key in json.loads(record.read_text()).items()}
        record.write_text(json.dumps(drawn))
        with mock.patch.object(W, 'ALIKE', {'earlier12345'}):
            self.assertEqual(self.run_it(), 0)
        self.assertNotIn('earlier12345', record.read_text())
        record.write_text(json.dumps(drawn))
        self.assertEqual(self.run_it(), 2)

    def test_a_new_lettering_draws_all_again(self):
        self.run_it()
        profile = self.work / 'profile.json'
        profile.write_text('{}')
        with mock.patch.object(B, 'FONT_PROFILE', profile):
            self.assertEqual(self.run_it(), 2)

    def test_new_wheel_letters_leave_the_other_roles_whole(self):
        """A song's artist can have characters no title of its style has."""
        from PIL import ImageFont
        font, profile, corpus, out = (self.work / n for n in ('f.ttf', 'p.json', 'c.json', 'a.mga'))
        font.write_bytes(ImageFont.load_default(20).path.getvalue())
        roles = {r: dict(latin=[], japanese=[]) for r in P.ROLES}
        roles['wheel'] = dict(latin=['new'], japanese=['new'])
        profile.write_text(json.dumps(dict(format=1, name='t', fonts=dict(new=dict(file=str(font))), roles=roles)))
        corpus.write_text(json.dumps(['Title']))
        P.compile_profile(profile, corpus, out, W.X.ATLAS)
        before, after = R.Atlas.load(W.X.ATLAS), R.Atlas.load(out)
        for role in P.ROLES:
            if role != 'wheel':
                self.assertEqual(before.roles[role], after.roles[role])
                self.assertTrue(set(after.roles[role]['glyphs'].values()) <= set(after.info['glyphs']))
        self.assertNotEqual(before.roles['wheel']['glyphs']['T'], after.roles['wheel']['glyphs']['T'])

    def test_the_lettering_is_even(self):
        """The fonts it is put together from have capitals of one height and close stroke widths."""
        a = R.Atlas.load(W.X.ATLAS)
        stems = []
        for ch in 'HLFPEKD':
            g, m = a.glyph('wheel', ch)
            top = -g['offset'][1]
            row = m.p[(top + 45) * m.w:(top + 46) * m.w]
            stems.append(sum(row[:m.w // 3]) / 255)
        self.assertLess(max(stems) - min(stems), 8)
        self.assertEqual({f['key'] for f in a.info['sources']}, set(json.loads(B.FONT_PROFILE.read_text())['fonts']))


if __name__ == '__main__':
    unittest.main()
