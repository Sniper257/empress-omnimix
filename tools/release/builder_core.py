"""What the OMNIMIX Builder does, without its window (omnimix_builder.pyw): the folders, settings and releases it works on,
and the plan of each job."""
import hashlib
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import zipfile
from collections import namedtuple
from pathlib import Path, PurePosixPath

import arcade_batch
import arcade_import
from arcade_import import home_graphics
import discs
import lincle_qpro_own
import select_music
from builder_text import TEXT
import dvd_size
import older_titles
from home_games import BY_KEY, HOMES, LINCLE, RESORT, SIRIUS, home_of
from title_colours import LEFT_GREY

HERE = Path(__file__).resolve().parent
BETA, BETA_NAME = 'beta-builder.txt', 20      # makes this a beta Builder; letters of the name
RELEASED = 'released.txt'               # when it was made, in seconds
BUILD = 'build.txt'                     # a release's number and date
BUILD_MARK, BETA_MARK = 'skins/build.txt', 'skins/beta.txt'     # for the title screen (launcher/title_marks.h)
BUILDER = 'OMNIMIX Builder.pyw'
REMOD_NAME = 'SLPM-55221_44111A43.pnach'
REMOD_ZIP = 'PS2_IIDX_ReMOD_pnach_PCSX2.zip'
MEGAMIX_REMOD = 'name PS2 IIDX ReMOD'          # mods/<dir>/mod.txt of ReMOD's build for the original MEGAMIX
# Written by the PS2: a copy never replaces them on the storage
PS2_OWNED = {'launcher.cfg', 'launcher.cfg.pending', 'debug.cfg'}
PS2_OWNED_PREFIX = ('controllers.',)
PS2_OWNED_SUFFIX = ('.log',)
PACKAGES = {'import': ('numpy', 'PIL', 'fontTools', 'numba'), 'extras': ('numpy', 'PIL', 'fontTools', 'numba'), 'cache': ('wasmtime',), 'image': ('wasmtime',)}
WINDOWS = os.name == 'nt'
NO_WINDOW = 0x08000000 if WINDOWS else 0


def config_file():
    base = os.environ.get('APPDATA') if WINDOWS else os.environ.get('XDG_CONFIG_HOME') or str(Path.home() / '.config')
    return Path(base or Path.home()) / 'OMNIMIX' / 'builder.json'


def system_language():
    try:
        if WINDOWS:
            import ctypes
            primary = ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0x3ff
            return {0x11: 'ja', 0x12: 'ko'}.get(primary, 'en')
        name = os.environ.get('LC_ALL') or os.environ.get('LC_MESSAGES') or os.environ.get('LANG') or ''
        return name[:2] if name[:2] in TEXT else 'en'
    except Exception:
        return 'en'


def inside(child, parent):
    try:
        Path(child).resolve().relative_to(Path(parent).resolve())
        return True
    except ValueError:
        return False


def ps2_owned(rel):
    name = rel.name.lower()
    return name in PS2_OWNED or name.startswith(PS2_OWNED_PREFIX) or name.endswith(PS2_OWNED_SUFFIX)


def copy_plan(src, dst):
    """(files to copy, bytes, files kept as they are, PS2 settings left alone) from src to dst. A file is copied
    when it is missing or differs in size or is newer (2 s for FAT time stamps); nothing is ever deleted."""
    todo, size, same, kept = [], 0, 0, []
    for root, dirs, files in os.walk(src):
        dirs.sort()
        here = Path(root)
        for name in sorted(files):
            s = here / name
            rel = s.relative_to(src)
            d = Path(dst) / rel
            try:
                st = s.stat()
                dt = d.stat() if d.exists() else None
            except OSError:
                continue
            if dt and ps2_owned(rel):
                kept.append(rel.as_posix())
            elif dt and dt.st_size == st.st_size and st.st_mtime - dt.st_mtime < 2:
                same += 1
            else:
                todo.append((rel, st.st_size))
                size += st.st_size
    return todo, size, same, kept


def copy_target(copy_to, megamix):
    """The game folder on the PS2 storage: a whole drive gets a folder named like the MEGAMIX one."""
    p = Path(copy_to)
    return p / Path(megamix).name if p.parent == p else p


def default_work(megamix, name='arcade-batch'):
    """Beside the MEGAMIX folder, unless that is on the PS2 storage: then in the user's documents."""
    if drive_info(megamix)[1]:
        return Path.home() / 'Documents' / 'OMNIMIX' / name
    return Path(megamix).parent / name


VIDEO = ('480i (original)', '480p (448 lines)', '480p (all 480 lines)')
OPTION_KEYS = ('video ', 'savebatch ', 'autoboot ', 'remodgas ', 'foldervoice ', 'selectmusic ', 'bombpack ', 'coverpack ', 'beampack ', 'lanebright ', 'beamlen ', 'noteh ', 'noteskin ',
               'judgeskin ', 'styleoff ')     # frame: no alternative frames yet, left to the launcher
CFG_MAX = 8192
TENTHS = {'lanebright': (0, 20), 'beamlen': (1, 20), 'noteh': (5, 30)}     # tenths, as the launcher keeps them
SHOWN_ONLY = ('remodgas',) + tuple(TENTHS)      # written only when the window had them: else their lines stay


def tenths_text(key, n):
    """As the launcher and the game show it: lane brightness from -10 to +10, 0 is the game's own."""
    return '%.1f' % (n / 10) if key != 'lanebright' else '%+d' % (n - 10) if n != 10 else '0'


