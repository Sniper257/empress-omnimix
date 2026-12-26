#!/usr/bin/env python3
"""What an arcade contents folder will add, for OMNIMIX Builder's launcher options, with preview pictures.

  py omnimix_preview.py CONTENTS OUT

Writes OUT/index.json: {"notes": [{"dir", "name", "png"}], "judge": [...], "styles": [{"dir", "name"}],
"voices": bool, "music": [[style folder, loop, name, its .sd9, has a decide jingle]] (select_music.loops), "bombs": [[customize id, name, png]]}, the note and judgement skins and note explosions
arcade_import.py makes (same folder names and names) and the style folders its songs go into. Each skin gets a
preview: notes on a lane strip, a P-GREAT and combo, or three moments of the explosion on the judgement line. One
whose .ifs file has not changed keeps its preview, so later runs only read the song lists.
"""
import argparse
import json
import re
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
if not (HERE / 'hold_sprites.py').is_file():          # the repo: tools/holds beside tools/release
    sys.path.append(str(HERE.parent / 'holds'))

import arcade_names  # noqa: E402

BACK = (16, 18, 24, 255)
LANE = (34, 38, 48, 255)


def opaque(img):
    box = img.getchannel('A').point(lambda a: 255 if a >= 128 else 0).getbbox()
    return img.crop(box) if box else img


def fit(img, width, height):
    s = min(width / img.width, height / img.height)
    return img.resize((max(1, round(img.width * s)), max(1, round(img.height * s))))


def note_preview(pngs):
    """Turntable plus seven keys, with a few notes falling."""
    from PIL import Image
    tex = {k: opaque(Image.open(pngs / (k + '.png')).convert('RGBA')) for k in ('notes_white', 'notes_black', 'notes_turn')}
    widths = [56] + [30, 26] * 3 + [30]
    out = Image.new('RGBA', (sum(widths) + len(widths) + 1, 150), BACK)
    rows = ((0, 18), (1, 30), (3, 48), (2, 70), (5, 84), (7, 100), (4, 118), (6, 34), (0, 96), (3, 128))
    x = 1
    lanes = []
    for i, w in enumerate(widths):
        out.paste(Image.new('RGBA', (w, out.height), LANE), (x, 0))
        lanes.append((x, w))
        x += w + 1
    for lane, y in rows:
        x, w = lanes[lane]
        kind = 'notes_turn' if lane == 0 else 'notes_white' if lane % 2 else 'notes_black'
        note = tex[kind].resize((w - 2, max(6, round(tex[kind].height * (w - 2) / tex[kind].width))))
        out.alpha_composite(note, (x + 1, y))
    return out


def judge_preview(pngs):
    """P-GREAT 1234 in the skin's blue, the way PLAY shows it."""
    from PIL import Image
    parts = [Image.open(pngs / ('judge_p_great_blue.png')).convert('RGBA')]
    parts += [Image.open(pngs / ('judge_combo_%sb.png' % d)).convert('RGBA') for d in '1234']
    parts = [opaque(p) for p in parts]
    height = 56
    parts = [p.resize((max(1, round(p.width * height / p.height)), height)) for p in parts]
    width = sum(p.width for p in parts) + 18 + 4 * 3
    out = Image.new('RGBA', (width + 24, height + 24), BACK)
    x = 12
    for i, p in enumerate(parts):
        out.alpha_composite(p, (x, 12))
        x += p.width + (18 if i == 0 else 4)
    return fit(out, 300, 90) if out.width > 300 else out


def skins(contents, out, option, skip, preview, progress):
    import hold_sprites as H
    import konami_tex
    found = []
    for f in H.arcade_files([contents], option + '*.ifs'):
        m = re.search(r'^%s(\d\d)\.ifs$' % option, f.name)
        if m and int(m.group(1)) not in skip:
            found.append((int(m.group(1)), f))
    rows, names = [], arcade_names.names(contents, option, [n for n, _ in found], 'Arcade %02d')
    for n, f in sorted(found):
        d = 'arcade%02d' % n
        png = out / (option + d[6:] + '.png')
        stamp = '%d %d' % (f.stat().st_size, f.stat().st_mtime_ns)
        stamp_file = png.with_suffix('.stamp')
        if not png.is_file() or not stamp_file.is_file() or stamp_file.read_text(encoding='utf-8') != stamp:
            with tempfile.TemporaryDirectory() as tmp:
                konami_tex.main([str(f), tmp])
                preview(Path(tmp)).save(png)
            stamp_file.write_text(stamp, encoding='utf-8')
        rows.append({'dir': d, 'name': names[n], 'png': png.name})
        progress()
    return rows


