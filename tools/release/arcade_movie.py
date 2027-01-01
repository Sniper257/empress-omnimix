#!/usr/bin/env python3
"""Background movies for installed arcade songs, in the format EMPRESS plays.

  py arcade_movie.py CONTENTS MEGAMIX [--ids ID,ID] [--jobs N] [--redo]

CONTENTS is the game's contents folder, MEGAMIX your MEGAMIX folder with songs installed by arcade_batch.py.
Each song's movie is the one its music data names (+0x690): its own (<id>.mp4) or a shared genre movie (19po,
26rt, ...), found in CONTENTS/data/movie and CONTENTS/data_mods/*/movie. Needs ffmpeg on the PATH.

Output is what EMPRESS's own movies are: MPEG-2 video only, 240x240, 30 fps, about
2.3 Mbit/s, in 16 KB program-stream packs. The arcade's 4:3 picture is fitted with black bars above and below.
A song's own movie goes into its folder; a genre movie is made once, as long as the longest song using it
(looped), into MEGAMIX/movies/, and shared; a song with layer clips (graphic/<id>.ifs, music_data +0x6b4) gets
its genre movie with the clips drawn over it as the arcade schedules them (arcade_layers.py), in its own folder. song.txt gets `F 58 4 <movie>` (record +0x58, the movie file id),
and the record the frame the arcade starts the movie at.
"""
import argparse
import contextlib
import hashlib
import io
import json
import os
import re
import shutil
import struct
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import arcade_data as A  # noqa: E402
import dvd_size  # noqa: E402

MOVIE_FIELD = 0x58
MOVIE_START = 0x60                          # record s16: the frame (60 a second, 0 = the chart's start) the movie starts
DELAY_AT = 0x68e                            # music data s16: the same on the arcade; EMPRESS's own songs have it less 2
FIRST_START = -122                          # EMPRESS's earliest: one before the game's counter begins would never start
STARTS = '.megamix/movie-starts.json'       # {song folder: [start, frames cut off the movie's own beginning, 1 for a square one of a disc's]}
MOVIE_SIZE = 0x62                           # record byte: bit 1 set for a 480 movie, else 240
SMALL_RECORD = 'record-240.bin'
LAYERS = 'movie.layers'               # beside a layered movie: the layer revision it was drawn with, then any error
SET = 'movies.json'                    # in a set that waits: {plan, movies: {movie: bits a second}, older: those in OLDER}
LAYER_REVISION = 6                    # raised when drawing layers improves: older layered movies are drawn again
DRAWN_REVISION = 5                    # ... unless they drew and the changes since only fix clips that failed
OLDER_REVISION = 6                    # the same for the Resort Anthem arcade's clips: 6 draws those that end a zoom right
NAME_AT, NAME_LEN = 0x690, 0x20
CLIPS = 1.15                    # what layer clips add to their genre movie, whose source is what is sampled
SYSTEM_BYTES = 1.02             # the program stream's own
SPARE = .98                     # of the room left for new ones: a movie can come out a little over its rate
SIZE = 240                      # EMPRESS movies are 240x240 (a few 192x224)
JOB_MEMORY = .5                 # GB a movie may take
RATE = 2_300_000                # bits a second; less where everything has to fit on a DVD (dvd_size.py)
VIDEO = ['-an', '-r', '30', '-c:v', 'mpeg2video', '-pix_fmt', 'yuv420p', '-mbd', 'rd', '-trellis', '2', '-g', '36', '-bf', '2',
         '-cmp', 'satd', '-subcmp', 'satd', '-mbcmp', 'rd', '-dia_size', '4', '-last_pred', '3', '-mpv_flags', '+cbp_rd']      # a sixth smaller than ffmpeg's own at the same quality
SYSTEM = ['-f', 'svcd', '-packetsize', '16384']
FIT = 'scale=%d:-2:flags=lanczos,setsar=1,pad=%d:%d:(ow-iw)/2:(oh-ih)/2:black' % (SIZE, SIZE, SIZE)
WHOLE = 'scale=%d:%d:flags=lanczos,setsar=1' % (SIZE, SIZE)      # of an older arcade: its picture has the shape of the pane that shows it
OLDER = '.megamix/older-movies.json'         # the movies made of those


def song_entries(music_files):
    """{song id: music data entry}, the first list naming a song winning."""
    out = {}
    for f in music_files:
        m = A.read_music_data(Path(f).read_bytes())
        for sid, i in enumerate(m['index']):
            if sid not in out and 0 <= i < len(m['entries']) and m['entries'][i][:2].strip(b'\0'):
                out[sid] = m['entries'][i]
    return out


