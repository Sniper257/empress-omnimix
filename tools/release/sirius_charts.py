"""SIRIUS as a PS2 game with the charts that the SIRIUS arcade had: where a song's have changed since, the omnimix's copy of
its older version ("(AC SIR)", "(AC DJT)": the song's number + 500) stands in, under the song's own number and title."""
from pathlib import Path

VERSION = 17
OLDER = 500


def folder(older):
    """sd_data of the SIRIUS arcade among the chosen older arcade folders, None without it."""
    from arcade_import import older_graphics
    from sirius_menus import SIRIUS
    for chosen in older:
        graphics = older_graphics(chosen)
        index = graphics / 'mselect' / 'system.idx' if graphics else None
        if index and index.is_file() and SIRIUS in index.read_bytes() and (graphics.parent.parent / 'sd_data').is_dir():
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


def restored(songs, sources, db, sounds, progress=print):
    """Changes songs (arcade_batch.song_info) and sources to the versions whose charts are the arcade's."""
    import arcade_batch as B
    import arcade_convert as C
    import arcade_data as A
    import hashlib
    taken, other = [], []
    for song in songs:
        number, file = song['id'], original(sounds, song['id'])
        if number // 1000 > VERSION or not file.is_file():
            continue
        try:
            data = file.read_bytes()
            wanted = {slot: hashlib.md5(data[at:at + size]).hexdigest() for slot, at, size in A.chart_directory(data)}
        except (A.FormatError, OSError):
            continue
        same = lambda source: sum((B.charts_of(source) or {}).get(slot) == chart for slot, chart in wanted.items())
        own, stand_in = same(sources[number]), B.song_info(db, number + OLDER) if number + OLDER in sources else None
        best = own
        if stand_in and own < len(wanted):
            best = same(sources[number + OLDER])
            if best > own:
                sources[number] = sources[number + OLDER]
                names = [C.SLOTS[slot] for slot in B.charts_of(sources[number]) if slot in C.SLOTS]
                song.update(entry=stand_in['entry'], levels=levels(song['levels'], stand_in['levels'], names))
                taken.append(song)
        if max(best, own) < len(wanted):
            other.append('%d %s (%d of %d charts)' % (number, song['title'], len(wanted) - max(best, own), len(wanted)))
    label = lambda s: '%d %s' % (s['id'], s['title'])
    progress('SIRIUS\'s own charts: %d songs in the version of the time%s' % (len(taken), ': ' + ', '.join(map(label, taken)) if taken else ''))
    if other:
        progress('SIRIUS\'s own charts: %d songs differ and this data has no older version of them: %s' % (len(other), ', '.join(other)))
