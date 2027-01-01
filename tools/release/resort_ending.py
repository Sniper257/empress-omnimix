"""The two long films of the Resort Anthem arcade that are drawn, not played, for its PS2 game: HOW TO PLAY (container 192), and the credits as
they are from beat #2 on, with the thanks of sirius_thanks.py, in the place of EMPRESS's staff roll (container 1,
which the runtime plays, tools/offdisc/credits.c, with the arcade's music, resort_sounds.py)."""
from dataclasses import replace

import resort_screens as R
import sirius_ending as S
import sirius_menus as M
import sirius_thanks as T
from native_anim import SPRITE, Sprite

CLIP, LENGTH = 'ending_2', 6687
ROLLS, TOGETHER = 300, 24                               # from this frame on; names
NAMES, NEXT = 200, 'copyright'                          # the first of them comes after this frame; what the thanks stand before
# sirius_thanks.py's, in this file's pictures
LETTERS = {**{letter: (name.lower(), *at) for letter, (name, *at) in T.LETTERS.items()},
           'a': ('dj_command', 102, 115), 'o': ('dj_command', 49, 62), 'C': ('dj_command', 32, 48), 'd': ('dj_command', 129, 142), 'e': ('keiichi_ueno', 13, 26),
           'N': ('nagi', 1, 15), 'A': ('nagi', 16, 31), 'I': ('nagi', 51, 53), 'O': ('emi_okano', 41, 59), 'S': ('seiya_murai', 1, 11), 'X': ('2dx_staff', 147, 159),
           'x': ('xac', 2, 12, 16), 'f': ('art_of_fighters', 52, 59), 'z': ('ryozo_miyoshi', 39, 47), 't': ('copyright', 203, 210, 23),
           '2': ('copyright', 24, 35, 23), '0': ('copyright', 37, 48, 23), '1': ('copyright', 51, 56, 23)}
HEADINGS = {letter: (name.lower(), *at) for letter, (name, *at) in T.HEADINGS.items()}
KONAMI, YEAR = ((380, 30), 122, 136, 154), ('2027', (22, 0, 73, 30), (23, 3))      # sirius_ending.py's


def thanked(art, roll):
    """The names with the thanks before the copyright, all of them in the time that they had: a little faster."""
    names = [r for r in roll.records if r.start > NAMES and len(r.keys[0]) == 2 and r.keys[0][0][1] == r.keys[0][1][1]]
    ways = [(t, y, end, to) for (t, _, y, _), (end, _, to, _) in (r.keys[0] for r in names)]
    start, stop = min(w[0] for w in ways), max(w[2] for w in ways)
    pace = sum(y - to for _, y, _, to in ways) / sum(end - t for t, _, end, _ in ways)
    row = lambda r: r.keys[0][0][2] - r.pivot[1] + pace * (r.keys[0][0][0] - start)
    after, = R.named(art, roll, (NEXT,))
    first = row(after)
    last, mould = max((r for r in names if row(r) < first), key=row), names[0]
    letters, new = T.Letters(art.image, LETTERS), []
    for image, more in T.lines(art.image, letters, HEADINGS):
        new.append((replace(mould, what=Sprite(image), pivot=(image.width // 2, image.height // 2)), row(last) + more))
    more += first - row(last)
    placed = [(r, row(r) + (more if row(r) >= first else 0)) for r in names] + new
    faster = pace + more / (stop - start)
    for r, at in placed:
        times = [round(start + (at - y) / faster) for y in (T.SCREEN, -r.what.image.height)]
        r.keys = [[(t, 320, round(at - faster * (t - start)) + r.pivot[1], 0) for t in times], *([(times[0], *k[0][1:])] if k else [] for k in r.keys[1:])]
        r.start, r.end = times[0], times[1] + 1
    at = roll.records.index(after)                      # before the sky, behind what is at the edges
    roll.records[at:at] = [r for r, _ in new]
    after.what.image = S.konmai(after.what.image, letters, KONAMI, YEAR)


def credits(native, arts):
    from PIL import Image
    art, before = arts('ending', ('bg', 'title_bg', 'lens_flare')), native.used()
    if len(native.animations) <= S.PLAYED + len(S.LAYERS):
        raise ValueError('unknown staff roll')
    roll = art.animation(CLIP, inside=True)
    if roll.length != LENGTH:
        raise ValueError('unknown credits')
    thanked(art, roll)
    rolling = sorted((r for r in roll.records if r.kind == SPRITE and not r.what.alone and r.start > ROLLS), key=lambda r: r.start)
    for k, r in enumerate(rolling):                     # names that show together share their sheets
        r.what.alone = r.what.alone or 'roll %d' % (k // TOGETHER)
    roll.records.append(M.still(Sprite(Image.new('RGBA', (16, 16), (0, 0, 0, 255))), 320, 240, end=LENGTH + 1, pivot=(8, 8), zoom=((0, 4000, 3000),), blend=0))
    for a in native.animations:
        a.records = []
    native.animations[S.PLAYED] = roll
    R.trimmed(native, before)


HOW_TO_PLAY = 1                                         # the game plays this one animation for as long as it is
SWIMWEAR = 'goli_chara', 'goli_chara_b'                 # not taken; in their place, until the face comes that follows them:
FACE, FACE_COMES = 'bg_title', (60, 100)                 # that one, from the frame on in which they would be seen


def how_to_play(native, arts, file='howto', clip='howtoplay', halved=('lens_flare', 'white_ring'), without=SWIMWEAR):
    art, before = arts(file, halved), native.used()
    film = art.animation(clip, without=without, inside=True)
    face = min(R.named(art, film, (FACE,)), key=lambda r: r.start) if without else None
    if face:
        (start, *at), shown = face.keys[0][0], face.keys[2]
        film.records.append(replace(face, start=FACE_COMES[0], end=shown[-1][0], keys=[[(FACE_COMES[0], *at)], [], [(t, v) for t, (_, v) in zip(FACE_COMES, (shown[0], shown[-1]))], []]))
    for a in native.animations:
        a.records = []
    native.animations[HOW_TO_PLAY] = film
    R.trimmed(native, before)


BUILD = {S.CONTAINER: credits, 192: how_to_play}
