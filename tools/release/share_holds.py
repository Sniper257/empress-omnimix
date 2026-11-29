#!/usr/bin/env python3
"""Remove the per-song hold sprite copies from an installed MEGAMIX folder.

Converted songs with holds each carry the same CN/HCN/BSS sprites in songs/<style>/<folder>/holds/. This keeps
one set in holds/ at the MEGAMIX root, points every song's S lines at /holds/<file> and deletes the song's own
copy: the same step `megamix.py index` now runs (megamix.py unify_holds, share_holds). It needs the launcher that
reads /holds/ paths (the shared hold sprites build): an older one reports "bad sprite" for every converted song.

  python3 share_holds.py MEGAMIX             do it
  python3 share_holds.py MEGAMIX --dry-run   only count the songs and bytes

A song whose S lines name a sprite missing from every set is left as it is (and named). Running it again does
nothing. The prepared build cache is keyed by song.txt, so the next launcher run builds once without it.
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import megamix  # noqa: E402


def survey(root):
    """(song folders with their own holds/, bytes in them)."""
    folders = sorted((Path(root) / 'songs').glob('*/*/holds'))
    return len(folders), sum(f.stat().st_size for h in folders for f in h.glob('*') if f.is_file())


def main(argv=None):
    p = argparse.ArgumentParser(description='Share one hold sprite set between installed songs')
    p.add_argument('megamix', type=Path, help='the MEGAMIX folder (the one with songs/)')
    p.add_argument('--dry-run', action='store_true', help='only report what would be removed')
    a = p.parse_args(argv)
    root = a.megamix.absolute()
    if not (root / 'songs').is_dir():
        p.error('%s has no songs/ folder' % root)
    if (root / '.megamix' / 'install.lock').exists():
        p.error('an install or index is running (.megamix/install.lock); wait for it to finish')
    n, size = survey(root)
    print('%d song folders have their own hold sprites (%.1f MB)' % (n, size / 1e6))
    if a.dry_run or not n:
        return 0
    megamix.unify_holds(root)
    changed = megamix.share_holds(root)
    left, _ = survey(root)
    print('%d songs now use holds/; %d still have their own copy' % (changed, left))
    return 0 if not left else 1


if __name__ == '__main__':
    sys.exit(main())
