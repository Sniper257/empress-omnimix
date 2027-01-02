#!/usr/bin/env python3
"""Everything from an arcade IIDX install into MEGAMIX in one go.

  py arcade_import.py CONTENTS MEGAMIX [--style 17-33] [--jobs N] [--skip-skins] [--skip-songs] [--skip-movies]
                     [--skip-voices] [--skip-music] [--skip-previews]
  py arcade_import.py CONTENTS MEGAMIX --only movies,skins,previews,voices,music      (any of them)

CONTENTS is the game's contents folder (the one holding data/ and data_mods/), MEGAMIX your built MEGAMIX folder.
In order:
  1. songs: arcade_batch.py with the song lists found under CONTENTS (data_mods' music_omni.bin first, then
     data/info's music_data.bin), installed into MEGAMIX (--install, which also puts the style folders newest
     first); the work folder lets a stopped run go on
  2. the wheel titles of songs converted in an earlier lettering (wheel_titles.py), charge note sprites into MEGAMIX/holds, note skins (notesNN.ifs) into MEGAMIX/skins/notes, judgement skins (judgeNN.ifs) into MEGAMIX/skins/judge,
     note explosions (expNN.ifs), lane covers (laneNNN.ifs) and lane beams (beamNN.ifs) into
     MEGAMIX/custom (explosion_packs.py, lane_covers.py, lane_beams.py)
     and, with --older, the play frames of the SIRIUS, Resort Anthem and Lincle arcades into MEGAMIX/skins/frames and
     SIRIUS's song select into MEGAMIX/skins/menus
  3. folder voices for the installed style folders (arcade_voices.py) into MEGAMIX/voices
     and the arcade's song select music (select_music.py) into MEGAMIX/music
  4. background movies for the installed songs (arcade_movie.py; needs ffmpeg)
A part left out keeps what is installed. Then rebuild the launcher cache if you use one. Other options are passed on to arcade_batch.py.
"""
import argparse
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
EXTRAS = ('movies', 'skins', 'previews', 'voices', 'music')
RESORT_FILES = 'mselect.bin', 'mlist.bin', 'common.bin'     # of Resort Anthem's song select (resort_menus.py)
sys.path.insert(0, str(HERE))
if not (HERE / 'hold_sprites.py').is_file():          # the repo: tools/holds beside tools/release
    sys.path.append(str(HERE.parent / 'holds'))


def contents_folder(chosen):
    """The folder with the arcade's data folder in it, from that one, its data, the one above (the whole game's) or the one above
    that; the chosen one itself without any."""
    chosen = Path(chosen)
    if (chosen / 'data').is_dir():
        return chosen
    if chosen.name.lower() == 'data' and chosen.is_dir():
        return chosen.parent
    if (chosen / 'contents' / 'data').is_dir():
        return chosen / 'contents'
    below = [p.parent for p in sorted(chosen.glob('*/contents/data')) if p.is_dir()] if chosen.is_dir() else []
    return below[0] if len(below) == 1 else chosen


def music_lists(contents):
    """The arcade's song lists, the omnimix ones first (arcade_batch --music: the preferred first)."""
    omni = sorted(contents.glob('data_mods/*/info/*/music_omni.bin')) + sorted(contents.glob('data_mods/*/info/music_omni.bin'))
    base = sorted(contents.glob('data/info/*/music_data.bin')) + sorted(contents.glob('data/info/music_data.bin'))
    return omni + base


def system_versions(contents):
    """[(version, folder)] of CONTENTS's data/sound/system/<n> folders (menu music, narrator voices), the newest
    version's first: folder n goes with data/info/<n>'s song list (0 if it has none), and which holds the newest moves
    (ZINRAI's own are in 0, SPARKLE SHOWER's in 1 beside PINKY CRUSH's in 0)."""
    import struct
    system = Path(contents) / 'data' / 'sound' / 'system'
    folders = sorted(p for p in system.iterdir() if p.is_dir() and p.name.isdigit()) if system.is_dir() else []

    def version(folder):
        try:
            with open(Path(contents) / 'data' / 'info' / folder.name / 'music_data.bin', 'rb') as f:
                return struct.unpack('<4sI', f.read(8))[1]
        except (OSError, struct.error):
            return 0
    return sorted(((version(p), p) for p in folders), key=lambda x: (-x[0], int(x[1].name)))


def system_folders(contents):
    """system_versions' folders."""
    return [p for _, p in system_versions(contents)]


