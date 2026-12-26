"""badge_art.h: our own art, the CN / HCN / MSS badges and the LEGGENDARIA lettering.
badges.h joins it with the player's own game graphics. Run after a change; needs Pillow."""
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
WORD = 'LEGGENDARIA'


def glyph(c, w, h, s, mid, cut=0):
    """Letter pixels in the game's squared style: strokes of s px, the middle bar's top at mid."""
    parts = {
        'L': [(0, 0, s, h), (0, h - s, w, h)],
        'E': [(0, 0, s, h), (0, 0, w, s), (0, mid, w - 1, mid + s), (0, h - s, w, h)],
        'G': [(0, 0, s, h), (0, 0, w, s), (0, h - s, w, h), (w - s, mid, w, h), (w // 2, mid, w, mid + s)],
        'N': [(0, 0, s, h), (0, 0, w, s), (w - s, 0, w, h)],
        'D': [(0, 0, s, h), (0, 0, w, s), (0, h - s, w, h), (w - s, 0, w, h)],
        'A': [(0, 0, s, h), (0, 0, w, s), (w - s, 0, w, h), (0, mid, w, mid + s)],
        'R': [(0, 0, s, h), (0, 0, w, s), (w - s, 0, w, mid + s), (0, mid, w, mid + s), (w - s, mid, w, h)],
        'I': [(0, 0, s, h)],
    }[c]
    px = {(x, y) for x0, y0, x1, y1 in parts for x in range(x0, x1) for y in range(y0, y1)}
    corners = {'G': 'ac', 'N': 'b', 'D': 'bd', 'A': 'ab', 'R': 'b'}.get(c, '')
    if cut:
        px -= {p for k, p in zip('abcd', ((0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1))) if k in corners}
    if c == 'R':                                                    # a notch at the waist tells it from A
        px -= {(w - 1, mid + s // 2)} | ({(w - 1, mid)} if s > 2 else set())
    return px


def word(x, y, h, s, mid, widths, gap=1, cut=1):
    out = set()
    for c in WORD:
        w = s if c == 'I' else widths[c]
        out |= {(x + a, y + b) for a, b in glyph(c, w, h, s, mid, cut)}
        x += w + gap
    return out


def grown(px, n=1):
    return {(x + a, y + b) for x, y in px for a in range(-n, n + 1) for b in range(-n, n + 1) if abs(a) + abs(b) < 2 * n or n == 1}


def blend(stops, t):
    t *= len(stops) - 1
    i = min(int(t), len(stops) - 2)
    return tuple(round(a + (b - a) * (t - i)) for a, b in zip(stops[i], stops[i + 1]))


class Art:
    def __init__(self, w, h):
        self.image = Image.new('RGBA', (w, h))

    def fill(self, px, top, bottom, *stops):
        for x, y in px:
            if 0 <= x < self.image.width and 0 <= y < self.image.height:
                self.image.putpixel((x, y), blend(stops * 2 if len(stops) == 1 else stops, min(1, max(0, (y - top) / (bottom - top)))) + (255,))
        return self


PALE = ((255, 240, 255), (255, 150, 255), (255, 78, 255), (244, 21, 244))


def badge_text():
    """Under the gem on song select, 76 x 50; the strip behind it is black as the other difficulties'."""
    letters = {
        'L': ('##....',) * 6 + ('######',) * 2,
        'E': ('######', '######', '##....', '#####.', '#####.', '##....', '######', '######'),
        'G': ('.#####', '######', '##....', '##.###', '##.###', '##..##', '######', '#####.'),
        'N': ('#####.', '######') + ('##..##',) * 6,
        'D': ('#####.', '######') + ('##..##',) * 4 + ('######', '#####.'),
        'A': ('.#####', '######', '##..##', '######', '######') + ('##..##',) * 3,
        'R': ('######', '######', '....##', '#####.', '#####.', '##.###', '##..##', '##..##'),
        'I': ('##',) * 8}
    px, x = set(), 2
    for c in WORD:
        px |= {(x + i, 40 + j) for j, row in enumerate(letters[c]) for i, k in enumerate(row) if k == '#'}
        x += len(letters[c][0]) + 1
    edge = grown(px)
    return Art(76, 50).fill(edge | {(a, b + 1) for a, b in edge}, 39, 49, (0, 0, 0)).fill(px, 40, 47, *PALE).image


def result_word():
    px = word(3, 2, 11, 3, 4, dict.fromkeys('LEGNDAR', 12), gap=2)
    core = {p for p in px if all((p[0] + a, p[1] + b) in px for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)))}
    return Art(155, 15).fill(grown(px), 0, 14, (0, 0, 0)).fill(px, 2, 12, (255, 110, 255), (255, 21, 255)).fill(
        core, 2, 12, (214, 0, 214), (150, 0, 150)).image


def score_word():
    """The stage result's small one, 92 x 10."""
    px = word(1, 1, 8, 2, 3, dict(L=7, E=7, G=8, N=8, D=8, A=8, R=8))
    return Art(92, 10).fill(grown(px), 0, 1, (70, 0, 70)).fill(px, 1, 8, (255, 110, 255), (255, 21, 255)).image


def training_word(w, h, top, *stops, glow=None, strike=None):
    """The training menu's, on its black."""
    left = (w - 69) // 2
    px = word(left, top, 14, 2, 6, dict(L=5, E=5, G=6, N=6, D=6, A=6, R=6))
    a = Art(w, h).fill({(x, y) for x in range(w) for y in range(h)}, 0, 1, (0, 0, 0))
    if glow:
        a.fill(grown(px, 2), 0, 1, tuple(c // 2 for c in glow)).fill(grown(px), 0, 1, glow)
    a.fill(px, top, top + 13, *stops)
    return a.fill({(x, y) for x in range(left - 3, w) for y in range(top + 6, top + 9)}, 0, 1, strike).image if strike else a.image


def play_word():
    px = word(1, 1, 12, 2, 5, dict(L=4, E=5, G=6, N=6, D=6, A=6, R=6))
    return Art(70, 14).fill(grown(px), 0, 13, (96, 0, 96)).fill(px, 1, 12, (255, 200, 255), (255, 90, 255), (255, 21, 255)).image


def card_word(w, h, top, tall, back=None):
    """The narrow wordmark of the stage card and the record screens: dark to magenta letters in a white edge."""
    px = word((w - 81) // 2, top, tall, 2, tall * 5 // 8, dict(L=6, E=6, G=7, N=7, D=7, A=7, R=7), gap=1)
    a = Art(w, h)
    if back:
        a.fill({(x, y) for x in range(w) for y in range(h)}, 0, 1, back)
    return a.fill(grown(px, 2), 0, h, (255, 255, 255)).fill(grown(px), 0, h, (255, 190, 255)).fill(
        px, top, top + tall, (40, 0, 40), (150, 0, 150), (244, 21, 244)).image


def letter_l():
    """Over the A of the record screens' "SP A" / "DP A", 51 x 21."""
    a = Art(51, 21).fill({(x, y) for x in range(32, 48) for y in range(2, 18)}, 0, 1, (0, 0, 0))
    return a.fill(grown({(x + 35, y + 5) for x, y in glyph('L', 9, 11, 2, 5)}), 0, 1, (70, 0, 70)).fill(
        {(x + 35, y + 5) for x, y in glyph('L', 9, 11, 2, 5)}, 0, 1, (255, 21, 255)).image


def ex_prefix():
    """"EX-" before the game's HARD CLEAR title on song select, in its letters' shape and colours."""
    px = {(x, y) for y in range(3, 37) for x in range(2, 16 if y < 10 or y > 30 or 15 <= y < 21 else 11)}
    for y in range(3, 37):
        lean = abs(y - 19) * 5 / 17
        px |= {(x, y) for x in range(19, 38) if min(abs(x - 28 - lean), abs(x - 28 + lean)) <= 4}
    px |= {(x, y) for x in range(41, 49) for y in range(19, 25)}
    return Art(51, 39).fill(grown(px, 2), 0, 1, (0, 0, 0)).fill(
        px, 2, 36, (255, 255, 255), (200, 255, 252), (125, 255, 248), (5, 255, 240)).image


def note_badge(text, light, dark):
    """CN / HCN / MSS on song select, 25 x 17: square letters, white on black between two bars, the upper one
    lighter to the right, the lower one to the left; the bars' black edge is two pixels wide, the letters' one. Three letters have thin strokes, two have bold ones."""
    letters = {
        'C': ('#####',) + ('#....',) * 5 + ('#####',),
        'H': ('#...#',) * 3 + ('#####',) + ('#...#',) * 3,
        'N': ('###.#',) + ('#.#.#',) * 5 + ('#.###',),
        'M': ('#####',) + ('#.#.#',) * 6,
        'S': ('#####', '#....', '#....', '#####', '....#', '....#', '#####')}
    if len(text) == 2:
        letters = {'C': ('########',) * 2 + ('##......',) * 3 + ('########',) * 2,
                   'N': ('#####.##',) * 2 + ('##.##.##',) * 3 + ('##.#####',) * 2}
    w, h, top = 25, 17, 5
    px, x = set(), 4
    for c in text:
        px |= {(x + i, top + j) for j, row in enumerate(letters[c]) for i, k in enumerate(row) if k == '#'}
        x += len(letters[c][0]) + 1
    level = {(x, top + 1 if y == top else top + 5) for x, y in px if len(text) > 2 and y in (top, top + 6) and {(x - 1, y), (x + 1, y)} & px} - px
    beside = {(x, y) for x in (0, 1, 2, w - 3, w - 2, w - 1) for y in range(top + 1, top + 6)}
    badge = Art(w, h).fill({(x, y) for x in range(w) for y in range(h)} - beside, 0, 1, (0, 0, 0)).fill(
        level, 0, 1, (80, 80, 80)).fill(px, 0, 1, (255, 255, 255))       # level strokes are thinner on the screen
    for x in range(2, w - 2):
        t = (x - 2) / (w - 5)
        badge.fill({(x, 2), (x, 3)}, 0, 1, blend((dark, light), t)).fill({(x, h - 4), (x, h - 3)}, 0, 1, blend((light, dark), t))
    return badge.image


def art():
    yield 'cn', note_badge('CN', (255, 226, 40), (255, 122, 0))
    yield 'hcn', note_badge('HCN', (255, 140, 40), (236, 0, 24))
    yield 'mss', note_badge('MSS', (90, 232, 255), (0, 92, 255))
    yield 'badge', badge_text()
    yield 'result', result_word()
    yield 'score', score_word()
    yield 'play', play_word()
    yield 'card', card_word(95, 34, 5, 24)
    yield 'records', card_word(96, 23, 3, 17)
    yield 'stats', card_word(96, 23, 3, 17, (0, 0, 0))
    yield 'training', training_word(81, 28, 7, (255, 110, 255), (244, 21, 244))
    yield 'training_off', training_word(81, 28, 7, (110, 0, 110), strike=(175, 0, 175))
    yield 'training_mode', training_word(83, 20, 3, (255, 110, 255), (244, 21, 244))
    yield 'training_lit', training_word(83, 20, 3, (255, 255, 255), glow=(150, 150, 150))
    yield 'letter', letter_l()
    yield 'ex', ex_prefix()


def packed(image, colours=40):
    """(palette words, pixels): PS2 colours (alpha 0..0x80), entry 0 transparent."""
    flat = Image.new('RGB', image.size)
    flat.paste(image.convert('RGB'))
    flat = flat.quantize(colours, dither=Image.Dither.NONE)
    rgb = flat.getpalette()
    rgba = image.tobytes()
    px = [rgba[k:k + 4] for k in range(0, len(rgba), 4)]
    seen, out = {0: 0}, []
    for i, (_, _, _, a) in zip(flat.tobytes(), px):
        level = (a * 0x80 + 127) // 255 // 8 * 8 if a < 250 else 0x80
        word = level and rgb[i * 3] | rgb[i * 3 + 1] << 8 | rgb[i * 3 + 2] << 16 | level << 24
        out.append(seen.setdefault(word, len(seen)))
    assert len(seen) < 256
    return list(seen), bytes(out)


def main():
    lines = ['/* Generated by badges/make_badge_art.py: our own badge and lettering art. */']
    table = []
    for name, image in art():
        palette, px = packed(image)
        lines += ['static const u32 art_%s_pal[] = {%s};' % (name, ','.join('0x%x' % c for c in palette)),
                  'static const u8 art_%s_px[] = {' % name] + [
                      ','.join(map(str, px[i:i + 60])) + ',' for i in range(0, len(px), 60)] + ['};']
        table.append('static const art_t art_%s = {%d, %d, art_%s_pal, art_%s_px};' % (name, *image.size, name, name))
    (HERE.parent / 'badge_art.h').write_text('\n'.join(lines + table) + '\n', encoding='ascii')


if __name__ == '__main__':
    main()
