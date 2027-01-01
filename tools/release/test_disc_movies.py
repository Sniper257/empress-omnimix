import shutil
import struct
import subprocess
from types import SimpleNamespace

import pytest

import arcade_batch as B
import arcade_movie as M
import disc_movies as V


def song(folder, extra=''):
    folder.mkdir(parents=True)
    record = bytearray(0x134)
    record[V.MOVING], record[V.BIG_BANK] = V.NONE, 1
    (folder / 'record.bin').write_bytes(record)
    (folder / 'song.txt').write_text('name X\nrecord record.bin\narcade 2000\nF e8 2 pack.bin#4+900\nF 58 4 movie.mpg\n' + extra, encoding='utf-8')
    return bytes(record)


def test_every_listed_song_is_an_older_one_of_the_two_lists():
    ours = {i for name in ('sirius-ps2.txt', 'sirius-ps2-dl.txt') for i in B.song_list(V.HERE / name)}
    rows = V.listed()
    assert set(rows) <= {i for i in ours if i < 17000}
    assert all(names and len(names) == len(set(names)) for names in rows.values())


def test_what_moves_over_a_video_goes_in_and_out_again(tmp_path):
    folder = tmp_path / 'x'
    before = song(folder)
    text = (folder / 'song.txt').read_text(encoding='utf-8')
    found = SimpleNamespace(containers={0: b'one', 1: b'two'}, moving=bytes(range(48)), big=False, square=1)
    for _ in range(2):
        V.dress(folder, found)
        record = (folder / 'record.bin').read_bytes()
        assert record[V.MOVING] == found.moving and not record[V.BIG_BANK] and record[V.SHAPE] == 1
        assert (folder / 'song.txt').read_text(encoding='utf-8') == text + 'D 0 layer_0.bin\nD 1 layer_1.bin\n'
    installed = tmp_path / 'y'
    song(installed)
    assert B.same_song(installed, folder)
    V.dress(folder)
    assert (folder / 'record.bin').read_bytes() == before and (folder / 'song.txt').read_text(encoding='utf-8') == text
    assert not list(folder.glob('layer_*'))


def test_the_same_chart_is_known_by_its_notes():
    a = {(t * 100, 0, t % 7) for t in range(50)}
    assert V.same(a, {(t + 1, s, lane) for t, s, lane in a}) and not V.same(a, {(t, s, (lane + 1) % 7) for t, s, lane in a}) and not V.same(set(), set())


def test_a_containers_size_in_memory():
    assert V.unpacked(struct.pack('<HHI6I', 0, 2, 0, 10, 1, 200, 2, 3000, 3)) == 3210


@pytest.mark.skipif(not shutil.which('ffmpeg'), reason='needs ffmpeg')
def test_a_video_is_read_out_of_a_disc_image(tmp_path):
    movie, iso = tmp_path / 'm.mpg', tmp_path / 'a disc.iso'
    subprocess.run(['ffmpeg', '-v', 'error', '-f', 'lavfi', '-i', 'testsrc=size=240x240:rate=30:duration=2', *M.VIDEO, '-g', '18', *M.SYSTEM, str(movie)], check=True)
    data = movie.read_bytes()
    iso.write_bytes(b'\1' * 5000 + data + b'\1' * 5000)
    part = V.Part(iso, 'a-00-01', 5000, len(data))
    assert M.movie_width(part) == 240
    job = {'kind': 'disc', 'src': part, 'dst': tmp_path / 'movies' / 'disc-a-00-01.mpg', 'seconds': None, 'older': True, 'rate': 900_000}
    job['dst'].parent.mkdir()
    room = lambda seconds: {'samples': {'movies/disc-a-00-01.mpg': [None, seconds, []]}}
    assert M.as_is(job, None) and M.as_is(job, room(60)) and not M.as_is(job, room(.1))
    assert abs(M.sample(job)[0] - 2) < .3
    assert M.run(job) == (job['dst'], None) and M.movie_width(job['dst']) == 240
    assert M.run(dict(job, as_is=True)) == (job['dst'], None) and job['dst'].read_bytes() == data


