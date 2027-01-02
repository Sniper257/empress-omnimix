#!/usr/bin/env python3
"""Convert a whole folder of arcade IIDX songs into MEGAMIX song folders, one style folder per version.

  python3 arcade_songdb.py music_data.bin music_omni.bin -o arcade-songs.json      (once)
  python3 arcade_batch.py ARCADE_DATA MEGAMIX --db arcade-songs.json --style pinky_crush [--jobs 4] [--install]

ARCADE_DATA is the game's contents folder: songs are taken from data/sound and every data_mods/*/sound
(omnimix_32, omnimix_33, ...; a mod's copy of a song wins). Any other folder is searched as it is. Songs are
<id>.ifs files, or <id>/ folders holding <id>.1 with <id>.2dx or <id>.s3p. MEGAMIX is your built MEGAMIX folder: it supplies the template record
(EMPRESS/SLPM_552.21) and the native text and folder containers. Hold sprites: --hold-sprites, else those of a
song converted before, else made from the arcade's own notes_cn00.ifs (found under ARCADE_DATA; needs Pillow). The song database (arcade_songdb.py; or --music music_data.bin, repeatable) gives
each song's title, artist, genre, levels and version. --style picks the style folders to convert (repeatable or
comma separated: names as below, or version numbers); without it every style from SIRIUS on. Earlier styles come
from the MEGAMIX build's own discs: their arcade songs are not converted or merged into those folders.
Versions after the built-in names are converted too: the music data holds version numbers only, so the run asks for
each new style's name (or give --style-name VERSION=NAME; remembered in OUT/batch.json; without a terminal to ask in,
IIDX <n>). Arcade styles are ordered newest first by version. The launcher
shows 44 style folders besides CUSTOM; the run warns when your styles pass that.

Each song goes to OUT/songs/<style>/<folder>/ (OUT defaults to MEGAMIX/arcade-batch), where <style> is its
version's folder: sirius, resort_anthem, lincle, ... pinky_crush, sparkle_shower. A version without a style
folder in MEGAMIX gets one (label, caption, style.txt). Work files stay in OUT/work/<id>/, so running the
same command again skips songs already done and retries the ones that failed; OUT/batch.json lists both.

--install then copies the songs into MEGAMIX/songs, adds them to their styles' index.txt and new styles to
songs/styles.txt (arcade styles kept newest first, starting where the first one already is, otherwise at
the top; the whole list is then put newest first), and runs `megamix.py index`. Existing songs, settings and saves are not touched. Rebuild the launcher
cache afterwards if you use one.

Needs numpy, and ffmpeg on the PATH for .s3p (WMA) keysounds. A version whose titles use characters the
bundled font atlas lacks gets its own atlas from the pinned open fonts (downloaded once into OUT/fonts; needs
Pillow and fonttools).
"""
import argparse
import concurrent.futures
import contextlib
import functools
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import arcade_data as A  # noqa: E402
from arcade_style import SORT_FILES  # noqa: E402
import home_games  # noqa: E402
from folder_presentation import VOICES  # noqa: E402
from megamix import finish_titles  # noqa: E402
from title_colours import LEFT_GREY, NAMES, OWN  # noqa: E402

GAME_VERSION = 988          # music_data v32 entry: u16 game version (0 1st style, 1 substream, 2 2nd style, ...)
# version -> (style folder, folder label (native label glyphs: upper case), caption, style name)
BUILT_IN_STYLES = {
    17: ('sirius', 'SIRIUS', 'SIRIUS'),
    18: ('resort_anthem', 'RESORT ANTHEM', 'Resort Anthem'),
    19: ('lincle', 'LINCLE', 'Lincle'),
    20: ('tricoro', 'TRICORO', 'tricoro'),
    21: ('spada', 'SPADA', 'SPADA'),
    22: ('pendual', 'PENDUAL', 'PENDUAL'),
    23: ('copula', 'COPULA', 'copula'),
    24: ('sinobuz', 'SINOBUZ', 'SINOBUZ'),
    25: ('cannon_ballers', 'CANNON BALLERS', 'CANNON BALLERS'),
    26: ('rootage', 'ROOTAGE', 'Rootage'),
    27: ('heroic_verse', 'HEROIC VERSE', 'HEROIC VERSE'),
    28: ('bistrover', 'BISTROVER', 'BISTROVER'),
    29: ('casthour', 'CASTHOUR', 'CastHour'),
    30: ('resident', 'RESIDENT', 'RESIDENT'),
    31: ('epolis', 'EPOLIS', 'EPOLIS'),
    32: ('pinky_crush', 'PINKY CRUSH', 'Pinky Crush'),
    33: ('sparkle_shower', 'SPARKLE SHOWER', 'Sparkle Shower'),
    34: ('zinrai', 'ZINRAI', 'ZINRAI'),
}
STYLES = dict(BUILT_IN_STYLES)  # this run's: the built-in ones plus name_styles()
FIRST_STYLE = min(BUILT_IN_STYLES)   # earlier styles come with the MEGAMIX build's own discs
OLDER = FIRST_STYLE - 1, ('old_version', 'OLD VERSION', 'OLD VERSION')     # the one folder of older songs that a --song-list names
OLDER_STYLES = {v: (OWN + s, NAMES[s].upper(), NAMES[s]) for v, s in enumerate([*list(NAMES)[:FIRST_STYLE], 'sirius'])}     # --style-folders: each style's own
OLDER_VOICES = {OLDER[1][0]: 18, OWN + 'empress': 17, **{OWN + s: v for s, v in VOICES.items()}}               # the game's own voices for these
PARTY_BUDGET = 14_000_000   # bytes of a sound bank, for songs that are in for PARTY MODE: its play screen needs some of the rest
STYLE_SLOTS = 44            # launcher songdb.h NFOLD - 1: style folders besides CUSTOM
TEMPLATE_SONG = 2           # All My Turn: the record template (dump_record.py)


def parse_versions(text):
    out = set()
    for part in text.split(','):
        lo, _, hi = part.partition('-')
        out.update(range(int(lo), int(hi or lo) + 1))
    return out


def _scan(root, found):
    for dirpath, dirnames, filenames in os.walk(root):
        d = Path(dirpath)
        for f in filenames:
            m = re.fullmatch(r'(\d{4,5})\.ifs', f, re.I)
            if m:
                found[int(m.group(1))] = d / f
        if re.fullmatch(r'\d{4,5}', d.name) and (d / (d.name + '.1')).is_file():
            found[int(d.name)] = d


def placeholder(source):
    """A song folder whose files are all one and the same small file (33130-33133 in omnimix 33.0: the .1, .s3p
    and _pre.2dx are the same 442 bytes): the data has no song there."""
    if not Path(source).is_dir():
        return False
    files = [f for f in Path(source).iterdir() if f.is_file() and not f.name.startswith('.')]
    return len(files) > 1 and all(f.stat().st_size < 4096 for f in files) and len({f.read_bytes() for f in files}) == 1


def sound_folders(root):
    """The sound folders of a game's contents folder: data/sound, then every data_mods/*/sound (omnimix_32,
    omnimix_33, ...), so a mod's copy of a song wins over the game's. Any other folder is searched as it is."""
    root = Path(root)
    mods = sorted(p for p in (root / 'data_mods').glob('*/sound') if p.is_dir()) if (root / 'data_mods').is_dir() else []
    base = [root / 'data' / 'sound'] if (root / 'data' / 'sound').is_dir() else []
    return base + mods if base or mods else [root]


def song_volume(entry64):
    """The song's arcade volume, 0..127 (music_data entry +0x680)."""
    import base64
    e = base64.b64decode(entry64)
    return min(127, e[0x680]) if len(e) > 0x680 else 127


def song_variants(entry64):
    """The keysound file per chart (music_data entry +0x684, 10 characters, arcade_convert.VARIANT_ORDER):
    '0' = the song's own <id>.2dx, another character c = <id>c.2dx."""
    import base64
    e = base64.b64decode(entry64)[0x684:0x68e]
    return ''.join(chr(c) if 0x21 <= c < 0x7f else '0' for c in e).ljust(10, '0')


def source_print(song, source):
    """What a song is built from, in short: its texts, levels, volume, chart variants and version from the music
    data, its .1 charts and the names and sizes of its other files (keysounds by size only: reading them would add
    minutes to every run). A song whose print changed since its conversion is converted again."""
    h = hashlib.sha1(json.dumps([song['texts'], song['levels'], song_volume(song['entry']), song_variants(song['entry']),
                                 song.get('listed_as', song['version'])], sort_keys=True, ensure_ascii=False).encode())
    import arcade_convert as C
    if set(song_variants(song['entry'])[4::5]) - {'0'}:
        h.update(b'fourth chart with sounds of its own')    # was left out until Dec 2026
    source = Path(source)
    for f in sorted(source.iterdir()) if source.is_dir() else [source, *C.later_files(source)]:
        if f.is_file() and not f.name.startswith('.'):      # ._* and .DS_Store: left by a Mac that copied the data
            h.update(('%s %d\n' % (f.name.lower(), f.stat().st_size)).encode())
            if f.suffix.lower() == '.1':
                h.update(f.read_bytes())
    return h.hexdigest()[:16]


