"""The credits of the SIRIUS arcade for SIRIUS PS2: its three animations and its music in the place of EMPRESS's staff roll
(container 1, sound file 53), which the runtime (tools/offdisc/credits.c) plays over the arcade's 3D star globe."""
import arcade_data
import select_music
import sirius_thanks
import spu_adpcm
from native_anim import SPRITE, Sprite

CONTAINER, SOUND = 1, 53
PLAYED = 4                                              # credits.c: the first of the three, then what is behind the globe; EMPRESS's own code draws 0, 2 and 3
LAYERS = 'BG', 'ENDING', 'UP'                           # back to front
LENGTH = 5400
SOFT = 'BG', 'BG_BREAK1', 'BG_BREAK2', 'BG_BREAK3', 'BLUEBALL', 'FLARE', 'KIRA', 'S_BREAK'
BEHIND = 'BG'                                           # the sprite under all of the arcade's, which would hide the globe
KONAMI = (396, 27), 137, 152, 170                       # the copyright's picture: its size, where the name's a and m start, where they end
YEAR = '2027', (38, 0, 90, 27), (38, 1)                 # what it says instead of the arcade's year, where that was, where this goes


def konmai(image, letters, name=KONAMI, year=YEAR):
    """The copyright line with the name as its players write it, and another year."""
    size, a, m, end = name
    out = image.copy()
    if image.size == size:
        letter = lambda first, last: image.crop((first, 0, last, image.height))
        out.paste(letter(m, end), (a, 0))
        out.paste(letter(m - 1, m), (a + end - m, 0))
        out.paste(letter(a, m - 1), (a + end - m + 1, 0))
        out.paste(0, year[1])
        out.paste(sirius_thanks.name(letters, year[0]), year[2])
    return out


def container(native, arcade, halved, globe=True):
    """EMPRESS's staff roll with the arcade's instead; halved: sirius_menus.py's, for soft pictures;
    globe: whether that will be behind it."""
    from PIL import Image
    if len(native.animations) <= PLAYED + len(LAYERS) + 1:
        raise ValueError('unknown staff roll')
    halved(arcade, *SOFT)
    arcade.sprites[BEHIND].alone = globe                # soft colours over the whole screen
    sirius_thanks.added(arcade, Sprite)
    line = next(r.what for r in arcade.animations[sirius_thanks.ROLL].records if arcade.named(r) == sirius_thanks.NEXT)
    line.image = konmai(line.image, sirius_thanks.Letters(arcade.image))
    for s in native.sprites:
        s.image = Image.new('RGBA', (1, 1))
    for a in native.animations:
        a.records = []
    sky = native.animations[PLAYED + len(LAYERS)]
    sky.length, sky.middle = LENGTH, (320, 240)
    for n, name in enumerate(LAYERS):
        shown = arcade.animations[name]
        if shown.length != LENGTH:
            raise ValueError('unknown credits')
        if globe:
            behind = lambda r: r.kind == SPRITE and arcade.named(r) == BEHIND and r.start == 0
            sky.records += [r for r in shown.records if behind(r)]
            shown.records = [r for r in shown.records if not behind(r)]
        native.animations[PLAYED + n] = shown
    return native.packed()


def music(path):
    """The arcade's .2dx as the stream the game plays."""
    _, sounds = arcade_data.read_2dx(path.read_bytes())
    rate, pcm = arcade_data.pcm(sounds[0]['wav'])
    return spu_adpcm.stream([pcm[0], pcm[-1]], rate, volume=select_music.volume(pcm))
