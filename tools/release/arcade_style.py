"""A music-select folder (style) for converted songs: songs/<style>/style.txt, label.spr, caption.spr, index.txt.

  python3 arcade_style.py MEGAMIX_BASE OUT sirius SIRIUS SIRIUS song_folder...
  python3 arcade_style.py MEGAMIX_BASE OUT copula COPULA copula song_folder...

A style with "folder <label.spr>" in its style.txt gets its own music-select folder (launcher/main.c
folders(): label from container 0, caption from container 303, VERSION bar 0x1c; with no "voice"
line the folder uses the EMPRESS folder's voice, as there is no narration for newer styles). The
folder lists the songs in its index.txt (release launchers read only indexed songs); the style must
also be a line of songs/styles.txt, in menu order.

The label and caption are made the way the release makes its own (folder_text.py, folder_recipes.json):
  label    native label glyphs (container a/33/07), upper case: layout "label"
  caption  native caption glyphs (container a/84/41) for upper-case text ("caption"), or the open font
           in the native caption style for mixed case ("pb_caption", as substream / DistorteD)
Both containers come from a MEGAMIX base and are checked by SHA-256 (folder_recipes.json "bases").
"""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import folder_text as FT  # noqa: E402
import text_native as T  # noqa: E402

LABEL_BYTES, CAPTION_BYTES = 131072, 1603584
CAPTION_H = 38


def base_containers(base):
    refs = {b['ref']['bytes']: (b['path'], b['ref']['sha256'])
            for b in json.loads((HERE / 'folder_recipes.json').read_text(encoding='utf-8'))['bases']}
    out = {}
    for size, (rel, sha) in refs.items():
        for root in (Path(base), Path(base) / 'EMPRESS'):
            p = root / rel
            if p.is_file() and p.stat().st_size == size and hashlib.sha256(p.read_bytes()).hexdigest() == sha:
                out[size] = T.Container(p.read_bytes())
                break
    return out


def label(containers, text):
    if any(c not in FT.GLYPHS['label'] and c != ' ' for c in text):
        raise ValueError('folder label %r: the native label glyphs are 0-9 and A-Z without Q' % text)
    return FT.generate(None, {'layout': 'label', 'text': text}, containers[LABEL_BYTES])


