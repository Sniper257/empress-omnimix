#!/usr/bin/env python3
"""Build EMPRESS MEGAMIX from a supported original ISO. Python 3.10+, stdlib only.

  python3 megamix.py GAME.iso OUTPUT
  python3 megamix.py install APPEND_PACK MEGAMIX_DIRECTORY
  python3 megamix.py verify DIRECTORY
  python3 megamix.py cache DIRECTORY
  python3 megamix.py update "EMPRESS DVD1.iso" MEGAMIX_DIRECTORY
  python3 megamix.py index MEGAMIX_DIRECTORY

EMPRESS Disc1 creates a base; all other supported discs create independent append
packs. An adjacent release.mmr supplies pinned runtimes, graphics and recipes.
Maintainer generation lives separately in freeze_release.py and tools/offdisc.
"""
import argparse
import hashlib
import io
import json
import re
import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path, PurePosixPath
import shutil
import sys
import uuid
import zipfile

import source_versions
import folder_presentation

from audio_transform import convert as convert_audio,assemble_bank
import bank_fix
from bank_fix import fixed as fixed_bank,FIXED as FIXED_BANKS
import dvd_size
import title_colours
import title_fixes
import start_bpm
import charge_notes
import song_levels
from vcdiff import decode
from xor_delta import decode as decode_xor

SCHEMA = 1
CHUNK = 8 * 1024 * 1024
MUTABLE = {'launcher.cfg', 'launcher.cfg.pending', 'debug.cfg'}
DYNAMIC = {'songs/styles.txt', 'launcher/source.id'}
SOURCES = {'id','pb','djt','gold','distorted','happysky','red','tenth','ninth','usa','eighth','seventh','sixth','fifth','fourth','third'}


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=True).encode()


def hash_bytes(value):
    return hashlib.sha256(value).hexdigest()


def hash_file(path, progress=None):
    h = hashlib.sha256()
    total=Path(path).stat().st_size;done=0;last=0
    with Path(path).open('rb') as f:
        while block := f.read(CHUNK):
            h.update(block);done+=len(block)
            percent=done*100//max(1,total)
            if progress and percent>=last+10:
                progress(f'Checking ISO: {percent}%');last=percent
    return h.hexdigest()


def asset_path(sha256):
    # Short, bounded buckets shared by exact bytes across every disc pack.
    return 'a/'+sha256[:2]+'/'+sha256[2:34]


def relative(name):
    if not isinstance(name,str):raise ValueError('Invalid package path type')
    p = PurePosixPath(name)
    if not isinstance(name, str) or not name or '\\' in name or ':' in name or '\0' in name or p.is_absolute() or any(x in ('', '.', '..') for x in name.split('/')):
        raise ValueError('Invalid package path: '+repr(name))
    return p


def path_in(root, name):
    p = relative(name)
    root = Path(root).absolute()
    path = root.joinpath(*p.parts)
    if root.is_symlink() or any(q.is_symlink() for q in [path, *path.parents] if q != root.parent and root in [q, *q.parents]):
        raise ValueError('Symlink in destination: '+name)
    if not path.resolve().is_relative_to(root.resolve()):
        raise ValueError('Package path escapes destination: '+name)
    return path


def save_json(path, value):
    write_atomic(path, json.dumps(value, indent=2, sort_keys=True)+'\n')


def write_atomic(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name+'.writing')
    if tmp.is_symlink():
        raise ValueError('Refusing symlink temporary file: '+str(tmp))
    with tmp.open('wb') as f:
        f.write(value.encode() if isinstance(value, str) else value)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


def flush_files(paths):
    """Onto the drive with them, several at a time: one by one as they are written, each would wait for it."""
    def flush(path):
        with open(path,'r+b')as f:os.fsync(f.fileno())
    with ThreadPoolExecutor(8)as pool:list(pool.map(flush,paths))


def linked(source,path):
    """The file at another place too, without a copy, where the drive can."""
    try:os.link(source,path)
    except (OSError,NotImplementedError):return False
    return True


def sync_directory(root):
    # FAT/removable filesystems and Windows do not all support directory fsync.
    if os.name == 'posix':
        try:
            fd = os.open(root, os.O_RDONLY)
            try:
                os.fsync(fd)
            finally:
                os.close(fd)
        except OSError:
            pass


class Extent:
    def __init__(self, f, offset, size, total):
        if min(offset, size) < 0 or offset+size > total:
            raise ValueError('Source extent outside original ISO')
        self.f, self.offset, self.size, self.at = f, offset, size, 0

    def seek(self, at):
        if at < 0 or at > self.size:
            raise ValueError('Patch seeks outside source extent')
        self.at = at

    def read(self, n):
        if n < 0 or self.at+n > self.size:
            raise ValueError('Patch reads outside source extent')
        self.f.seek(self.offset+self.at)
        out = self.f.read(n)
        self.at += len(out)
        return out


_pack_movies = {}


def accepted(name, row):
    """The SHA256s a file recorded as row may have: its own, the Fix Patcher's fixed bank, its title-coloured form, a
    song pack song.txt naming its shrunk movie (arcade_movie.py)."""
    shrunk = _pack_movies.get(name)
    return bank_fix.accepted(name, row) + title_colours.accepted(name, row) + title_fixes.accepted(name, row) + \
        ((shrunk['edited'],) if shrunk and shrunk.get('edited') and shrunk['original'] == row['sha256'] else ())


def check_files(root, files, resolve=None):
    title_colours.load(root);title_fixes.load(root)
    record = Path(root) / PACK_MOVIES
    _pack_movies.clear()
    gone = dvd_size.dropped(root)
    if record.is_file():
        _pack_movies.update(json.loads(record.read_text(encoding='utf-8')))
    failures = []
    for name, row in sorted(files.items()):
        if name in gone and not (Path(root)/name).exists():
            continue
        try:
            path = resolve(name) if resolve is not None else path_in(root, name)
            if hash_file(path) not in accepted(name, row):   # a redrawn title or edited song.txt has another size
                failures.append(name+': size/SHA256 mismatch')
        except OSError as e:
            failures.append(name+': '+str(e))
    return failures


def content_id(manifest):
    core=dict(manifest);core.pop('content_id',None)
    if core.get('kind')=='append':
        # Provenance/global-table extensions do not change this source's bytes.
        core.pop('generator_revision',None);core.pop('asset_map_hash',None)
    return hash_bytes(canonical(core))


