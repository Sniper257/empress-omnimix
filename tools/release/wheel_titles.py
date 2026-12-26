"""The song wheel titles of the installed arcade songs, drawn again when their font has changed.

A song converted by an earlier release keeps its title picture; here it is drawn from the arcade's song list by the
number in its song.txt ("arcade N"), in MEGAMIX and in the work folder's copy, which a later import compares. The next
cache step gives it its style's colour.
"""
import hashlib
import json
from pathlib import Path

import arcade_text as X
import text_native as T
import text_raster as R

RECORD = '.megamix/wheel-titles.json'   # {song folder: what its title was drawn from}
SPRITE = 'wheel.spr'


def arcade_number(song):
    """The arcade number of a song folder with a title of ours."""
    number, ours = None, False
    for line in song.read_text(encoding='utf-8', errors='replace').splitlines():
        f = line.split()
        if len(f) == 2 and f[0] == 'arcade' and f[1].isdigit():
            number = int(f[1])
        ours |= f == ['S', *X.LINES['wheel'], SPRITE]
    return number if ours else None


def redraw(megamix, work, songs, progress=print):
    """songs: the arcade song list (arcade_songdb.build)."""
    import arcade_batch as B
    megamix, work = Path(megamix), Path(work)
    size, role, reference, width, bold, xscale = X.SPRITES['wheel']
    source = X.base_containers(megamix).get(size)
    if not source:
        return 0
    record = megamix / RECORD
    try:
        drawn = json.loads(record.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        drawn = {}
    font = hashlib.sha256(B.FONT_PROFILE.read_bytes()).hexdigest()[:12]
    todo, kept = {}, {}
    for song in sorted((megamix / 'songs').glob('*/*/song.txt')):
        info = B.song_info(songs, arcade_number(song))
        if not info:
            continue
        name = song.parent.relative_to(megamix).as_posix()
        key = '%s %s' % (font, info['title'])
        if drawn.get(name) == key:
            kept[name] = key
        else:
            todo.setdefault(song.parent.parent.name, []).append((name, key, info))
    count = 0
    for style, members in todo.items():
        path = B.style_atlas(work, style, [i['texts'] for _, _, i in members], B.FONT_PROFILE)
        atlas, container = R.Atlas.load(path) if path else X.atlas(), T.Container(source)
        for name, key, info in members:
            title = info['texts']['title']
            if X.missing_glyphs(atlas, title, role):
                title = info['texts']['ascii_title']
            data = T.render_sprite(atlas, title, role, container, reference, width, bold, xscale)
            for folder in (megamix / name, work / name):
                if (folder / SPRITE).is_file():
                    tmp = folder / (SPRITE + '.tmp')
                    tmp.write_bytes(data)
                    tmp.replace(folder / SPRITE)
            kept[name] = key
            count += 1
            if count % 200 == 0:
                progress('song wheel titles: %d drawn' % count)
    if todo or kept != drawn:
        record.parent.mkdir(parents=True, exist_ok=True)
        tmp = record.with_suffix('.tmp')
        tmp.write_text(json.dumps(kept, ensure_ascii=False, indent=0, sort_keys=True), encoding='utf-8')
        tmp.replace(record)
    progress('song wheel titles: %d drawn in the new lettering' % count if count else 'song wheel titles: unchanged')
    return count