def test_movies_that_songs_name(tmp_path):
    song(tmp_path / 'songs/a/x')
    song(tmp_path / 'songs/a/y', 'F 58 4 /movies/b.mpg\n')
    assert M.used(tmp_path, [tmp_path / 'songs/a/x', tmp_path / 'songs/a/y']) == {
        tmp_path / 'songs/a/x/movie.mpg', tmp_path / 'songs/a/y/movie.mpg', tmp_path / 'movies/b.mpg'}


def test_a_square_video_alone_changes_the_record_alone(tmp_path):
    before = song(tmp_path / 'x')
    text = (tmp_path / 'x' / 'song.txt').read_bytes()
    V.dress(tmp_path / 'x', SimpleNamespace(containers={}, moving=V.NONE, big=True, square=1))
    after = (tmp_path / 'x' / 'record.bin').read_bytes()
    assert [i for i in range(len(after)) if after[i] != before[i]] == [V.SHAPE] and (tmp_path / 'x' / 'song.txt').read_bytes() == text
    V.dress(tmp_path / 'x')
    assert (tmp_path / 'x' / 'record.bin').read_bytes() == before


def test_a_disc_song_is_looked_for_once(tmp_path, monkeypatch):
    """Known from last time until the song's charts or the disc change."""
    import json
    import black_anothers
    import discs
    folder, iso, kept = tmp_path / 'x', tmp_path / 'a.iso', tmp_path / '.megamix' / 'disc-songs.json'
    song(folder, 'F c0 1 charts.bin#0+4\n')
    (folder / 'pack.bin').write_bytes(bytes(900))
    (folder / 'charts.bin').write_bytes(b'same')
    iso.write_bytes(b'disc')
    read = []
    record = bytes(V.MOVING.stop + 64)
    disc = SimpleNamespace(source='a', read=lambda name: read.append(name) or name.encode(), part=lambda name: 'part of ' + name)
    monkeypatch.setattr(V, 'listed', lambda: {2000: ['a_1', 'a_2']})
    monkeypatch.setattr(discs, 'supported', lambda: [('a', 'A', None)])
    monkeypatch.setattr(discs, 'beside', lambda iso, known: {'a': (None, iso)})
    monkeypatch.setattr(black_anothers, 'Disc', lambda path, source: disc)
    monkeypatch.setattr(V, 'native', lambda disc, name, exe: (record, {V.MOVIE: 'movie' + name, 0xc0: 'same' if name == 'a_2' else 'other'}, {}))
    monkeypatch.setattr(V, 'notes', lambda raw: {(n, 0, c) for n, c in enumerate(raw)})
    find = lambda: V.find({2000: folder}, iso, b'', kept, lambda *_: None)[2000].movie
    assert find() == 'part of moviea_2' and read == ['other', 'same']
    assert find() == 'part of moviea_2' and len(read) == 2
    (folder / 'charts.bin').write_bytes(b'same as before, but longer')
    assert find() == 'part of moviea_2' and len(read) == 4
    monkeypatch.setattr(V, 'notes', lambda raw: set())
    iso.write_bytes(b'another disc')
    for _ in range(2):
        assert V.find({2000: folder}, iso, b'', kept, lambda *_: None) == {}
    assert len(read) == 6 and json.loads(kept.read_text())['2000'][1] is None


def test_the_movies_line_is_not_written_again(tmp_path):
    folder = tmp_path / 'x'
    song(folder, 'D 0 layer_0.bin\n')
    before = (folder / 'song.txt').stat().st_ino
    M.set_movie(folder, 'movie.mpg')
    assert (folder / 'song.txt').stat().st_ino == before
    M.set_movie(folder, '/movies/b.mpg')
    assert (folder / 'song.txt').read_text().splitlines()[-1] == 'F 58 4 /movies/b.mpg'
