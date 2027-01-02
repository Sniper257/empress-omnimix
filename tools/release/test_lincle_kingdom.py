"""LINCLE KINGDOM of Lincle's PS2 game: its pictures' numbers (lincle_kingdom.py) against the program's (offdisc/kingdom*.c), its files and words."""
import re
import struct
import subprocess
import tempfile
import unittest
from collections import defaultdict
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from PIL import Image

import lincle_kingdom as L
import lincle_sounds

OFFDISC = Path(__file__).resolve().parents[1] / 'offdisc'
RULES, SCREENS, PLAY, TABLES, STORY = ((OFFDISC / name).read_text(encoding='utf-8') for name in ('kingdom.c', 'kingdom_screens.c', 'kingdom_play.c', 'songdb.h', 'story_screens.c'))


def constant(name, source):
    return int(re.search(r'#define %s (\w+)' % name, source)[1], 0)


def enumerated():
    """The numbers of every enum of the rules and the screens."""
    known = {name: constant(name, RULES) for name in ('KINGDOM_JEWELS', 'PLACE_BOSSES')}
    for body in re.findall(r'enum \{(.*?)\};', re.sub(r'/\*.*?\*/', '', RULES + SCREENS, flags=re.S), re.S):
        n = 0
        for name, value in re.findall(r'(\w+)(?: = ([^,]+))?', body):
            if value:
                n = sum(known[v.strip()] if v.strip() in known else int(v, 0) for v in value.split('+'))
            known[name] = n
            n += 1
    return known


OF = enumerated()


class Art:
    """Pictures that are only their names; clips that are only their numbers."""
    asked = []

    def __init__(self):
        self.pictures = SimpleNamespace(textures=defaultdict(lambda: Image.new('RGBA', (20, 10))), made={})
        self.clips = self

    def traced(self, clip):
        there = [SimpleNamespace(name='d%d_%s_of' % (n, p), at=(100 * n, 10 * k)) for n in (1, 2) for k, p in enumerate(L.PLACES)]
        enemy = [SimpleNamespace(name='body', at=(x, 50), zoom=(1, 1)) for x in (30, 40)]
        return [enemy] if clip == 'enemy_motion' else [[SimpleNamespace(name='c_mammon')]] * 121 if clip == 'boss_crest' else [there]

    def image(self, name):
        Art.asked.append(name)
        return Image.new('RGBA', (20, 10))

    def animation(self, clip, first=0, last=None, through=False, **more):
        return SimpleNamespace(clip=clip, first=first, last=last, through=through)


class Letters:
    def __init__(self, folder=None, size=0):
        self.size = size

    width = staticmethod(lambda letter: 7)

    def drawn(self, line):
        Art.asked.append('said ' + line)
        return Image.new('RGBA', (20, 10))


def program():
    """A file as large as the arcade's program, with one part and the words in it."""
    base, held = 0x1000, 0x1f0000 - 0x1000 - 0xb0000
    data = bytearray(L.PROGRAM)
    struct.pack_into('<I', data, 0x3c, 0x80)
    struct.pack_into('<H12xH', data, 0x80 + 6, 1, 0xe0)
    shift = 0x100f0000 - L.BASE
    struct.pack_into('<4I', data, 0x80 + 24 + 0xe0 + 8, 0x80000, shift, 0x80000, 0x1000)
    put = lambda address, what: data.__setitem__(slice(address - L.BASE - shift + 0x1000, address - L.BASE - shift + 0x1000 + len(what)), what)
    at = 0x10160000
    for n, address in enumerate(L.SAYS):
        put(address, (b'got %d now' if n in (6, 7, 8) else b'word %d' % n).ljust(0x10, b'\0')[:0x17] + b'\0')
    for table, count, form in (L.ABOUT, 32, b'place %d'), (L.BRINGS, L.LEVELS_OF, b'level %d'):
        for n in range(count):
            word = form % n if table == L.ABOUT or n in (2, 6, L.FRIENDS, 22) else b''
            word = b'level 12' if (table, n) == (L.BRINGS, 22) else word
            put(table + 4 * n, struct.pack('<I', at))
            put(at, word + b'\0')
            at += 16
    return bytes(data)


def screen(make):
    Art.asked = []
    with mock.patch.object(L.R, 'endless', lambda art, clip, start, fill=None, without=(): SimpleNamespace(clip=clip, first=0, last=None)), \
            mock.patch.object(L, 'filled', lambda art, callbacks: lambda a: a), mock.patch.object(L, 'told_apart', lambda *a: None), mock.patch.object(L, 'middled', lambda *a: None), \
            mock.patch.object(L.R, 'alone', lambda sprite: SimpleNamespace(clip='ground', first=0, last=None)):
        return make(lambda name, *more: Art())