def movie_name(entry):
    return entry[NAME_AT:NAME_AT + NAME_LEN].split(b'\0')[0].decode('ascii', 'replace').strip().lower()


def movie_delay(entry):
    return struct.unpack_from('<h', entry, DELAY_AT)[0]


def movie_start(entry):
    """(record +0x60, frames to cut off the movie so that a start before FIRST_START still lines up)."""
    start = movie_delay(entry) - 2
    return max(start, FIRST_START), max(FIRST_START - start, 0)


def movie_files(contents):
    """{name: path} of the arcade's movies, a mod's copy winning over the game's, .mp4 over .wmv."""
    folders = [contents / 'data' / 'movie'] + sorted(contents.glob('data_mods/*/movie'))
    out = {}
    for folder in folders:
        for ext in ('.wmv', '.mp4'):
            for p in sorted(folder.glob('*' + ext)) if folder.is_dir() else []:
                out[p.stem.lower()] = p
    return out


def older_movies(data):
    """{name: path} of the Resort Anthem arcade's movies by today's names (1700.4 is 17000's own)."""
    return {(str(int(p.stem[:2]) * 1000 + int(p.stem[2:])) if p.stem.isdigit() and len(p.stem) == 4 else p.stem.lower()): p
            for p in sorted((data / 'movie').glob('*.4')) if p.stat().st_size}


def older_layers(data, sid):
    path = data / 'graph_data' / 'sys' / ('%02d%02d.bin' % divmod(sid, 1000))
    return path if path.is_file() and path.stat().st_size else None


def as_is(job, record):
    """A disc's own video needs no encoding where there is room for it: record, with a DVD's limit, has its length."""
    if job['kind'] != 'disc' or movie_width(job['src']) != SIZE:
        return False
    name = 'movies/' + job['dst'].name
    return not record or job['src'].stat().st_size * 8 <= job['rate'] * record['samples'][name][1]


def used(megamix, folders):
    """The movies that songs name."""
    out = set()
    for folder in folders:
        for line in (folder / 'song.txt').read_text(encoding='utf-8', errors='replace').splitlines():
            f = line.lower().split()
            if f[:2] == ['f', '%x' % MOVIE_FIELD] and not f[3].startswith('/a/'):
                out.add(megamix / f[3][1:] if f[3].startswith('/') else folder / f[3])
    return out


def fitted(job):
    return WHOLE if job.get('older') else FIT


def unnamed(megamix):
    """The movies made for a DVD that no song names any more: of songs that only the other DVD's list has."""
    return {megamix / name for name in dvd_size.load(megamix).get('movies', {})} - used(megamix, [t.parent for t in megamix.glob('songs/*/*/song.txt')])


def set_of(work, limit):
    """Where the movies made for a DVD of that size wait while the folder is for the other one."""
    return Path(work) / ('movies for %.1f GB' % (limit / 1e9))


def read_json(path, other):
    try:
        return json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return other


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix('.tmp')
    tmp.write_text(json.dumps(value, sort_keys=True, indent=0) + '\n', encoding='utf-8')
    os.replace(tmp, path)


def move_movie(source, target):
    """A movie, and the note of its layers beside it."""
    target.parent.mkdir(parents=True, exist_ok=True)
    for name in (LAYERS, source.name):
        if source.with_name(name).is_file():
            target.with_name(name).unlink(missing_ok=True)
            shutil.move(source.with_name(name), target.with_name(name))


def put_away(megamix, work, limit):
    """Before the folder is made for a DVD of another size: its movies go into their set, for the next time."""
    record = dvd_size.load(megamix)
    had = record.get('limit', dvd_size.LIMIT)
    if not record or had == limit:
        return
    place, older = set_of(work, had), set(read_json(megamix / OLDER, []))
    here = {name: rate for name, rate in record.get('movies', {}).items() if (megamix / name).is_file()}
    if here:
        waiting = read_json(place / SET, {})
        if waiting.get('plan') != record.get('plan'):
            waiting = {}
        write_json(place / SET, {'plan': record.get('plan'), 'movies': {**waiting.get('movies', {}), **here},
                                 'older': sorted(set(waiting.get('older', ())) - set(here) | older & set(here))})
        for name in here:
            move_movie(megamix / name, place / name)
        print('%d movies of the %.1f GB version put away' % (len(here), had / 1e9), flush=True)
    dvd_size.save(megamix, dict(record, limit=limit, movies={}))


