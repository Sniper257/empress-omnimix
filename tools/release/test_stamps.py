import os
import tempfile
import unittest
from pathlib import Path

from stamps import Stamps, content_print


class StampsTest(unittest.TestCase):
    def test_a_result_is_kept_until_its_source_or_converter_changes(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            src, tool = d / 'exp01.ifs', d / 'tool.py'
            src.write_bytes(b'art')
            tool.write_text('v1')
            s = Stamps(d / 'out', 'x', [tool])
            self.assertIsNone(s.get(src))
            s.put(src, ['a.bin', 3])
            s.save()
            self.assertEqual(Stamps(d / 'out', 'x', [tool]).get(src), ['a.bin', 3])
            self.assertIsNone(Stamps(d / 'out', 'x', [tool], b'other cover').get(src))
            os.utime(src, ns=(1, 1))                                    # copied: another date, the same content
            self.assertEqual(Stamps(d / 'out', 'x', [tool]).get(src), ['a.bin', 3])
            src.write_bytes(b'new')
            self.assertIsNone(Stamps(d / 'out', 'x', [tool]).get(src))
            s = Stamps(d / 'out', 'x', [tool])
            s.put(src, ['b.bin', 3])
            s.save()
            tool.write_text('v2')
            self.assertIsNone(Stamps(d / 'out', 'x', [tool]).get(src))

    def test_a_print_is_of_the_content_but_not_a_macs_files(self):
        with tempfile.TemporaryDirectory() as d:
            song = Path(d) / '1001'
            song.mkdir()
            (song / '1001.1').write_bytes(bytes(300000))
            first = content_print(song)
            (song / '._1001.1').write_bytes(b'mac')
            self.assertEqual(content_print(song), first)
            (song / '1001.1').write_bytes(bytes(299999) + b'x')
            self.assertNotEqual(content_print(song), first)

    def test_results_of_an_earlier_converter_with_the_same_output_are_kept(self):
        with tempfile.TemporaryDirectory() as d:
            src = Path(d) / 'a.ifs'
            src.write_bytes(b'x')
            old = Stamps(d, 'test', [], b'v1')
            old.put(src, 7)
            old.save()
            self.assertIsNone(Stamps(d, 'test', [], b'v2').get(src))
            again = Stamps(d, 'test', [], b'v2', same=[old.code])
            self.assertEqual(again.get(src), 7)
            again.save()
            self.assertEqual(Stamps(d, 'test', [], b'v2').get(src), 7)

    def test_sources_not_seen_this_run_drop_out(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            a, b, tool = d / 'a.ifs', d / 'b.ifs', d / 'tool.py'
            for f in (a, b, tool):
                f.write_bytes(b'x')
            s = Stamps(d, 'x', [tool])
            s.put(a, 1)
            s.put(b, 2)
            s.save()
            s = Stamps(d, 'x', [tool])
            self.assertEqual(s.get(a), 1)
            s.save()
            self.assertIsNone(Stamps(d, 'x', [tool]).get(b))


if __name__ == '__main__':
    unittest.main()
