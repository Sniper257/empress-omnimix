"""The launcher has its own copies of the headers that it shares with the game's runtime."""
from pathlib import Path

OFFDISC = Path(__file__).resolve().parents[1] / 'offdisc'
OWN = {'profile_format.h', 'wheel_cache.h'}            # only the name is the same


def test_the_launchers_copies_are_the_runtimes():
    shared = [p for p in sorted((OFFDISC / 'launcher').glob('*.h')) if (OFFDISC / p.name).is_file() and p.name not in OWN]
    assert {'menu_settings.h', 'songdb.h', 'customize_settings.h'} <= {p.name for p in shared}
    for copy in shared:
        assert copy.read_bytes() == (OFFDISC / copy.name).read_bytes(), copy.name