def bring_back(megamix, work):
    """The movies that wait for a DVD of this size, to the songs that are there."""
    record = dvd_size.load(megamix)
    place = set_of(work, record.get('limit', dvd_size.LIMIT))
    waiting = read_json(place / SET, {})
    if not record or waiting.get('plan') != dvd_size.PLAN:
        return
    made, left = record.setdefault('movies', {}), dict(waiting['movies'])
    back = {}
    for name, rate in waiting['movies'].items():
        if name in made and (megamix / name).is_file():                 # made since
            (place / name).unlink(missing_ok=True)
        elif not (place / name).is_file():
            pass
        elif name.startswith('movies/') or (megamix / name).parent.is_dir():
            move_movie(place / name, megamix / name)
            back[name] = rate
        else:
            continue
        del left[name]
    older = set(read_json(megamix / OLDER, [])) - set(back) | set(waiting['older']) & set(back)
    write_json(megamix / OLDER, sorted(older))
    dvd_size.save(megamix, dict(record, plan=dvd_size.PLAN, movies={**made, **back}))
    write_json(place / SET, dict(waiting, movies=left))
    if back:
        print('%d movies made earlier for this size are back' % len(back), flush=True)


def installed(megamix):
    """{song id: song folder} of installed arcade songs (song.txt line `arcade <id>`)."""
    out = {}
    for txt in (megamix / 'songs').glob('*/*/song.txt'):
        for line in txt.read_text(encoding='utf-8', errors='replace').splitlines():
            if line.startswith('arcade ') and line[7:].strip().isdigit():
                out[int(line[7:])] = txt.parent
                break
    return out


def song_seconds(source):
    """Length of a song's longest chart in seconds (its end events), from the arcade .1."""
    import arcade_convert as C
    get, _ = C._song_files(source)
    one = get('.1')
    end = 0
    for slot, off, size in A.chart_directory(one):
        for i in range(off, off + size, 8):
            t, kind = struct.unpack_from('<iB', one, i)
            if t == 0x7fffffff:
                break
            if kind == 6:
                end = max(end, t)
    return end / 1000


def encoder(rate):
    return VIDEO + ['-b:v', str(rate), '-maxrate', str(RATE), '-bufsize', '1835k', '-qmin', '1']


def squeeze(source, rate, out):
    """ffmpeg's `source` arguments -> a movie at rate; below the usual one in two passes, which look better."""
    import tempfile
    cmd = ['ffmpeg', '-nostdin', '-v', 'error', '-y', *source, *encoder(rate)]
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as work:
        passes = [['-pass', str(n), '-passlogfile', str(Path(work) / 'pass')] for n in (1, 2)] if rate < RATE else [[]]
        for one in passes:
            last = one is passes[-1]
            subprocess.run(cmd + one + (SYSTEM + [str(out)] if last else ['-f', 'null', '-']), check=True, timeout=1800)


def sample(job):
    """[seconds, bits at each of dvd_size.QUALITIES] of a job's movie, from one second in ten of its source."""
    import tempfile
    info = subprocess.run(['ffmpeg', '-nostdin', '-i', str(job['src'])], capture_output=True).stderr.decode('utf-8', 'replace')
    found = re.search(r'Duration: (\d+):(\d+):([\d.]+)', info)
    if not found:
        raise ValueError('%s: no length found' % job['src'].name)
    length = int(found[1]) * 3600 + int(found[2]) * 60 + float(found[3])
    seconds = job['seconds'] or max(length - job.get('cut', 0) / 60, 1)
    with tempfile.TemporaryDirectory() as folder:
        outs = [Path(folder) / ('%d.mpg' % q) for q in dvd_size.QUALITIES]
        cmd = ['ffmpeg', '-nostdin', '-v', 'error', '-i', str(job['src'])]
        for q, out in zip(dvd_size.QUALITIES, outs):
            cmd += ['-vf', "select='lt(mod(t,10),1)',setpts=N/FRAME_RATE/TB," + fitted(job)] + VIDEO + ['-q:v', str(q), '-f', 'mpeg2video', str(out)]
        subprocess.run(cmd, check=True, timeout=1800)
        taken = length // 10 + min(length % 10, 1)
        clips = CLIPS if job['kind'] == 'layered' else 1
        return [round(seconds, 2), [round(out.stat().st_size * 8 / taken * seconds * SYSTEM_BYTES * clips) for out in outs]]


