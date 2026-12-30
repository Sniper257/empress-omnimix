"""PARTY MODE's screens of SIRIUS PS2 (offdisc/party_screens.c): the choice of an event, its result and the story told before
and after it, from the arcade's sys/life, life_level, life_ev1 .. 6 and life_end_ev1 .. 6. Their animations stay as they are;
what the arcade draws from its program there is either put in for every event, or left to ours."""
from dataclasses import replace

EVENTS = range(1, 7)
MENU, RESULT, BEFORE, AFTER = 'life', 'life_level', 'life_ev%d', 'life_end_ev%d'
FOLDERS = MENU, RESULT, *(name % n for name in (BEFORE, AFTER) for n in EVENTS)
STEPS = 13, 30, 39, 47, 38, 41, 35, 27, 35, 46, 36, 41   # of the stories: party_screens.c has them too
SILENT = {5: (14,), 7: (0,), 9: (8, 37), 10: (29,), 11: (0, 11, 23, 34)}      # by story: steps that nobody speaks in; the screen goes on by itself
FILE = 'party%d.if'                                     # the choice, the result, then the stories
MOULD = 31                                              # a container that is only a picture
PORTRAITS = {'CHARA_IROHA_': (120, 40), 'CHARA_LILINA_': (110, 40)}       # shown to the shoulders: from where they fade, in how many rows
HELD = 30000                                            # frames that a step of the story stays
SCREEN = 640, 480
SHEETS = 32                                             # what the game has room for in a container's record

DIGITS = tuple('LIFE_FAN_SCO%d' % n for n in range(10))
MENU_SPRITES = *DIGITS, 'EV_ICON_CLOSE', 'EV_ICON_GLOW', 'IFE_EV_NUMBER_CURSOR'
RESULT_SPRITES = *DIGITS, *('LEVEL_TRAN_' + colour for colour in ('BLUE', 'GREEN', 'YELLOW', 'RED')), *('SCO%d' % n for n in range(10))
RANKS = 'AAA', 'AA', 'A', 'B', 'C', 'D', 'E', 'F'
NOT_HERE = 'TIME_REMAIN_LINE', 'TIME_REMAIN1', 'TIME_REMAIN2', 'BUTTON', 'B_START', 'B_START_BG', 'B_VEFX_BG', 'X_START_FLASH'       # a time limit; START for options
BOX, SIGNS_FROM = ('TIME_REMAIN1', 'TIME_REMAIN2'), 30  # the time limit's box, in which the choice has OK and EXIT, once it stands
CARD = 901                                              # callback: PLAYER 01


def own_sprites(folder):
    """({character: file}, {sprite: file}) of the player's own PNGs: iroha.png for all of her expressions, iroha_kihon.png for
    that one; then the files that are of no use, by their names or as pictures."""
    from PIL import Image
    whole, single, unknown = {}, {}, []
    for file in sorted(folder.iterdir()) if folder and folder.is_dir() else ():
        name = 'CHARA_' + file.stem.upper()
        if file.suffix.lower() != '.png':
            continue
        try:
            with Image.open(file) as image:
                image.load()
        except OSError:
            unknown.append(file.name)
            continue
        if name + '_' in PORTRAITS:
            whole[name + '_'] = file
        elif name.startswith(tuple(PORTRAITS)):
            single[name] = file
        else:
            unknown.append(file.name)
    return whole, single, unknown


def fitted(path, size):
    """A picture of the player's in a sprite's size: as it is, or as large as it fits, standing on the lower edge."""
    from PIL import Image, ImageOps
    with Image.open(path) as image:
        image = ImageOps.exif_transpose(image).convert('RGBA')
    return image if image.size == size else ImageOps.pad(image, size, Image.Resampling.LANCZOS, (0, 0, 0, 0), (.5, 1))


