"""A song's layer clips (graphic/<id>.ifs) laid over its movie the way the arcade schedules them (bm2dx.dll; see
the project note arcade-layer-clips.md):

- the movie plays from the song's start;
- when no clip plays and the wait is over, the next key press starts a random eligible clip of slots 1..8
  (music_data +0x6b4, 0x20 each), played once;
- each clip's end starts a wait of 60..179 frames at 60 fps;
- slot 0 plays on a BAD or POOR, so never here: the baked movie is a full-combo play, its key presses the notes
  of the song's busiest chart. The random choices are seeded by song id.

Clips are drawn with bemaniutils (vendored, public domain) and afp_blend's compiled compositing.
"""
import random
import re
import struct
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / 'vendor'))
import arcade_data as A  # noqa: E402

SLOTS_AT, SLOT_LEN, SLOT_COUNT = 0x6b4, 0x20, 9
IFS_NAME_AT, IFS_NAME_LEN = 0x7d8, 0x20
CLIP_FPS, FPS = 60, 30
WAIT = (60, 180)                     # random.randrange: 60..179 frames
SIZE = (320, 240)                    # composited at this size, 4:3 like the movies


def eligible(name, stage=1):
    """Clip name of a slot and whether it plays at this stage: a name may end in _a_b or _a_b_c_d stage ranges
    (`fine` = 999); without them it always does."""
    parts = name.split('_')
    nums = []
    while len(parts) > 1 and (parts[-1].isdigit() or parts[-1] == 'fine'):
        nums.insert(0, 999 if parts[-1] == 'fine' else int(parts[-1]))
        parts.pop()
    ranges = list(zip(nums[0::2], nums[1::2]))
    return '_'.join(parts), not ranges or any(a <= stage <= b for a, b in ranges)


def clips_of(entry):
    """Clip names of slots 1..8 that play at stage 1."""
    out = []
    for k in range(1, SLOT_COUNT):
        raw = entry[SLOTS_AT + k * SLOT_LEN:SLOTS_AT + (k + 1) * SLOT_LEN].split(b'\0')[0].decode('ascii', 'replace')
        if raw:
            name, plays = eligible(raw)
            if plays and name not in out:
                out.append(name)
    return out


def layer_file(contents, entry, sid):
    """The song's layer .ifs (its own name at +0x7d8, else <id>.ifs) in data/graphic or a mod's graphic."""
    own = entry[IFS_NAME_AT:IFS_NAME_AT + IFS_NAME_LEN].split(b'\0')[0].decode('ascii', 'replace').strip()
    name = (own or '%05d' % sid) + '.ifs'
    for folder in sorted(Path(contents).glob('data_mods/*/graphic')) + [Path(contents) / 'data' / 'graphic']:
        if (folder / name).is_file():
            return folder / name
    return None


def note_times(one):
    """Note times (ms) of the chart with the most notes in an arcade .1: the key presses of the play."""
    best = []
    for slot, off, size in A.chart_directory(one):
        times = []
        for i in range(off, off + size, 8):
            t, kind = struct.unpack_from('<iB', one, i)
            if t == 0x7fffffff:
                break
            if kind in (0, 1):
                times.append(t)
        if len(times) > len(best):
            best = times
    return sorted(best)


def schedule(clip_frames, notes, sid, end_ms):
    """[(start ms, clip)] over the song: each clip at the first note once the previous one and its wait are over."""
    rng = random.Random(sid)
    names = sorted(clip_frames)
    plan, ready, i = [], 0.0, 0
    while names:
        while i < len(notes) and notes[i] < ready:
            i += 1
        if i == len(notes) or notes[i] >= end_ms:
            break
        clip = rng.choice(names)
        plan.append((notes[i], clip))
        ready = notes[i] + clip_frames[clip] * 1000 / CLIP_FPS + rng.randrange(*WAIT) * 1000 / CLIP_FPS
    return plan


class Layers:
    """A layer .ifs loaded for drawing; frames(clip) are SIZE RGBA arrays at FPS, the clip fitted and centred."""

    def __init__(self, path):
        import io
        import os
        from PIL import Image
        import afp_blend
        from bemani.format.afp import AFPRenderer, SWF, Shape
        from bemani.format.ifs import IFS
        afp_blend.install()
        ifs = IFS(Path(path).read_bytes(), decode_textures=True)
        self.r = AFPRenderer()
        geo, tex, afp, bsi = ('geo' + os.sep, 'tex' + os.sep, 'afp' + os.sep, 'afp' + os.sep + 'bsi' + os.sep)
        for f in ifs.filenames:
            if f.startswith(geo):
                self.r.add_shape(f[len(geo):], Shape(f[len(geo):], ifs.read_file(f)))
            elif f.startswith(tex) and f.endswith('.png'):
                self.r.add_texture(f[len(tex):-4], Image.open(io.BytesIO(ifs.read_file(f))))
            elif f.startswith(afp) and bsi + f[len(afp):] in ifs.filenames:
                self.r.add_swf(f[len(afp):], SWF(f[len(afp):], ifs.read_file(f), ifs.read_file(bsi + f[len(afp):])))
        self.names = {swf.exported_name for swf in self.r.swfs.values()}

    def length(self, clip):
        """Frames of a clip at CLIP_FPS."""
        return next(len(s.frames) for s in self.r.swfs.values() if s.exported_name == clip)

    def frames(self, clip):
        from bemani.format.afp.types import Color, Matrix
        box = self.r.compute_path_location(clip)
        scale = min(SIZE[0] / box.width, SIZE[1] / box.height)
        w, h = round(box.width * scale), round(box.height * scale)
        x, y = (SIZE[0] - w) // 2, (SIZE[1] - h) // 2
        step = CLIP_FPS // FPS
        wanted = list(range(1, self.length(clip) + 1, step))
        for img in self.r.render_path(clip, background_color=Color(0.0, 0.0, 0.0, 0.0), only_frames=wanted,
                                      movie_transform=Matrix.affine(a=scale, b=0.0, c=0.0, d=scale, tx=0.0, ty=0.0)):
            canvas = np.zeros((SIZE[1], SIZE[0], 4), np.uint8)
            pic = np.asarray(img.convert('RGBA'))[:h, :w]   # the renderer may round a pixel short
            canvas[y:y + pic.shape[0], x:x + pic.shape[1]] = pic
            yield canvas


def song_layers(contents, entry, sid):
    """(Layers, clip names) for a song with layer clips whose .ifs is in the data, else None."""
    names = clips_of(entry)
    path = layer_file(contents, entry, sid) if names else None
    if path is None:
        return None
    layers = Layers(path)
    names = [n for n in names if n in layers.names and re.fullmatch(r'[\w.-]+', n)]
    return (layers, names) if names else None
