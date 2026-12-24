import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import megamix as M
import title_colours as C
import title_fixes as F

NAME = 'songs/happy_sky/happysky_38/t12a_b8.spr'
sha = lambda b: hashlib.sha256(b).hexdigest()


class TitleFixes(unittest.TestCase):
    def setUp(self):
        top = tempfile.TemporaryDirectory()
        self.addCleanup(top.cleanup)
        self.addCleanup(C.load, top.name)
        self.addCleanup(F.load, top.name + '/none')
        self.root = Path(top.name)
        self.row = dict(bytes=8, sha256=sha(b'released'))
        (self.root / NAME).parent.mkdir(parents=True)
        (self.root / NAME).write_bytes(b'released')
        (self.root / '.megamix').mkdir()
        (self.root / '.megamix/installed.json').write_text(json.dumps(
            dict(packages=dict(happysky=dict(files={NAME: self.row})))))

    def apply(self):
        with mock.patch.object(F, 'draw', return_value=b'drawn') as draw:
            F.apply(self.root, lambda _: None)
        return draw.call_count

    def test_drawn_once_and_accepted_even_with_another_size(self):
        self.assertEqual((self.apply(), self.apply()), (1, 0))
        self.assertEqual((self.root / NAME).read_bytes(), b'drawn')
        self.assertEqual(M.check_files(self.root, {NAME: self.row}), [])
        (self.root / NAME).write_bytes(b'broken!!')
        self.assertTrue(M.check_files(self.root, {NAME: self.row}))
        self.assertEqual(self.apply(), 0)                       # not ours: left alone

    def test_a_coloured_title_is_drawn_again_and_its_new_colouring_accepted(self):
        (self.root / NAME).write_bytes(b'pinkpink')
        C.save_record(self.root, {NAME: [self.row['sha256'], sha(b'pinkpink')]})
        self.assertEqual(self.apply(), 1)
        (self.root / NAME).write_bytes(b'pinker')
        C.save_record(self.root, {NAME: [sha(b'drawn'), sha(b'pinker')]})
        self.assertEqual(self.apply(), 0)
        self.assertEqual(M.check_files(self.root, {NAME: self.row}), [])


class Seal(unittest.TestCase):
    def test_a_title_changed_in_place_gives_a_new_source_seal_once(self):
        with tempfile.TemporaryDirectory() as top:
            root = Path(top)
            self.addCleanup(C.load, top + '/none')
            self.addCleanup(F.load, top + '/none')
            (root / '.megamix').mkdir()
            state = dict(contract='c', style_order=[], generated={}, packages=dict(id=dict(content_id='p', songs=[], files={})))
            (root / '.megamix/installed.json').write_text(json.dumps(state))
            read = lambda: (root / 'launcher/source.id').read_bytes()
            with mock.patch.object(C, 'recolour'):
                M.finish_titles(root)
                plain = read()
                self.assertEqual(plain.decode(), M.source_seal(state))      # nothing changed: as released
                C.save_record(root, {NAME: ['a', 'b']})
                M.finish_titles(root)
                self.assertNotEqual(read(), plain)
                with mock.patch.object(M, 'activate_indexes') as again:
                    M.finish_titles(root)
                again.assert_not_called()


if __name__ == '__main__':
    unittest.main()