def portraits(arcade, own=({}, {})):
    from PIL import Image, ImageChops
    whole, single = own
    for name, sprite in arcade.sprites.items():
        file = single.get(name) or next((f for start, f in whole.items() if name.startswith(start)), None)
        if file:
            sprite.image = fitted(file, sprite.image.size)
            continue
        for start, (top, rows) in PORTRAITS.items():
            if name.startswith(start):
                image = sprite.image.convert('RGBA')
                shade = Image.new('L', image.size)
                shade.paste(255, (0, 0, image.width, top))
                for n in range(rows):
                    shade.paste(255 - 255 * n // rows, (0, top + n, image.width, top + n + 1))
                image.putalpha(ImageChops.multiply(image.getchannel('A'), shade))
                sprite.image = image


def split(arcade, tools):
    """Pictures too wide for a sheet become halves that move together."""
    N, halves = tools.N, {}
    for name, sprite in list(arcade.sprites.items()):
        if sprite.image.width > N.SHEET[0]:
            image, half = sprite.image, sprite.image.width // 2
            parts = [(0, N.Sprite(image.crop((0, 0, half, image.height)))), (half, N.Sprite(image.crop((half, 0, *image.size))))]
            halves[id(sprite)] = parts
            arcade.sprites.update(('%s %d' % (name, x), part) for x, part in parts)
    for animation in arcade.reached() if halves else ():
        animation.records = [part for r in animation.records for part in (
            [replace(r, what=s, pivot=(r.pivot[0] - x, r.pivot[1])) for x, s in halves[id(r.what)]] if id(r.what) in halves else [r])]


def gathered(sprites, N):
    """Each on the first sheet with room for it, sheet after sheet."""
    groups = []
    for s in sprites:
        for group in groups:
            if not s.alone and not group[0].alone:
                fits = N.packed(tuple(q.image.size for q in (*group, s)))
                if fits and fits[1] <= N.SHEET[1]:
                    group.append(s)
                    break
        else:
            groups.append([s])
    return [s for group in groups for s in group]


def container(arcade, mould, tools, sprites, animations):
    """sprites: those with fixed numbers, from 0."""
    N = tools.N
    for name, sprite in arcade.sprites.items():
        if sprite.image.size == SCREEN:
            sprite.alone = True
    native = N.Native(mould)
    native.sprites, native.animations = [arcade.sprites[name] for name in sprites], animations
    shown = native.used() - {id(s) for s in native.sprites}
    native.sprites += gathered([s for _, s in sorted(arcade.sprites.items()) if id(s) in shown], N)         # one's faces are together: better colours
    data = native.packed()
    if data[2] > SHEETS:
        raise ValueError('too many sheets')
    return data


def filled(arcade, tools, name, given, copy=(), keep=()):
    """An animation with these for its callbacks, {number: sprite or animation name}, and without all others; copy: nested
    ones to do the same with; keep: what is here after all."""
    N, animation = tools.N, arcade.animations[name]
    out = []
    for r in animation.records:
        if r.kind == N.CALLBACK:
            what = given.get(r.what)
            if not what:
                continue
            r = replace(r, kind=N.SPRITE, what=arcade.sprites[what]) if what in arcade.sprites else replace(r, kind=N.ANIMATION, what=arcade.animations[what])
        elif arcade.named(r) in NOT_HERE and arcade.named(r) not in keep:
            continue
        elif arcade.named(r) in copy:
            r = replace(r, what=filled(arcade, tools, arcade.named(r), given))
        out.append(r)
    return N.Animation(out, animation.length, animation.middle)


def menu(arcade, mould, tools, signs):
    """Animations: the background, then the screen for each event. signs: OK and EXIT with their buttons."""
    frame = 'LIFE_EV_SELECT_FRAME_B'
    screens = [filled(arcade, tools, 'LIFE_EVENT_IN', {
        130: 'LIFE_EV_CHARA_%d' % n, 231: 'LIFE_EV_%d_TITLE' % n, 232: 'LIFE_EV_NAME_SETUMEI_%d' % n, 127: 'LIFE_FAN_WINDOW_EV_%d' % n,
        150: frame, CARD: 'PLAYER01'}, ('X_LIFE_FAN_WINDOW',), BOX) for n in EVENTS]
    tools.unlabelled(arcade.sprites[BOX[0]].image)
    for n, sign in enumerate(signs):
        arcade.sprites['SIGN %d' % n] = sign.what
    for screen in screens:
        screen.records = [tools.still(r.what, *r.keys[0][-1][1:3], SIGNS_FROM, screen.length, pivot=r.pivot) for r in signs] + screen.records
    return container(arcade, mould, tools, MENU_SPRITES, [arcade.animations['LIFE_EVENT_BG'], *screens])


def result(arcade, mould, tools):
    """Animations: the screen for each event, how well it went from AAA to F, and what is said when it was won."""
    screens = [filled(arcade, tools, 'BG_FRAME', {2: 'LIFELEVEL_TITLE_EV%02d' % n}) for n in EVENTS]
    ranks = [filled(arcade, tools, 'RESULT', {15: 'LIFELEVEL_' + rank}) for rank in RANKS]
    return container(arcade, mould, tools, RESULT_SPRITES, [*screens, *ranks, arcade.animations['LIFELEVEL_CLEAR']])


def story(arcade, mould, tools, steps, silent, own=({}, {})):
    """Animations: the steps, each held at its end, then the sign that asks to go on."""
    names = ['TEXT_%03d' % n for n in range(1, steps + 1)]
    if [name for name in arcade.animations if name.startswith('TEXT_') and name != 'TEXT_SKIP'] != names:
        raise ValueError('unknown story')
    if silent != tuple(n for n, name in enumerate(names) if not any(r.kind == tools.N.ANIMATION for r in arcade.animations[name].records)):
        raise ValueError('unknown story')
    held, N = {}, tools.N
    split(arcade, tools)
    portraits(arcade, own)

    def hold(animation):
        if id(animation) not in held:
            held[id(animation)] = out = N.Animation([], HELD, animation.middle)
            for r in animation.records:
                last = r.end >= animation.length
                out.records.append(replace(r, end=HELD if last else r.end, what=hold(r.what) if r.kind == N.ANIMATION and last else r.what))
        return held[id(animation)]
    return container(arcade, mould, tools, (), [hold(arcade.animations[name]) for name in names] + [arcade.animations['TEXT_SKIP']])


PARTS = len(FOLDERS)                                    # `at`'s calls


def made(mould, arcades, tools, signs, folder=None, progress=print, at=lambda name: None):
    """{file: bytes}; signs: of `menu`; folder: the player's own pictures (own_sprites)."""
    *own, unknown = own_sprites(folder)
    if unknown:
        progress('party mode: not used, by its name or as it is no picture: ' + ', '.join(unknown))
    out = []
    for n, folder in enumerate(FOLDERS):
        at('PARTY MODE: ' + (('event select', 'result')[n] if n < 2 else 'story %d of %d' % (n - 1, len(FOLDERS) - 2)))
        out.append(menu(arcades(folder), mould, tools, signs) if not n else result(arcades(folder), mould, tools) if n < 2 else story(arcades(folder), mould, tools, STEPS[n - 2], SILENT.get(n - 2, ()), own))
    return {FILE % n: data for n, data in enumerate(out)}
