"""The Resort Anthem arcade's explosions, turntables and lane covers that EMPRESS has not, and the light of held notes, as packs for the launcher's custom/catalog.txt, which
CUSTOMIZE offers in its PS2 game (resort_customize.py)."""
import sirius_items
from resort_customize import RESORT, burst, cover, discs

PACK, COVER_PACK, MARK = 60, 490, 'resort_'             # custom_art.h RESORT_ART_ID, RESORT_COVER_ID


LIGHTS, LIGHT_FRAMES = ('siro', 'ao', 'scr'), 24        # of held notes, the arcade's only one; its last frame is the first again


def light(arts, kind):
    """Its middle is at 0, 0, as SIRIUS's."""
    animation = arts('lnote00').animation('lnote00_lo_%s_push' % kind, last=LIGHT_FRAMES, hold=False)
    animation.records = [r.moved(-r.pivot[0], -r.pivot[1]) for r in animation.records]
    return animation


def made(source, megamix, offer, mark, pack, cover_pack, label):
    """The packs' lines beside those of others in the catalogue; pack, cover_pack: the first numbers of its explosions and turntables, and
    of its covers. Whether the arcade's folder has them all."""
    import resort_screens
    if not source or not all((source / (name + '.bin')).is_file() for name in (*offer.files, 'lnote00')):
        return False
    arts = resort_screens.Arts(lambda name: (source / (name + '.bin')).read_bytes())
    numbered = lambda n: '%s %d' % (label, n + 1)
    sirius_items.catalogued(megamix, mark, [
        (0, sirius_items.X.HOLD_ID, 'HELD NOTES', sirius_items.held([light(arts, kind) for kind in LIGHTS])),
        *((1, pack + k, numbered(k), sirius_items.explosion(burst(arts, n))) for k, n in enumerate(offer.explosions)),
        *((sirius_items.TURN_KIND, pack + k, numbered(k), sirius_items.turntable(discs(arts, n))) for k, n in enumerate(offer.turntables)),
        *((kind, n, numbered(n - cover_pack), (data, 1, (0, 0))) for kind, n, data in sirius_items.covers([cover(arts, n) for n in offer.covers], megamix, cover_pack))])
    return True


def build(folder, megamix, progress=print):
    from arcade_import import resort_graphics
    if made(resort_graphics(folder), megamix, RESORT, MARK, PACK, COVER_PACK, 'RESORT ANTHEM'):
        progress('Resort Anthem\'s explosions, turntables and lane covers, light of held notes: made')