def find_sources(root):
    """{song id: path} of every <id>.ifs and <id>/ folder with <id>.1 in the sound folders (sound_folders);
    within one folder an <id>/ folder wins over an <id>.ifs."""
    found = {}
    for folder in sound_folders(root):
        part = {}
        _scan(folder, part)
        found.update(part)
    return found


def song_list(path):
    """{song id: the version whose folder it goes into, None for its own} of a list file (song-list.txt, sirius-ps2.txt):
    a line is `id` or `id > version`, notes after a #."""
    ids = {}
    for n, line in enumerate(Path(path).read_text(encoding='utf-8-sig').splitlines(), 1):
        number, moved, version = (x.strip() for x in line.partition('#')[0].partition('>'))
        if number and not number.isdecimal() or moved and not (number and version.isdecimal()):
            raise SystemExit('%s, line %d: %r is not a song number' % (path, n, line.strip()))
        if number:
            ids[int(number)] = int(version) if moved else None
    if not ids:
        raise SystemExit('%s lists no songs' % path)
    return ids


def older_songs(songs, apart=False, first=FIRST_STYLE):
    """The songs from before `first` go into one folder together, which counts as a style of this run, or each into its style's.
    listed_as: for source_print, so that no song is converted again for another folder."""
    old = [s for s in songs if s['version'] < first]
    for s in old:
        s['listed_as'] = OLDER[0]
        if not apart:
            s['version'] = OLDER[0]
    if old:
        styles = {v: s for v, s in OLDER_STYLES.items() if v < first} if apart else dict([OLDER])
        styles.update({v: s for v, s in STYLES.items() if v >= first})
        STYLES.clear()
        STYLES.update(styles)
    return old


def slug(title, used):
    s = re.sub(r'[^a-z0-9]+', '_', title.lower()).strip('_')[:40].strip('_') or 'song'
    name, n = s, 2
    while name in used:
        name, n = '%s_%d' % (s, n), n + 1
    used.add(name)
    return name


def song_info(db, sid):
    r = db['songs'].get(str(sid))
    if r is None:
        return None
    import arcade_text as X
    r = dict(r, **X.decode_entities({k: r[k] for k in ('title', 'ascii_title', 'genre', 'artist')}))  # databases built before
    return {'id': sid, 'entry': r['entry'], 'version': r['version'], 'texts': {k: r[k] for k in ('title', 'ascii_title', 'genre', 'artist')},
            'levels': r['levels'], 'title': r['title'] or r['ascii_title'], 'ascii': r['ascii_title'] or r['title']}


def style_named(version, name):
    """(folder, label, caption) of a style given its name"""
    return re.sub(r'[^a-z0-9]+', '_', name.lower()).strip('_') or 'iidx_%d' % version, name.upper(), name


def name_styles(given, earlier=None):
    """Extend STYLES for versions after the built-in list: names kept from an earlier run (batch.json style_names),
    then --style-name VERSION=NAME. Returns the names not built in."""
    named = {int(v): tuple(n) for v, n in (earlier or {}).items()}
    for item in given:
        v, _, name = item.partition('=')
        name = name.strip().strip('"')
        if not (v.strip().isdigit() and name):
            raise SystemExit('--style-name %r: give VERSION=NAME, for example 35=NAME' % item)
        if int(v) < FIRST_STYLE:
            raise SystemExit('--style-name %s: styles before %d come from your MEGAMIX build' % (v, FIRST_STYLE))
        named[int(v)] = style_named(int(v), name)
    STYLES.clear()
    STYLES.update(BUILT_IN_STYLES)
    STYLES.update(sorted(named.items()))
    folders = [s[0] for s in STYLES.values()]
    twice = sorted({f for f in folders if folders.count(f) > 1})
    if twice:
        raise SystemExit('style folder name used twice: %s (give another --style-name)' % ', '.join(twice))
    return named


def ask_style_names(versions, named, taken, ask=input):
    """Name each version the release does not know (the music data has numbers only): asked in a terminal, else
    IIDX <n>. Answers join `named`, so batch.json remembers them; `taken`: folder names already in use."""
    used = {s[0] for s in STYLES.values()} | set(taken)
    for v in versions:
        while sys.stdin.isatty():
            name = ask('Version %d is newer than this release knows. Style name (Enter for IIDX %d): ' % (v, v)).strip()
            style = style_named(v, name) if name else style_of(v)
            if style[0] not in used or not name:
                break
            print('%s is already a style folder; give another name' % style[0])
        else:
            style = style_of(v)
            print('version %d has no style name: its folder is %s (give --style-name %d=NAME to name it)' % (v, style[2], v))
        named[v] = STYLES[v] = style
        used.add(style[0])


def style_of(version):
    """(folder, label, caption) of a version; one after the built-in list without a name is IIDX <n>"""
    return STYLES.setdefault(version, ('iidx_%d' % version, 'IIDX %d' % version, 'IIDX %d' % version))


def parse_styles(text):
    """versions named by --style: style folder names (pinky_crush), or version numbers / ranges (32, 17-20)"""
    names = {s[0]: v for v, s in STYLES.items()}
    out = set()
    for part in text.replace(' ', '').split(','):
        if not part:
            continue
        if part.lower() in names:
            out.add(names[part.lower()])
        elif re.fullmatch(r'\d+(-\d+)?', part):
            out |= parse_versions(part)
        else:
            raise SystemExit('unknown style %r: one of %s, or a version number' % (part, ', '.join(names)))
    older = sorted(v for v in out if v < FIRST_STYLE)
    if older:   # their songs come with the MEGAMIX build's own discs; arcade songs are not merged into those folders
        raise SystemExit('version %s: styles before %d come from your MEGAMIX build, the arcade import starts at %d'
                         % (', '.join(map(str, older)), FIRST_STYLE, FIRST_STYLE))
    return out


FONTS_CHECKED = set()     # font folders already checked this run
CHECKING = threading.Lock()


FONT_PROFILE = HERE / 'text-fonts' / 'arcade-fonts.sources.json'


def style_atlases(out, texts, contents):
    """{style: its atlas} for {style: its texts}: each is made in processes of its own, as many at once as there are CPUs."""
    with concurrent.futures.ThreadPoolExecutor(max(1, min(len(texts), auto_jobs()[0]))) as pool:
        return dict(zip(texts, pool.map(lambda style: style_atlas(out, style, texts[style], contents), texts)))


def style_atlas(out, style, texts, contents):
    """The atlas for a style's texts: the open one, its wheel lettering replaced by the arcade's when the data has it."""
    import arcade_font
    import arcade_text as X
    base = open_atlas(out, style, texts, FONT_PROFILE)
    for old in (out / 'fonts').glob('wheel-*.mga'):         # without all of the genres' and artists' letters
        old.unlink()
    return arcade_font.atlas(contents, base or X.ATLAS, out / 'fonts' / 'wheel', [t['title'] for t in texts] + [t['ascii_title'] for t in texts]) or base


def open_atlas(out, style, texts, profile):
    """The bundled atlas when it draws every text of the style, else one built for them (cached); None for the bundled."""
    import arcade_text as X
    import text_raster as R
    base = X.atlas()
    roles = (('title', 'large_title'), ('genre', 'card_genre'), ('artist', 'card_artist'))
    if not any(X.missing_glyphs(base, t[k], r) for t in texts for k, r in roles):
        return None
    corpus = json.loads((HERE / 'text-fonts' / 'corpus.json').read_text(encoding='utf-8'))
    seen = set(corpus)
    for t in texts:
        for k in ('title', 'ascii_title', 'genre', 'artist'):
            if t.get(k) and t[k] not in seen:
                seen.add(t[k]); corpus.append(t[k])
    blob = json.dumps(corpus, ensure_ascii=False).encode()
    path = out / 'fonts' / ('%s-%s.mga' % (style, hashlib.sha256(profile.read_bytes() + blob).hexdigest()[:12]))
    if path.is_file():
        try:
            R.Atlas.load(path)
        except ValueError:
            print('%s: its cached font atlas is damaged, building it again' % style)
            path.unlink()
    if not path.is_file():
        fonts = out / 'fonts' / 'src'
        with CHECKING:
            if fonts not in FONTS_CHECKED:                  # once a run: fetches missing ones, replaces damaged ones
                print('checking the pinned open fonts in', fonts, flush=True)
                subprocess.run([sys.executable, str(HERE / 'fetch_text_fonts.py'), str(profile), str(fonts)], check=True)
                FONTS_CHECKED.add(fonts)
        corpus_path = out / 'fonts' / (style + '-corpus.json')
        corpus_path.write_bytes(blob)
        print('%s: building a font atlas for its titles\n' % style, end='', flush=True)      # whole, whatever the others print
        subprocess.run([sys.executable, str(HERE / 'prepare_text_fonts.py'), 'open-fonts.json', str(corpus_path.resolve()),
                        str(path.resolve())], check=True, cwd=fonts, stdout=subprocess.DEVNULL)
    return path


