"""SIRIUS as a PS2 game shows the levels of 2009: where a chart was rated anew since, the level it had in SIRIUS
(sirius-levels.txt). A chart that came later keeps today's level, and so does one whose notes were changed, unless SIRIUS's
own chart is played (sirius_charts.py)."""
from pathlib import Path

TABLE = Path(__file__).with_name('sirius-levels.txt')


def table(text=None):
    """{(song, chart): (level, whether its notes were changed later)}."""
    out = {}
    for line in (TABLE.read_text(encoding='utf-8') if text is None else text).splitlines():
        words = line.split('#')[0].split()
        if words:
            out[int(words[0]), words[1]] = int(words[2]), words[3:] == ['*']
    return out


def applied(songs, as_then=(), progress=print, levels=None):
    """Changes the levels of songs (arcade_batch.song_info); as_then: {song: the charts that are SIRIUS's own}."""
    levels, changed = table() if levels is None else levels, 0
    for song in songs:
        for name, now in song['levels'].items():
            level, other_notes = levels.get((song['id'], name), (0, False))
            if level and now and level != now and (not other_notes or name in dict(as_then).get(song['id'], ())):
                song['levels'] = dict(song['levels'], **{name: level})
                changed += 1
    if changed:
        progress("SIRIUS's levels of 2009: %d charts" % changed)
    return changed
