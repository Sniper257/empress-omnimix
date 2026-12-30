"""The two linked rings of the Lincle arcade's logo as the PS2 icon of its PS2 game's save file, and the launcher in its look
(sirius_launcher.py): the logo of its title screen, and that screen darker behind the menus."""
import numpy as np

import sirius_icon as I
import sirius_launcher as S

RINGS = (68, 1), (-40, -1)                              # degrees: how each is turned on the screen; which of them is in front at the left
OUTER, INNER, DEEP, FLAT = 50., 39., 4., .36            # its radii, half its height, how narrow it is seen
SIDES = 28
EDGE = 4                                                # rows of the strip under a face: white
DUSK = (.42, .52, .62), (.20, .32, .42)                 # what is left of the title's light, at the top and at the foot


def band(turn, front):
    """(corners, places in the texture, normals) of a flat ring that leans, turned on the screen."""
    points, uv, normals = [], [], []
    lean, a = np.arccos(FLAT) * front, np.radians(turn)
    tilt = np.array(((1, 0, 0), (0, np.cos(lean), -np.sin(lean)), (0, np.sin(lean), np.cos(lean))))
    spin = np.array(((np.cos(a), -np.sin(a), 0), (np.sin(a), np.cos(a), 0), (0, 0, 1)))
    place = lambda v: spin @ tilt @ np.array(v, float)
    edge = lambda k, r, z: (r * np.cos(2 * np.pi * k / SIDES), r * np.sin(2 * np.pi * k / SIDES), z)
    low, high = 2, I.TEXTURE - I.STRIP - 2
    for k in range(SIDES):
        way = edge(k + .5, 1, 0)
        for (r, z), (q, w), normal, rows in (((INNER, -DEEP), (OUTER, -DEEP), (0, 0, -1), (low, high)), ((OUTER, DEEP), (INNER, DEEP), (0, 0, 1), (high, low)),
                                             ((OUTER, -DEEP), (OUTER, DEEP), way, (high + EDGE, high + I.STRIP)),
                                             ((INNER, DEEP), (INNER, -DEEP), (-way[0], -way[1], 0), (high + EDGE, high + I.STRIP))):
            corners = edge(k, r, z), edge(k, q, w), edge(k + 1, q, w), edge(k + 1, r, z)
            places = [(u, v) for u, v in ((2, rows[0]), (2, rows[1]), (20, rows[1]), (20, rows[0]))]
            for n in (0, 1, 2, 0, 2, 3):
                points.append(place(corners[n]))
                uv.append(places[n])
                normals.append(place(normal))
    return points, uv, normals


def texture(title):
    """Across a ring's face, from its inner edge out: the logo's orange between white edges; below it the white of its sides."""
    from PIL import Image
    ring = np.asarray(title.image('logo_circle1').convert('RGBA')).reshape(-1, 4)
    full = ring[(ring[:, 3] > 200) & (ring[:, 0] > 200) & (ring[:, 2] < 90)][:, :3].astype(float)
    dark, light = np.percentile(full, 10, 0), np.percentile(full, 90, 0)
    out = np.full((I.TEXTURE, I.TEXTURE, 3), 255.)
    rows = I.TEXTURE - I.STRIP
    across = np.linspace(0, 1, rows)[:, None, None]
    out[:rows] = light + (dark - light) * across
    out[:rows // 6] = 255
    return out.clip(0, 255).astype(np.uint8)


def icon(title):
    """The .ico file from the arcade's title screen (resort_screens.Art)."""
    parts = [band(*ring) for ring in RINGS]
    return I.packed(*(np.array(sum((list(part[n]) for part in parts), []), float) for n in range(3)), texture(title))


def picture(title, screen):
    """launcher.bin. screen: the arcade's title without its logo, 640 x 480."""
    from PIL import Image
    logo, mark = Image.new('RGBA', S.LOGO), title.image('logo')
    mark = mark.resize((S.LOGO[0], round(mark.height * S.LOGO[0] / mark.width)), Image.LANCZOS)
    logo.alpha_composite(mark, (0, (S.LOGO[1] - mark.height) // 2))
    down = np.linspace(0, 1, screen.height)[:, None, None]
    light = np.array(DUSK[0]) * (1 - down) + np.array(DUSK[1]) * down
    sky = Image.fromarray((np.asarray(screen.convert('RGB')) * light).astype(np.uint8)).resize(S.SKY, Image.LANCZOS)
    return b'MLK1' + S.ps2(logo) + S.ps2(sky)