# a busy song whose legacy conversion failed stays native, marked with this; a song marked lower is tried again
# (2: the legacy layout failed after a native one in the same process, native timing left on in arcade_convert)
LEGACY_TRY = 2
# ways of fitting a song in the bank budget tried; a song too big for all of them is tried again when this grows
# (2: each difficulty's shared BGM in its own stream; 3: identical premixed pieces share a slot; 4: SP and DP with
# streams and banks of their own)
FIT_REVISION = 4


def move_in(src, dst):
    """Folder src replaces folder dst. Windows refuses a move or delete while something (an antivirus or indexer
    scan of the files just written, Explorer showing the folder) has a file open: tried again for half a minute."""
    import time
    for wait in (0.2, 0.5, 1, 2, 3, 5, 8, 10, 0):
        try:
            if dst.exists():
                shutil.rmtree(dst)
            os.replace(src, dst)
            return
        except PermissionError:
            if not wait:
                raise
            time.sleep(wait)


def write_json(path, obj, **kw):
    """Write JSON so a stopped run leaves the old file or the new one, never a cut-off one."""
    path = Path(path)
    tmp = path.with_name(path.name + '.tmp')
    tmp.write_text(json.dumps(obj, indent=1, **kw) + '\n', encoding='utf-8')
    os.replace(tmp, path)


def read_json(path):
    """A JSON file, or None if it is missing or cut off (a run stopped while writing it, before write_json)."""
    try:
        return json.loads(Path(path).read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return None


def legacy_for_load(job, made):
    """A native conversion (its convert.json) with a chart the game's keysound player cannot keep up with: more sounds
    playing at once than its voices hold for longer than job['busy_seconds'] (at job['busy_voices']), or more sounds
    started in 1 s than job['rush_starts'] for longer than job['rush_seconds'] (arcade_convert.busy_load). The song is
    converted again with the legacy layout (each chart's BGM in the stream, the voices left to its notes). The
    counts come from the source if the conversion predates them. Returns (redo, {chart: busy s}, {chart: rush s})."""
    import arcade_convert as C
    level, rush = job.get('busy_voices', C.BUSY_VOICES), job.get('rush_starts', C.RUSH_STARTS)
    old = json.loads(made.read_text(encoding='utf-8'))
    busy = old.get('busy') or {}
    if busy.get('level') != level or busy.get('rush_level') != rush:
        seconds, rushed = C.native_busy(job['source'], job.get('variants', ''), level, rush)
        busy = old['busy'] = {'level': level, 'seconds': seconds, 'rush_level': rush, 'rush': rushed}
        write_json(made, old)
    return (over_load(busy['seconds'], busy['rush'], job) and old.get('legacy_failed', 0) < LEGACY_TRY,
            busy['seconds'], busy['rush'])


def over_load(busy, rush, job):
    """busy or rush seconds of some chart past job's limits (a limit of 0: never)"""
    worst = lambda d: max((d or {}).values(), default=0)
    return bool((job.get('busy_seconds') and worst(busy) > job['busy_seconds'])
                or (job.get('rush_seconds') and worst(rush) > job['rush_seconds']))


JOB_MEMORY = 1.25          # GB a job may take (the largest songs' peak, with room to spare)
SPARE_MEMORY = 1.0         # GB left to the rest of the PC


def free_memory():
    """Available physical memory in GB, or None when it cannot be read."""
    try:
        if sys.platform == 'win32':
            import ctypes

            class Status(ctypes.Structure):
                _fields_ = [('length', ctypes.c_ulong), ('load', ctypes.c_ulong), ('total', ctypes.c_ulonglong),
                            ('avail', ctypes.c_ulonglong), ('page_total', ctypes.c_ulonglong),
                            ('page_avail', ctypes.c_ulonglong), ('virtual_total', ctypes.c_ulonglong),
                            ('virtual_avail', ctypes.c_ulonglong), ('extended', ctypes.c_ulonglong)]
            st = Status()
            st.length = ctypes.sizeof(Status)
            if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(st)):
                return st.avail / 2 ** 30
            return None
        if sys.platform == 'darwin':
            out = subprocess.run(['vm_stat'], capture_output=True, text=True, check=True).stdout
            page = int(re.search(r'page size of (\d+)', out).group(1))
            pages = sum(int(re.search(r'%s:\s+(\d+)' % k, out).group(1)) for k in ('Pages free', 'Pages inactive'))
            return pages * page / 2 ** 30
        for line in open('/proc/meminfo', encoding='utf-8'):
            if line.startswith('MemAvailable:'):
                return int(line.split()[1]) / 2 ** 20
    except (OSError, ValueError, AttributeError, subprocess.SubprocessError):
        pass
    return None


def auto_jobs(memory=JOB_MEMORY):
    """(jobs, CPU threads, free GB): one job per CPU thread, as many as the free memory holds."""
    cpus = (os.process_cpu_count() if hasattr(os, 'process_cpu_count') else os.cpu_count()) or 2
    free = free_memory()
    jobs = cpus if free is None else min(cpus, int((free - SPARE_MEMORY) / memory))
    return max(1, jobs), cpus, free


def conversion(convert_json):
    """A song's convert.json, read once for all that is asked about it; None without one."""
    try:
        st = os.stat(convert_json)
    except OSError:
        return None
    return _conversion(convert_json, st.st_size, st.st_mtime_ns)


@functools.lru_cache(maxsize=4)
def _conversion(path, size, date):
    return read_json(path)


def largest_bank(convert_json):
    """The largest keysound bank of a converted song (its convert.json), in bytes (0: none, or no convert.json)"""
    banks = (conversion(convert_json) or {}).get('banks', {})
    return max((b.get('bytes', 0) for b in banks.values() if isinstance(b, dict)), default=0)


def over_budget(convert_json, budget):
    """Does a converted song (its convert.json) have a keysound bank above budget bytes (0 / None: no limit)?"""
    if not budget or (conversion(convert_json) or {}).get('bank_budget') == budget:
        return False                                # converted with this budget already: as small as it gets
    return largest_bank(convert_json) > budget


def old_rates(convert_json):
    """A conversion with sounds below 44.1 kHz, from before the ones to lower were picked by their treble
    (keysound_bank RATES_REVISION)."""
    import keysound_bank as KB
    made = conversion(convert_json) or {}
    lowered = any(b.get('lowered', set(b.get('rates', {})) - {'44100'}) for b in made.get('banks', {}).values() if isinstance(b, dict))
    return lowered and made.get('rates_revision', 1) < KB.RATES_REVISION


def old_split(convert_json, previous=None):
    """A song in the legacy layout from before its BGM went to streams (arcade_convert STREAMED_REVISION). Without its
    convert.json, the last run's report row says so."""
    import arcade_convert as C
    made = conversion(convert_json) or previous or {}
    return made.get('layout', 'split') == 'split' and bool(made) and made.get('streamed_revision', 1) < C.STREAMED_REVISION


def old_groups(convert_json):
    """A conversion with BEGINNER or Leggendaria charts from before the runtime moved their banks (arcade_convert
    GROUPS_REV): those charts would play from a group without their sounds."""
    import arcade_convert as C
    made = conversion(convert_json)
    return bool(made and made.get('groups_rev') != C.GROUPS_REV and any(n[-1] in 'BLX' for n in made.get('charts', {})))


def untitled(folder):
    """A song folder made while the titles' containers were not whole: one of its title pictures is missing."""
    import arcade_text as X
    return not all((folder / (name + '.spr')).is_file() for name in X.SPRITES)


def legendaria_missing(convert_json, song_txt, previous=None):
    """A song folder built before arcade_songfolder took the converter's SPL / DPL charts as SPX / DPX: its
    Leggendaria (BLACK ANOTHER) charts were converted but never listed. Without the conversion's convert.json, the
    charts the last run measured (its report row's busy counts) say what was converted."""
    made = conversion(convert_json)
    converted = made.get('charts', {}) if made else (previous or {}).get('busy', {})
    if not converted or not song_txt.is_file():
        return False
    fields = {l.split()[1].lower() for l in song_txt.read_text(encoding='utf-8').splitlines() if l.startswith('F ')}
    return any(name in converted and field not in fields for name, field in (('SPL', 'e0'), ('DPL', 'e4')))


class TooBig(ValueError):
    """Every layout leaves a keysound bank above the budget: the game would crash loading the chart."""


def load_record(job, busy, rush):
    """convert.json's 'busy': the counts and the levels they were made at"""
    import arcade_convert as C
    return {'level': job.get('busy_voices', C.BUSY_VOICES), 'seconds': busy,
            'rush_level': job.get('rush_starts', C.RUSH_STARTS), 'rush': rush}


