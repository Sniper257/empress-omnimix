#!/usr/bin/env python3
"""EMPRESS's song select with the pictures of the Resort Anthem arcade -> MEGAMIX/skins/menus/resort_anthem.

  py resort_menus.py RESORT_ANTHEM_FOLDER MEGAMIX

As sirius_menus.py, whose places for the difficulty panel and the score it keeps, so the runtime draws both alike. The
wheel follows the arcade's curve (select_badges.c). This arcade's animations are Flash's: a picture is drawn from them for
each part, the parts are set in motion here. Nothing of either game ships.
"""
import argparse
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import arcade_frame as F  # noqa: E402
import native_anim as N  # noqa: E402
import sirius_club  # noqa: E402
import resort_globe as globe  # noqa: E402
import resort_icon  # noqa: E402
import resort_launcher  # noqa: E402
import resort_ending as ending  # noqa: E402
import resort_play as play  # noqa: E402
import resort_screens as screens  # noqa: E402
import resort_select as select  # noqa: E402
import resort_sounds as sounds  # noqa: E402
import resort_story  # noqa: E402
import resort_story_play  # noqa: E402
import sirius_menus as M  # noqa: E402
from arcade_import import RESORT_FILES as FILES, resort_graphics  # noqa: E402
from native_anim import ANIMATION, CALLBACK, SPRITE, Animation, Sprite  # noqa: E402
from older_frames import Txp2  # noqa: E402
from sirius_menus import LAST, still  # noqa: E402

OUT = 'skins/menus/resort_anthem'
ORANGE = 36                                             # hue for EMPRESS's pinks
SKY = 'orange_waku', 'orange_waku_kado'
FRAME = ('ui_waku1', 'ui_waku2', 'ui_waku_line1', 'ui_waku_line2', 'ui_waku_line3', 'barcode', 'line_tex', 'title_music', 'title_select',
         'asterisk', 'music', 'select', 'information')
FLOWER = 'haibisukasu', 'black_maru1', 'black_maru2', 'black_maru3', 'black_maru4', 'line_blue', 'line_yelow', 'line_pink'
ARROW = 'yaij',
SMALL_ARROW = 'yaij_mini', 'decide_yaji_line', 'yaij_mini_line', 'yaij_mini_tex', 'next_stage', 'line_light'
LINES = ('decide_line01', 'decide_line02', 'decide_line03', 'decide_line', 'decide_maru01', 'decide_maru02', 'decide_maru03', 'decide_mini1',
         'decide_mini2', 'decide_genre', 'decide_title', 'decide_artist')
TOP, WAVES = 128, 388                                   # rows: the sunset's end; from here down the waves show
WINDOW = 68, 136, 600, 340                              # nothing of the frame is in there
HINT, HINT_FIRST = (M.HINT[0], M.HINT[1] + 1), (M.HINT_FIRST[0] + 25, M.HINT_FIRST[1] + 1)
FOOT = 0, WAVES, 640, 480
WAVE = 240                                              # frames for a wave to go by
TRACK = 590, 75


class Arcade:
    def __init__(self, folder):
        self.files = {f: Txp2((folder / f).read_bytes()) for f in FILES}

    def image(self, name, file='mlist.bin'):
        found = self.files[file].r.textures
        return found[name if name in found else '_' + name].convert('RGBA').copy()

    def drawn(self, clip, frame, names, file='mselect.bin', plain=True):
        """A frame of an animation with only these pictures in it; plain: and its shapes of one colour."""
        from PIL import Image
        from bemani.format.afp.types import Color
        import numpy as np
        r = self.files[file].r
        kept = dict(r.textures)
        fills = [(p, p.blend) for s in r.shapes.values() for p in s.draw_params if p.region is None and not plain]
        for p, _ in fills:
            p.blend = Color(0., 0., 0., 0.)
        r.textures.update({n: Image.new('RGBA', i.size) for n, i in kept.items() if n not in names})
        try:
            black, white = (np.asarray(next(iter(r.render_path(clip, background_color=Color(v, v, v, 1.), only_frames=[frame])))
                                       .convert('RGB')).astype(float) for v in (0., 1.))
        finally:
            r.textures.update(kept)
            for p, blend in fills:
                p.blend = blend
        alpha = 255 - (white - black).mean(2, keepdims=True)
        rgb = np.where(alpha > 0, black * 255 / np.maximum(alpha, 1), 0)
        return Image.fromarray(np.dstack([rgb, alpha]).clip(0, 255).astype(np.uint8))


