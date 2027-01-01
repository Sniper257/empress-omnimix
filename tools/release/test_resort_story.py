"""STORY of Resort Anthem's PS2 game: its scripts and pictures (resort_story.py), its numbers in the program (offdisc/story.c, story_screens.c)
and its song lists (launcher/courses_resort.h)."""
import re
import struct
import unittest
from pathlib import Path

import resort_select
import resort_sounds
import resort_story as R
import resort_story_play as P

OFFDISC = Path(__file__).resolve().parents[1] / 'offdisc'
RULES, SCREENS, TABLES = ((OFFDISC / name).read_text(encoding='utf-8') for name in ('story.c', 'story_screens.c', 'songdb.h'))
SONGS = (OFFDISC / 'launcher' / 'courses_resort.h').read_text(encoding='utf-8')


def numbers(name, source):
    return [int(n) for n in re.search(name + r'\[[^=]*= \{([^}]*)\}', source)[1].split(',')]


def constant(name, source):
    return int(re.search(r'#define %s (\w+)' % name, source)[1], 0)


def command(step, number, first='', value=0, third=''):
    return struct.pack('<2i', step, number) + b''.join((first.encode('cp932').ljust(256, b'\0'), struct.pack('<i', value).ljust(256, b'\0'), third.encode('cp932').ljust(256, b'\0')))


