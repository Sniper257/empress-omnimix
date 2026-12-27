"""Song wheel previews: each song's arcade preview clip (<id>_pre.2dx), played while the song is highlighted.

Arcade songs take their own clip (song.txt `arcade <id>`). Console songs take the clip of the arcade song they were
ported from, found the way revivals.py finds revived songs but against the arcade data's older songs: the same name
(or the console's shortened name starting the arcade title) and charts with the same note counts. Songs with no
clip stay silent and keep the select music.

Each clip becomes a looping EMPRESS stream at RATE, as loud as the select music (select_music.volume). Clips are
packed per style folder into previews/<style>.bin, each starting on a sector, listed in previews/previews.txt:
  <style>/<folder> <bank file> <first sector> <sectors>
The launcher maps each bank once and gives every song row its clip (launcher/main.c read_previews); the runtime
points a spare file of the game's table at it when the row has been highlighted for a moment (song_preview.c).
Clips and note counts are cached in the work folder (stamps.py), banks rewritten only when their clips change."""
import hashlib
import shutil
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / 'vendor'))
import arcade_data as A  # noqa: E402
import revivals as R  # noqa: E402
import spu_adpcm as S  # noqa: E402
from stamps import Stamps  # noqa: E402

RATE = 44100
FOLDER, INDEX = 'previews', 'previews/previews.txt'
SECTOR = 2048
FADE, TAIL, FPS = RATE * 3 // 2, RATE // 2, 60          # fade-out, silence after it, game frames per second
# what the caches are made of: raise a version when its output changes, so other edits keep the clips
CLIPS = b'clips 2 %d %d %d' % (RATE, FADE, TAIL)
COUNTS = b'note counts 1'
SAME_CLIPS, SAME_COUNTS = ['00a8c189af3991a9'], ['59bd55df7ecce66a']   # the same output, keyed on the code (7203c3b)


def clip(source):
    """The source's preview clip as an EMPRESS stream: faded out, then TAIL of silence that covers the moment the
    select music takes over (song_preview.c, after frames()). Laid out as the looping select music, the only kind the
    game's music start (0x13de70) plays. None when it has none."""
    import numpy as np
    import arcade_convert as C
    import keysound_bank as K
    import select_music as M
    pre = C._song_files(source)[0]('_pre.2dx')
    if not pre:
        return None
    entries = A.read_2dx(pre)[1]
    if not entries:
        return None
    rate, pcm = A.pcm(entries[0]['wav'])
    pcm = K.resample(pcm[[0, -1]].astype(np.float64), rate, RATE)
    fade = min(FADE, pcm.shape[1])
    pcm[:, -fade:] *= np.linspace(1, 0, fade)
    pcm = np.pad(pcm, ((0, 0), (0, TAIL))).round().clip(-32768, 32767).astype(np.int16)
    return S.stream([pcm[0], pcm[1]], RATE, volume=M.volume(pcm), loop=0)


