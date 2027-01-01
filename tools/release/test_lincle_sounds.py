import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import arcade_voices as V  # noqa: E402
import keysound_bank as K  # noqa: E402
import lincle_sounds as L  # noqa: E402
import older_sounds as O  # noqa: E402
import resort_sounds as R  # noqa: E402
from test_resort_sounds import empress_folder, sound  # noqa: E402
from test_select_music import older_arcade  # noqa: E402


class Lincle(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        d = tempfile.TemporaryDirectory()
        cls.addClassCleanup(d.cleanup)
        root = Path(d.name)
        slots = {n: sound(.3, 0x40) for bank in L.BANKS.values() for n in bank.values()}
        slots.update({n: sound(.5, 0x2a, (0, 18003)) for n in L.STREAMS.values()})
        slots.update({L.SELECT + n: sound(.4 + n / 100, 0x2a, (0, 15000)) for n in range(1, 6)})
        slots.update({1600 + n: sound(.3 + n / 50, 0x24) for n in range(6)})
        slots.update({n: sound(.2, 0x17) for bank in L.EFFECTS for n in bank if n not in slots})
        slots.update({n: sound(.1 * k, 0x17) for k, n in enumerate(L.EFFECTS[0], 2)})
        slots.update({1200: sound(1.2, 0x38, (20000, 50000)), 1280: sound(1.2, 0x3c, (20000, 50000)), L.TITLE: sound(.6, 0x22), L.CHOSEN: sound(.5, 0x24), L.FOLDER: sound(.2, 0x36)})
        slots.update({L.GAME.narrator + R.NARRATOR_STEP * k + n: sound(.2, 0x26, freq=300 + 10 * n + k) for k in range(3) for n in range(L.GAME.voices)})
        cls.arcade = older_arcade(root / 'KDZ', slots, 'data/sound/sys_sd', 20000)
        cls.ssp = L.find(cls.arcade / 'data')
        cls.megamix = empress_folder(root / 'm')
        cls.made = L.made(cls.ssp, cls.megamix)

    def test_a_mode_and_a_song_are_chosen_with_sounds_of_their_own(self):
        rows = K.read(self.made[2])['slots']
        self.assertEqual([round(rows[n]['ms'] / 100) for n in (3, 7)], [3, 5])
        self.assertEqual([n for n, r in rows.items() if not r['volume']], [6, 8])
        self.assertEqual([n for n, r in K.read(self.made[1])['slots'].items() if not r['volume']], [14, 20, 22])

    def test_step_up_and_the_kingdom_have_their_music_and_effects(self):
        self.assertEqual({k for k in self.made if str(k).startswith(('party', 'story'))}, {*('party%d' % n for n in range(7)), 'story0', 'story1', 'story2'})
        self.assertEqual(self.made['party0'], self.made[44])
        self.assertEqual([round(r['ms'] / 100) for n, r in sorted(K.read(self.made['story0'])['slots'].items()) if n <= len(L.EFFECTS[0])], [2, 3, 4])
        for bank, slots in enumerate(L.EFFECTS):
            self.assertTrue(all(K.read(self.made['story%d' % bank])['slots'][n]['volume'] for n in range(1, len(slots) + 1)))

    def test_every_music_of_customize_has_its_pick(self):
        for n in range(1, L.GAME.choices + 1):
            self.assertIn(L.SELECT + n, O.SELECTS[L.GAME.version])
            self.assertLessEqual(set(R.choice_files(n)), set(self.made))

    def test_a_narrator_who_is_chosen_says_lincle(self):
        for n, name in enumerate(V.HOME_NARRATORS['lincle']):
            self.assertEqual(V.home_calls([self.arcade], name)[0]['lincle'], O.read(O.sound(self.ssp, L.BANKS[2][11 + n])))

    def test_a_folder_without_a_voice_opens_with_the_arcades_sound(self):
        calls, volume = V.home_calls([self.arcade], 'lincle')
        self.assertEqual((len(V.LINCLE_CALLS), volume), (L.GAME.voices, round(R.Levels(self.ssp).row(L.GAME.narrator))))
        for name, slot in ('empress', 4176), ('lincle', 4179), ('lv12', 4191), ('others', 4206), ('allver', 4210), ('exhard', 4212), ('noplay', 4219), ('aeasy', 4221):
            self.assertEqual(calls[name], O.read(O.sound(self.ssp, slot)))
        heard = V.Narrator(calls, 36, volume).samples(V.SILENT, 24000)
        self.assertAlmostEqual(np.abs(heard).max() / 9000, ((128 - 0x36) / (128 - 0x26)) ** 2, delta=.03)
        self.assertFalse(V.Narrator({V.SILENT: None}, 36).samples(V.SILENT, 24000).any())


if __name__ == '__main__':
    unittest.main()
