"""The credits of the SIRIUS arcade for SIRIUS PS2: its three animations and its music in the place of EMPRESS's staff roll
(container 1, sound file 53), which the runtime (tools/offdisc/credits.c) plays over the arcade's 3D star globe."""
import arcade_data
import select_music
import sirius_thanks
import spu_adpcm
from native_anim import SPRITE, Sprite

CONTAINER, SOUND = 1, 53
PLAYED = 4                                              # credits.c: the first of the three; EMPRESS's own code draws 0, 2 and 3
LAYERS = 'BG', 'ENDING', 'UP'                           # back to front
LENGTH = 5400
SOFT = 'BG', 'BG_BREAK1', 'BG_BREAK2', 'BG_BREAK3', 'BLUEBALL', 'FLARE', 'KIRA', 'S_BREAK'
SEEN_THROUGH = 'BG'                                     # the sprite that would hide the globe


def container(native, arcade, halved, globe=True):
    """EMPRESS's staff roll with the arcade's instead; halved: sirius_menus.py's, for soft pictures;
    globe: whether that will be behind it."""
    from PIL import Image
    if len(native.animations) <= PLAYED + len(LAYERS):
        raise ValueError('unknown staff roll')
    halved(arcade, *SOFT)
    sirius_thanks.added(arcade, Sprite)
    for s in native.sprites:
        s.image = Image.new('RGBA', (1, 1))
    for a in native.animations:
        a.records = []
    for n, name in enumerate(LAYERS):
        shown = arcade.animations[name]
        if shown.length != LENGTH:
            raise ValueError('unknown credits')
        if globe:
            shown.records = [r for r in shown.records if not (r.kind == SPRITE and arcade.named(r) == SEEN_THROUGH and r.start == 0)]
        native.animations[PLAYED + n] = shown
    return native.packed()


def music(path):
    """The arcade's .2dx as the stream the game plays."""
    _, sounds = arcade_data.read_2dx(path.read_bytes())
    rate, pcm = arcade_data.pcm(sounds[0]['wav'])
    return spu_adpcm.stream([pcm[0], pcm[-1]], rate, volume=select_music.volume(pcm))