def named(folder, listing, info):
    """(dir, name) for each line of a launcher list file; the name from the entry's own 'name ...' line."""
    out = []
    try:
        lines = (Path(folder) / listing).read_text(encoding='utf-8', errors='replace').splitlines()
    except OSError:
        return out
    for line in lines:
        d = line.strip()
        if not d or d.startswith('#'):
            continue
        name = d
        try:
            for x in (Path(folder) / info.format(d)).read_text(encoding='utf-8', errors='replace').splitlines():
                if x.startswith('name '):
                    name = x[5:].strip()
                    break
        except OSError:
            if info.startswith('skins/'):
                continue
        out.append((d, name))
    return out


SONG_LISTS = {'all': None, 'three': 'song-list.txt', **{h.key: h.songs for h in HOMES}}     # the arcade songs an import takes
LISTS = 'all', 'three'                          # those the OMNIMIX tab offers


def preview_folder(contents):
    key = hashlib.sha1(str(Path(contents).resolve()).lower().encode('utf-8')).hexdigest()[:12]
    return config_file().parent / 'previews' / key


def merged(first, then):
    """(dir, name, ...) rows of first, then those of then whose dir is not there yet."""
    seen = {x[0] for x in first}
    return list(first) + [x for x in then if x[0] not in seen]


def bomb_packs(megamix, kind='1'):
    """[(id, name)] of the explosion packs (kind 1), lane covers (kind 2) or lane beams (kind 4) in MEGAMIX/custom/catalog.txt."""
    path = Path(megamix) / 'custom' / 'catalog.txt'
    lines = path.read_text(encoding='utf-8', errors='replace').splitlines() if path.is_file() else []
    out = []
    for line in lines[1:] if lines[:1] == ['MMCA1'] else []:
        p = line.split(None, 6)
        if len(p) == 7 and p[0] == kind and p[1].isdigit():
            out.append((int(p[1]), p[6]))
    return out


def select_musics(megamix):
    """[(name, file)] of the arcade select music in MEGAMIX/music/music.txt (select_music.py)."""
    path = Path(megamix) / 'music' / 'music.txt'
    lines = path.read_text(encoding='utf-8', errors='replace').splitlines() if path.is_file() else []
    return [(p[2], Path(megamix) / p[1]) for p in (l.split(' ', 2) for l in lines) if len(p) == 3 and p[0] == 'select']


def menu_loops(megamix, scanned, older=()):
    """scanned (omnimix_preview's music) and the loops of the other arcade folders added for their music and of the
    older arcades' (older_folders), a version once (select_music.merge)."""
    others = dict.fromkeys(select_music.read_sources(megamix) + [Path(f) for f in older])
    return select_music.merge_offered([list(scanned)] + [select_music.offered(s) for s in others])


def select_choices(megamix, loops):
    """[(name, file)] for the Select music choice: the converted loops, then those ticked but not converted yet (each
    version's first loop until one is ticked; none of an older version kept beside a newer one)."""
    wanted = select_music.read_wanted(megamix)
    default = {x[0]: None if x[5:6] == [True] else x[1] for x in reversed(loops)}
    return merged(select_musics(megamix), [(x[2], x[3]) for x in loops if x[1] in wanted.get(x[0], {default[x[0]]})])


def launcher_choices(megamix, scan=None, older=()):
    """What the launcher's menus will offer for the settings the cache is built for: this MEGAMIX folder's, plus
    the skins and style folders the arcade data will add (scan: omnimix_preview.py's index, with preview files) and
    the older arcades' menu music."""
    m = Path(megamix)
    c = dict(notes=named(m, 'skins/notes/list.txt', 'skins/notes/{}/skin.txt'),
             judge=named(m, 'skins/judge/list.txt', 'skins/judge/{}/skin.txt'),
             styles=named(m, 'songs/styles.txt', 'songs/{}/style.txt'),
             voices=(m / 'voices/voices.txt').is_file(), loops=menu_loops(m, scan[1].get('music', []) if scan else [], older),
             bombs=bomb_packs(m),
             covers=bomb_packs(m, '2'), beams=bomb_packs(m, '4'))
    c['music'] = select_choices(m, c['loops'])
    if scan:
        folder, index = scan
        c['voices'] = c['voices'] or bool(index.get('voices'))
        for key in ('bombs', 'covers', 'beams'):
            c[key] = merged([tuple(x[:2]) + ((folder / x[2],) if len(x) > 2 else ()) for x in index.get(key, [])],
                            c[key])
        for key in ('notes', 'judge'):
            c[key] = merged([(x['dir'], x['name'], folder / x['png']) for x in index[key]], c[key])
        c['styles'] = merged([(x['dir'], x['name']) for x in index['styles']
                              if x['dir'] not in {d for d, _ in c['styles']}], c['styles'])
    return c


def read_options(text):
    o = dict(video=0, savebatch=0, autoboot=0, remodgas=1, foldervoice=0, selectmusic='', bombpack=0, coverpack=0, beampack=0, lanebright=10, beamlen=10, noteh=10, noteskin='',
             judgeskin='', styleoff=[])
    for line in text.splitlines():
        key, _, value = line.strip().partition(' ')
        if key in ('video', 'savebatch', 'autoboot', 'foldervoice', 'bombpack', 'coverpack', 'beampack'):
            o[key] = int(value) if value.isdigit() else 0
        elif key == 'remodgas':
            o[key] = int(value == '1')
        elif key in TENTHS and value.isdigit():
            o[key] = min(max(int(value), TENTHS[key][0]), TENTHS[key][1])
        elif key in ('noteskin', 'judgeskin', 'selectmusic'):
            o[key] = value
        elif key == 'styleoff':
            o['styleoff'].append(value)
    return o


