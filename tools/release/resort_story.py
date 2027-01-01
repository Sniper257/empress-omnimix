"""STORY of Resort Anthem's PS2 game (offdisc/story_screens.c): the choice of a level and a stage, the puzzle after a game, and
the 36 stories told before and after the stages, all from the arcade's own files. A story is a script of its program's
commands (data/script/st_c<chapter>_<stage>_start|end.bsd); it goes into its container behind the animations it calls, in the
short form that story_screens.c reads, and its text as letters of the arcade's font."""
import struct
from dataclasses import replace

import afp_native
import native_anim as N
import sirius_menus as M
import sirius_party
import resort_sounds as sounds
from native_anim import CALLBACK, SPRITE, Animation, Record, Sprite

LEVELS, CHAPTERS, STAGES = 5, 3, 6
STORIES = [(c, s, when) for when in ('start', 'end') for c in range(1, CHAPTERS + 1) for s in range(1, STAGES + 1)]
FILE = 'party%d.if'                                     # the choice, the puzzles, then the stories
MENU, PUZZLE = 'story_select', 'story_result'
FONT, FACE, SIZE, OUTLINE = 'font/0000.bin', 2, 19, (76, 66, 86)     # DFGMaruGothic-Md; a letter's edge
COMMENT_SIZE = 18
MOULD = sirius_party.MOULD
TUNES = {'syssd_bgm_party_event_%02d' % n: n + (n > 5) for n in range(1, 12)}      # resort_sounds.STREAMS: the result's is the sixth

# Characters in swimwear or as little: shown to the shoulders. Rows of their picture that stay, and in how many more they fade
BUST = 'st_chara_iroha3_boby', 'st_chara_lilina3_boby', 'st_chara_xia3_l_tig_body', 'st_chara_tsugaru4_boby1', 'st_chara_tsugaru4_boby2'
BUST_FADE = {**{name: (0, 24) for name in BUST}, 'stage_chara_1': (84, 30), 'stage_chara_2': (84, 30), 'chara_c1': (112, 34), 'chara_c2': (112, 34), 'chara_c3': (112, 34)}
BEACH = {'result_l2_c1': ('st_bg06', 'st_bg06_a'), 'result_l4_c1': ('st_bg12', 'st_bg12_c')}    # puzzle pictures left out for it: a beach without anyone, and a bay


def text(raw):
    return raw.split(b'\0')[0].decode('cp932')


# The commands of the arcade's program (its classes CScriptCommand...): 0x308 bytes each, their step, their number, three arguments
LOAD, PLAY, STOP, STRING, STRING_OFF, EFFECT, EFFECT_OFF, MUSIC, MUSIC_OFF, FADE_IN, FADE_OUT, WAIT, NEXT, NO_SKIP, END = range(15)
COMMAND, ARGUMENT = 0x308, 0x100
LINES, UNCOVERED, CLIP = 3, 50, 59                      # of text; frames that a line, and a clip of 60, takes
STEP_NEXT, STEP_HELD, STEP_END = 1, 2, 4                # what a step has beside its commands
T_PLAY, T_STOP, T_TEXT, T_EFFECT, T_MUSIC, T_QUIET, T_FADE = range(1, 8)
MAGIC, BLANK, NONE = 0x5453, 0x3ff, 0xffff              # a script's first word; a letter without a picture; no name
GROUND, PEOPLE, FRAME, WINDOW = range(4)                # an animation's layer
LAYERS = {'window': WINDOW, 'frame': FRAME, 'chara': PEOPLE}