def validate_manifest(manifest):
    if manifest.get('schema') != SCHEMA or manifest.get('kind') not in ('base','append') or manifest.get('source') not in SOURCES:
        raise ValueError('Unsupported MEGAMIX package')
    if manifest.get('content_id') != content_id(manifest):
        raise ValueError('Package manifest identity mismatch')
    if any(k in manifest for k in ('font_profile','font_rendered','font_request')):
        from font_folder import validate as validate_fonts
        validate_fonts(manifest)
    source = manifest['source']
    if (source == 'id') != (manifest['kind'] == 'base'):
        raise ValueError('Only EMPRESS Disc1 can create a base')
    seen = set()
    for name, row in manifest['files'].items():
        relative(name)
        if name.casefold() in seen or row['bytes'] < 0 or len(row['sha256']) != 64:
            raise ValueError('Invalid/colliding package file record')
        seen.add(name.casefold())
    for song in manifest['songs']:
        if song['source'] != source or not isinstance(song['sid'],int) or song['sid'] < 0:
            raise ValueError('Invalid song source identity')
        if manifest['kind'] == 'append' and song['dir'] != source+'_'+str(song['sid']):
            raise ValueError('Append song folders must be source-owned')
    if manifest['kind']=='base':
        mapping=manifest['asset_map']
        if hash_bytes(canonical(mapping))!=manifest['asset_map_hash']:
            raise ValueError('Static asset table identity mismatch')
        for name,row in manifest['files'].items():
            original=manifest.get('font_rendered',{}).get('originals',{}).get(name,row)
            if name.startswith('a/') and mapping.get(name)!=original['sha256']:
                raise ValueError('Base asset does not match the static asset table')
    if manifest['kind']=='append':
        owned = ['a'] + ['songs/'+r['style']+'/'+r['dir'] for r in manifest['songs']]
        if sorted(manifest['payload_prefixes']) != sorted(owned):
            raise ValueError('Append prefixes do not match their source')
    if 'deferred_text' in manifest or 'text_bases' in manifest:
        import deferred_text
        deferred_text.validate_base(manifest);deferred_text.transport(manifest)
    source_versions.validate(manifest)
    folder_presentation.validate(manifest)
    return manifest


def read_manifest(root):
    path = path_in(root, 'megamix-package.json')
    manifest = json.loads(path.read_text(encoding='utf-8'))
    return validate_manifest(manifest)


def verify(root):
    root = Path(root).absolute()
    if (root/'megamix-package.json').is_file() and not (root/'.megamix/installed.json').exists():
        info = read_manifest(root)
        if info.get('deferred_text'):
            from deferred_text import pack_files
            return check_files(root,pack_files(info))
        return check_files(root, info['files'])
    state = json.loads(path_in(root, '.megamix/installed.json').read_text(encoding='utf-8'))
    if state.get('schema') != SCHEMA:
        raise ValueError('Unsupported installed manifest')
    if (root/'.megamix/install-journal.json').exists():
        raise ValueError('Installation interrupted; repeat the same install command to finish')
    presentation=folder_presentation.paths(state)
    expected = {}
    for source,package in state['packages'].items():
        validate_manifest(package)
        if source!=package['source']:raise ValueError('Installed source key mismatch')
        for name, row in package['files'].items():
            if name not in presentation and name not in MUTABLE and name not in DYNAMIC and not (name.startswith('songs/') and name.endswith('/index.txt')):
                if name in expected and expected[name] != row:
                    raise ValueError('Conflicting installed packages: '+name)
                expected[name] = row
    failures = check_files(root, expected)
    if not presentation.issubset(state['generated']):raise ValueError('Folder presentation activation is incomplete')
    failures += check_files(root, state['generated'])
    return failures


def active_songs(state, enabled_styles=None):
    """Resolve immutable chart coverage before allocating per-row game tables."""
    songs=[r for p in state['packages'].values()for r in p['songs']]
    if enabled_styles is not None:songs=[r for r in songs if r['style']in enabled_styles]
    selection=state['packages']['id'].get('selection')
    if selection is None:return songs # Compatibility with earlier manifests.
    available={r['source']+':'+str(r['sid']):r for r in songs};winners={}
    for key in available:
        row=selection[key]
        for chart in row['charts']:
            rank=(chart['preferred']>>1,row['rank'],chart['preferred']&1,-int(row['source_id'],16),chart['column'])
            if chart['group']not in winners or rank>winners[chart['group']][0]:winners[chart['group']]=(rank,key)
    keep={key for _,key in winners.values()}|{k for k,r in available.items()if r['source']=='id'}
    # Variants require their source-local parent to remain selectable, and vice versa.
    edges=[(key,peer)for key in available for peer in selection[key].get('peers',[])if peer in available]
    changed=True
    while changed:
        changed=False
        for a,b in edges:
            if (a in keep or b in keep)and not(a in keep and b in keep):keep.update((a,b));changed=True
    return [r for key,r in available.items()if key in keep]


def revived_hidden(root):
    """Console songs an arcade revival replaces (songs/revived.txt, revivals.py: `keep arcade`): left out of the lists."""
    p=path_in(root,'songs/revived.txt')
    lines=[l.split() for l in p.read_text(encoding='utf-8',errors='replace').splitlines()] if p.is_file() else []
    if ['keep','arcade'] not in lines:return frozenset()
    return frozenset(tuple(l[1].split('/',1)) for l in lines if len(l)==2 and l[0]!='keep' and l[1].count('/')==1)


def indexed_songs(state,hidden=frozenset()):
    """Keep every row that can be needed by a launcher folder selection."""
    rows=[r for p in state['packages'].values()for r in p['songs']if(r['style'],r['dir'])not in hidden]
    selection=state['packages']['id'].get('selection')
    if selection is None:return rows
    key=lambda r:r['source']+':'+str(r['sid'])
    keep={key(r)for style in {r['style']for r in rows}for r in active_songs(state,{style})}
    available={key(r):r for r in rows};changed=True
    while changed:
        old=set(keep)
        for k in list(keep):keep.update(p for p in selection[k].get('peers',[])if p in available)
        changed=keep!=old
    return [r for r in rows if key(r)in keep]


def coverage_text(state,indexed,styles):
    """Small conditional masks: evaluate AFTER the user selects enabled folders."""
    selection=state['packages']['id'].get('selection');lines=['V 1']
    if selection is None:return 'V 1\n'
    if len(styles)>64:raise ValueError('Too many folders for the release index ABI')
    for i,name in enumerate(styles):lines.append(f'S {i} {name}')
    rows={r['source']+':'+str(r['sid']):r for r in indexed};bits={s:1<<i for i,s in enumerate(styles)};groups={};ranks={};edges={k:set()for k in rows}
    for key,row in sorted(rows.items(),key=lambda item:(styles.index(item[1]['style']),item[1]['dir'])):
        m=selection[key];ranks[key]=[]
        for chart in m['charts']:
            rank=(chart['preferred']>>1,m['rank'],chart['preferred']&1,-int(m['source_id'],16),chart['column']);ranks[key].append((chart['group'],rank));groups.setdefault(chart['group'],[]).append((rank,bits[row['style']]))
        for peer in m.get('peers',[]):
            if peer in rows:edges[key].add(peer);edges[peer].add(key)
    for key,row in sorted(rows.items(),key=lambda item:(styles.index(item[1]['style']),item[1]['dir'])):
        if row['source']=='id':continue
        component={key};todo=[key]
        while todo:
            for peer in edges[todo.pop()]-component:component.add(peer);todo.append(peer)
        # Known retail variants share a folder. Preserve cross-folder components
        # conservatively if future metadata introduces one.
        if len({rows[k]['style']for k in component})!=1:continue
        masks=set()
        for peer in component:
            for group,rank in ranks[peer]:
                mask=0
                for other,bit in groups[group]:
                    if other>rank:mask|=bit
                masks.add(mask)
        if masks and 0 not in masks:lines.append('D '+str(styles.index(row['style']))+' '+row['dir']+' '+' '.join(format(m,'x')for m in sorted(masks)))
    return '\n'.join(lines)+'\n'


