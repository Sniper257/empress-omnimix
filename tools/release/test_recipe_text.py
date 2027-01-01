"""What the release draws itself (folders' names, PS2 discs' titles and title cards) has the SHA256 that its recipes say: a build stops at the first
file that has not. The titles need EMPRESS's own containers, from a MEGAMIX folder (OMNIMIX_TEST_BASE); the cards need nothing."""
import hashlib
import json
import os
from pathlib import Path

import pytest

from text_assets import Generator
from text_raster import Atlas

INPUTS = Path(__file__).resolve().parents[2] / 'release-inputs'
BASE = Path(os.environ.get('OMNIMIX_TEST_BASE', '/tmp/e73'))
RECIPES = sorted((INPUTS / 'recipes').glob('*.json'))


def sha(data):
    return hashlib.sha256(data).hexdigest()


@pytest.fixture(scope='module')
def containers():
    """{SHA256: bytes} of what the recipes take from EMPRESS and the folder has."""
    wanted = {s['sha256']: s['bytes'] for p in RECIPES for r in json.loads(p.read_bytes())['files'].values() if r['op'] == 'text'
              for s in (r.get('palette'), r.get('source')) if s}
    there = [p for p in (BASE / 'a').rglob('*') if p.is_file() and p.stat().st_size in wanted.values()]
    return {h: data for data in (p.read_bytes() for p in there) for h in [sha(data)] if h in wanted}


@pytest.mark.parametrize('path', RECIPES, ids=lambda p: p.stem)
def test_what_is_drawn_is_what_is_expected(path, containers):
    recipe = json.loads(path.read_bytes())
    rows = [(n, r) for n, r in recipe['files'].items() if r['op'] == 'text' and all(r[k]['sha256'] in containers for k in ('palette', 'source') if k in r)]
    if not rows:
        pytest.skip('needs a MEGAMIX folder')
    makers, wrong = {}, []
    for name, row in rows[::1 + len(rows) // 60]:
        if row.get('atlas') not in makers:
            makers[row.get('atlas')] = Generator(row.get('atlas') and Atlas((INPUTS / 'blobs' / row['atlas']).read_bytes()), None)
        maker, sources = makers[row.get('atlas')], [row[k] for k in ('palette', 'source') if k in row]
        maker.read = lambda _, at, size: next(containers[s['sha256']] for s in sources if (s['offset'], s['bytes']) == (at, size))
        data = maker.generate(row)
        if {'bytes': len(data), 'sha256': sha(data)} != recipe['package']['files'][name]:
            wrong.append(name)
    assert not wrong
