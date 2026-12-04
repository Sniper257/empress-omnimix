#!/usr/bin/env python3
"""Everything from an arcade IIDX install into MEGAMIX in one go.

  py arcade_import.py CONTENTS MEGAMIX [--style 17-33] [--jobs N] [--skip-skins] [--skip-songs] [--skip-movies]

CONTENTS is the game's contents folder (the one holding data/ and data_mods/), MEGAMIX your built MEGAMIX folder.
In order:
  1. songs: arcade_batch.py with the song lists found under CONTENTS (data_mods' music_omni.bin first, then
     data/info's music_data.bin), installed into MEGAMIX (--install); the work folder lets a stopped run go on
  2. note skins (notesNN.ifs) into MEGAMIX/skins/notes, judgement skins (judgeNN.ifs) into MEGAMIX/skins/judge
  3. background movies for the installed songs (arcade_movie.py; needs ffmpeg)
  4. style folders newest first (order_styles.py)
Then rebuild the launcher cache if you use one. Other options are passed on to arcade_batch.py.
"""
import argparse
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'holds'))


def music_lists(contents):
    """The arcade's song lists anywhere under its data and data_mods folders, the omnimix ones first (arcade_batch
    --music: the preferred first). Folder layouts differ between releases, so they are searched for by name."""
    contents = Path(contents)
    found = lambda name: sorted(p for top in ('data_mods', 'data') if (contents / top).is_dir()
                                for p in (contents / top).rglob(name))
    return found('music_omni*.bin') + found('music_data.bin')


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('contents', type=Path, help="the arcade's contents folder")
    p.add_argument('megamix', type=Path, help='your MEGAMIX folder')
    p.add_argument('--skip-songs', action='store_true', help='only the skins and the style order')
    p.add_argument('--skip-skins', action='store_true', help='no note or judgement skins')
    p.add_argument('--skip-movies', action='store_true', help='no background movies')
    a, batch_args = p.parse_known_args(argv)
    contents, megamix = a.contents.absolute(), a.megamix.absolute()
    if not (contents / 'data').is_dir():
        sys.exit('%s has no data folder: give the contents folder' % contents)
    if not (megamix / 'EMPRESS').is_dir():
        sys.exit('%s is not a MEGAMIX folder (no EMPRESS folder)' % megamix)

    if not a.skip_songs:
        import arcade_batch
        lists = music_lists(contents)
        if not lists and '--db' not in batch_args:
            sys.exit('no music_data.bin under %s/data/info: give --db arcade-songs.json' % contents)
        music = [] if '--db' in batch_args else [x for f in lists for x in ('--music', str(f))]
        print('== songs (%s)' % ', '.join(str(f.relative_to(contents)) for f in lists) if music else '== songs')
        arcade_batch.main([str(contents), str(megamix), '--install'] + music + batch_args)

    if not a.skip_skins:
        import judge_skins
        import note_skins
        print('== note skins')
        note_skins.main([str(megamix / 'skins' / 'notes'), str(contents)])
        print('== judgement skins')
        judge_skins.main([str(megamix / 'skins' / 'judge'), str(contents)])

    if not a.skip_movies:
        import arcade_movie
        print('== movies')
        arcade_movie.main([str(contents), str(megamix)])

    if (megamix / 'songs' / 'styles.txt').is_file() and (megamix / '.megamix' / 'installed.json').is_file():
        import order_styles
        print('== style order')
        order_styles.main([str(megamix)])
    print('done: rebuild the launcher cache before playing if you use one')


if __name__ == '__main__':
    main()