def source_seal(state,edits=''):
    identity={'activation_policy':2,'contract': state['contract'], 'packages': {k:v['content_id'] for k,v in state['packages'].items()}}
    if edits:identity['edits']=edits
    return hash_bytes(canonical(identity))


PACK_MOVIES = '.megamix/pack-movies.json'   # arcade_movie.py's record of shrunk song pack movies
MOVIE_STARTS = '.megamix/movie-starts.json'  # ... and of the frame each arcade song's movie starts at
HOLD_SET = '.megamix/hold-sprites.id'       # the shared charge-note sprites (record_holds)
EDITS = (title_colours.RECORD, title_fixes.RECORD, PACK_MOVIES, MOVIE_STARTS, HOLD_SET, start_bpm.RECORD, charge_notes.RECORD)


def edits_token(root):
    """What was changed in place since the packages were installed ('' for nothing): the launcher's cache key sees
    song.txt files but not sprites or records, so the source seal carries it."""
    found = [path.read_bytes() for path in (path_in(root, n) for n in EDITS) if path.is_file()]
    return hash_bytes(b'\0'.join(found)) if found else ''


def indexes(state,hidden=frozenset(),edits=''):
    by_style = {}
    indexed=indexed_songs(state,hidden)
    for song in indexed:
        style, folder = song['style'], song['dir']
        relative(style);relative(folder)
        if '/' in style or '/' in folder:
            raise ValueError('Invalid song folder identity')
        by_style.setdefault(style, set()).add(folder)
    known = state['style_order']
    if set(by_style)-set(known):
        raise ValueError('Unsupported style in package')
    out = {'songs/styles.txt': ''.join(st+'\n' for st in known if st in by_style)}
    for style in known:
        out['songs/'+style+'/index.txt'] = ''.join(n+'\n' for n in sorted(by_style.get(style, [])))
    out['catalog/coverage.txt']=coverage_text(state,indexed,[st for st in known if st in by_style])
    # Independent of preferences, save updates, import order and timestamps.
    out['launcher/source.id'] = source_seal(state,edits)
    return out


def local_order(root):
    p=path_in(root,'songs/styles.txt')
    if not p.is_file():return []
    out=[]
    for st in p.read_text(encoding='utf-8',errors='replace').splitlines():
        st=st.strip()
        if st and st.casefold() not in {o.casefold() for o in out}:out.append(st)
    return out


def local_songs(root, state):
    """Song folders added by hand (converted songs), as listed in the current
    indexes: kept when indexes are regenerated. {style: [folder, ...]} in order."""
    owned={(r['style'],r['dir']) for p in state['packages'].values() for r in p['songs']}
    styles_path=path_in(root,'songs/styles.txt')
    if not styles_path.is_file():return {}
    out={}
    for style in styles_path.read_text(encoding='utf-8',errors='replace').splitlines():
        style=style.strip()
        if not style or '/' in style or '\\' in style or style in ('.','..') or style.casefold() in {o.casefold() for o in out}:continue
        index=path_in(root,'songs/'+style+'/index.txt')
        if not index.is_file():continue
        rows=[]
        for d in index.read_text(encoding='utf-8',errors='replace').splitlines():
            d=d.strip()
            if d and '/' not in d and '\\' not in d and d not in ('.','..') and (style,d) not in owned and d not in rows and path_in(root,'songs/'+style+'/'+d+'/song.txt').is_file():rows.append(d)
        if rows:out[style]=rows
    return out


def activate_indexes(root, state):
    local=local_songs(root,state);hidden=revived_hidden(root)|dvd_size.hidden(root,state)
    generated = indexes(state,hidden,edits_token(root))
    if local:
        styles=generated['songs/styles.txt'].splitlines()
        for style,rows in local.items():
            name='songs/'+style+'/index.txt'
            listed=generated.get(name,'').splitlines()
            generated[name]=''.join(n+'\n' for n in listed+[d for d in rows if d not in listed])
            if style not in styles:styles.append(style)
        # Keep the user's order from the current styles.txt; new styles go where
        # the release order puts them.
        current=[st for st in local_order(root) if st in styles]
        for st in styles:
            if st not in current:
                after=[c for c in current if c in state['style_order'] and st in state['style_order'] and state['style_order'].index(c)<state['style_order'].index(st)]
                current.insert(current.index(after[-1])+1 if after else (0 if st in state['style_order'] else len(current)),st)
        styles=current
        generated['songs/styles.txt']=''.join(st+'\n' for st in styles)
        # The launcher requires coverage S lines to match songs/styles.txt exactly.
        generated['catalog/coverage.txt']=coverage_text(state,indexed_songs(state,hidden),styles)
    generated.update(folder_presentation.generated(state,lambda name:path_in(root,name).read_bytes()))
    state['generated'] = {}
    for name, text in generated.items():
        write_atomic(path_in(root, name), text)
        data=text.encode() if isinstance(text,str) else text
        state['generated'][name] = {'bytes': len(data), 'sha256': hash_bytes(data)}
    save_json(path_in(root, '.megamix/installed.json'), state)
    sync_directory(root)


def finalize_base(stage, manifest):
    state = {'schema': SCHEMA, 'contract': manifest['contract'], 'style_order': manifest['style_order'], 'packages': {manifest['source']:manifest}, 'generated': {}}
    # These are new-user defaults, never copied from a development/user profile.
    write_atomic(stage/'launcher.cfg', 'video 0\nlanebright 10\nbeamlen 10\nnoteh 10\nsaveformat 2\nsaveuuid '+uuid.uuid4().hex+'\nprofileprompt 0\n')
    write_atomic(stage/'launcher.cfg.pending', '')
    write_atomic(stage/'debug.cfg', 'debug 0\nprepprobe 0\ninputlog 0\nlauncherlog 0\nsaveprofile 0\nselectprofile 0\nselectosd 0\n')
    for name in ['cache','logs']:
        (stage/name).mkdir(exist_ok=True)
    activate_indexes(stage, state)


