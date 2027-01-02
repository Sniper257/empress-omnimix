import math
import unittest

import afp_native as V


class Lines(unittest.TestCase):
    def test_few_keys_stay_close(self):
        eased = {t: (300 * (1 - math.exp(-t / 8)), 5.) for t in range(60)}
        keys = V.lines(eased, .5)
        self.assertLess(len(keys), 20)
        self.assertEqual((keys[0][0], keys[-1][0]), (0, 59))
        for (a, x, _), (b, y, _) in zip(keys, keys[1:]):
            for t in range(a, b + 1):
                self.assertLessEqual(abs(x + (y - x) * (t - a) / (b - a) - eased[t][0]), 1.01)

    def test_what_stands_still_has_one_key(self):
        self.assertEqual(V.lines({t: (7.2,) for t in range(5, 300)}, .5), [(5, 7)])
        self.assertEqual(V.lines({4: (1,)}, .5), [(4, 1)])

    def test_rests_are_exact(self):
        """In to a place, 200 frames there, out again: no pixel off while it stands, wherever the way in ends."""
        for end in (103, 102.5, 7.49):
            path = {t: (end - 60 * .8 ** t if t < 40 else end if t < 240 else end - (t - 240) * 3,) for t in range(260)}
            keys = V.lines(path, .5)
            self.assertLess(len(keys), 14)
            for t in range(40, 241):
                (a, x), (b, y) = [k for k in keys if k[0] <= t][-1], next((k for k in keys if k[0] > t), keys[-1])
                self.assertEqual(int(x + (y - x) * (t - a) / max(1, b - a)), math.floor(end + .5), (end, t))

    def test_turns_do_not_jump(self):
        self.assertEqual(V.unwound({0: 170, 1: -175, 2: -160}), {0: 170, 1: 185, 2: 200})


class Places(unittest.TestCase):
    def corners(self, turn, wide, high):
        c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
        return [(100 + x * wide * c - y * high * s, 50 + x * wide * s + y * high * c) for x, y in ((0, 0), (20, 0), (0, 10), (20, 10))]

    def test_zoom_turn_and_mirror(self):
        for turn, wide, high in ((0, 1, 1), (30, 2, .5), (-90, 1, -1)):
            _, zoom, found, slant = V.placed(self.corners(turn, wide, high), (20, 10))
            self.assertAlmostEqual(zoom[0], wide)
            self.assertAlmostEqual(zoom[1], high)
            self.assertAlmostEqual(found, turn)
            self.assertAlmostEqual(slant, 0)


