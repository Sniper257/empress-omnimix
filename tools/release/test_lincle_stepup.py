"""STEP UP of Lincle's PS2 game: its pictures' numbers (lincle_stepup.py) against the program's (offdisc/stepup.c, stepup_screens.c)."""
import re
import unittest
from pathlib import Path
from types import SimpleNamespace

import lincle_sounds
import lincle_stepup as L
from native_anim import CALLBACK, Animation, Record, Sprite

OFFDISC = Path(__file__).resolve().parents[1] / 'offdisc'
RULES, SCREENS, TABLES, SONGS = ((OFFDISC / name).read_text(encoding='utf-8') for name in ('stepup.c', 'stepup_screens.c', 'songdb.h', 'launcher/stepup_songs.h'))


def constant(name, source=SCREENS):
    return int(re.search(r'#define %s (\w+)' % name, source)[1], 0)


def enumerated():
    """The numbers of every enum of the screens."""
    from ast import literal_eval
    known = {'STEPUP_GOAL': constant('STEPUP_GOAL', RULES), 'STEPUP_MONTHS': constant('STEPUP_MONTHS', RULES), 'STEPUP_LEVELS': constant('STEPUP_LEVELS', RULES)}
    for body in re.findall(r'enum \{(.*?)\};', SCREENS, re.S):
        n = 0
        for item in re.sub(r'/\*.*?\*/', '', body, flags=re.S).split(','):
            name, _, value = (part.strip() for part in item.partition('='))
            if not name:
                continue
            if value:
                n = sum(known[v.strip()] if v.strip() in known else literal_eval(v.strip()) for v in value.split('+'))
            known[name] = n
            n += 1
    return known


class Art:
    """Pictures that are only their names."""
    def __init__(self, frames=()):
        self.clips = SimpleNamespace(traced=lambda clip: frames)
        self.asked = []

    def image(self, name):
        from PIL import Image
        self.asked.append(name)
        return Image.new('RGBA', (2, 2))


class Numbers(unittest.TestCase):
    def test_sprites(self):
        art, of = Art(), enumerated()
        sprites = L.pictures(art)
        self.assertEqual(len(sprites), of['ROAD_PASS'] + 1)
        names = art.asked[:of['ROAD_LINE']] + ['line'] + art.asked[of['ROAD_LINE']:]
        for number, name in ('ROAD_PLACE', 't_nihonbashi'), ('ROAD_MONTH', 'y_april'), ('ROAD_LEVEL', 'dif_syoshin'), ('ROAD_TEXT', 'dif_tx_sp_syoshin'), \
                            ('ROAD_SMALL', 'dif_syoshin_mini'), ('ROAD_PLAYER', 'q_payer'), ('ROAD_MARK', 'gauge_player'), ('ROAD_LINE', 'line'), ('ROAD_PASS', 'tegata'):
            self.assertEqual(names[of[number]], name)
        self.assertEqual((names[of['ROAD_MONTH'] - 1], names[of['ROAD_LEVEL'] - 1]), ('t_sanjyoohashi', 'y_march'))

    def test_callbacks_and_animations(self):
        of = enumerated()
        self.assertEqual([L.PLACE, L.PLACE_WAS, L.MONTH, L.MONTH_WAS, L.LEVEL, L.LEVEL_WAS, L.TEXT, L.TEXT_WAS, L.SMALL, L.PASS, L.GAUGE],
                         [L.NODE + of['WAY_' + n] for n in ('PLACE', 'PLACE_WAS', 'MONTH', 'MONTH_WAS', 'LEVEL', 'LEVEL_WAS', 'TEXT', 'TEXT_WAS', 'SMALL', 'PASS', 'GAUGE')])
        self.assertEqual(of['ROAD_PATH'] - of['ROAD_SEASON'], len(L.SEASONS))
        self.assertEqual(of['ROAD_FRAME'] - of['ROAD_PATH'], L.SECTIONS)
        self.assertEqual((of['ROAD_OWN'], of['ROAD_INTRO'] - of['ROAD_OWN'], of['ROAD_GOAL'] - of['ROAD_OWN']), (of['ROAD_FRAME'] + 5, 6, 1))
        self.assertEqual(constant('ROAD_REACH'), L.REACH)

    def test_the_road(self):
        self.assertEqual((len(L.PLACES), len(set(L.PLACES)), len(L.MONTHS)), (55, 55, 12))
        self.assertEqual(constant('STEPUP_LISTS', TABLES), len(L.LEVELS) * len(L.MONTHS))


class Clips(unittest.TestCase):
    def test_every_piece_of_the_road_is_beside_itself(self):
        sprite = Sprite()
        records = [Record(0, sprite, 0, 0, 60, (0, 0), [[(0, x, 300, 0)], [], [], []]) for x in (5, 700, 5850, 6500)]
        pieces = L.sections(Animation(records, 60))
        self.assertEqual([[r.keys[0][0][1] for r in p.records] for p in pieces if p.records], [[5 + 160], [60 + 160], [90 + 160, 740 + 160]])

    def test_the_first_sign_is_at_the_right(self):
        sprite = Sprite()
        art = SimpleNamespace(pictures=SimpleNamespace(made={('tegata',): sprite}))
        animation = L.passes(art, Animation([Record(0, sprite, 0, 0, 60, (0, 0), [[(0, x, 284, 0)], [], [], []]) for x in (62, 125, 94)], 60))
        self.assertEqual([(r.kind, r.what) for r in animation.records], [(CALLBACK, L.PASS + 2), (CALLBACK, L.PASS), (CALLBACK, L.PASS + 1)])


class Songs(unittest.TestCase):
    def test_twenty_a_month_and_no_titles(self):
        rows = re.findall(r'\{ (S\(.*?)\}', SONGS, re.S)
        self.assertEqual({len(re.findall(r'S\(\d{4,5}, [0-3], \d+\)', row)) for row in rows}, {20})
        self.assertEqual(len(rows), 60)
        self.assertTrue(SONGS.isascii())


class Sounds(unittest.TestCase):
    def test_the_bank(self):
        self.assertEqual([lincle_sounds.EFFECTS[0][constant(name) - 0x20001] for name in ('ROAD_PASSED', 'ROAD_ARRIVES', 'ROAD_AT_GOAL')], [3760, 3680, 3761])
        for name, number in ('ROAD_MOVES', 2080), ('ROAD_CHOSEN', 1760):
            self.assertEqual(lincle_sounds.BANKS[1][constant(name) & 0xffff], number)


if __name__ == '__main__':
    unittest.main()
