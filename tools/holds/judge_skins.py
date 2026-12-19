#!/usr/bin/env python3
"""Arcade judgement text (data/graphic judgeNN.ifs) -> launcher judgement skins (MEGAMIX/skins/judge/<dir>/).

  python3 tools/holds/judge_skins.py OUT/ judge00.ifs [judge01.ifs ...]   (or the arcade contents folder)
  then copy OUT/* into MEGAMIX/skins/judge/ (list.txt is merged: existing lines are kept)

EMPRESS draws its judgement words and combo digits from data1 container 183 (0xb7), picking sprites through the
handle table at 0x281b90 (entries 0-9 by judgement code, then 40 digit entries). Sprites 0-46 of that container:

   0  1  2   P-GREAT, flashing blue / pink / white   77 x 35     (arcade judge_p_great_blue / _pink / _white)
   3         GREAT                                    77 x 35     (judge_great_yellow)
   4  5  6   GOOD, POOR, BAD                          62 / 62 / 47 x 35
   7 + 4d + c  combo digit d, colour c: blue, pink, white, yellow   17 x 35   (judge_combo_<d><b r g y>)

Each skin is <dir>/NN.spr for those 47 sprites, drawn as the arcade draws them: the whole texture canvas (the sets
share canvas sizes, 252/258 x 102/114 for GREAT, 76/86 wide digits, and centre their art in them, so a thin or small
face stays thin or small), every set scaled by one factor, ARCADE_ROWS -> ROWS: the arcade draws these textures 1:1
at 1080p on a 432 px playfield (turntable included), EMPRESS's is about 150 px, and 35 / 102 is that same ratio.
Canvases are trimmed to 35 rows where the rows cut are empty, so the text keeps EMPRESS's centre line.

Layout, as the arcade draws it: the word and the combo are centred together on
the playfield; digits advance about 56 px at 1080p whatever the font (their canvases overlap); the word's art ends
about 40 / 35 / 30 / 25 px before the first digit's for 1 / 2 / 3 / 4 digits. The bigger fonts would run off
EMPRESS's playfield at 3-4 digits, so a group wider than FIT has that gap cut (down to MIN_GAP, as EMPRESS cuts its
own to 2 px at 4 digits), then its digits are set closer (`step` has one spacing per digit count). Sizes stay the
arcade's: a big font's 4-digit combo still hangs a few px past the lanes, as it does in the arcade (and as
EMPRESS-era PS2 fonts do). EMPRESS places the sprites by left
edge from three halfword tables indexed by digit count (0x282060 GREAT / P-GREAT word, 0x282068 GOOD word,
0x282070 first digit; its own: 46 39 32 25 / 53 46 39 34 / 131 122 113 104, a group centred 97 px in) and steps the
digits 16 px. skin.txt carries `step A B C D`, the spacing for 1-4 digits (combo_step_hook replaces the 16), and `place` with the 12 table values
worked out from each set's own art, the GREAT group centred where EMPRESS centres it; GOOD shares the digit table,
so it lines up on the same digits, as EMPRESS's does. The launcher (launcher/main.c judge_skin_build) adds the
sprites to container 183, points the handle table at them and writes the tables.
Sprites of one colour family share a palette (cont_add takes one call's sprites only with identical palettes):
blue P-GREAT and digits, pink, white, yellow GREAT and digits, and GOOD / POOR / BAD.
"""
import argparse
import hashlib
import math
import re
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'release'))

import hold_sprites as H  # noqa: E402

