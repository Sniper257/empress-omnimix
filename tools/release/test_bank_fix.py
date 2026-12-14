import hashlib
import struct
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import bank_fix as B
import megamix


def bank(samples, slots):
    """A v3 bank: samples [(flag-free payload byte, channels)], slots [(sample, flags)] from slot 1."""
    table = bytearray(0x8000)
    for k, (sample, flags) in enumerate(slots, 1):
        table[16 * k + 2] = flags
        struct.pack_into('<H', table, 16 * k + 10, sample)
    table[:4] = b'wp\x03\x00'
    entries, data = bytearray(), bytearray()
    for fill, channels in samples:
        entries += struct.pack('<IIHHI', len(data), 32, channels, 0x1000, 0)
        data += bytes([fill]) * (32 * channels)
    return bytes(table + struct.pack('<4I', len(samples), len(data), 1, 0) + entries + data)


def sample_bytes(data, k):
    count = struct.unpack_from('<I', data, 0x8000)[0]
    offset, per, channels = struct.unpack_from('<IIH', data, 0x8010 + 16 * k)
    at = 0x8010 + 16 * count + offset
    return data[at:at + per * channels]


class Normalized(unittest.TestCase):
    def test_flagged_samples_move_first_with_their_data_and_slots(self):
        data = bank([(1, 1), (2, 2), (3, 1), (4, 1)], [(0, 0), (2, 0x40), (1, 0), (3, 0x41)])
        out = B.normalized(data)
        self.assertEqual(len(out), len(data))
        self.assertEqual([sample_bytes(out, k)[0] for k in range(4)], [3, 4, 1, 2])     # flagged 2, 3 first, in order
        self.assertEqual(len(sample_bytes(out, 3)), 64)                                 # the stereo one keeps its size
        self.assertEqual([struct.unpack_from('<H', out, 16 * k + 10)[0] for k in (1, 2, 3, 4)], [2, 0, 3, 1])
        self.assertEqual(B.normalized(out), out)

    def test_left_alone_when_flagged_samples_already_lead_or_none_is_flagged(self):
        for slots in ([(0, 0x40), (1, 0)], [(0, 0), (1, 0)]):
            data = bank([(1, 1), (2, 1)], slots)
            self.assertIs(B.normalized(data), data)

    def test_damaged_banks_are_refused(self):
        data = bytearray(bank([(1, 1)], [(5, 0)]))
        with self.assertRaises(ValueError):
            B.normalized(bytes(data))
        with self.assertRaises(ValueError):
            B.normalized(b'wp\x02\x00' + bytes(data[4:]))


class Pinned(unittest.TestCase):
    def setUp(self):
        self.data = bank([(1, 1), (2, 1)], [(1, 0x40)])
        self.out = B.normalized(self.data)
        sha = lambda d: hashlib.sha256(d).hexdigest()
        pins = {'a/00/01': (len(self.data), sha(self.data), sha(self.out))}
        self.patches = [mock.patch.dict(B.FIXED, pins, clear=True), mock.patch.dict(megamix.FIXED_BANKS, pins, clear=True)]
        for p in self.patches:
            p.start()
        self.row = {'bytes': len(self.data), 'sha256': sha(self.data)}

    def tearDown(self):
        for p in self.patches:
            p.stop()

    def test_only_the_pinned_original_is_fixed_and_must_match_the_pin(self):
        self.assertEqual(B.fixed('a/00/01', self.data), self.out)
        self.assertEqual(B.fixed('a/00/02', self.data), self.data)
        self.assertEqual(B.fixed('a/00/01', self.out), self.out)
        with mock.patch.dict(B.FIXED, {'a/00/01': B.FIXED['a/00/01'][:2] + ('0' * 64,)}):
            with self.assertRaises(ValueError):
                B.fixed('a/00/01', self.data)

    def test_checks_accept_either_form_of_a_pinned_bank_only(self):
        self.assertEqual(B.accepted('a/00/01', self.row), (self.row['sha256'], B.FIXED['a/00/01'][2]))
        self.assertEqual(B.accepted('a/00/02', self.row), (self.row['sha256'],))

    def test_an_installation_is_fixed_in_place_and_then_verifies(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / 'a/00/01'
            path.parent.mkdir(parents=True)
            path.write_bytes(self.data)
            megamix.fix_banks(root, progress=lambda *a: None)
            self.assertEqual(path.read_bytes(), self.out)
            self.assertEqual(megamix.check_files(root, {'a/00/01': self.row}), [])
            megamix.fix_banks(root, progress=lambda *a: None)
            self.assertEqual(path.read_bytes(), self.out)


if __name__ == '__main__':
    unittest.main()
