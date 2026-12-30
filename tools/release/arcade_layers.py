"""A song's layer clips (graphic/<id>.ifs) laid over its movie the way the arcade schedules them (bm2dx.dll; see
the project note arcade-layer-clips.md):

- the movie plays from the song's start;
- slot 1 named `seq`: the .ifs animation `seq` is a timeline of frame labels counted from the song's start (plus
  music_data +0x7d4), each starting the clip of its name, in the version (a / b) for a good or a poor DJ level;
- the other clips of slots 1..8 answer key presses: when no clip plays and the wait is over, the next press starts a
  random one of those whose measure ranges hold the current measure, played once;
- a timed clip cuts a key press clip off; the end of either starts a wait of 60..179 frames at 60 fps;
- slot 0 plays on a BAD or POOR, so never here: the baked movie is a full-combo play, its key presses the notes
  of the song's busiest chart. The random choices are seeded by song id.

Clips are drawn with bemaniutils (vendored, public domain) and afp_blend's compiled compositing.
"""
import random
import struct
import sys
from bisect import bisect_right
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / 'vendor'))
import arcade_data as A  # noqa: E402

SLOTS_AT, SLOT_LEN, SLOT_COUNT = 0x6b4, 0x20, 9
IFS_NAME_AT, IFS_NAME_LEN = 0x7d8, 0x20
TIMELINE, TIMELINE_AT = 'seq', 0x7d4       # the timeline's slot 1 name, and its s32 shift in frames
CLIP_FPS, FPS = 60, 30
WAIT = (60, 180)                     # random.randrange: 60..179 frames
SIZE = (320, 240)                    # composited at this size, 4:3 like the movies
TALL = (304, 416)                    # the older arcades' movies and clips: the pane beside the lane


def clip_ranges(slot):
    """(clip name, [(first, last) measure]) of a slot name, which may end in _a_b or _a_b_c_d (`fine` = 999); without
    ranges the clip always plays."""
    parts, nums = slot.split('_'), []
    while len(parts) > 1 and (parts[-1].isdigit() or parts[-1] == 'fine'):
        nums.insert(0, 999 if parts[-1] == 'fine' else int(parts[-1]))
        parts.pop()
    return '_'.join(parts), list(zip(nums[0::2], nums[1::2]))


def clips_of(entry):
    """(whether the song has a timeline, [(key press clip, measure ranges)]) of slots 1..8."""
    slots = [entry[at:at + SLOT_LEN].split(b'\0')[0].decode('ascii', 'replace')
             for at in range(SLOTS_AT + SLOT_LEN, SLOTS_AT + SLOT_COUNT * SLOT_LEN, SLOT_LEN)]
    return slots[0] == TIMELINE, [clip_ranges(s) for s in slots if s and not s.startswith(TIMELINE)]


def layer_file(contents, entry, sid):
    """The song's layer .ifs (its own name at +0x7d8, else <id>.ifs) in data/graphic or a mod's graphic."""
    own = entry[IFS_NAME_AT:IFS_NAME_AT + IFS_NAME_LEN].split(b'\0')[0].decode('ascii', 'replace').strip()
    name = (own or '%05d' % sid) + '.ifs'
    for folder in sorted(Path(contents).glob('data_mods/*/graphic')) + [Path(contents) / 'data' / 'graphic']:
        if (folder / name).is_file():
            return folder / name
    return None


def play_of(one):
    """(note times, bar line times) in ms of the chart with the most notes in an arcade .1: the play's key presses
    and measures."""
    best = [], []
    for slot, off, size in A.chart_directory(one):
        notes, bars = [], set()
        for i in range(off, off + size, 8):
            t, kind = struct.unpack_from('<iB', one, i)
            if t == 0x7fffffff:
                break
            if kind in (0, 1):
                notes.append(t)
            elif kind == 12:
                bars.add(t)
        if len(notes) > len(best[0]):
            best = sorted(notes), sorted(bars)
    return best