def frames(data):
    """Game frames until the clip's sound has ended (its stream header: body bytes, rate, channels)."""
    body, rate, channels = struct.unpack_from('<I8xII', data, 0x0c)
    return max(1, (body // (16 * channels) * 28 - TAIL) * FPS // rate)


def note_counts(source):
    """The source's chart note counts, sorted ([] when unreadable)."""
    import arcade_convert as C
    try:
        return sorted({sum(A.note_count(ev)) for ev in A.read_charts(C._song_files(source)[0]('.1')).values()} - {0})
    except (A.FormatError, OSError, TypeError, ValueError):
        return []


def safe_clip(source):
    """(clip or None, why not)."""
    try:
        data = clip(source)
        return data, None if data else 'no _pre.2dx'
    except (A.FormatError, OSError, ValueError) as e:
        return None, str(e)


def run(work, items, progress=None, what='', each=None):
    """{item: work(item)} over a process pool (one job per CPU thread, as arcade_batch). With progress: [n/m] for the
    Builder's bar after each item, and a line every EVERY items. With each, it gets (item, result) as they
    come and nothing is returned: all clips at once take over a gigabyte."""
    import concurrent.futures
    import contextlib
    import arcade_batch as B
    items = sorted(set(items))
    with (concurrent.futures.ProcessPoolExecutor(max_workers=B.auto_jobs()[0]) if len(items) >= 4
          else contextlib.nullcontext()) as pool:
        done, out = pool.map(work, items, chunksize=4) if pool else map(work, items), {}
        for i, (item, result) in enumerate(zip(items, done), 1):
            if each:
                each(item, result)
            else:
                out[item] = result
            if progress:
                progress('[%d/%d]' % (i, len(items)))
                if i % EVERY == 0 or i == len(items):
                    progress('previews: %s %d/%d' % (what, i, len(items)))
        return out


EVERY = 100


def arcade_songs(megamix):
    """{style/folder: arcade id} of the imported arcade songs."""
    out = {}
    for txt in (Path(megamix) / 'songs').glob('*/*/song.txt'):
        for line in txt.read_text(encoding='utf-8', errors='replace').splitlines():
            if line.startswith('arcade ') and line[7:].strip().isdigit():
                out['%s/%s' % (txt.parent.parent.name, txt.parent.name)] = int(line[7:])
                break
    return out


def console_sources(megamix, work, db, sources, progress):
    """{style/folder: arcade id} of the console songs whose arcade original is in the data: the same title with a chart
    in common; a title it starts (5.1.1. for 5.1.1. (old)) or one starting it, with two. Charts tie between an id and
    its copy (+500): the lower id."""
    titles = {}
    for sid, r in db['songs'].items():
        if int(sid) in sources:
            for t in (r.get('title'), r.get('ascii_title')):
                if R.norm(t):
                    titles.setdefault(R.norm(t), set()).add(int(sid))
    console = [(folder, name, set(record) - {0}) for folder, name, record in R.index(megamix, work) if name]
    candidates = {}
    for folder, name, _ in console:
        exact = titles.get(name, set())
        near = {i for t, ids in titles.items() if t != name and len(name) >= 2 and (
            t.startswith(name) or len(t) >= 4 and name.startswith(t)) for i in ids} - exact
        candidates[folder] = exact, near
    counts = Stamps(work, 'note_counts', [], COUNTS, SAME_COUNTS)
    wanted = {sid for e, n in candidates.values() for sid in e | n}
    have = {sid: counts.get(sources[sid]) for sid in wanted}
    read = run(note_counts, [sources[sid] for sid in wanted if have[sid] is None], progress, 'charts read')
    have.update({sid: read[sources[sid]] for sid in wanted if have[sid] is None})
    found = {}
    for folder, name, mine in console:
        exact, near = candidates[folder]
        best = sorted((-len(mine & set(have[sid])), sid) for sid in exact | near
                      if len(mine & set(have[sid])) >= (1 if sid in exact else 2))
        if best and (len(best) == 1 or best[0][0] < best[1][0] or best[1][1] - best[0][1] == 500):
            found[folder] = best[0][1]
    for sid in wanted:
        counts.put(sources[sid], have[sid])
    counts.save()
    progress('previews: %d of %d console songs matched to their arcade original' % (len(found), len(console)))
    return found


def build(contents, megamix, work, progress=print):
    import arcade_batch as B
    import arcade_import
    import arcade_songdb as D
    m, work = Path(megamix), Path(work)
    sources = B.find_sources(contents)
    db = D.build(arcade_import.music_lists(contents))
    songs = {f: i for f, i in arcade_songs(m).items() if i in sources}
    songs.update({f: i for f, i in console_sources(m, work, db, sources, progress).items() if f not in songs})
    (work / FOLDER).mkdir(parents=True, exist_ok=True)
    cache = Stamps(work / FOLDER, 'clips', [], CLIPS, SAME_CLIPS)
    kept = {sid: cache.get(sources[sid]) for sid in set(songs.values())}
    todo = [sources[sid] for sid, name in kept.items() if name is None or (name and not (work / FOLDER / name).is_file())]
    if todo:
        progress('previews: converting %d clips' % len(todo))
    sids = {sources[sid]: sid for sid in kept}

    def keep(source, result):
        """As they come: a run cut short (a drive that went to sleep) goes on where it was."""
        (data, why), sid = result, sids[source]
        kept[sid] = '%d-%s.bin' % (sid, hashlib.sha256(data).hexdigest()[:12]) if data else ''
        if data:
            (work / FOLDER / kept[sid]).write_bytes(data)
        elif why != 'no _pre.2dx':
            progress('%s: no preview (%s)' % (source.name, why))
        cache.put(source, kept[sid])
        if not len(cache.new) % EVERY:
            cache.save()
    run(safe_clip, todo, progress, 'clips converted', keep)
    clips = {f: work / FOLDER / kept[sid] for f, sid in songs.items() if kept[sid]}
    missing = len(songs) - len(clips)
    cache.save()
    write_banks(m, clips)
    progress('previews: %d songs, %d without a clip' % (len(clips), missing))


def write_banks(megamix, clips):
    """previews/<style>.bin and previews/previews.txt from {style/folder: clip file}; a bank already holding the
    same clips is left as it is."""
    out = Path(megamix) / FOLDER
    out.mkdir(parents=True, exist_ok=True)
    styles, lines = {}, []
    for folder in sorted(clips):
        styles.setdefault(folder.split('/')[0], []).append(folder)
    for style, folders in sorted(styles.items()):
        bank, at = bytearray(), {}
        for folder in folders:
            data = clips[folder].read_bytes()
            at[folder] = (len(bank) // SECTOR, -(-len(data) // SECTOR), frames(data))
            bank += data + bytes(-len(data) % SECTOR)
        path = out / ('%s.bin' % style)
        if not path.is_file() or path.stat().st_size != len(bank) or path.read_bytes() != bank:
            tmp = path.with_suffix('.tmp')
            tmp.write_bytes(bank)
            tmp.replace(path)
        lines += ['%s %s/%s.bin %d %d %d' % (f, FOLDER, style, *at[f]) for f in folders]
    for old in out.glob('*.bin'):
        if old.stem not in styles:
            old.unlink()
    (out / 'previews.txt').write_text(''.join(l + '\n' for l in lines), encoding='utf-8')
