"""Lincle's song select: the numbers of its pictures (lincle_select.py) against the runtime's (offdisc/select_badges.c) and the launcher's."""
import re
import unittest
from pathlib import Path

from PIL import Image

import lincle_menus
import lincle_select as L
import resort_select as W
import sirius_menus as M
from native_anim import CALLBACK, SPRITE, Animation, Record, Sprite

OFFDISC = Path(__file__).resolve().parents[1] / 'offdisc'
BADGES, LAUNCHER = ((OFFDISC / name).read_text(encoding='utf-8') for name in ('select_badges.c', 'launcher/main.c'))


def constant(name, of=BADGES):
    """A #define's number, sprites of container 303 without its number."""
    value = re.search(r'#define %s (.+?)(?:\s{2,}|\t|$)' % name, of, re.M)[1].strip('()')
    return sum(int(v, 0) & 0xffff if re.match(r'\d', v) else constant(v, of) for v in (re.sub(r'u$', '', v) for v in value.split('+')))


class Art:
    """Pictures that say their names."""
    def image(self, name):
        image = Image.new('RGBA', (40, 60))
        image.info['name'] = name
        return image


class LincleSelect(unittest.TestCase):
    def test_pictures_have_the_runtimes_numbers(self):
        self.assertEqual(M.FIRST_NEW, constant('LOOK_LEVELS'))
        names = [i.info.get('name') for i in L.panel_pictures(Art())]
        bar = constant('LOOK_BAR') - constant('LOOK_LEVELS')
        self.assertEqual([names[12 * k:12 * k + 12] for k in range(4)], [['n_%s%02d' % (c, n) for n in W.LEVELS] for c in 'wnha'])
        self.assertEqual(bar, 60)
        rest, dark = names[bar:], constant('LINCLE_DARK')
        self.assertEqual((rest[:3], rest[dark:dark + 3], dark), (['normal_on', 'hyper_on', 'another_on'], ['normal_of', 'hyper_of', 'another_of'], len(L.NAMES) + 1))
        at = {n: constant(n) - constant('LOOK_BAR') for n in ('LINCLE_SIGNS', 'LOOK_CN', 'LINCLE_FOLDER', 'LINCLE_PLAYED')}
        self.assertEqual((at['LINCLE_SIGNS'], rest[at['LOOK_CN']]), (2 * dark, 'list_cn'))
        self.assertEqual(at['LOOK_CN'] - at['LINCLE_SIGNS'], len(lincle_menus.KANJI))
        self.assertEqual(rest[at['LINCLE_FOLDER']:], ['n_normal', 'n_hyper', 'n_another', 'su_failed', 'su_clear'])
        self.assertEqual(constant('LINCLE_PLAYERS') - constant('LOOK_BAR'), len(rest))
        self.assertEqual(at['LINCLE_PLAYED'], len(rest) - 2)

    def test_callbacks(self):
        self.assertEqual((L.PANEL, L.ROAD), (constant('LOOK_PANEL'), constant('LOOK_ROAD')))
        self.assertEqual(M.PANEL_DRAW, L.PANEL)
        self.assertEqual(W.LEFT, constant('RESORT_TEXT'))
        self.assertLess(L.PANEL_BEGINS, 0)

    def test_step_up_has_no_ribbons(self):
        # the arcade's list there is another one than song select's, without them (bm2dx.dll 10023da0); they would lie over the road's words
        source = Path(L.__file__).read_text(encoding='utf-8')
        self.assertIn("if kind != 'stepup' else []", source)

    def test_plates_carry_the_games_names(self):
        plate = Sprite(Image.new('RGBA', (4, 4)))

        class Clips:
            def animation(self, clip):
                return Animation([Record(SPRITE, plate, 2, 0, 121, (0, 0), [[(0, 0, 0, 0)], [], [], []])], 121)
        name = lambda n, x: M.still(n, x, 504, kind=CALLBACK)
        own = [Animation([name(5, 171)]), Animation([name(6, 472), name(5, 171)]), Animation([name(6, 472)]), Animation([name(6, 472), name(5, 171)])]
        L.plates(Clips(), own, M.still(plate, 0, 0))
        where = [[(r.what, r.keys[0][0][1]) for r in a.records if r.kind == CALLBACK] for a in own]
        self.assertEqual(where, [[(5, 175)], [(5, 175), (6, 544)], [(6, 183)], [(5, 175)]])

    def test_a_chosen_song_ends_in_white_then_black(self):
        """The white lies over the game's texts, the black over both."""
        from types import SimpleNamespace
        white, back = (Sprite(Image.new('RGBA', (4, 4))) for _ in range(2))
        art = SimpleNamespace(pictures=SimpleNamespace(made={(None, 1): white, ('bg', 1): back}),
                              animation=lambda clip: Animation([M.still(white, 0, 0, 151, 181), M.still(back, 0, 0, 0, 181)], 180))
        clip = W.decided(art, 'stage', L.AFTER)[30]
        L.into_black(clip)
        self.assertEqual([r.what for r in clip.records[1:]], [white, *(M.LOOK_TEXT + k for k in range(3)), back])
        self.assertEqual({r.end for r in clip.records}, {181 + L.FADE})
        over = clip.records[0]
        self.assertEqual((over.start, clip.length, over.keys[2][-1]), (180, 180 + L.FADE, (179 + L.FADE, 100)))

    def test_score_card_is_resort_anthems_a_little_higher(self):
        table = LAUNCHER[LAUNCHER.index('RESORT_CARD[][3]'):]
        rows = [[int(v, 0) for v in m] for m in re.findall(r'\{ (-?\w+), (-?\w+), (-?\w+) \}', table[:table.index('};')])]
        change = re.search(r'LINCLE_CARD\[.*?\{(.*?)\}', table, re.S)[1]
        change = {int(k): eval(v) for k, v in re.findall(r'\[(\d+)\] = ([-0-9x* ]+)', change)}
        self.assertEqual({rows[k][0] for k in change}, {0x22b700, 0x2a9da4, 0x2613c4, 0x2613dc, 0x2613e4, 0x2613ec, 0x2613f4, 0x261404})
        self.assertEqual({v for k, v in change.items() if rows[k][0] < 0x262000 and rows[k][0] > 0x261000}, {L.CARD_BAR[1] - W.CARD_BAR[1]})
        self.assertEqual((change[1], change[6]), (-6, -6 << 16))

    def test_the_marker_is_the_arcades_in_the_middle(self):
        light = lambda name: type('A', (), {'image': lambda self, n: Image.new('RGBA', (15, 15), 'red')})()
        self.assertEqual(L.marker(light).size, L.MARKER)

    def test_the_signs_of_beginner_are_as_large_as_the_panel_takes_them(self):
        image = lincle_menus.kanji(type('A', (), {'image': lambda self, n: Image.new('RGBA', (16, 14), 'white')})(), 'easy')
        self.assertEqual(image.size, (32, 28))


if __name__ == '__main__':
    unittest.main()
