import types
import unittest

try:
    from PIL import Image, ImageDraw
    import sirius_play as P
    import sirius_rest as R
    import sirius_traces as T
except ImportError:
    T = None


@unittest.skipIf(T is None, 'Pillow or numpy is not installed')
class Traces(unittest.TestCase):
    def test_a_picture_and_its_shape_have_the_place_s_size(self):
        picture, shape = T.lettering(Image.new('RGBA', (100, 20), (9, 8, 7, 255)), (50, 30))
        self.assertEqual((picture.size, shape.size), ((50, 30),) * 2)
        self.assertEqual((picture.getpixel((25, 15)), shape.getpixel((25, 15))), ((9, 8, 7, 255), T.WHITE))
        self.assertEqual((picture.getpixel((25, 1)), shape.getpixel((25, 1))), (T.BLACK,) * 2)

    def test_the_name_in_a_message_is_changed_and_its_line_centred(self):
        for framed in False, True:
            page = Image.new('RGBA', (640, 60), T.BLACK)
            draw, x, y = ImageDraw.Draw(page), 320, 20
            draw.rectangle((113, 0, 114, 59), (80, 170, 255, 255))                                      # a window's own edge
            draw.rectangle((260, y + 4, x + T.NAME_END - 1, y + 18), (255, 255, 255, 255))
            draw.rectangle((x + T.NAME_END + 4, y + 4, x + T.NAME_END + 20, y + 18), (250, 250, 250, 255))
            out = T.renamed((x, y), framed)(page)
            self.assertEqual(out.size, page.size)
            self.assertEqual(out.crop((0, 0, 640, y)).tobytes(), page.crop((0, 0, 640, y)).tobytes())
            if framed:
                self.assertEqual(out.getpixel((113, y + 5)), (80, 170, 255, 255))
            lit = [k for k in range(130, 640) if out.getpixel((k, y + 10))[0] > 200]
            self.assertGreater(lit[0], 260)
            self.assertLess(lit[-1], x + T.NAME_END + 20)

    def test_the_tables_name_screens_that_are_made(self):
        self.assertLessEqual({*T.CHANGES, *T.SAYINGS}, {*R.ART})
        self.assertEqual(len({s for _, s in T.RANKS.values()} | {*T.RANKS}), 2 * len(T.RANKS))
        for (left, top, right, bottom), _ in T.PANELS:
            self.assertTrue(0 <= left < right <= 640 and 58 <= top < bottom <= 428)

    def test_a_scroll_bar_is_only_its_middle(self):
        top, foot, left, right = T.BAR_PLACE
        image = Image.new('RGBA', (14, 270), (200, 0, 0, 255))                                          # ribbons all over
        image.paste((0, 0, 0, 0), (0, 40, 14, 230))
        for x in left, right - 1:
            image.paste((90, 170, 255, 255), (x, 40, x + 1, 230))
        out = T.plain_bar(image)
        self.assertEqual(out.getchannel('A').getbbox(), (left, top, right, foot))
        self.assertEqual({c for _, c in out.getcolors()}, {(0, 0, 0, 0), (90, 170, 255, 255)})

    def test_the_white_letters_of_a_page_are_kept_without_its_backdrop(self):
        page = Image.new('RGB', (4, 1), (70, 120, 187))
        page.putpixel((1, 0), (252, 252, 252))
        page.putpixel((2, 0), (255, 180, 180))
        self.assertEqual([*T.white(page, 50).tobytes()], [0, 255, 0, 0])

    def test_the_stage_s_sign_has_no_name_on_it(self):
        def image(name):
            out = Image.new('RGB', (298, 67), (30, 30, 30))
            at = 100 + 7 * P.STAGES.index(name[2:])
            ImageDraw.Draw(out).rectangle((at, 30, at + 5, 40), (255, 255, 255))
            return out
        sign = P.sign(types.SimpleNamespace(image=image)).convert('RGB')
        self.assertEqual(sign.getextrema(), ((30, 30),) * 3)


if __name__ == '__main__':
    unittest.main()
