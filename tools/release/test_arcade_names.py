import struct
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import arcade_names as A  # noqa: E402

BASE, VA, AT = 0x180000000, 0x1000, 0x400


def program(tables):
    """A program of one .data section: the pointer tables one after another, then the strings, '1ST' only as an end."""
    texts = sorted({n for t in tables for n in t if n and n != '1ST'}) + ['21ST']
    size = 8 * (sum(map(len, tables)) + 1)
    where, blob = {}, b''
    for t in texts:
        where[t] = BASE + VA + size + len(blob)
        blob += t.encode('cp932') + b'\0'
    where['1ST'] = where['21ST'] + 1
    data = b''.join(struct.pack('<Q', where[n] if n else 0) for t in tables for n in t) + bytes(8) + blob
    data += bytes(-len(data) % 8)
    head = bytearray(AT)
    struct.pack_into('<I', head, 0x3c, 0x80)
    struct.pack_into('<H', head, 0x86, 1)
    struct.pack_into('<H', head, 0x94, 0xf0)
    struct.pack_into('<Q', head, 0x80 + 48, BASE)
    struct.pack_into('<8s4I', head, 0x80 + 24 + 0xf0, b'.data', len(data), VA, len(data), AT)
    return bytes(head) + data


class ArcadeNames(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.contents = Path(folder.name)
        self.addCleanup(A.read.cache_clear)

    def put(self, data):
        (self.contents / 'modules').mkdir()
        (self.contents / 'modules' / 'bm2dx.dll').write_bytes(data)

    def test_own_english_and_plain_names(self):
        self.put(program([['デフォルト', '初代', 'オンリーワンボム', '新しい', 'SPADA', '謎'], ['デフォルト', 'オレンジ', 'EPOLIS'],
                          ['DEFAULT', '1ST', 'STAR', 'NEW ONE', 'SPADA', '[[dummy]]'], ['DEFAULT', 'ORANGE', 'EPOLIS']]))
        self.assertEqual(list(A.names(self.contents, 'bombs', range(7), 'Arcade %02d').values()),
                         ['Default (AC)', '1st Style (AC)', 'Only One Bomb (AC)', 'NEW ONE (AC)', 'SPADA (AC)',
                          'Arcade 05 (AC)', 'Arcade 06 (AC)'])
        self.assertEqual(A.names(self.contents, 'beams', [1, 2], 'Lane beam %02d'), {1: 'Orange', 2: 'EPOLIS'})
        self.assertEqual(A.names(self.contents, 'judge', [3], 'Arcade %02d'), {3: 'Arcade 03'})

    def test_names_fit_and_differ(self):
        self.put(program([['デフォルト', 'SigSig', 'Iris', 'A name far too long for the field', 'Iris', 'BPL レジャーランド'],
                          ['DEFAULT', 'SIGSIG', 'IRIS', 'SHORT', 'IRIS', 'LEISURELAND']]))
        names = list(A.names(self.contents, 'covers', range(6), 'Lane cover %03d').values())
        self.assertEqual(names, ['Default', 'SigSig', 'Iris', 'SHORT', 'Iris (2)', 'BPL Leisure Land'])
        self.assertTrue(all(len(n) <= A.LONGEST and n.isascii() for n in names))

    def test_no_program_or_a_broken_one(self):
        self.assertEqual(A.names(self.contents, 'beams', [4], 'Lane beam %02d'), {4: 'Lane beam 04'})
        A.read.cache_clear()
        self.put(b'MZ' + bytes(500))
        self.assertEqual(A.names(self.contents, 'beams', [4], 'Lane beam %02d'), {4: 'Lane beam 04'})

    def test_rename_keeps_the_rest(self):
        skin = self.contents / 'skin.txt'
        skin.write_text('name Old\nrows 12\nsprites ab\n')
        A.rename(skin, 'New')
        self.assertEqual(skin.read_text(), 'name New\nrows 12\nsprites ab\n')


if __name__ == '__main__':
    unittest.main()
