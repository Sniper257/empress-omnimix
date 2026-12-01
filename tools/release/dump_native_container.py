#!/usr/bin/env python3
"""Export the sprites of one of EMPRESS's own data1 containers as PNG files, from a MEGAMIX folder.

  python3 dump_native_container.py MEGAMIX 183 out       (183 = 0xb7: the judgement text, table 0x281b90)

The container's place comes from the game's data1 table (EMPRESS/SLPM_552.21, 0x239c80: {id, offset, sectors})
and the file holding that disc sector from EMPRESS/base.txt (E lba sectors size path, the path from the
MEGAMIX root). Writes NNN_<w>x<h>.png
per sprite and prints the list. Needs Pillow.
"""
import argparse
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import native_sprite as N  # noqa: E402

DATA1_LBA = 134588
DATA1_TAB = 0x239c80


def elf_read(exe, va, n):
    ph, count = struct.unpack_from('<I', exe, 0x1c)[0], struct.unpack_from('<H', exe, 0x2c)[0]
    for i in range(count):
        _, off, vaddr, _, filesz, _, _, _ = struct.unpack_from('<8I', exe, ph + i * 32)
        if vaddr <= va and va + n <= vaddr + filesz:
            return exe[off + va - vaddr:off + va - vaddr + n]
    raise ValueError('0x%x is not in the executable' % va)


def container(megamix, index):
    empress = Path(megamix) / 'EMPRESS'
    exe = (empress / 'SLPM_552.21').read_bytes()
    ident, offset, sectors, _ = struct.unpack('<4I', elf_read(exe, DATA1_TAB + index * 16, 16))
    lba = DATA1_LBA + offset
    for line in (empress / 'base.txt').read_text(encoding='utf-8', errors='replace').splitlines():
        if not line.startswith('E '):
            continue
        parts = line.split(None, 4)
        start, count, path = int(parts[1]), int(parts[2]), parts[4].strip()
        if start <= lba and lba + sectors <= start + count:
            # base.txt paths are relative to the MEGAMIX root (the launcher prefixes its device root)
            where = next((r / path for r in (Path(megamix), empress) if (r / path).is_file()), None)
            if where is None:
                raise ValueError('EMPRESS/base.txt names %s for disc sector %d, but it is not in %s or %s'
                                 % (path, lba, megamix, empress))
            data = where.read_bytes()
            at = (lba - start) * 2048
            return ident, path, data[at:at + sectors * 2048]
    raise ValueError('no file in EMPRESS/base.txt holds disc sectors %d..%d' % (lba, lba + sectors - 1))


def count_sprites(data):
    off, count = struct.unpack_from('<HH', data)
    table = off - (count + 1) * 8
    raw, packed = struct.unpack_from('<II', data, table)
    meta = N.lzss(data[off:off + packed], raw)
    return struct.unpack_from('<H', meta, 6)[0]


def main(argv=None):
    p = argparse.ArgumentParser(description='Export an EMPRESS data1 container\'s sprites as PNG')
    p.add_argument('megamix', type=Path)
    p.add_argument('index', type=lambda s: int(s, 0), help='data1 index (183 or 0xb7)')
    p.add_argument('out', type=Path)
    a = p.parse_args(argv)
    from PIL import Image
    ident, path, data = container(a.megamix, a.index)
    n = count_sprites(data)
    a.out.mkdir(parents=True, exist_ok=True)
    print('container %d (id 0x%x) in %s: %d sprites' % (a.index, ident, path, n))
    for i in range(n):
        try:
            w, h, px = N.sprite(data, i)
        except ValueError as e:
            print('%3d: %s' % (i, e))
            continue
        im = Image.new('RGBA', (w, h))
        # PS2 RGBA: alpha 0x80 is opaque
        im.putdata([(c & 255, c >> 8 & 255, c >> 16 & 255, min(255, (c >> 24 & 255) * 2)) for c in px])
        im.save(a.out / ('%03d_%dx%d.png' % (i, w, h)))
        print('%3d: %dx%d' % (i, w, h))
    return 0


if __name__ == '__main__':
    sys.exit(main())