class Script:
    """The steps: [(commands, [(clip played)], ...)]."""
    def __init__(self, data):
        if len(data) % COMMAND:
            raise ValueError('unknown story script')
        self.steps = []
        for at in range(0, len(data), COMMAND):
            step, number = struct.unpack_from('<2i', data, at)
            arguments = [data[at + 8 + ARGUMENT * n:at + 8 + ARGUMENT * (n + 1)] for n in range(3)]
            if not 0 <= step <= len(self.steps) or not 0 <= number <= END:
                raise ValueError('unknown story script')
            if step == len(self.steps):
                self.steps.append([])
            self.steps[step].append((number, text(arguments[0]), struct.unpack_from('<i', arguments[1])[0], text(arguments[2])))
        if not any(number == END for number, *_ in self.steps[-1]):
            raise ValueError('unknown story script')

    def all(self, number):
        """The first arguments of these commands, each once, in their order."""
        return list(dict.fromkeys(name for step in self.steps for n, name, *_ in step if n == number))

    def speakers(self):
        return list(dict.fromkeys(name for step in self.steps for n, *_, name in step if n == STRING and name))

    def letters(self):
        return sorted({c for step in self.steps for n, line, *_ in step if n == STRING for c in line} - {' ', '\u3000'})


def finished(step):
    """The frame in which all commands of a step have come to their end (its program's 1007e080 and the like)."""
    lines = sum(1 for number, line, place, _ in step if number == STRING and line and 0 <= place < LINES)
    ends = [(UNCOVERED + 1) * lines + UNCOVERED if lines else 0]
    ends += [CLIP for number, *_ in step if number == PLAY]
    ends += [frames for number, _, frames, _ in step if number in (FADE_IN, FADE_OUT, WAIT)]
    return max(ends)


class Layers:
    """What is playing, as the arcade's program keeps it (1007e3a0): a name also stands for the first layer that only begins
    with it. Scripts stop some so."""
    def __init__(self):
        self.on = [None] * 20

    def found(self, name):
        return next((n for n, playing in enumerate(self.on) if playing and playing.startswith(name)), None)

    def play(self, name):
        """Whether it begins."""
        if self.found(name) is not None or None not in self.on:
            return False
        self.on[self.on.index(None)] = name
        return True

    def stop(self, name):
        """Which one ends."""
        n = self.found(name)
        if n is None:
            return None
        name, self.on[n] = self.on[n], None
        return name


class Letters:
    """The arcade's font, its letters in white with a dark edge."""
    def __init__(self, folder, size=SIZE):
        from PIL import ImageFont
        self.font = ImageFont.truetype(str(folder / FONT), size, index=FACE)
        self.size = size

    def width(self, letter):
        return round(self.font.getlength(letter))

    def drawn(self, line):
        """A letter or a line: two pixels more on each side."""
        from PIL import Image, ImageDraw, ImageFilter
        shape = Image.new('L', (max(1, round(self.font.getlength(line))) + 6, self.size + 8))
        x = 2
        for letter in line:
            ImageDraw.Draw(shape).text((x, 2), letter, font=self.font, fill=255)
            x += self.width(letter)
        edge = shape.filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.MaxFilter(3))
        out = Image.new('RGBA', shape.size, (*OUTLINE, 0))
        out.putalpha(edge)
        white = Image.new('RGBA', shape.size, (255, 255, 255, 0))
        white.putalpha(shape)
        out.alpha_composite(white)
        return out


def compiled(script, clips, names, letters, width, effects, music):
    """The script as story_screens.c reads it. clips, names: {name: animation}; letters: {letter: sprite}; effects: {name:
    sound of the bank}; music: {name: number}."""
    steps, words, layers = [], [], Layers()
    for step in script.steps:
        body, flags, speaker = [], 0, next((name for n, *_, name in step if n == STRING and name), None)
        for number, name, value, _ in step:
            if number == PLAY and name in clips:
                body += [T_PLAY, clips[name]] * layers.play(name)
            elif number == STOP:
                ended = layers.stop(name)
                body += [T_STOP, clips[ended]] if ended else []
            elif number == STRING and name and 0 <= value < LINES:      # the arcade has no room for a fourth either
                body += [T_TEXT, value, len(name), *(letters.get(c, BLANK) | width(c) << 10 for c in name)]
            elif number == EFFECT and name in effects:
                body += [T_EFFECT, effects[name]]
            elif number == MUSIC and name in music:
                body += [T_MUSIC, music[name]]
            elif number == MUSIC_OFF:
                body += [T_QUIET]
            elif number in (FADE_IN, FADE_OUT):
                body += [T_FADE, (name == 'white') * 2 + (number == FADE_OUT), value]
            flags |= {NEXT: STEP_NEXT, NO_SKIP: STEP_HELD, END: STEP_END}.get(number, 0)
        steps.append(len(words))
        words += [finished(step), flags, names.get(speaker, NONE), *body, 0]
    head = [MAGIC, len(steps)]
    at = len(head) + len(steps)
    words = head + [at + s for s in steps] + words
    return struct.pack('<%dH' % len(words), *words)


