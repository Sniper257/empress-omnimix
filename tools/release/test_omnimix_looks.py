"""OMNIMIX's looks against the PS2 games': what they have, where they differ, what never gets in."""
import re
import tempfile
import unittest
from pathlib import Path
from unittest import mock

try:
    import numpy as np
    from PIL import Image

    import explosion_packs as X
    import lincle_screens
    import lincle_select
    import resort_screens as R
    import resort_select
    import sirius_home as home
    import sirius_items
    import sirius_menus as M
except ImportError:
    R = None

OFFDISC = Path(__file__).resolve().parents[1] / 'offdisc'
LIGHT = 0, 63


@unittest.skipIf(R is None, 'Pillow or numpy is not installed')
class OmnimixLooks(unittest.TestCase):
    def test_the_screens_are_the_ps2_games_but_for_song_select(self):
        for game, select in (R, resort_select), (lincle_screens, lincle_select):
            with self.subTest(game.__name__):
                ps2, omnimix = game.builders(), game.builders(False)
                self.assertEqual(set(ps2) - set(omnimix), R.ONLY_PS2 & set(ps2))
                self.assertFalse(R.ONLY_PS2 & set(omnimix))
                self.assertEqual({n for n in omnimix if omnimix[n] is select.OMNIMIX.get(n)}, {0, 302, 303})
                self.assertIsNot(omnimix[183], ps2[183])

    def test_a_colour_with_a_meaning_is_empress_s_in_every_look(self):
        """Difficulties, clear lamps, judgements, DJ LEVELs, dans, warnings: in every container that is recoloured."""
        means = [(136, 4, 4), (88, 0, 0), (23, 0, 0), (255, 126, 126), (252, 140, 140), (255, 80, 0), (121, 34, 33), (255, 176, 119), (255, 60, 110), (142, 18, 91),
                 (91, 18, 142), (150, 95, 30), (156, 152, 38), (43, 146, 75), (54, 190, 196), (18, 93, 144)]
        letter = [(255, 212, 241), (200, 90, 140)]          # a pale letter and a rose, which take the look's colour
        strip = Image.new('RGBA', (len(means + letter), 4))
        for x, colour in enumerate(means + letter):
            strip.paste((*colour, 255), (x, 0, x + 1, 4))
        seen = lambda image: np.asarray(image.convert('RGBA'))[0, :, :3].tolist()
        own, count = seen(strip), 1 + max(n for group in home.MEANT.values() for n in group)
        def native():
            made = mock.Mock(palettes={}, sprites=[mock.Mock(image=None) for _ in range(count)])
            made.image = lambda n: made.sprites[n].image or M.bluer(strip, made.palettes.get(0, lambda colours: colours))
            return made
        looks = {'sirius': lambda c: M.screens.rosy(M.blue(c)), 'resort_anthem': R.Arts.colours, 'lincle': lincle_screens.Arts.colours}
        for look, colours in looks.items():
            for number, group in home.MEANT.items():
                with self.subTest(look, container=number):
                    a = native()
                    home.meant(a, number)
                    a.palettes[0] = colours
                    other = next(n for n in range(count) if n not in group)
                    self.assertEqual([seen(a.image(n)) for n in group], [own] * len(group))
                    self.assertNotEqual(seen(a.image(other)), own)
            a = native()                                    # boxes beside letters
            a.palettes[0] = colours
            home.her_reds(a, (0,), a.image)
            self.assertEqual(seen(a.image(0))[:3] + seen(a.image(0))[6:7] + seen(a.image(0))[9:11], own[:3] + own[6:7] + own[9:11])
            self.assertEqual(seen(a.image(0))[-2], seen(M.bluer(strip, colours))[-2])

    def test_every_way_to_a_screen_keeps_them(self):
        red = Image.new('RGBA', (20, 20), (120, 4, 4, 255))
        data = X.container([[(X.trimmed([np.asarray(red.convert('RGB'))], (10, 10)), (10, 10), 1)]])
        first = lambda container: M.N.Native(container).image(0).getpixel((9, 9))[:3]
        sirius = lambda: M.screens.recoloured(305, {305: data}, M)
        def later(native, arts):
            native.palettes[0] = lambda colours: 255 - colours // 2
        others = lambda: R.made({305: data}, mock.MagicMock(), print, builders=lambda home: {305: later}, more=lambda *a: ())[M.PS2 % 305]
        for way in sirius, others:
            with mock.patch.dict(home.MEANT, {305: ()}):
                self.assertNotEqual(first(way()), (120, 4, 4))
            with mock.patch.dict(home.MEANT, {305: (0,)}):
                self.assertEqual(first(way()), (120, 4, 4))

    def test_the_select_is_the_looks_and_never_offers_the_ps2_game(self):
        with mock.patch.object(R.N, 'Native'), mock.patch.object(R, 'lighter'):
            for home, name in (True, M.PS2 % 303), (False, '303.if'):
                made = R.made({303: b''}, mock.MagicMock(), print, builders=lambda home: {303: lambda native, arts: None}, more=lambda *a: (), home=home)
                self.assertEqual(list(made), [name])

    def test_what_the_launcher_paints_for_leggendaria_has_its_size(self):
        h = (OFFDISC / 'launcher' / 'badges.h').read_text(encoding='utf-8')
        rows = [tuple(map(int, m)) for m in re.findall(r'\{ 0, (\d+), (\d+), (\d+), HUE_(?:MAGENTA|RAMP)', h)]
        self.assertEqual({to + k: of + k for to, count, of in rows for k in range(count)}, resort_select.LEGGENDARIA)

    def test_the_frames_arcades_are_where_the_launcher_has_them(self):
        names = re.findall(r'"(\w+)"', re.search(r'FRAME_DIR\[\] = \{(.*?)\};', (OFFDISC / 'launcher' / 'main.c').read_text(encoding='utf-8'), re.S)[1])
        first = dict(re.findall(r'#define (\w+)_FRAME_PACK (\d+)', (OFFDISC / 'songdb.h').read_text(encoding='utf-8')))
        for arcade, name in ('RESORT', 'resort_anthem'), ('LINCLE', 'lincle'):
            self.assertEqual(next(k for k, n in enumerate(names, 1) if n.startswith(name)), int(first[arcade]))

    def catalogue(self, root):
        return [l.split() for l in (root / X.CATALOG).read_text(encoding='utf-8').splitlines()[1:]]

    def test_no_older_arcades_light_of_held_notes_gets_into_omnimix(self):
        pack = lambda kind, n: (kind, n, 'X', (b'pack%d' % n, 24, (0, 0)))
        newest = '0 63 24 0 0 %sarcade_hold-1.bin HELD NOTES' % X.COMPILED
        for home in False, True:
            for before in (), (newest,):
                with self.subTest(home=home, before=before), tempfile.TemporaryDirectory() as d, mock.patch('home_games.home_of', lambda _: home or None):
                    root = Path(d)
                    (root / X.CATALOG).parent.mkdir(parents=True)
                    (root / X.CATALOG).write_text('MMCA1\n' + ''.join(l + '\n' for l in before), encoding='utf-8')
                    for mark in 'sirius_', 'resort_', 'lincle_':
                        sirius_items.catalogued(root, mark, [pack(*LIGHT), pack(1, 57)])
                    lights = [l[5].rsplit('/', 1)[1] for l in self.catalogue(root) if l[:2] == ['0', '63']]
                    self.assertEqual(lights, ['arcade_hold-1.bin'] if before else [f for f in lights if f.startswith('sirius_0_63')][:1] if home else [])
                    self.assertEqual(len(lights), 1 if home or before else 0)

    def test_the_newest_arcades_light_takes_the_place_of_one_that_was_there(self):
        with tempfile.TemporaryDirectory() as d:
            root, graphic = Path(d), Path(d) / 'arcade' / 'data' / 'graphic'
            graphic.mkdir(parents=True)
            for name in X.HOLDS, 'exp00.ifs':
                (graphic / name).write_bytes(b'')
            (root / X.CATALOG).parent.mkdir(parents=True)
            (root / X.CATALOG).write_text('MMCA1\n0 63 24 0 0 %ssirius_0_63-1.bin HELD NOTES\n1 62 9 0 0 %ssirius_1_62-1.bin SIRIUS\n' % ((X.COMPILED,) * 2), encoding='utf-8')
            with mock.patch.object(X, 'build_holds', lambda _: (b'light', 24, (0, 0))), mock.patch.object(X, 'build_pack', lambda _: (b'burst', 24, (0, 0))), \
                    mock.patch.object(X.arcade_names, 'names', lambda *_: {0: 'first'}):
                X.build(root / 'arcade', root, lambda _: None)
            lights = [l[5] for l in self.catalogue(root) if l[:2] == ['0', '63']]
            self.assertEqual(len(lights), 1)
            self.assertIn('arcade_hold', lights[0])
            self.assertIn('sirius_1_62-1.bin', ' '.join(' '.join(l) for l in self.catalogue(root)))


if __name__ == '__main__':
    unittest.main()
