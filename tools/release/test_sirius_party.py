"""SIRIUS PS2's PARTY MODE screens: their art (sirius_party.py) and what they do (offdisc/party_screens.c)."""
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

import native_anim as N
import sirius_party as P

OFFDISC = Path(__file__).resolve().parents[1] / 'offdisc'
SCREENS = (OFFDISC / 'party_screens.c').read_text(encoding='utf-8')
numbers = lambda text: tuple(int(n) for n in re.findall(r'\d+', text))


class Party(unittest.TestCase):
    def test_screens(self):
        with tempfile.TemporaryDirectory() as t:
            exe = Path(t) / 'party'
            subprocess.run(['gcc', '-m32', '-std=gnu11', '-w', '-I', OFFDISC, OFFDISC / 'test_party_screens.c', '-o', exe], check=True)
            subprocess.run([exe], check=True)

    def test_the_way_through_it(self):
        with tempfile.TemporaryDirectory() as t:
            exe = Path(t) / 'flow'
            subprocess.run(['gcc', '-m32', '-no-pie', '-std=gnu11', '-w', '-I', OFFDISC, OFFDISC / 'test_party_flow.c', '-o', exe], check=True)
            subprocess.run([exe], check=True)

    def test_both_know_the_same_stories(self):
        self.assertEqual(numbers(re.search(r'steps\[2\]\[PARTY_EVENTS\] = ([^;]+);', SCREENS)[1]), P.STEPS)
        silent = numbers(re.search(r'silent\[\]\[2\] = ([^;]+);', SCREENS)[1])
        self.assertEqual(silent, tuple(n for story, steps in P.SILENT.items() for step in steps for n in (story, step)))
        self.assertEqual(len(P.FOLDERS), 2 + 2 * len(P.EVENTS))
        self.assertEqual(P.MENU_SPRITES.index('EV_ICON_CLOSE'), len(P.DIGITS))
        self.assertEqual(P.RESULT_SPRITES[len(P.DIGITS)], 'LEVEL_TRAN_BLUE')

    def test_a_wide_picture_becomes_two(self):
        from PIL import Image

        class Arcade:
            car = N.Sprite(Image.new('RGBA', (900, 20), (1, 2, 3, 255)))
            sprites = {'CAR': car, 'SMALL': N.Sprite(Image.new('RGBA', (30, 20)))}
            animation = N.Animation([N.Record(N.SPRITE, car, 0, 0, 60, (400, 10), [[(0, 320, 240, 0)], [], [], []])])
            reached = lambda self: [self.animation]
        arcade = Arcade()
        P.split(arcade, type('tools', (), {'N': N}))
        left, right = arcade.animation.records
        self.assertEqual((left.what.image.size, left.pivot, right.what.image.size, right.pivot), ((450, 20), (400, 10), (450, 20), (-50, 10)))

    def test_sprites_of_the_players_own(self):
        from PIL import Image
        red, green = (255, 0, 0, 255), (0, 255, 0, 255)
        with tempfile.TemporaryDirectory() as t:
            folder = Path(t)
            Image.new('RGBA', (20, 40), red).save(folder / 'Iroha.PNG')
            Image.new('RGBA', (10, 10), green).save(folder / 'iroha_uwa.png')
            Image.new('RGBA', (10, 10)).save(folder / 'irohaa.png')
            (folder / 'lilina.png').write_text('no picture')
            *own, unknown = P.own_sprites(folder)
            self.assertEqual(unknown, ['irohaa.png', 'lilina.png'])

            class Arcade:
                sprites = {name: N.Sprite(Image.new('RGBA', (20, 200), (9, 9, 9, 255))) for name in ('CHARA_IROHA_KIHON', 'CHARA_IROHA_UWA', 'CHARA_LILINA_UWA', 'CHARA_YUZ')}
            P.portraits(Arcade, own)
        image = {name: s.image for name, s in Arcade.sprites.items()}
        self.assertEqual([(i.getpixel((10, 199)), i.getpixel((10, 100))) for i in (image['CHARA_IROHA_KIHON'], image['CHARA_IROHA_UWA'])],
                         [(red, (0, 0, 0, 0)), (green, (0, 0, 0, 0))])         # whole, on the lower edge
        self.assertEqual([image['CHARA_LILINA_UWA'].getpixel((10, y))[3] for y in (0, 199)], [255, 0])
        self.assertEqual(image['CHARA_YUZ'].getpixel((10, 199))[3], 255)
        self.assertEqual(P.own_sprites(None), ({}, {}, []))

    def test_sheets_are_filled(self):
        from PIL import Image
        sprites = [N.Sprite(Image.new('RGBA', size)) for size in ((280, 438), (280, 438), (280, 438), (60, 400), (60, 400))]
        alone = N.Sprite(Image.new('RGBA', (30, 30)), alone=True)
        out = P.gathered([*sprites[:3], alone, *sprites[3:]], N)
        self.assertEqual([id(s) for s in out], [id(s) for s in (sprites[0], sprites[1], sprites[3], sprites[2], sprites[4], alone)])
        self.assertEqual(len(N.sheets_for(out)), 3)


if __name__ == '__main__':
    unittest.main()
