"""The gallery of Lincle as a PS2 game (offdisc/gallery.c): 50 of the arcade's pictures for EMPRESS's 40, in its order there: its six
results by what was left of the gauge, the title, the rings behind its mode select, the four pictures of a secret song, then LINCLE
KINGDOM: its fourteen places and two of the enemies of twelve of them, larger than they stand there."""
import lincle_kingdom as K
import resort_gallery
import resort_home as H
import sirius_gallery

RESULTS = [('result_gaugelevel%d' % n, 'bg00') for n in range(1, 7)]           # containers 10 to 15 (lincle_screens.WHOLE)
SECRETS = [(name, 'bg00') for name in ('result_boss', 'result_boss_onemore', 'result_boss_extra', 'result_boss_onemore_basic')]
ENEMIES = ((0, (0, 1)), (1, (0, 1)), (2, (0, 1)), (3, (0, 1)), (4, (0, 2)), (5, (0, 1)),       # a place, which of those that wait there
           (7, (0, 2)), (8, (0, 1)), (9, (0, 2)), (10, (1, 2)), (11, (0, 3)), (12, (0, 2)))
SHOWN = [K.WAITING[place][0] + n for place, some in ENEMIES for n in some]      # their numbers, offdisc/gallery.c GALLERY_ENEMIES
LARGER, FEET = 2, 345                                   # how they stand on their picture


def alone(art, clip):
    """What a clip shows as it begins, cut out."""
    from PIL import Image, ImageChops
    dark, light = (H.picture(art, clip, 0, ground=Image.new('RGB', (640, 480), c)).convert('RGB') for c in ('black', 'white'))
    out = dark.convert('RGBA')
    out.putalpha(ImageChops.invert(ImageChops.difference(light, dark).convert('L')))
    return out.crop(out.getchannel('A').getbbox())


def enemy(arts, name, ground):
    from PIL import Image
    who = alone(arts('enemy_' + name), 'enemy_motion')
    who = who.resize((who.width * LARGER, who.height * LARGER), Image.LANCZOS)
    out = ground.copy()
    out.alpha_composite(who, ((out.width - who.width) // 2, max(0, FEET - who.height)))
    return out


def pictures(arts):
    """(those that no result has, all by their places)"""
    whole = lambda name: resort_gallery.whole(arts(name[0]).image(name[1]))
    places = [H.picture(arts('boss_phase%d' % (n // 7 + 1)), name, 0) for n, name in enumerate(K.BEHIND)]
    rings = sirius_gallery.drawn([(arts.rings().resize((640, 480)).convert('RGBA'), 0, 0)])
    grounds = (ground for place, some in ENEMIES for ground in [places[place]] * len(some))
    own = [H.title_picture(arts), rings, *map(whole, SECRETS), *places, *(enemy(arts, K.ENEMIES[n], ground) for n, ground in zip(SHOWN, grounds))]
    return own, [whole(name) for name in RESULTS] + own


def made(originals, arts):
    """{file or container: bytes}"""
    return resort_gallery.made(originals, arts, pictures)
