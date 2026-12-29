"""The songs of the PS2 discs beside the EMPRESS ISO, added to a MEGAMIX folder, which is made first when there is none:

    python3 discs.py "path/to/EMPRESS.iso" "path/to/MEGAMIX" --work "path/to/work folder" [--base-only]

Every ISO in the folder that this release supports is recognised by its size and SHA-256. Discs that are in already are
passed over, and an interrupted run carries on where it stopped.
"""
import argparse
import json
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = 'id'                             # EMPRESS's source name


def supported(bundle=HERE / 'release.mmr'):
    """[(source, name, bytes)] of the discs this release has recipes for."""
    with zipfile.ZipFile(bundle) as z:
        return [(d['source'], d['name'], d['iso']['bytes'])
                for d in json.loads(z.read('release.json'))['discs']]


def installed(root):
    path = Path(root) / '.megamix' / 'installed.json'
    return set(json.loads(path.read_text(encoding='utf-8'))['packages']) if path.is_file() else set()


def beside(iso, discs):
    """{source: (name, iso)} of the supported ISOs in the folder of `iso`, by size alone (every disc has its own)."""
    sizes = {size: (source, name) for source, name, size in discs}
    out = {}
    for p in sorted(Path(iso).parent.glob('*')):
        if p.suffix.lower() == '.iso' and p.is_file() and p.stat().st_size in sizes:
            source, name = sizes[p.stat().st_size]
            out.setdefault(source, (name, p))
    return out


def run(*args):
    return subprocess.run([sys.executable, str(HERE / 'megamix.py'), *map(str, args)]).returncode


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('iso', type=Path)
    p.add_argument('megamix', type=Path)
    p.add_argument('--work', type=Path, required=True)
    p.add_argument('--base-only', action='store_true')
    a = p.parse_args(argv)
    if not installed(a.megamix):
        if a.megamix.is_dir() and not any(a.megamix.iterdir()):
            a.megamix.rmdir()                   # megamix.py makes the folder itself
        if run(a.iso, a.megamix):
            raise SystemExit(1)
    if a.base_only:
        return
    found, have = beside(a.iso, supported()), installed(a.megamix)
    todo = [(s, *found[s]) for s in found if s != BASE and s not in have]
    print('%d other PS2 discs beside the EMPRESS ISO, %d to add' % (len([s for s in found if s != BASE]), len(todo)), flush=True)
    for n, (source, name, iso) in enumerate(todo, 1):
        pack = a.work / 'discs' / source
        print('%s (%s)' % (name, iso.name), flush=True)
        if not (pack / 'megamix-package.json').is_file() and run(iso, pack):
            print('%s left out: see above' % name, flush=True)     # not an original dump, most likely
            continue
        if run('install', pack, a.megamix, '--link'):
            raise SystemExit(1)
        shutil.rmtree(pack, ignore_errors=True)
        print('[%d/%d]' % (n, len(todo)), flush=True)


if __name__ == '__main__':
    main()