def fit(megamix, jobs, n, going=()):
    """Give each job the rate with which all movies look alike and the folder fits on a DVD. Movies that are made keep
    theirs while everything fits, whichever DVD it is for; new ones get the same quantiser, or the room that is left.
    going: movies that no song will have. Returns the movies that have to be made (again)."""
    record = dvd_size.load(megamix)
    if record.get('plan') != dvd_size.PLAN:
        record.update(plan=dvd_size.PLAN, movies={})
    name = lambda job: job['dst'].relative_to(megamix).as_posix()
    source = lambda job: '%s %d %s' % (job['src'].name, job['src'].stat().st_size, job['seconds'])
    samples = {name(j): record.get('samples', {}).get(name(j)) for j in jobs}
    due = [j for j in jobs if not samples[name(j)] or samples[name(j)][0] != source(j)]
    if due:
        print('%d movies measured for the DVD' % len(due), flush=True)
        with ProcessPoolExecutor(n) as pool:
            for job, found in zip(due, pool.map(sample, [{k: v for k, v in j.items() if k != 'users'} for j in due])):
                samples[name(job)] = [source(job), *found]
    others = dvd_size.size(megamix, [*(j['dst'] for j in jobs), *going]) + max(0, dvd_size.CACHE - dvd_size.size(megamix / 'cache'))
    made, limit = record.get('movies', {}), dvd_size.limit(megamix)
    kept = {name(j): made[name(j)] for j in jobs if name(j) in made and j['dst'].is_file()}
    new = {k: s for k, s in samples.items() if k not in kept}
    shared = lambda which, room, least: dvd_size.share({k: s[2] for k, s in which.items()}, {k: s[1] for k, s in which.items()}, room, RATE, least)
    room = limit - others - sum((megamix / k).stat().st_size for k in kept)      # these are made: their size is known
    try:
        if room < 0:
            raise ValueError
        as_made = sorted(dvd_size.quantiser(samples[k][2], rate * samples[k][1]) for k, rate in kept.items() if rate < RATE)
        rates = {**kept, **(shared(new, room * SPARE, as_made[len(as_made) // 2] if as_made else dvd_size.QUALITIES[0]) if new else {})}
    except ValueError:                                  # too much for this DVD as they are: all of them anew
        rates = shared(samples, (limit - others) * SPARE, dvd_size.QUALITIES[0])
    for job in jobs:
        job['rate'] = round(rates[name(job)])
    again = {j['dst'] for j in jobs if abs(made.get(name(j), 0) / j['rate'] - 1) > .03}
    others_made = {k: v for k, v in made.items() if k not in samples and (megamix / k).is_file()}     # of songs that the other DVD's list has
    record.update(samples={**record.get('samples', {}), **samples}, movies={**others_made, **{name(j): j['rate'] for j in jobs if j['dst'] not in again}})
    dvd_size.save(megamix, record)
    print('movies: %.1f GB for the DVD, %.1f Mbit/s on average' % (sum(rates[k] * s[1] for k, s in samples.items()) / 8e9,
          sum(rates[k] * s[1] for k, s in samples.items()) / max(1, sum(s[1] for s in samples.values())) / 1e6), flush=True)
    return again


def finish(tmp, dst):
    with open(tmp, 'ab') as f:                  # the program end code after the last pack, as in EMPRESS's movies
        f.write(b'\x00\x00\x01\xb9')
    os.replace(tmp, dst)


def encode(src, dst, seconds=None, cut=0, rate=RATE, view=FIT):
    """One movie -> dst (written beside it, then moved in); loops the source up to `seconds` when given, or leaves out
    its first `cut` frames (60 a second)."""
    tmp = dst.with_name(dst.name + '.tmp')
    source = (['-stream_loop', '-1'] if seconds else []) + (['-ss', '%.4f' % (cut / 60)] if cut else []) + ['-i', str(src)]
    squeeze(source + (['-t', '%.2f' % seconds] if seconds else []) + ['-vf', view], rate, tmp)
    finish(tmp, dst)


def encode_layered(src, dst, seconds, ifs, entry, one, sid, rate=RATE, view=FIT):
    """The genre movie with the song's layer clips over it (arcade_layers), looped up to `seconds`; `one` is the
    song's arcade .1. The clips follow the song, which the movie may not start with."""
    import tempfile
    import numpy as np
    import arcade_layers as L
    layers = L.OlderLayers(ifs) if ifs.suffix == '.bin' else L.Layers(ifs)
    if view == WHOLE:
        layers.size = L.TALL
    w, h = layers.size
    has_timeline, clips = L.clips_of(entry)
    clips = [(c, ranges) for c, ranges in clips if c in layers.names]
    timed = layers.timeline(struct.unpack_from('<i', entry, L.TIMELINE_AT)[0]) if has_timeline else []
    lengths = {c: layers.length(c) for c, _ in clips} | {c: layers.length(c) for _, c in timed}
    lead = movie_delay(entry) * 1000 / 60
    plan = [(ms - lead, c) for ms, c in L.schedule(lengths, clips, timed, *L.play_of(one), sid, seconds * 1000 + lead)]
    if not plan:
        encode(src, dst, seconds, rate=rate, view=view)
        return None
    tmp = dst.with_name(dst.name + '.tmp')
    size4 = w * h * 4
    with tempfile.TemporaryDirectory(dir=dst.parent, ignore_cleanup_errors=True) as work, contextlib.ExitStack() as files:
        frames, said = {}, io.StringIO()
        for clip in sorted({c for _, c in plan}):          # each clip drawn once, kept on disk, read back per frame
            path = Path(work) / (clip + '.raw')
            with open(path, 'wb') as f, contextlib.redirect_stdout(said):   # bemaniutils' warnings, counted
                n = sum(f.write(fr.tobytes()) > 0 for fr in layers.frames(clip))
            frames[clip] = (files.enter_context(open(path, 'rb')), n)
        odd = {l for l in said.getvalue().splitlines() if l.startswith('WARNING')}
        dec = subprocess.Popen(['ffmpeg', '-nostdin', '-v', 'error', '-stream_loop', '-1', '-i', str(src), '-t', '%.2f' % seconds,
                                '-vf', 'scale=%d:%d:force_original_aspect_ratio=decrease:flags=lanczos,'
                                'pad=%d:%d:(ow-iw)/2:(oh-ih)/2:black,setsar=1' % (w, h, w, h),
                                '-r', str(L.FPS), '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
        drawn = Path(work) / 'drawn.mkv'
        enc = subprocess.Popen(['ffmpeg', '-nostdin', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24',
                                '-s', '%dx%d' % (w, h), '-r', str(L.FPS), '-i', '-', '-vf', view + ',format=yuv420p', '-c:v', 'ffv1', str(drawn)],
                               stdin=subprocess.PIPE)
        k, size = 0, w * h * 3
        try:
            while True:
                raw = dec.stdout.read(size)
                if len(raw) < size:
                    break
                img = np.frombuffer(raw, np.uint8).reshape(h, w, 3)
                ms = k * 1000 / L.FPS
                for start, clip in reversed(plan):
                    if start <= ms:
                        i = int((ms - start) * L.FPS / 1000)
                        f, n = frames[clip]
                        if i < n:
                            f.seek(i * size4)
                            top = np.frombuffer(f.read(size4), np.uint8).reshape(h, w, 4)
                            a = top[..., 3:].astype(np.uint16)
                            img = ((top[..., :3] * a + img * (255 - a) + 127) // 255).astype(np.uint8)
                        break
                enc.stdin.write(img.tobytes())
                k += 1
        finally:
            enc.stdin.close()
            dec.stdout.close()
            if enc.wait(timeout=600) or dec.wait(timeout=60):
                raise subprocess.CalledProcessError(enc.returncode or dec.returncode, 'ffmpeg')
        squeeze(['-i', str(drawn)], rate, tmp)
    finish(tmp, dst)
    return ('%d placements bemaniutils does not fully read, which may draw slightly off' % len(odd)) if odd else None


def layers_due(path, drawn=DRAWN_REVISION):
    """A layered movie is drawn again when it was made before movies recorded their revision, or with an older one:
    one whose clips drew, older than `drawn`; one whose clips failed or drew in part (a note under the line),
    any older."""
    try:
        lines = path.read_text(encoding='utf-8').splitlines()
    except OSError:
        return True
    if not lines or not re.fullmatch(r'revision \d+', lines[0]):
        return True
    failed = any(l.strip() for l in lines[1:])
    return int(lines[0][9:]) < (LAYER_REVISION if failed else drawn)


def run(job):
    """One job (a process of its own: drawing clips is Python work): (dst, error or None)."""
    rate, view = job.get('rate', RATE), fitted(job)
    try:
        if job['kind'] == 'layered':
            stamp = job['dst'].with_name(LAYERS)
            job['dst'].with_name('movie.retry').unlink(missing_ok=True)
            try:
                note = encode_layered(job['src'], job['dst'], job['seconds'], job['ifs'], job['entry'], job['one'],
                                      job['sid'], rate, view)
                stamp.write_text('revision %d\n%s' % (LAYER_REVISION, note + '\n' if note else ''), encoding='utf-8')
                return job['dst'], note
            except Exception as e:  # noqa: BLE001 - the genre movie alone until drawing layers improves
                encode(job['src'], job['dst'], job['seconds'], rate=rate, view=view)
                stamp.write_text('revision %d\n%s: %s\n' % (LAYER_REVISION, type(e).__name__, e), encoding='utf-8')
                return job['dst'], 'layer clips failed (%s: %s); the movie plays without them' % (type(e).__name__, e)
        elif job.get('as_is'):
            tmp = job['dst'].with_name(job['dst'].name + '.tmp')
            job['src'].copy(tmp)
            os.replace(tmp, job['dst'])
        else:
            encode(job['src'], job['dst'], job['seconds'], job.get('cut', 0), rate, view)
        return job['dst'], None
    except Exception as e:  # noqa: BLE001 - reported, the song keeps the movie it had
        return job['dst'], 'failed (%s: %s)' % (type(e).__name__, e)


PACK_MOVIES = '.megamix/pack-movies.json'   # song pack songs whose 480 movie was shrunk: {song.txt: {movie, original, edited}}
PACK_BANK = 14_100_000                      # a loaded keysound bank past this leaves no room for a 480 movie's 2.8 MB


def bank_bytes(megamix, lines):
    """The largest keysound bank a song.txt loads (record +0xe8..0x107, the first file of each 8-byte group; the
    others are streamed)."""
    sizes = [0]
    for l in lines:
        p = l.split()
        if len(p) == 4 and p[0] == 'F' and p[3].startswith('/a/'):
            at = int(p[1], 16)
            if 0xe8 <= at < 0x108 and (at - 0xe8) & 7 < 4 and (megamix / p[3][1:]).is_file():
                sizes.append((megamix / p[3][1:]).stat().st_size)
    return max(sizes)


def movie_width(path):
    """The width of an MPEG movie from its sequence header, or 0."""
    with open(getattr(path, 'iso', path), 'rb') as f:
        f.seek(getattr(path, 'offset', 0))
        head = f.read(1 << 16)
    at = head.find(b'\x00\x00\x01\xb3')
    return head[at + 4] << 4 | head[at + 5] >> 4 if 0 <= at < len(head) - 8 else 0


def pack_jobs(megamix):
    """Song pack songs with a keysound bank past PACK_BANK and a 480 movie: the movie shrunk to 240 in the song's
    folder, so it fits beside the bank (the game would otherwise go straight to RESULT, as for avant-guerre)."""
    state = megamix / '.megamix/installed.json'
    if not state.is_file():
        return [], {}
    record_path = megamix / PACK_MOVIES
    record = json.loads(record_path.read_text(encoding='utf-8')) if record_path.is_file() else {}
    jobs = []
    for source, package in json.loads(state.read_text(encoding='utf-8'))['packages'].items():
        for song in package.get('songs', []) if source != 'id' else []:
            name = 'songs/%s/%s/song.txt' % (song['style'], song['dir'])
            txt = megamix / name
            if not txt.is_file():
                continue
            lines = txt.read_text(encoding='utf-8').splitlines()
            movie = next((l.split()[3] for l in lines if l.lower().startswith('f %x ' % MOVIE_FIELD)), '')
            if movie == 'movie.mpg' and name in record:
                movie = record[name]['movie']
            if not movie.startswith('/a/') or not (megamix / movie[1:]).is_file() or bank_bytes(megamix, lines) <= PACK_BANK \
                    or movie_width(megamix / movie[1:]) != 480:
                continue
            record.setdefault(name, {'movie': movie, 'original': package['files'][name]['sha256']})
            jobs.append({'kind': 'own', 'src': megamix / movie[1:], 'dst': txt.with_name('movie.mpg'), 'seconds': None,
                         'users': [(txt.parent, 'movie.mpg')], 'pack': name})
    return jobs, record


def set_movie(folder, path):
    """song.txt: the F line for the movie field replaced by one naming path."""
    txt = folder / 'song.txt'
    had, line = txt.read_text(encoding='utf-8').splitlines(), 'F %x 4 %s' % (MOVIE_FIELD, path)
    movies = [l for l in had if l.lower().startswith('f %x ' % MOVIE_FIELD)]
    if movies == [line]:
        return
    lines = [l for l in had if l not in movies] + [line]
    tmp = txt.with_name('song.txt.tmp')
    tmp.write_text('\n'.join(lines) + '\n', encoding='utf-8')
    os.replace(tmp, txt)


def set_start(folder, start):
    """The song's record: its movie starts at frame `start`."""
    lines = (folder / 'song.txt').read_text(encoding='utf-8').splitlines()
    path = folder / next(l[7:].strip() for l in lines if l.startswith('record '))
    data = bytearray(path.read_bytes())
    if struct.unpack_from('<h', data, MOVIE_START)[0] != start:
        struct.pack_into('<h', data, MOVIE_START, start)
        tmp = path.with_name(path.name + '.tmp')
        tmp.write_bytes(data)
        os.replace(tmp, path)


def set_small(folder):
    """song.txt names a copy of its record that says the movie is 240: the game sizes the movie's memory by it. A copy,
    since the launcher's cache notices a changed song.txt but not a changed record."""
    txt = folder / 'song.txt'
    lines = txt.read_text(encoding='utf-8').splitlines()
    at = next(i for i, l in enumerate(lines) if l.startswith('record '))
    data = bytearray((folder / lines[at][7:].strip()).read_bytes())
    if data[MOVIE_SIZE] & 2:
        data[MOVIE_SIZE] &= ~2
        (folder / SMALL_RECORD).write_bytes(data)
        lines[at] = 'record ' + SMALL_RECORD
        tmp = txt.with_name('song.txt.tmp')
        tmp.write_text('\n'.join(lines) + '\n', encoding='utf-8')
        os.replace(tmp, txt)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('contents', type=Path, help="the arcade's contents folder")
    p.add_argument('megamix', type=Path, help='your MEGAMIX folder')
    p.add_argument('--ids', help='only these song ids, comma separated')
    p.add_argument('--jobs', type=int, default=0, help='movies encoded at once (default: one per CPU thread, as many as the free memory holds)')
    p.add_argument('--redo', action='store_true', help='encode movies that exist already')
    p.add_argument('--redo-layers', action='store_true', help='encode the movies of songs with layer clips again')
    p.add_argument('--discs', type=Path, metavar='ISO', help="EMPRESS's first disc, other home versions' beside it: the older songs' own videos (disc_movies.py)")
    p.add_argument('--older', type=Path, help="the Resort Anthem arcade's data folder: its movies where it has the song's")
    p.add_argument('--sets', type=Path, help='where the movies for a DVD of another size wait')
    a = p.parse_args(argv)
    if not shutil.which('ffmpeg'):
        sys.exit('ffmpeg is not on the PATH')
    import arcade_batch as B
    import arcade_convert as C
    import arcade_import as I
    import arcade_layers as L
    import megamix as M
    contents, megamix = a.contents.absolute(), a.megamix.absolute()
    if a.sets:
        bring_back(megamix, a.sets)
    entries, files, songs = song_entries(I.music_lists(contents)), movie_files(contents), installed(megamix)
    older = older_movies(a.older) if a.older else {}
    files.update(older)
    if a.ids:
        want = {int(x) for x in a.ids.split(',') if x.strip()}
        songs = {k: v for k, v in songs.items() if k in want}
    sources = B.find_sources(contents)
    starts_path = megamix / STARTS
    starts = json.loads(starts_path.read_text(encoding='utf-8')) if starts_path.is_file() else {}
    place = lambda folder: '%s/%s' % (folder.parent.name, folder.name)
    jobs, shared, missing, timed, native = [], {}, [], {}, {}
    if a.discs:
        import disc_movies
        native = disc_movies.find(songs, a.discs, (megamix / disc_movies.EXE).read_bytes(), megamix / disc_movies.KEPT)
        for sid, folder in songs.items():
            disc_movies.dress(folder, native.get(sid))
    parts = {}
    for sid, found in sorted(native.items()):
        timed[songs[sid]] = [found.start, 0] + [found.square] * found.square      # the third for the launcher's cache, which sees this file but no records
        parts.setdefault(found.movie.name, (found.movie, []))[1].append(songs[sid])
    for name, (part, folders) in parts.items():
        jobs.append({'kind': 'disc', 'src': part, 'dst': megamix / 'movies' / ('disc-%s.mpg' % name), 'seconds': None,
                     'users': [(f, '/movies/disc-%s.mpg' % name) for f in folders]})
    for sid, folder in sorted(songs.items()):
        if sid in native:
            continue
        entry = entries.get(sid)
        name = movie_name(entry) if entry else ''
        if name not in files:
            missing.append(sid)
            continue
        start, cut = movie_start(entry)
        timed[folder] = [start, cut if name.isdigit() else 0]
        if name.isdigit():                              # its own movie, which plays alone
            jobs.append({'kind': 'own', 'src': files[name], 'dst': folder / 'movie.mpg', 'seconds': None,
                         'cut': cut, 'users': [(folder, 'movie.mpg')]})
            continue
        ifs = (name in older and older_layers(a.older, sid) or L.layer_file(contents, entry, sid)) if any(L.clips_of(entry)) and sid in sources else None
        if ifs:                                         # the genre movie with its clips: a movie of its own
            jobs.append({'kind': 'layered', 'src': files[name], 'dst': folder / 'movie.mpg', 'sid': sid, 'ifs': ifs,
                         'entry': entry, 'one': C._song_files(sources[sid])[0]('.1'),
                         'seconds': song_seconds(sources[sid]) + 2, 'users': [(folder, 'movie.mpg')]})
        else:
            shared.setdefault(name, []).append((sid, folder))
    before = set(read_json(megamix / OLDER, []))
    pack, pack_record = pack_jobs(megamix)
    jobs += pack
    movies = megamix / 'movies'
    movies.mkdir(exist_ok=True)
    for name, users in shared.items():                  # once, long enough for its longest song
        seconds = max((song_seconds(sources[sid]) for sid, _ in users if sid in sources), default=180) + 2
        jobs.append({'kind': 'shared', 'src': files[name], 'dst': movies / (name + '.mpg'), 'seconds': seconds,
                     'users': [(f, '/movies/%s.mpg' % name) for _, f in users]})
    whose = lambda job: job['dst'].relative_to(megamix).as_posix()
    for job in jobs:
        job['older'] = job['kind'] == 'disc' or job['src'] in older.values() or not a.older and whose(job) in before and job['dst'].is_file()
    going = (used(megamix, songs.values()) | unnamed(megamix)) - {job['dst'] for job in jobs}
    n = a.jobs or B.auto_jobs(JOB_MEMORY)[0]
    sized = dvd_size.enabled(megamix) and not a.ids
    if sized:                                           # one from another source is measured and made as a new one
        record = dvd_size.load(megamix)
        record['movies'] = {k: v for k, v in record.get('movies', {}).items() if k not in {whose(j) for j in jobs if j['older'] != (whose(j) in before)}}
        dvd_size.save(megamix, record)
    again = fit(megamix, jobs, n, going) if sized else set()
    todo = [j for j in jobs if a.redo or not j['dst'].is_file() or j['dst'] in again or j['older'] != (whose(j) in before)
            or 'cut' in j and starts.get(place(j['dst'].parent), [0, 0])[1] != j['cut']
            or j['kind'] == 'layered' and (a.redo_layers or layers_due(j['dst'].with_name(LAYERS), OLDER_REVISION if j['older'] else DRAWN_REVISION))]
    for job in todo:
        job['as_is'] = as_is(job, dvd_size.load(megamix) if sized else None)
    count = lambda kind: sum(j['kind'] == kind for j in jobs)
    print('%d songs: %d movies from the discs, %d own movies, %d with layer clips, %d shared movies; %d to make (%d at once)%s'
          % (len(songs), count('disc'), count('own'), count('layered'), count('shared'), len(todo), n,
             ', %d without a movie' % len(missing) if missing else ''))
    # clip drawing is parallel inside each job too (afp_blend): its threads shared out, not all of them per job
    os.environ.setdefault('NUMBA_NUM_THREADS', str(max(1, (os.cpu_count() or 2) // n)))
    done, failed, by = 0, set(), {j['dst']: j for j in todo}
    with ProcessPoolExecutor(n) as pool:
        pending = [pool.submit(run, {k: v for k, v in j.items() if k != 'users'}) for j in todo]
        for future in as_completed(pending):
            dst, err = future.result()
            done += 1
            if err and err.startswith('failed'):
                failed.add(dst)
            else:
                name = dst.relative_to(megamix).as_posix()
                before = before - {name} | ({name} if by[dst]['older'] else set())
                write_json(megamix / OLDER, sorted(before))
                if sized:
                    record = dvd_size.load(megamix)
                    record['movies'][name] = by[dst].get('rate')
                    dvd_size.save(megamix, record)
            print('[%d/%d] %s%s' % (done, len(todo), dst.relative_to(megamix), ': ' + err if err else ''),
                  flush=True)
    for job in jobs:
        if job['dst'].is_file():
            for folder, path in job['users']:
                set_movie(folder, path)
            if job.get('pack'):
                set_small(folder)
                pack_record[job['pack']]['edited'] = hashlib.sha256((megamix / job['pack']).read_bytes()).hexdigest()
    for path in going - used(megamix, [txt.parent for txt in megamix.glob('songs/*/*/song.txt')]):
        path.unlink(missing_ok=True)
        path.with_name(LAYERS).unlink(missing_ok=True)
    for folder, (start, cut, *shape) in timed.items():
        if folder / 'movie.mpg' in failed:                 # the movie it had, not cut
            cut = starts.get(place(folder), [0, 0])[1]
        set_start(folder, start)
        starts[place(folder)] = [start, cut, *shape]
    if timed:
        starts_path.parent.mkdir(exist_ok=True)
        starts_path.write_text(json.dumps(starts, sort_keys=True, separators=(',', ':')) + '\n', encoding='utf-8')
        print('%d songs start their movie when the arcade does' % len(timed))
    if pack_record:
        (megamix / PACK_MOVIES).write_text(json.dumps(pack_record, indent=1, sort_keys=True) + '\n', encoding='utf-8')
    if missing:
        print('no movie found for: %s' % ', '.join(map(str, missing[:30])))
    M.reseal(megamix)
    print('rebuild the launcher cache if you use one')


if __name__ == '__main__':
    main()
