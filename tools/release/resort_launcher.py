"""The launcher in Resort Anthem's look, as sirius_launcher.py makes SIRIUS's: the logo of the arcade's title screen, and that screen's
palms before the sea as dusk, dark enough for the menus' words."""
import numpy as np

import sirius_launcher as S

SCENE = ('title_bg', 0, 0), ('title_grd1', 0, 0), ('yashi1', -55, -34), ('yashi2', 455, 217)     # where its clip logo_taiki has them, in 640 x 480
DUSK = (.30, .24, .36), (.46, .31, .30)                 # what is left of its light, at the top and at the sea


def logo(title):
    from PIL import Image
    out, mark = Image.new('RGBA', S.LOGO), title.image('rogo')
    mark = mark.resize((S.LOGO[0], round(mark.height * S.LOGO[0] / mark.width)), Image.LANCZOS)
    out.alpha_composite(mark, (0, (S.LOGO[1] - mark.height) // 2))
    return out


def sky(title):
    from PIL import Image
    out = Image.new('RGBA', (640, 480), (0, 0, 0, 255))
    for name, x, y in SCENE:
        layer = Image.new('RGBA', out.size)
        layer.paste(title.image(name), (x, y))
        out.alpha_composite(layer)
    down = np.linspace(0, 1, out.height)[:, None, None]
    light = np.array(DUSK[0]) * (1 - down) + np.array(DUSK[1]) * down
    return Image.fromarray((np.asarray(out.convert('RGB')) * light).astype(np.uint8)).resize(S.SKY, Image.LANCZOS)


def picture(title):
    return b'MLK1' + S.ps2(logo(title)) + S.ps2(sky(title))