def older_graphics(folder):
    """The folder of the SIRIUS, Resort Anthem or Lincle arcade's play frames (gmframe0..) in or below the one given, or None."""
    below = [d + sys for sys in ('graph_data/sys/', 'graphic/') for d in ('', 'data/', '*/data/', '*/*/data/')]
    for above in ['', 'sys/'] + below:
        for tail in ('gmframe0/0.gcz', 'gmframe0.bin'):
            for found in sorted(Path(folder).glob(above + tail)):
                return found.parents[tail.count('/')]
    return None


def sirius_graphics(folder):
    """older_graphics of a SIRIUS arcade's folder, None for others: DE_17 is a picture no other's song select has."""
    source = older_graphics(folder)
    select = source / 'mselect' / 'system.idx' if source else None
    return source if select and select.is_file() and b'\0DE_17\0' in select.read_bytes() else None


def resort_graphics(folder):
    """older_graphics of a Resort Anthem arcade's folder, None for others: SIRIUS's screens are folders, Lincle's sys is named graphic."""
    source = older_graphics(folder)
    return source if source and source.name != 'graphic' and all((source / f).is_file() for f in RESORT_FILES) else None


def lincle_graphics(folder):
    """older_graphics of a Lincle arcade's folder, None for others."""
    source = older_graphics(folder)
    return source if source and source.name == 'graphic' and all((source / f).is_file() for f in RESORT_FILES) else None


def home_graphics(home, folder):
    """older_graphics of a folder of this home game's arcade, None for others."""
    return {'sirius': sirius_graphics, 'resort_anthem': resort_graphics, 'lincle': lincle_graphics}[home.key](folder)


def need_packages(*modules):
    import importlib.util
    missing = [m for m in modules if importlib.util.find_spec(m) is None]
    if missing:
        sys.exit('Python packages missing (%s). In the OMNIMIX folder, run once:\n'
                 '  py -m pip install -r requirements-arcade.txt' % ', '.join(missing))


def titles_and_holds(contents, megamix, work, made, older=(), infinitas=None, later=None):
    """What every installation needs of the skins: its songs' titles (but for those just made; those of the Resort Anthem
    and Lincle arcades where their data is given), the styles' logos and the charge notes."""
    lists = music_lists(contents)
    if lists:
        import arcade_songdb
        import wheel_titles
        print('== song titles')
        songs = arcade_songdb.build(lists)
        wheel_titles.redraw(contents, megamix, work, songs, made=made)
        import older_titles
        found = older_titles.titles(older)
        if found:
            older_titles.apply(found, megamix, work, songs, older_titles.titles([later]) if later else None)
    import arcade_batch
    import style_logos
    print('== the styles\' logos')
    style_logos.build(contents, megamix, infinitas)
    print('== charge notes')
    arcade_batch.install_holds(megamix, arcade_batch.hold_sprites(megamix, None, contents, work))


def resort_look(contents, older, megamix, work, disc=None):
    """Resort Anthem as a PS2 game: its own menus and play frames, and no other skins."""
    import home_page
    import older_frames
    import resort_items
    import resort_menus
    import resort_popups
    import resort_screens
    print('== Resort Anthem\'s menus and play frames')
    for folder in older:
        if resort_menus.build(folder, megamix, home=True, disc=disc):
            older_frames.build(folder, megamix)
            resort_items.build(folder, megamix)
            resort_popups.build(folder, megamix)
            home_page.build(contents, resort_screens.Arts.of(resort_menus.resort_graphics(folder)), 'resort_anthem', megamix, work)


def lincle_look(contents, older, megamix, work, disc=None, own=None):
    """Lincle as a PS2 game: its own menus and play frames, and no other skins."""
    import home_page
    import lincle_customize
    import lincle_menus
    import lincle_popups
    import lincle_screens
    import older_frames
    print('== Lincle\'s menus and play frames')
    for folder in older:
        if lincle_graphics(folder):
            lincle_menus.build(folder, megamix, home=True, disc=disc, own=own)
            older_frames.build(folder, megamix)
            lincle_customize.build(folder, megamix)
            lincle_popups.build(folder, megamix)
            home_page.build(contents, lincle_screens.Arts.of(lincle_graphics(folder)), 'lincle', megamix, work)


def sirius_look(contents, older, megamix, work, picture=None, sprites=None, disc=None):
    """SIRIUS as a PS2 game: SIRIUS's own menus and play frames, and no other skins."""
    import older_frames
    import sirius_items
    import sirius_menus
    import sirius_page
    import sirius_popups
    print('== SIRIUS\'s menus and play frames')
    for folder in older:
        if sirius_menus.build(folder, megamix, picture=picture, sprites=sprites, disc=disc):
            older_frames.build(folder, megamix)
            sirius_items.build(folder, megamix)
            sirius_popups.build(folder, megamix)
            sirius_page.build(contents, folder, megamix, work)