def apply_options(text, o):
    """launcher.cfg with the cache settings replaced, written in the launcher's own order and form."""
    owned = tuple(k for k in OPTION_KEYS if k.strip() not in SHOWN_ONLY or k.strip() in o)
    keep = [x for x in text.splitlines() if x.strip() and not x.startswith(owned)]
    new = ['video %d' % o['video']] + (['savebatch 1'] if o['savebatch'] else []) + (['autoboot 1'] if o.get('autoboot') else [])
    new += ['remodgas 0'] if o.get('remodgas', 1) == 0 else []
    new += ['foldervoice %d' % o['foldervoice']] if o.get('foldervoice') else []
    new += ['selectmusic ' + o['selectmusic']] if o.get('selectmusic') else []
    new += ['%s %d' % (k, o[k]) for k in ('bombpack', 'coverpack', 'beampack') if o.get(k)]
    new += ['%s %d' % (k, o[k]) for k in TENTHS if o.get(k, 10) != 10]      # 1.0 is the launcher's default
    new += ['%s %s' % (k, o[k]) for k in ('noteskin', 'judgeskin') if o[k]]
    new += ['styleoff ' + d for d in o['styleoff']]
    out = '\n'.join(keep[:1] + new + keep[1:] if keep and keep[0].startswith('gamepath ') else new + keep) + '\n'
    if len(out.encode('utf-8')) >= CFG_MAX:
        raise ValueError('launcher.cfg would be too long')
    return out


BAR = re.compile(r'\[(\d+)/(\d+)\]')          # a line that only moves the progress bar


def home_options(text, home):
    """launcher.cfg for an arcade as a PS2 game: its menus and play frame, EMPRESS's own songs switched off."""
    lines = [x for x in text.splitlines() if x not in home.options and not x.startswith(('menus ', 'frame '))]
    return '\n'.join(lines + home.options) + '\n'


def settings_mark(megamix, home):
    """There once home_options was applied: later choices stay."""
    return Path(megamix) / '.megamix' / (home.key + '-settings')


def dvd_state(megamix):
    """(text, values) for a folder that was made for a DVD, None for others."""
    if not dvd_size.enabled(megamix):
        return None
    size, limit = dvd_size.size(megamix), dvd_size.limit(megamix)
    return 'dvd_fits' if size <= limit else 'dvd_over', {'size': '%.2f' % (size / 1e9), 'limit': '%.1f' % (limit / 1e9)}


def other_styles(megamix, home):
    """Song folders that this arcade as a PS2 game would not have."""
    own = {home.style, 'empress', 'custom', *LEFT_GREY}
    try:
        listed = (Path(megamix) / 'songs' / 'styles.txt').read_text(encoding='utf-8').split()
        return [d for d in listed if d not in own and (Path(megamix) / 'songs' / d / 'index.txt').read_text(encoding='utf-8').strip()]
    except OSError:
        return []


def alone(megamix):
    """The home game whose folder this is, None for OMNIMIX's."""
    home = home_of(megamix)
    return home if home and not other_styles(megamix, home) else None


def write_options(folder, change):
    """folder/launcher.cfg as change(its text) gives it; refused while the PS2's settings journal holds an unfinished save."""
    cfg, pending = Path(folder) / 'launcher.cfg', Path(folder) / 'launcher.cfg.pending'
    if pending.is_file() and pending.stat().st_size:
        raise RuntimeError(str(pending))
    text = cfg.read_text(encoding='utf-8', errors='replace') if cfg.is_file() else ''
    tmp = cfg.with_name('launcher.cfg.builder')
    tmp.write_bytes(change(text).encode('utf-8'))
    os.replace(tmp, cfg)


def remod_source(source):
    """None when source holds ReMOD's EMPRESS .pnach, else what it is: 'remod_megamix' or 'remod_missing'."""
    source = Path(source)
    if not zipfile.is_zipfile(source):
        return None if source.name.lower() == REMOD_NAME.lower() else 'remod_missing'
    with zipfile.ZipFile(source) as z:
        names = z.namelist()
        if any(PurePosixPath(n).name.lower() == REMOD_NAME.lower() for n in names):
            return None
        mods = [n for n in names if PurePosixPath(n).name == 'mod.txt']
        return 'remod_megamix' if any(z.read(n)[:len(MEGAMIX_REMOD)] == MEGAMIX_REMOD.encode() for n in mods) else 'remod_missing'


def megamix_remod_off(megamix):
    """ReMOD's build for the original MEGAMIX in mods.txt: out of mods.txt and launcher.cfg (it would patch a
    runtime OMNIMIX does not have). The folder stays. Returns the mod folders turned off."""
    listed = Path(megamix) / 'mods.txt'
    if not listed.is_file():
        return []
    lines = listed.read_text(encoding='utf-8', errors='replace').splitlines()
    found = []
    for line in lines:
        mod = Path(megamix) / 'mods' / line.strip() / 'mod.txt'
        if line.strip() and mod.is_file() and mod.read_bytes()[:len(MEGAMIX_REMOD)] == MEGAMIX_REMOD.encode():
            found.append(line.strip())
    if not found:
        return []
    listed.write_text('\n'.join(l for l in lines if l.strip() not in found) + '\n', encoding='utf-8')
    cfg = Path(megamix) / 'launcher.cfg'
    if cfg.is_file():
        text = cfg.read_text(encoding='utf-8', errors='replace').splitlines()
        cfg.write_text('\n'.join(l for l in text if l.strip() not in ('mod ' + d for d in found)) + '\n', encoding='utf-8')
    return found


