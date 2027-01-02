#!/usr/bin/env python3
"""EMPRESS's menus with the pictures, animations and sounds of the Resort Anthem arcade -> MEGAMIX/skins/menus/resort_anthem.

  py resort_menus.py RESORT_ANTHEM_FOLDER MEGAMIX

The screens: resort_screens.py and what it names, the same ones in OMNIMIX and in the PS2 game. OMNIMIX's song select differs by its four
difficulties (resort_select.py), whose boxes are drawn here at the places of sirius_menus.py; it has no STORY, no courses and no gallery.
Nothing of either game ships.
"""
import argparse
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import native_anim as N  # noqa: E402
import sirius_club  # noqa: E402
import resort_gallery  # noqa: E402
import resort_globe as globe  # noqa: E402
import resort_home  # noqa: E402
import resort_icon  # noqa: E402
import resort_launcher  # noqa: E402
import resort_messages  # noqa: E402
import resort_screens as screens  # noqa: E402
import resort_select as select  # noqa: E402
import resort_sounds as sounds  # noqa: E402
import resort_story  # noqa: E402
import resort_story_play  # noqa: E402
import sirius_menus as M  # noqa: E402
import sirius_warning  # noqa: E402
from arcade_import import RESORT_FILES as FILES, resort_graphics  # noqa: E402
from resort_screens import sliced  # noqa: E402

OUT = 'skins/menus/resort_anthem'
TRACK = 590, 75

# the boxes in the pictures of the difficulties: in the bar, x (84 x 39 at y 19); lit, with a glow round them
BAR_BOXES = {'normal': 11, 'hyper': 101, 'another': 191, 'veasy': 11, 'easy': 101, 'hard': 191}
LIT_BOX = 26, 26, 110, 65
WORD = 2, 25, 44, 37                                    # the name in a box
BEGINS = 'veasy', 'easy', 'hard'                        # BEGINNER's three
PLATES = {56: 'normal', 55: 'hyper', 53: 'another', **dict(zip((52, 57, 58), BEGINS))}
PLATE = M.BOX, 54


def box(image, word=None, hue=None):
    """A difficulty's box, narrower and higher, its name under the level."""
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
    """A chosen difficulty's."""
    if name == 'leggendaria':
        return box(lit_box(arcade, 'another'), M.lettering('LEGGENDARIA', (0, 0, 0), (235, 200, 255), .8), M.PURPLE)
    return box(lit_box(arcade, name))


def lit_box(arcade, name):
    return arcade.image('diff_' + name).crop(LIT_BOX)


LARGE_L = 20, 43, 5                                      # LEGGENDARIA's first letter: its width, height and stroke, as the N's of NORMAL


def chosen_word(arts, size):
    """LEGGENDARIA as the arcade writes a difficulty after the choice: a large letter and small ones, from black to its colour."""
    import numpy as np
    from PIL import Image
    (wide, high), rest = size, arts.titles.slim('EGGENDARIA', 15)
    mask, (across, down, stroke) = Image.new('L', size), LARGE_L
    mask.paste(255, (0, 0, stroke, down))
    mask.paste(255, (0, down - stroke, across, down))
    mask.paste(rest.getchannel('A').resize((min(wide - across - 1, rest.width), rest.height), Image.LANCZOS), (across + 1, down - rest.height))
    share = np.linspace(0, 1, high)[:, None, None]
    out = Image.fromarray(np.broadcast_to(np.array((84, 0, 112)) * share, (high, wide, 3)).astype(np.uint8)).convert('RGBA')
    out.putalpha(mask)
    return out


def decide(arcade):
    from PIL import Image
    return M.centred(arcade.image('diff_icon').resize((36, 24), Image.LANCZOS), (80, 24))


def dark(arcade, name):
    x = BAR_BOXES[name]
    return arcade.image('dif_bg_begin' if name in BEGINS else 'dif_bg').crop((x, 19, x + 84, 58))


def panel(arcade, names):
    """The black bar with the boxes that are not chosen, as far round them as the arcade's."""
    x = BAR_BOXES['normal']
    out = sliced(arcade.image('dif_bg').crop((0, 0, 200, 16)).resize((200, 62)), (x + M.PITCH * (len(names) - 1) + M.BOX + 9, 62), 8)
    for name in names:
        if name == 'leggendaria':
            out.alpha_composite(box(dark(arcade, 'another'), M.lettering('LEGGENDARIA', (255,) * 3, (60, 0, 80), .8), M.PURPLE), (x, 4))
        else:
            out.alpha_composite(box(dark(arcade, name)), (x, 4))
        x += M.PITCH
    return out


def panel_at(arcade, names):
    return panel(arcade, names), (M.FIRST - BAR_BOXES['normal'], M.PANEL[1])


