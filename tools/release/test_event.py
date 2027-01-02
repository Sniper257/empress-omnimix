"""SIRIUS PS2's extra stages: PARALLEL ROTATION and the event before it (event.c)."""
import json
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

OFFDISC = Path(__file__).resolve().parents[1] / 'offdisc'
read = lambda *p: OFFDISC.joinpath(*p).read_text(encoding='utf-8')


class Event(unittest.TestCase):
    def test_rules(self):
        with tempfile.TemporaryDirectory() as t:
            exe = Path(t) / 'event'
            subprocess.run(['gcc', '-m32', '-std=gnu11', '-w', '-I', OFFDISC, OFFDISC / 'test_event.c', '-o', exe], check=True)
            subprocess.run([exe], check=True)

    def test_parallel_rotation_s_gate_and_list(self):
        with tempfile.TemporaryDirectory() as t:
            exe = Path(t) / 'rotation'
            subprocess.run(['gcc', '-m32', '-std=gnu11', '-w', '-fno-pie', '-no-pie', '-I', OFFDISC, OFFDISC / 'test_rotation.c', '-o', exe], check=True)
            subprocess.run([exe], check=True)

    def test_the_players_own_courses(self):
        with tempfile.TemporaryDirectory() as t:
            exe = Path(t) / 'courses'
            subprocess.run(['gcc', '-m32', '-std=gnu99', '-w', '-fno-pie', '-no-pie', OFFDISC / 'test_made_courses.c', '-o', exe], check=True)
            subprocess.run([exe], check=True)

    def test_the_game_asks_at_these_places(self):
        words = json.loads(read('reference-words.json'))['words']
        self.assertEqual(words['172c54'], '%08x' % (3 << 26 | 0x173520 >> 2))
        self.assertEqual(words['184080'], '%08x' % (3 << 26 | 0x1745f0 >> 2))
        self.assertEqual(words['189d5c'], '%08x' % (3 << 26 | 0x1365c0 >> 2))
        self.assertEqual((words['18c7f4'], words['18c804']), ('0c04c034', '0c04c114'))
        self.assertEqual((words['173248'], words['17324c']), ('24030061', '1000fee8'))

    def test_its_songs_are_in_the_song_lists(self):
        text = read('launcher', 'courses.h')
        tables = [[[int(n) for n in row.split(',')] for row in re.findall(r'\{([^{}]+)\}', text[text.index('= {', text.index(name)) + 3:].split(';')[0])]
                  for name in ('event_songs[][EVENT_SONGS]', 'home_songs[][HOME_SONGS]')]
        first = re.search(r'preview_songs\[\] = \{ (\d+), (\d+)', text)
        for game, file in enumerate(('sirius-ps2.txt', 'resort-ps2.txt', 'lincle-ps2.txt')):
            songs, own = (table[game] for table in tables)
            self.assertEqual((len(songs), len(own)), (24, 1 if game == 2 else 11))     # Lincle has no home songs yet
            every = [n for n in (*songs, *own, int(first[game + 1]) if game < 2 else 0) if n]
            self.assertEqual(len(every), len(set(every)))
            listed = {int(n) for n in re.findall(r'^\d+', (Path(__file__).parent / file).read_text(), re.M)}
            self.assertLessEqual(set(every), listed)

    def test_party_modes_songs(self):
        """The 4.7 GB list has every song that stands for one of the arcade's, once in an event."""
        table = re.search(r'party_songs\[PARTY_EVENTS\]\[PARTY_SONGS\]\[4\] = \{\n(.+?)\n\};', read('launcher', 'courses.h'), re.S)[1]
        events = [[tuple(map(int, song)) for song in re.findall(r'\{(\d+), (\d), (\d+), (\d)\}', event)] for event in re.split(r'\},\n    \{', table)]
        listed = {int(n) for n in re.findall(r'^\d+', (Path(__file__).parent / 'sirius-ps2.txt').read_text(), re.M)}
        self.assertEqual([len(event) for event in events], [10, 20, 30, 20, 30, 40])
        for event in events:
            played = [other or own for own, _, other, _ in event]
            self.assertLessEqual(set(played), listed)
            self.assertEqual(len(set(played)), len(played))
            self.assertFalse([own for own, _, other, _ in event if other and own in listed])

    def test_its_frames_are_the_arcades(self):
        launcher = read('launcher', 'main.c')
        names = re.search(r'dir\[EVENT_FRAMES\] = \{([^}]+)\}', launcher)[1]
        every = re.search(r'FRAME_DIR\[\] = \{(.+?)\}', launcher, re.S)[1]
        for name in re.findall(r'"(\w+)"', names):
            self.assertIn('"%s"' % name, every)


if __name__ == '__main__':
    unittest.main()