def remod_install(source, megamix):
    """ReMOD's EMPRESS patch into MEGAMIX/remod, from ReMOD's pnach zip or the .pnach itself."""
    source, target = Path(source), Path(megamix) / 'remod' / REMOD_NAME
    target.parent.mkdir(exist_ok=True)
    if zipfile.is_zipfile(source):
        with zipfile.ZipFile(source) as z:
            names = [n for n in z.namelist() if PurePosixPath(n).name.lower() == REMOD_NAME.lower()]
            if not names:
                raise FileNotFoundError(REMOD_NAME)
            data = z.read(names[0])
    else:
        data = source.read_bytes()
    tmp = target.with_suffix('.tmp')
    tmp.write_bytes(data)
    os.replace(tmp, target)
    return target


def find_ffmpeg(path_env):
    found = shutil.which('ffmpeg', path=path_env)
    if found:
        return Path(found).parent
    candidates = [HERE / 'ffmpeg.exe', HERE / 'ffmpeg' / 'bin' / 'ffmpeg.exe']
    local = os.environ.get('LOCALAPPDATA')
    if local:
        candidates.append(Path(local) / 'Microsoft' / 'WinGet' / 'Links' / 'ffmpeg.exe')
        candidates += sorted((Path(local) / 'Microsoft' / 'WinGet' / 'Packages').glob('Gyan.FFmpeg*/*/bin/ffmpeg.exe'))
    return next((c.parent for c in candidates if c.is_file()), None)


def python_exe():
    """The console interpreter: its hidden console is shared by ffmpeg and the worker processes it starts."""
    exe = Path(sys.executable)
    console = exe.with_name('python.exe')
    return str(console if exe.name.lower() == 'pythonw.exe' and console.is_file() else exe)


def missing_packages(names, env):
    code = 'import importlib.util,sys;print(" ".join(n for n in sys.argv[1:] if importlib.util.find_spec(n) is None))'
    r = subprocess.run([python_exe(), '-c', code, *names], capture_output=True, text=True, env=env,
                       creationflags=NO_WINDOW)
    return r.stdout.split()


def drive_info(path):
    """(file system, removable) of the drive holding path; (None, False) where unknown."""
    if not WINDOWS:
        return None, False
    import ctypes
    root = Path(path).resolve().anchor
    fs = ctypes.create_unicode_buffer(32)
    ok = ctypes.windll.kernel32.GetVolumeInformationW(root, None, 0, None, None, None, fs, 32)
    return (fs.value if ok else None), ctypes.windll.kernel32.GetDriveTypeW(root) == 2


def free_gb(path):
    p = Path(path)
    while not p.exists() and p != p.parent:
        p = p.parent
    return shutil.disk_usage(p).free / 1e9

# -- the jobs of the home screen: what each does with the chosen folders and files
JOBS = {'update': ('release', 'update', 'remod', 'import', 'cache', 'copy'),
        'songs': ('discs', 'import', 'cache', 'copy'),
        'extras': ('extras', 'cache', 'copy'),
        'copy': ('copy',),
        'full': ('base', 'update', 'discs', 'remod', 'import', 'cache', 'copy'),
        **dict.fromkeys(BY_KEY, ('release', 'base', 'update', 'remod', 'import', 'cache', 'image', 'copy')),
        'iso': ('image',),
        'settings': ('cache', 'copy')}
CUSTOM = ('update', 'discs', 'remod', 'import', 'cache', 'copy')
FIELDS = {'update': ('release', 'megamix', 'iso', 'contents', 'remod', 'copy_to'),
          'songs': ('megamix', 'contents', 'iso', 'copy_to'),
          'extras': ('megamix', 'contents', 'older', 'copy_to'),
          'copy': ('megamix', 'copy_to'),
          'full': ('megamix', 'iso', 'contents', 'older', 'remod', 'copy_to'),
          SIRIUS.key: ('megamix', 'iso', 'contents', 'older', 'resort', 'lincle_notes', 'remod'),
          RESORT.key: ('megamix', 'iso', 'contents', 'older', 'lincle_notes', 'remod'),
          LINCLE.key: ('megamix', 'iso', 'contents', 'older', 'resort', 'remod'),
          'iso': ('megamix', 'image', 'readme'),
          'settings': ('megamix', 'copy_to'),
          'custom': ('megamix', 'iso', 'contents', 'older', 'remod', 'copy_to', 'work')}
MORE = {SIRIUS.key: ('image', 'readme', 'infinitas', 'picture', 'sprites', 'copy_to', 'release'), RESORT.key: ('image', 'readme', 'copy_to', 'release'), LINCLE.key: ('image', 'readme', 'qpro_pictures', 'copy_to', 'release')}      # shown on request
NEW = 'full', *BY_KEY                           # jobs that can make their folder
OWN = {SIRIUS.key: {'megamix': 'sirius', 'older': 'sirius_arcade', 'copy_to': 'sirius_copy'},             # a home game's own settings for these
       **{h.key: {n: h.key + end for n, end in (('megamix', ''), ('older', '_arcade'), ('copy_to', '_copy'), ('image', '_image'), ('dual', '_dual'), ('best', '_best'))} for h in (RESORT, LINCLE)}}