def score_window(native, arcade):
    """Container 302."""
    window = arcade.image('sco_data_w')
    window.putalpha(window.getchannel('A').point(lambda v: min(255, v * 5 // 4)))
    M.score_windows(native, window, *(arcade.image(n) for n in ('sco_data_font', 'dj_level', 'sco_data_djlv')))


# the clear lamps at a row's left end, whole and as the 1P and the 2P side's half. The launcher makes 6, 11 and 17 from the
# red ones, for LEGGENDARIA
LAMPS = {**{n: colour for n, colour in enumerate(('red', 'orange', 'blue', 'white', 'green'), 1)},
         **{first + n: colour + side for first, side in ((8, '_1p'), (14, '_2p')) for n, colour in ((0, 'red'), (1, 'orange'), (2, 'blue'), (5, 'green'))}}


def story(originals, data, ssp, megamix, progress):
    """{file: bytes}: STORY's screens, play screen and sounds."""
    source = data / 'graph_data' / 'sys'
    arts = screens.Arts.of(source)
    arts.there = lambda name: (source / (name + '.bin')).is_file()
    told = resort_story.scripts(data)
    made = resort_story.made(originals[resort_story.MOULD], arts, data, told, N.Native(originals[resort_story.KEYS]), lambda step: progress('resort anthem menus: ' + step))
    made.update(resort_story_play.made(originals[resort_story_play.P.PLACE], arts))
    if ssp:
        made.update((name + '.snd', bank) for name, bank in sounds.story(ssp, megamix, [resort_story.effects(script) for script in told.values()]).items())
    return made


ROW_LIGHT = 255, 176, 40                                # of a song that was won: the orange of the arcade's chosen row


def build(folder, megamix, progress=print, home=False, disc=None):
    """Whether the folder is Resort Anthem's. home: as its PS2 game, with what OMNIMIX does without (resort_screens.ONLY_PS2); disc: the image
    of EMPRESS's first disc (sirius_warning.py)."""
    source = resort_graphics(folder)
    if not source:
        return False
    from PIL import Image
    page = sirius_warning.page(disc) if disc else None

    def at_home(made, originals):
        """What the PS2 game has besides."""
        row = M.T.Container(originals[0]).sprite(M.ROW)[:2]
        light = Image.new('RGBA', row)
        light.paste(arts('mlist').image('listb').resize(row))
        made[M.UNLOCKED] = M.style_logos.packed([M.glowing((*row, list(light.getdata())), ROW_LIGHT)])
        try:
            art = arts('title')
            made.update({M.SAVE_ICON: resort_icon.icon(art), M.LAUNCHER: resort_launcher.picture(art)})
        except M.FAILURES as e:
            progress('resort anthem menus: without the save file\'s icon and the START page (%s)' % (str(e) or type(e).__name__))
        try:
            made.update(story(originals, data, ssp, megamix, progress))
        except M.FAILURES as e:
            progress('resort anthem menus: without STORY (%s)' % (str(e) or type(e).__name__))
        try:
            made.update(M.evened({M.PS2 % 303: made[M.PS2 % 303], **select.others(originals[303], arts)}))
        except M.FAILURES as e:
            progress('resort anthem menus: song select of the EXTRA STAGE and of STORY (%s)' % (str(e) or type(e).__name__))

    def make(originals, _):
        made = screens.made(originals, arts, progress, page, home=home)
        try:
            made[M.PS2 % globe.CONTAINER] = globe.container(originals[globe.CONTAINER], source.parent / globe.FOLDER)
        except M.FAILURES as e:
            progress("resort anthem menus: mode select without the 3D background (%s)" % (str(e) or type(e).__name__))
        try:
            if not ssp:
                raise FileNotFoundError('no sys_sound.ssp in %s' % data)
            made.update(('%s.snd' % n, sound) for n, sound in sounds.made(ssp, megamix, home=home).items())
        except M.FAILURES as e:
            progress("resort anthem menus: EMPRESS's sounds (%s)" % (str(e) or type(e).__name__))
        if home:
            at_home(made, originals)
        return made
    data = source.parent.parent
    arts = screens.Arts.of(source)
    island, ssp = source.parent / sirius_club.ISLAND, sounds.find(data)
    files = [source / f for f in FILES] + [source / (name + '.bin') for name in dict.fromkeys((*screens.FILES, *resort_home.FILES, *resort_gallery.FILES))] + ([ssp, ssp.with_name('sys_ending.2dx')] if ssp else [])
    if home:
        files += resort_story.files(data) + [source / (name + '.bin') for name in resort_story_play.FILES]
    scripts = (__file__, *sorted(HERE.glob('resort_*.py')), *sorted(HERE.glob('sirius_*.py')), *(m.__file__ for m in (screens.afp_native, globe.G, sounds.older_sounds, sounds.select_music, sounds.keysound_bank)))
    M.converted('resort anthem', megamix, OUT, [*(f for f in files if f.is_file()), *M.inside(island), *M.inside(source.parent / globe.FOLDER)], scripts,
                {sirius_club.CONTAINER: lambda: sirius_club.model(island)}, make, progress,
                (*screens.builders(home), globe.CONTAINER, resort_story.MOULD, resort_story.KEYS, resort_story_play.P.PLACE,
                 resort_gallery.CONTAINER, resort_gallery.MOULD, resort_messages.MESSAGES, *resort_messages.WINDOWS, sirius_warning.CONTAINER),
                b'home' * home + (page.tobytes() if page else b''))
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
