#!/usr/bin/env python3
"""Arcade note skins (data/graphic notesNN.ifs) -> launcher note skins (MEGAMIX/skins/notes/<dir>/).

  python3 tools/holds/note_skins.py OUT/ notes06.ifs [notes00.ifs ...]   (or the arcade contents folder)
  then copy OUT/* into MEGAMIX/skins/notes/ (list.txt is merged: existing lines are kept)

Each skin is the four sprites the arcade draws, notes_white / notes_black / notes_turn / notes_auto_turn, as the
launcher's note skin takes them (launcher/main.c note_skin_build): <dir>/<lanes>_<kind>.spr, kinds white, black,
turn, auto, plus skin.txt (name, rows). EMPRESS has two lane widths: narrow (16:9; hold_sprites.WIDTH, 17 / 13 /
29 frame px) and wide (4:3; hold_sprites.WIDE, 27 / 23 / 50, one less than the lane lines' spacing as for narrow). The launcher
gives each note container (#109 / #146) the set matching the width of the game's own notes in it, and the runtime
draws them at the Skin page's note height (note_zoom_skin = height * 60 / rows), so rows only sets the detail kept.

Height ROWS (12, twice the game's 6-row notes, so the arcade's edge highlight survives). All sprites share one
palette: cont_add takes a call's sprites only with byte-identical palettes.

Skin names: the arcade's customize list, in file order; the launcher's font is ASCII. notes00, the arcade's default,
is EMPRESS's own default look, so it is not made (and is dropped from an earlier run's list).
"""
import argparse
import hashlib
import re
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'release'))

import hold_sprites as H  # noqa: E402

KINDS = (('white', 'notes_white', 'white'), ('black', 'notes_black', 'black'),
         ('turn', 'notes_turn', 'scr'), ('auto', 'notes_auto_turn', 'scr'))
ROWS = 12
LANES = (('narrow', H.WIDTH), ('wide', H.WIDE))
SKIP = {0}
NAMES = {1: 'Gorgeous (Yellow/Pink)', 2: 'Aqua (Blue/Emerald)', 3: 'Gal (Pink/Purple)',
         4: 'Photon (Default colour)', 5: 'Pastel (Default colour)', 6: 'Simple Color (Default colour)',
         7: 'Light (Default thinner)', 8: 'tricoro (Yellow/Blue)', 9: 'Bubble (Default/transparent)', 10: 'Fruity'}


def skin_images(pngs, widths):
    from PIL import Image
    out = {}
    for kind, arcade, lane in KINDS:
        src = Image.open(pngs / (arcade + '.png')).convert('RGBA')
        # the textures carry transparent padding rows (notes06: 4 on top): scaled with the note they blend
        # into a half-transparent dark row, so the note is cut to its opaque part first and stays opaque
        box = src.getchannel('A').point(lambda a: 255 if a >= 128 else 0).getbbox()
        if box:
            src = src.crop(box)
        img = src.resize((widths[lane], ROWS), Image.LANCZOS)
        img.putalpha(img.getchannel('A').point(lambda a: 255 if a >= 128 else 0))
        out[kind] = img
    return out


def write_skin(pngs, dest, name):
    sets = {lanes: skin_images(pngs, widths) for lanes, widths in LANES}
    pal = H.shared_palette([img for imgs in sets.values() for img in imgs.values()])
    dest.mkdir(parents=True, exist_ok=True)
    for old in list(dest.glob('sp_*.spr')) + list(dest.glob('wd_*.spr')):   # one set for both containers, before
        old.unlink()
    sprites = hashlib.sha256()
    for lanes, imgs in sets.items():
        for kind, img in imgs.items():
            data = H.spr1(img, pal)
            (dest / ('%s_%s.spr' % (lanes, kind))).write_bytes(data)
            sprites.update(data)
    # sprites: their hash, so the launcher's prepared build sees new art without reading every sprite at boot
    (dest / 'skin.txt').write_text('name %s\nrows %d\nsprites %s\n' % (name, ROWS, sprites.hexdigest()[:16]), encoding='utf-8')
    return sets


def main(argv=None):
    import konami_tex
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('out', type=Path, help='folder that becomes MEGAMIX/skins/notes')
    p.add_argument('ifs', type=Path, nargs='+', help='notesNN.ifs files (length variants such as _short are skipped), '
                   'or the arcade contents / data/graphic folder')
    a = p.parse_args(argv)
    a.ifs = H.arcade_files(a.ifs, 'notes*.ifs')
    a.out.mkdir(parents=True, exist_ok=True)
    listed = (a.out / 'list.txt').read_text(encoding='utf-8').split() if (a.out / 'list.txt').is_file() else []
    listed = [d for d in listed if d not in {'arcade%02d' % n for n in SKIP}]
    from stamps import Stamps
    stamps = Stamps(a.out, 'sources', (__file__, konami_tex.__file__, H.__file__))
    made = []
    for f in sorted(a.ifs, key=lambda f: f.name[-12:]):
        m = re.search(r'notes(\d\d)\.ifs$', f.name)
        if not m:
            print('%s: skipped (not notesNN.ifs)' % f.name, file=sys.stderr)
            continue
        n = int(m.group(1))
        if n in SKIP:
            continue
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
    print('%d skins: %s' % (len(made), ', '.join(made)))


if __name__ == '__main__':
    main()