COVER_HEIGHT = 540                      # the builder's lane cover view, down its whole right side
BOMB_CELL = (102, 154)                # three side by side in the builder's 310 x 156 preview
BOMB_LINE = 70                        # the judgement line in a cell: room below for what falls


def bomb_preview(path):
    """Early, middle and late frames of expNN.ifs, each on a lane with the judgement line, centred on the hit."""
    from PIL import Image, ImageChops, ImageDraw
    import arcade_layers as L
    from bemani.format.afp.types import Color, Matrix
    layers = L.Layers(path)
    clip = Path(path).stem
    n = layers.length(clip)
    box = layers.r.compute_path_location(clip)
    scale = BOMB_CELL[0] * 1.6 / box.width          # the stage's middle 5/8 across a cell, as in the lane
    frames = [img.convert('RGB') for img in layers.r.render_path(
        clip, background_color=Color(0.0, 0.0, 0.0, 1.0), only_frames=[max(1, round(n * f)) for f in (0.15, 0.35, 0.65)],
        movie_transform=Matrix.affine(a=scale, b=0.0, c=0.0, d=scale, tx=0.0, ty=0.0))]
    cx, cy = box.width * scale / 2, box.height * scale / 2
    w, h = BOMB_CELL
    out = Image.new('RGB', (3 * w + 2, h), BACK[:3])
    for k, f in enumerate(frames):
        cell = Image.new('RGB', (w, h), LANE[:3])
        ImageDraw.Draw(cell).rectangle((0, BOMB_LINE - 1, w, BOMB_LINE + 1), fill=(200, 30, 30))
        art = f.crop((round(cx - w / 2), round(cy - BOMB_LINE), round(cx + w / 2), round(cy - BOMB_LINE + h)))
        out.paste(ImageChops.add(cell, art), (k * (w + 1), 0))           # additive, as the game blends it
    return out


def explosions(contents, out, progress):
    """[[customize id, name, png]] of the explosion packs explosion_packs.py makes."""
    rows, files = [], sorted((Path(contents) / 'data' / 'graphic').glob('exp[0-9][0-9].ifs'))
    names = arcade_names.names(contents, 'bombs', [int(f.stem[3:]) for f in files], 'Arcade %02d')
    for f in files:
        n = int(f.stem[3:])
        png = out / ('bomb%02d.png' % n)
        stamp = '%d %d' % (f.stat().st_size, f.stat().st_mtime_ns)
        stamp_file = png.with_suffix('.stamp')
        if not png.is_file() or not stamp_file.is_file() or stamp_file.read_text(encoding='utf-8') != stamp:
            try:
                bomb_preview(f).save(png)
                stamp_file.write_text(stamp, encoding='utf-8')
            except Exception as e:  # noqa: BLE001 - a picture the renderer cannot draw just goes without a preview
                png.unlink(missing_ok=True)
                print('%s: no preview (%s)' % (f.name, e), flush=True)
        rows.append([n + 1, names[n]]
                    + ([png.name] if png.is_file() else []))
        progress()
    return rows


def cover_preview(path):
    """The whole cover in its own proportions, at the builder's tall preview size."""
    import lane_covers as C
    from PIL import Image
    img = C.picture(path)
    w = round(COVER_HEIGHT * img.width / img.height)
    out = Image.new('RGBA', (w, COVER_HEIGHT), (0, 0, 0, 255))
    out.alpha_composite(img.resize((w, COVER_HEIGHT), Image.LANCZOS))
    return out.convert('RGB')


def covers(contents, out, progress):
    """[[cover id, name, png]] of the lane covers lane_covers.py makes."""
    import lane_covers as C
    rows, files = [], C.covers(contents)
    names = arcade_names.names(contents, 'covers', [n for n, _ in files], 'Lane cover %03d')
    for n, f in files:
        png = out / ('cover%03d.png' % n)
        stamp = '%d %d %d whole' % (f.stat().st_size, f.stat().st_mtime_ns, COVER_HEIGHT)
        stamp_file = png.with_suffix('.stamp')
        if not png.is_file() or not stamp_file.is_file() or stamp_file.read_text(encoding='utf-8') != stamp:
            try:
                cover_preview(f).save(png)
                stamp_file.write_text(stamp, encoding='utf-8')
            except Exception as e:  # noqa: BLE001 - a picture that cannot be read just goes without a preview
                png.unlink(missing_ok=True)
                print('%s: no preview (%s)' % (f.name, e), flush=True)
        rows.append([n + 1, names[n]] + ([png.name] if png.is_file() else []))
        progress()
    return rows


