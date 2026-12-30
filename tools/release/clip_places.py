"""What the clips of the arcade's events leave to the program: told apart and given to the game's callbacks (lincle_stepup.py, lincle_kingdom.py)."""
from dataclasses import replace

import resort_screens as R


def told_apart(art, clip, names):
    """Pictures of a clip that are the same but stand for something else, by what they are in: {depth there: {name: new name}}.
    A card that is turned over is mirrored: a callback knows no turn."""
    from PIL import Image
    frames = art.clips.traced(clip)
    for frame in frames:
        for n, d in enumerate(frame):
            new = names.get(d.key[0][0], {}).get(d.name)
            if new:
                art.pictures.textures.setdefault(new, art.pictures.textures[d.name] if d.name else Image.new('RGBA', (16, 16), (255,) * 4))
                d = replace(d, name=new)
            if abs(d.turn) > 90 and d.name and d.name.startswith(('t_', 'y_')):
                d = replace(d, turn=0., zoom=(-d.zoom[0], -d.zoom[1]))
            frame[n] = d


def filled(art, callbacks):
    """What the program puts in, without the clip's light on it."""
    def change(animation):
        lit = {id(s) for key, s in art.pictures.made.items() if key[0] in callbacks and key[2]}
        animation.records = [r for r in animation.records if id(r.what) not in lit]
        return R.stand_in(art, animation, callbacks)
    return change
