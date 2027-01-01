"""Resort Anthem's stage result: NEW RECORD (new_record.c), and the picture behind a good one."""
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

import resort_screens as R

OFFDISC = Path(__file__).resolve().parents[1] / 'offdisc'


class NewRecord(unittest.TestCase):
    def test_rules(self):
        with tempfile.TemporaryDirectory() as t:
            exe = Path(t) / 'record'
            subprocess.run(['gcc', '-m32', '-std=gnu11', '-w', '-I', OFFDISC, OFFDISC / 'test_new_record.c', '-o', exe], check=True)
            subprocess.run([exe], check=True)

    def test_its_pictures_are_in_the_order_they_are_asked_for(self):
        text = (OFFDISC / 'new_record.c').read_text()
        self.assertEqual(int(re.search(r'RECORD_PICTURES \(2u<<16\|(\d+)\)', text)[1]), R.RECORD_FIRST)
        for name, at in (('ec_nplay', 0), ('ec_fcr', 6), ('lv_aaas', 9), ('nr_yaji', 17), ('nr_exsco', 18), ('nr_misscount', 19), ('score0', 20)):
            self.assertEqual(R.RECORD_LINES.index(name), at)
        self.assertEqual(R.RESULT.index('new_rec_1p'), int(re.search(r'RECORD_CLIP (\d+)', text)[1]))

        self.assertEqual(len(R.RECORD_LINES), int(re.search(r'RECORD_EXHARD = (\d+)', text)[1]))

    def test_the_persons_picture_is_where_the_clip_has_its_own(self):
        """It covered every plate (image of 1 Jan 2027)."""
        from types import SimpleNamespace
        from native_anim import CALLBACK, SPRITE, Animation, Record, Sprite
        from PIL import Image
        plain, plate = (Sprite(Image.new('RGBA', size)) for size in ((16, 16), (157, 23)))
        record = lambda what: Record(SPRITE, what, 2, 1, 271, (8, 8), [[(1, 320, 240, 0)], [(1, 8000, 6000, 0), (9, 4000, 3000, 0)], [], []])
        clip = Animation([record(plain), record(plate), record(plain), record(plain)], 270)
        art = SimpleNamespace(pictures=SimpleNamespace(made={(None, 1): plain, ('1p_bad', 1): plate}))
        R.behind(art, clip, R.PERSON, (640, 480))
        self.assertEqual([(r.kind, r.what) for r in clip.records], [(SPRITE, plain), (SPRITE, plate), (CALLBACK, R.PERSON), (CALLBACK, R.PERSON)])
        self.assertEqual((clip.records[2].pivot, clip.records[2].keys[1]), ((320, 240), [(1, 200, 200, 0), (9, 100, 100, 0)]))


if __name__ == '__main__':
    unittest.main()