SPECIAL = 'infinitas', 'picture', 'sprites', 'qpro_pictures', 'resort', 'lincle_notes'        # files that not every tab has
EXTRAS = {'movies': ('movies',), 'skins': ('skins',), 'previews': ('previews',), 'music': ('music', 'voices')}   # arcade_import --only
OPTIONAL = {'release', 'contents', 'older', 'resort', 'lincle_notes', 'infinitas', 'picture', 'sprites', 'qpro_pictures', 'remod', 'copy_to', 'work', 'image', 'readme'}
REQUIRED = {('copy', 'copy_to'), ('extras', 'contents'), *((key, n) for key in BY_KEY for n in ('contents', 'older', 'remod'))}      # but not here
# a line of the plan. state: run, skip, need (Start waits for it) or warn; field: what to choose for it
Row = namedtuple('Row', 'step state text values field', defaults=('', {}, ''))


def is_megamix(path):
    p = Path(path)
    return bool(path) and (p / 'EMPRESS').is_dir() and (p / '.megamix' / 'installed.json').is_file()


def reachable(path):
    """A folder that is there, or could be made: its drive is."""
    p = Path(path)
    return p.is_dir() or bool(p.anchor) and Path(p.anchor).is_dir() and p.parent.is_dir()


def disc_names(iso, megamix):
    """Names of the PS2 discs beside the EMPRESS ISO whose songs are not in yet."""
    try:
        found, have = discs.beside(iso, discs.supported()), discs.installed(megamix) if megamix else set()
    except (OSError, ValueError, KeyError):
        return []
    return [name for source, (name, _) in found.items() if source != discs.BASE and source not in have]


def work_folder(v):
    return v['work'] or (str(default_work(v['megamix'], v.get('work_name', 'arcade-batch'))) if v['megamix'] else '')


def check(job, v, o, tools):
    """The plan: a Row for each step of the job. v: the chosen paths ('' = none); o: movies, skins, previews, discs, revived,
    steps (Advanced); tools: missing Python packages, ffmpeg and winget, or None while they are looked up."""
    steps = tuple(s for s in CUSTOM if s in o['steps']) if job == 'custom' else JOBS[job]
    megamix, ready, home = v['megamix'], is_megamix(v['megamix']), BY_KEY.get(o['songs'])
    whose = alone(megamix) if megamix else None
    if home and whose and not (Path(megamix) / 'songs' / whose.style / 'index.txt').is_file():
        whose = None                                # an import that stopped early: only older songs yet
    rows, add = [], lambda *a, **k: rows.append(Row(*a, **k))
    if not steps:
        return [Row('', 'need', 'x_nothing')]
    if is_beta() and job != 'settings' and not beta_name(v):
        add('', 'need', 'x_beta_name', {}, 'beta_name')
    if not megamix:
        add('', 'need', 'x_home_folder' if home else 'x_megamix', {'tab': home.tab} if home else {}, 'megamix')
    elif not ready and job not in NEW:
        add('', 'need', 'x_not_megamix', {'path': megamix}, 'megamix')
    elif whose not in (None, home):
        add('', 'need', 'x_is_home', {'path': megamix, 'tab': whose.tab}, 'megamix')
    elif home and other_styles(megamix, home):
        add('', 'need', 'x_home_mixed', {'path': megamix, 'tab': home.tab}, 'megamix')
    iso = bool(v['iso']) and Path(v['iso']).is_file()
    needs_iso = {'update', 'base'} & set(steps) or 'discs' in steps and (o['discs'] or job == 'custom')
    if needs_iso and not iso:
        add('', 'need', 'x_iso', {}, 'iso')
    names = disc_names(v['iso'], megamix) if 'discs' in steps and iso else []
    want_discs = o['discs'] or job == 'custom'
    contents = bool(v['contents'])
    if job == 'songs' and not contents and not (want_discs and names):
        add('', 'need', 'x_songs', {}, 'contents')
    if job in BY_KEY and not any(home_graphics(home, p) for p in older_folders(v)):
        add('', 'need', 'x_home_arcade', {'name': home.name}, 'older')
    for step in steps:
        if step == 'release':
            if not v['release']:
                add(step, 'skip', 'n_no_release')
            else:
                wrong = release_problem(v['release'])
                add(step, 'need' if wrong else 'run', wrong or 'n_release',
                    {'path': v['release'], 'name': Path(v['release']).name}, 'release')
        elif step == 'base':
            if ready:
                add(step, 'skip', 'x_have_megamix', {'path': megamix})
            elif megamix and Path(megamix).is_dir() and any(Path(megamix).iterdir()):
                add(step, 'need', 'x_full_not_empty', {'path': megamix}, 'megamix')
            else:
                add(step, 'run')
        elif step == 'update':
            if job not in NEW or ready:              # a folder made now has this release already
                add(step, 'run')
        elif step == 'discs':
            if not want_discs:
                add(step, 'skip', 'n_discs_off')
            elif names:
                add(step, 'run', 'n_discs', {'names': ', '.join(names)})
            else:
                add(step, 'skip', 'n_no_discs')
        elif step == 'remod':
            have = bool(megamix) and (Path(megamix) / 'remod' / REMOD_NAME).is_file()
            if v['remod'] and Path(v['remod']).is_file():
                wrong = remod_source(v['remod'])
                add(step, 'need' if wrong else 'run', wrong or '', {'name': REMOD_NAME, 'path': v['remod'], 'zip': REMOD_ZIP}, 'remod')
            else:
                add(step, 'need' if job == 'custom' and not have else 'skip', 'n_have_remod' if have else 'n_no_remod', {}, 'remod')
        elif step == 'import':
            if not contents:
                must = job == 'custom' or job in BY_KEY
                add(step, 'need' if must else 'skip', 'x_contents' if must else 'n_no_contents', {}, 'contents')
            elif home in (RESORT, LINCLE) and home_graphics(home, v['contents']):
                add(step, 'need', 'x_home_contents', {'name': home.name}, 'contents')
            elif (Path(v['contents']) / 'data').is_dir():
                add(step, 'run', 'n_slow')
            elif job == 'update' and not Path(v['contents']).is_dir():
                add(step, 'skip', 'n_storage_away', {'path': v['contents']})
            else:
                add(step, 'need', 'x_contents', {}, 'contents')
        elif step == 'extras':
            if not (contents and (Path(v['contents']) / 'data').is_dir()):
                add(step, 'need', 'x_contents', {}, 'contents')
            elif not o['extras']:
                add(step, 'need', 'x_extras')
            else:
                add(step, 'run', 'n_slow' if 'movies' in o['extras'] else '')
        elif step == 'cache':
            add(step, 'run')
        elif step == 'image':
            wrong = image_problem(v)
            if job == 'iso' and ready and not (Path(megamix) / 'remod' / REMOD_NAME).is_file():
                add(step, 'need', 'x_iso_remod', {}, 'megamix')
            elif not o['disc'] and job != 'iso':
                add(step, 'skip', 'n_discs_off')
            else:
                add(step, 'need' if wrong else 'run', wrong or 'n_image', {'path': image_file(v)}, 'image' if wrong == 'x_image' else 'remod')
        elif step == 'copy':
            must = job in ('copy', 'custom')
            if not v['copy_to']:
                add(step, 'need' if must else 'skip', 'x_copy' if must else 'n_no_storage', {}, 'copy_to')
            elif not reachable(v['copy_to']):
                add(step, 'need' if must else 'skip', 'n_storage_away', {'path': v['copy_to']}, 'copy_to')
            elif megamix and copy_target(v['copy_to'], megamix).resolve() == Path(megamix).resolve():
                add(step, 'need', 'x_same', {}, 'copy_to')
            else:
                add(step, 'run')
    running = {r.step for r in rows if r.state == 'run'}
    if running & {'import', 'extras'} and megamix and inside(work_folder(v), megamix):
        add('', 'need', 'x_work', {}, 'work')
    if 'import' in running:
        wrong = style_name_problem(v, new_versions(v['contents'], work_folder(v)))
        if wrong:
            add('', 'need', 'x_style_name', {'name': wrong})
    rows += warnings(v, running, (35 if o.get('dual') else 20) if home else None) if megamix else []
    return tool_rows(rows, running, tools, 'import' in running or 'extras' in running and 'movies' in o['extras'])


