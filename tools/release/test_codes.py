"""The codes of the PS2 games (offdisc/event.c) are spelled with the first letters of songs: each has one on the smaller disc that is open
from the start."""
import re
import unittest
from pathlib import Path

import arcade_batch
from home_games import HOMES

HERE = Path(__file__).resolve().parent
# what songs begin with, by their numbers
LETTERS = ({'A': 17028, 'C': 17038, 'E': 17054, 'I': 17052, 'K': 17039, 'L': 17026, 'N': 17014, 'O': 17031, 'P': 17023, 'R': 17032, 'S': 17065, 'T': 17019, 'U': 4031},
           {'A': 18059, 'C': 18049, 'D': 18012, 'E': 18062, 'H': 17043, 'K': 15043, 'L': 18065, 'M': 19034, 'N': 18026, 'O': 17031, 'R': 18050, 'S': 18071, 'T': 18067,
            'V': 18019},
           {'C': 19072, 'D': 19043, 'E': 19045, 'G': 19017, 'I': 19058, 'K': 19012, 'L': 19056, 'M': 19040, 'N': 18010, 'O': 17031, 'P': 19054, 'Q': 19071, 'R': 19055,
            'S': 19059, 'T': 19074})


class Codes(unittest.TestCase):
    def test_every_code_can_be_spelled(self):
        event, songs = ((HERE.parent / 'offdisc' / name).read_text(encoding='utf-8') for name in ('event.c', 'launcher/courses.h'))
        table = event[event.index('words[3][CODES]'):]
        words = [re.findall(r'"([A-Z]+)"', row) for row in re.findall(r'\{( "[^}]+)\}', table[:table.index('};')])]
        won = {int(n) for name in ('event_songs', 'home_songs') for n in re.findall(r'\d{4,5}', songs[songs.index(name + '['):].split('};')[0])}
        self.assertEqual(len(words), len(HOMES))
        for home, codes, letters in zip(HOMES, words, LETTERS):
            with self.subTest(home.name):
                self.assertEqual({*''.join(codes)}, {*letters})
                self.assertLessEqual({*letters.values()}, {*arcade_batch.song_list(HERE / home.songs)} - won)


if __name__ == '__main__':
    unittest.main()
