import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import afp_native as A  # noqa: E402
import lane_beams as B  # noqa: E402
import native_anim as N  # noqa: E402

BEAM = B.Beam
LANES = 90, 52, 40                                      # the arcade's
COLOURS = (255, 0, 0), (0, 255, 0), (0, 0, 255)


def art(width, rows, colour):
    """A beam that stands on the bottom of its picture."""
    a = np.zeros((723, width, 4), np.uint8)
    a[723 - rows:] = (*colour, 255)
    return Image.fromarray(a)


def drawn(name, lane, zoom, opacity=1, blend=0, mask=None, shift=None):
    """A picture of 723 rows with its foot on the judge line, in the middle of the lane."""
    return A.Drawn((), name, (lane / 2, 724 - 723 * zoom[1] / 2), zoom, 0, opacity, (1, 1, 1), (0, 0, 0), blend, mask, None, shift)


def beam(frames, textures):
    """frames(lane, part) -> {clip frame: Drawn}"""
    b = BEAM.__new__(BEAM)
    b.textures = textures
    b.parts = [(sorted(frames(lane, part).items()), lane, width / (lane + 2)) for lane, (part, width, _) in zip(LANES, B.PARTS)]
    return b


def narrowing(rows=480, blend=0):
    """As most of the arcade's: up in three frames, then narrower and fainter in four."""
    def frames(lane, part):
        out = {n: drawn(part, lane, (1, n / 3), blend=blend) for n in (1, 2)}
        out.update({n: drawn(part, lane, (1, 1), blend=blend) for n in (3, 4, 5)})
        out.update({n: drawn(part, lane, (v, 1), v, blend) for n, v in ((6, .8), (7, .6), (8, .4), (9, .2))})
        return out
    return beam(frames, {part: art(lane, rows, colour) for lane, colour, (part, _, _) in zip(LANES, COLOURS, B.PARTS)})


def at(keys, tick, k):
    """A key list's value as the game reads it."""
    before = [key for key in keys if key[0] <= tick][-1]
    after = next((key for key in keys if key[0] > tick), before)
    return before[k] if after is before else before[k] + (after[k] - before[k]) * (tick - before[0]) / (after[0] - before[0])


