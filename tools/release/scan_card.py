#!/usr/bin/env python3
"""Find files in a MEGAMIX folder that no longer match what was installed (a faulty SD card or card reader).

Files the installer tracks are checked against their recorded size and SHA-256. Arcade songs, which the installer
does not track, are compared with the converted copies arcade_batch.py installs from. Read-only: nothing is changed. The full list goes to scan-report.txt beside this script.
"""
from pathlib import Path
import argparse,filecmp,hashlib,json


def sha256(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda:f.read(1<<20),b''):h.update(chunk)
    return h.hexdigest()


def tracked_files(state):
    s=json.loads(Path(state).read_text(encoding='utf-8'))
    rows={}
    for p in s['packages'].values():rows.update(p['files'])
    rows.update(s.get('generated',{}))
    return rows


def scan(root,converted,state):
    root=Path(root).absolute();converted=Path(converted).absolute()/'songs'
    rows=tracked_files(state)
    files=sorted(p for p in root.rglob('*') if p.is_file() and not {'.megamix','arcade-batch'}&set(p.relative_to(root).parts))
    bad,unchecked=[],0
    for n,path in enumerate(files,1):
        name=path.relative_to(root).as_posix()
        try:
            row=rows.get(name)
            if row:
                if path.stat().st_size!=row['bytes'] or sha256(path)!=row['sha256']:bad.append(name)
            elif name.startswith('songs/') and (converted/name[6:]).is_file():
                if not filecmp.cmp(path,converted/name[6:],shallow=False):bad.append(name)
            else:unchecked+=1
        except OSError as e:
            bad.append('%s (%s)'%(name,e))
        if n%500==0:print('checked %d of %d files: %d damaged'%(n,len(files),len(bad)),flush=True)
    songs=sorted({'/'.join(n.split('/')[:3]) for n in bad if n.startswith('songs/') and n.count('/')>=3})
    lines=['Damaged: %d files'%len(bad)]+bad+['','Song folders affected: %d'%len(songs)]+songs
    report=Path(__file__).with_name('scan-report.txt');report.write_text('\n'.join(lines)+'\n',encoding='utf-8')
    print('%d files checked, %d with nothing to compare against: %d damaged in %d song folders. Full list: %s'
          %(len(files)-unchecked,unchecked,len(bad),len(songs),report))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('megamix',type=Path,help='your MEGAMIX folder')
    p.add_argument('--arcade-out',type=Path,help='the folder arcade_batch.py converted into (default MEGAMIX/arcade-batch)')
    p.add_argument('--state',type=Path,help='installed.json to check against (default MEGAMIX/.megamix/installed.json)')
    a=p.parse_args()
    scan(a.megamix,a.arcade_out or a.megamix/'arcade-batch',a.state or a.megamix/'.megamix'/'installed.json')
