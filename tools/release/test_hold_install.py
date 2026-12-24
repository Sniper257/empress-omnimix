import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import arcade_batch as B  # noqa: E402
import megamix as M  # noqa: E402


class HoldInstall(unittest.TestCase):
    def test_the_shared_set_is_replaced_and_the_cache_renewed(self):
        with tempfile.TemporaryDirectory() as d:
            root, made = Path(d) / 'megamix', Path(d) / 'made'
            (made / 'wide').mkdir(parents=True)
            (root / '.megamix').mkdir(parents=True)
            for folder in (made, made / 'wide'):
                (folder / 'hcn_white_start.spr').write_bytes(b'new')
            B.install_holds(root, made)
            self.assertFalse((root / 'holds' / 'hcn_white_start.spr').exists())     # no song shares a set yet
            (root / 'holds' / 'hcn_white_start.spr').write_bytes(b'old')
            before = M.edits_token(root)
            B.install_holds(root, made)
            self.assertEqual((root / 'holds' / 'hcn_white_start.spr').read_bytes(), b'new')
            after = M.edits_token(root)
            self.assertNotEqual(before, after)
            B.install_holds(root, made)
            self.assertEqual(M.edits_token(root), after)


if __name__ == '__main__':
    unittest.main()