COLOURS = 'brgy'                      # arcade digit suffixes in EMPRESS's order: blue, pink, white, yellow
ROWS = 35                             # EMPRESS's judgement and digit sprites are 35 rows ...
ARCADE_ROWS = 102                     # ... for the arcade default set's (judge00) 102-row canvas
ADVANCE = 56                          # arcade combo digit advance at 1080p
GAP = {1: 40, 2: 35, 3: 30, 4: 25}    # arcade space between word art and first digit art, by digit count, 1080p
CENTRE = 97                           # EMPRESS's GREAT + combo group centre, px from the x it is placed from
FIT = 148                             # widest group (art), px: EMPRESS's playfield (about 150) less a pixel a side
MIN_GAP = 4                           # word-to-digit gap a long combo may be cut to (EMPRESS cuts its own to 2)
ALPHA = 40                            # art = pixels more opaque than this
WORDS = ['judge_p_great_blue', 'judge_p_great_pink', 'judge_p_great_white', 'judge_great_yellow', 'judge_good',
         'judge_poor', 'judge_bad']
SPRITES = WORDS + ['judge_combo_%d%s' % (d, c) for d in range(10) for c in COLOURS]
FAMILIES = [[0] + [7 + 4 * d + 0 for d in range(10)], [1] + [7 + 4 * d + 1 for d in range(10)],
            [2] + [7 + 4 * d + 2 for d in range(10)], [3] + [7 + 4 * d + 3 for d in range(10)], [4, 5, 6]]
NAMES = {0: 'Arcade Default', 1: 'Digital', 2: 'smart', 3: 'Metallic Blue', 4: 'techno', 5: 'wire', 6: 'ABYSS',
         7: 'SPADA', 8: 'ANCIENT', 9: 'Only One Judge', 10: 'Electric bulletin board style', 11: 'SINOBUZ',
         12: 'Segment', 13: 'Rootage', 14: 'HEROIC VERSE', 15: 'BISTROVER JUDGE', 16: 'CastHour', 17: 'RESIDENT',
         18: 'EPOLIS', 19: 'Pinky Crush', 20: 'Sparkle Shower'}   # the arcade's customize list, in file order


def art(img):
    """Columns / rows of an image's visible art: (left, top, right, bottom), or None."""
    return img.split()[3].point(lambda v: 255 if v > ALPHA else 0).getbbox()


