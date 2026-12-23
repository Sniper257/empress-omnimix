"""Song pack titles that are wrong on their own disc, drawn again from text in the installed folder.

HAPPY SKY gives the long mix of Scripted Connection the wheel title of all four mixes and the big title of the H mix.
The pack stays as released (another revision would need its import again): the files change in place before the wheel
titles are coloured, and accepted() lets the pack's checks take them."""
import hashlib
import json
from pathlib import Path

import title_colours

RECORD = '.megamix/title-fixes.json'   # {file: [released SHA256, drawn SHA256]}
LONG_MIX = 'Scripted Connection⇒ long mix'
TITLES = {
    'songs/happy_sky/happysky_38/t12a_b8.spr': ('happysky', 'wheel', LONG_MIX),
    'songs/happy_sky/happysky_38/t12b_b0.spr': ('happysky', 'title', LONG_MIX),
}

_record = {}


def load(root):
    global _record
    try:
        _record = json.loads((Path(root) / RECORD).read_text(encoding='utf-8'))
    except (OSError, ValueError):
        _record = {}


def accepted(name, row):
    """The SHA256s of a file recorded as row once drawn again, plain and coloured."""
    pair = _record.get(name)
    if not pair or pair[0] != row['sha256']:
        return ()
    return (pair[1],) + title_colours.accepted(name, {'sha256': pair[1]})


def draw(root, sprite, text):
    import arcade_text
    import text_native
    size, role, reference, width, bold, xscale = arcade_text.SPRITES[sprite]
    containers = arcade_text.base_containers(root)
    if size not in containers:
        return None
    return text_native.render_sprite(arcade_text.atlas(), text, role, text_native.Container(containers[size]),
                                     reference, width, bold, xscale)


def apply(root, progress=print):
    """Draw the titles of the installed packs; a file that is neither the released nor the drawn one is left alone."""
    root = Path(root)
    try:
        packages = json.loads((root / '.megamix/installed.json').read_text(encoding='utf-8'))['packages']
    except FileNotFoundError:
        return 0
    title_colours.load(root)
    load(root)
    done = 0
    for name, (source, sprite, text) in TITLES.items():
        row = packages.get(source, {}).get('files', {}).get(name)
        path = root / name
        if not row or not path.is_file():
            continue
        now = hashlib.sha256(path.read_bytes()).hexdigest()
        if now in accepted(name, row) or now not in (row['sha256'],) + title_colours.accepted(name, row):
            continue
        data = draw(root, sprite, text)
        if data is None:
            continue
        _record[name] = [row['sha256'], hashlib.sha256(data).hexdigest()]
        title_colours.write(root / RECORD, (json.dumps(_record, indent=1, sort_keys=True) + '\n').encode('utf-8'))
        title_colours.write(path, data)
        done += 1
    if done:
        progress('Song titles: %d drawn again' % done)
    return done
