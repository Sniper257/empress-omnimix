import struct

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


def test_pack_jobs_shrink_only_a_480_movie_beside_an_oversized_bank(tmp_path):
    import hashlib
    import json
    def mpeg(path, width):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b'\x00\x00\x01\xb3' + bytes([width >> 4, (width & 15) << 4, width & 255, 0x13]) + bytes(64))
    songs = []
    for d, bank, width in (('big', M.PACK_BANK + 1, 480), ('small', M.PACK_BANK - 1, 480), ('narrow', M.PACK_BANK + 1, 240)):
        mpeg(tmp_path / 'a' / d / 'mv', width)
        (tmp_path / 'a' / d / 'bk').write_bytes(bytes(bank))
        txt = tmp_path / 'songs' / 'pack' / d / 'song.txt'
        txt.parent.mkdir(parents=True)
        txt.write_text('name X\nF e8 2 /a/%s/bk\nF ec 2 /a/big/bk\nF 58 4 /a/%s/mv\n' % (d, d), encoding='utf-8')
        songs.append({'dir': d, 'style': 'pack'})
    files = {'songs/pack/%s/song.txt' % s['dir']: {'sha256': hashlib.sha256((tmp_path / 'songs/pack' / s['dir'] / 'song.txt').read_bytes()).hexdigest()} for s in songs}
    (tmp_path / '.megamix').mkdir()
    (tmp_path / '.megamix/installed.json').write_text(json.dumps({'packages': {'p': {'songs': songs, 'files': files}}}))
    jobs, record = M.pack_jobs(tmp_path)
    assert [j['pack'] for j in jobs] == ['songs/pack/big/song.txt']
    assert record['songs/pack/big/song.txt']['movie'] == '/a/big/mv'
    M.set_movie(tmp_path / 'songs/pack/big', 'movie.mpg')
    (tmp_path / M.PACK_MOVIES).write_text(json.dumps(record))
    assert [j['src'] for j in M.pack_jobs(tmp_path)[0]] == [tmp_path / 'a/big/mv']   # found again through the record


def test_a_shrunk_movie_gets_a_240_record(tmp_path):
    record = bytearray(0x134)
    record[M.MOVIE_SIZE] = 2
    (tmp_path / 'record.bin').write_bytes(record)
    (tmp_path / 'song.txt').write_text('name X\nrecord record.bin\nF 58 4 movie.mpg\n', encoding='utf-8')
    M.set_small(tmp_path)
    text = (tmp_path / 'song.txt').read_bytes()
    assert text.split() == b'name X record record-240.bin F 58 4 movie.mpg'.split()
    assert (tmp_path / 'record.bin').read_bytes() == record                 # the pack's own file stays as released
    assert (tmp_path / M.SMALL_RECORD).read_bytes()[M.MOVIE_SIZE] == 0
    M.set_small(tmp_path)
    assert (tmp_path / 'song.txt').read_bytes() == text


def entry(delay):
    e = bytearray(2040)
    struct.pack_into('<h', e, M.DELAY_AT, delay)
    return bytes(e)


def test_movie_start_follows_empress_and_cuts_what_starts_too_early():
    assert [M.movie_start(entry(d)) for d in (0, -60, -120, 100, -220)] == \
        [(-2, 0), (-62, 0), (-122, 0), (98, 0), (-122, 100)]


def test_set_start_changes_only_the_start_and_a_reimport_keeps_it(tmp_path):
    import arcade_batch as B
    old, new = tmp_path / 'old', tmp_path / 'new'
    for d in (old, new):
        d.mkdir()
        (d / 'record.bin').write_bytes(bytes(range(256)) + bytes(0x34))
        (d / 'song.txt').write_text('name X\nrecord record.bin\n', encoding='utf-8')
    M.set_movie(old, 'movie.mpg')
    M.set_start(old, -2)
    a, b = bytes(range(256)) + bytes(0x34), (old / 'record.bin').read_bytes()
    assert b[0x60:0x62] == b'\xfe\xff' and a[:0x60] + a[0x62:] == b[:0x60] + b[0x62:]
    B.keep_movie(old)(new)
    assert (new / 'record.bin').read_bytes() == b


def test_resort_anthem_movies_go_by_todays_names(tmp_path):
    folder = tmp_path / 'movie'
    folder.mkdir()
    for name, size in (('1700.4', 1), ('0200.4', 1), ('Bo17d.4', 1), ('1801.4', 0)):
        (folder / name).write_bytes(bytes(size))
    assert M.older_movies(tmp_path) == {'17000': folder / '1700.4', '2000': folder / '0200.4', 'bo17d': folder / 'Bo17d.4'}
    assert M.fitted({'older': True}) == M.WHOLE and M.fitted({}) == M.FIT


def test_movies_of_songs_that_left_the_list_are_known(tmp_path):
    """From the dual-layer DVD's songs to the one-layer one's they stayed, and left no room for the others."""
    song = tmp_path / 'songs/sirius/one'
    song.mkdir(parents=True)
    (song / 'song.txt').write_text('F 58 4 /movies/disc-a-00-01.mpg\n', encoding='utf-8')
    (tmp_path / '.megamix').mkdir()
    M.dvd_size.save(tmp_path, {'movies': {'movies/disc-a-00-01.mpg': 1, 'movies/disc-a-00-02.mpg': 1}})
    assert M.unnamed(tmp_path) == {tmp_path / 'movies/disc-a-00-02.mpg'}
