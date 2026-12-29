"""The titles, genres and artists of the installed arcade songs, drawn again when their lettering has changed.

A song converted by an earlier release keeps its title pictures; here they are drawn from the arcade's song list by the
number in its song.txt ("arcade N"), in MEGAMIX and in the work folder's copy, which a later import compares. The next
cache step gives it its style's colour.
"""
import hashlib
import json
from pathlib import Path

import arcade_font
import arcade_text as X
import text_raster as R

HERE = Path(__file__).resolve().parent
RECORD = '.megamix/wheel-titles.json'   # {song folder: what its titles were drawn from}
SPRITES = 'wheel', 'title', 'genre', 'artist'
DRAWING = 'text_raster.py', 'text_native.py'


def arcade_number(song):
    """The arcade number of a song folder with a title of ours."""
    number, ours = None, False
    for line in song.read_text(encoding='utf-8', errors='replace').splitlines():
        f = line.split()
        if len(f) == 2 and f[0] == 'arcade' and f[1].isdigit():
            number = int(f[1])
        ours |= f == ['S', *X.LINES['wheel'], 'wheel.spr']
    return number if ours else None


def redraw(contents, megamix, work, songs, progress=print, made=()):
    """songs: the arcade song list (arcade_songdb.build) of the contents folder; made: the numbers of those this run has
    just drawn."""
    import arcade_batch as B
    megamix, work = Path(megamix), Path(work)
    containers = X.base_containers(megamix)
    names = [n for n in SPRITES if X.SPRITES[n][0] in containers]
    if not names:
        return 0
    record = megamix / RECORD
    try:
        drawn = json.loads(record.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        drawn = {}
    font = hashlib.sha256(B.FONT_PROFILE.read_bytes() + repr([X.SPRITES[n] for n in names]).encode() + b''.join((HERE / f).read_bytes() for f in DRAWING)).hexdigest()[:12] + arcade_font.identity(contents)
    todo, kept = {}, {}
    for song in sorted((megamix / 'songs').glob('*/*/song.txt')):
        number = arcade_number(song)
        info = B.song_info(songs, number)
        if not info:
            continue
        name = song.parent.relative_to(megamix).as_posix()
        key = '%s %s' % (font, info['title'])
        before = drawn.get(name, '')
        if before == key or number in made:
            kept[name] = key
        else:
            todo.setdefault(song.parent.parent.name, []).append((name, key, info))
    count = 0
    atlases = B.style_atlases(work, {style: [i['texts'] for _, _, i in members] for style, members in todo.items()}, contents)
    for style, members in todo.items():
        path = atlases[style]
        atlas = R.Atlas.load(path) if path else X.atlas()
        for name, key, info in members:
            for sprite in names:
                text = info['texts'][sprite if sprite in info['texts'] else 'title']
                if X.missing_glyphs(atlas, text, X.SPRITES[sprite][1]):
                    if sprite in info['texts']:
                        continue                            # a letter only its first import had: as it was
                    text = info['texts']['ascii_title']
                data = X.sprite(atlas, sprite, text, containers)
                for path in (folder / name / (sprite + '.spr') for folder in (megamix, work)):
                    if path.is_file():
                        tmp = path.with_suffix('.tmp')
                        tmp.write_bytes(data)
                        tmp.replace(path)
            kept[name] = key
            count += 1
            if count % 200 == 0:
                progress('song titles: %d drawn' % count)
    if todo or kept != drawn:
        record.parent.mkdir(parents=True, exist_ok=True)
        tmp = record.with_suffix('.tmp')
        tmp.write_text(json.dumps(kept, ensure_ascii=False, indent=0, sort_keys=True), encoding='utf-8')
        tmp.replace(record)
    progress('song titles: %s (%s)' % ('%d drawn in the new lettering' % count if count else 'unchanged', arcade_font.described(contents)))
    return count