def is_beta():
    return (HERE / BETA).is_file()


def beta_name(v):
    """The name for the title screen, in the letters that it has."""
    return ''.join(c for c in v.get('beta_name', '').upper() if ' ' <= c <= '~').strip()[:BETA_NAME]


def title_marks(v):
    """The title screen's lines in the MEGAMIX folder: this build and the mark of a beta Builder, empty without one: a copy on the
    PS2 storage loses no files."""
    build = HERE / BUILD
    for name, text in ((BUILD_MARK, build.read_text(encoding='ascii') if build.is_file() else ''), (BETA_MARK, beta_name(v) + '\n' if is_beta() else '')):
        mark = Path(v['megamix']) / name
        if (mark.read_text(encoding='ascii') if mark.is_file() else '') != text:
            mark.parent.mkdir(parents=True, exist_ok=True)
            mark.write_text(text, encoding='ascii')


def image_file(v):
    """The ISO to make: beside the folder unless chosen; under one of the game's two names, the one for the DVD it is made for."""
    images = v.get('images', SIRIUS.images)
    image = Path(v.get('image') or (Path(v['megamix']).absolute().parent / images[0] if v['megamix'] else ''))
    return '' if image == Path() else str(image.with_name(images[bool(v.get('dual'))]) if image.name.upper() in images else image)


def has_readme(v):
    return bool(v.get('readme')) and Path(v['readme']).is_file()


def image_problem(v):
    """Why no ISO can be made of this folder once it is ready; None when it can (disc_image.py looks closer)."""
    megamix, image = Path(v['megamix']), image_file(v)
    if not v['remod'] and not (megamix / 'remod' / REMOD_NAME).is_file():
        return 'x_image_remod'
    return None if image.lower().endswith('.iso') and not inside(image, megamix) else 'x_image'


def new_versions(contents, work):
    """Versions of the arcade folder newer than this release and without a name from an earlier import: [35]."""
    known = max(arcade_batch.BUILT_IN_STYLES)
    found = known
    for path in arcade_import.music_lists(Path(contents)) if contents else ():
        try:
            with open(path, 'rb') as f:
                magic, version = struct.unpack('<4sI', f.read(8))
        except (OSError, struct.error):
            continue
        if magic == b'IIDX' and version < 1000:
            found = max(found, version)
    try:
        named = json.loads((Path(work) / 'batch.json').read_text(encoding='utf-8')).get('style_names') or {}
    except (OSError, ValueError):
        named = {}
    return [n for n in range(known + 1, found + 1) if str(n) not in named]


