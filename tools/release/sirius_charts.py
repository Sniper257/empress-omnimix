"""SIRIUS as a PS2 game with the charts that the SIRIUS arcade had: where a song's have changed since, the omnimix's copy of
its older version ("(AC SIR)", "(AC DJT)": the song's number + 500) stands in, under the song's own number and title; without
one, the arcade's charts themselves (its sound files are not read)."""
import hashlib
import shutil
import struct
from collections import Counter
from pathlib import Path

VERSION = 17
OLDER = 500
PLAYED = 0, 1, 2, 3, 7                                  # events: notes of both sides, their sounds, the music's
MADE = '.made'                                          # in a song's folder: from what
MOVED = 150                                             # ms, at most by a better timing (119 in earth scape)


def folder(older):
    """sd_data of the SIRIUS arcade among the chosen older arcade folders, None without it."""
    from arcade_import import sirius_graphics
    for chosen in older:
        graphics = sirius_graphics(chosen)
        if graphics and (graphics.parent.parent / 'sd_data').is_dir():
            return graphics.parent.parent / 'sd_data'
    return None


def original(sounds, song):
    """The arcade's own file of a song's charts: 17042 -> 1742/1742.1."""
    name = '%02d%02d' % divmod(song, 1000)
    return Path(sounds) / name / (name + '.1')


def levels(song, stand_in, slots):
    """The stand-in's, where it has one, for the charts it holds."""
    held = {name.replace('L', 'X') for name in slots}
    return {name: (stand_in[name] or level) if name in held else 0 for name, level in song.items()}


def tune(events):
    """(what a chart has on every lane and which sounds it plays, when its notes are)."""
    notes = sorted((kind, lane, time) for time, kind, lane, _ in events if kind in (0, 1))
    return Counter(e[1:] for e in events if e[1] in PLAYED), [t for _, _, t in notes]


def alike(one, other):
    """Whether two charts are the same to play. Konami moved whole songs by some milliseconds since, to where their music is:
    those times fit the music that this data has, the arcade's would not."""
    (sounds, times), (their_sounds, their_times) = tune(one), tune(other)
    return sounds == their_sounds and all(abs(a - b) <= MOVED for a, b in zip(times, their_times))


def merged(data, own):
    """The charts file `data` with those of {slot: a chart's bytes} in it."""
    import arcade_data as A
    held = {slot: data[at:at + size] for slot, at, size in A.chart_directory(data)} | own
    table, body = bytearray(A.CHART_SLOTS * 8), b''
    for slot, chart in sorted(held.items()):
        struct.pack_into('<II', table, slot * 8, len(table) + len(body), len(chart))
        body += chart
    return bytes(table) + body


def with_charts(source, number, own, folder):
    """The song's files in a folder of their own, with these charts among its charts."""
    import arcade_convert as C
    source, to = Path(source), Path(folder) / str(number)
    of = [source, *C.later_files(source)] if source.is_file() else sorted(f for f in source.iterdir() if f.is_file())
    state = hashlib.sha256(repr([[(f.name, f.stat().st_size, f.stat().st_mtime_ns) for f in of], sorted(own.items())]).encode()).hexdigest()
    made = to / MADE
    if made.is_file() and made.read_text(encoding='ascii') == state:
        return to
    files, sid = C.song_files(source)
    shutil.rmtree(to, ignore_errors=True)
    to.mkdir(parents=True)
    for name, data in files.items():
        end = name.rsplit('/', 1)[-1].lower().removeprefix(sid.lower())
        (to / (str(number) + end)).write_bytes(merged(data, own) if end == '.1' else data)
    made.write_text(state, encoding='ascii')
    return to


FOURTH = {4: 'SPX', 10: 'DPX'}                           # slots of the charts that came after SIRIUS
VARIANTS, OF_FOURTH = 0x684, 'x'                        # a song's entry: a letter for each chart, its file of sounds (arcade_batch.song_variants)


