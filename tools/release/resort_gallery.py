"""The gallery of Resort Anthem as a PS2 game (offdisc/gallery.c): 50 of the arcade's pictures for EMPRESS's 40, in its order there: those of
good results, the title, the sunset of its mode select, five of its skies and shores, the last boss's, those of SP's ranks and of DP's
dans, and ten places of STORY. Nobody is in them who is not in the results: the arcade's other pictures of people are mostly in swimwear."""
import sirius_gallery
import sirius_pictures

RESULTS = ('result_a', 'bg00'), ('result_aa', 'bg00'), ('result_aaa', 'bg00')           # containers 4, 8 and 5 (resort_screens.WHOLE)
SCENERY = ('dan_select', 'dan_select_bg'), ('mission_result', 'dj_mission_result_bg'), ('gameparts', '_close_bg_yashi'), ('djlevel', 'bg'), ('league', 'bg_image2')
SUNSET, BOSS = ('mode', 'mode_decide_bg'), ('result_boss_extra', 'bg00')
STORY = (('st_bg00', 'st_bg00'), ('st_bg01', 'st_bg01_a'), ('st_bg01', 'st_bg01_b'), ('st_bg04', 'st_bg04_a'), ('st_bg05', 'st_bg05_a'),
         ('st_bg06', 'st_bg06_a'), ('st_bg06', 'st_bg06_b'), ('st_bg06', 'st_bg06_d'), ('st_bg06', 'st_bg06_c'), ('st_bg09', 'st_bg09_c'))
FILES = tuple(dict.fromkeys(name for name, _ in (*RESULTS, *SCENERY, SUNSET, BOSS, *STORY)))
CONTAINER, MOULD = sirius_gallery.CONTAINER, sirius_gallery.MOULD
BACK, LOW, TOP, HERS = 0, 8, 9, (*range(69, 78), 11, 12)     # sprites: the backdrop, the frame's ends; her name, OK and EXIT
BUTTONS = 197, 82, 81                                   # a container with the PS2's buttons, these sprites of it
SPARKLES, SHOWN = 4, (0, 1)                             # animations: her stars; the screen coming in, and there
WINDOW, LOW_AT = (36, 62, 632, 404), 390                # where the picture of the lower end stands


def whole(image):
    """A picture in the middle of the screen, as wide as it: STORY's are half as high."""
    from PIL import Image
    width, height = sirius_pictures.SIZE
    image = image.convert('RGBA')
    if image.width > width:                             # the sunset is wider: its middle
        left = (image.width - width) // 2
        image = image.crop((left, 0, left + width, image.height))
    return sirius_gallery.drawn([(image, 0, (height - image.height) // 2)])


def pictures(arts):
    """(those that no result has, all by their places)"""
    from resort_home import title_picture
    from resort_screens import WHOLE
    take = lambda names: {name: whole(arts(name[0]).image(name[1])) for name in sorted(names)}       # a file at a time
    ranks = [WHOLE[n] for n in sirius_gallery.RANKS]
    got = take({*RESULTS, *SCENERY, SUNSET, BOSS, *STORY, *ranks})
    own = [title_picture(arts), *(got[name] for name in (SUNSET, *SCENERY, BOSS))]
    scenes = [got[name] for name in STORY]
    return own + scenes, [got[name] for name in RESULTS] + own + [got[name] for name in ranks] + scenes


def screen(original, home, buttons):
    """Container 199 in the arcade's look: it waits for a sheet that the game brings, so its pictures are painted where hers are.
    buttons: a container with the PS2's buttons, and which of its sprites they are."""
    import native_anim as N
    import resort_home
    from native_anim import ANIMATION, SPRITE
    page = home.page(('GALLERY',), WINDOW, buttons)
    painted = {BACK: page, LOW: page.crop((0, LOW_AT, 640, 480)), TOP: page.crop((0, 0, 640, 64))}
    data = N.repainted(sirius_gallery.with_row(original, N), resort_home.own_colours, painted, range(3))

    def change(sprites, animations):
        gone = {id(sprites[n]) for n in HERS} | {id(animations[SPARKLES])}
        for n in SHOWN:
            animations[n].records = [r for r in animations[n].records if r.kind not in (SPRITE, ANIMATION) or id(r.what) not in gone]
    return N.reanimated(data, change)


def made(originals, arts):
    """{file or container: bytes}"""
    import native_anim as N
    import resort_home
    import sirius_menus as M
    free = N.Native(originals[BUTTONS[0]])
    files = pictures(arts)
    gallery = screen(originals[CONTAINER], resort_home.Home(arts), (free, *BUTTONS[1:]))
    return sirius_gallery.filled(gallery, originals[MOULD], *files, N, lambda image: M.bluer(image, resort_home.own_colours))