def style_name_problem(v, versions):
    """A name given to a new version that another style folder has; None when they are all right."""
    try:
        state = json.loads((Path(v['megamix']) / '.megamix' / 'installed.json').read_text(encoding='utf-8'))
    except (OSError, ValueError):
        state = {}
    taken = {s[0] for s in arcade_batch.BUILT_IN_STYLES.values()} | set(state.get('style_order', ()))
    for n in versions:
        name = v['names'].get(n, '').strip()
        folder = arcade_batch.style_named(n, name)[0]
        if name and folder in taken:
            return name
        taken.add(folder)
    return None


def older_folders(v):
    """The older arcades' folders: the field holds several, with ; between them."""
    return [p.strip().strip('"') for p in v.get('older', '').split(';') if p.strip()]


ROOM = 40                                               # GB for every song


def warnings(v, running, disc=None):
    """disc: the GB that a PS2 game's folder and its image take, None for the whole omnimix."""
    out, seen = [], set()
    if 'import' in running:
        for p in (v['megamix'], work_folder(v)):
            drive, free = Path(p).absolute().anchor or p, free_gb(p)
            if free < (disc or ROOM) and drive not in seen:
                seen.add(drive)
                out.append(Row('', 'warn', 'w_space_disc' if disc else 'w_space', {'free': '%.0f' % free, 'drive': drive, **({'room': disc} if disc else {})}))
    if {'import', 'extras'} & set(running):
        out += [Row('', 'warn', 'w_picture', {'path': v[own]}) for own in ('picture', 'infinitas') if v.get(own) and not Path(v[own]).is_file()]
        out += [Row('', 'warn', 'w_sprites', {'path': v['sprites']})] if v.get('sprites') and not any(Path(v['sprites']).glob('*.[pP][nN][gG]')) else []
        out += [Row('', 'warn', 'w_qpro', {'path': v['qpro_pictures']})] if v.get('qpro_pictures') and not lincle_qpro_own.sources(Path(v['qpro_pictures'])) else []
        out += [Row('', 'warn', 'w_older', {'path': p}) for p in older_folders(v) if not arcade_import.older_graphics(p)]
        out += [Row('', 'warn', 'w_resort', {'path': v['resort']})] if v.get('resort') and not older_titles.folder([v['resort']]) else []
        out += [Row('', 'warn', 'w_lincle_notes', {'path': v['lincle_notes']})] if v.get('lincle_notes') and not arcade_import.lincle_graphics(v['lincle_notes']) else []
    if 'image' in running and v.get('readme') and not has_readme(v):
        out.append(Row('', 'warn', 'w_readme', {'path': v['readme']}))
    if 'copy' in running:
        fs, _ = drive_info(v['copy_to'])
        if fs and fs.lower() not in ('exfat', 'fat32'):
            out.append(Row('', 'warn', 'w_fs', {'path': v['copy_to'], 'fs': fs}))
    return out


def tool_rows(rows, running, tools, ffmpeg):
    """The installs the running steps need, before the first that has a use for them."""
    if not tools:
        return rows
    first = next((i for i, r in enumerate(rows) if r.step in (*PACKAGES, 'discs') and r.state == 'run'), None)     # discs do without, slowly
    new = []
    if any(n in tools['missing'] for s in running for n in PACKAGES.get(s, ())):
        new.append(Row('pip', 'run'))
    if ffmpeg and not tools['ffmpeg']:
        new.append(Row('ffmpeg', 'run') if tools['winget'] else Row('ffmpeg', 'need', 'x_ffmpeg'))
    return rows[:first] + new + rows[first:] if new else rows


def look_up_tools(env):
    names = sorted({n for p in PACKAGES.values() for n in p})
    return {'missing': missing_packages(names, env), 'ffmpeg': bool(find_ffmpeg(env.get('PATH', ''))),
            'winget': WINDOWS and bool(shutil.which('winget'))}