class Records(unittest.TestCase):
    def test_a_fading_picture(self):
        from PIL import Image
        pictures = V.Pictures({'a': Image.new('RGBA', (20, 10), (255, 0, 0, 255)), 'wide': Image.new('RGBA', (1050, 100))})
        self.assertEqual(pictures.shrink, {'wide': .5})
        part = {t: V.Drawn(((1, 1),), 'a', (30 + t, 40), (1, 1), 0, t / 10, (1, 1, 1), (0, 0, 0), 0) for t in range(11)}
        record, = V.made(pictures, part, 11, 'a', (1, 1, 1), (0, 0, 0), 0, None, True)
        self.assertEqual((record.blend, record.start, record.end, record.pivot), (V.MIXED, 0, 12, (10, 5)))
        self.assertEqual(record.keys, [[(0, 30, 40, 0), (10, 40, 40, 0)], [], [(0, 100 << 8), (10, 100)], []])
        added, = V.made(pictures, part, 20, 'a', (1, 1, 1), (0, 0, 0), 8, None, True)
        self.assertEqual((added.end, added.keys[2]), (11, [(0, 100 << 8), (10, 100 | 100 << 8)]))

    def test_an_enlarged_picture_with_odd_sides_stands_by_its_middle(self):
        from PIL import Image
        pictures = V.Pictures({'odd': Image.new('RGBA', (21, 11), (255, 0, 0, 255))})
        part = {t: V.Drawn(((1, 1),), 'odd', (100, 50), (4, 4), 0, 1, (1, 1, 1), (0, 0, 0), 0) for t in range(5)}
        record, = V.made(pictures, part, 5, 'odd', (1, 1, 1), (0, 0, 0), 0, None, True)
        self.assertEqual((record.pivot, record.keys[0], record.keys[1]), ((10, 5), [(0, 98, 48, 0)], [(0, 400, 400, 0)]))
        turned, = V.made(pictures, {t: V.replace(d, turn=90.) for t, d in part.items()}, 5, 'odd', (1, 1, 1), (0, 0, 0), 0, None, True)
        self.assertEqual(turned.keys[0], [(0, 102, 48, 0)])

    def test_black_rows_stay_black_when_a_picture_is_halved(self):
        from PIL import Image
        ground = Image.new('RGBA', (640, 480), (90, 60, 30, 255))
        for y in range(0, 480, 2):
            ground.paste((0, 0, 0, 255), (0, y, 640, y + 1))
        ground.paste((90, 90, 30, 255), (400, 1, 640, 2))
        pictures = V.Pictures({'ground': ground}, ('ground',))
        part = {t: V.Drawn(((1, 1),), 'ground', (320, 240), (1, 1), 0, 1, (1, 1, 1), (0, 0, 0), 0) for t in range(5)}
        comb, lit = sorted(V.made(pictures, part, 5, 'ground', (1, 1, 1), (0, 0, 0), 0, None, True), key=lambda r: r.order, reverse=True)
        self.assertEqual((lit.what.image.size, lit.what.image.getpixel((5, 5)), lit.keys[1]), ((320, 240), (90, 60, 30, 255), [(0, 200, 200, 0)]))
        self.assertEqual((comb.what.image.size, comb.keys[0], comb.keys[1]), ((V.STRIP, 480), [(0, 320, 240, 0)], [(0, 800, 100, 0)]))
        self.assertEqual([comb.what.image.getpixel((3, y)) for y in (0, 1, 478, 479)], [(0, 0, 0, 255), (0, 0, 0, 0)] * 2)

    def test_a_shade_of_even_rows_keeps_all_of_them(self):
        from PIL import Image
        shade = Image.new('RGBA', (640, 240))
        for y in range(240):
            shade.paste((y, y // 2, 0, 255), (0, y, 640, y + 1))
        pictures = V.Pictures({'shade': shade}, ('shade',))
        made = pictures.sprite('shade')
        self.assertEqual((made.image.size, made.alone), ((V.STRIP, 240), True))
        self.assertEqual([made.image.getpixel((40, y)) for y in (0, 1, 239)], [shade.getpixel((0, y)) for y in (0, 1, 239)])

    def test_a_loop_goes_on_without_a_gap(self):
        from native_anim import Animation
        part = Animation(length=240)
        record = V.looped(part, 120)
        shown, left = [], [(record, 0)]
        while left:
            r, at = left.pop()
            if r.what is part:
                shown.append((at + r.start, at + r.end))
            else:
                left += [(inner, at + r.start) for inner in r.what.records]
        shown.sort()
        self.assertEqual(shown[0][0], 120)
        self.assertTrue(all(a[1] == b[0] for a, b in zip(shown, shown[1:])))
        self.assertTrue(V.LONG - 12 * 240 < shown[-1][1] < 32767)

    def test_a_clip_that_goes_round_ends_before_the_frame_that_says_so(self):
        from types import SimpleNamespace as Some
        said = lambda action: Some(bytecode=Some(actions=[action]))
        clip = lambda label, action: Some(labels=label, tags=[Some(), Some(), said(action)], frames=[Some(start_tag_offset=k, num_tags=1) for k in range(3)])
        self.assertEqual(V.turning(clip({'loop': 1}, "PUSH 'loop' deepGotoAndPlay")), 2)
        self.assertIsNone(V.turning(clip({'loop': 1}, 'setMask')))
        self.assertIsNone(V.turning(clip({}, "PUSH 'loop'")))



class Through(unittest.TestCase):
    def test_what_only_the_program_goes_to_is_read_without_the_clips_jumps(self):
        from types import SimpleNamespace as O
        script = lambda *actions: O(bytecode=O(actions=list(actions)))
        hide, jump = script('hide the guide'), script("goto 'loop'")
        clip = O(exported_name='a', labels={'loop': 1, 'finish': 3}, tags=[hide, O(), jump, O()], frames=[O(start_tag_offset=k, num_tags=1) for k in range(4)])
        clips = V.Clips.__new__(V.Clips)
        clips.r, clips.frames = O(swfs={'a': clip}), {}

        def traced(name, through=False, own=V.Clips.traced):
            if through:
                return own(clips, name, True)
            clips.frames[name] = [hide.bytecode.actions[:], jump.bytecode.actions[:]]
            return clips.frames[name]
        clips.traced = traced
        before = clips.traced('a')
        self.assertEqual(clips.traced('a', True), [['hide the guide'], []])
        self.assertEqual((jump.bytecode.actions, clips.frames['a']), (["goto 'loop'"], before))


if __name__ == '__main__':
    unittest.main()
