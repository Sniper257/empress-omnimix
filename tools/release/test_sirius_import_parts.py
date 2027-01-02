"""An import into a folder that is SIRIUS as a PS2 game brings SIRIUS's look, ticked or not, and nothing of the others."""
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import arcade_import as I
import note_choices  # noqa: F401 - before the modules that it takes from are replaced

PARTS = {'note_skins': 'main', 'judge_skins': 'main', 'explosion_packs': 'build', 'lane_covers': 'build', 'lane_beams': 'build', 'choice_art': 'build', 'sirius_boxes': 'build', 'resort_menus': 'build',
         'lincle_menus': 'build', 'sirius_menus': 'build', 'older_frames': 'build', 'sirius_items': 'build', 'sirius_popups': 'build', 'lincle_popups': 'build', 'sirius_page': 'build', 'arcade_voices': 'build', 'previews': 'build', 'arcade_movie': 'main'}


class Parts(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        for d in ('arcade/data', 'mm/EMPRESS', 'mm/songs/old_version', 'sirius', 'resort'):
            (self.root / d).mkdir(parents=True)

    def ran(self, *more, sirius=True):
        index = self.root / 'mm/songs/old_version/index.txt'
        index.write_text('x\n') if sirius else index.unlink(missing_ok=True)
        ran = []
        modules = {}
        for name, call in PARTS.items():
            made = mock.Mock()
            getattr(made, call).side_effect = lambda *a, name=name, **_: ran.append((name, Path(a[0]).name if name in ('older_frames', 'sirius_items', 'sirius_menus') else '')) or Path(str(a[0])).name == 'sirius'
            modules[name] = made
        music = mock.Mock()
        music.build_all.side_effect = lambda *a: ran.append(('music', ''))
        modules.update(select_music=music, arcade_batch=mock.Mock())
        with mock.patch.dict(sys.modules, modules), mock.patch.object(I, 'need_packages'), mock.patch('builtins.print'):
            I.main([str(self.root / 'arcade'), str(self.root / 'mm'), '--older', str(self.root / 'sirius'), '--older', str(self.root / 'resort'), *more])
        return ran

    def test_sirius_gets_its_own_look_only(self):
        for more in ((), ('--skip-skins',)):
            self.assertEqual(self.ran('--skip-songs', *more)[:6], [('sirius_menus', 'sirius'), ('older_frames', 'sirius'), ('sirius_items', 'sirius'), ('sirius_popups', ''), ('sirius_page', ''), ('sirius_menus', 'resort')])
        self.assertNotIn('sirius_menus', dict(self.ran('--only', 'movies')))

    def test_other_folders_get_every_skin_when_ticked(self):
        self.assertLessEqual({*PARTS, 'music'} - {'choice_art', 'sirius_boxes', 'sirius_items', 'sirius_popups', 'sirius_page', 'lincle_popups'}, set(dict(self.ran('--skip-songs', sirius=False))))
        self.assertEqual(set(dict(self.ran('--skip-songs', '--skip-skins', sirius=False))), {'arcade_voices', 'previews', 'arcade_movie', 'music'})


if __name__ == '__main__':
    unittest.main()