def at(image, box, alone=False):
    """(sprite, x, y) of a part of a whole screen."""
    x, y, *_ = box
    sprite = Sprite(image.crop(box))
    sprite.alone = alone
    return sprite, x, y


def around(hole, whole):
    """What is left and right of a hole at the top of a rectangle, and under it."""
    (x, _, x1, y1), (left, top, right, bottom) = hole, whole
    return (left, top, x, y1), (x1, top, right, y1), (left, y1, right, bottom)


def inked(letters, shadow):
    """A hint for a bright ground. The game takes the shadow off what is there and adds the letters: (letters, shadow) for
    black letters, but for the coloured words, which keep their edge."""
    from PIL import Image, ImageFilter
    a = letters.convert('RGB')
    high, low = (Image.merge('RGB', a.split()).convert('HSV').getchannel(c) for c in 'VS')
    vivid = Image.composite(low.point(lambda v: 255 * (v > 60)), Image.new('L', a.size), high.point(lambda v: 255 * (v > 60)))
    near = vivid.filter(ImageFilter.MaxFilter(5))
    black = Image.new('RGBA', a.size, (0, 0, 0, 255))
    return Image.composite(letters, black, near), Image.composite(shadow, letters, near)


def orange(colours):
    return M.blue(colours, ORANGE)


def sliced(image, size, edge):
    """An image drawn out to a size, `edge` px at every side as they are."""
    from PIL import Image
    (w, h), (W, H), e = image.size, size, edge
    out = Image.new('RGBA', size)
    for x, tx, sw, dw in ((0, 0, e, e), (e, e, w - 2 * e, W - 2 * e), (w - e, W - e, e, e)):
        for y, ty, sh, dh in ((0, 0, e, e), (e, e, h - 2 * e, H - 2 * e), (h - e, H - e, e, e)):
            out.paste(image.crop((x, y, x + sw, y + sh)).resize((dw, dh), Image.BILINEAR), (tx, ty))
    return out


# the boxes in the pictures of the difficulties: in the bar, x (84 x 39 at y 19); lit, with a glow round them
BAR_BOXES = {'normal': 11, 'hyper': 101, 'another': 191, 'veasy': 11, 'easy': 101, 'hard': 191}
LIT_BOX = 26, 26, 110, 65
WORD = 2, 25, 44, 37                                    # the name in a box
PLATES = {56: 'normal', 55: 'hyper', 53: 'another', 52: 'veasy', 57: 'easy', 58: 'hard'}
PLATE = M.BOX, 54