def schedule(lengths, clips, timed, notes, bars, sid, end_ms):
    """[(start ms, clip)] over the song, a later one cutting off the one before: `timed` [(ms, clip)] as they come,
    and the key press `clips` [(clip, measure ranges)] between them. `lengths` are {clip: frames at CLIP_FPS}."""
    rng = random.Random(sid)
    timed, plan, ready = sorted(timed), [], 0.0

    def play(ms, clip):
        plan.append((ms, clip))
        return ms + (lengths[clip] + rng.randrange(*WAIT)) * 1000 / CLIP_FPS

    for note in [n for n in notes if n < end_ms] + [end_ms]:
        while timed and timed[0][0] <= note:
            ready = play(*timed.pop(0))
        if ready <= note < end_ms:
            measure = bisect_right(bars, note) - 1
            choice = [clip for clip, ranges in clips if not ranges or any(a <= measure <= b for a, b in ranges)]
            if choice:
                ready = play(note, rng.choice(choice))
    return plan


class Layers:
    """A layer .ifs loaded for drawing; frames(clip) are `size` RGBA arrays at FPS, the clip fitted and centred."""
    size = SIZE

    def __init__(self, path):
        import io
        import os
        from PIL import Image
        import afp_blend
        from bemani.format.afp import AFPRenderer, SWF, Shape
        from bemani.format.ifs import IFS
        afp_blend.install()
        ifs = IFS(Path(path).read_bytes(), decode_textures=True)
        self.r = AFPRenderer({}, {}, {})             # its defaults are shared by every renderer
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

    def timeline(self, shift):
        """[(start ms, clip)] of the timeline's labels, in the version for a good DJ level; the labels that only choose
        the version (djlv_, branch) have no clip."""
        labels = next((s.labels for s in self.r.swfs.values() if s.exported_name == TIMELINE), {})
        out = []
        for label, frame in labels.items():
            clip = next((label + v for v in ('a', '_1p') if label + v in self.names), None)
            if clip:
                out.append((max(frame + shift, 0) * 1000 / CLIP_FPS, clip))
        return out

    def frames(self, clip):
        from bemani.format.afp.types import Color, Matrix
        box = self.r.compute_path_location(clip)
        scale = min(self.size[0] / box.width, self.size[1] / box.height)
        w, h = round(box.width * scale), round(box.height * scale)
        x, y = (self.size[0] - w) // 2, (self.size[1] - h) // 2
        step = CLIP_FPS // FPS
        wanted = list(range(1, self.length(clip) + 1, step))
        for img in self.r.render_path(clip, background_color=Color(0.0, 0.0, 0.0, 0.0), only_frames=wanted,
                                      movie_transform=Matrix.affine(a=scale, b=0.0, c=0.0, d=scale, tx=0.0, ty=0.0)):
            canvas = np.zeros((self.size[1], self.size[0], 4), np.uint8)
            pic = np.asarray(img.convert('RGBA'))[:h, :w]   # the renderer may round a pixel short
            canvas[y:y + pic.shape[0], x:x + pic.shape[1]] = pic
            yield canvas


class OlderLayers(Layers):
    """The same of the Resort Anthem arcade (graph_data/sys/<song>.bin), drawn on the whole screen: what its movie's pane shows."""
    size = TALL
    SCREEN, LEFT = 640, 168

    def __init__(self, path):
        from older_frames import Txp2
        self.r = Txp2(Path(path).read_bytes()).r
        self.names = {swf.exported_name for swf in self.r.swfs.values()}

    def frames(self, clip):
        from bemani.format.afp.types import Color
        w, h = self.size
        left = self.LEFT if self.r.compute_path_location(clip).width == self.SCREEN else 0
        for img in self.r.render_path(clip, background_color=Color(0.0, 0.0, 0.0, 0.0), only_frames=list(range(1, self.length(clip) + 1, CLIP_FPS // FPS))):
            canvas = np.zeros((h, w, 4), np.uint8)
            pic = np.asarray(img.convert('RGBA'))[:h, left:left + w]
            canvas[:pic.shape[0], :pic.shape[1]] = pic
            yield canvas
