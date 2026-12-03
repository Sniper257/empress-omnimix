import arcade_movie as M


def test_set_movie_replaces_the_line(tmp_path):
    (tmp_path / 'song.txt').write_text('name x\narcade 19006\nF 58 4 old.mpg\nF c8 4 spa.bin\n', encoding='utf-8')
    M.set_movie(tmp_path, '/movies/19po.mpg')
    assert (tmp_path / 'song.txt').read_text(encoding='utf-8').splitlines() == [
        'name x', 'arcade 19006', 'F c8 4 spa.bin', 'F 58 4 /movies/19po.mpg']


def test_installed_and_movie_files(tmp_path):
    song = tmp_path / 'm' / 'songs' / 'style' / 'anagrams'
    song.mkdir(parents=True)
    (song / 'song.txt').write_text('name ANAGRAMS\narcade 19006\n', encoding='utf-8')
    assert M.installed(tmp_path / 'm') == {19006: song}
    movie = tmp_path / 'c' / 'data' / 'movie'
    mod = tmp_path / 'c' / 'data_mods' / 'omnimix_32' / 'movie'
    movie.mkdir(parents=True)
    mod.mkdir(parents=True)
    for p in (movie / '19po.mp4', movie / '26036.wmv', mod / '26036.mp4'):
        p.write_bytes(b'')
    assert M.movie_files(tmp_path / 'c') == {'19po': movie / '19po.mp4', '26036': mod / '26036.mp4'}