def beam_preview(path):
    """The held beams of a turntable, a white and a blue lane above the judgement line."""
    import lane_beams as B
    from PIL import Image
    held = [next(f for f in clip if f[2] <= 4 < f[3]) for clip in B.clips(path)[0]]
    out = Image.new('RGB', (246, 154), BACK[:3])
    x = (out.width - sum(round(part[1] * 1.5) + 2 for part in B.PARTS)) // 2
    for (art, x0, _, _), part in zip(held, B.PARTS):
        cell = Image.new('RGB', (part[1], B.HEIGHT))
        cell.paste(Image.fromarray(art), (x0, B.HEIGHT - art.shape[0]))
        cell = cell.resize((round(part[1] * 1.5), 150), Image.LANCZOS)
        out.paste(cell, (x, 0))
        out.paste((200, 30, 30), (x, cell.height, x + cell.width, cell.height + 3))
        x += cell.width + 2
    return out


def beams(contents, out, progress):
    """[[beam id, name, png]] of the lane beams lane_beams.py makes."""
    import lane_beams as B
    rows, files = [], B.beams(contents)
    names = arcade_names.names(contents, 'beams', [n for n, _ in files], 'Lane beam %02d')
    for n, f in files:
        progress()
        try:
            image = beam_preview(f)
        except Exception as e:  # noqa: BLE001 - lane_beams.py leaves a broken one out too
            print('%s: no preview (%s)' % (f.name, e), flush=True)
            continue
        png = out / ('beam%02d.png' % n)
        image.save(png)
        rows.append([n + 1, names[n], png.name])
    return rows


def styles(contents):
    """The style folders the import puts songs into, newest first as it lists them."""
    import arcade_batch as B
    import arcade_import
    import arcade_songdb as D
    lists = arcade_import.music_lists(contents)
    if not lists:
        return []
    db = D.build(lists)
    versions = set()
    for sid, source in B.find_sources(contents).items():
        info = B.song_info(db, sid)
        if info and info['version'] >= B.FIRST_STYLE and not B.placeholder(source):
            versions.add(info['version'])
    return [{'dir': B.style_of(v)[0], 'name': B.style_of(v)[1]} for v in sorted(versions, reverse=True)]


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('contents', type=Path)
    p.add_argument('out', type=Path)
    a = p.parse_args(argv)
    import hold_sprites as H
    import judge_skins
    import note_skins
    a.out.mkdir(parents=True, exist_ok=True)
    import lane_beams
    import lane_covers
    bombs = len(list((a.contents / 'data' / 'graphic').glob('exp[0-9][0-9].ifs')))
    total = (len(H.arcade_files([a.contents], 'notes*.ifs')) + len(H.arcade_files([a.contents], 'judge*.ifs')) + bombs
             + len(lane_covers.covers(a.contents)) + len(lane_beams.beams(a.contents)) + 1)
    done = [0]

    def step():
        done[0] += 1
        print('[%d/%d]' % (done[0], total), flush=True)
    index = {'notes': skins(a.contents, a.out, 'notes', note_skins.SKIP, note_preview, step),
             'judge': skins(a.contents, a.out, 'judge', set(), judge_preview, step)}
    index['styles'] = styles(a.contents)
    index['voices'] = any((a.contents / 'data' / 'sound' / 'system').glob('*/syssd_category_voice_*.sd9'))
    import select_music
    index['music'] = select_music.offered(a.contents)
    index['bombs'] = explosions(a.contents, a.out, step)
    index['covers'] = covers(a.contents, a.out, step)
    index['beams'] = beams(a.contents, a.out, step)
    print('[%d/%d]' % (total, total), flush=True)
    (a.out / 'index.json').write_text(json.dumps(index, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
    print('%d note skins, %d judgement skins, %d styles' % (len(index['notes']), len(index['judge']),
                                                           len(index['styles'])))


if __name__ == '__main__':
    main()