def load_row(job, busy, rush):
    return {'busy': busy, 'busy_level': job.get('busy_voices'), 'rush': rush, 'rush_level': job.get('rush_starts')}


def convert_one(job):
    """Worker: one song, source -> work/<id> -> songs/<style>/<folder>. Returns a report row, with what the converter
    printed under 'log' (shown with the song's result line, not mixed with the other workers' songs)."""
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        row = convert_song(job)
    return {**row, 'log': out.getvalue()}


def convert_song(job):
    import arcade_convert as C
    import arcade_songfolder as F
    import arcade_text as X
    import text_raster as R
    row = {'id': job['id'], 'title': job['title'], 'style': job['style'], 'folder': job['folder'],
           'source_print': job['source_print']}
    try:
        work = Path(job['work'])
        layout, busy = 'native' if job.get('empress_audio') else 'split', None
        made = work / 'convert.json'
        if job.get('source_changed') and made.is_file():
            made.unlink()                                   # its data changed since: convert again
        old = read_json(made) or {}
        if old.get('layout') == 'split' and old.get('streamed_revision') == C.STREAMED_REVISION - 1 and not C.has_levels(job['source'], job.get('variants', '')):
            write_json(made, {**old, 'streamed_revision': C.STREAMED_REVISION})         # nothing changed for it
        unchanged = not job.get('source_changed') and not job.get('rebuild') and ((Path(job['dest']) / 'song.txt').is_file()   # nothing redone: the installed copy stands
                     and bool((job.get('previous') or {}).get('ok')) and not old_split(made, job['previous'])
                     and not legendaria_missing(made, Path(job['dest']) / 'song.txt', job.get('previous')))
        if made.is_file() and read_json(made) is None:
            made.unlink()                                   # cut off by a stopped run: convert again
        if made.is_file():
            old = read_json(made)
            if old_split(made):
                layout, busy = 'split' if old.get('legacy_for_voices') else layout, old.get('busy')
                made.unlink()
            elif old_groups(made) or old_rates(made):
                made.unlink()
            elif layout == 'native' and old.get('layout') == 'split' and old.get('legacy_for_voices'):
                layout = 'split'                            # too many voices for the native layout: stays legacy
            elif old.get('layout', 'split') != layout:
                made.unlink()                               # converted with the other audio layout: redo
            elif layout == 'native' and old.get('native_revision', 1) < C.NATIVE_REVISION:
                rev = old.get('native_revision', 1)
                if (C.has_levels(job['source'], job.get('variants', ''))
                        or C.track_missed(old, job['source'], job.get('variants', ''))
                        or (rev < 4 and (C.misplaced(old) or max((old.get('voices') or {'': 0}).values()) >= C.BUSY_VOICES))    # at the voice limit: eased now
                        or (rev < 3 and set(job.get('variants', '0')) - {'0'})  # per-chart keysound files: were ignored
                        or (C.stream_start(job['source']) if rev < 2 else rev < 6 and any(s.get('start_ms') for s in old.get('streams', {}).values()))):   # its track starts after 0 ms: it was late
                    made.unlink()
                else:                                       # nothing changed for it
                    old['native_revision'] = C.NATIVE_REVISION
                    write_json(made, old)
        if made.is_file() and not unchanged and not any(f.name != 'convert.json' for f in work.iterdir()):
            made.unlink()                                   # work files cleared to save space: convert again
        if made.is_file() and over_budget(made, job.get('bank_budget')):
            made.unlink()                                   # a bank above the budget: redo with it
        prev = job.get('previous') or {}
        if made.is_file() and prev.get('too_big') and prev.get('fit') != FIT_REVISION:
            made.unlink()                                   # too big before: try the ways of fitting added since
        budget = ['--bank-budget', str(job['bank_budget'])] if job.get('bank_budget') is not None else []
        native_args = ['--native', '--volume', str(job.get('volume', 127)),
                       '--variants', job.get('variants', '0' * 10)]
        legacy_args = ['--volume', str(job.get('volume', 127)), '--variants', job.get('variants', '0' * 10)]
        load = peaks = rushed = None
        if not made.is_file():
            unchanged = False
            if work.exists():
                shutil.rmtree(work)
            counted = (job.get('busy_voices', C.BUSY_VOICES), job.get('rush_starts', C.RUSH_STARTS)) == (C.BUSY_VOICES, C.RUSH_STARTS)
            try:
                C.main([job['source'], str(work)] + (native_args if layout == 'native' else legacy_args) + budget,
                       (lambda busy, rush: over_load(busy, rush, job)) if counted else None)
            except C.TooBusy as e:                          # known before its banks are made
                load = True, *e.args
        legacy_failed = False
        if layout == 'native':
            redo, peaks, rushed = load or legacy_for_load(job, made)
            too_big = job.get('bank_budget') and largest_bank(made) > job['bank_budget']
            if redo or too_big:
                unchanged = False
                shutil.rmtree(work)
                try:
                    C.main([job['source'], str(work)] + legacy_args + budget)
                except Exception as e:  # noqa: BLE001 - the legacy layout cannot take it: native again, as it was
                    print('%s: legacy layout failed (%s: %s); keeping the native one' % (job['id'], type(e).__name__, e))
                    shutil.rmtree(work, ignore_errors=True)
                    C.main([job['source'], str(work)] + native_args + budget)
                    native = json.loads(made.read_text(encoding='utf-8'))
                    native['busy'] = load_record(job, peaks, rushed)
                    native['legacy_failed'] = LEGACY_TRY
                    legacy_failed = True
                    write_json(made, native)
                else:
                    legacy = json.loads(made.read_text(encoding='utf-8'))
                    legacy.update(legacy_for_voices=True, busy=load_record(job, peaks, rushed))
                    write_json(made, legacy)
                    layout = 'split'
        else:
            # converted with --legacy-audio: kept on it when later runs are native (legacy_for_voices)
            kept = json.loads(made.read_text(encoding='utf-8'))
            kept.setdefault('busy', busy)
            peaks, rushed = (kept.get('busy') or {}).get('seconds'), (kept.get('busy') or {}).get('rush')
            kept['legacy_for_voices'] = True
            write_json(made, kept)
        if job.get('bank_budget') and largest_bank(made) > job['bank_budget']:
            raise TooBig('keysound bank of %d bytes in every layout, over the %d the PS2 loads; not installed'
                         % (largest_bank(made), job['bank_budget']))
        if unchanged:
            failed_before = (read_json(made) or {}).get('legacy_failed')
            row.update(ok=True, unchanged=True, layout=layout, **load_row(job, peaks, rushed),
                       **({'legacy_failed': failed_before} if failed_before else {}),
                       **({'native_revision': C.NATIVE_REVISION} if layout == 'native' else {'legacy_for_voices': True, 'streamed_revision': C.STREAMED_REVISION}))
            prev = job.get('previous') or {}
            row.update(charts=prev.get('charts', []), bpm=prev.get('bpm'))
            return row
        atlas = R.Atlas(Path(job['atlas']).read_bytes()) if job['atlas'] else None
        containers = X.base_containers(Path(job['megamix']))
        text_files = X.render(job['texts'], containers, atlas)
        dest = Path(job['dest'])
        # built beside it under the same name (the catalog lines use the folder's name), then moved in: a stopped
        # run leaves the old folder or the new one, never half of one
        scratch = dest.parent / ('.building-' + dest.name)
        if scratch.exists():
            shutil.rmtree(scratch)
        info = F.build(work, Path(job['template']).read_bytes(), scratch / dest.name, job['ascii'], job['levels'],
                       job.get('version', 17), Path(job['sprites']) if job['sprites'] else None, text_files, job['id'])
        move_in(scratch / dest.name, dest)
        shutil.rmtree(scratch, ignore_errors=True)
        row.update(ok=True, charts=info['charts'], bpm=info['bpm'], layout=layout, **load_row(job, peaks, rushed),
                   **({'legacy_failed': LEGACY_TRY} if legacy_failed else {}),
                   **({'native_revision': C.NATIVE_REVISION} if layout == 'native' else {'legacy_for_voices': True, 'streamed_revision': C.STREAMED_REVISION}))
    except TooBig as e:
        row.update(ok=False, error=str(e), too_big=job['bank_budget'], fit=FIT_REVISION)
    except Exception as e:  # noqa: BLE001 - one song's failure must not stop the batch
        row.update(ok=False, error='%s: %s' % (type(e).__name__, e), trace=traceback.format_exc()[-1500:])
    return row


