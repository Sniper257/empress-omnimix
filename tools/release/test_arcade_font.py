import json
import tempfile
import unittest
from unittest import mock
from pathlib import Path

import arcade_font as F
import prepare_text_fonts as P
from text_raster import Atlas, fitted

try:
    from fontTools.fontBuilder import FontBuilder
    from fontTools.pens.ttGlyphPen import TTGlyphPen
    from fontTools.ttLib import TTCollection
except ImportError:
    FontBuilder = None

LETTERS = 'AEHILael!o/234\u00b4\u706b\u30cf\uff5e'

OTHERS = ''.join(map(chr, range(32, 127))) + '\u00d7\u00df\u00f6\u0142\u03bc\u2190\u2192\u2605\u2606\u6f22'     # what every atlas has


def font(chars, empty=''):
    """A font of boxes, 700 of 1000 high for capitals; empty: characters it maps to nothing."""
    names = {ord(c): 'u%04x' % ord(c) for c in chars + empty}
    glyphs, widths = {}, {}
    for c in [None] + list(chars + empty):
        pen, name = TTGlyphPen(None), '.notdef' if c is None else names[ord(c)]
        width = 180 if c in tuple('Il!') else 1000 if c and ord(c) > 0x2000 else 600
        if c and c not in empty:
            top = 500 if c in 'aeo' else 700
            pen.moveTo((40, 0)); pen.lineTo((40, top)); pen.lineTo((width - 40, top)); pen.lineTo((width - 40, 0)); pen.closePath()
        glyphs[name], widths[name] = pen.glyph(), (width, 40)
    b = FontBuilder(1000, isTTF=True)
    b.setupGlyphOrder(list(glyphs))
    b.setupCharacterMap(names)
    b.setupGlyf(glyphs)
    b.setupHorizontalMetrics(widths)
    b.setupHorizontalHeader(ascent=800, descent=-200)
    b.setupNameTable({'familyName': 'Boxes', 'styleName': 'Regular'})
    b.setupOS2()
    b.setupPost()
    return b.font


@unittest.skipIf(FontBuilder is None, 'fonttools is not installed')
class ArcadeFont(unittest.TestCase):
    def setUp(self):
        own = mock.patch.object(F, 'impact', lambda: None)       # whatever this computer has
        own.start()
        self.addCleanup(own.stop)
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        folder = self.root / 'data/font'
        folder.mkdir(parents=True)
        faces = TTCollection()
        faces.fonts = [font(LETTERS) for _ in range(3)]
        faces.save(folder / F.FONT)
        font('\u00d8\u2661', empty='AEH\u30cf').save(folder / F.SYMBOLS)
        self.titles = ['A\u00c6\u00d8', '\u7131\u30cf', '\u00e9l\u00a1', 'HE\u2661', '\u00b2']
        base = dict(format=1, name='open', fonts={'open': dict(file='open.ttf')},
                    roles={r: dict(latin=['open'], japanese=['open']) for r in F.ROLES})
        font(''.join(dict.fromkeys(LETTERS + ''.join(self.titles) + OTHERS))).save(self.root / 'open.ttf')
        (self.root / 'open.json').write_text(json.dumps(base), encoding='utf-8')
        (self.root / 'titles.json').write_text(json.dumps(self.titles), encoding='utf-8')
        P.compile_profile(self.root / 'open.json', self.root / 'titles.json', self.root / 'open.mga')

    def glyphs(self):
        atlas = Atlas.load(F.atlas(self.root, self.root / 'open.mga', self.root / 'out', self.titles))
        return atlas, atlas.info['roles']['wheel']['glyphs']

    def test_every_character_of_a_title_is_drawn_in_the_one_lettering(self):
        atlas, wheel = self.glyphs()
        self.assertEqual({wheel[c].split(':')[0] for c in set(''.join(self.titles))}, {'pop', 'kana', 'symbols'})
        self.assertEqual({c for c in set(''.join(self.titles)) if wheel[c].startswith('symbols')}, {'\u00d8', '\u2661'})
        self.assertTrue(all(v.startswith('open') for v in atlas.info['roles']['card_artist']['glyphs'].values()))

    def test_large_japanese_titles_take_the_arcades_gothic_when_it_is_there(self):
        large = lambda: self.glyphs()[0].info['roles']['large_title']['glyphs']
        self.assertTrue(all(v.startswith('open') for v in large().values()))
        before = F.identity(self.root)
        faces = TTCollection()
        faces.fonts = [font(LETTERS + '\u6f22') for _ in range(3)]
        faces.save(self.root / 'data/font' / F.GOTHIC['file'])
        self.assertNotEqual(F.identity(self.root), before)
        self.assertEqual({c: v.split(':')[0] for c, v in large().items() if c in '\u7131\u30cfA'}, {'\u7131': 'gothic', '\u30cf': 'gothic', 'A': 'open'})

    def test_large_latin_titles_take_this_computers_impact_even_without_the_arcades_fonts(self):
        font(LETTERS).save(self.root / 'impact.ttf')
        (self.root / 'data/font' / F.FONT).unlink()
        self.assertIsNone(F.atlas(self.root, self.root / 'open.mga', self.root / 'out', self.titles))
        with mock.patch.object(F, 'impact', lambda: self.root / 'impact.ttf'):
            roles = Atlas.load(F.atlas(self.root, self.root / 'open.mga', self.root / 'out', self.titles)).info['roles']
            self.assertTrue(F.identity(self.root))
        self.assertEqual({roles['large_title']['glyphs'][c].split(':')[0] for c in 'AH\u7131'}, {'impact', 'open'})
        self.assertTrue(roles['large_title']['glyphs']['A'].startswith('impact'))
        self.assertTrue(all(v.startswith('open') for v in roles['wheel']['glyphs'].values()))

    def test_built_characters_have_their_size_and_place(self):
        atlas, wheel = self.glyphs()
        box = lambda c: atlas.info['glyphs'][wheel[c]]
        self.assertGreater(box('\u00e9')['size'][1], box('e')['size'][1])                       # the accent above
        self.assertLess(box('\u00e9')['offset'][1], box('e')['offset'][1])
        self.assertGreater(box('\u00c6')['advance'], box('A')['advance'])
        self.assertLess(box('\u00b2')['size'][1], box('2')['size'][1])

    def test_narrow_letters_keep_room_and_kanji_the_latin_size(self):
        atlas, wheel = self.glyphs()
        self.assertEqual(atlas.info['glyphs'][wheel['l']]['advance'], F.LATIN['least'] * 64)
        self.assertEqual(atlas.info['glyphs'][wheel['\u30cf']]['size'][1], atlas.info['glyphs'][wheel['A']]['size'][1])

    def test_a_title_too_long_takes_the_condensed_width(self):
        atlas, _ = self.glyphs()
        width = lambda text, limit: fitted(atlas, text, 'wheel', 2, 15, 21, limit, condensed=.85).w
        self.assertEqual(width('AEAE', 250), width('AEAE', 640))
        self.assertAlmostEqual(width('AE' * 12, 250) / width('AE' * 12, 640), .85, delta=.02)
        self.assertLessEqual(width('AE' * 20, 250), 250)

    def test_no_font_or_a_broken_one_leaves_the_open_lettering(self):
        self.assertTrue(F.identity(self.root))
        (self.root / 'data/font' / F.FONT).write_bytes(b'broken')
        self.assertIsNone(F.atlas(self.root, self.root / 'open.mga', self.root / 'out', self.titles))
        self.assertEqual(F.identity(self.root), '')
        self.assertIsNone(F.files(self.root / 'nowhere'))


if __name__ == '__main__':
    unittest.main()