def trim_rows(img):
    """Cut empty rows evenly from top and bottom down to ROWS (as far as they are empty)."""
    box = art(img)
    if img.height <= ROWS or not box:
        return img
    cut = img.height - ROWS
    top = min(cut // 2, box[1])
    bottom = min(cut - top, img.height - box[3])
    top = min(cut - bottom, box[1])
    return img.crop((0, top, img.width, img.height - bottom))


def layout(imgs, scale=ROWS / ARCADE_ROWS):
    """(digit steps for 1-4 digits, 12 table values, widest group): GREAT word lefts, GOOD word lefts, first digit
    lefts, for 1-4 digits. A group wider than FIT gets its word-to-digit gap cut, down to MIN_GAP (EMPRESS's own
    at 4 digits), then its digits closer, down to the average digit's art width and 2 px; also returns the widest
    group's width."""
    step = max(1, round(ADVANCE * scale))
    boxes = [art(imgs[i]) for i in range(4)]
    boxes = [b for b in boxes if b] or [(0, 0, imgs[3].width, ROWS)]
    wl, wr = min(b[0] for b in boxes), max(b[2] for b in boxes)
    good = art(imgs[4]) or (0, 0, imgs[4].width, ROWS)
    digits = [art(imgs[7 + 4 * d + 3]) for d in range(10)]
    digits = [b for b in digits if b] or [(0, 0, imgs[7].width, ROWS)]
    half = sum(b[2] - b[0] for b in digits) / len(digits) / 2
    centre = sum(b[0] + b[2] for b in digits) / len(digits) / 2
    reach = max(b[2] for b in digits) - (centre + half)  # the widest digit's art past the average's right edge
    tight = max(1, math.ceil(2 * half) + 2)          # closest digits go: the average digit's art and 2 px
    word, word2, first, steps, widest = [], [], [], [], 0
    for n in range(1, 5):
        rest = (wr - wl) + 2 * half + reach
        gap = max(MIN_GAP, min(GAP[n] * scale, FIT - rest - (n - 1) * step))
        st = step
        if n > 1 and rest + gap + (n - 1) * st > FIT:
            st = max(min(step, tight), math.floor((FIT - rest - gap) / (n - 1)))
        steps.append(st)
        width = rest + gap + (n - 1) * st
        widest = max(widest, width)
        left = CENTRE - (width - reach) / 2
        digit_art = left + (wr - wl) + gap
        word.append(round(left - wl))
        word2.append(round(digit_art - gap - good[2]))
        first.append(round(digit_art - (centre - half)))
    return steps, word + word2 + first, widest


def skin_images(pngs):
    """The 47 sprites in container order: each whole canvas scaled by ROWS / ARCADE_ROWS, the same for every
    set, empty rows trimmed to ROWS. Returns (images, digit steps for 1-4 digits, placement table)."""
    from PIL import Image
    scale = ROWS / ARCADE_ROWS
    out = []
    for name in SPRITES:
        src = Image.open(pngs / (name + '.png')).convert('RGBA')
        img = src.resize((max(1, round(src.width * scale)), max(1, round(src.height * scale))), Image.LANCZOS)
        out.append(trim_rows(img))
    steps, place, _ = layout(out, scale)
    return out, steps, place


def write_skin(pngs, dest, name):
    imgs, steps, place = skin_images(pngs)
    dest.mkdir(parents=True, exist_ok=True)
    sprites = {}
    for family in FAMILIES:
        pal = H.shared_palette([imgs[i] for i in family])
        for i in family:
            sprites[i] = H.spr1(imgs[i], pal)
            (dest / ('%02d.spr' % i)).write_bytes(sprites[i])
    digest = hashlib.sha256(b''.join(sprites[i] for i in sorted(sprites))).hexdigest()[:16]   # see note_skins.write_skin
    (dest / 'skin.txt').write_text('name %s\nstep %s\nplace %s\nsprites %s\n' % (name, ' '.join(map(str, steps)),
                                                                              ' '.join(map(str, place)), digest), encoding='utf-8')
    return imgs


def main(argv=None):
    import konami_tex
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('out', type=Path, help='folder that becomes MEGAMIX/skins/judge')
    p.add_argument('ifs', type=Path, nargs='+', help='judgeNN.ifs files, or the arcade contents / data/graphic folder')
    a = p.parse_args(argv)
    a.ifs = H.arcade_files(a.ifs, 'judge*.ifs')
    a.out.mkdir(parents=True, exist_ok=True)
    listed = (a.out / 'list.txt').read_text(encoding='utf-8').split() if (a.out / 'list.txt').is_file() else []
    from stamps import Stamps
    stamps = Stamps(a.out, 'sources', (__file__, konami_tex.__file__, H.__file__))
    made = []
    for f in sorted(a.ifs, key=lambda f: f.name[-11:]):
        m = re.search(r'judge(\d\d)\.ifs$', f.name)
        if not m:
            print('%s: skipped (not judgeNN.ifs)' % f.name, file=sys.stderr)
            continue
        n = int(m.group(1))
        d = 'arcade%02d' % n
        if stamps.get(f) == d and any((a.out / d).iterdir() if (a.out / d).is_dir() else ()):
            print('%s: unchanged' % f.name)
        else:
            with tempfile.TemporaryDirectory() as tmp:
                konami_tex.main([str(f), tmp])
                write_skin(Path(tmp), a.out / d, NAMES.get(n, 'Arcade %02d' % n))
            stamps.put(f, d)
        made.append(d)
        if d not in listed:
            listed.append(d)
    stamps.save()
    (a.out / 'list.txt').write_text(''.join(l + '\n' for l in listed), encoding='utf-8')
    print('%d judgement skins: %s' % (len(made), ', '.join(made)))


if __name__ == '__main__':
    main()