def hold_sprites(megamix, given, arcade=None, out=None):
    """The hold sprites folder: --hold-sprites, else OUT/hold-sprites made from the arcade's own textures
    (hold_sprites.py; needs Pillow) and made again when those or the converter change, else a song converted before."""
    import arcade_songfolder as F
    names = F.hold_sprite_names()
    have = lambda d: d.is_dir() and all((d / (n + '.spr')).is_file() for n in names)
    if given:
        if not have(Path(given)):
            raise SystemExit('%s does not hold the %d hold sprites' % (given, len(names)))
        return Path(given)
    made = out / 'hold-sprites' if out is not None else None
    if made and arcade is not None:
        import hold_sprites as H
        from stamps import Stamps, content_print
        cn, hell = H.textures(arcade)
        if cn is not None:
            stamps = Stamps(made, 'hold-sprites', (H.__file__,), extra=content_print(hell).encode() if hell else b'')
            if not (stamps.get(cn) and have(made) and have(made / 'wide')):
                print('making the hold sprites from', cn, 'and ' + hell.name if hell else '')
                H.build(cn, hell, made)
                stamps.put(cn, True)
            stamps.save()
    if made and have(made):
        return made
    return next((d for d in sorted((megamix / 'songs').glob('*/*/holds')) if have(d)), None)


def install_holds(megamix, sprites):
    """The charge-note sets into MEGAMIX/holds: the wide-lane (4:3) one into wide/, which the launcher gives to the note
    container whose lanes are wide, and the shared one songs name (megamix.py share_holds) when it is there."""
    if sprites is None:
        return
    import megamix as M
    changed = 0
    for src, dest in ((sprites / 'wide', megamix / 'holds' / 'wide'), (sprites, megamix / 'holds')):
        files = sorted(src.glob('*.spr'))
        if not files or src is sprites and not any(dest.glob('*.spr')):
            continue
        dest.mkdir(parents=True, exist_ok=True)
        for f in files:
            if not (dest / f.name).is_file() or (dest / f.name).read_bytes() != f.read_bytes():
                tmp = dest / (f.name + '.tmp')
                shutil.copyfile(f, tmp)
                os.replace(tmp, dest / f.name)
                changed += 1
    if changed:
        print('hold sprites: %d updated in %s' % (changed, megamix / 'holds'))
    M.record_holds(megamix)


def charts_of(source):
    """{slot: md5} of a song source's charts, None if unreadable."""
    import arcade_convert as C
    try:
        one = C._song_files(source)[0]('.1')
        return {slot: hashlib.md5(one[off:off + size]).hexdigest() for slot, off, size in A.chart_directory(one)}
    except (A.FormatError, OSError, TypeError, ValueError):
        return None


def mobile_copies(songs, sources):
    """{id: id of its original} for songs re-added under a ' (UM)' title (omnimix 33: ULTIMATE MOBILE copies,
    OTOKOZAKA (UM) = OTOKOZAKA) with the same charts. One with charts of its own is kept."""
    by_title = {s['title'].casefold(): s['id'] for s in songs}
    out = {}
    for s in songs:
        m = re.match(r'(.*?)\s*\(UM\)\s*$', s['title'])
        base = by_title.get(m.group(1).casefold()) if m else None
        if base is not None:
            same = charts_of(sources[s['id']])
            if same is not None and same == charts_of(sources[base]):
                out[s['id']] = base
    return out


def arcade_style(style_dir):
    """an arcade style folder by its own mark (a version line, written since styles after the built-in list), so a
    style renamed since an earlier run is still cleaned"""
    try:
        return any(l.startswith('version ') for l in (style_dir / 'style.txt').read_text(encoding='utf-8').splitlines())
    except OSError:
        return False


def arcade_id(folder):
    """The arcade song id an installed folder holds (its song.txt `arcade <id>` line), else None."""
    try:
        m = re.search(r'^arcade (\d+)\s*$', (folder / 'song.txt').read_text(encoding='utf-8', errors='replace'), re.M)
    except OSError:
        return None
    return int(m.group(1)) if m else None


def name_folders(songs, previous, megamix, out):
    """Give each song its folder name: its title, made unique in its style beside folders of other songs. A folder
    holding one of these songs never blocks a name, so every run names alike. A converted copy under an earlier
    name or style is moved, not converted again; --install then moves the installed copy too."""
    this = {s['id'] for s in songs}
    used, moves = {}, []
    for s in songs:
        s['style'] = style = style_of(s['version'])[0]
        if style not in used:
            d = megamix / 'songs' / style
            used[style] = {f.name for f in (d.iterdir() if d.is_dir() else []) if f.is_dir() and arcade_id(f) not in this}
        s['folder'] = slug(s['ascii'], used[style])
        old = previous.get(s['id'])
        if old and (old['style'], old['folder']) != (style, s['folder']):
            if (out / 'songs' / old['style'] / old['folder']).is_dir():
                moves.append((out / 'songs' / old['style'] / old['folder'], out / 'songs' / style / s['folder']))
            old.update(style=style, folder=s['folder'])
    parked = []
    for src, dst in moves:                           # in two steps: two songs may swap names
        park = src.with_name('.renaming-%s-%s' % (dst.parent.name, dst.name))
        if park.exists():
            shutil.rmtree(park)
        src.rename(park)
        parked.append((park, dst))
    for park, dst in parked:
        if dst.exists():
            shutil.rmtree(dst)                       # left by no song of this run
        dst.parent.mkdir(parents=True, exist_ok=True)
        park.rename(dst)
    if moves:
        print('renamed or moved %d converted song folders' % len(moves))


def drop_duplicates(songs, done, drop=None):
    """Delete installed copies of these songs under another folder name (song.txt `arcade <id>`): two folders with
    one identity stop the launcher's build ("duplicate installed source identity"), and a renamed song leaves its old
    copy (moved to the new name when free). Songs of `drop` ({id: why}) go entirely."""
    drop = drop or {}
    keep = {r['id']: (r['style'], r['folder']) for r in done}
    arcade = {s.casefold() for s, _, _ in STYLES.values()}
    for style_dir in (songs.iterdir() if songs.is_dir() else []):
        if not style_dir.is_dir() or not (style_dir.name.casefold() in arcade or arcade_style(style_dir)):
            continue
        gone, renamed = [], {}
        for folder in list(style_dir.iterdir()):
            sid = arcade_id(folder) if folder.is_dir() else None
            if sid in drop:
                shutil.rmtree(folder)
                gone.append(folder.name)
                print('removed %s/%s: song %s %s' % (style_dir.name, folder.name, sid, drop[sid]))
            elif sid in keep and (keep[sid][0].casefold(), keep[sid][1]) != (style_dir.name.casefold(), folder.name):
                here = keep[sid][0].casefold() == style_dir.name.casefold()
                to = (style_dir if here else songs / keep[sid][0]) / keep[sid][1]
                if not to.exists():
                    to.parent.mkdir(exist_ok=True)
                    folder.rename(to)                # the copy and its movie stay, nothing to copy again
                    if here:
                        renamed[folder.name] = to.name
                    else:
                        gone.append(folder.name)
                    continue
                gone.append(folder.name)
                shutil.rmtree(folder)
                print('removed %s/%s: song %s is installed as %s/%s' % (style_dir.name, folder.name, sid, *keep[sid]))
        index = style_dir / 'index.txt'
        if (gone or renamed) and index.is_file():
            lines = [renamed.get(l.strip(), l.strip()) for l in index.read_text(encoding='utf-8').splitlines() if l.strip()]
            index.write_text(''.join(l + '\n' for l in lines if l not in gone), encoding='utf-8')


def same_song(converted, installed):
    """The installed copy is the converted one (song.txt alike but for the lines arcade_movie.py adds for its movie, the hold
    sprites megamix.py moves to the shared /holds/ and song_levels.py's mark): a song converted by a run stopped before --install, then
    left unchanged by the next run, is still copied."""
    import megamix as M
    import song_levels
    def lines(folder):
        t = folder / 'song.txt'
        return [M.HOLD_LINE.sub(r'S \1 \2 /%s/\3' % M.SHARED_HOLDS, l) for l in t.read_text(encoding='utf-8').splitlines()
                if not l.lower().startswith(('f 58 ', 'd ')) and l != song_levels.MARK] if t.is_file() else None
    have = lines(installed)
    return have is not None and have == lines(converted)


def keep_movie(folder):
    """The movie arcade_movie.py gave an installed song (its song.txt `F 58` line, movie.mpg when its own, and the
    note that its layer clips are to be tried again) and the frame it starts at, to put back into the song's new copy: returns a function doing
    that."""
    txt = folder / 'song.txt'
    lines = [l for l in txt.read_text(encoding='utf-8').splitlines() if l.lower().startswith('f 58 ')] if txt.is_file() else []
    own = folder / 'movie.mpg'
    keep = folder.with_name(folder.name + '.movie.tmp')     # left there by a stopped install: still the song's
    if own.is_file():
        os.replace(own, keep)
    elif not keep.is_file():
        keep = None
    record = folder / 'record.bin'
    start = record.read_bytes()[0x60:0x62] if lines and record.is_file() else None      # arcade_movie.MOVIE_START
    stamp = folder / 'movie.layers'
    stamp = stamp.read_bytes() if stamp.is_file() else None

    def restore(new):
        if keep:
            os.replace(keep, new / 'movie.mpg')
        if stamp is not None:
            (new / 'movie.layers').write_bytes(stamp)
        if start:
            data = bytearray((new / 'record.bin').read_bytes())
            data[0x60:0x62] = start
            (new / 'record.bin').write_bytes(data)
        if lines:
            t = new / 'song.txt'
            body = [l for l in t.read_text(encoding='utf-8').splitlines() if not l.lower().startswith('f 58 ')]
            tmp = t.with_name('song.txt.tmp')
            tmp.write_text('\n'.join(body + lines) + '\n', encoding='utf-8')
            os.replace(tmp, t)
    return restore


