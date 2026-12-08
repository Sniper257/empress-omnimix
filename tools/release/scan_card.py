#!/usr/bin/env python3
"""Find files in a MEGAMIX folder that no longer match what was installed (a faulty SD card or card reader).

Files the installer tracks are checked against their recorded size and SHA-256. Arcade songs, which the installer
does not track, are compared with the converted copies arcade_batch.py installs from. Read-only: nothing is changed. The full list goes to scan-report.txt beside this script.
"""
from pathlib import Path
import argparse,filecmp,hashlib,json,shutil,sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from megamix import HOLD_LINE,SHARED_HOLDS  # noqa: E402


def sha256(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda:f.read(1<<20),b''):h.update(chunk)
    return h.hexdigest()


def same_as_converted(path,copy):
    """an installed arcade song file against its converted copy; song.txt as the index step rewrites it (S lines
    naming the shared /holds/ set, megamix.share_holds)"""
    if path.name!='song.txt':return filecmp.cmp(path,copy,shallow=False)
    lines=copy.read_text(encoding='utf-8').splitlines()
    shared=['S %s %s /%s/%s'%(m.group(1),m.group(2),SHARED_HOLDS,m.group(3)) if (m:=HOLD_LINE.match(l)) else l for l in lines]
    want=copy.read_bytes() if shared==lines else ('\n'.join(shared)+'\n').encode('utf-8')
    return path.read_bytes()==want


def tracked_files(state):
    s=json.loads(Path(state).read_text(encoding='utf-8'))
    rows={}
    for p in s['packages'].values():rows.update(p['files'])
    rows.update(s.get('generated',{}))
    return rows


REPORT=Path(__file__).with_name('scan-report.txt')


def reported():
    """the files the last scan listed as damaged or read differently twice"""
    sections=REPORT.read_text(encoding='utf-8').split('\n\n')
    return [l.split(' (')[0] for sec in sections[:2] for l in sec.splitlines()[1:]]


def scan(root,converted,state,only=None):
    root=Path(root).absolute();converted=Path(converted).absolute()/'songs'
    rows=tracked_files(state)
    if only is not None:files=[root/n for n in only if (root/n).is_file()]
    else:files=sorted(p for p in root.rglob('*') if p.is_file() and not {'.megamix','arcade-batch'}&set(p.relative_to(root).parts))
    bad,unstable,unchecked=[],[],0
    for n,path in enumerate(files,1):
        name=path.relative_to(root).as_posix();found=None
        try:
            row=rows.get(name);copy=converted/name[6:] if name.startswith('songs/') else None
            if row:
                first=sha256(path) if path.stat().st_size==row['bytes'] else None
                if first!=row['sha256']:found=unstable if first and sha256(path)!=first else bad
            elif copy and copy.is_file():
                if not same_as_converted(path,copy):found=unstable if same_as_converted(path,copy) else bad
            else:unchecked+=1
        except OSError as e:
            name='%s (%s)'%(name,e);found=bad
        if found is not None:
            found.append(name)
            if len(bad)+len(unstable)<=10:print('  %s: %s'%('read differently twice' if found is unstable else 'damaged',name),flush=True)
        if n%500==0:print('checked %d of %d files: %d damaged, %d read differently twice'%(n,len(files),len(bad),len(unstable)),flush=True)
    songs=sorted({'/'.join(n.split('/')[:3]) for n in bad+unstable if n.startswith('songs/') and n.count('/')>=3})
    lines=['Damaged (the same wrong data on every read): %d files'%len(bad)]+bad
    lines+=['','Read differently on a second try (the reader, not the card): %d files'%len(unstable)]+unstable
    lines+=['','Song folders affected: %d'%len(songs)]+songs
    report=REPORT;report.write_text('\n'.join(lines)+'\n',encoding='utf-8')
    print('%d files checked, %d with nothing to compare against: %d damaged, %d read differently twice, %d song folders. '
          'Full list: %s'%(len(files)-unchecked,unchecked,len(bad),len(unstable),len(songs),report))


def forget(out):
    """Remove the songs scan-report.txt lists from an arcade_batch.py output folder, with their work folders, so the
    next run converts them again from the arcade sources"""
    out=Path(out).absolute();report=REPORT.read_text(encoding='utf-8')
    affected=set(report.split('Song folders affected:',1)[1].split('\n')[1:])
    try:ids={(r['style'],r['folder']):r['id'] for r in json.loads((out/'batch.json').read_text(encoding='utf-8'))['songs']}
    except (OSError,ValueError,KeyError):sys.exit('%s is unreadable: convert every song again (delete the folder)'%(out/'batch.json'))
    # the scan cannot check the hold sprites kept here (the installed copies moved to the shared set): a damaged one
    # makes its song's set unlike every other song's
    sets={}
    for holds in (out/'songs').glob('*/*/holds'):
        files=sorted(holds.glob('*.spr'))
        if files:sets.setdefault(hashlib.sha256(b''.join(f.name.encode()+b'\0'+f.read_bytes() for f in files)).hexdigest(),[]).append(holds)
    odd={'songs/%s/%s'%(h.parent.parent.name,h.parent.name) for v in sets.values() if len(v)==1 for h in v}
    gone=0
    for (style,folder),sid in ids.items():
        if 'songs/%s/%s'%(style,folder) in affected|odd:
            for d in (out/'songs'/style/folder,out/'work'/str(sid)):
                if d.is_dir():shutil.rmtree(d)
            gone+=1
    print('%d arcade songs will be converted again by the next arcade_batch.py run with --out "%s"'%(gone,out))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('megamix',type=Path,nargs='?',help='your MEGAMIX folder')
    p.add_argument('--forget',type=Path,metavar='ARCADE_OUT',help='instead of scanning: remove the songs the last scan '
                   'found damaged from this arcade_batch.py output folder (your PC copy), so they are converted again')
    p.add_argument('--arcade-out',type=Path,help='the folder arcade_batch.py converted into (default MEGAMIX/arcade-batch)')
    p.add_argument('--recheck',action='store_true',help='check again only the files the last scan-report.txt lists')
    p.add_argument('--state',type=Path,help='installed.json to check against (default MEGAMIX/.megamix/installed.json)')
    a=p.parse_args()
    if a.forget:forget(a.forget)
    elif not a.megamix:p.error('give your MEGAMIX folder')
    else:scan(a.megamix,a.arcade_out or a.megamix/'arcade-batch',a.state or a.megamix/'.megamix'/'installed.json',
              reported() if a.recheck else None)
