#!/usr/bin/env python3
"""Remove the songs added to a MEGAMIX folder by arcade_import.py / arcade_batch.py, keeping every song the base
and the installed packs own, so a fresh arcade import starts clean.

  py clear_added_songs.py MEGAMIX            list what would go
  py clear_added_songs.py MEGAMIX --delete   remove it

Removes song folders no installed package owns, style folders left without a song, the shared hold sprite set
(holds/) and MEGAMIX/arcade-batch. Run arcade_import.py afterwards: its index step drops the removed songs from
the indexes and shares the new hold sprites.
"""
from pathlib import Path
import argparse,json,shutil,sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from megamix import SCHEMA,SHARED_HOLDS  # noqa: E402


def added(root):
    state=json.loads((root/'.megamix'/'installed.json').read_text(encoding='utf-8'))
    if state.get('schema')!=SCHEMA:sys.exit('Unsupported installed.json: update the MEGAMIX folder with this release first')
    owned={(r['style'],r['dir']) for p in state['packages'].values() for r in p['songs']}
    owned|={tuple(n.split('/')[1:3]) for p in state['packages'].values() for n in p['files'] if n.count('/')>=3 and n.startswith('songs/')}
    styles={s for s,_ in owned}
    songs=sorted(d for d in (root/'songs').glob('*/*') if d.is_dir() and (d.parent.name,d.name) not in owned)
    gone={d.parent for d in songs}
    whole=sorted(s for s in gone if s.name not in styles and all(d in songs for d in s.iterdir() if d.is_dir()))
    return [d for d in songs if d.parent not in whole]+whole+[p for p in (root/SHARED_HOLDS,root/'arcade-batch') if p.is_dir()]


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('megamix',type=Path);p.add_argument('--delete',action='store_true',help='remove them (default: only list)')
    a=p.parse_args(argv);root=a.megamix.absolute()
    if (root/'.megamix'/'install.lock').exists():sys.exit('Another installer is active (install.lock)')
    paths=added(root)
    for d in paths:print(('removing ' if a.delete else '')+d.relative_to(root).as_posix())
    if a.delete:
        for d in paths:shutil.rmtree(d)
        print('%d folders removed: now run arcade_import.py'%len(paths))
    else:print('%d folders would be removed: run again with --delete'%len(paths))


if __name__=='__main__':
    main()