class Scripts(unittest.TestCase):
    TALE = b''.join((command(0, R.PLAY, 'st_bg01_a'), command(0, R.FADE_IN, 'white', 30), command(0, R.STRING, 'あい', 1, 'someone'), command(0, R.STRING, 'う', 3),
                     command(0, R.NEXT), command(1, R.EFFECT, 'syssd_party_kick'), command(1, R.MUSIC, 'syssd_bgm_party_event_06'), command(1, R.WAIT, '', 90), command(1, R.NO_SKIP),
                     command(2, R.STOP, 'st_bg01_a'), command(2, R.MUSIC_OFF), command(2, R.END)))

    def test_steps(self):
        script = R.Script(self.TALE)
        self.assertEqual([len(s) for s in script.steps], [5, 4, 3])
        self.assertEqual([script.all(R.PLAY), script.speakers(), R.effects(script)], [['st_bg01_a'], ['someone'], ['syssd_party_kick']])
        self.assertEqual([R.finished(s) for s in script.steps], [101, 90, 0])
        for broken in (self.TALE[:-1], command(1, R.END), command(0, R.PLAY, 'x'), command(0, 15), b''):
            with self.assertRaises((ValueError, IndexError)):
                R.Script(broken)

    def test_words(self):
        data = R.compiled(R.Script(self.TALE), {'st_bg01_a': 0}, {'someone': 4}, {'あ': 0, 'い': 1}, lambda c: 19, {'syssd_party_kick': 1}, R.TUNES)
        w = struct.unpack('<%dH' % (len(data) // 2), data)
        self.assertEqual(w[:2], (R.MAGIC, 3))
        step = lambda n: w[w[2 + n]:]
        self.assertEqual(step(0)[:14], (101, R.STEP_NEXT, 4, R.T_PLAY, 0, R.T_FADE, 2, 30, R.T_TEXT, 1, 2, 19 << 10, 1 | 19 << 10, 0))       # no fourth line
        self.assertEqual(step(1)[:8], (90, R.STEP_HELD, R.NONE, R.T_EFFECT, 1, R.T_MUSIC, 7, 0))
        self.assertEqual(step(2), (0, R.STEP_END, R.NONE, R.T_STOP, 0, R.T_QUIET, 0))

    def test_a_layer_goes_by_the_beginning_of_its_name(self):
        script = R.Script(command(0, R.PLAY, 'st_chara_a_ikari2') + command(0, R.PLAY, 'st_chara_a_ikari') + command(1, R.STOP, 'st_chara_a_ikari') +
                          command(1, R.PLAY, 'st_chara_a_ikari') + command(1, R.STOP, 'st_chara_a_ikari2') + command(1, R.END))
        data = R.compiled(script, {'st_chara_a_ikari': 0, 'st_chara_a_ikari2': 1}, {}, {}, None, {}, {})
        w = struct.unpack('<%dH' % (len(data) // 2), data)
        self.assertEqual([w[w[2] + 3:w[3]], w[w[3] + 3:]], [(R.T_PLAY, 1, 0), (R.T_STOP, 1, R.T_PLAY, 0, 0)])

    def test_the_program_reads_the_same(self):
        for name, value in (('TALE_MARK', R.MAGIC), ('TALE_BLANK', R.BLANK), ('TALE_NOBODY', R.NONE), ('TALE_LINE', R.UNCOVERED + 1), ('STORY_NODE', R.NODE)):
            self.assertEqual(constant(name, SCREENS), value, name)
        self.assertIn('enum { TALE_PLAY = %d, TALE_STOP, TALE_TEXT, TALE_EFFECT, TALE_MUSIC, TALE_QUIET, TALE_FADE };' % R.T_PLAY, SCREENS)
        self.assertIn('enum { STEP_NEXT = %d, STEP_HELD = %d, STEP_END = %d };' % (R.STEP_NEXT, R.STEP_HELD, R.STEP_END), SCREENS)
        self.assertIn(', '.join(map(str, R.FIRST_WAY)), SCREENS)

    def test_no_swimwear_below_the_shoulders(self):
        from PIL import Image
        for top, rows in R.BUST_FADE.values():
            image = R.faded(Image.new('RGBA', (20, 200), (9, 9, 9, 255)), top, rows)
            self.assertEqual([image.getpixel((5, y))[3] for y in (0, max(top - 1, 0), top + rows, 199)], [255, 255, 0, 0])


class Pictures(unittest.TestCase):
    def test_the_button_of_the_ps2(self):
        from PIL import Image
        line, own = Image.new('RGBA', (382, 26)), Image.new('RGBA', (256, 22), (0, 0, 0, 255))
        line.paste((255, 0, 0, 255), (0, 4, 100, 20))
        own.paste((255, 255, 255, 255), (4, 4, 40, 16))
        out = R.select_line(line, own)
        self.assertEqual(out.size, line.size)
        self.assertEqual([out.getpixel((x, 12)) for x in (20, 60)], [(255, 255, 255, 255), (255, 0, 0, 255)])
        self.assertNotIn(b'\xff\0\0\xff', out.crop((0, 0, R.KEY_WIDE, 26)).tobytes())

    def test_no_more_sheets_than_there_is_room_for(self):
        from PIL import Image
        many = [R.Sprite(Image.new('RGBA', (300, 200)), alone=True) for _ in range(R.sirius_party.SHEETS + 6)]
        order = R.joined(many, [])
        self.assertEqual({id(s) for s in order}, {id(s) for s in many})
        self.assertLessEqual(len(R.N.sheets_for(order)), R.sirius_party.SHEETS)
        self.assertGreater(sum(s.alone for s in many), 20)              # no more of them than need be
        with self.assertRaises(ValueError):
            R.joined([R.Sprite(Image.new('RGBA', (640, 480))) for _ in range(R.sirius_party.SHEETS + 1)], [])


class Numbers(unittest.TestCase):
    def test_stages(self):
        begins, asks = numbers('story_begins', RULES), numbers('story_asks', RULES)
        lengths = [b - a for a, b in zip(begins, begins[1:])]
        self.assertEqual((len(asks), len(lengths), begins[-1]), (R.CHAPTERS * R.STAGES,) * 2 + (constant('STORY_LIST', RULES),))
        self.assertTrue(all(a <= n <= constant('STORY_SONGS', TABLES) for a, n in zip(asks, lengths)))
        lists = [re.findall(r'S\((\d+), (\d)\)', line) for line in re.findall(r'^    \{ (S\(.*) \},$', SONGS, re.M)]
        self.assertEqual([len(songs) for songs in lists], lengths * R.LEVELS)
        for songs in lists:
            self.assertEqual(len(set(songs)), len(songs))
            self.assertTrue(all(int(chart) < 4 and int(sid) // 1000 <= 18 and int(sid) % 1000 < 100 for sid, chart in songs))
        self.assertNotIn('18053', str(lists))
        self.assertNotIn('18054', str(lists))

    def test_the_screen_after_the_choice(self):
        text = (OFFDISC / 'extra_decide.c').read_text(encoding='utf-8')
        self.assertEqual([int(n) for n in re.findall(r'DECIDE_(?:GENRE|PLAYERS) = (\d+)', text)], [R.DECIDE_CALLBACKS, len(resort_select.DECIDED)])
        self.assertIn('look_file("%s", 0)' % R.DECIDE, (OFFDISC / 'launcher/main.c').read_text(encoding='utf-8'))

    def test_files(self):
        self.assertEqual((constant('STORY_PUZZLES', TABLES), constant('STORY_TALES', TABLES), constant('STORY_LISTS', TABLES)), (len(R.PUZZLES), R.CHAPTERS * R.STAGES, R.LEVELS * R.CHAPTERS * R.STAGES))
        self.assertEqual(len(R.STORIES), 2 * R.CHAPTERS * R.STAGES)
        self.assertEqual(resort_select.STORY_FILE % 17, '303party17.if')
        self.assertEqual(len(P.STAGES), 2)
        self.assertTrue(set(R.TUNES.values()) <= {int(name[5:]) for name in resort_sounds.STREAMS if str(name).startswith('party')})


if __name__ == '__main__':
    unittest.main()
