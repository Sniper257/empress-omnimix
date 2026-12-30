"""The Resort Anthem arcade's explosions, turntables and lane covers that EMPRESS has not, and the light of held notes, as packs for the launcher's custom/catalog.txt, which
CUSTOMIZE offers in its PS2 game (resort_customize.py)."""
import sirius_items
from resort_customize import COVERS, EXPLOSIONS, TURNTABLES, burst, cover, discs

PACK, COVER_PACK, MARK = 60, 490, 'resort_'             # custom_art.h RESORT_ART_ID, RESORT_COVER_ID


LIGHTS, LIGHT_FRAMES = ('siro', 'ao', 'scr'), 24        # of held notes, the arcade's only one; its last frame is the first again


def light(arts, kind):
    """Its middle is at 0, 0, as SIRIUS's."""
    animation = arts('lnote00').animation('lnote00_lo_%s_push' % kind, last=LIGHT_FRAMES, hold=False)
    animation.records = [r.moved(-r.pivot[0], -r.pivot[1]) for r in animation.records]
    return animation


def build(folder, megamix, progress=print):
    """The packs' lines beside those of others in the catalogue."""
    from arcade_import import resort_graphics
    import resort_screens
    source = resort_graphics(folder)
    names = [name % n for name, numbers in (('exp%02d', EXPLOSIONS), ('turn%02d', TURNTABLES), ('lane%03d', COVERS)) for n in numbers] + ['lnote00']
    if not source or not all((source / (name + '.bin')).is_file() for name in names):
        return
    arts = resort_screens.Arts(lambda name: (source / (name + '.bin')).read_bytes())
    label = lambda n: 'RESORT ANTHEM %d' % (n + 1)
    sirius_items.catalogued(megamix, MARK, [
        (0, sirius_items.X.HOLD_ID, 'HELD NOTES', sirius_items.held([light(arts, kind) for kind in LIGHTS])),
        *((1, PACK + k, label(k), sirius_items.explosion(burst(arts, n))) for k, n in enumerate(EXPLOSIONS)),
        *((sirius_items.TURN_KIND, PACK + k, label(k), sirius_items.turntable(discs(arts, n))) for k, n in enumerate(TURNTABLES)),
        *((kind, pack, label(pack - COVER_PACK), (data, 1, (0, 0))) for kind, pack, data in sirius_items.covers([cover(arts, n) for n in COVERS], megamix, COVER_PACK))])
    progress('Resort Anthem\'s explosions, turntables and lane covers, light of held notes: made')