def commands(rows, v, o):
    """{step: command line} of the running steps that are one of the tools beside this file."""
    py, tool = python_exe(), lambda n: str(HERE / n)
    megamix, work = v['megamix'], work_folder(v)
    imported = [py, tool('arcade_import.py'), v['contents'], megamix, '--out', work, '--revived', o['revived']]
    imported += [flag for key, flag in (('movies', '--skip-movies'), ('previews', '--skip-previews'), ('skins', '--skip-skins')) if not o[key]]
    imported += [flag for key, flag in (('dvd', '--fit-dvd'), ('dual', '--dual-layer'), ('best', '--best')) if o['songs'] in BY_KEY and o.get(key)]
    imported += ['--song-list', tool(SONG_LISTS[o['songs']])] if SONG_LISTS[o['songs']] else []
    for version in new_versions(v['contents'], work):
        name = v['names'].get(version, '').strip()
        if name:
            imported += ['--style-name', '%d=%s' % (version, name)]
    extras = [py, tool('arcade_import.py'), v['contents'], megamix, '--out', work,
              '--only', ','.join(part for x in EXTRAS if x in o['extras'] for part in EXTRAS[x])]
    for folder in older_folders(v):
        for line in (imported, extras):
            line += ['--older', folder]
    for own, flag in ('picture', '--gallery-picture'), ('infinitas', '--infinitas-logo'):
        if v.get(own):
            for line in (imported, extras):
                line += [flag, v[own]]
    if v.get('resort'):
        for line in (imported, extras):
            line += ['--resort', v['resort']]
    if v.get('lincle_notes'):
        for line in (imported, extras):
            line += ['--notes', v['lincle_notes']]
    if v.get('sprites'):
        for line in (imported, extras):
            line += ['--party-sprites', v['sprites']]
    if v.get('qpro_pictures'):
        for line in (imported, extras):
            line += ['--qpro-pictures', v['qpro_pictures']]
    if v.get('iso') and Path(v['iso']).is_file() and older_folders(v):
        for line in (imported, extras):
            line += ['--disc', v['iso']]
    cache = [py, tool('megamix.py'), 'cache', megamix]
    running = {r.step for r in rows if r.state == 'run'}
    if 'copy' in running and (copy_target(v['copy_to'], megamix) / 'launcher.cfg').is_file():
        cache += ['--config-dir', str(copy_target(v['copy_to'], megamix))]
    every = {'pip': [py, '-m', 'pip', 'install', '--disable-pip-version-check', '-r', tool('requirements-arcade.txt')],
             'ffmpeg': ['winget', 'install', '-e', '--id', 'Gyan.FFmpeg', '--silent', '--accept-source-agreements',
                        '--accept-package-agreements'],
             'base': [py, tool('discs.py'), v['iso'], megamix, '--work', work, '--base-only'],
             'discs': [py, tool('discs.py'), v['iso'], megamix, '--work', work],
             'update': [py, tool('megamix.py'), 'update', v['iso'], megamix],
             'import': imported, 'extras': extras, 'cache': cache,
             'image': [py, tool('disc_image.py'), megamix, image_file(v), '--work', work, *(['--readme', v['readme']] if has_readme(v) else [])]}
    return {s: c for s, c in every.items() if s in running}


# -- a new release of these tools, from its zip
RELEASE_LIST = 'release-files.json'


def release_list(source):
    """{file: sha256} of a release zip, or of the tools folder; {} when it is neither."""
    try:
        if Path(source).is_dir():
            return json.loads((Path(source) / RELEASE_LIST).read_text(encoding='utf-8'))
        with zipfile.ZipFile(source) as z:
            return json.loads(z.read(RELEASE_LIST))
    except (OSError, KeyError, ValueError, zipfile.BadZipFile):
        return {}


def release_problem(path):
    names = release_list(path)
    return None if BUILDER in names and 'release.mmr' in names else 'x_release'


def released(source):
    """When a release was made, from its zip or the tools folder; 0 for one that does not say, as the older ones."""
    try:
        if Path(source).is_dir():
            return int((Path(source) / RELEASED).read_text(encoding='utf-8'))
        with zipfile.ZipFile(source) as z:
            return int(z.read(RELEASED))
    except (OSError, KeyError, ValueError, zipfile.BadZipFile):
        return 0


def newer_release(folders, current=HERE):
    """The newest omnimix*.zip in the folders, when it was made after the release this Builder is; a beta only for a beta Builder."""
    zips = [p for f in folders if Path(f).is_dir() for p in Path(f).glob('omnimix*.zip')
            if released(p) > released(current) and (BETA in release_list(p)) == is_beta() and not release_problem(p)]
    return max(zips, key=released, default=None)


def apply_release(path, folder=HERE):
    """Put a release's files over the tools folder: all checked first, then moved in; files only the old one had go."""
    folder, new, old = Path(folder), release_list(path), release_list(folder)
    stage = folder / '.update'
    shutil.rmtree(stage, ignore_errors=True)
    with zipfile.ZipFile(path) as z:
        for name, sha in new.items():
            data = z.read(name)
            if hashlib.sha256(data).hexdigest() != sha or not inside(folder / name, folder):
                raise ValueError('damaged: ' + name)
            (stage / name).parent.mkdir(parents=True, exist_ok=True)
            (stage / name).write_bytes(data)
    for name in new:
        (folder / name).parent.mkdir(parents=True, exist_ok=True)
        os.replace(stage / name, folder / name)
    for name in set(old) - set(new):
        if inside(folder / name, folder):
            (folder / name).unlink(missing_ok=True)
    (folder / RELEASE_LIST).write_text(json.dumps(new, sort_keys=True, indent=2) + '\n', encoding='utf-8')
    shutil.rmtree(stage, ignore_errors=True)


# -- the home screen's line, and whether the arcade previews are still current
def song_count(megamix):
    n = 0
    for p in (Path(megamix) / 'songs').glob('*/index.txt'):
        n += sum(1 for line in p.read_text(encoding='utf-8', errors='replace').splitlines() if line.strip())
    return n


def scan_stamp(contents):
    """Changes with this release and with the arcade folder."""
    parts = [json.dumps(release_list(HERE), sort_keys=True) or str((HERE / 'omnimix_preview.py').stat().st_mtime_ns)]
    c = Path(contents)
    for p in [c / 'data' / 'graphic', c / 'data' / 'info', c / 'data_mods', *sorted((c / 'data' / 'info').glob('*')), *sorted((c / 'data_mods').glob('*'))]:
        if p.exists():
            parts.append('%s %d' % (p.name, p.stat().st_mtime_ns))
    return hashlib.sha1('\n'.join(parts).encode()).hexdigest()


def scanned_index(contents):
    """(folder, index) of the last reading of this arcade folder (omnimix_preview.py), while it is current."""
    folder = preview_folder(contents)
    try:
        if (folder / 'stamp').read_text() == scan_stamp(contents):
            return folder, json.loads((folder / 'index.json').read_text(encoding='utf-8'))
    except (OSError, ValueError):
        pass
    return None
