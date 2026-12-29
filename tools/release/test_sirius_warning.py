"""The page about a bright room: only the letters are taken from the disc's picture."""
import tempfile
import unittest
from pathlib import Path

try:
    import numpy as np
    from PIL import Image, ImageDraw
    import sirius_warning as W
except ImportError:
    W = None


@unittest.skipIf(W is None, 'Pillow or numpy is not installed')
class Warning(unittest.TestCase):
    def test_letters_come_without_what_is_behind_them(self):
        down = np.linspace(20, 140, 480)[:, None, None] * np.array([1.5, .5, .9])
        image = Image.fromarray(np.broadcast_to(down, (480, 640, 3)).clip(0, 255).astype(np.uint8))
        image = W.scanned(image).convert('RGB')
        draw = ImageDraw.Draw(image)
        left, top = W.WORDS[:2]
        draw.rectangle((left + 20, top + 8, left + 60, top + 10), fill='white')
        draw.line((left, top + 60, left + 80, top + 140), (225, 225, 225))      # a line of the picture behind
        draw.rectangle((10, 10, 60, 40), fill='white')      # not where the text is
        found = np.asarray(W.lettering(image)) > 0
        self.assertEqual(found.sum(), 41 * 3)
        self.assertTrue(found[top + 9, left + 40])

    def test_another_file_has_no_page(self):
        with tempfile.TemporaryDirectory() as folder:
            other = Path(folder) / 'other.iso'
            other.write_bytes(bytes(5000))
            self.assertIsNone(W.page(other))
            with open(other, 'r+b') as f:
                f.truncate((W.SECTOR + W.SECTORS + 1) * 2048)
            self.assertIsNone(W.page(other))
            self.assertIsNone(W.page(Path(folder) / 'none.iso'))


if __name__ == '__main__':
    unittest.main()
