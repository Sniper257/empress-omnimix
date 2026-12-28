import re
import unittest
from pathlib import Path

from PIL import Image

import sirius_launcher as L


class Title:
    def image(self, name):
        return Image.new('RGBA', {'TITLE1': (434, 204), 'BG_MAP2': (426, 455), 'BG_STAR': (600, 380)}[name], (200, 220, 255, 255))


class Launcher(unittest.TestCase):
    def test_the_picture_is_what_the_launcher_reads(self):
        root = Path(__file__).resolve().parents[2]
        main = (root / 'tools/offdisc/launcher/main.c').read_text(encoding='utf-8')
        sizes = dict(re.findall(r'#define (SKY_[WH]|LOGO_[WH]) (\d+)', main + (root / 'ci/compile_sdk.py').read_text(encoding='utf-8').replace('\\n', '\n')))
        self.assertEqual({k: int(v) for k, v in sizes.items()}, dict(LOGO_W=L.LOGO[0], LOGO_H=L.LOGO[1], SKY_W=L.SKY[0], SKY_H=L.SKY[1]))
        data = L.picture(Title())
        logo = L.LOGO[0] * L.LOGO[1] * 4
        self.assertEqual(len(data), 4 + logo + L.SKY[0] * L.SKY[1] * 4)
        self.assertEqual((data[:4], data[4:8]), (b'MLK1', bytes(4)))
        self.assertEqual(max(data[7::4]), 128)
        self.assertEqual(set(data[4 + logo + 3::4]), {128})         # the sky is opaque


if __name__ == '__main__':
    unittest.main()