def style_versions(songs, order):
    """{style (casefolded): arcade version} of the listed styles: the folder's own `version N` line, else a
    built-in arcade name, else an iidx_<n> folder. Styles of the release have none."""
    named = {s[0]: v for v, s in BUILT_IN_STYLES.items()}
    out = {}
    for style in order:
        try:
            lines = (Path(songs) / style / 'style.txt').read_text(encoding='utf-8').splitlines()
        except OSError:
            lines = []
        own = [int(l[8:]) for l in lines if l.startswith('version ') and l[8:].strip().isdigit()]
        m = re.fullmatch(r'iidx_(\d+)', style.casefold())
        v = own[-1] if own else named.get(style.casefold()) or (int(m.group(1)) if m else None)
        if v is not None:
            out[style.casefold()] = v
    return out


def newest_first(order, release_order, versions):
    """The styles reordered: known ones newest first (arcade styles by version, then the release's own in its
    order) in the places known ones held; the rest (styles you made) stay where they were."""
    rank = {}
    for s in sorted(versions, key=lambda s: -versions[s]) + list(release_order):
        rank.setdefault(s.casefold(), len(rank))
    known = sorted((s for s in order if s.casefold() in rank), key=lambda s: rank[s.casefold()])
    it = iter(known)
    return [next(it) if s.casefold() in rank else s for s in order]


def without_empty(songs, order):
    """The style folders but for those of older songs that have moved to others; these are deleted."""
    empty = {s for s in order if s in LEFT_GREY and not any(f.is_dir() for f in (songs / s).glob('*'))}
    for style in empty:
        shutil.rmtree(songs / style, ignore_errors=True)
    return [s for s in order if s not in empty]


def installed_ids(songs):
    """The arcade songs that a MEGAMIX has."""
    return {arcade_id(t.parent) for t in Path(songs).glob('*/*/song.txt')} - {None}


def lowered_songs(megamix, whole):
    """The installed songs whose music has to be the converted copy's again (stream_rate.unlike), also those that still stand in another
    style's folder, from which they are moved."""
    from arcade_movie import installed
    from stream_rate import unlike
    return {sid for sid, folder in installed(megamix).items() if unlike(folder, whole)}


def install(megamix, out, done, fresh=None, drop=None):
    """Copy the converted songs into MEGAMIX and list them; then megamix.py index. With `fresh` (ids converted in
    this run), only those and songs MEGAMIX does not have yet are copied: the rest are already installed. Installed
    songs of `drop` ({id: why}) are taken out."""
    import megamix as M
    songs = megamix / 'songs'
    styles_path = songs / 'styles.txt'
    order = [l.strip() for l in styles_path.read_text(encoding='utf-8').splitlines() if l.strip()]
    arcade = [s for s, _, _ in STYLES.values()]
    by_style, copy = {}, set()
    for r in done:
        by_style.setdefault(r['style'], []).append(r['folder'])
        if fresh is None or r['id'] in fresh:
            copy.add((r['style'], r['folder']))
    drop_duplicates(songs, done, drop)
    for name in SORT_FILES:
        if (out / 'songs' / name).is_file():
            shutil.copyfile(out / 'songs' / name, songs / name)
    copied, total = 0, sum(len(f) for f in by_style.values())
    for style, folders in by_style.items():
        src = out / 'songs' / style
        # Windows folders ignore case: a hand-made "Sirius" line is this style's folder, not a new one
        style_dir = next((s for s in order if s.casefold() == style.casefold()), style)
        dst = songs / style_dir
        dst.mkdir(parents=True, exist_ok=True)
        for f in ('style.txt', 'label.spr', 'caption.spr'):
            if (src / f).is_file() and not (dst / f).is_file():
                shutil.copyfile(src / f, dst / f)
        for folder in folders:
            if (style, folder) not in copy and same_song(src / folder, dst / folder):
                continue                             # installed by an earlier run, unchanged since
            movie = keep_movie(dst / folder)
            part = dst / ('.installing-' + folder)          # copied whole, then moved in: a cut-off copy never
            if part.exists():                               # passes for an installed song
                shutil.rmtree(part)
            shutil.copytree(src / folder, part)
            move_in(part, dst / folder)
            movie(dst / folder)
            copied += 1
            if copied % 50 == 0:
                print('installing: %d copied (%s/%s)' % (copied, style_dir, folder), flush=True)
        index = dst / 'index.txt'
        listed = [l.strip() for l in index.read_text(encoding='utf-8').splitlines() if l.strip()] if index.is_file() else []
        index.write_text(''.join(n + '\n' for n in listed + [f for f in folders if f not in listed]), encoding='utf-8')
        if style_dir not in order:                   # arcade styles newest first, from the first one
            after = [s for s in order if s in arcade and arcade.index(s) > arcade.index(style)]
            before = [s for s in order if s in arcade and arcade.index(s) < arcade.index(style)]
            at = order.index(after[-1]) + 1 if after else order.index(before[0]) if before else 0
            order.insert(at, style_dir)
    state = megamix / '.megamix' / 'installed.json'
    installed = json.loads(state.read_text(encoding='utf-8')) if state.is_file() else {}
    owned = {n for p in installed.get('packages', {}).values() for n in p['files']}
    for v, (style_dir, _, _) in STYLES.items():       # each arcade style says its version (style_versions)
        text = songs / style_dir / 'style.txt'
        if style_dir in by_style and text.is_file():
            lines = text.read_text(encoding='utf-8').splitlines()
            kept = [l for l in lines if not l.startswith('version ')]
            if 'songs/%s/style.txt' % style_dir not in owned:   # the release's own stay as installed
                kept.append('version %d' % v)
            if kept != lines:
                M.write_atomic(text, ''.join(l + '\n' for l in kept))
    if installed:                                    # the whole list newest first, styles placed before included
        order = newest_first(order, installed.get('style_order', []), style_versions(songs, order))
    print('installing: %d of %d songs copied; updating the index' % (copied, total), flush=True)
    M.write_atomic(styles_path, ''.join(s + '\n' for s in without_empty(songs, order)))
    M.reindex(megamix)