class Numbers(unittest.TestCase):
    def test_boss_select(self):
        animations, sprites = screen(L.bosses)
        self.assertEqual([a.clip for a in animations][OF['BOSS_CREST']:OF['BOSS_CHARTS'] + 1], ['crest_in', 'crest_chage', 'diff'])
        self.assertEqual((animations[OF['BOSS_MINI']].clip, animations[OF['BOSS_LIGHT']].clip, animations[OF['BOSS_DECIDED']].clip), ('crest_mini_in', 'c_ef_normal', 'decide_in'))
        for number, name in ('BOSS_CRESTS', 'c_mammon_n'), ('BOSS_MINIS', 'c_mammon_mini_n'), ('BOSS_CHART', 'c_dif_normal'), ('BOSS_LEVELS', 'dif_n1'), \
                            ('BOSS_COVER', 'dif_sphere_of'), ('BOSS_BEATEN', 'win'), ('BOSS_FRAME', 'c_select_waku'), ('BOSS_BACK', 'crest_bg'), ('BOSS_SPARK', 'effect_blue'):
            self.assertEqual(Art.asked[OF[number]], name)
        self.assertEqual(len(sprites), OF['BOSS_SPARK'] + 3)
        self.assertEqual(len(L.BOSSES), OF['BOSSES'])
        self.assertEqual([L.NODE, L.NODE + 6, L.NODE + 9, L.NODE + 12], [constant('STORY_NODE', STORY) + OF[n] for n in ('FILL_BOSS_NAME', 'FILL_COVER', 'FILL_BEATEN', 'FILL_OF_CHART')])

    def test_the_maps(self):
        for n in 0, 1:
            animations, sprites, more = screen(lambda arts: L.world(arts, L.Words(program()), Letters(), n))
            self.assertEqual([a.clip for a in animations[:OF['MAP_NOBODY'] + 1]], ['map_select_' + L.MAPS[n], 'title_map', 'window_p1', 'window_linlcel', 'select_waku', 'select_decide', 'select_txt', 'select_txt', 'q_window_off'])
            self.assertEqual(len(sprites), OF['MAP_WORDS'] + 14)
            for number, name in ('WINDOW_TREASURE', 'i_nec00'), ('WINDOW_COMBO', 'cd_num0'), ('WINDOW_JEWEL', 'jewel01'), ('WINDOW_BAR', 'w_gage'), ('WINDOW_WAITS', 'try'), \
                                ('WINDOW_OPEN', 'ly_n_of'), ('WINDOW_PIECE', 'g_normal'), ('WINDOW_NAME', 'dn%d_default1' % (n + 1)):
                self.assertEqual(Art.asked[OF[number]], name)
            self.assertEqual([a[5:] for a in Art.asked if a.startswith('said')], ['place %d' % (16 * n + k) for k in range(14)])
            places = struct.unpack('<28h', more)
            self.assertEqual(places[14:18], (100 * (n + 1), 0, 100 * (n + 1), 10))
            self.assertEqual(places[:2], (100 * (n + 1) - 10, -5))

    def test_what_goes_is_past_the_loop(self):
        # these clips jump back before their end; the arcade's program goes to `finish` and `escape` by itself
        map_, *_ = screen(lambda arts: L.world(arts, L.Words(program()), Letters(), 0))
        result, *_ = screen(lambda arts: L.outcome(arts, L.Words(program()), Letters(), 0))
        for animations in map_, result:
            for a in animations:
                self.assertEqual(getattr(a, 'through', False), (a.clip, a.first) in {('select_txt', 151), ('boss_crest', 151), ('boss_crest', 172), *(('jewel%02d' % k, 180) for k in range(1, 13))}, a)

    def test_the_results(self):
        animations, sprites, more = screen(lambda arts: L.outcome(arts, L.Words(program()), Letters(), 0))
        clips = [a.clip for a in animations]
        self.assertEqual(clips[:OF['GAME_JEWEL']], ['title_result', 'window_p1', 'window_linlcel', 'bocoboco', 'combo', 'boss_crest', 'boss_crest', 'boss_crest', 'crest_get', 'level_up', 'lincle_get',
                                                    'quartz_complete', 'q_window_off'])
        self.assertEqual([clips[OF[n]] for n in ('GAME_JEWEL', 'GAME_JEWEL_GOES')], ['jewel01'] * 2)
        self.assertEqual(len(clips), OF['GAME_JEWEL_GOES'] + 12)
        kinds = 3                                       # of a level's words, without those of a helper
        self.assertEqual(len(sprites), OF['GAME_BRINGS'] + kinds - 1)
        words = struct.unpack('<%dH' % (len(more) // 2), more)
        self.assertEqual(len(words), 1 + OF['SAYINGS'] + L.LEVELS_OF)
        self.assertEqual((words[0], words[1 + OF['SAYS_COME']], words[1 + OF['SAYS_DERA']]), (7, 0, 7 * len('got ')))
        brings = words[1 + OF['SAYINGS']:]
        self.assertEqual([(n, v) for n, v in enumerate(brings) if v], [(2, 1), (6, 2)])

    def test_the_places(self):
        waits = re.search(r'kingdom_waits\[2\].*?= \{(.*?)\n\};', RULES, re.S)[1]
        rows = [[int(e) for e, upto in re.findall(r'\{ (\d+), (\d+) \}', row) if int(upto)] for row in re.findall(r'\{ (\{ \d+, \d+ \}(?:, \{ \d+, \d+ \}){3}) \}', waits)]
        self.assertEqual(rows, [list(range(first, first + count)) for first, count in L.WAITING])
        self.assertEqual((len(L.BEHIND), len(L.FIELDS), len(L.ENEMIES), len(set(L.ENEMIES))), (14, 14, sum(c for _, c in L.WAITING), 47))
        for fight in False, True:
            animations, sprites, more = screen(lambda arts: L.lair(arts, 6, fight))
            self.assertEqual([(a.first, a.last) for a in animations[1:4]], [(0, 60), (60, 90), (90, 100)])
            self.assertEqual((len(animations), len(sprites), struct.unpack('<8h', more)), (13, 0, (35, 50) * 4))
        self.assertEqual([int(n) for n in re.search(r'length\[\] = \{ ([\d, ]+) \}', PLAY)[1].split(',')], [b + 1 - a for a, b in L.MOTIONS])


class Files(unittest.TestCase):
    def test_as_many_as_the_runtime_has_places_for(self):
        with mock.patch.object(L, 'container', lambda mould, *parts: b'made'), mock.patch.object(L, 'Letters', Letters):
            made = screen(lambda arts: L.made(b'', arts, program()))
        self.assertEqual(list(made), ['kingdom%d.if' % n for n in range(constant('KINGDOM_FILES', TABLES))])
        self.assertEqual([OF[n] for n in ('KINGDOM_FILE_MAP', 'KINGDOM_FILE_RESULT', 'KINGDOM_FILE_LAIR', 'KINGDOM_FILE_FIELD')], [1, 3, 5, 5 + len(L.WAITING)])

    def test_words_only_from_the_version_that_is_known(self):
        self.assertEqual((L.Words(program()).at(L.SAYS[0]), L.Words(program()).by(L.BRINGS + 8)), ('word 0', 'level 2'))
        other = L.Words(program() + b'\0')
        self.assertEqual((other.at(L.SAYS[0]), other.by(L.BRINGS + 8), L.Words(b'').at(L.SAYS[0])), ('', '', ''))


class Runtime(unittest.TestCase):
    def test_the_fight(self):
        with tempfile.TemporaryDirectory() as t:
            exe = Path(t) / 'test'
            subprocess.run(['gcc', '-m32', '-std=gnu11', '-w', '-I', OFFDISC, OFFDISC / 'test_kingdom_play.c', '-o', exe], check=True)
            subprocess.run([exe], check=True)

    def test_the_banks(self):
        choice, result = lincle_sounds.EFFECTS[1:]
        self.assertEqual([choice[OF[n] - 0x20001] for n in ('KINGDOM_CHART', 'KINGDOM_BOSS_CHOSEN')], [2240, 1606])
        names = 'GAME_NEXT', 'GAME_FIGHTS', 'GAME_BEATS', 'GAME_BEATS_BOSS', 'GAME_JEWELS', 'GAME_JEWEL_GOT', 'GAME_ALL_JEWELS', 'GAME_LEVEL_UP', 'GAME_PIECE_GOT', 'GAME_SEAL_BROKEN'
        self.assertEqual([result[OF[n] - 0x20001] for n in names], [3280, 3520, 3764, 3768, 3920, 4000, 3440, 3840, 4080, 3767])
        self.assertEqual([lincle_sounds.BANKS[1][n & 0xffff] for n in (OF['KINGDOM_MOVES'], OF['KINGDOM_CHOSEN'], constant('GAME_COUNTS', SCREENS))], [2080, 1760, 1360])
        self.assertEqual([lincle_sounds.STREAMS['party%d' % n] for n in range(OF['KINGDOM_MUSIC_MAP'], OF['KINGDOM_MUSIC_BOSSES'] + 1)], [1134, 1135, 1136, 1137, 1127])


if __name__ == '__main__':
    unittest.main()