def faded(image, top, rows):
    """A picture down to some row, from which it fades."""
    from PIL import Image, ImageChops
    image = image.convert('RGBA')
    shade = Image.new('L', image.size)
    shade.paste(255, (0, 0, image.width, top))
    for n in range(rows):
        shade.paste(255 - 255 * n // rows, (0, top + n, image.width, top + n + 1))
    image.putalpha(ImageChops.multiply(image.getchannel('A'), shade))
    return image


def shown_to_the_shoulders(art):
    for name, how in BUST_FADE.items():
        if name in art.pictures.textures:
            art.pictures.textures[name] = faded(art.pictures.textures[name], *how)
    return art


def joined(sprites, fixed):
    """The sprites in an order in which they and the fixed ones before them take no more sheets than a container can have. A
    sheet has its own colours: only the smallest go together, as few as need be."""
    groups, own = [group for *_, group in N.sheets_for([*fixed, *sirius_party.gathered(sprites, N)])], {id(s) for s in fixed}
    first, groups = ([g for g in groups if (id(g[0]) in own) == k] for k in (True, False))
    area = lambda group: sum(s.image.width * s.image.height for s in group)
    order = lambda: [s for group in (*first, *groups) for s in group]

    def pair():
        groups.sort(key=area)
        for n, b in enumerate(groups):
            for a in groups[:n]:
                if area(a + b) <= N.SHEET[0] * N.SHEET[1] and len(N.sheets_for([replace(s, alone=False) for s in a + b])) == 1:
                    return a, b
        raise ValueError('too many sheets')
    while len(N.sheets_for(order())) > sirius_party.SHEETS:
        a, b = pair()
        for s in a + b:
            s.alone = False
        groups = [g for g in groups if g is not a and g is not b] + [a + b]
    return [s for s in order() if id(s) not in own]


def container(mould, animations, fixed=(), more=b''):
    """fixed: sprites with numbers of their own, from 0; more: what comes behind the animations' table."""
    native = N.Native(mould)
    native.sprites, native.animations, native.more = list(fixed), animations, more
    shown = native.used() - {id(s) for s in fixed}
    seen, left, rest = set(), list(animations), []
    while left:                                         # in the order in which they are shown: one's faces are together
        a = left.pop(0)
        if id(a) in seen:
            continue
        seen.add(id(a))
        for r in a.records:
            if r.kind == N.ANIMATION:
                left.append(r.what)
            elif r.kind == SPRITE and id(r.what) in shown:
                shown.discard(id(r.what))
                rest.append(r.what)
    native.sprites += joined(rest, fixed)
    data = native.packed()
    if data[2] > sirius_party.SHEETS:
        raise ValueError('too many sheets')
    return data


def full(colour):
    """The whole screen in one colour, for a fade."""
    from PIL import Image
    return Animation([M.still(Sprite(Image.new('RGBA', (8, 8), (*colour, 255))), 320, 240, 0, 60, M.NORMAL, ((0, 100),), ((0, 8100, 6100),), pivot=(4, 4))], 60)


def file_of(clip):
    parts = clip.split('_')
    return '_'.join(parts[:3 if parts[1] == 'chara' else 2])


def effects(script):
    """The names of a script's effects: the sounds of its bank, from 1 on."""
    return [name for name in script.all(EFFECT) if name.removeprefix(sounds.STORY_EFFECT) in sounds.STORY_EFFECTS]


class Shelf:
    """The arcade's files of the story before and of this one, as their characters come again. None for one that is not there."""
    def __init__(self, arts):
        self.arts, self.now, self.before = arts, {}, {}

    def turn(self):
        self.now, self.before = {}, self.now

    def __call__(self, file):
        if file not in self.now:
            self.now[file] = self.before.get(file) or (shown_to_the_shoulders(self.arts(file)) if self.arts.there(file) else None)
        return self.now[file]


def story(mould, known, folder, script):
    """A story's container: its letters are sprites 0.., its animations the clips by their layers (ground first), the names,
    the sign that asks to go on, black and white. The script's head says where these begin."""
    letters = Letters(folder)
    used = script.letters()
    layer = lambda clip: LAYERS.get(clip.split('_')[1], GROUND)
    playing = sorted((c for c in script.all(PLAY) if known(file_of(c)) and c in known(file_of(c)).clips.lengths), key=layer)
    animations = [known(file_of(c)).animation(c) for c in playing]
    clips = {c: n for n, c in enumerate(playing)}
    people = known('st_name')
    speakers = [s for s in script.speakers() if 'st_name_' + s in people.clips.lengths]
    names = {}
    for s in speakers:
        names[s] = len(animations)
        a = people.animation('st_name_' + s)
        a.records = [r.moved(-6, 0) for r in a.records]
        animations.append(a)
    animations += [known('st_window').animation('st_window_skip'), full((0, 0, 0)), full((255, 255, 255))]
    first = [sum(layer(c) < n for c in playing) for n in (PEOPLE, FRAME, WINDOW)]
    words = compiled(script, clips, names, {c: n for n, c in enumerate(used)}, letters.width, {name: n for n, name in enumerate(effects(script), 1)}, TUNES)
    head = struct.pack('<4H', *first, len(animations) - 3)
    return container(mould, animations, [Sprite(letters.drawn(c)) for c in used], head + words)


# STORY SELECT. The numbers of its sprites, animations and callbacks are story_screens.c's
NODE = 200                                              # the first callback
BALL, REMARK, PANEL, NAME = NODE + 11, NODE + 30, NODE + 40, NODE + 70
MENU_SPRITES = (*('tassei_%d' % n for n in range(10)), *('level_%d' % n for n in range(1, 6)), *('txt_diff_lv%d' % n for n in range(1, 6)),
                *('dai_%d_syo' % n for n in range(1, 4)), *('st_%d' % n for n in range(1, 7)),
                *('syo%d_st%d' % (c, s) for c in range(1, 4) for s in range(1, 7)), 'syo_st_no', 'play_rate_bar_yellow', 'b_vefx', 'b_vefx_flash')
STAND_INS = {'level_4': NODE, 'txt_diff_lv5': NODE + 1, 'dai_3_syo': NODE + 2, 'st_4': NODE + 3, 'play_rate_bar_yellow': NODE + 4, 'b_vefx': NODE + 9, 'b_vefx_flash': NODE + 10,
             **{'syo%d_st%d' % (c, s): BALL + 6 * (c - 1) + s - 1 for c in range(1, 4) for s in range(1, 7)}}
COUNTS = (NODE + 5, NODE + 6), (NODE + 7, NODE + 8)     # the four digits: cleared and asked, cleared and all
HINTS = 'setsumei2a', 'button', 'gameoption_glow'       # START for options: song select has them
SKY = 'story_bg_top', 'story_bg_bottom'
ROUND_FROM, STAGES_FROM, CHANGE_FROM = 120, 90, 60      # frames: where the arcade's loops begin
SOFT = 'lens_flare', 'white_ring', 'mode_decide_bg', 'wave_bottom', 'wave_line', 'orange_waku', 'haibisukasu'

# The sky and the sand are planes seen from their edge (AFP's camera): y and width of their first and last line, the left end
# of the left picture of two at the loop's first frame there, and how far both go in the loop's 960 frames
PLANES = {'story_bg_top': ((-79.7, 2327.8, -870.3), (231.4, 636.3, -5.4), (124, 232), 5), 'story_bg_bottom': ((231.8, 708., -5.), (653.4, 2366.2, -766.2), (232, 480), 8)}
PLANE_LOOP, PLANE_SETS, PLANE_STEP = 960, 4, .5005      # each set of strips is right in its middle; the way, in widths


def planes(art):
    """Records of the ground of STORY SELECT from the loop's first frame on: the PS2 draws no slanted pictures, so each plane is
    strips of a few lines at half their width, which go at their line's speed. A quarter of the loop each: within it a strip is
    off by two pixels at its ends."""
    import numpy as np
    from PIL import Image
    out, length = [], PLANE_LOOP // PLANE_SETS
    for name, ((y0, w0, x0), (y1, w1, x1), (top, bottom), rows) in PLANES.items():
        picture = np.asarray(art.pictures.textures[name].convert('RGB')).astype(np.float32)
        height, width = picture.shape[:2]
        lines = {}
        for y in range(top, bottom):
            s = min(1, max(0, (y + .5 - y0) / (y1 - y0)))
            w = w0 + (w1 - w0) * s
            v = (1 / w - 1 / w0) / (1 / w1 - 1 / w0)    # a plane's lines lie closer where it is farther away
            lines[y] = w, x0 + (x1 - x0) * s, min(height - 1, int(v * height))
        for part in range(PLANE_SETS):
            start = part * length
            for y in range(top, bottom, rows):
                here = range(y, min(bottom, y + rows))
                way = lines[here[len(here) // 2]][0] * PLANE_STEP / PLANE_LOOP
                wide = 640 + int(way * length) + 8
                strip = np.empty((len(here), wide // 2, 3), np.float32)
                for k, line in enumerate(here):
                    w, x, v = lines[line]
                    at = x - w * PLANE_STEP / PLANE_LOOP * (start + length / 2) + way * length / 2       # its left end when the set begins
                    u = ((np.arange(wide // 2) * 2 + 1 - at) % w) / w * width
                    strip[k] = picture[v, np.minimum(u.astype(int), width - 1)]
                sprite = Sprite(Image.fromarray(strip.round().astype(np.uint8)).convert('RGBA'))
                r = M.still(sprite, 0, y, start, start + length, zoom=((start, 200, 100),))
                r.keys[0] = [(start, 0, y, 0), (start + length, -round(way * length), y, 0)]
                out.append(r)
    return Animation(out, PLANE_LOOP)


def stand_ins(art, animation, callbacks):
    """Callbacks for the pictures that the clip has only to say where the program puts its own."""
    found = {id(s): callbacks[key[0]] for key, s in art.pictures.made.items() if key[0] in callbacks}
    animation.records = [r for r in animation.records if id(r.what) not in found or r.blend != afp_native.SUBTRACT]
    for r in animation.records:
        if id(r.what) in found:
            r.kind, r.what = CALLBACK, found[id(r.what)]
    return animation


def counted(art, animation):
    """The digits: upper and lower pair, left and right."""
    zeros = {id(s) for key, s in art.pictures.made.items() if key[0] == 'tassei_0'}
    digits = [r for r in animation.records if id(r.what) in zeros]
    if not digits:                                      # they come with the loop at the latest
        return animation
    rows, columns = (sorted({r.keys[0][-1][k] for r in digits}) for k in (2, 1))
    if len(rows) != 2:
        raise ValueError('unknown story_select')
    for r in digits:
        x, y = r.keys[0][-1][1:3]
        r.kind, r.what = CALLBACK, COUNTS[rows.index(y)][x > (columns[0] + columns[-1]) / 2]
    return animation


def endless(art, clip, first, callbacks=None, change=lambda art, a: a, **part):
    """A clip once, then from `first` on that part of it for ever."""
    parts = [change(art, stand_ins(art, art.animation(clip, **which, **part), callbacks or {})) for which in ({'last': first, 'hold': False}, {'first': first})]
    return Animation([afp_native.looped(parts[1], first), *parts[0].records], afp_native.LONG)


KEYS, KEY_LINE = 457, 290                               # a container with the PS2's buttons, its line in the same typeface that begins with one
KEY_LETTERS, KEY_PLACE = (1, 2, 46, 18), (1, 3, 43, 21) # that word there, and the arcade's VEFX in STORY's line
KEY_WIDE = 42


def select_line(line, own):
    """STORY's line about the cabinet's VEFX button with the PS2's SELECT, white with its dark edge as the rest."""
    from PIL import Image, ImageFilter
    line, letters = line.convert('RGBA'), own.convert('L').crop(KEY_LETTERS)
    x, y, right, bottom = KEY_PLACE
    letters = letters.crop(letters.point(lambda v: 255 if v > 60 else 0).getbbox()).resize((right - x - 2, bottom - y - 2), Image.LANCZOS)
    white = Image.new('L', (KEY_WIDE, line.height))
    white.paste(letters.point(lambda v: min(255, v * 5 // 4)), (x + 1, y + 1))
    edge = white.filter(ImageFilter.MaxFilter(3))
    edge = Image.composite(edge, edge.filter(ImageFilter.GaussianBlur(1)), edge)
    word = Image.new('RGBA', white.size)
    word.putalpha(edge)
    word.paste((255, 255, 255, 255), (0, 0), white)
    line.paste(word, (0, 0))
    return line


def plates(arts, keys):
    """The players' plates at the foot, for 1P, both, 2P and DOUBLE, with OK and EXIT between them."""
    import resort_screens as R
    name = lambda side: M.still(NAME + side, 0, 0, kind=CALLBACK)
    out = [Animation([name(side) for side in sides], 0) for sides in ((0,), (0, 1), (1,), (0,))]
    R.bars(arts('common'), out, R.signs(keys, arts, KEYS))
    for animation in out:                               # they stay
        for r in animation.records:
            r.end = R.S.LONG if r.end >= animation.length else r.end
        animation.length = R.S.LONG
    return out


def menu(mould, arts, keys):
    art = shown_to_the_shoulders(arts(MENU, SOFT))
    art.pictures.textures['b_vefx'] = select_line(art.pictures.textures['b_vefx'], keys.image(KEY_LINE))
    # the third pose has the two others' figures over one another; hers alone is as good for the third chapter
    art.pictures.textures['stage_chara_3'] = art.pictures.textures['stage_chara_2']
    ground = planes(art)
    first = Animation(ground.records, PLANE_LOOP)
    begins = PLANE_LOOP - ROUND_FROM                    # the loop's first frame is 120: before it, its end
    main = endless(art, 'story_in', ROUND_FROM, STAND_INS, without=(*HINTS, *SKY))
    main.records += [afp_native.looped(first, ROUND_FROM), Record(N.ANIMATION, shifted(ground, begins, ROUND_FROM), 0, 0, ROUND_FROM, (0, 0), [[(0, 0, 0, 0)], [], [], []])]
    whole = lambda clip: stand_ins(art, art.animation(clip), STAND_INS)
    stages = [endless(art, 'story_stage_select_%dsyo' % n, STAGES_FROM, {k: v for k, v in STAND_INS.items() if k != 'dai_3_syo'}, counted) for n in range(1, CHAPTERS + 1)]
    animations = [main, endless(art, 'level_panel_wait', ROUND_FROM), endless(art, 'm_change', CHANGE_FROM, STAND_INS), whole('story_in_waku'),
                  whole('mode_wait'), whole('yaji_up'), whole('yaji_down'), whole('stage_sel_waku'), whole('story_decide'), *stages, *plates(arts, keys)]
    return container(mould, animations, [Sprite(art.image(name)) for name in MENU_SPRITES])


def shifted(animation, by, length):
    """The part of an animation from frame `by` on, as long as `length`."""
    out = []
    for r in animation.records:
        if r.end > by and r.start < by + length:
            keys = [[(k[0] - by, *k[1:]) for k in part] for part in r.keys]
            (t0, x0, y0, _), (t1, x1, *_) = keys[0][0], keys[0][-1]
            if t0 < 0:
                keys[0] = [(0, round(x0 + (x1 - x0) * -t0 / (t1 - t0)), y0, 0), keys[0][-1]]
                keys[1] = [(0, *k[1:]) for k in keys[1]]
            out.append(Record(r.kind, r.what, r.blend, max(0, r.start - by), min(length, r.end - by), r.pivot, keys, r.loop))
    return Animation(out, length)


# The puzzle after a game
PUZZLE_SPRITES = (*('level_font_%d' % n for n in range(1, 6)), *('syo_%d' % n for n in range(1, 4)), *('st_%d' % n for n in range(1, 7)))
PUZZLE_STAND_INS = {'level_font_5': NODE, 'syo_3': NODE + 2, 'st_4': NODE + 3}
REMARK_AT, REMARK_SIZE = (122, 169), (176, 30)
WALLS = 371, 112, 52, 69                                # the first panel's middle, their pitch
PANELS = 25
FIRST_WAY = 0, 1, 2, 3, 4, 9, 14, 19, 24, 23, 22, 21, 20, 15, 10, 5, 6, 7, 8, 13, 18, 17, 16, 11, 12     # in the arcade's program right behind the remarks


def remarks(program):
    """What is said to the player for each DJ LEVEL, AAA first, as the arcade's program has it; none without that."""
    at = program.find(struct.pack('<%di' % len(FIRST_WAY), *FIRST_WAY))
    lines = [line for line in program[max(0, at - 256):at].split(b'\0') if len(line) > 8][-8:] if at > 0 else []
    try:
        lines = [line.decode('cp932') for line in lines]
    except UnicodeDecodeError:
        lines = []
    return lines[::-1] if len(lines) == 8 else [''] * 8


def middled(image, size):
    from PIL import Image
    out = Image.new('RGBA', size)
    box = image.getbbox()
    if box:
        image = image.crop(box)
        out.paste(image, ((size[0] - image.width) // 2, (size[1] - image.height) // 2))
    return out


def beach_free(art, arts, name):
    """The picture of a puzzle, or for one with swimwear a piece of one of the arcade's own backgrounds."""
    if name not in BEACH:
        return art.image(name)
    from PIL import Image
    file, picture = BEACH[name]
    size = art.pictures.textures[name].size
    ground = arts(file).image(picture)
    wide = ground.height * size[0] // size[1]
    left = (ground.width - wide) // 2
    return ground.crop((left, 0, left + wide, ground.height)).resize(size, Image.LANCZOS)


def puzzle(mould, arts, folder, program, level, chapter):
    """The screen of one puzzle: its picture is large."""
    art = shown_to_the_shoulders(arts(PUZZLE, SOFT))
    textures = art.pictures.textures
    textures['chara_c1'] = textures['chara_c%d' % chapter]
    textures['result_l1_c1'] = beach_free(art, arts, 'result_l%d_c%d' % (level, chapter))
    bubble = []

    def change(art, animation):
        stand_ins(art, animation, PUZZLE_STAND_INS)
        cover = {id(s) for key, s in art.pictures.made.items() if key[0] == 'puzzle_futa'}
        fukidasi = {id(s) for key, s in art.pictures.made.items() if key[0] == 'fukidasi'}
        for r in animation.records:
            if id(r.what) in cover:
                x, y = r.keys[0][-1][1:3]
                r.kind, r.what = CALLBACK, PANEL + round((x - WALLS[0]) / WALLS[2]) + 5 * round((y - WALLS[1]) / WALLS[3])
        for n, r in enumerate(animation.records):
            if id(r.what) in fukidasi and r.blend != afp_native.SUBTRACT:
                bubble[:] = bubble or [r.keys[0][-1][1:3]]
                pivot = REMARK_SIZE[0] // 2 - REMARK_AT[0] + bubble[0][0], REMARK_SIZE[1] // 2 - REMARK_AT[1] + bubble[0][1]
                animation.records.insert(n, Record(CALLBACK, REMARK, r.blend, r.start, r.end, pivot, r.keys))
                break
        return animation
    main = endless(art, 'story_result', ROUND_FROM, None, change)
    animations = [main, art.animation('futa_y_spin'), *(art.animation('panel_%02d' % n) for n in range(1, PANELS + 1)), endless(art, 'perfection', 90)]
    letters = Letters(folder, COMMENT_SIZE)
    fixed = [Sprite(art.image(name)) for name in PUZZLE_SPRITES]
    fixed += [Sprite(middled(letters.drawn(line), REMARK_SIZE)) for line in remarks(program)] + [Sprite(art.image('cover_gray'))]
    return container(mould, animations, fixed)


SCRIPTS = 'script/st_c%d_%d_%s.bsd'                     # in the arcade's data folder
PUZZLES = [(level, chapter) for level in range(1, LEVELS + 1) for chapter in range(1, CHAPTERS + 1)]
SCREEN_FILES = MENU, PUZZLE


def scripts(data):
    """{story: Script} of the arcade's data folder."""
    return {story: Script((data / (SCRIPTS % story)).read_bytes()) for story in STORIES}


def files(data):
    """What the screens are made of."""
    sys = data / 'graph_data' / 'sys'
    return [*(data / (SCRIPTS % story) for story in STORIES), *sorted(sys.glob('st_*.bin')), *(sys / (f + '.bin') for f in SCREEN_FILES),
            data / 'graph_data' / FONT, data.parent / 'modules' / 'bm2dx.dll']


DECIDE = 'decide.if'                                    # the screen after the choice without a song select (offdisc/extra_decide.c)
DECIDE_CALLBACKS = 60                                   # the song's genre, title and artist, the difficulty, who plays


def decide(mould, arts):
    """The arcade's for one and for two players, on its EXTRA STAGE."""
    import resort_select as L
    art = arts('mselect', ('yaij_bokashi', 'decide_yaji_line'))
    clips = L.decided(art, 'stage_decidefinal', L.DECIDE_TEXTS, L.PLAYERS[:1])
    numbers = {**{M.LOOK_TEXT + k: k for k in range(3)}, L.DECIDE_LEVEL: 3, L.DECIDE_PLAYER: 4}
    stage = Sprite(art.image('stage_decideex'))
    for a in clips.values():
        for r in a.records:
            if r.kind == CALLBACK and r.what == L.DECIDE_STAGE:
                r.kind, r.what = SPRITE, stage
            elif r.kind == CALLBACK:
                r.what = NODE + DECIDE_CALLBACKS + numbers[r.what]
    return container(mould, list(clips.values()), [Sprite(art.image(n)) for n in (*('decide_' + d for d in L.DECIDED), *L.PLAYERS)])


def made(mould, arts, data, told, keys, at=lambda name: None):
    """{file: bytes}. arts: a file of sys as resort_screens.Art, with `there`; told: scripts(data); keys: container KEYS."""
    program = data.parent / 'modules' / 'bm2dx.dll'
    program, folder = program.read_bytes() if program.is_file() else b'', data / 'graph_data'
    at('STORY: level and stage')
    out = {FILE % 0: menu(mould, arts, keys), DECIDE: decide(mould, arts)}
    for n, (level, chapter) in enumerate(PUZZLES):
        at('STORY: puzzle %d of %d' % (n + 1, len(PUZZLES)))
        out[FILE % (1 + n)] = puzzle(mould, arts, folder, program, level, chapter)
    known = Shelf(arts)
    for n, story_ in enumerate(sorted(told)):           # the two of a stage after one another: most of their characters are the same
        at('STORY: story %d of %d' % (n + 1, len(told)))
        known.turn()
        out[FILE % (1 + len(PUZZLES) + STORIES.index(story_))] = story(mould, known, folder, told[story_])
    return out
