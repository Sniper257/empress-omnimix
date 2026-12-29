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
        for left, top, right, bottom in W.LINES:
            draw.rectangle((left + 20, top + 8, left + 60, top + 10), fill='white')
        draw.point((300, 130), (210, 190, 200))             # a spark
        draw.rectangle((10, 10, 60, 40), fill='white')      # not where the text is
        found = np.asarray(W.lettering(image))
        for left, top, right, bottom in W.LINES:
            self.assertGreater(found[top + 9, left + 40], 250)
            self.assertLess(found[bottom - 4, left + 40], 10)
        self.assertEqual((found[130, 300], found[20, 30]), (0, 0))
        for left, top, right, bottom in W.LINES:            # nor scan lines beside a letter
            self.assertEqual(found[top:bottom, left + 63:left + 75].max(), 0)
            self.assertEqual(found[top:bottom, left + 6:left + 17].max(), 0)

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
