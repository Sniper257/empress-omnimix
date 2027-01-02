"""CUSTOMIZE PLAY SCENE run on the host with generated containers (tools/offdisc/test_scene_menu.c)."""
import random
import struct
import subprocess
import tempfile
import unittest
from pathlib import Path

from test_launcher_c import OFFDISC, _cc


def container(sheets, sprites, pad=4):
    """An EMPRESS container: sheets [(w, h, palette + pixels)], sprites [(sheet, x, y, w, h)], one empty animation."""
    n, rect = len(sheets), 16 + len(sheets) * 4
    anim = rect + len(sprites) * 8
    meta = struct.pack('<4H2I', 0, n, 1, len(sprites), rect, anim)
    meta += b''.join(struct.pack('<2H', w, h) for w, h, _ in sheets)
    meta += b''.join(struct.pack('<4H', x, y | s << 10, w, h) for s, x, y, w, h in sprites)
    meta += struct.pack('<I', anim + 4) + struct.pack('<h', -1) + bytes(34)

    def literals(b):
        return b''.join(b'\xff' + b[i:i + 8] for i in range(0, len(b), 8))
    raw = [meta] + [d for _, _, d in sheets]
    packed = [literals(b) for b in raw]
    return struct.pack('<I', n << 16 | 12 + pad + n * 8) + bytes(pad) + b''.join(
        struct.pack('<2I', len(b), len(p)) for b, p in zip(raw, packed)) + b''.join(packed)


def note_containers(count):
    """The game's own, then skins: its sheets and sprites with one sheet and four sprites more."""
    rng = random.Random(1)
    own = [(128, 64, rng.randbytes(1024 + 128 * 64)) for _ in range(3)]
    sprites = [(i % 3, i * 8, i, 8, 6) for i in range(12)]
    out = [container(own, sprites)]
    for k in range(1, count):
        out.append(container(own + [(128, 64, rng.randbytes(1024 + 128 * 64))],
                             sprites + [(3, i * 30 + k, k, 20 + k, 5 + k) for i in range(4)]))
    return out


class SceneMenu(unittest.TestCase):
    def test_scene_menu(self):
        cc = _cc()
        if not cc:
            self.skipTest('no 32-bit C compiler')
        with tempfile.TemporaryDirectory() as d:
            out, files = Path(d) / 'test', []
            source = (OFFDISC / 'asset_memory.c').read_text(encoding='utf-8')
            start = source.index('static __attribute__((noinline)) int asset_preview_decode(')
            (Path(d) / 'preview_decode.inc').write_text(source[start:source.index('\n}', start) + 3])
            source = (OFFDISC / 'customize_assets.c').read_text(encoding='utf-8')
            cut = lambda first, after: source[source.index(first):source.index(after)]
            (Path(d) / 'beam_show.inc').write_text(cut('struct beam_art', 'static u32 ca_beam_length(') + cut('/* Lane cover choices', 'static void ca_frame('))
            judges = note_containers(3)
            judges[0] = container([(128, 64, bytes(1024 + 128 * 64))], [(0, 0, 0, 8, 6)], pad=0)      # as explosion_packs.py's
            for k, b in enumerate(note_containers(5) + judges):
                files.append(Path(d) / str(k))
                files[-1].write_bytes(b)
            r = subprocess.run([cc, '-m32', '-no-pie', '-std=gnu99', '-DHOST_TEST', '-w', '-I' + str(OFFDISC), '-I' + d,
                                str(OFFDISC / 'test_scene_menu.c'), '-o', str(out)], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr[-2000:])
            r = subprocess.run([str(out)] + files[:5] + ['--'] + files[5:], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)


if __name__ == '__main__':
    unittest.main()
