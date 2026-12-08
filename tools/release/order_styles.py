#!/usr/bin/env python3
"""Put the music-select style folders newest first: songs/styles.txt, then `megamix.py index`.

  py order_styles.py MEGAMIX [--dry-run]

The menu shows the styles' folders in songs/styles.txt order. Known styles are sorted newest to oldest: the arcade
ones by version (each arcade style folder's `version N` line, so styles newer than the built-in names sort too),
then the release's own (EMPRESS, DJ TROOPERS, ... 1st
style, as the release lists them, CUSTOM last). A style it does not know (one you made) keeps its place. Scores
are kept by chart, not by menu position, so nothing else changes; the launcher's menu cache sees the new order.
"""
import argparse
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))


def style_versions(songs, order):
    """{style (casefolded): arcade version} of the listed styles: the folder's own `version N` line (arcade_batch
    writes it), else a built-in arcade name, else an iidx_<n> folder. Styles of the release have none."""
    import arcade_batch as B
    named = {s[0]: v for v, s in B.BUILT_IN_STYLES.items()}
    out = {}
    for style in order:
        try:
            lines = (Path(songs) / style / 'style.txt').read_text(encoding='utf-8').splitlines()
        except OSError:
            lines = []
        own = [int(l[8:]) for l in lines if l.startswith('version ') and l[8:].strip().isdigit()]
        m = re.fullmatch(r'iidx_(\d+)', style.casefold())
        v = own[-1] if own else named.get(style.casefold()) or (int(m.group(1)) if m else None)
        if v:
            out[style.casefold()] = v
    return out


def ranks(release_order, versions):
    """{style (casefolded): rank}, 0 = newest: arcade styles by version, then the release's own in its order."""
    arcade = sorted(versions, key=lambda s: -versions[s])
    out = {}
    for s in arcade + list(release_order):
        out.setdefault(s.casefold(), len(out))
    return out


def newest_first(order, release_order, versions):
    """The styles reordered: known ones newest first in the places known ones held, the rest where they were."""
    rank = ranks(release_order, versions)
    known = sorted((s for s in order if s.casefold() in rank), key=lambda s: rank[s.casefold()])
    it = iter(known)
    return [next(it) if s.casefold() in rank else s for s in order]


def main(argv=None):
    import megamix as M
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('megamix', type=Path, help='your MEGAMIX folder')
    p.add_argument('--dry-run', action='store_true', help='print the new order only')
    a = p.parse_args(argv)
    root = a.megamix.absolute()
    path = root / 'songs' / 'styles.txt'
    order = [l.strip() for l in path.read_text(encoding='utf-8').splitlines() if l.strip()]
    state = json.loads((root / '.megamix' / 'installed.json').read_text())
    new = newest_first(order, state.get('style_order', []), style_versions(root / 'songs', order))
    print('\n'.join(new))
    if a.dry_run or new == order:
        print('unchanged' if new == order else '(dry run: nothing written)')
        return
    M.write_atomic(path, ''.join(s + '\n' for s in new))
    M.reindex(root)


if __name__ == '__main__':
    main()
