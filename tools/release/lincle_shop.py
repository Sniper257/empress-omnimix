"""What Lincle's shop shows of CUSTOMIZE's choices (offdisc/shop.c): each one's icon, as CUSTOMIZE has it, and a large picture, which the
screen reads when the cursor comes to it. Both in the order of shop.c's categories, each from its first choice on, without RANDOM."""
import lincle_customize
import native_anim as N
import note_choices
import older_frames
import resort_customize
from resort_customize import NAMES

VIEW = 128, 288                                         # a large picture's sheet, which qpro_screen.c draws a little larger
# EMPRESS's choices by their sprites in container 453: a picture (its icon where there is no other) and the icon
COVERS = [(8 + n, 59 + n) for n in range(36)]
COVERS[22], COVERS[23] = (30, 82), (31, 81)
IN_PLACE = 14, 25, 34, 35                               # offdisc/custom_art.h, COVERS_IN_PLACE
FRAME, PLAY = 104, 67                                   # its frame's icon; the container of the play screen
CALLED = (3, (25, 0)), (16, (10, 323)), (12, (10, 323))  # what callbacks draw there: the lane, the turntable, the keys
SIDE = 0, 0, 242, 480                                   # the first player's side of a play frame
COMBO = 3, 30, 193, 458                                 # and the lane with a FULL COMBO
DISCS = [(n, n) for n in range(114, 123)]
BURSTS = [(n, n) for n in (95, 98, 96, 97, 99, 100, 101, 102, 103)]


def frame_of(play):
    """EMPRESS's play frame, as it stands once it has come in."""
    from PIL import Image
    out = Image.new('RGBA', (640, 480), (0, 0, 0, 255))

    def draw(records, dx, dy):
        for r in reversed(records):
            if r.kind not in (N.SPRITE, N.ANIMATION) or r.end < records[0].end or r.keys[2] and not r.keys[2][-1][1] & 255:         # gone, or none of it left
                continue
            _, x, y, _ = r.keys[0][-1]
            x, y = x + dx - r.pivot[0], y + dy - r.pivot[1]
            if r.kind == N.ANIMATION:
                draw(r.what.records, x, y)
            else:
                image = play.image(r.what).convert('RGBA')
                whole = Image.new('RGBA', out.size)
                whole.paste(image, (x, y))
                out.alpha_composite(whole)
    draw(play.animations[0].records, 0, 0)
    for sprite, at in CALLED:
        out.alpha_composite(play.image(sprite).convert('RGBA'), at)
    return out


def on_black(image, box):
    from PIL import Image
    return Image.alpha_composite(Image.new('RGBA', image.size, (0, 0, 0, 255)), image).crop(box)


def choices(native, play, arts):
    """[(picture, icon) for each choice] for each category."""
    first = lincle_customize.OFFER.sprites
    arts.offered(native)
    own = lambda name, n: (first[name] + n,) * 2
    both = lambda what, n: (first[what + 's'] + n, first[what + '_icons'] + n)
    offer = lincle_customize.OFFER
    covers, late = [*COVERS, *(both('cover', n) for n in range(len(offer.covers) - len(IN_PLACE)))], len(offer.covers) - len(IN_PLACE)
    for n, place in enumerate(IN_PLACE):
        covers[place] = both('cover', late + n)
    frames = [older_frames.txp2([arts.read('gmframe%d' % n)], name)[0][0].convert('RGBA') for name, n in offer.frames.items()] + [frame_of(play)]
    numbers = covers, [*DISCS, *(own('disc_icons', n) for n in range(len(offer.turntables)))], \
        [*BURSTS, *(own('explosion_icons', n) for n in range(len(offer.explosions)))], [(NAMES[0],) * 2, *(own('music', n) for n in range(offer.musics))], \
        [(n, n) for n in (NAMES[1], *resort_customize.NARRATORS)]
    out = [[tuple(native.image(n).convert('RGBA') for n in pair) for pair in category] for category in numbers]
    icons = [*(first['frame_icons'] + n for n in range(len(offer.frames))), FRAME]
    notes, combos = note_choices.icons(native, arts)
    return [[(on_black(f, SIDE), native.image(n).convert('RGBA')) for f, n in zip(frames, icons)], *out, [(icon, icon) for icon in notes],
            [(note_choices.combo_picture(arts, k, COMBO).convert('RGBA'), icon) for k, icon in enumerate(combos)]]


def view(image):
    """As large as it fits into the sheet, in its middle."""
    from PIL import Image
    zoom = min(VIEW[0] / image.width, VIEW[1] / image.height)
    image = image.resize((round(image.width * zoom), round(image.height * zoom)), Image.LANCZOS)
    return N.sheet(VIEW, [((VIEW[0] - image.width) // 2, (VIEW[1] - image.height) // 2)], [image])


def made(mould, play, arts):
    """(the icons, the file of large pictures). mould, play: EMPRESS's containers of CUSTOMIZE and of the play screen."""
    shown = [pair for category in choices(N.Native(mould), N.Native(play), arts) for pair in category]
    return [icon for _, icon in shown], b''.join(view(picture) for picture, _ in shown)
