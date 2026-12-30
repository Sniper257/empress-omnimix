from arcade_import import contents_folder


def test_the_arcades_folder_from_any_of_its_own(tmp_path):
    contents = tmp_path / 'games' / 'LDJ-010' / 'contents'
    (contents / 'data').mkdir(parents=True)
    for chosen in (contents, contents / 'data', contents.parent, contents.parent.parent):
        assert contents_folder(chosen) == contents
    assert contents_folder(tmp_path) == tmp_path and contents_folder(tmp_path / 'gone') == tmp_path / 'gone'
    (tmp_path / 'games' / 'KDZ' / 'contents' / 'data').mkdir(parents=True)
    assert contents_folder(tmp_path / 'games') == tmp_path / 'games'        # two games: the player's choice
    assert contents_folder(str(tmp_path / 'games' / 'KDZ')) == tmp_path / 'games' / 'KDZ' / 'contents'
