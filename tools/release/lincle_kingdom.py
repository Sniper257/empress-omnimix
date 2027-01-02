"""LINCLE KINGDOM of Lincle's PS2 game (offdisc/kingdom_screens.c) from the arcade's boss_select.bin, boss_phase1.bin and
boss_phase2.bin. The numbers of the sprites, animations and callbacks are kingdom_screens.c's. The arcade's clock is left out."""
import struct

import resort_screens as R
import sirius_party
from native_anim import Sprite
from resort_story import Letters, container
from clip_places import filled, told_apart

FILE = 'kingdom%d.if'
MOULD = sirius_party.MOULD
NODE = 200
BOSSES = 'mammon', 'asmodeus', 'belphegor', 'beelzebub', 'lucifer', 'leviathan', 'satan', 'beast', 'cybele'
CHARTS = 'n', 'h', 'a'
IN = 120                                                # frames: from here on the clips go round
WAS = ' before'
SPHERES = 'sphere_normal', 'sphere_hyper', 'sphere_another'
LEVELS = 'dif_n7', 'dif_h7', 'dif_a7'                     # that these clips have
SPARK = 3                                               # times larger than the arcade's, kingdom_screens.c draws them smaller for it
NO_LEVEL = 'n', 9                                       # the arcade has no picture of it, and no boss either


