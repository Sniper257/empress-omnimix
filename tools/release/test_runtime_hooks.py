"""The runtime's hooks (offdisc/songdb.S) that go on in one of the game's routines."""
import re
import sys
import unittest
from pathlib import Path

SOURCE = Path(__file__).resolve().parents[1] / 'offdisc' / 'songdb.S'
NO_ARGUMENT = {'0x193b0c', '0x192ff4', '0x172df0', '0x21d2d4', '0x13bed0', '0x1143d0', '0x161fd8',     # the middle of a routine: it reads its own registers
               '\\body', '\\native'}                                            # routines that take none


class Hooks(unittest.TestCase):
    def test_the_games_first_argument_survives_our_code(self):
        """RESTORE leaves $4 alone, and a call to C in between has used it."""
        lines = [re.sub(r'\$a0\b', '$4', line.split('#')[0]).strip() for line in SOURCE.read_text(encoding='utf-8').splitlines()]
        lost, checked = [], 0
        for n, line in enumerate(lines):
            if line != 'RESTORE':
                continue
            start = max(k for k in range(n) if lines[k] == 'SAVE' or k == 0)
            calls = [k for k in range(start, n) if re.match(r'jalr?\s', lines[k])]
            leaves = next((k for k in range(n, min(n + 8, len(lines))) if re.match(r'(j|jr)\s', lines[k])), None)
            if not calls or leaves is None or lines[leaves].startswith('jr'):
                continue
            checked += 1
            after = lines[calls[-1] + 2:leaves + 2]                             # what stands in the call's delay slot is for the call
            if lines[leaves].split()[1] not in NO_ARGUMENT and not any(re.match(r'(move|li|addiu|lw|ld|or)\s+\$4\b', x) for x in after):
                lost.append((n + 1, lines[leaves]))
        self.assertGreater(checked, 10)
        self.assertEqual(lost, [])

    def test_what_our_code_goes_back_to_is_still_there(self):
        """A hook's second word may only be emptied where the hook comes back behind it."""
        sys.path.insert(0, str(SOURCE.parent))
        import build_vdisc
        back = {int(va, 16) for va in re.findall(r'^[^#\n]*\bj\s+(0x[0-9a-f]+)', SOURCE.read_text(encoding='utf-8'), re.M)}
        self.assertGreater(len(back), 10)
        self.assertEqual([hex(va) for va in back if va in build_vdisc.HOOKS and not build_vdisc.HOOKS[va][1]], [])


if __name__ == '__main__':
    unittest.main()
