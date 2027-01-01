"""PARTY MODE's play screen: its pictures (sirius_party_play.py) and what it does (offdisc/party_play.c)."""
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

import native_anim as N
import sirius_party_play as P

OFFDISC = Path(__file__).resolve().parents[1] / 'offdisc'
PLAY = (OFFDISC / 'party_play.c').read_text(encoding='utf-8')
GREY, RED, GREEN = (90, 90, 90, 255), (255, 0, 0, 255), (0, 255, 0, 255)


def picture(size, colour, box=None):
    from PIL import Image
    image = Image.new('RGBA', size)
    image.paste(colour, box or (0, 0, *size))
    return image


def record(image, start, end, at=(0, 0), alpha=(), zoom=100):
    return N.Record(N.SPRITE, image if isinstance(image, N.Sprite) else N.Sprite(image), 0, start, end, (0, 0), [[(start, *at, 0)], [(start, zoom, zoom, 0)], list(alpha), []])


def seen(animation, tick, size=P.WINDOW):
    """An animation's still pictures as the game would draw them."""
    from PIL import Image
    whole = Image.new('RGBA', size)

    def draw(records, tick, dx, dy):
        for r in reversed(records):
            if r.start <= tick < r.end:
                x, y = r.keys[0][0][1] - r.pivot[0] + dx, r.keys[0][0][2] - r.pivot[1] + dy
                if r.kind == N.ANIMATION:
                    draw(r.what.records, tick - r.start, x, y)
                else:
                    layer = Image.new('RGBA', size)
                    layer.paste(r.what.image, (x, y))
                    whole.alpha_composite(layer)
    draw(animation.records, tick, 0, 0)
    return whole


class PartyPlay(unittest.TestCase):
    def test_program(self):
        with tempfile.TemporaryDirectory() as t:
            exe = Path(t) / 'play'
            subprocess.run(['gcc', '-m32', '-std=gnu11', '-w', '-I', OFFDISC, OFFDISC / 'test_party_play.c', '-o', exe], check=True)
            subprocess.run([exe], check=True)

    def test_both_know_the_same(self):
        self.assertIn('#define PLAY_FRAME %d ' % P.PLACE, PLAY)
        self.assertIn('PLAY_FRAME << 16 | %d)' % P.FIRST, PLAY)
        self.assertIn('node[0] == %d' % P.OURS, PLAY)
        self.assertEqual(P.BEHIND, P.OURS + 1)
        self.assertIn('#define PLAY_STEPS %d\n' % P.STEPS, PLAY)
        names = re.search(r'enum \{ REACT_FAILED = (\d), REACT_CLEAR, REACT_FULL_COMBO, REACT_WAIT \}', PLAY)
        self.assertEqual(P.REACTIONS[int(names[1]):], ('FAILED', 'CLEAR_1', 'CLEAR_2', 'NEUTRAL'))

    def test_both_lanes_have_the_turntable_at_the_left(self):
        left, right = picture(P.LANE, GREY), picture(P.LANE, GREY)
        left.paste(RED, (0, 0, 30, P.LANE[1]))
        right.paste(RED, (P.LANE[0] - 30, 0, *P.LANE))
        for side, lane in enumerate((left, right)):
            self.assertEqual(P.turntable_left(lane, side).tobytes(), left.tobytes())

    def test_strips_make_the_picture_again(self):
        from PIL import Image
        image = picture((300, 100), RED, (10, 20, 60, 90))
        image.paste(GREEN, (200, 5, 290, 60))
        again, parts = Image.new('RGBA', image.size), P.strips(image)
        for x, y, part in parts:
            again.paste(part, (x, y))
        self.assertEqual(again.tobytes(), image.tobytes())
        self.assertLess(sum(p.width * p.height for *_, p in parts), 1.2 * (50 * 70 + 90 * 55))
        self.assertEqual(P.strips(picture((9, 9), (0, 0, 0, 0))), [])

    def test_poses_look_as_before(self):
        ground, one, two = N.Sprite(picture(P.WINDOW, GREY)), picture((100, 100), RED), picture((100, 100), GREEN)
        old = N.Animation([record(two, 8, 20, (30, 40)), record(one, 0, 8, (10, 20)), record(ground, 0, 12), record(ground, 12, 20)], 20)
        new = P.Cutter(N, P.WINDOW).animation(old)
        for tick in (0, 7, 8, 13, 19):
            self.assertEqual(seen(new, tick).tobytes(), seen(old, tick).tobytes())
        self.assertEqual([(r.start, r.end) for r in new.records], [(0, 8), (8, 20), (0, 20)])         # the ground is one record

    def test_who_stands_behind_the_booth_stays_there(self):
        booth, dancer = N.Sprite(picture(P.WINDOW, GREY, (0, 150, *P.WINDOW))), record(picture((60, 90), RED), 0, 20, (40, 100))
        dancer.keys[0].append((20, 44, 100, 0))         # she moves
        new = P.Cutter(N, P.WINDOW).animation(N.Animation([record(booth, 0, 20), dancer], 20))
        self.assertEqual(seen(new, 0).getpixel((60, 170)), GREY)
        self.assertEqual(seen(new, 0).getpixel((60, 120)), RED)

    def test_glows(self):
        glow, fade = N.Sprite(picture((200, 100), GREEN)), [(0, 100 << 8 | 80), (9, 100 << 8 | 30)]
        cutter = P.Cutter(N, P.WINDOW)
        half, = cutter.moving(record(glow, 0, 20, alpha=fade))
        self.assertEqual((half.what.image.size, half.keys[1]), ((100, 50), [(0, 200, 200, 0)]))
        cutter.stands.add(id(glow))                     # over itself: its own strips, not another picture
        parts = cutter.moving(record(glow, 0, 20, alpha=fade))
        self.assertTrue(len(parts) > 1 and all(r.keys[2] == fade for r in parts))


if __name__ == '__main__':
    unittest.main()