def build(iso, output, bundle, target='console', progress=print, fonts=None):
    output=Path(output).absolute()
    if output.exists()or output.is_symlink():raise ValueError('Output already exists. Choose a new directory; use install to add a pack.')
    if not Path(iso).is_file():raise ValueError('ISO file does not exist: '+str(iso))
    output.parent.mkdir(parents=True,exist_ok=True)
    lock=output.with_name('.'+output.name+'.megamix-build.lock')
    try:fd=os.open(lock,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    except FileExistsError:
        raise ValueError('A build is active or was forcibly stopped. Check its process before removing '+str(lock))from None
    try:
        with os.fdopen(fd,'w')as f:f.write(str(os.getpid())+'\n')
        return _build(iso,output,bundle,target,progress,fonts)
    finally:lock.unlink(missing_ok=True)


def _build(iso, output, bundle, target='console', progress=print, fonts=None):
    iso, output = Path(iso).absolute(), Path(output).absolute()
    if output.exists() or output.is_symlink():
        raise ValueError('Output already exists. Choose a new directory; use install to add a pack.')
    with zipfile.ZipFile(bundle) as archive:
        release = json.loads(archive.read('release.json'))
        if release.get('schema') != SCHEMA:
            raise ValueError('Unsupported release bundle')
        candidates = [d for d in release['discs'] if d['iso']['bytes'] == iso.stat().st_size]
        if not candidates:
            raise ValueError('ISO size is not a supported original PS2 IIDX disc (3rd–16/PB/USA)')
        progress('Checking original ISO SHA256…')
        fingerprint = hash_file(iso, progress)
        disc = next((d for d in candidates if d['iso']['sha256'] == fingerprint), None)
        if disc is None:
            raise ValueError('Unsupported or modified ISO. Expected an exact original dump; input was not changed.')
        recipe_name = disc['recipes'][target] if disc['kind']=='base' else disc['recipes']['append']
        recipe = json.loads(archive.read(recipe_name))
        font_outputs=set()
        if fonts is not None:
            from font_folder import prepare
            archive,recipe,font_outputs=prepare(archive,recipe,fonts,progress)
        manifest = validate_manifest(recipe['package'])
        if manifest['kind']=='base'and manifest.get('selection')and manifest.get('activation_policy')!=2:raise ValueError('This bundle needs its matching launcher/index builder')
        progress('Recognized '+disc['name']+' → '+manifest['kind']+' package')
        output.parent.mkdir(parents=True, exist_ok=True)
        stage = output.with_name('.'+output.name+'.megamix-incomplete')
        if stage.is_symlink():
            raise ValueError('Staging directory is a symlink')
        job = {'schema':SCHEMA, 'iso':fingerprint, 'recipe':hash_bytes(canonical(recipe)), 'output':str(output)}
        if stage.exists():
            begun=json.loads((stage/'build-journal.json').read_text(encoding='utf-8'))
            if begun != job:
                if dict(begun,recipe=job['recipe']) != job:raise ValueError('Staging directory belongs to a different build')
                # another release began it: what it has in common stays, every file is checked by its SHA256 below
                for p in [p for p in stage.rglob('*') if p.is_file() and p.relative_to(stage).as_posix() not in recipe['files']]:p.unlink()
                save_json(stage/'build-journal.json', job)
            progress('Resuming verified staged files…')
        else:
            stage.mkdir()
            save_json(stage/'build-journal.json', job)
        if manifest.get('deferred_text'):
            from deferred_text import pack_files
            build_files=pack_files(manifest)
        else:build_files=manifest['files']
        total = sum(r['bytes'] for r in build_files.values())
        present = sum(path_in(stage,n).stat().st_size for n in build_files if path_in(stage,n).is_file())
        if shutil.disk_usage(stage).free < max(0,total-present)+16*1024*1024:
            raise ValueError('Not enough free space for output (need approximately '+str(total)+' bytes)')
        blobs_checked = set();text_atlases={};text_generators={}
        deferred_jobs={};written=[]                      # a run that is cut off before they are flushed checks their hashes
        if manifest.get('deferred_text'):
            from deferred_text import capture,transport
            deferred_jobs,_=transport(manifest)
        with iso.open('rb') as src:
            if deferred_jobs:capture(stage,manifest,recipe,archive,lambda at,n:Extent(src,at,n,iso.stat().st_size).read(n))
            for i, (name, row) in enumerate(sorted(recipe['files'].items(), key=lambda item:(item[1].get('offset',iso.stat().st_size),item[0])), 1):
                if name in deferred_jobs:continue
                expected = manifest['files'][name]
                path = path_in(stage, name)
                if name not in font_outputs and row['op']!='launcher' and path.is_file() and path.stat().st_size == expected['bytes'] and hash_file(path) in accepted(name, expected):
                    continue
                path.parent.mkdir(parents=True, exist_ok=True)
                tmp = path.with_name(path.name+'.building')
                if tmp.is_symlink():
                    raise ValueError('Symlink build temporary')
                with tmp.open('wb') as dst:
                    if row['op'] == 'copy':
                        view = Extent(src, row['offset'], expected['bytes'], iso.stat().st_size)
                        left = expected['bytes']
                        while left:
                            chunk = view.read(min(left, CHUNK))
                            if not chunk:raise ValueError('Short ISO read')
                            dst.write(chunk);left -= len(chunk)
                    elif row['op']=='bank':
                        if 'prefix_edit'in row:
                            from source_edit import apply
                            prefix=apply(row['prefix_edit'],lambda at,n:Extent(src,at,n,iso.stat().st_size).read(n))
                        else:
                            prefix=archive.read('blobs/'+row['blob'])
                            if hash_bytes(prefix)!=row['blob']:raise ValueError('Corrupt bank header blob')
                        if not 0<=row['source_bytes']<=64*1024*1024:raise ValueError('Bank source exceeds bounds')
                        view=Extent(src,row['offset'],row['source_bytes'],iso.stat().st_size)
                        bank_source=io.BytesIO(view.read(row['source_bytes']))
                        for chunk in assemble_bank(prefix,bank_source,row['spans'],expected['bytes']):dst.write(chunk)
                    elif row['op']=='chart':
                        from chart_transform import convert as convert_chart
                        if not 0<row['source_bytes']<=16*1024*1024:raise ValueError('Chart source exceeds bounds')
                        view=Extent(src,row['offset'],row['source_bytes'],iso.stat().st_size)
                        dst.write(convert_chart(row['transform'],view.read(row['source_bytes']),expected['bytes']))
                    elif row['op']=='bga':
                        from bga_transform import from_iso as convert_bga
                        total_iso_bytes=iso.stat().st_size
                        def bga_read(at,size):
                            return Extent(src,at,size,total_iso_bytes).read(size)
                        dst.write(convert_bga(row,bga_read))
                    elif row['op']=='startup':
                        from startup_art import from_iso
                        overlay_data=archive.read('blobs/'+row['overlay'])
                        dst.write(from_iso(row,lambda at,n:Extent(src,at,n,iso.stat().st_size).read(n),overlay_data))
                    elif row['op']=='text':
                        from text_assets import Generator
                        from text_raster import Atlas
                        text_font=None
                        if row['kind']!='native':
                            if row['atlas'] not in text_atlases:
                                font_data=archive.read('blobs/'+row['atlas'])
                                if hash_bytes(font_data)!=row['atlas']:raise ValueError('Corrupt font atlas blob')
                                text_atlases[row['atlas']]=Atlas(font_data)
                            text_font=text_atlases[row['atlas']]
                        # Base palette inputs can only be read from this owning ISO.
                        # Append/base-dependent jobs are finalized separately, never
                        # by borrowing another disc's bytes from this ISO.
                        def text_read(which,at,size):
                            if which=='base' and manifest['source']!='id':raise ValueError('Text palette requires installed base resources')
                            return Extent(src,at,size,iso.stat().st_size).read(size)
                        key=row.get('atlas')
                        if key not in text_generators:text_generators[key]=Generator(text_font,text_read)
                        dst.write(text_generators[key].generate(row))
                    elif row['op']=='container':
                        from source_edit import normalize_container
                        if not 0<row['source_bytes']<=16*1024*1024:raise ValueError('Container source exceeds bounds')
                        view=Extent(src,row['offset'],row['source_bytes'],iso.stat().st_size)
                        dst.write(normalize_container(view.read(row['source_bytes'])))
                    elif row['op']=='launcher':
                        from iso_launcher import fill,pack
                        if row.get('packing')and manifest.get('derived_launcher')!=dict(schema=1,template_sha256=row['recipe']['template_sha256'],unpacked_sha256=row['recipe']['unpacked_sha256']):raise ValueError('Launcher source identity mismatch')
                        template=archive.read('blobs/'+row['template'])
                        raw=fill(template,row['recipe'],lambda at,n:Extent(src,at,n,iso.stat().st_size).read(n))
                        if row.get('packing'):
                            stub=archive.read('blobs/'+row['stub']);raw=pack(raw,stub,row['packing'])
                            from iso_launcher import verify_packed
                            verify_packed(raw,row['memory'],row['packing'])
                        dst.write(raw)
                    elif row['op']=='edit':
                        from source_edit import apply
                        dst.write(apply(row,lambda at,n:Extent(src,at,n,iso.stat().st_size).read(n)))
                    elif row['op']=='audio':
                        if not 0<=row['source_bytes']<=64*1024*1024:raise ValueError('Audio source exceeds bounds')
                        view=Extent(src,row['offset'],row['source_bytes'],iso.stat().st_size)
                        dst.write(fixed_bank(name,convert_audio(row['transform'],view.read(row['source_bytes']),expected['bytes'])))
                    elif row['op'] in ('blob','patch','xor'):
                        blob = archive.read('blobs/'+row['blob'])
                        if row['blob'] not in blobs_checked:
                            if hash_bytes(blob) != row['blob']:raise ValueError('Corrupt release blob')
                            blobs_checked.add(row['blob'])
                        if row['op']=='blob':
                            dst.write(blob)
                        else:
                            view = Extent(src,row['offset'],row['source_bytes'],iso.stat().st_size)
                            chunks=decode_xor(blob,view,row['source_bytes'],expected['bytes'],row.get('shift',0))if row['op']=='xor'else decode(blob,view,expected['bytes'])
                            for chunk in chunks:dst.write(chunk)
                    else:
                        raise ValueError('Unknown release recipe operation')
                if name in font_outputs:
                    expected=dict(bytes=tmp.stat().st_size,sha256=hash_file(tmp));manifest['files'][name]=expected
                if row['op']=='launcher'and row.get('packing'):
                    expected=dict(bytes=tmp.stat().st_size,sha256=hash_file(tmp));manifest['files'][name]=expected
                if tmp.stat().st_size != expected['bytes'] or hash_file(tmp) not in accepted(name, expected):
                    raise ValueError('Generated file failed SHA256: '+name)
                os.replace(tmp,path);written.append(path)
                if i==1 or i%100==0:progress(f'Built {i}/{len(recipe["files"])} files')
        if set(recipe['files']) != set(manifest['files']):
            raise ValueError('Incomplete release recipe')
        if deferred_jobs:
            from deferred_text import pack_files
            failures=check_files(stage,pack_files(manifest))
        else:failures = check_files(stage, manifest['files'])
        if failures:raise ValueError('\n'.join(failures[:10]))
        flush_files(written)
        manifest['content_id']=content_id(manifest)
        validate_manifest(manifest)
        save_json(stage/'megamix-package.json',manifest)
        if manifest['kind']=='base':finalize_base(stage,manifest)
        (stage/'build-journal.json').unlink()
        sync_directory(stage)
        # Do not replace a directory created by another process while we built.
        if output.exists():raise ValueError('Output appeared during build; staged files retained')
        stage.rename(output)
        sync_directory(output.parent)
        progress('Verified '+manifest['kind']+' ready: '+str(output))
    return manifest


def install(pack, root, progress=print, link=False):
    """link: the pack goes afterwards, so its files are linked into the folder, not copied, where they can be."""
    pack,root=Path(pack).absolute(),Path(root).absolute()
    manifest=read_manifest(pack)
    state=json.loads(path_in(root,'.megamix/installed.json').read_text(encoding='utf-8'))
    base=state['packages']['id']
    if base.get('font_profile') or manifest.get('font_request') or manifest.get('font_rendered'):
        from font_folder import normalized_pack
        validate_manifest(base)
        with normalized_pack(pack,root,manifest,base,progress)as (manifest,resolve):
            return _install(pack,root,progress,manifest,resolve,link)
    return _install(pack,root,progress,manifest,lambda n:path_in(pack,n),link)


def _install(pack, root, progress, manifest, resolve, link=False):
    if manifest['kind']!='append':raise ValueError('install expects an append pack')
    if manifest.get('deferred_text'):
        from deferred_text import pack_files
        failures=check_files(pack,pack_files(manifest),resolve)
    else:failures=check_files(pack,manifest['files'],resolve)
    if failures:raise ValueError('Damaged append pack: '+'; '.join(failures[:10]))
    state=json.loads(path_in(root,'.megamix/installed.json').read_text(encoding='utf-8'))
    for installed in state['packages'].values():validate_manifest(installed)
    if state['contract']!=manifest['contract']:raise ValueError('Pack/base release contracts differ; use a matching release')
    base=state['packages']['id']
    if base.get('listing_family_policy')==1 and manifest.get('song_versions')!=base.get('song_versions'):
        raise ValueError('Use the matching R167 or newer builder for additional append packs')
    if base.get('song_versions') and base['song_versions']!=source_versions.POLICY:
        raise ValueError('Update the base with the matching catalog hotfix before adding packs')
    routes={n:n for n in manifest['files']};rewritten={}
    if base.get('song_versions'):
        manifest,routes,rewritten=source_versions.normalize(manifest,lambda n:resolve(n).read_bytes())
    elif manifest.get('song_versions'):
        raise ValueError('Update the base song-version policy with the supplied hotfix first')
    if base.get('selection')and base.get('activation_policy')!=2:raise ValueError('Update the base to its paired folder-aware release first')
    for name,row in manifest['files'].items():
        original=manifest.get('font_rendered',{}).get('originals',{}).get(name,row)
        if name.startswith('a/') and base['asset_map'].get(name)!=original['sha256']:
            raise ValueError('Append asset does not match the base static asset table: '+name)
    key=manifest['source'];previous=state['packages'].get(key)
    if previous and previous['content_id']!=manifest['content_id']:
        if not folder_presentation.same_song_payload(previous,manifest):
            raise ValueError('Different revision of this source is installed; a runtime/data upgrade needs an explicit migration')
    if previous and previous.get('folder_art') and not manifest.get('folder_art'):
        if path_in(root,'.megamix/install-journal.json').exists():raise ValueError('Finish the interrupted pack installation first')
        # Reimporting an older PB pack must not undo the presentation hotfix.
        failures=check_files(root,{n:previous['files'][n] for r in previous['folder_art'].values() for k,n in r.items() if k in ('label','caption')})
        if failures:raise ValueError('Installed PB artwork is damaged: '+'; '.join(failures[:10]))
        progress('Source already installed with newer folder artwork; no downgrade')
        return
    # Packages own only namespaced payloads. They cannot carry configuration,
    # catalogs, executables, source seals or global style/index replacements.
    allowed=manifest['payload_prefixes']
    for n in manifest['files']:
        if not any(n.startswith(p+'/') for p in allowed) or n in MUTABLE or n in DYNAMIC or n.endswith('/index.txt'):
            raise ValueError('Append pack attempts to replace shared/user data: '+n)
    other={n:r for k,v in state['packages'].items() if k!=key for n,r in v['files'].items()}
    for name in set(other)&set(manifest['files']):
        if not name.startswith('a/') or other[name]!=manifest['files'][name]:
            raise ValueError('Append payload conflicts with another source: '+name)
    journal=path_in(root,'.megamix/install-journal.json')
    transaction={'source':key,'content_id':manifest['content_id']}
    if journal.exists() and json.loads(journal.read_text(encoding='utf-8'))!=transaction:
        raise ValueError('Finish the previous interrupted pack install first')
    if dvd_size.enabled(root):
        raise ValueError('This folder was made to fit on a DVD, without the EMPRESS disc\'s songs; packs need a new folder')
    # Refuse existing unrelated payloads before writing anything.
    title_colours.load(root);title_fixes.load(root)
    missing=0
    for n,row in manifest['files'].items():
        dst=path_in(root,n)
        if not dst.exists():missing+=1
        if dst.exists() and hash_file(dst) not in accepted(n,row):
            raise ValueError('Existing payload differs; preserved without replacement: '+n)
    if previous and previous['content_id']==manifest['content_id'] and not journal.exists()and not missing:
        progress('Source already installed; payload verified, nothing changed')
        return
    lock=path_in(root,'.megamix/install.lock')
    try:
        fd=os.open(lock,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    except FileExistsError:
        raise ValueError('Another installer is active, or left install.lock after a forced stop. Check it before removing that lock.') from None
    try:
        with os.fdopen(fd,'w') as f:f.write(str(os.getpid())+'\n')
        materialized=None
        if manifest.get('deferred_text'):
            from deferred_text import materialize
            materialized=materialize(pack,root,manifest,base,progress,resolve)
        save_json(journal,transaction)
        path_in(root,'launcher/source.id').unlink(missing_ok=True)
        for i,(n,row) in enumerate(sorted(manifest['files'].items()),1):
            dst=path_in(root,n)
            if not dst.exists():
                dst.parent.mkdir(parents=True,exist_ok=True)
                tmp=dst.with_name(dst.name+'.installing')
                if tmp.is_symlink():raise ValueError('Symlink installation temporary')
                tmp.unlink(missing_ok=True)
                source=None if n in rewritten else path_in(materialized,routes[n])if materialized is not None and routes[n] in manifest['deferred_text']['jobs']else resolve(routes[n])
                if not(link and source and linked(source,tmp)):
                    with tmp.open('wb') as out:
                        if source is None:out.write(rewritten[n])
                        else:
                            with source.open('rb') as src:shutil.copyfileobj(src,out,CHUNK)
                        out.flush();os.fsync(out.fileno())
                if hash_file(tmp) not in accepted(n,row):raise ValueError('Copied pack hash mismatch: '+n)
                os.replace(tmp,dst)
            if i==1 or i%200==0:progress(f'Installed {i}/{len(manifest["files"])} files')
        failures=check_files(root,manifest['files'])
        if failures:raise ValueError('; '.join(failures[:10]))
        state['packages'][key]=manifest
        activate_indexes(root,state)
        journal.unlink();sync_directory(root)
        if materialized is not None:shutil.rmtree(materialized)
        progress('Append installed and verified; settings and saves preserved')
    finally:
        lock.unlink(missing_ok=True)


# Files a newer release may replace in an installed base without rebuilding it:
# the launcher, runtimes, mods and documentation. Song data, catalogs, styles,
# generated text and everything append packs own stay as installed.
UPDATABLE_PREFIXES=('launcher/','mods/','licenses/')
UPDATABLE_FILES={'MEGAMIX.ELF','mods.txt','patch-catalog.json','PATCHES.md','README.txt','README-ja.txt','README-ko.txt'}


def updatable(name):
    return (name in UPDATABLE_FILES or name.startswith(UPDATABLE_PREFIXES)) and name not in MUTABLE and name not in DYNAMIC


def update(iso, root, bundle, progress=print):
    """Replace the launcher and runtime files of an installed base from a newer
    release with the same contract. Packs, settings, saves and caches' inputs stay."""
    iso,root=Path(iso).absolute(),Path(root).absolute()
    state_path=path_in(root,'.megamix/installed.json')
    state=json.loads(state_path.read_text(encoding='utf-8'))
    if state.get('schema')!=SCHEMA:raise ValueError('Unsupported installed manifest')
    if path_in(root,'.megamix/install-journal.json').exists():raise ValueError('Finish the interrupted pack installation first')
    for installed in state['packages'].values():validate_manifest(installed)
    base=state['packages']['id'];target=base['target']
    with zipfile.ZipFile(bundle) as archive:
        release=json.loads(archive.read('release.json'))
        if release.get('schema')!=SCHEMA:raise ValueError('Unsupported release bundle')
        if release['contract']!=state['contract']:
            raise ValueError('This release has a different data contract; build a new base instead (nothing was changed)')
        disc=next(d for d in release['discs'] if d['source']=='id')
        if iso.stat().st_size!=disc['iso']['bytes']:raise ValueError('Expected the EMPRESS Disc1 ISO used for the base')
        recipe=json.loads(archive.read(disc['recipes'][target]))
        manifest=recipe['package']
        steps={n:r for n,r in recipe['files'].items() if updatable(n) and r['op'] in ('blob','launcher')}
        journal_path=path_in(root,'.megamix/update-journal.json')
        journal=json.loads(journal_path.read_text(encoding='utf-8')) if journal_path.exists() else None
        if journal and journal.get('runtime_revision')!=manifest.get('runtime_revision'):
            raise ValueError('Finish the interrupted update with the release that started it')
        changed={n for n,r in steps.items() if base['files'].get(n)!=manifest['files'].get(n) or r['op']=='launcher'}
        new_files={}
        stage=path_in(root,'.megamix/update-stage')
        stage.mkdir(parents=True,exist_ok=True)
        with iso.open('rb') as src:
            def original(name):
                row,size=recipe['files'].get(name),manifest['files'].get(name,{}).get('bytes')
                return row and Extent(src,row['offset'],size,iso.stat().st_size).read(size)
            title_colours.keep_originals(root,original)
            for name in sorted(changed):
                row=steps[name]
                if row['op']=='launcher':
                    from iso_launcher import fill,pack,verify_packed
                    if row.get('packing') and manifest.get('derived_launcher')!=dict(schema=1,template_sha256=row['recipe']['template_sha256'],unpacked_sha256=row['recipe']['unpacked_sha256']):raise ValueError('Launcher source identity mismatch')
                    template=archive.read('blobs/'+row['template'])
                    data=fill(template,row['recipe'],lambda at,n:Extent(src,at,n,iso.stat().st_size).read(n))
                    if row.get('packing'):
                        data=pack(data,archive.read('blobs/'+row['stub']),row['packing']);verify_packed(data,row['memory'],row['packing'])
                    record={'bytes':len(data),'sha256':hash_bytes(data)}
                else:
                    data=archive.read('blobs/'+row['blob'])
                    if hash_bytes(data)!=row['blob']:raise ValueError('Corrupt release blob')
                    record=manifest['files'][name]
                    if record!={'bytes':len(data),'sha256':hash_bytes(data)}:raise ValueError('Release file record mismatch: '+name)
                if base['files'].get(name)==record:continue
                new_files[name]=record
                write_atomic(stage/hash_bytes(name.encode()),data)
    if not new_files:
        shutil.rmtree(stage,ignore_errors=True);journal_path.unlink(missing_ok=True)
        progress('Launcher and runtime already up to date; nothing changed');return
    lock=path_in(root,'.megamix/install.lock')
    try:fd=os.open(lock,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    except FileExistsError:raise ValueError('Another installer is active, or left install.lock after a forced stop. Check it before removing that lock.') from None
    try:
        with os.fdopen(fd,'w') as f:f.write(str(os.getpid())+'\n')
        save_json(journal_path,{'runtime_revision':manifest.get('runtime_revision')})
        path_in(root,'launcher/source.id').unlink(missing_ok=True)
        for name,record in sorted(new_files.items()):
            dst=path_in(root,name);tmp=stage/hash_bytes(name.encode())
            if hash_file(tmp)!=record['sha256']:raise ValueError('Staged update damaged: '+name)
            dst.parent.mkdir(parents=True,exist_ok=True);os.replace(tmp,dst)
        failures=check_files(root,new_files)
        if failures:raise ValueError('; '.join(failures[:10]))
        files=dict(base['files']);files.update(new_files)
        base=dict(base,files=files,runtime_revision=manifest.get('runtime_revision'))
        if 'derived_launcher' in manifest:base['derived_launcher']=manifest['derived_launcher']
        base['content_id']=content_id(base);validate_manifest(base)
        state['packages']['id']=base
        save_json(path_in(root,'megamix-package.json'),base)
        activate_indexes(root,state)
        journal_path.unlink();shutil.rmtree(stage,ignore_errors=True);sync_directory(root)
        progress(f'Updated {len(new_files)} launcher/runtime files to {manifest.get("runtime_revision")}; packs, settings and saves preserved. Rebuild the launcher cache if you use one.')
    finally:
        lock.unlink(missing_ok=True)


def finish_titles(root):
    song_levels.apply(root)
    start_bpm.apply(root)
    charge_notes.apply(root)
    title_fixes.apply(root)
    title_colours.recolour(root)
    reseal(root)


def reseal(root):
    """A new source seal if anything was changed in place, so the launcher uses no older cache."""
    installed=path_in(root,'.megamix/installed.json')
    if not installed.is_file() or path_in(root,'.megamix/install-journal.json').exists():return
    state=json.loads(installed.read_bytes());seal=path_in(root,'launcher/source.id')
    want=source_seal(state,edits_token(root)).encode()
    if not seal.is_file() or seal.read_bytes()!=want or state['generated'].get('launcher/source.id',{}).get('sha256')!=hash_bytes(want):
        activate_indexes(root,state)


def fix_banks(root, progress=print):
    """Fix Patcher v1.1 fix 05 on an existing installation: the keysound banks still in their original form."""
    done = 0
    for name, (size, before, _) in FIXED_BANKS.items():
        path = path_in(root, name)
        if not path.is_file() or path.stat().st_size != size or hash_file(path) != before:
            continue
        tmp = path.with_name(path.name + '.fixing')
        tmp.write_bytes(fixed_bank(name, path.read_bytes()))
        os.replace(tmp, path)
        done += 1
    if done:
        progress(f'Keysound fix: {done} 9th/10th style banks reordered (freeze during gameplay)')


def hold_sets(root):
    """{content key: [songs/<style>/<folder>/holds, ...]}: the charge-note sprite sets installed songs carry."""
    sets={}
    for holds in sorted(path_in(root,'songs').glob('*/*/holds')):
        files=sorted(holds.glob('*.spr'))
        if files:sets.setdefault(hashlib.sha256(b''.join(f.name.encode()+b'\0'+f.read_bytes() for f in files)).hexdigest(),[]).append(holds)
    return sets


def unify_holds(root, progress=print):
    """Give every song the same hold sprites. The launcher packs all songs' holds/*.spr into note containers
    #109 and #146, which take only byte-identical palettes ("sprites use different palettes"): with two sets
    installed the build fails. Keeps the 17 px set (white caps), the most used one if several. Returns the
    number of songs changed."""
    sets=hold_sets(root)
    if len(sets)<2:return 0
    def width(holds):
        f=holds/'cn_white_start.spr'
        try:return int.from_bytes(f.read_bytes()[4:6],'little')
        except OSError:return None
    # a set missing a file other songs name (an older set without bss_*.spr) would leave their S lines pointing at
    # nothing ("bad sprite"): the set with every file name comes first
    names={k:{f.name for f in v[0].glob('*.spr')} for k,v in sets.items()}
    union=set().union(*names.values())
    key,keep=sorted(sets.items(),key=lambda kv:(len(union-names[kv[0]]),width(kv[1][0])!=17,-len(kv[1]),kv[0]))[0]
    src=keep[0];changed=0
    for other,folders in sets.items():
        if other==key:continue
        for holds in folders:
            for f in holds.glob('*.spr'):f.unlink()
            for f in src.glob('*.spr'):shutil.copyfile(f,holds/f.name)
            changed+=1
    progress('Hold sprites: %d songs now use the set of %s (%d sets were installed; the launcher needs one)'%(changed,src.parent.name,len(sets)))
    return changed


SHARED_HOLDS='holds'
HOLD_LINE=re.compile(r'^S ([0-9a-f]+) ([0-9a-f]+) holds/([A-Za-z0-9_.-]+\.spr)$')


def share_holds(root, progress=print):
    """One hold sprite set for every song: the converter gives each song with holds its own copy (holds/*.spr,
    S lines in song.txt), the same files every time (unify_holds makes them so). They go to holds/ at the root
    once, each song's S lines name /holds/<file> (launcher song_path: "/" is the offdisc root) and the song's
    own copy is removed. A root set that differs from the songs' (an earlier converter's) is replaced whole: kept,
    with the new files added beside it, its palettes would not match theirs. Returns the number of songs changed."""
    root=Path(root).absolute();shared=path_in(root,SHARED_HOLDS);changed=0
    own=sorted(path_in(root,'songs').glob('*/*/holds'))
    new=next((h for h in own if any(h.glob('*.spr'))),None)
    if new and shared.is_dir() and any((shared/f.name).is_file() and (shared/f.name).read_bytes()!=f.read_bytes()
                                       for f in new.glob('*.spr')):
        for f in new.glob('*.spr'):
            tmp=shared/(f.name+'.tmp');shutil.copyfile(f,tmp);os.replace(tmp,shared/f.name)
        progress('Hold sprites: %s/ replaced by the set of %s (it differed)'%(SHARED_HOLDS,new.parent.name))
    for holds in own:
        txt=holds.parent/'song.txt'
        if not txt.is_file():continue
        lines=txt.read_text(encoding='utf-8').splitlines();out=[];names=set()
        for line in lines:
            m=HOLD_LINE.match(line)
            if m:names.add(m.group(3));line='S %s %s /%s/%s'%(m.group(1),m.group(2),SHARED_HOLDS,m.group(3))
            out.append(line)
        shared.mkdir(exist_ok=True)
        for name in sorted(names|{f.name for f in holds.glob('*.spr')}):
            if not (shared/name).is_file() and (holds/name).is_file():
                tmp=shared/(name+'.tmp');shutil.copyfile(holds/name,tmp);os.replace(tmp,shared/name)
        missing=[n for n in names if not (shared/n).is_file()]
        if missing:
            progress('%s: hold sprites %s are missing; left as they are'%(holds.parent,', '.join(sorted(missing))));continue
        if out!=lines:
            tmp=txt.with_name('song.txt.tmp');tmp.write_text('\n'.join(out)+'\n',encoding='utf-8');os.replace(tmp,txt)
        shutil.rmtree(holds);changed+=1
    if changed:progress('Hold sprites: %d songs now share %s/ (%d files)'%(changed,SHARED_HOLDS,len(list(shared.glob('*.spr')))))
    return changed


def record_holds(root):
    """What the shared hold sprites are, for the source seal: replaced in place, they change no song.txt."""
    files=sorted(path_in(root,SHARED_HOLDS).rglob('*.spr'));record=path_in(root,HOLD_SET)
    want=hash_bytes(b''.join(f.relative_to(root).as_posix().encode()+b'\0'+f.read_bytes()for f in files)).encode()
    if files and(not record.is_file()or record.read_bytes()!=want):record.write_bytes(want)


def reindex(root, progress=print):
    """Record hand-added song folders (listed in songs/styles.txt and their
    index.txt) in the installed indexes, so verify and cache accept them."""
    root=Path(root).absolute()
    state=json.loads(path_in(root,'.megamix/installed.json').read_text(encoding='utf-8'))
    if state.get('schema')!=SCHEMA:raise ValueError('Unsupported installed manifest')
    for name in ('install-journal.json','update-journal.json'):
        if path_in(root,'.megamix/'+name).exists():raise ValueError('Finish the interrupted install or update first')
    lock=path_in(root,'.megamix/install.lock')
    try:fd=os.open(lock,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    except FileExistsError:raise ValueError('Another installer is active, or left install.lock after a forced stop. Check it before removing that lock.') from None
    try:
        with os.fdopen(fd,'w') as f:f.write(str(os.getpid())+'\n')
        unify_holds(root,progress);share_holds(root,progress)
        local=local_songs(root,state);activate_indexes(root,state)
        progress('Indexes updated; %d hand-added song folders kept%s' % (sum(map(len,local.values())),(' ('+', '.join(local)+')') if local else ''))
    finally:
        lock.unlink(missing_ok=True)


def main(argv=None):
    # Redirected Windows output can use a legacy encoding even with Python 3.14.
    # Keep that encoding, but don't let progress text or a filename abort a build.
    for stream in (sys.stdout,sys.stderr):
        if hasattr(stream,'reconfigure'):stream.reconfigure(errors='backslashreplace')
    argv=list(sys.argv[1:] if argv is None else argv)
    if argv and argv[0]=='cache':
        import importlib.util
        if importlib.util.find_spec('wasmtime') is None:
            sys.exit('Python package wasmtime missing. In the OMNIMIX folder, run once:\n  py -m pip install -r requirements-arcade.txt')
        from cache_builder import generate
        p=argparse.ArgumentParser(description='Build launcher caches from an existing MEGAMIX installation')
        p.add_argument('root',type=Path);p.add_argument('--game-path',help='PS2 path of the folder, e.g. mmce0:/MEGAMIX/: only for a cache made with input capture on, which works from no other')
        p.add_argument('--config-dir',type=Path,help='PC directory containing the launcher.cfg actually used')
        p.add_argument('--settings-path',help='console path to that separate configuration directory')
        p.add_argument('--temp-dir',type=Path,help='PC directory for temporary build files')
        a=p.parse_args(argv[1:]);fix_banks(a.root);finish_titles(a.root);generate(a.root,a.game_path,a.config_dir,a.settings_path,a.temp_dir)
    elif argv and argv[0]=='index':
        p=argparse.ArgumentParser(description='Refresh song indexes, keeping hand-added song folders')
        p.add_argument('root',type=Path);a=p.parse_args(argv[1:]);reindex(a.root)
    elif argv and argv[0]=='update':
        p=argparse.ArgumentParser(description='Update the launcher and runtimes of an installed base from this release')
        p.add_argument('iso',type=Path,help='the EMPRESS Disc1 ISO the base was built from');p.add_argument('root',type=Path)
        p.add_argument('--bundle',type=Path,default=Path(__file__).with_name('release.mmr'))
        a=p.parse_args(argv[1:]);update(a.iso,a.root,a.bundle);finish_titles(a.root)
    elif argv and argv[0] in ('install','verify'):
        command=argv.pop(0);p=argparse.ArgumentParser(description=__doc__)
        if command=='install':
            p.add_argument('pack',type=Path);p.add_argument('root',type=Path);p.add_argument('--link',action='store_true',help='the pack is deleted afterwards: link its files instead of copying them, where the drive can')
            a=p.parse_args(argv);install(a.pack,a.root,link=a.link);finish_titles(a.root)
        else:
            p.add_argument('root',type=Path);a=p.parse_args(argv);failures=verify(a.root)
            if failures:raise ValueError('\n'.join(failures[:20]))
            print('Installation verified')
    else:
        p=argparse.ArgumentParser(description=__doc__)
        p.add_argument('iso',type=Path);p.add_argument('output',type=Path)
        p.add_argument('--bundle',type=Path,default=Path(__file__).with_name('release.mmr'))
        p.add_argument('--target',choices=('console','host'),default='console',help='base executable target; default console supports USB/MMCE')
        group=p.add_mutually_exclusive_group()
        group.add_argument('--fonts',type=Path,metavar='FOLDER',help='Local font family folders; default: fonts beside this script when populated')
        group.add_argument('--no-custom-fonts',action='store_true',help='Ignore local font folders and use bundled fallback rendering')
        a=p.parse_args(argv);fonts=a.fonts
        if fonts is None and not a.no_custom_fonts:
            folder=Path(__file__).with_name('fonts')
            if folder.is_dir():
                from font_folder import scan
                if scan(folder,explicit=False):fonts=folder
        build(a.iso,a.output,a.bundle,a.target,fonts=fonts);finish_titles(a.output)


if __name__=='__main__':
    try:main()
    except KeyboardInterrupt:
        print('Interrupted. Repeat the same command to resume.',file=sys.stderr);sys.exit(130)
    except (ValueError,OSError,KeyError,TypeError,zipfile.BadZipFile) as e:
        print('MEGAMIX: '+str(e),file=sys.stderr);sys.exit(1)
