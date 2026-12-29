"""The pictures for what was won, and the code that shows them."""
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

from PIL import Image

import sirius_popups as P

OFFDISC = Path(__file__).resolve().parents[1] / 'offdisc'


class Popups(unittest.TestCase):
    def test_numbers_are_the_launchers(self):
        text = (OFFDISC / 'launcher/courses.h').read_text()
        for name, mine in ('arcade[EVENT_SONGS]', P.EVENTS), ('home[HOME_SONGS]', tuple(P.HOME)):
            self.assertEqual(tuple(map(int, re.findall(r'\d+', text[text.index('= {', text.index('u16 ' + name)):].split('}')[0]))), mine)
        self.assertEqual(len(P.STYLES), 5)
        self.assertIn('p->extra[1] = party_song(%d,' % P.PARTY, text)

    def test_songs_are_found_by_their_arcade_number(self):
        with tempfile.TemporaryDirectory() as d:
            for name, number in ('a', 31233), ('b', 17000):
                song = Path(d) / 'songs' / 'sirius' / name
                song.mkdir(parents=True)
                (song / 'song.txt').write_text('arcade %d\nS 12a b8 wheel.spr\n' % number)
            self.assertEqual({n: f.name for n, f in P.songs(Path(d), P.HOME).items()}, {31233: 'a'})

    def test_words_stay_on_the_picture(self):
        back = Image.new('RGBA', P.SIZE, (0, 0, 60, 255))
        out = P.announced(back, [(P.small('ONE MORE EXTRA STAGE'), 0), (Image.new('RGBA', (900, 40), (255, 255, 255, 255)), 7)])
        self.assertEqual(out.size, P.SIZE)
        self.assertEqual((out.getpixel((1, 360))[:3], out.getpixel((320, 360))[:3], out.getpixel((320, 100))[:3]), ((0, 0, 60), (255, 255, 255), (0, 0, 60)))

    def test_a_background_of_the_players_own(self):
        said = []
        with tempfile.TemporaryDirectory() as d:
            wide, no = Path(d) / 'wide.jpg', Path(d) / 'no.png'
            Image.new('RGB', (1920, 1080), (200, 30, 30)).save(wide)
            no.write_text('no picture')
            out = P.backdrop(wide)
            self.assertEqual((out.size, P.backdrop(None), P.backdrop(no, said.append)), (P.SIZE, None, None))
        self.assertTrue(all(abs(a - b) < 6 for at in ((0, 0), (639, 479)) for a, b in zip(out.getpixel(at), (200, 30, 30, 255))))
        self.assertEqual(len(said), 1)

    def test_shown_once_and_in_order(self):
        with tempfile.TemporaryDirectory() as d:
            exe = Path(d) / 'popup'
            subprocess.run(['gcc', '-m32', '-std=gnu11', '-w', '-I', OFFDISC, OFFDISC / 'test_popup.c', '-o', exe], check=True)
            subprocess.run([exe], check=True)


if __name__ == '__main__':
    unittest.main()
