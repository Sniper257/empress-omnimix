"""What SIRIUS's arcade added to the play screen's art (graph_data/sys/items, gameparts), as packs for the launcher's custom/catalog.txt:
its explosion, turntable and lane covers, which CUSTOMIZE offers after EMPRESS's (sirius_customize.py), and the light of held notes."""
import hashlib
from pathlib import Path

import explosion_packs as X
import lane_covers

FOLDER = 'items'
PACK = 62                                               # custom_art.h SIRIUS_ART_ID
TURN_KIND = 5                                           # custom_art.h TURNTABLE_KIND
EXPLOSION, TURNTABLE = 'EXP9', 9
COVER, COVERS, COVER_PACK = 'LANE%02d', (9, 10, 12, 22, 23, 27), 500        # those EMPRESS has other pictures for; SIRIUS_COVER_ID
HELD = 'EXP_17_LO_SIRO_PUSH', 'EXP_17_LO_AO_PUSH', 'EXP_17_LO_SCR_PUSH'
STAGE = 192, 192                                        # round a hit
NARROW, WIDE, FRAMES = (16, 20), (20, 20), 48           # the disc on both lane widths, and its turn
MARK = 'sirius_'


def drawn(animation):
    """(frames on black, the hit's place in them, ticks to a frame)."""
    import numpy as np
    from PIL import Image
    middle, frames = (STAGE[0] // 2, STAGE[1] // 2), []
    records = sorted(animation.records, key=lambda r: r.start)
    for r in records:
        out, (_, x, y, *_) = Image.new('RGB', STAGE), r.keys[0][0]
        image = r.what.image
        out.paste(image.convert('RGB'), (middle[0] + x - r.pivot[0], middle[1] + y - r.pivot[1]), image.getchannel('A'))
        frames.append(np.asarray(out))
    return frames, middle, animation.length // len(records)


def explosion(animation):
    frames, middle, ticks = drawn(animation)
    return X.container([[(X.trimmed(frames, middle), middle, ticks)]]), ticks * len(frames), middle


def held(animations):
    """Every second picture; the same three for both kinds of long notes, as the arcade had one."""
    import native_anim as N
    clips = [(X.trimmed(frames[::2], middle), middle, 2 * ticks) for frames, middle, ticks in map(drawn, animations)]
    native = N.Native(X.container([clips]))
    native.animations += native.animations
    return native.packed(), X.HOLD_TICKS, (0, 0)


def turning(arcade):
    return [arcade.image('TURN_%02d_%04d' % (TURNTABLE, n)) for n in range(FRAMES)]


def discs(pictures, size):
    """The turntable's pictures, with nothing around the disc."""
    from PIL import Image, ImageDraw
    round_ = Image.new('L', (size[0] * 8, size[1] * 8))
    ImageDraw.Draw(round_).ellipse((0, 0, size[0] * 8 - 1, size[1] * 8 - 1), fill=255)
    round_ = round_.resize(size, Image.LANCZOS)
    out = []
    for image in pictures:
        image = image.convert('RGB').resize(size, Image.LANCZOS).convert('RGBA')
        image.putalpha(round_)
        out.append(image)
    return out


def turntable(pictures):
    """Its sprites are the narrow disc's turn, then the wide one's."""
    import native_anim as N
    import numpy as np
    native = N.Native(X.container([[(X.trimmed([np.full((8, 8, 3), 255, np.uint8)], (4, 4)), (4, 4), 1)]]))     # for its form
    native.sprites = [N.Sprite(image) for size in (NARROW, WIDE) for image in discs(pictures, size)]
    native.animations = [N.Animation([N.Record(N.SPRITE, s, 0, n, n + 1, (0, 0), [[(n, 0, 0, 0)], [], [], []])
                                      for n, s in enumerate(native.sprites)], len(native.sprites))]
    return native.packed(), FRAMES, (0, 0)


def covers(pictures, megamix, first=COVER_PACK):
    """[(kind, pack, container)] of the pictures, numbered from `first`, for both lane widths; like EMPRESS's, the wide one is the narrow one made wider."""
    from PIL import Image
    bases = [(lane_covers.KIND[w], lane_covers.template(megamix, w), size) for w, (_, size) in lane_covers.TEMPLATES.items()]
    return [(kind, first + i, lane_covers.container(*base, image.convert('RGB').resize((size, lane_covers.HEIGHT), Image.LANCZOS)))
            for kind, base, size in bases for i, image in enumerate(pictures)]


def build(folder, megamix, progress=print):
    """The packs' lines beside those of others in the catalogue."""
    import sirius_menus as M
    source = M.sirius_graphics(folder)
    if not source or not (source / FOLDER / 'system.idx').is_file():
        return
    arcade, play = M.Arcade(source / FOLDER), M.Arcade(source / M.PLAY)
    catalogued(megamix, MARK, [
        (0, X.HOLD_ID, 'HELD NOTES', held([arcade.animations[name] for name in HELD])), (1, PACK, 'SIRIUS', explosion(arcade.animations[EXPLOSION])), (TURN_KIND, PACK, 'SIRIUS', turntable(turning(arcade))),
        *((kind, pack, 'SIRIUS %d' % (pack - COVER_PACK + 1), (data, 1, (0, 0))) for kind, pack, data in covers([play.image(COVER % n) for n in COVERS], megamix))])
    progress('SIRIUS\'s explosion, turntable, lane covers and light of held notes: made')


def catalogued(megamix, mark, made):
    """Packs [(kind, number, label, (container, ticks, middle))] as files that begin with `mark`, and their lines in the catalogue. The light
    of held notes is a PS2 game's: OMNIMIX has the newest arcade's (explosion_packs.build_holds) in every look."""
    from home_games import home_of
    out, lines = Path(megamix) / X.COMPILED, []
    if not home_of(megamix):
        made = [pack for pack in made if pack[:2] != (0, X.HOLD_ID)]
    out.mkdir(parents=True, exist_ok=True)
    for kind, pack, label, (data, ticks, (x, y)) in made:
        name = '%s%d_%d-%s.bin' % (mark, kind, pack, hashlib.sha256(data).hexdigest()[:12])
        (out / name).write_bytes(data)
        lines.append('%d %d %d %d %d %s%s %s' % (kind, pack, ticks, x, y, X.COMPILED, name, label))
    path = Path(megamix) / X.CATALOG
    old = path.read_text(encoding='utf-8').splitlines()[1:] if path.is_file() else []
    old = [l for l in old if l.strip() and X.COMPILED + mark not in l]
    taken = {tuple(l.split()[:2]) for l in old}
    lines = [l for l in lines if tuple(l.split()[:2]) not in taken]
    tmp = path.with_suffix('.tmp')
    tmp.write_text('MMCA1\n' + ''.join(l + '\n' for l in sorted(old + lines, key=lambda l: int(l.split()[0]))), encoding='utf-8', newline='\n')
    tmp.replace(path)
    kept = {l.split()[5].rsplit('/', 1)[1] for l in lines}
    for f in out.glob(mark + '*.bin'):
        if f.name not in kept:
            f.unlink()