def with_fourth(song, old_source, now, now_source, folder):
    """The stand-in in `song` with today's fourth charts; these play the sounds of today, in a file of their own where they are
    others. now, now_source: today's song. Returns the source, None without such charts."""
    import base64
    import arcade_batch as B
    import arcade_convert as C
    import arcade_data as A
    get, _ = C._song_files(now_source)
    data = get('.1')
    fourth = {slot: data[at:at + size] for slot, at, size in A.chart_directory(data) if slot in FOURTH and now['levels'][FOURTH[slot]]}
    if not fourth:
        return None
    to, codes = with_charts(old_source, song['id'], fourth, folder), C.chart_codes(B.song_variants(now['entry']), FOURTH.values())
    code = codes[FOURTH[min(fourth)]].replace('0', '')
    end = next(e for e in ('.2dx', '.s3p') if get(code + e))
    sounds, theirs = get(code + end), to / ('%d%s' % (song['id'], end))
    if not theirs.is_file() or theirs.read_bytes() != sounds:
        (to / ('%d%s%s' % (song['id'], OF_FOURTH, end))).write_bytes(sounds)
        entry = bytearray(base64.b64decode(song['entry']))
        for slot in fourth:
            entry[VARIANTS + C.VARIANT_ORDER.index(FOURTH[slot])] = ord(OF_FOURTH)
        song['entry'] = base64.b64encode(entry).decode()
    song['levels'] = dict(song['levels'], **{FOURTH[slot]: now['levels'][FOURTH[slot]] for slot in fourth})
    return to


def restored(songs, sources, db, sounds, folder, progress=print):
    """Changes songs (arcade_batch.song_info) and sources to what the arcade played, and returns {song: its charts that are the arcade's}: the omnimix's older version of a song, or
    the arcade's own charts where the notes are others, with the sounds of this data (their numbers are the same)."""
    import arcade_batch as B
    import arcade_convert as C
    import arcade_data as A
    taken, own_charts, moved, then = [], [], 0, {}

    def charts(data):
        return {slot: (A.chart_events(data, at, size), data[at:at + size]) for slot, at, size in A.chart_directory(data)}

    def others(source, wanted):
        """The slots whose charts are not the arcade's, None if the source cannot be read."""
        try:
            held = charts(C._song_files(source)[0]('.1'))
        except (A.FormatError, OSError, TypeError, ValueError):
            return None
        return {slot for slot, (events, _) in wanted.items() if slot not in held or not alike(events, held[slot][0])}

    for song in songs:
        number, file = song['id'], original(sounds, song['id'])
        if number // 1000 > VERSION or not file.is_file():
            continue
        try:
            data = file.read_bytes()
            wanted = charts(data)
        except (A.FormatError, OSError):
            continue
        differ = others(sources[number], wanted)
        if differ is not None:
            then[number] = {C.SLOTS[slot] for slot in wanted if slot in C.SLOTS}
        if not differ:
            moved += differ is not None and any((B.charts_of(sources[number]) or {}).get(slot) != hashlib.md5(chart).hexdigest() for slot, (_, chart) in wanted.items())
            continue
        stand_in = B.song_info(db, number + OLDER) if number + OLDER in sources else None
        left = others(sources[number + OLDER], wanted) if stand_in else None
        if left is not None and len(left) < len(differ):
            now, today = dict(song), sources[number]
            sources[number], differ = sources[number + OLDER], left
            names = [C.SLOTS[slot] for slot in B.charts_of(sources[number]) if slot in C.SLOTS]
            song.update(entry=stand_in['entry'], levels=levels(song['levels'], stand_in['levels'], names))
            sources[number] = with_fourth(song, sources[number], now, today, folder) or sources[number]
            taken.append('%d %s' % (number, song['title']))
        if differ:
            sources[number] = with_charts(sources[number], number, {slot: wanted[slot][1] for slot in differ}, folder)
            names = sorted(C.SLOTS.get(slot, 'slot%d' % slot) for slot in differ)
            own_charts.append('%d %s (%s)' % (number, song['title'], ' '.join(names)))
    for what, which in ('older versions taken', taken), ('charts taken from the arcade', own_charts):
        if which:
            progress("SIRIUS's own charts, %s: %s" % (what, ', '.join(which)))
    if moved:
        progress("SIRIUS's own charts: %d more songs have the same notes, only timed better to their music since" % moved)
    return then