def middled(art, names):
    """Pictures that take turns in one place, all as large as the largest: the program puts each one's middle there."""
    from PIL import Image
    size = [max(art.pictures.textures[n].size[k] for n in names) + 1 & ~1 for k in (0, 1)]
    for n in names:
        image, whole = art.image(n), Image.new('RGBA', size)
        whole.paste(image, tuple((size[k] - image.size[k]) // 2 for k in (0, 1)))
        art.pictures.textures[n] = whole


def enlarged(image, times):
    """A small soft picture that is shown much larger, so that its pixels are not seen."""
    from PIL import Image
    return image.resize([v * times for v in image.size], Image.BICUBIC)


def bosses(arts):
    """BOSS SELECT."""
    art = arts('boss_select', ('symbol_bg1', 'symbol_bg3', 'ef_c2'), ('select_bg01', 'select_bg02'))
    middled(art, [n for n in art.pictures.textures if n[2:].startswith(BOSSES) and n.startswith('n_')])
    middled(art, ['c_dif_normal', 'c_dif_hyper', 'c_dif_another'])
    name, crest, chart, cover, won = 'n_beelzebub_n', 'c_beelzebub_n', 'c_dif_normal', 'dif_sphere_of', 'win'
    told_apart(art, 'crest_chage', {2: {crest: crest + WAS}, 7: {name: name + WAS}, 9: {chart: chart + WAS}})
    told_apart(art, 'diff', {**{3 + k: {cover: cover + c} for k, c in enumerate(CHARTS)}, **{9 - k: {won: won + c} for k, c in enumerate(CHARTS)}})
    places = [name, crest, chart, name + WAS, crest + WAS, chart + WAS, *(cover + c for c in CHARTS), *(won + c for c in CHARTS), *LEVELS]
    fill = filled(art, {p: NODE + k for k, p in enumerate(places)})
    animations = [R.endless(art, 'select_in', IN), R.endless(art, 'crest_in', IN, fill), fill(art.animation('crest_chage')), R.endless(art, 'diff', IN, fill),
                  *(R.endless(art, clip, IN, fill) for clip in SPHERES), art.animation('crest_mini_in'),
                  *(R.endless(art, 'c_ef_' + c, IN) for c in ('normal', 'hyper', 'another')), fill(art.animation('decide_in'))]
    for key, sprite in art.pictures.made.items():       # their fine shades take all the colours of a sheet
        if key[0] in ('select_bg01', 'select_bg02', 'bg_grd1', 'bg_grd2'):
            sprite.alone = True
    of = lambda form: [Sprite(art.image(form % (b, c))) for b in BOSSES for c in CHARTS]
    one = lambda *names: [Sprite(art.image(n)) for n in names]
    names = [Sprite(art.image('n_%s_%s' % (b, c) if b != BOSSES[-1] else 'n_' + b)) for b in BOSSES for c in CHARTS]
    return animations, [*names, *of('c_%s_%s'), *of('c_%s_mini_%s'), *one('c_dif_normal', 'c_dif_hyper', 'c_dif_another'),
                        *one(*('dif_%s%d' % (c, n) if (c, n) != NO_LEVEL else LEVELS[0] for c in CHARTS for n in range(1, 13)), cover, won, 'c_select_waku', 'crest_bg'),
                        *(Sprite(enlarged(art.image('effect_' + c), SPARK)) for c in ('blue', 'yellow', 'red'))]


PLACES = 'default1', 'default2', 'default3', 'boss1', 'boss2', 'boss3', 'boss_select'     # the arcade's tower after them needs PASELI
MAPS = '1st', '2nd'
NETWORK = 'txt_tx03',                                  # that DERA are spent on the arcade's site
LETTER = 14                                             # the words' size
# where this version of the arcade's program has its words: two lines for each place of both maps
PROGRAM, BASE = 1512592, 0x10000000
ABOUT = 0x1013d970
# and those of the result: enemies appear, all are beaten, they escape; a jewel, all of them, the bonus; so much DERA, so much experience;
# the level that is reached; a piece, a crest's seal; for each level what it brings
SAYS = 0x1011792c, 0x101178f8, 0x101178e0, 0x101178c8, 0x10117894, 0x10117874, 0x1011785c, 0x10117844, 0x10117820, 0x101177e8, 0x101177bc
BRINGS, LEVELS_OF = 0x1013dc38, 100
FRIENDS = 12                                            # this level and those with the same words bring a helper, who is not here
BEHIND = (*('bg_1st_' + n for n in ('forest', 'mountain', 'pond', 'b_city', 'b_cave', 'b_iceberg', 'b_temple')),
          *('bg_2nd_' + n for n in ('jungle', 'desert', 'foggybog', 'b_castle', 'b_ocean', 'b_volcano', 'b_relic')))
FIELDS = [name.replace('bg_', 'enemybg_').replace('_1st_b_', '_1boss_').replace('_2nd_b_', '_2boss_') for name in BEHIND]
FIELDS[6], FIELDS[13] = 'enemybg_boss1_temple', 'enemybg_boss2_relic'
# the enemies in the order of kingdom.c's table, as the arcade's files have their names
ENEMIES = ('slimegreen treeman clovergirl slimepink kobold rockeater slimeblue rizaldman kappa koboldload dragongreen foxgirl skeleton zombie cyclops snowman '
           'iceman snowgirl boneknight mummy lavaeater fireman bear lamia woodeater sandman troll anubis ghost poisoneater dragonyellow nereid icetroll blueknight '
           'nightbear silverknight vampire darkangel seabear dragonred vampireload redknight azazel dragonblue goldknight pumpkin wilhelm').split()
WAITING = [(3 * n, 3) for n in range(6)] + [(18, 4)] + [(22 + 3 * n, 3) for n in range(3)] + [(31 + 4 * n, 4) for n in range(4)]       # those of a place: the first, how many
MOTIONS = (0, 59), (60, 89), (90, 99)                   # of enemy_motion: it stands, attacks, is hurt; the file's scripts lead back after these. During a song it only stands (lair)
WINDOW = {'i_nec01': NODE, 'i_ring01': NODE + 1, 'i_trz01': NODE + 2, 'dname_paseli': NODE + 3, 'jewel01': NODE + 4, 'w_gage': NODE + 5, 'try': NODE + 6}
PIECES = {'ly_n_of': NODE + 7, 'ly_h_of': NODE + 8, 'ly_a_of': NODE + 9, 'g_normal': NODE + 10, 'g_hyper': NODE + 11, 'g_another': NODE + 12}


class Words:
    """What the arcade's program says; nothing from another version of it."""
    def __init__(self, program):
        self.data = program if len(program) == PROGRAM else b''
        self.parts = []
        if self.data:
            at = struct.unpack_from('<I', program, 0x3c)[0]
            count, optional = struct.unpack_from('<H12xH', program, at + 6)
            self.parts = [struct.unpack_from('<4I', program, at + 24 + optional + 40 * n + 8) for n in range(count)]

    def bytes(self, address):
        for size, start, held, offset in self.parts:
            if start <= address - BASE < start + min(size, held):
                return self.data[offset + address - BASE - start:]
        return b''

    def at(self, address):
        try:
            return self.bytes(address).split(b'\0', 1)[0].decode('cp932')
        except UnicodeDecodeError:
            return ''

    def by(self, address):
        there = self.bytes(address)[:4]
        return self.at(struct.unpack('<I', there)[0]) if len(there) == 4 else ''


def cornered(image, size):
    """At the right and at the foot, where the clip has its name of a place."""
    from PIL import Image
    out = Image.new('RGBA', size)
    out.paste(image, (size[0] - image.width, size[1] - image.height))
    return out


def common(arts):
    """What the window of the player shows: sprites with numbers of their own."""
    art = arts('boss_select')
    small = [Sprite(art.image('n_w%d' % (26 + n))) for n in range(10)]
    art = arts('boss_phase1')
    return [*small, *(Sprite(art.image(n)) for n in (*('i_%s%02d' % (i, n) for i in ('nec', 'ring', 'trz') for n in range(6)), *('cd_num%d' % n for n in range(10)),
                                                     *('jewel%02d' % n for n in range(1, 13)), 'w_gage', 'try', *('ly_%s_%s' % (c, on) for on in ('of', 'on') for c in CHARTS),
                                                     'g_normal', 'g_hyper', 'g_another'))]


def world(arts, words, letters, n):
    """The map with its seven places. More: where they are."""
    shared = common(arts)
    art = arts('boss_phase%d' % (n + 1), ('map_bg', 'map_2nd_bg', 'clag1', 'clag2', 'clag3', 'ef_en'))
    fill = filled(art, {**WINDOW, **PIECES})
    there = {d.name: d.at for d in art.clips.traced('map_%s_dungeon' % MAPS[n])[-1]}
    name = lambda p, on: 'd%d_%s_%s' % (n + 1, p, on)
    of = lambda on: [Sprite(art.image(name(p, on))) for p in PLACES]
    say = lambda line: Sprite(letters.drawn(line) if line else art.image('try').crop((0, 0, 1, 1)))
    animations = [R.endless(art, 'map_select_' + MAPS[n], IN), R.endless(art, 'title_map', IN), R.endless(art, 'window_p1', IN, fill), R.endless(art, 'window_linlcel', 30, fill),
                  R.endless(art, 'select_waku', 79), art.animation('select_decide'),
                  R.endless(art, 'select_txt', 30, without=NETWORK), art.animation('select_txt', first=151, without=NETWORK, through=True), R.endless(art, 'q_window_off', IN)]
    names = [Sprite(cornered(art.image('dn%d_%s' % (n + 1, p)), art.image('dname_paseli').size)) for p in PLACES]
    lines = [words.by(ABOUT + 4 * (2 * (8 * n + p) + k)) for p in range(len(PLACES)) for k in (0, 1)]
    size = lambda p: art.pictures.textures[name(p, 'of')].size
    middle = [there[name(p, 'of')] for p in PLACES]
    corner = [(at[0] - size(p)[0] / 2, at[1] - size(p)[1] / 2) for p, at in zip(PLACES, middle)]
    return animations, [*shared, *names, *of('of'), *of('on'), *map(say, lines)], struct.pack('<28h', *(round(v) for at in (*corner, *middle) for v in at))


def outcome(arts, words, letters, n):
    """What a game brought. More: widths of a digit and of the words before a number, then what each level brings, 0 = nothing."""
    from PIL import Image
    shared = common(arts)
    art = arts('boss_phase%d' % (n + 1))
    blank = Image.new('RGBA', (1, 1))
    crest = next(d.name for d in art.clips.traced('boss_crest')[120] if d.name.startswith('c_'))
    fill = filled(art, {**WINDOW, **PIECES, crest: NODE + 13, 'combo_n0': NODE + 14})
    animations = [R.endless(art, 'title_result', IN), R.endless(art, 'window_p1', IN, fill), R.endless(art, 'window_linlcel', 30, fill), art.animation('bocoboco'),
                  fill(art.animation('combo')), R.endless(art, 'boss_crest', 90, fill), fill(art.animation('boss_crest', first=151, last=172, through=True)), fill(art.animation('boss_crest', first=172, through=True)),
                  fill(art.animation('crest_get')), art.animation('level_up'), R.endless(art, 'lincle_get', 150), art.animation('quartz_complete'), R.endless(art, 'q_window_off', IN),
                  *(R.endless(art, 'jewel%02d' % k, 60) for k in range(1, 13)), *(art.animation('jewel%02d' % k, first=180, through=True) for k in range(1, 13))]
    names = [Sprite(cornered(art.image('dn%d_%s' % (n + 1, p)), art.image('dname_paseli').size)) for p in PLACES]
    said = [words.at(a) for a in SAYS]
    before = [line.partition('%d')[0] if '%d' in line else '' for line in said]
    after = [line.partition('%d')[2] if '%d' in line else line for line in said]
    levels = [words.by(BRINGS + 4 * k) for k in range(LEVELS_OF)]
    kinds = list(dict.fromkeys(line for line in levels if line and line != levels[FRIENDS]))
    say = lambda line: Sprite(letters.drawn(line) if line else blank)
    sprites = [*shared, *names, *(Sprite(art.image('c_' + b)) for b in BOSSES), *(Sprite(art.image('combo_n%d' % k)) for k in range(10)),
               *(say(str(k)) for k in range(10)), *map(say, before), *map(say, after), *map(say, kinds)]
    more = [max(letters.width(str(k)) for k in range(10)), *(sum(map(letters.width, line)) for line in before), *(kinds.index(line) + 1 if line in kinds else 0 for line in levels)]
    return animations, sprites, struct.pack('<%dH' % len(more), *more)


def lair(arts, n, fight=False):
    """One of the fourteen places: its ground, for the result, or the piece of it that is shown during a song; then for each of its
    enemies the three motions, which during a song all are the first one: the others take up to three sheets more there. More: their middles."""
    first, count = WAITING[n]
    if fight:
        ground = R.alone(Sprite(arts(FIELDS[n]).image('bg')))
    else:
        ground = R.endless(arts('boss_phase%d' % (n // 7 + 1)), BEHIND[n], IN)
    animations, middles = [ground], []
    for enemy in ENEMIES[first:first + count]:
        art = arts('enemy_' + enemy)
        reach = lambda d, k: art.pictures.textures[d.name].size[k] * abs(d.zoom[k]) / 2
        boxes = [(d.at[k] - reach(d, k), d.at[k] + reach(d, k)) for k in (0, 1) for d in art.clips.traced('enemy_motion')[0] if d.name]
        half = len(boxes) // 2
        middles += [round((min(b[0] for b in part) + max(b[1] for b in part)) / 2) for part in (boxes[:half], boxes[half:])]
        animations += [art.animation('enemy_motion', first=a, last=b + 1, through=not fight) for a, b in MOTIONS]
    return animations, [], struct.pack('<%dh' % len(middles), *middles)


def made(mould, arts, program=b'', folder=None, at=lambda name: None):
    """{file: bytes}. mould: container MOULD; arts: a file of the arcade's by its name (resort_screens.Arts); program: the arcade's,
    for its words; folder: of its data, for its font."""
    words, letters = Words(program), Letters(folder, LETTER)
    screens = [bosses, *(lambda arts, n=n, screen=screen: screen(arts, words, letters, n) for screen in (world, outcome) for n in (0, 1)),
               *(lambda arts, n=n, fight=fight: lair(arts, n, fight) for fight in (False, True) for n in range(len(WAITING)))]
    out = {}
    for n, screen in enumerate(screens):
        at('LINCLE KINGDOM: screen %d of %d' % (n + 1, len(screens)))
        out[FILE % n] = container(mould, *screen(arts))
    return out