def every_skin(contents, older, megamix, sprites=None, disc=None):
    import explosion_packs
    import judge_skins
    import lane_beams
    import lane_covers
    import lincle_menus
    import note_skins
    import older_frames
    import resort_menus
    import sirius_menus
    print('== note skins')
    note_skins.main([str(megamix / 'skins' / 'notes'), str(contents)])
    print('== judgement skins')
    judge_skins.main([str(megamix / 'skins' / 'judge'), str(contents)])
    for name, part, more in ('note explosions', explosion_packs, {}), ('lane covers', lane_covers, {'older': older}), ('lane beams', lane_beams, {}):
        print('== ' + name)
        part.build(contents, megamix, **more)
    print('== menus of EMPRESS')
    sirius_menus.empress(megamix)
    for folder in older:
        print('== play frames')
        older_frames.build(folder, megamix)
        sirius_menus.build(folder, megamix, sprites=sprites, disc=disc, gallery=False)       # OMNIMIX has no GALLERY (offdisc/launcher/modes.h)
        for menus in resort_menus, lincle_menus:
            menus.build(folder, megamix)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('contents', type=Path, help="the arcade's contents folder")
    p.add_argument('megamix', type=Path, help='your MEGAMIX folder')
    p.add_argument('--skip-songs', action='store_true', help='only the skins and movies')
    p.add_argument('--skip-skins', action='store_true', help='no note skins, judgement skins, explosions or lane covers')
    p.add_argument('--skip-movies', action='store_true', help='no background movies')
    p.add_argument('--skip-voices', action='store_true', help='no arcade folder voices')
    p.add_argument('--skip-music', action='store_true', help='no arcade song select music')
    p.add_argument('--skip-previews', action='store_true', help='no song wheel previews')
    p.add_argument('--only', type=lambda s: s.split(','), metavar='PART,...', help='just these, for the songs already there: ' + ', '.join(EXTRAS))
    p.add_argument('--older', type=Path, action='append', default=[], metavar='FOLDER',
                   help="the SIRIUS, Resort Anthem or Lincle arcade's folder, for its play frames (older_frames.py) and "
                        "menu music (older_sounds.py); repeatable")
    p.add_argument('--gallery-picture', type=Path, metavar='FILE', help='a picture of your own for place 48 of SIRIUS PS2\'s gallery (sirius_gallery.py)')
    p.add_argument('--infinitas-logo', type=Path, metavar='FILE', help='a picture of INFINITAS\'s logo, for SIRIUS PS2\'s home version songs on song select (style_logos.py)')
    p.add_argument('--party-sprites', type=Path, metavar='FOLDER', help='PNGs of your own for two characters of SIRIUS PS2\'s PARTY MODE: iroha.png, lilina.png, or by expression, iroha_kihon.png (sirius_party.py)')
    p.add_argument('--qpro-pictures', type=Path, metavar='FOLDER', help='PNGs of your own for the Qpro parts of LINCLE PS2 that have none (lincle_qpro_own.py)')
    p.add_argument('--disc', type=Path, metavar='ISO', help='EMPRESS\'s first disc, for the page about a bright room before the title of an arcade as a PS2 game (sirius_warning.py)')
    p.add_argument('--fit-dvd', action='store_true', help='an arcade as a PS2 game (home_games.py): small enough for a DVD (dvd_size.py)')
    p.add_argument('--resort', type=Path, metavar='FOLDER', help="the Resort Anthem arcade's folder: its movies, titles and title cards for the songs it has (older_titles.py), where --older does not name it")
    p.add_argument('--notes', type=Path, metavar='FOLDER', help="the Lincle arcade's folder, for SIRIUS or Resort Anthem as a PS2 game: its kinds of notes to choose under CUSTOMIZE (note_choices.py)")
    p.add_argument('--best', action='store_true', help='an arcade as a PS2 game: room for a dual-layer DVD without its additional songs, for whole music and better movies')
    p.add_argument('--dual-layer', action='store_true', help='an arcade as a PS2 game: also the songs of its second list (sirius-ps2-dl.txt, resort-ps2-dl.txt, lincle-ps2-dl.txt), folders by style, room for a dual-layer DVD')
    p.add_argument('--out', type=Path, help='work folder (default MEGAMIX/arcade-batch)')
    a, batch_args = p.parse_known_args(argv)
    if a.only:
        if set(a.only) - set(EXTRAS):
            p.error('--only: any of ' + ', '.join(EXTRAS))
        a.skip_songs = True
        for part in EXTRAS:
            setattr(a, 'skip_' + part, part not in a.only)
    contents, megamix = contents_folder(a.contents.absolute()), a.megamix.absolute()
    work = (a.out or megamix / 'arcade-batch').absolute()
    batch_args += ['--out', str(work)]
    if not (contents / 'data').is_dir():
        sys.exit('%s has no data folder in it or in its contents folder: give the arcade\'s folder' % contents)
    if not (megamix / 'EMPRESS').is_dir():
        sys.exit('%s is not a MEGAMIX folder (no EMPRESS folder)' % megamix)
    need_packages('numpy', 'PIL', 'fontTools', 'numba')

    import dvd_size
    import home_games
    a.fit_dvd |= a.best
    limit = dvd_size.DUAL_LAYER if a.dual_layer or a.best else dvd_size.LIMIT
    lowered = (limit if a.fit_dvd else dvd_size.enabled(megamix) and dvd_size.limit(megamix)) == dvd_size.LIMIT

    if a.fit_dvd and not a.skip_movies:
        import arcade_movie
        arcade_movie.put_away(megamix, work, limit)

    made = ()
    if not a.skip_songs:
        import arcade_batch
        lists = music_lists(contents)
        if not lists and '--db' not in batch_args:
            sys.exit('no music_data.bin under %s/data/info: give --db arcade-songs.json' % contents)
        music = [] if '--db' in batch_args else [x for f in lists for x in ('--music', str(f))]
        print('== songs (%s)' % ', '.join(str(f.relative_to(contents)) for f in lists) if music else '== songs')
        home = home_games.of_list(batch_args)
        if home:
            batch_args += ['--only-listed'] + (['--black-anothers', str(a.disc)] if a.disc else [])
            batch_args += ['--party-list', str(HERE / home.more), '--style-folders'] if a.dual_layer else []
        if home is home_games.SIRIUS:                    # the others' songs keep the omnimix's charts, sounds and levels
            import sirius_charts
            sounds = sirius_charts.folder(a.older)
            batch_args += ['--levels-of-2009'] + (['--charts-of', str(sounds)] if sounds else [])
        batch_args += [] if lowered else ['--whole-music']
        made = arcade_batch.main([str(contents), str(megamix), '--install'] + music + batch_args) or ()

    if a.fit_dvd or dvd_size.enabled(megamix):
        print('== DVD size')
        dvd_size.drop(megamix, limit=limit if a.fit_dvd else None)
        if lowered:
            import stream_rate
            stream_rate.lower_all(megamix, kept=work / 'music at 32 kHz')

    home, older = home_games.home_of(megamix), [a.resort] * bool(a.resort) + a.older
    if not a.skip_skins or home and not a.only:
        titles_and_holds(contents, megamix, work, made, older, a.infinitas_logo, a.notes)
        if home is home_games.RESORT:
            resort_look(contents, older, megamix, work, a.disc)
        elif home is home_games.LINCLE:
            lincle_look(contents, older, megamix, work, a.disc, a.qpro_pictures)
        elif home:
            sirius_look(a.contents, a.older, megamix, work, a.gallery_picture, a.party_sprites, a.disc)
        else:
            every_skin(contents, a.older, megamix, a.party_sprites, a.disc)
            import choice_art
            print('== the pictures of CUSTOMIZE')
            choice_art.build(megamix)
            import sirius_boxes
            sirius_boxes.build(megamix)
        if home:
            import note_choices
            note_choices.build(next(filter(None, map(lincle_graphics, [a.notes] * bool(a.notes) + older)), None), megamix, home.look, home.name)
        import select_music
        select_music.look_banks(megamix)

    if not a.skip_voices:
        import arcade_voices
        print('== folder voices')
        arcade_voices.build(contents, megamix, a.older if home is home_games.SIRIUS or not home else older)

    if not a.skip_music and not home:                        # its look has SIRIUS's own
        import select_music
        print('== song select music')
        select_music.build_all(megamix, [contents] + a.older)

    if not a.skip_previews:
        import previews
        print('== song previews')
        previews.build(contents, megamix, work)

    if not a.skip_movies:
        import arcade_movie
        import older_titles
        resort = older_titles.folder(older)
        print('== movies')
        arcade_movie.main([str(contents), str(megamix)] + (['--older', str(resort)] if resort else [])
                          + (['--discs', str(a.disc)] if home and a.disc else []) + ['--sets', str(work)])

    print('done: rebuild the launcher cache before playing if you use one')


def run(argv):
    """main(), with plain words for a drive that is gone: a USB disk asleep or unplugged."""
    try:
        main(argv)
    except OSError:
        if not argv or Path(argv[0]).is_dir():
            raise
        sys.exit('The arcade folder is gone: %s. Its drive was unplugged or went to sleep. Connect it and press Start '
                 'again: what is done is kept.' % argv[0])


if __name__ == '__main__':
    run(sys.argv[1:])