class LaneBeams(unittest.TestCase):
    def test_a_beam_opens_stands_and_closes_as_the_arcades(self):
        native = N.Native(B.container(narrowing()))
        self.assertEqual(native.file.sizes, [(128, 256)])       # small: it is loaded beside a song's samples
        self.assertEqual(len(native.sprites), 3)
        for animation, (_, width, left) in zip(native.animations, B.PARTS):
            r, = animation.records
            self.assertEqual((animation.length, r.start, r.end, r.blend), (60, 3, 12, 2))
            self.assertEqual(r.keys[0], [(3, left, 256, 0)])
            self.assertEqual(r.pivot[1], r.what.size[1])        # it grows from the line ..
            self.assertLessEqual(abs(2 * r.pivot[0] - r.what.size[0]), 2)       # .. and narrows to its middle
            self.assertTrue(all(abs(at(r.keys[1], t, 2) - high) < 1 for t, high in zip(range(3, 12), (33.3, 66.7, *[100] * 7))))
            self.assertEqual([round(at(r.keys[1], t, 1)) for t in range(3, 12)], [100, 100, 100, 100, 100, 80, 60, 40, 20])
            level = [(t, v & 255, v >> 8) for t, v in r.keys[2]]
            self.assertEqual([round(at(level, t, 1)) for t in range(3, 12)], [100, 100, 100, 100, 100, 80, 60, 40, 20])
            self.assertTrue(all(own + under == 100 for _, own, under in level))     # over the lane, not added to it
            self.assertAlmostEqual(r.what.size[1], 480 * B.LANE / B.STAGE, delta=2)

    def test_an_added_beam_is_added(self):
        r = N.Native(B.container(narrowing(blend=8))).animations[0].records[0]
        self.assertEqual([(t, v & 255, v >> 8) for t, v in r.keys[2]], [(3, 100, 100), (7, 100, 100), (11, 20, 100)])

    def test_pictures_that_change_are_kept_once_each_at_the_size_they_are_held_in(self):
        shift = {'turn': (1 / 3, 0, 0)}                         # one picture in two hues

        def frames(lane, part):
            return {n: drawn('ab'[n % 2], lane, (z, z), blend=8, mask=(0, 0, lane, 724), shift=shift.get(part))
                    for n, z in ((1, .9), (2, .8), (3, .6), (4, .5))}
        b = beam(frames, {'a': art(60, 400, (255, 0, 0)), 'b': art(60, 300, (255, 0, 0))})
        images = B.Kept(b).images
        self.assertEqual(len(images), 4)
        self.assertEqual(tuple(np.asarray(images['a', shift['turn']])[-3, 10, :3]), (0, 255, 0))
        native = N.Native(B.container(b))
        for animation in native.animations:
            self.assertEqual([(r.start, r.end) for r in animation.records], [(3, 4), (4, 5), (5, 6), (6, 7)])
            self.assertEqual([round(r.keys[1][0][2] / 10) for r in animation.records], [15, 16, 10, 10])
            self.assertTrue(all(abs(r.keys[0][0][2] - 256) <= 1 for r in animation.records))        # on the line

    def test_what_a_held_key_shows(self):
        lanes = B.held(B.container(narrowing()))
        self.assertEqual([lane.size for lane in lanes], [(width, B.TALLEST) for _, width, _ in B.PARTS])
        for lane, colour in zip(lanes, COLOURS):
            pixels = np.asarray(lane)
            self.assertEqual(tuple(pixels[-3, lane.width // 2, :3]), colour)
            self.assertEqual(int(pixels[:80].max()), 0)

    def test_a_clip_of_several_pictures_is_refused(self):
        clips = mock.Mock(**{'traced.return_value': [[drawn('x', 90, (1, 1))] * 2]})
        with mock.patch.object(B.X, 'open_layers', return_value=mock.Mock(r=mock.Mock(swfs={}))), mock.patch.object(B.A, 'Clips', return_value=clips):
            self.assertRaises(ValueError, B.Beam, 'beam00.ifs')

    def test_build_keeps_ids_and_other_tools_lines(self):
        with tempfile.TemporaryDirectory() as d:
            graphic, megamix = Path(d) / 'c' / 'data' / 'graphic', Path(d) / 'm'
            graphic.mkdir(parents=True)
            (megamix / 'custom').mkdir(parents=True)
            (megamix / 'custom' / 'catalog.txt').write_text('MMCA1\n3 1 1 0 0 custom/compiled/x.bin Lane cover 000\n5 62 1 0 0 custom/compiled/y.bin Turntable\n')
            for n in ('beam00', 'beam00_long', 'beam00_short', 'beam00_veryshort', 'beam09'):
                (graphic / (n + '.ifs')).write_bytes(n.encode())
            rows = {'beam00': 480, 'beam00_short': 400, 'beam00_veryshort': 200, 'beam09': 300}
            source = mock.Mock(side_effect=lambda p: narrowing(rows[p.stem]))
            with mock.patch.object(B, 'Beam', source):
                for _ in range(2):
                    made = B.build(Path(d) / 'c', megamix, lambda s: None)
            self.assertEqual(source.call_count, 4)              # kept the second time, and no beam00_long
            lines = (megamix / 'custom' / 'catalog.txt').read_text().splitlines()
            self.assertEqual([l.split()[:2] for l in lines[1:]], [['3', '1'], ['4', '1'], ['4', '10'], ['5', '62'], ['6', '1'], ['7', '1']])
            self.assertTrue(all(' Lane beam 00' in l for l in (lines[2], lines[5], lines[6])))
            self.assertEqual(sorted(made), sorted(p.name for p in (megamix / 'custom' / 'compiled').glob('*.bin')))


if __name__ == '__main__':
    unittest.main()
