#!/usr/bin/env python3
"""Arcade judgement text (data/graphic judgeNN.ifs) -> launcher judgement skins (MEGAMIX/skins/judge/<dir>/).

  python3 tools/holds/judge_skins.py OUT/ judge00.ifs [judge01.ifs ...]
  then copy OUT/* into MEGAMIX/skins/judge/ (list.txt is merged: existing lines are kept)

EMPRESS draws its judgement words and combo digits from data1 container 183 (0xb7), picking sprites through the
handle table at 0x281b90 (entries 0-9 by judgement code, then 40 digit entries). Sprites 0-46 of that container:

   0  1  2   P-GREAT, flashing blue / pink / white   77 x 35     (arcade judge_p_great_blue / _pink / _white)
   3         GREAT                                    77 x 35     (judge_great_yellow)
   4  5  6   GOOD, POOR, BAD                          62 / 62 / 47 x 35
   7 + 4d + c  combo digit d, colour c: blue, pink, white, yellow   17 x 35   (judge_combo_<d><b r g y>)

Each skin is <dir>/NN.spr for those 47 sprites, at exactly the PS2 sprite's size (the game places the words and
spaces the digits by them, so nothing moves; the arcade art is narrower-scaled to fit), plus skin.txt (name).
The launcher (launcher/main.c judge_skin_build) adds them to container 183 and points the table at them.
Sprites of one colour family share a palette (cont_add takes one call's sprites only with identical palettes):
blue P-GREAT and digits, pink, white, yellow GREAT and digits, and GOOD / POOR / BAD.
"""
import argparse
import re
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'release'))

import hold_sprites as H  # noqa: E402

COLOURS = 'brgy'                      # arcade digit suffixes in EMPRESS's order: blue, pink, white, yellow
WORDS = [('judge_p_great_blue', (77, 35)), ('judge_p_great_pink', (77, 35)), ('judge_p_great_white', (77, 35)),
         ('judge_great_yellow', (77, 35)), ('judge_good', (62, 35)), ('judge_poor', (62, 35)), ('judge_bad', (47, 35))]
SPRITES = WORDS + [('judge_combo_%d%s' % (d, c), (17, 35)) for d in range(10) for c in COLOURS]
FAMILIES = [[0] + [7 + 4 * d + 0 for d in range(10)], [1] + [7 + 4 * d + 1 for d in range(10)],
            [2] + [7 + 4 * d + 2 for d in range(10)], [3] + [7 + 4 * d + 3 for d in range(10)], [4, 5, 6]]
NAMES = {}


def skin_images(pngs):
    """The 47 sprites in container order, each cut to its visible part and scaled to the PS2 sprite's size."""
    from PIL import Image
    out = []
    for name, size in SPRITES:
        src = Image.open(pngs / (name + '.png')).convert('RGBA')
        box = src.getchannel('A').point(lambda a: 255 if a >= 16 else 0).getbbox()   # keep the soft outline
        if box:
            src = src.crop(box)
        out.append(src.resize(size, Image.LANCZOS))
    return out


def write_skin(pngs, dest, name):
    imgs = skin_images(pngs)
    dest.mkdir(parents=True, exist_ok=True)
    for family in FAMILIES:
        pal = H.shared_palette([imgs[i] for i in family])
        for i in family:
            (dest / ('%02d.spr' % i)).write_bytes(H.spr1(imgs[i], pal))
    (dest / 'skin.txt').write_text('name %s\n' % name)
    return imgs


def main(argv=None):
    import konami_tex
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('out', type=Path, help='folder that becomes MEGAMIX/skins/judge')
    p.add_argument('ifs', type=Path, nargs='+', help='judgeNN.ifs files')
    a = p.parse_args(argv)
    a.out.mkdir(parents=True, exist_ok=True)
    listed = (a.out / 'list.txt').read_text().split() if (a.out / 'list.txt').is_file() else []
    made = []
    for f in sorted(a.ifs, key=lambda f: f.name[-11:]):
        m = re.search(r'judge(\d\d)\.ifs$', f.name)
        if not m:
            print('%s: skipped (not judgeNN.ifs)' % f.name, file=sys.stderr)
            continue
        n = int(m.group(1))
        with tempfile.TemporaryDirectory() as tmp:
            konami_tex.main([str(f), tmp])
            d = 'arcade%02d' % n
            write_skin(Path(tmp), a.out / d, NAMES.get(n, 'Arcade %02d' % n))
        made.append(d)
        if d not in listed:
            listed.append(d)
    (a.out / 'list.txt').write_text(''.join(l + '\n' for l in listed))
    print('%d judgement skins: %s' % (len(made), ', '.join(made)))


if __name__ == '__main__':
    main()