def caption(containers, text, atlas=None):
    if all(c in FT.GLYPHS['caption'] or c == ' ' for c in text):
        return FT.generate(None, {'layout': 'caption', 'text': text}, containers[CAPTION_BYTES])
    import text_raster as R
    atlas = atlas or R.Atlas((HERE / 'text-fonts' / 'open-v1.mga').read_bytes())
    natural = atlas.coverage(text, 'large_title', (CAPTION_H - 4) * 4, 0, 512).bbox()
    width = min(640, (natural[2] - natural[0]) // 4 + 16 if natural else 64)
    return FT.generate(atlas, {'layout': 'pb_caption', 'text': text, 'size': [width, CAPTION_H]}, containers[CAPTION_BYTES])


# Song select's row SORT BY STYLE and its title, of the letters of SORT BY ALPHABET and the end of the title for DIFFICULTY
SORT_BAR, SORT_LETTERS, SORT_WORD = 49, {'S': 16, 'T': 58, 'Y': 91, 'L': 124, 'E': 194}, 'STYLE'
SORT_AT, SORT_EMPTY, LETTER = 110, 230, 14
SORT_TITLE, IN_ORDER, SORT_GAP = 0x60, (65, 90), 4
SORT_FILES = 'sort_style_bar.spr', 'sort_style_title.spr'


def sprite(w, h, sheet, clear, data):
    return b'SPR1' + struct.pack('<3H2B', w, h, sheet, clear, 0) + bytes(data)


def on_sheet(cont, sheet, other, data):
    """What is in another sheet's colours in those of this one, which every look's container keeps."""
    ours, theirs = cont.palette(sheet), cont.palette(other)
    clear = next(i for i, c in enumerate(ours) if not c[3])
    near = {i: clear if theirs[i][3] < 64 else min((sum((a - b) ** 2 for a, b in zip(c, theirs[i])), n) for n, c in enumerate(ours))[1] for i in set(data)}
    return clear, bytes(near[i] for i in data)


def sort_row(cont):
    w, h, sheet, _ = FT.indexed(cont, SORT_BAR)
    of = lambda x, wide: FT.cut(cont, SORT_BAR, x, x + wide)
    parts = [of(0, SORT_AT), *(of(SORT_LETTERS[c], LETTER) for c in SORT_WORD)]
    parts += [of(SORT_EMPTY, 1)] * (w - SORT_AT - LETTER * len(SORT_WORD))
    return sprite(w, h, 0, *on_sheet(cont, 0, sheet, bytes(FT.join(parts, h, 0)[2])))


def sort_title(cont):
    """STYLE and the character for "in order of"."""
    w, h, sheet, clear, letters = FT.caption(cont, SORT_WORD)
    _, tall, other, _ = FT.indexed(cont, SORT_TITLE)
    wide, _, last = FT.cut(cont, SORT_TITLE, *IN_ORDER)
    top, blank = (tall - h) // 2, bytes([clear]) * w
    parts = (w, tall, blank * top + letters + blank * (tall - h - top)), (wide, tall, on_sheet(cont, sheet, other, last)[1])
    wide, _, data = FT.join(parts, tall, clear, SORT_GAP)
    return sprite(wide, tall, sheet, clear, data)


def write_sort(out, containers):
    (Path(out) / 'songs').mkdir(parents=True, exist_ok=True)
    for name, data in zip(SORT_FILES, (sort_row(containers[LABEL_BYTES]), sort_title(containers[CAPTION_BYTES]))):
        (Path(out) / 'songs' / name).write_bytes(data)


def write_style(out, style, name, label_text, caption_text, songs, containers, custom=False, version=None, voice=None):
    d = Path(out) / 'songs' / style
    d.mkdir(parents=True, exist_ok=True)
    (d / 'label.spr').write_bytes(label(containers, label_text))
    (d / 'caption.spr').write_bytes(caption(containers, caption_text))
    (d / 'style.txt').write_text('name %s\nfolder label.spr\ncaption caption.spr\n%s%s%s' % (
        name, 'custom\n' if custom else '', 'voice %d\n' % voice if voice else '',
        'version %d\n' % version if version else ''), encoding='utf-8')          # version: style order
    (d / 'index.txt').write_text(''.join(s + '\n' for s in songs), encoding='utf-8')
    return d


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('base', type=Path, help='MEGAMIX base folder (holds a/33/07 and a/84/41)')
    p.add_argument('output', type=Path, help='writes OUTPUT/songs/<style>/')
    p.add_argument('style', help='style folder name, e.g. copula')
    p.add_argument('label', help='folder label text (upper case), e.g. COPULA')
    p.add_argument('caption', help='folder caption text, e.g. copula')
    p.add_argument('songs', nargs='*', help='song folder names for index.txt')
    p.add_argument('--name', help='style name (default: the caption)')
    p.add_argument('--custom', action='store_true',
                   help='take the CUSTOM folder\'s slot (folder 59, slot 0) with this style\'s own label and caption. '
                        'Launchers before NFOLD 45 had 19 slots (CUSTOM + 16 PB styles + beatmania USA + one spare), so a '
                        'second added style fitted only this way; with 45 there are 44 style slots besides CUSTOM')
    a = p.parse_args(argv)
    containers = base_containers(a.base)
    if set(containers) != {LABEL_BYTES, CAPTION_BYTES}:
        sys.exit('%s: the native folder containers a/33/07 and a/84/41 were not found (or differ)' % a.base)
    d = write_style(a.output, a.style, a.name or a.caption, a.label, a.caption, a.songs, containers, a.custom)
    print('%s: folder %s, %d songs; add "%s" to songs/styles.txt, then run megamix.py index on the MEGAMIX folder' % (d, a.label, len(a.songs), a.style))


if __name__ == '__main__':
    main()
