"""CUSTOMIZE (container 453) for SIRIUS as a PS2 game: in the arcade's look, with the arcade's seven play frames beside
EMPRESS's own and its pop'n one, and after EMPRESS's choices six new lane covers, an explosion and a turntable. The game's
lists of them: sirius_lists in launcher/main.c."""
import older_frames
import sirius_frame_icons
import sirius_items

SCREEN = 453
PARTS = 'gameparts', sirius_items.FOLDER
FOLDERS = *PARTS, *('gmframe%d' % n for n in sorted(older_frames.SIRIUS.values()))
FRAMES = *sirius_frame_icons.LIGHTS, *sirius_frame_icons.PICTURES     # as in event_frame_of (event.c)
FIRST = 630, 122                                        # EMPRESS's sprites and animations: ours follow, in the order of `changed`
CHOICES = *range(12), 13, 16                            # the sheets with EMPRESS's choices, in their own colours
FRAME, COVER = (173, 480), (144, 321)                   # the previews
LANE_IN = 2                                             # EMPRESS's lane begins that much further in its pictures of the frames than in PLAY
FRAME_ICON, COVER_ICON, EXPLOSION_ICON, DISC_ICON = 104, 59, 95, 114    # EMPRESS's first of each, for the border
INSIDE = 4, 4, 50, 29                                   # of an icon
VIEW_AT = 6, 5                                          # of the picture in a frame's icon
DISC_AT = 67, 348                                       # on the screen, as EMPRESS's
# the plates of the select musics that have none, of the letters on others: word, {letter: (plate, its first and last column)}
PLATES = (('SUPER STAR', {'S': (145, 58, 67), 'U': (150, 17, 26), 'P': (151, 27, 35), 'E': (152, 19, 26), 'R': (145, 87, 95), 'T': (145, 68, 75), 'A': (145, 77, 86)}),
          ('Galdeira', {'G': (150, 7, 15), 'a': (156, 48, 55), 'l': (139, 97, 99), 'd': (139, 22, 28), 'e': (139, 100, 105), 'i': (156, 39, 40), 'r': (139, 16, 20)}),
          ('EMPRESS', {'E': (152, 19, 26), 'M': (148, 15, 23), 'P': (151, 27, 35), 'R': (145, 87, 95), 'S': (145, 58, 67)}))
PLATE_AT, PLATE_ROWS = 7, (4, 21)
MUSICS, ARROW = 65, 120                                 # the select musics' first page, with an arrow to a second that there is not
BLANK = 146                                             # a plate to write on
BOTTOM, BOTTOM_SHOWN, STRIP = 47, 90, 168               # the lower bar's picture, how much of it is on the screen, a white line in it


def framed(native, icon, image):
    """An icon with another picture in EMPRESS's border."""
    from PIL import Image
    out, size = native.image(icon), (INSIDE[2] - INSIDE[0], INSIDE[3] - INSIDE[1])
    zoom = max(size[0] / image.width, size[1] / image.height)
    image = image.convert('RGB').resize((round(image.width * zoom), round(image.height * zoom)), Image.LANCZOS)
    left, top = (image.width - size[0]) // 2, (image.height - size[1]) // 2
    out.paste(image.crop((left, top, left + size[0], top + size[1])), INSIDE[:2])
    return out


def framed_view(frame):
    """A play frame's preview, on black."""
    from PIL import Image
    return Image.alpha_composite(Image.new('RGBA', FRAME, (0, 0, 0, 255)), frame.crop((-LANE_IN, 0, FRAME[0] - LANE_IN, FRAME[1])))


def cover_icon(native, cover):
    return framed(native, COVER_ICON, cover.crop((0, 120, 144, 210)))


def disc_icon(native, disc):
    from PIL import Image
    out, disc = native.image(DISC_ICON), disc.resize((21, 21), Image.LANCZOS)
    out.paste((0, 0, 0), INSIDE)
    out.paste(disc.convert('RGB'), (16, 6), disc.getchannel('A'))
    return out


def turning(N, still, discs):
    """A turntable as CUSTOMIZE shows it."""
    return N.Animation([still(s, *DISC_AT, 2 * n, 2 * n + 2, pivot=(8, 10)) for n, s in enumerate(discs)], 2 * len(discs))


def frame(parts, name):
    """A play frame."""
    folder = parts[PARTS[0]].folder.parent / ('gmframe%d' % older_frames.SIRIUS[name])
    return older_frames.sirius([(folder / f).read_bytes() for f in ('0.gcz', 'system.idx')], name)[0][0].convert('RGBA')


def plate(native, word, letters):
    out, x = native.image(BLANK).copy(), PLATE_AT
    out.paste(out.getpixel((100, 12)), (5, 5, 109, 20))
    for letter in word:
        if letter == ' ':
            x += 6
            continue
        n, first, last = letters[letter]
        part = native.image(n).crop((first, PLATE_ROWS[0], last + 1, PLATE_ROWS[1]))
        if letter == 'U':                                   # no plate has one: O without its upper half
            middle = part.crop((0, 8, part.width, 9))
            for y in range(2, 8):
                part.paste(middle, (0, y))
        out.paste(part, (x, PLATE_ROWS[0]))
        x += part.width + 1
    return out


def changed(native, parts, tools):
    from PIL import Image
    S, A = native.sprites, native.animations
    if (len(S), len(A)) != FIRST:
        raise ValueError('unknown container %d' % SCREEN)
    low, S[BOTTOM].image = S[BOTTOM].image, Image.new('RGBA', S[BOTTOM].size)
    bar = low.crop(low.getbbox())
    S[BOTTOM].image.paste(bar, (0, BOTTOM_SHOWN - bar.height))
    S[STRIP].image = Image.new('RGBA', S[STRIP].size)
    items = parts[PARTS[1]]
    burst, discs = items.animations[sirius_items.EXPLOSION], [tools.N.Sprite(i) for i in sirius_items.discs(sirius_items.turning(items), sirius_items.NARROW)]
    covers = [parts[PARTS[0]].image(sirius_items.COVER % n).convert('RGB').resize(COVER, Image.LANCZOS).convert('RGBA') for n in sirius_items.COVERS]
    frames = [frame(parts, name) for name in FRAMES]
    shape = min(burst.records, key=lambda r: r.start).what.image
    S += map(tools.N.Sprite, [
        framed(native, EXPLOSION_ICON, burst.records[-3].what.image.crop((2, 18, 50, 48))), disc_icon(native, discs[0].image),
        *covers, *(cover_icon(native, c) for c in covers),
        *(framed_view(f) for f in frames),
        *(sirius_frame_icons.icon(native.image(FRAME_ICON), VIEW_AT, f, name, parts[sirius_frame_icons.FOLDER], shape) for f, name in zip(frames, FRAMES)),
        *(plate(native, *p) for p in PLATES)])
    A += [burst, turning(tools.N, tools.still, discs), tools.N.Animation([r for r in A[MUSICS].records if r.what is not A[ARROW]], A[MUSICS].length, A[MUSICS].middle)]