def revivals(megamix, out, ok, songs, keep):
    """Pair the converted songs with the console songs they revive (revivals.py) and record the choice; returns
    {id: why} of the arcade songs to leave out (keep console)."""
    import revivals as R
    info = {s['id']: s for s in songs}
    arcade = [(r['style'], r['folder'], (info[r['id']]['title'], info[r['id']]['ascii']), record.read_bytes())
              for r in ok for record in [out / 'songs' / r['style'] / r['folder'] / 'record.bin'] if record.is_file()]
    try:
        pairs = R.find(megamix, arcade, out)
    except (OSError, ValueError, KeyError) as e:
        print('revived console songs not checked: %s' % e)
        return {}
    R.write(megamix, pairs, keep)
    if pairs:
        print('%d console songs revived in arcade versions: the %s versions are kept (%s)'
              % (len({c for _, c in pairs}), keep, ', '.join('%s = %s' % p for p in pairs[:10])
                 + (' ...' if len(pairs) > 10 else '')))
    if keep != 'console':
        return {}
    ids = {'%s/%s' % (r['style'], r['folder']): r['id'] for r in ok}
    return {ids[a]: 'revives console song %s (kept instead)' % c for a, c in pairs}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('arcade', type=Path, help='folder searched for <id>.ifs files and <id>/ song folders')
    p.add_argument('megamix', type=Path, help='your MEGAMIX folder')
    p.add_argument('--db', type=Path, help='song database (arcade_songdb.py); default: the music data under ARCADE_DATA')
    p.add_argument('--music', type=Path, action='append', help='music_data.bin instead of --db (repeatable, the preferred first)')
    p.add_argument('--style', action='append', help='style folders to convert: names (pinky_crush) or versions (32, 17-20); '
                   'repeatable or comma separated; default every style from sirius on (17; earlier ones come with the '
                   'MEGAMIX build)')
    p.add_argument('--out', type=Path, help='output and work folder (default MEGAMIX/arcade-batch)')
    p.add_argument('--ids', help='only these song ids, comma separated')
    p.add_argument('--song-list', type=Path, action='append', default=[], metavar='FILE', help='only the songs of this text file (repeatable), one id a line '
                   '(song-list.txt: those of SIRIUS, Resort Anthem and Lincle; sirius-ps2.txt: SIRIUS as a PS2 game); '
                   'the older songs it names go into an OLD VERSION folder')
    p.add_argument('--whole-music', action='store_true', help='music that was lowered to 32 kHz for a DVD is made again at 44.1')
    p.add_argument('--style-folders', action='store_true', help='with --song-list: the older songs go into a folder for each style')
    p.add_argument('--party-list', type=Path, metavar='FILE', help='a --song-list whose songs are in for PARTY MODE or STORY: smaller sound banks')
    p.add_argument('--only-listed', action='store_true', help='--install takes out arcade songs that are in no --song-list')
    p.add_argument('--limit', type=int, help='convert at most this many songs (smallest ids first)')
    p.add_argument('--jobs', type=int, default=0,
                   help='songs converted in parallel (default: from this PC, one per CPU thread while each has %.2f GB '
                        'of free memory)' % JOB_MEMORY)
    p.add_argument('--hold-sprites', type=Path, help='hold sprites folder (default: from a song converted before)')
    p.add_argument('--install', action='store_true', help='copy the results into MEGAMIX and run megamix.py index '
                   '(songs converted in this run, and any MEGAMIX does not have yet)')
    p.add_argument('--reinstall', action='store_true', help='with --install: copy every converted song again')
    p.add_argument('--black-anothers', type=Path, metavar='ISO', help="EMPRESS's first disc, other home versions' beside it: fourth charts for SIRIUS PS2 (black_anothers.py)")
    p.add_argument('--levels-of-2009', action='store_true', help="the levels SIRIUS had where today's differ (sirius_levels.py)")
    p.add_argument('--charts-of', type=Path, help="sd_data of the SIRIUS arcade: songs get the charts they had there (sirius_charts.py)")
    p.add_argument('--revived', choices=('console', 'arcade'), default='console',
                   help='console songs a later arcade version revived (revivals.py): keep the console versions (the '
                        'default; the arcade ones are left out) or the arcade ones (the console ones leave the lists)')
    p.add_argument('--empress-audio', dest='empress_audio', action='store_true', default=True,
                   help='EMPRESS\'s own layout, as on the CS disc (arcade_convert.py --native; the default): every arcade '
                        'sound in one bank, the backing track in the stream at the song\'s arcade volume')
    p.add_argument('--legacy-audio', dest='empress_audio', action='store_false',
                   help='the BGM in a stream for SP and DP of each difficulty, the notes\' sounds in banks')
    p.add_argument('--busy-voices', type=int, default=11,
                   help='sounds at once above which the game starts losing them (default 11: its 22 voices, two per '
                        'stereo sound)')
    p.add_argument('--busy-seconds', type=float, default=15,
                   help='convert a song with --legacy-audio\'s layout when a native chart stays above --busy-voices '
                        'longer than this (default 15; 0 = never)')
    p.add_argument('--rush-starts', type=int, default=70,
                   help='sounds started in 1 s above which the game drops them (default 70)')
    p.add_argument('--rush-seconds', type=float, default=3,
                   help='convert a song with --legacy-audio\'s layout when a native chart stays above --rush-starts '
                        'longer than this (default 3; 0 = never)')
    p.add_argument('--bank-budget', type=int, default=None,
                   help='largest keysound bank in bytes (default: arcade_convert.py\'s, 15000000); songs converted '
                        'with a larger bank are converted again')
    p.add_argument('--style-name', action='append', default=[], metavar='VERSION=NAME',
                   help='name a style after the built-in list (the music data has numbers, not names), e.g. 34=NAME; '
                        'repeatable, remembered in batch.json. Unnamed ones become IIDX <n>')
    p.add_argument('--version', type=int, default=17,
                   help='record version byte (default 17)')
    a = p.parse_args(argv)
    if a.bank_budget is None:
        import arcade_convert
        a.bank_budget = arcade_convert.BANK_BUDGET
    megamix, out = a.megamix.resolve(), (a.out or a.megamix / 'arcade-batch').resolve()
    try:
        import numpy  # noqa: F401
    except ImportError:
        sys.exit('needs numpy: python3 -m pip install numpy')
    import arcade_songdb as D
    if not a.db and not a.music:                    # the arcade's own lists, omnimix first
        import arcade_import
        a.music = arcade_import.music_lists(a.arcade)
        print('song lists: %s' % ', '.join(str(m.relative_to(a.arcade)) for m in a.music))
    if a.db:
        db = D.load(a.db)
    elif a.music:
        db = D.build(a.music)
    else:
        p.error('no music_data.bin under %s: give --music or --db' % a.arcade)
    sources = find_sources(a.arcade)
    report_path = out / 'batch.json'
    named = name_styles(a.style_name, (read_json(report_path) or {}).get('style_names') if report_path.is_file() else None)
    versions = parse_styles(','.join(a.style)) if a.style else None
    ids = {int(x) for x in a.ids.split(',')} if a.ids else None
    party = song_list(a.party_list) if a.party_list else {}
    listed = {}
    for path in a.song_list:
        listed.update(song_list(path))
    listed = {**party, **listed}
    home = home_games.of_list(a.song_list)
    if listed:
        print('only the %d songs of %s; %s' % (len(listed), ' and '.join(p.name for p in [*a.song_list, *([a.party_list] if party else [])]), 'not in this data: ' + ', '.join(map(str, sorted(set(listed) - set(sources))))
                                               if set(listed) - set(sources) else 'all are in this data'))
        ids = set(listed) if ids is None else ids & set(listed)
    songs = []
    unknown, empty = [], []
    for sid in sorted(sources):
        if ids is not None and sid not in ids:
            continue
        if placeholder(sources[sid]):
            empty.append(sid)
            continue
        info = song_info(db, sid)
        if info is None:
            unknown.append(sid)
            continue
        if info['version'] in versions if versions else info['version'] >= FIRST_STYLE or listed:
            songs.append(info)
    copies = mobile_copies(songs, sources)
    songs = [s for s in songs if s['id'] not in copies]
    if a.limit:
        songs = songs[:a.limit]
    then = {}
    if a.charts_of:
        import sirius_charts
        then = sirius_charts.restored(songs, sources, db, a.charts_of, out / 'sirius-charts')
    if a.levels_of_2009:
        import sirius_levels
        sirius_levels.applied(songs, then)
    if a.black_anothers:
        import black_anothers
        black_anothers.in_arcade(songs)
    for s in songs:
        s['version'] = listed.get(s['id']) or s['version']
    older = older_songs(songs, a.style_folders, home.version if home else FIRST_STYLE)
    if not songs:
        sys.exit('no songs of %s found in %s (%d song sources seen)'
                 % (', '.join(style_of(v)[0] for v in sorted(versions)) if versions else 'version %d or later' % FIRST_STYLE,
                    a.arcade, len(sources)))
    release_styles = [x for x in (read_json(megamix / '.megamix' / 'installed.json') or {}).get('style_order', []) if x != 'custom']
    ask_style_names(sorted({s['version'] for s in songs} - set(STYLES)), named, release_styles)
    taken = sorted({f for f, _, _ in named.values()} & set(release_styles))
    if taken:
        raise SystemExit('--style-name: %s is one of your MEGAMIX build\'s own style folders; give another name' % ', '.join(taken))
    arcade_styles = {style_of(s['version'])[0] for s in songs} | {x.name for x in (megamix / 'songs').glob('*')
                                                                if x.is_dir() and x.name in {f for f, _, _ in STYLES.values()}}
    if len(release_styles) + len(arcade_styles) > STYLE_SLOTS:
        print('warning: %d style folders, the launcher shows %d: the last ones in songs/styles.txt get no folder'
              % (len(release_styles) + len(arcade_styles), STYLE_SLOTS), file=sys.stderr)
    out.mkdir(parents=True, exist_ok=True)
    sprites = hold_sprites(megamix, a.hold_sprites, a.arcade, out)
    if not sprites:
        print('warning: no hold sprites (no notes_cn00.ifs under %s; give --hold-sprites): charge notes will draw as '
              'plain notes' % a.arcade, file=sys.stderr)
    template = out / 'record_template.bin'
    if not template.is_file():
        import dump_record
        dump_record.main([str(megamix), str(TEMPLATE_SONG), str(template)])
    earlier = read_json(report_path) if report_path.is_file() else {'songs': []}
    if earlier is None:
        raise SystemExit('%s is cut off (a run stopped while writing it); restore it from %s.tmp if that is whole, '
                         'or delete it to convert every song again' % (report_path, report_path.name))
    previous = {r['id']: r for r in earlier['songs']}
    # songs converted before prints were kept: trusted when this is the data folder of the earlier run, else redone
    arcade_dir = str(Path(a.arcade).resolve())
    same_data = earlier.get('arcade') == arcade_dir
    prints = {s['id']: source_print(s, sources[s['id']]) for s in songs}
    changed = []
    for s in songs:
        old = previous.get(s['id'])
        if old and old.get('ok') and old.get('source_print', prints[s['id']] if same_data else None) != prints[s['id']]:
            changed.append(s)
        elif old:
            old['source_print'] = prints[s['id']]
    if changed:
        print('%d songs changed in the data since they were converted (or come from another data folder), converted '
              'again: %s' % (len(changed), ', '.join('%s %s' % (s['id'], s['title']) for s in changed[:20])
                             + (', ...' if len(changed) > 20 else '')))
    changed = {s['id'] for s in changed}
    name_folders(songs, previous, megamix, out)
    # styles: folder art for versions MEGAMIX has no folder for; one font atlas per style if needed
    import arcade_style as S
    containers = S.base_containers(megamix)
    if set(containers) == {S.LABEL_BYTES, S.CAPTION_BYTES}:
        S.write_sort(out, containers)
    texts = {}
    for v in sorted({s['version'] for s in songs}):
        style, label, caption = style_of(v)
        members = [s for s in songs if s['style'] == style]
        if not (megamix / 'songs' / style / 'style.txt').is_file() and not (out / 'songs' / style / 'style.txt').is_file():
            S.write_style(out, style, caption, label, caption, [], containers, version=v,
                          voice=OLDER_VOICES.get(style))
        texts[style] = [s['texts'] for s in members]
    atlases = style_atlases(out, texts, a.arcade)
    import arcade_convert as C
    import arcade_text
    titled = len(arcade_text.base_containers(megamix)) == len(arcade_text.SPRITES)
    jobs = []
    from stream_rate import unlike
    lowered = lowered_songs(megamix, a.whole_music)
    limits = {'busy_seconds': a.busy_seconds, 'rush_seconds': a.rush_seconds}
    for s in songs:
        budget = min(a.bank_budget, PARTY_BUDGET) if s['id'] in party else a.bank_budget
        built = out / 'songs' / s['style'] / s['folder'] / 'song.txt'
        done = (s['id'] not in changed and previous.get(s['id'], {}).get('ok') and built.is_file()
                and not legendaria_missing(out / 'work' / str(s['id']) / 'convert.json', built, previous[s['id']])
                and (previous[s['id']].get('layout', 'split') == ('native' if a.empress_audio else 'split')
                     or (a.empress_audio and previous[s['id']].get('legacy_for_voices')))
                and (not a.empress_audio or previous[s['id']].get('legacy_for_voices')
                     or (previous[s['id']].get('native_revision', 1) >= C.NATIVE_REVISION
                         and previous[s['id']].get('busy_level') == a.busy_voices
                         and previous[s['id']].get('rush_level') == a.rush_starts
                         and not (over_load(previous[s['id']].get('busy'), previous[s['id']].get('rush'), limits)
                                  and previous[s['id']].get('legacy_failed', 0) < LEGACY_TRY)))
                and not over_budget(out / 'work' / str(s['id']) / 'convert.json', budget)
                and not old_split(out / 'work' / str(s['id']) / 'convert.json', previous[s['id']])
                and not old_groups(out / 'work' / str(s['id']) / 'convert.json')
                and not old_rates(out / 'work' / str(s['id']) / 'convert.json'))
        again = done and (s['id'] in lowered and unlike(built.parent, True)          # the converted copy's is whole: copied
                          or titled and untitled(built.parent))
        prev = previous.get(s['id'], {})
        if done and not again or (prev.get('too_big') == budget and prev.get('fit') == FIT_REVISION):
            continue                                 # too big at this budget: converting again cannot help
        jobs.append({'id': s['id'], 'title': s['title'], 'ascii': s['ascii'], 'style': s['style'], 'folder': s['folder'],
                     'texts': s['texts'], 'levels': s['levels'], 'empress_audio': a.empress_audio, 'version': a.version,
                     'volume': song_volume(s['entry']), 'variants': song_variants(s['entry']), 'bank_budget': budget,
                     'busy_voices': a.busy_voices, 'busy_seconds': a.busy_seconds, 'rush_starts': a.rush_starts,
                     'rush_seconds': a.rush_seconds, 'previous': previous.get(s['id']), 'rebuild': again,
                     'source': str(sources[s['id']]), 'work': str(out / 'work' / str(s['id'])),
                     'source_print': prints[s['id']], 'source_changed': s['id'] in changed,
                     'megamix': str(megamix), 'template': str(template), 'sprites': str(sprites) if sprites else None,
                     'atlas': str(atlases[s['style']]) if atlases[s['style']] else None,
                     'dest': str(out / 'songs' / s['style'] / s['folder'])})
    auto = ''
    if a.jobs <= 0:
        a.jobs, cpus, free = auto_jobs()
        auto = ' (from this PC: %d CPU threads, %s free memory)' % (cpus, '%.1f GB' % free if free is not None else 'unknown')
    print('%d songs (%d already done), %d jobs in parallel%s' % (len(songs), len(songs) - len(jobs), a.jobs, auto))
    import spu_adpcm
    if jobs and spu_adpcm._njit is None:
        print('numba is not installed: audio encoding runs in plain Python, about ten times slower overall '
              '(py -m pip install numba)')
    # earlier runs' songs stay in the report, failed ones too
    rows = dict(previous)
    with concurrent.futures.ProcessPoolExecutor(max_workers=a.jobs) as pool:
        # printed as each finishes (map would hold every result behind the slowest song queued before it)
        futures = [pool.submit(convert_one, j) for j in jobs]
        for n, f in enumerate(concurrent.futures.as_completed(futures), 1):
            r = f.result()
            log = r.pop('log', '')
            rows[r['id']] = r
            print('[%d/%d] %s %s: %s' % (n, len(jobs), r['id'], r['title'], 'ok' if r.get('ok') else r['error']))
            print(''.join('    ' + line + '\n' for line in log.splitlines()), end='', flush=True)
            report = {'songs': sorted(rows.values(), key=lambda x: x['id']), 'unknown_ids': unknown, 'arcade': arcade_dir,
                      'style_names': {str(v): list(n) for v, n in named.items()}}
            write_json(report_path, report, ensure_ascii=False)
    report = {'songs': sorted(rows.values(), key=lambda x: x['id']), 'unknown_ids': unknown, 'arcade': arcade_dir,
              'style_names': {str(v): list(n) for v, n in named.items()}}
    write_json(report_path, report, ensure_ascii=False)
    this = {s['id'] for s in songs}
    ok = [r for r in rows.values() if r.get('ok') and r['id'] in this]
    failed = [r for r in rows.values() if not r.get('ok') and r['id'] in this]
    by = {}
    for r in ok:
        by[r['style']] = by.get(r['style'], 0) + 1
    print('converted %d songs: %s' % (len(ok), ', '.join('%s %d' % kv for kv in sorted(by.items()))))
    legacy = [r for r in ok if r.get('legacy_for_voices') and a.empress_audio]
    if legacy:
        worst = lambda r: max((r.get('busy') or {}).values(), default=0)
        print('%d songs play more sounds at once than the PS2 has voices, so their music is streamed: %s'
              % (len(legacy), ', '.join('%s %s (%.1f s)' % (r['id'], r['title'], worst(r))
                                                       for r in sorted(legacy, key=worst, reverse=True)[:30])))
    too_big = [r for r in failed if r.get('too_big')]
    if too_big:
        print('%d songs are too big for the PS2 in every layout and are left out (an installed copy is removed): %s'
              % (len(too_big), ', '.join('%s %s' % (r['id'], r['title']) for r in too_big)))
    failed = [r for r in failed if not r.get('too_big')]
    if failed:
        print('%d failed (details in %s): %s' % (len(failed), report_path, ', '.join(str(r['id']) for r in failed[:20])))
    if unknown:
        print('%d song sources are not in the music data: %s' % (len(unknown), ', '.join(map(str, unknown[:20]))))
    if empty:
        print('%d songs have only placeholder files in this data (skipped): %s' % (len(empty), ', '.join(map(str, empty))))
    if a.install:
        # a list with older songs in it says which copy it wants: the arcade's
        revived = revivals(megamix, out, [] if older else ok, songs, a.revived)
        ok = [r for r in ok if r['id'] not in revived]
        fresh = {j['id'] for j in jobs if not rows[j['id']].get('unchanged')} | lowered & {r['id'] for r in ok}
        if a.black_anothers:
            fresh |= black_anothers.from_discs({r['id']: out / 'songs' / r['style'] / r['folder'] for r in ok}, a.black_anothers,
                                                levels={s['id']: s['levels'] for s in songs})
        install(megamix, out, ok, None if a.reinstall else fresh,
                {**{c: 'is a copy of %s' % o for c, o in copies.items()},
                 **{r['id']: 'is too big for the PS2' for r in too_big}, **revived,
                 **{sid: 'is not in the list' for sid in installed_ids(megamix / 'songs') - set(listed) if a.only_listed}})
        install_holds(megamix, sprites)          # after the songs: a copy one carries may be an older set
        finish_titles(megamix)
        print('installed into %s; rebuild the launcher cache if you use one' % megamix)
        return fresh & {r['id'] for r in ok}
    else:
        print('results in %s; run again with --install to add them to MEGAMIX' % (out / 'songs'))


if __name__ == '__main__':
    main()