def box(image, word=None, hue=None):
    """A difficulty's box, narrower and higher, its name under the level."""
    from PIL import Image
    name = image.crop(WORD)
    plain = image.copy()
    plain.paste(image.crop((60, WORD[1], 61, WORD[3])).resize((WORD[2] - WORD[0] + 4, WORD[3] - WORD[1])), (WORD[0], WORD[1]))
    out = sliced(plain, PLATE, 5)
    if hue is not None:
        out, name = M.hued(out, hue, 1.1), None
    name = word or name.crop(name.getbbox())
    out.alpha_composite(name, ((PLATE[0] - name.width) // 2, 39 if word is None else 38))
    return out


def lit(arcade, name):
    return arcade.image('diff_' + name).crop(LIT_BOX)


def dark(arcade, name):
    x = BAR_BOXES[name]
    return arcade.image('dif_bg_begin' if name in ('veasy', 'easy', 'hard') else 'dif_bg').crop((x, 19, x + 84, 58))


def panel(arcade, names):
    """The black bar with the boxes that are not chosen."""
    x = M.FIRST - M.PANEL[0]
    out = sliced(arcade.image('dif_bg').crop((0, 0, 200, 16)).resize((200, 62)), (x + M.PITCH * (len(names) - 1) + M.BOX + 9, 62), 8)
    for name in names:
        if name == 'leggendaria':
            out.alpha_composite(box(dark(arcade, 'another'), M.lettering('LEGGENDARIA', (255,) * 3, (60, 0, 80), .8), M.PURPLE), (x, 4))
        else:
            out.alpha_composite(box(dark(arcade, name)), (x, 4))
        x += M.PITCH
    return out


def waves(arcade, frame):
    """What moves under the menu and never stops: the sea over the foot of the frame."""
    sea = arcade.image('wave_bottom', 'mselect.bin')
    wide = Sprite(sea.crop((0, 0, sea.width, 100)).resize((sea.width // 2, 50)))
    out = []
    for y, speed, seen in ((WAVES + 6, 1, 45), (WAVES + 26, -1, 60)):
        for n in (0, 1):
            x = (n * sea.width if speed > 0 else (n - 1) * sea.width)
            r = still(wide, x, y, 0, WAVE, zoom=((0, 200, 200),), alpha=((0, seen | 100 - seen << 8),), blend=M.NORMAL)
            r.keys[0] = [(0, x, y, 0), (WAVE, x - speed * sea.width, y, 0)]
            out.append(r)
    foot, x, y = at(frame, FOOT)
    return out + [still(foot, x, y, 0, WAVE)]


def arrows(native):
    """EMPRESS's arrows beside the wheel, inside the window."""
    arrow = native.animations[M.ARROWS]
    arrow.records = [r.moved(0, 24 if r.keys[0][0][2] < 240 else -18) for r in arrow.records]


BUTTONS = 474, 21, 80                                   # OK and EXIT


def screen(native, parts, old, begin):
    """EMPRESS's main animation (old) with the arcade's parts, front to back."""
    out, wheel, panels = M.kept(native, old, BUTTONS, HINT, HINT_FIRST)
    out.append(still(parts['pill'], BUTTONS[0] - 20, BUTTONS[1] - 14, 16, zoom=((16, 100, 0), (28, 100, 100)), pivot=(0, 0)))
    if panels:
        middle, opened = M.PANEL[1] + 31, ((16, 100, 0), (30, 100, 100))
        out.append(still(M.PANEL_DRAW, M.FIRST + M.BOX // 2, middle, 16, zoom=opened, kind=CALLBACK))
        out.append(still(parts['bars'][begin], M.PANEL[0], middle, 16, zoom=opened, pivot=(0, 31)))
    out.append(still(parts['track'], *TRACK, 20, alpha=((20, 100 << 8), (34, 100))))
    out += wheel
    if panels:
        flower, x, y = parts['flower']
        w, h = (v // 2 for v in flower.image.size)
        out.append(still(flower, x + w, y + h, 14, pivot=(w, h), zoom=((14, 0, 0), (26, 110, 110), (32, 100, 100))))
    for (sprite, x, y), start, dx, dy in ((parts['head'], 0, 0, -140), *((p, 4, 640, 0) for p in parts['body']), (parts['palm'], 10, -240, 0)):
        r = still(sprite, x, y, start)
        r.keys[0] = [(start, x + dx, y + dy, 0), (start + 8, x + dx // 8, y + dy // 8, 0), (start + 16, x, y, 0)]
        out.append(r)
    return out + ([] if parts['island'] else [still(parts['foot'][0], *parts['foot'][1:]), M.backdrop(native)])


# After a song was chosen: the runtime's and the game's texts, x, y and when they come; the level's name is set right
TEXTS = (M.LOOK_TEXT, 68, 152, 40), (M.LOOK_TEXT + 1, 68, 188, 36), (M.LOOK_TEXT + 2, 68, 222, 44)
TEXT_PIVOTS = 7, 18, 9
LEVEL = 47, 300, 268


def chosen(native, arcade):
    """The arcade's white screen: the sunset's arrow rises, a black one after it."""
    from PIL import Image
    lines, big, small = (arcade.drawn('music_decide', 120, names, plain=False) for names in (LINES, ARROW, SMALL_ARROW))
    fade = lambda t, *rest: ((t, 100 << 8), (t + 10, 100), *rest)
    white = lambda t, end, *alpha: still(native.sprites[234], 320, 240, t, end, M.NORMAL, alpha, ((0, 8000, 6000),), pivot=(4, 4))
    out = [white(150, LAST, (150, 100 << 8), (172, 100))]
    for (kind, x, y, t), pivot in zip(TEXTS, TEXT_PIVOTS):
        r = still(kind, x, y, t, kind=CALLBACK, blend=M.NORMAL, alpha=fade(t), pivot=(0, pivot))
        r.keys[0] = [(t, x + 60, y, 0), (t + 12, x, y, 0)]
        out.append(r)
    out.append(still(LEVEL[0], *LEVEL[1:], 54, kind=CALLBACK, blend=M.NORMAL, alpha=fade(54)))
    for image, t, dx, dy in ((small, 34, -150, 200), (big, 8, 0, 420)):
        sprite, x, y = at(image, image.getbbox())
        w, h = sprite.image.size
        sprite.image = sprite.image.resize((w * 2 // 3, h * 2 // 3), Image.LANCZOS)     # they fill half the screen: a memory matter
        r = still(sprite, x, y, t, zoom=((t, 150, 150),))
        r.keys[0] = [(t, x + dx, y + dy, 0), (t + 10, x + dx // 6, y + dy // 6, 0), (t + 18, x, y, 0)]
        out.append(r)
    sprite, x, y = at(lines, lines.getbbox())
    return out + [still(sprite, x, y, 30, blend=M.NORMAL, alpha=fade(30)), white(0, LAST, (0, 100))]


def song_select(native, arcade, island):
    """Container 303."""
    from PIL import Image
    A, S = native.animations, native.sprites
    if len(S) != M.FIRST_NEW:
        raise ValueError('unknown container 303')
    frame = arcade.drawn('music_in_under', 330, SKY)
    frame.alpha_composite(arcade.drawn('music_in_under', 330, FRAME))
    palm = arcade.drawn('music_in_under', 330, ('yashinoki',))
    flower = arcade.drawn('diff_in', 150, FLOWER, 'mlist.bin')
    pill = sliced(arcade.image('dif_bg').crop((0, 0, 200, 16)).resize((200, 28)), (182, 28), 8)
    parts = dict(head=at(frame, (0, 0, 640, TOP), True), body=[at(frame, b) for b in around(WINDOW, (0, TOP, 640, WAVES))], palm=at(palm, palm.getbbox()),
                 flower=at(flower, flower.getbbox()), foot=at(frame, FOOT), track=Sprite(arcade.image('mselect_line', 'common.bin')), pill=Sprite(pill), island=island,
                 bars=[Sprite(panel(arcade, names)) for names in (('normal', 'hyper', 'another', 'leggendaria'), ('veasy', 'easy', 'hard'))])
    for n in (6, 7, 14, 15, 17):
        A[n].records = screen(native, parts, A[n].records, n == 15)
    M.own_places(native, lambda image: M.bluer(image, orange))
    arrows(native)
    A[30].records = A[31].records = chosen(native, arcade)
    for n in (12, 13):                                      # without EMPRESS's flash, zooms and fade over it
        A[n].records = A[n].records[-1:]

    for n, name in PLATES.items():
        S[n].image = box(lit(arcade, name))
    S[M.LEGGENDARIA].image = box(lit(arcade, 'another'), M.lettering('LEGGENDARIA', (0, 0, 0), (235, 200, 255), .8), M.PURPLE)
    S[M.DECIDE].image = M.centred(arcade.image('diff_icon').resize((36, 24), Image.LANCZOS), (80, 24))
    for n, name in ((185, 'bpm'), (167, 'bpm_kara')):
        S[n].image = arcade.image(name).resize(S[n].size, Image.LANCZOS)
    for n, name in ((40, 'player_absence'), (41, 'player_absence'), (42, 'player_dp_panel'), (43, 'player_dp_panel'),
                    (44, 'player01_panel'), (45, 'player02_panel')):
        plate = arcade.image(name, 'common.bin')
        out = Image.new('RGBA', S[n].size)
        out.paste(plate.crop((0, 0, 80, 18)), (2, 12))
        out.paste(plate.crop((80, 0, 81, 18)).resize((68, 18)), (82, 12))
        out.paste(plate.crop((80, 0, 176, 18)), (150, 12))
        S[n].image = out
    for level in ('%02d', '%02d_w', '%02d_w', '%02d_w', '%02d_w'):          # white, then as the chosen of each difficulty
        S.extend(Sprite(M.number(arcade.image('dif_black_' + level % k))) for k in range(1, 13))
    for n in (150, 152, 154):
        S[n].image, S[n + 1].image = inked(native.image(n), native.image(n + 1))
    M.only_used(native)
    if island:                                              # the runtime draws it with the 3D background
        A[M.UNDER].records, A[M.UNDER].length = waves(arcade, frame), WAVE


def score_window(native, arcade):
    """Container 302."""
    window = arcade.image('sco_data_w')
    window.putalpha(window.getchannel('A').point(lambda v: min(255, v * 5 // 4)))
    M.score_windows(native, window, *(arcade.image(n) for n in ('sco_data_font', 'dj_level', 'sco_data_djlv')))


# EMPRESS's folder bars, and the arcade's of that colour
FOLDERS = {22: '5key_ascr_clear', 23: 'noscore', 24: 'b_all', 25: 'b_alphabet', 26: 'b_difficulty', 27: 'b_djlevel', 28: 'b_version',
           29: '5key_ascr_clear', 30: 'clear', 31: 'b_alphabet', 32: 'eclear', 33: 'mybest', 34: 'mybest', 35: 'b_djlevel', 36: 'local_win',
           37: 'b_version', 38: 'b_version', 39: 'fcombo1', 40: 'fcombo2', 41: 'fcombo3', 42: 'hclear', 43: 'eclear', 44: 'dead', 45: 'noscore',
           46: 'nplay', 47: 'mybest', 48: 'nplay', 49: 'wvote', 50: 'wvote', 51: 'wvote', 52: 'wvote', 53: 'wvote', 54: 'hclear'}
CAP, PLAIN = 11, 262                                    # columns: a bar's left end, and one without lettering


def folder_bar(own, bar):
    """The arcade's bar with EMPRESS's lettering, whose folders it has not all."""
    import numpy as np
    from PIL import Image
    out = bar.resize(own.size)
    out.paste(out.crop((PLAIN, 0, PLAIN + 1, out.height)).resize((out.width - CAP, out.height)), (CAP, 0))
    pixels = np.asarray(own.convert('RGBA')).astype(int)
    lettering = np.abs(pixels - np.median(pixels[:, PLAIN - 16:PLAIN + 16], axis=1, keepdims=True)).max(2) > 8
    lettering[:, :CAP] = False
    out.paste(own, (0, 0), Image.fromarray(lettering))
    return out


# the clear lamps at a row's left end, whole and as the 1P and the 2P side's half. The launcher makes 6, 11 and 17 from the
# red ones, for LEGGENDARIA
LAMPS = {**{n: colour for n, colour in enumerate(('red', 'orange', 'blue', 'white', 'green'), 1)},
         **{first + n: colour + side for first, side in ((8, '_1p'), (14, '_2p')) for n, colour in ((0, 'red'), (1, 'orange'), (2, 'blue'), (5, 'green'))}}
LAMP_MIDDLE = 8, 14                                     # of the bar's slot, in a lamp's picture


def lamp(image, size, scale):
    """An arcade's lamp where EMPRESS's curved one was, as much lower as the bars."""
    from PIL import Image
    whole = Image.new('RGBA', (20, 36))
    whole.paste(image.point(lambda v: v if v > 8 else 0))   # added to the row, so black must be; the 1P side's are cut off below
    whole = whole.resize((20, round(36 * scale)), Image.BICUBIC)
    out = Image.new('RGBA', size, (0, 0, 0, 255))
    out.paste(whole, (LAMP_MIDDLE[0] - whole.width // 2, LAMP_MIDDLE[1] - whole.height // 2))
    return out


def rows(native, arcade):
    """The song wheel's and the folders' bars, their clear lamps, and the frame of the chosen one."""
    S = native.sprites
    native.lent = 0,                                    # the folders' names
    S[21].image = arcade.image('listb').resize(S[21].size)
    S[0].image = arcade.image('ca_waku').resize(S[0].size)
    recoloured, native.palettes = native.palettes, {}   # their lettering keeps its colours
    for n, name in FOLDERS.items():
        S[n].image = folder_bar(native.image(n), arcade.image('so_' + name))
    native.palettes = recoloured
    for n, name in LAMPS.items():
        S[n].image = lamp(arcade.image('clearlump_' + name), S[n].size, S[21].size[1] / arcade.image('listb').height)


def wheel(native, arcade):
    """Container 0: the rows, the chosen one's light, the marker on the track."""
    from PIL import Image
    S = native.sprites
    rows(native, arcade)
    S[55].image = Image.new('RGBA', S[55].size, (56, 40, 0, 255))
    S[64].image = arcade.image('mini_light', 'mselect.bin').resize((17, 22))


def remade(originals, recoloured, screen_, window, wheel_, arcade):
    """{container: bytes}, each changed by its function, EMPRESS's own pictures recoloured."""
    made = {}
    for number, change in ((303, screen_), (302, window), (0, wheel_)):
        container = N.Native(originals[number])
        for n in range(len(container.file.sizes)):
            container.palettes[n] = recoloured
        change(container, arcade)
        made[number] = container.packed()
    return made


def story(originals, data, ssp, megamix, progress):
    """{file: bytes}: STORY's screens, play screen and sounds."""
    read = lambda name: data / 'graph_data' / 'sys' / (name + '.bin')
    arts = lambda name, halved=(): screens.Art(read(name).read_bytes(), halved)
    arts.there = lambda name: read(name).is_file()
    told = resort_story.scripts(data)
    made = resort_story.made(originals[resort_story.MOULD], arts, data, told, N.Native(originals[resort_story.KEY_LINE[0]]).image(resort_story.KEY_LINE[1]), lambda step: progress('resort anthem menus: ' + step))
    made.update(resort_story_play.made(originals[resort_story_play.P.PLACE], arts))
    if ssp:
        made.update((name + '.snd', bank) for name, bank in sounds.story(ssp, megamix, [resort_story.effects(script) for script in told.values()]).items())
    return made


ROW_LIGHT = 255, 176, 40                                # of a song that was won: the orange of the arcade's chosen row


def build(folder, megamix, progress=print, home=False):
    """Whether the folder is Resort Anthem's. home: also the screens of its PS2 game (resort_screens.py)."""
    source = resort_graphics(folder)
    if not source:
        return False

    def make(originals, island):
        made = remade(originals, orange, lambda c, a: song_select(c, a, island), score_window, wheel, Arcade(source))
        if home:
            made[M.PS2 % 303] = made[303]               # the launcher offers the PS2 game when this is there
            made.update(screens.made(originals, source, progress))
            made[M.UNLOCKED] = M.style_logos.packed([M.glowing(M.T.Container(made[0]).sprite(M.ROW), ROW_LIGHT)])
            try:
                art = screens.Art((source / 'title.bin').read_bytes())
                made.update({M.SAVE_ICON: resort_icon.icon(art), M.LAUNCHER: resort_launcher.picture(art)})
            except M.FAILURES as e:
                progress('resort anthem menus: without the save file\'s icon and the START page (%s)' % (str(e) or type(e).__name__))
            try:
                made[M.PS2 % globe.CONTAINER] = globe.container(originals[globe.CONTAINER], source.parent / globe.FOLDER)
            except M.FAILURES as e:
                progress("resort anthem menus: mode select without the 3D background (%s)" % (str(e) or type(e).__name__))
            try:
                made.update(('%s.snd' % n, data) for n, data in (sounds.made(ssp, megamix) if ssp else {}).items())
            except M.FAILURES as e:
                progress("resort anthem menus: EMPRESS's sounds (%s)" % (str(e) or type(e).__name__))
            try:
                made.update(story(originals, data, ssp, megamix, progress))
            except M.FAILURES as e:
                progress('resort anthem menus: without STORY (%s)' % (str(e) or type(e).__name__))
            try:
                made.update(M.evened({M.PS2 % 303: made[M.PS2 % 303], **select.others(originals[303], screens.arts_of(source))}))
            except M.FAILURES as e:
                progress('resort anthem menus: song select of the EXTRA STAGE and of STORY (%s)' % (str(e) or type(e).__name__))
        return made
    data = source.parent.parent
    island, ssp = source.parent / sirius_club.ISLAND, sounds.find(data) if home else None
    files = [source / f for f in FILES] + [source / (name + '.bin') for name in screens.FILES * home] + ([ssp, ssp.with_name('sys_ending.2dx')] if ssp else [])
    if home:
        files += resort_story.files(data) + [source / (name + '.bin') for name in resort_story_play.FILES]
    scripts = (__file__, F.__file__)
    if home:
        scripts += (*sorted(HERE.glob('resort_*.py')), *(m.__file__ for m in (screens.afp_native, sirius_club, globe.G, sounds.older_sounds, sounds.select_music, sounds.sirius_ending, sounds.keysound_bank, resort_icon.S, resort_launcher.S, resort_story.sirius_party, resort_story_play.P)))
    M.converted('resort anthem', megamix, OUT, [*(f for f in files if f.is_file()), *M.inside(island), *(M.inside(source.parent / globe.FOLDER) if home else ())], scripts,
                {sirius_club.CONTAINER: lambda: sirius_club.model(island)}, make, progress, (*screens.BUILD, *play.BUILD, *ending.BUILD, globe.CONTAINER, resort_story.MOULD, resort_story.KEY_LINE[0], resort_story_play.P.PLACE) * home, b'home' * home)
    return True


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('arcade', type=Path)
    p.add_argument('megamix', type=Path)
    a = p.parse_args(argv)
    if not build(a.arcade, a.megamix):
        sys.exit('no Resort Anthem song select in %s' % a.arcade)


if __name__ == '__main__':
    main()
