"""The song wheel's lettering, and the Japanese of the large titles (GOTHIC), from the player's own arcade data.

EMPRESS's wheel titles are set in DFPOPMix-W5, which the arcade draws song names with too (data/font/df-popmix-w5.ttc,
with iidx_popmix_symbol_w5.ttf for Ø and hearts; the few that neither has are built from their own letters). An atlas here is the open one with its wheel letters
replaced by those. Width and spacing are measured from EMPRESS's own titles. Without the font the open atlas is used,
whose wheel lettering is chosen to look like it (text-fonts/arcade-fonts.sources.json).
"""
import hashlib
import json
from pathlib import Path

FONT, FACE = 'df-popmix-w5.ttc', 2      # DFGPOPMix-W5: proportional kana as well
SYMBOLS = 'iidx_popmix_symbol_w5.ttf'
LATIN = {'width': 0.81, 'gap': 17, 'least': 65}
JAPANESE = {'width': 0.84, 'gap': 9, 'like': 'pop'}
# Japanese in the large titles: DFGHSGothic-W9, as wide as EMPRESS's own (卑弥呼 89 px)
GOTHIC = dict(file='df-heiseigothic-w9.ttc', face=2, japanese=True, width=.72)
ROLES = ('wheel', 'large_title', 'genre_artist', 'card_genre', 'card_artist', 'launcher')


def files(contents):
    """(font, symbol font or None), or None when the arcade folder has no such font."""
    folder = Path(contents) / 'data' / 'font'
    font, symbols = folder / FONT, folder / SYMBOLS
    if not font.is_file():
        return None
    try:
        from fontTools.ttLib import TTFont
        with TTFont(font, fontNumber=FACE) as f:
            if ord('A') not in f.getBestCmap():
                return None
    except Exception as e:  # noqa: BLE001 - any font we cannot read: the open lettering does
        print('%s: cannot be read (%s), the open lettering is used' % (FONT, e), flush=True)
        return None
    return font, symbols if symbols.is_file() else None


def gothic(font):
    """The large titles' Japanese font beside the wheel's, or None."""
    path = font.with_name(GOTHIC['file'])
    try:
        from fontTools.ttLib import TTFont
        with TTFont(path, fontNumber=GOTHIC['face']) as f:
            return path if ord('漢') in f.getBestCmap() else None
    except Exception:  # noqa: BLE001 - missing or unreadable: the open lettering does
        return None


def identity(contents):
    """What the wheel titles are drawn with, for telling when to draw them again."""
    found = files(contents)
    if not found:
        return ''
    used = [f for f in (*found, gothic(found[0])) if f]
    return hashlib.sha256(b''.join([Path(__file__).read_bytes()] + [f.read_bytes() for f in used])).hexdigest()[:12]


def symbols_for(titles, font, symbols):
    """The characters of the titles that only the symbol font draws (it maps every character, most to nothing)."""
    from fontTools.ttLib import TTFont
    with TTFont(font, fontNumber=FACE) as f:
        have = set(f.getBestCmap())
    with TTFont(symbols) as f:
        cmap, glyphs = f.getBestCmap(), f.getGlyphSet()
        from fontTools.pens.boundsPen import BoundsPen

        def drawn(ch):
            pen = BoundsPen(glyphs)
            glyphs[cmap[ord(ch)]].draw(pen)
            return pen.bounds is not None
        return ''.join(sorted(c for c in set(''.join(titles)) if ord(c) not in have and ord(c) in cmap and drawn(c)))


def atlas(contents, base, out, titles):
    """The path of an atlas that draws the titles in the arcade's font, made from the open one at base; None without
    the font."""
    found = files(contents)
    if not found:
        return None
    from prepare_text_fonts import compile_profile
    titles = sorted(set(titles))
    spec = dict(format=1, name='arcade', fonts=dict(pop=dict(file=str(found[0]), face=FACE, **LATIN),
                                                    kana=dict(file=str(found[0]), face=FACE, **JAPANESE)),
                roles={r: dict(latin=[], japanese=[]) for r in ROLES})
    spec['roles']['wheel'] = dict(latin=['pop'], japanese=['kana'], letters={})
    large = gothic(found[0])
    if large:
        spec['fonts']['gothic'] = dict(GOTHIC, file=str(large))
        spec['roles']['large_title']['japanese'] = ['gothic']
    extra = symbols_for(titles, *found) if found[1] else ''
    if extra:
        spec['fonts']['symbols'] = dict(file=str(found[1]), like='pop', **LATIN)
        spec['roles']['wheel']['letters']['symbols'] = extra
    key = hashlib.sha256(json.dumps(titles).encode() + identity(contents).encode() + Path(base).read_bytes()).hexdigest()[:12]
    path = Path(out) / ('wheel-%s.mga' % key)
    if not path.is_file():
        path.parent.mkdir(parents=True, exist_ok=True)
        profile, corpus, tmp = (path.with_suffix(s) for s in ('.profile.json', '.corpus.json', '.tmp'))
        profile.write_text(json.dumps(spec), encoding='utf-8')
        corpus.write_text(json.dumps(titles), encoding='utf-8')
        compile_profile(profile, corpus, tmp, base)
        tmp.replace(path)
        profile.unlink()
        corpus.unlink()
    return path
