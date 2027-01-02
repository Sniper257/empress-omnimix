"""The ISO of SIRIUS as a PS2 game: its file system, and what its memory, its files and its first program agree on."""
import re
import struct
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import builder_core
import disc_image as D
import home_games
import page_font

OFFDISC = Path(__file__).resolve().parents[1] / 'offdisc'
START, VDISC, TABLE, STRINGS, RESERVE = 0xd0000, 0x100100, 0x100200, 0x100400, 0x110000
FILES = {'cache/records_1.bin': b'r' * 5000, 'songs/a/x/keys.bank': b'k' * 4097, 'songs/a/x/movie.mpg': b'm' * 2048}


def game(files=tuple((1000 * i, name) for i, name in enumerate(FILES))):
    """A small game image with files at their virtual sectors, as vdisc.c has its list."""
    size = D.CONTAINERS + 16 * D.CONTAINER_COUNT - START
    image = D.Image(bytearray(size), START, 0x100008, VDISC, (0x100180, RESERVE, 0x80000), [])
    strings, at = b'\0', []
    for _, name in files:
        at.append(len(strings))
        strings += b'\1' + name.encode() + b'\0'
    image.put(STRINGS, strings)
    for i, (lba, name) in enumerate(files):
        data = FILES.get(name, b'')
        image.put(TABLE + D.EXTENT * i, struct.pack('<3I', lba, len(data), at[i]))
    image.put(VDISC, struct.pack('<6I', 0x4b534456, len(files), 0, TABLE, 0, STRINGS))
    return image


def listed(disc, lba):
    out, folder, at = {}, disc[lba * D.SECTOR:][:D.SECTOR], 0
    while folder[at]:
        r = folder[at:at + folder[at]]
        if r[32] > 1:
            out[r[33:33 + r[32]]] = struct.unpack_from('<I', r, 2)[0], struct.unpack_from('<I', r, 10)[0]
        at += folder[at]
    return out


class Disc(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.root, self.sums = Path(d.name), {}
        for name, data in FILES.items():
            (self.root / name).parent.mkdir(parents=True, exist_ok=True)
            (self.root / name).write_bytes(data)

    def test_pcsx2_takes_it_for_a_dvd_and_finds_the_second_layer(self):
        """By its rules (InputIsoFile::tryIsoType, FindLayer1Start): on a CD, which has no second layer, the first folder is one sector."""
        for second in ([], [D.File('B.BIN', 40 * D.SECTOR, D.whole(bytes(40 * D.SECTOR)))]):
            disc = D.layers([D.File('A.BIN', 60 * D.SECTOR, D.whole(bytes(60 * D.SECTOR)))], second)
            D.write(self.root / 'x.iso', disc)
            data = (self.root / 'x.iso').read_bytes()
            volume = data[16 * D.SECTOR:][:D.SECTOR]
            self.assertNotEqual(struct.unpack_from('<H', volume, 166)[0], D.SECTOR)
            size = struct.unpack_from('<I', volume, 80)[0]
            self.assertEqual(data[size * D.SECTOR:][:6], b'\1CD001' if second else b'')
            self.assertEqual(size, disc[-1].start or disc[0].end)

    def test_every_file_is_where_the_game_and_the_directory_say(self):
        image = game()
        (data, second), placed, paths = D.data_files(image, self.root, self.root / 'none', self.sums)
        layers = D.layers([D.File('SYSTEM.CNF', 5, D.whole(b'hello')), D.File('MODULES/A.IRX', 3, D.whole(b'irx')), *data], second)
        end = layers[-1].end
        D.onto_disc(image, placed, paths, 77)
        D.write(self.root / 'x.iso', layers)
        disc = (self.root / 'x.iso').read_bytes()
        self.assertEqual((second, len(layers), image.word(VDISC + D.LAYER_WORD)), ([], 1, 0xffffffff))
        self.assertEqual(len(disc), end * D.SECTOR)
        for i, (name, want) in enumerate(FILES.items()):
            path = image.word(TABLE + D.EXTENT * i + 8)
            if name.startswith(D.RESIDENT):
                self.assertTrue(path & D.IN_MEMORY)
                at = (path & ~D.IN_MEMORY) - START
                self.assertEqual(image.memory[at:at + len(want)], want)
            else:
                self.assertEqual(disc[path * D.SECTOR:][:len(want)], want)
        room, sectors = image.word(VDISC + D.DISC_WORDS), image.word(VDISC + D.DISC_WORDS + 4)
        left, size = image.word(0x100180), image.word(0x100184)
        self.assertEqual((room & 63, sectors, image.word(VDISC + D.DISC_WORDS + 8)), (0, D.ROOM, 77))
        self.assertGreaterEqual(left, room + sectors * D.SECTOR + 5000)
        self.assertLessEqual(left + size, RESERVE + 0x80000)

        volume = disc[16 * D.SECTOR:][:D.SECTOR]
        self.assertEqual((volume[:6], volume[8:19]), (b'\1CD001', b'PLAYSTATION'))
        self.assertEqual(struct.unpack_from('<I', volume, 80)[0], end)

        top = listed(disc, struct.unpack_from('<I', volume, 156 + 2)[0])
        paths = disc[257 * D.SECTOR:][:D.SECTOR]                # where the console looks, whatever the volume says
        self.assertEqual((struct.unpack_from('<I', volume, 140)[0], paths[8:10], struct.unpack_from('<I', paths, 2)[0]), (257, b'\0\0', D.FOLDERS))
        self.assertEqual((paths[10], paths[18:25], struct.unpack_from('<I', paths, 12)[0]), (7, b'MODULES', top[b'MODULES'][0]))
        self.assertEqual(disc[top[b'SYSTEM.CNF;1'][0] * D.SECTOR:][:5], b'hello')
        self.assertEqual(disc[listed(disc, top[b'MODULES'][0])[b'A.IRX;1'][0] * D.SECTOR:][:3], b'irx')

    def test_files_are_in_the_order_they_are_read(self):
        """Start and sounds, containers by number, the rest of the menus, then song after song with the shared movies halfway."""
        want = ['a/00/01', 'a/00/02', 'cache/d0002_x_1.bin', 'skins/menus/sirius/3.if', 'a/00/03', 'skins/menus/sirius/303event0.if', 'voices/0.bin', 'skins/popups/popup1.if',
                'songs/a/x/pack.bin', 'songs/a/x/card.if', 'songs/a/x/stream.bin', 'songs/a/x/movie.mpg', 'movies/02ho.mpg', 'songs/b/y/pack.bin', 'songs/b/y/card.if', 'songs/b/y/stream.bin']
        disc, added = D.FIRST_CONTAINER, D.ADDED
        at = dict(zip(want, (285, 900, added + 900, added + 800, disc + 40, added + 700, added + 600, added + 650,
                             added, added + 20, added + 10, added + 30, added + 40, added + 50, added + 70, added + 60)))
        files = sorted((lba, name) for name, lba in at.items())
        image = game(files[1:] + files[:1])
        for i in range(D.CONTAINER_COUNT):
            image.word(D.CONTAINERS + 16 * i + 4, 10 * i)
        start, menus, groups = D.reading_order(image, self.root)
        self.assertEqual([start, menus, *groups], [want[:2], [*want[2:6], 'movies/02ho.mpg', *want[6:8]], want[8:12], want[13:]])
        for song in 'a/x', 'b/y':                       # both play it: one group
            (self.root / 'songs' / song).mkdir(parents=True, exist_ok=True)
            (self.root / 'songs' / song / 'song.txt').write_text('F 58 4 /movies/02ho.mpg\nF 6c 4 movie.mpg\n')
        self.assertEqual(D.reading_order(image, self.root)[1:], (want[2:8], [want[8:]]))

    def test_the_songs_added_for_two_layers_come_last(self):
        names = ['songs/ac_gold/extra', 'songs/ac_gold/main', 'songs/sirius/new', 'songs/ac_red/disc']
        image = game([(D.ADDED + 10 * i, n + '/pack.bin') for i, n in enumerate(names)])
        for i in range(D.CONTAINER_COUNT):
            image.word(D.CONTAINERS + 16 * i + 4, 10 * i)
        for name, number in zip(names, (14001, 13001, 17001, None)):
            (self.root / name).mkdir(parents=True)
            (self.root / name / 'song.txt').write_text('name x\n' + ('arcade %d\n' % number if number else ''))
        with mock.patch.object(D, 'listed_songs', lambda home: {13001, 17001}):
            groups = D.reading_order(image, self.root)[2]
        self.assertEqual([g[0].rsplit('/', 2)[1] for g in groups], ['new', 'main', 'disc', 'extra'])
        self.assertTrue({17016, 13041} <= D.listed_songs() and {18016, 12004} <= D.listed_songs(D.home_games.RESORT))

    def test_a_song_is_on_one_layer_and_the_menus_are_in_the_middle(self):
        size = lambda name: int(name.split('_')[1])
        groups = [['s%d_%d' % (i, 10 + i % 3)] for i in range(40)]
        with mock.patch.multiple(D, SINGLE=300, LAYER=280, FAST=(100, 150)):
            here, later = D.split(['start_9'], ['menu_20', 'play_5'], groups, size, 6)
            total, at = lambda names: sum(map(size, names)), here.index('menu_20')
            self.assertEqual(sorted(here + later), sorted(['start_9', 'menu_20', 'play_5', *(g[0] for g in groups)]))
            self.assertEqual((here[0], here[at + 1]), ('start_9', 'play_5'))
            self.assertTrue(150 - 12 < 6 + total(here[:at + 2]) <= 150)
            self.assertTrue(total(later) <= 6 + total(here) < total(later) + 2 * 12)
            here, later = D.split(['start_9'], ['menu_20'], groups[:20], size, 6)
            self.assertEqual((later, 100 - 12 < 6 + total(here[:here.index('menu_20') + 1]) <= 100), ([], True))

    def test_two_layers(self):
        """Each layer is a volume of its own as on pressed discs; the first ends with a whole block; the game's sectors are the ISO's."""
        image = game()
        with mock.patch.multiple(D, SINGLE=1, split=lambda start, menus, groups, *_: (start + menus, sum(groups, []))):
            (one, two), placed, paths = D.data_files(image, self.root, self.root / 'none', self.sums)
            layers = D.layers([D.File('SYSTEM.CNF', 5, D.whole(b'hello')), *one], two)
        D.onto_disc(image, placed, paths, 77)
        seen = []
        check = lambda image: D.read_back(image, layers, {n: (*at, paths[n].stat().st_size, self.sums[paths[n]]) for n, at in placed.items()}, seen.append)
        D.write(self.root / 'x.iso', layers, check)
        self.assertEqual(seen[-1], 100)
        D.burning_note(self.root / 'x.iso', layers)
        how = (self.root / 'x.txt').read_text()
        self.assertTrue('DVD+R DL' in how and 'choose x.dvd' in how and '{' not in how)
        disc, change = (self.root / 'x.iso').read_bytes(), layers[1].start
        for at, what in ((two[0].lba * D.SECTOR + 5, 'at songs/a/x/'), ((change - 16 + D.FOLDERS) * D.SECTOR + 70, 'list of files')):
            bad = bytearray(disc)                       # one wrong byte in a song, then in the second layer's folder
            bad[at] ^= 1
            (self.root / 'bad.iso').write_bytes(bad)
            with self.assertRaisesRegex(D.Problem, what):
                check(self.root / 'bad.iso')
        replace = D.os.replace

        def opened(a, b):                               # the old one, in PCSX2
            if b.name == 'x.iso':
                raise PermissionError
            replace(a, b)
        with mock.patch.object(D.os, 'replace', opened):
            self.assertEqual(D.write(self.root / 'x.iso', layers).name, 'x (2).iso')
        self.assertEqual(((self.root / 'x (2).iso').read_bytes(), (self.root / 'x.iso').read_bytes()), (disc, disc))
        D.burning_note(self.root / 'x (2).iso', layers)
        D.moved(self.root / 'x (2).iso', self.root / 'x.iso')
        self.assertFalse(list(self.root.glob('x (2)*')))
        self.assertIn(b'\r\nx.iso\r\n', (self.root / 'x.dvd').read_bytes())
        with self.assertRaises(D.Problem):              # an ISO that does not read back is not left under its name
            D.write(self.root / 'y.iso', layers, lambda image: check(self.root / 'bad.iso'))
        self.assertFalse(list(self.root.glob('y.iso*')))
        self.assertEqual((change % 16, len(disc)), (0, layers[1].end * D.SECTOR))
        self.assertGreaterEqual(change, layers[1].end - change)
        self.assertEqual((self.root / 'x.dvd').read_bytes(), b'LayerBreak=%d\r\nx.iso\r\n' % change)
        first, second = disc[16 * D.SECTOR:], disc[change * D.SECTOR:]
        self.assertEqual((first[:6], second[:6], struct.unpack_from('<I', first, 80)[0]), (b'\1CD001', b'\1CD001', change))
        base = change - 16                              # what the second volume counts from
        self.assertEqual(disc[(base + 257) * D.SECTOR + 2:][:4], struct.pack('<I', D.FOLDERS))
        (name, (at, size)), = listed(disc[base * D.SECTOR:], struct.unpack_from('<I', second, 156 + 2)[0]).items()
        self.assertEqual((name, base + at, size), (b'DATA1.BIN;1', two[0].lba, two[0].size))
        for i, (name, want) in enumerate(FILES.items()):
            path = image.word(TABLE + D.EXTENT * i + 8)
            if not name.startswith(D.RESIDENT):
                self.assertGreater(path, change)
                self.assertEqual(disc[path * D.SECTOR:][:len(want)], want)
        D.burning_note(self.root / 'x.iso', layers[:1])
        self.assertFalse((self.root / 'x.dvd').exists())
        how = (self.root / 'x.txt').read_text()
        self.assertIn('choose x.iso\n', how)
        self.assertNotIn('book type', how)
        D.burning_note(self.root / 'SIRIUS.DVD9.ISO', layers)
        self.assertEqual({p.name for p in self.root.glob('SIRIUS*')}, {'SIRIUS.DVD9.TXT', 'SIRIUS.DVD9.DVD'})
        self.assertEqual((self.root / 'SIRIUS.DVD9.TXT').read_bytes(), (
            'SIRIUS.DVD9.ISO\r\n\r\nTo burn:\r\n1. Disc: a DVD+R DL (8.5 GB).\r\n2. In ImgBurn (free): "Write image file to disc", and choose SIRIUS.DVD9.DVD\r\n'
            '   Open the .DVD file, not the ISO: it tells ImgBurn where the two layers change.\r\n3. Write speed: the slowest your burner offers, 4x or less.\r\n4. Leave "Verify" ticked.\r\n'
            '5. With a DVD+R, set the book type to DVD-ROM if your burner can\r\n   (ImgBurn: Tools > Drive > Change Book Type).\r\n').encode())
        (self.root / 'x.txt').write_text('a text of my own')
        D.burning_note(self.root / 'x.iso', layers[:1])
        self.assertEqual((self.root / 'x.txt').read_text(), 'a text of my own')
        with mock.patch.object(D, 'LAYER', change - 1), self.assertRaises(D.Problem):
            D.layers(layers[0].files, two)

    def test_the_drivers_take_a_burned_second_layer(self):
        words = [w for w, _, _ in D.BURNED]
        was = b'before' + words[0] + b'between' + words[1] + b'after'
        now = D.for_burned(was)
        self.assertEqual([i for i in range(len(was)) if was[i] != now[i]], [6 + 8, 6 + 20 + 7 + 4])
        for wrong in (was + words[0], was[:40]):
            self.assertRaises(D.Problem, D.for_burned, wrong)

    def test_no_song_is_named_on_the_disc(self):
        image = game()
        (_, _), placed, paths = D.data_files(image, self.root, self.root / 'none', self.sums)
        strings = image.word(VDISC + 20)
        D.onto_disc(image, placed, paths, 77)
        self.assertNotIn(b'songs', bytes(image.memory[strings - START:TABLE - START if TABLE > strings else None]))
        records = self.root / 'records_1.bin'
        first = int(re.search(r'#define HD_REC_SP (\w+)', (OFFDISC.parent / 'holds' / 'holds_draw.c').read_text())[1], 0)        # what the runtime reads behind a title
        records.write_bytes(b''.join(t.ljust(first, b'\0') + b'\7' * (D.RECORD - first) for t in (b'Elisha', b'5.1.1.')))
        D.nameless_songs(self.root)
        self.assertEqual(records.read_bytes(), b''.join(t.ljust(first, b'\0') + b'\7' * (D.RECORD - first) for t in (b'E', b'5')))

    def test_a_changed_file_is_not_put_on_the_disc(self):
        image = game()
        _, placed, paths = D.data_files(image, self.root, self.root / 'none', self.sums)
        (self.root / 'songs/a/x/keys.bank').write_bytes(b'k')
        with self.assertRaises(D.Problem):
            D.onto_disc(image, placed, paths, 77)

    def test_the_first_program_reads_game_bin_as_it_is_written(self):
        image = game()
        image.options = [('resolution', 'Resolution', [('480i', '480i', []), ('480p', '480p', [(0x100ac0, 7), (0x100ac4, 8)])])]
        (self.root / 'GAME.BIN').write_bytes(D.game_bin(image, b'a' * (D.ART_BYTES - D.ART_SKY), b'icon', b'PAG1', [(3, 2, b'7' * 24), (1, 1, b'dual'), (1, 1, b'five')] + [(1, 1, b'%d.. ' % n) for n in range(D.PICTURES - 3)], (0x800000, 0x800100), second=4096))
        (self.root / 'read.c').write_text('''#include <stdio.h>
#include <string.h>
#include "launcher/disc_game.h"
int main(void){static unsigned char b[4<<20];fread(b,1,sizeof b,stdin);struct dg_header *h=(void*)b;struct dg_value *v=&h->option[0].value[1];
unsigned *w=(unsigned*)(b+h->words.at*2048)+v->words*2;
printf("%d %d %x %u %u %x %x %s %s %u %x %x %u %.4s %u %u %.4s %.4s %x %x %u %x %x %u %.4s %u %d",h->magic==DG_MAGIC,h->version==DG_VERSION,h->entry,h->parts,h->options,h->part[0].to,h->part[1].to,
h->option[0].key,v->label,v->n_words,w[0],w[3],h->art.bytes==DG_SKY_W*DG_SKY_H*4,b+h->icon.at*2048,h->pad[0].w,h->pad[0].h,b+h->pads.at*2048+h->pad[2].at,
b+h->pads.at*2048+h->pad[DG_PADS+DG_BUTTONS-1].at,h->usb.config,h->usb.frames,h->usb.n_words,*(unsigned*)(b+h->usb.words*2048),h->layer.at,h->layer.first,b+h->page.at*2048,h->font.bytes==DG_FONT_AT+((struct dg_font*)(b+h->font.at*2048))->height*DG_FONT_W*4,((struct dg_font*)(b+h->font.at*2048))->glyph['A'-32][4]);return 0;}''')
        subprocess.run(['gcc', '-w', '-I', OFFDISC, self.root / 'read.c', '-o', self.root / 'read'], check=True)
        with open(self.root / 'GAME.BIN', 'rb') as f:
            said = subprocess.run([self.root / 'read'], stdin=f, capture_output=True, text=True, check=True).stdout
        self.assertEqual(said, '1 1 100008 2 1 d0000 100000 resolution 480p 2 100ac0 8 1 icon 3 2 five 7..  800000 800100 2 12f7bc %x 4096 PAG1 1 %d' % (VDISC + D.LAYER_WORD, page_font.letter('A')[1]))

    def test_an_option_changes_the_image_and_nothing_beside_it(self):
        (self.root / 'image.bin').write_bytes(bytes(0x40000))
        lines = 'image 1 d0000 40000\nentry 100008\nvdisc 100100\nspare 1 2 3\nremod 1\noption r Resolution\nvalue p 480p\nword %x 1\n'
        (self.root / 'image.txt').write_text(lines % 0x100000)
        self.assertEqual(D.read_image(self.root).options, [('r', 'Resolution', [('p', '480p', [(0x100000, 1)])])])
        for at in (0xcfffc, 0x110000, 0x100002):
            (self.root / 'image.txt').write_text(lines % at)
            self.assertRaises(D.Problem, D.read_image, self.root)

    def test_what_a_value_changes_gets_to_its_place(self):
        boot = (OFFDISC / 'launcher' / 'disc_boot.c').read_text(encoding='utf-8')
        function = boot[boot.index('static void changed('):]
        (self.root / 'changed.c').write_text('''#include <string.h>
#include <assert.h>
typedef unsigned u32; typedef unsigned char u8;
static struct { u32 parts; struct { u32 to; struct { u32 at, bytes; } file; } part[2]; } head = { 2, { { 0xd0000, { 0, 64 } }, { 0xe0000, { 0, 64 } } } };
''' + function[:function.index('\n}\n') + 3] + '''int main(void)
{
    static u32 low[16], high[16];
    void *part[2] = { low, high };
    const u32 word[] = { 0xd0000, 7, 0xe003c, 8 }, clear[] = { 0xe0005, 3 };
    for (int i = 0; i < 16; i++) high[i] = 9;
    changed(part, word); changed(part, word + 2); changed(part, clear);
    assert(low[0] == 7 && !low[1] && high[15] == 8 && high[0] == 9 && !high[1] && !high[3] && high[4] == 9);
    return 0;
}''')
        subprocess.run(['gcc', '-w', self.root / 'changed.c', '-o', self.root / 'changed'], check=True)
        subprocess.run([self.root / 'changed'], check=True)

    def test_the_number_is_the_same_everywhere(self):
        homes = D.home_games.HOMES
        boot = homes[0].boot
        number = 'SLPM-%s%s' % re.fullmatch(r'SLPM_(\d{3})\.(\d\d)', boot).groups()
        read = lambda *p: OFFDISC.joinpath(*p).read_text(encoding='utf-8')
        self.assertIn('cdrom0:\\\\%s;1' % boot, read('launcher', 'disc_boot.c'))
        self.assertNotIn('O_RDONLY', re.sub(r'/\*.*?\*/', '', read('launcher', 'disc_boot.c'), flags=re.S))        # 0 in the SDK: a memory card's file opened so cannot be read
        self.assertIn('"BI%sSIRIUS"' % number, read('launcher', 'home.h'))
        self.assertIn('"BI%sOPTION"' % number, read('launcher', 'disc_game.h'))
        self.assertIn('"/BI%sOPTION/"' % number, read('vdisc.c'))
        launcher = re.findall(r'\{ "([^"]+)", "([^"]+)", (\d), (\d), "([^"]+)", "BI(SLPM-573\d\d)', read('launcher', 'home.h'))
        self.assertEqual([(h.name + ' PS2', h.menus, h.voice, h.style, h.boot.replace('_', '-').replace('.', '')) for h in homes],
                         [(name, menus, int(voice), style, save) for name, menus, _, voice, style, save in launcher])
        program = b'..cdrom0:\\SLPM_573.17;1..BISLPM-57317OPTION..'
        self.assertEqual(D.numbered(program, homes[0]), program)
        self.assertEqual(D.numbered(program, homes[1]), b'..cdrom0:\\SLPM_573.18;1..BISLPM-57318OPTION..')
        self.assertEqual(D.numbered(program, homes[2]), b'..cdrom0:\\SLPM_573.19;1..BISLPM-57319OPTION..')
        for h in homes:
            self.assertTrue(len(h.volume) <= 32)
        self.assertIn('#define DG_TITLE_BREAK %d ' % D.TITLE_BREAK, read('launcher', 'disc_game.h'))
        self.assertLess(len(D.TITLE[0] % '19'), D.TITLE_BREAK)
        self.assertLessEqual(max(D.TITLE_BREAK, len(D.TITLE[1])), 16)            # what the console's browser has room for

    def test_the_controllers_pictures_are_the_looks_or_empresss(self):
        menus = self.root / 'skins' / 'menus'
        with mock.patch('sirius_menus.own_containers', lambda root, numbers: {n: b'own' for n in numbers}):
            self.assertEqual(D.page_container(self.root, 'resort_anthem', 309), b'own')
            for name in ('309.if', '309ps2.if'):
                (menus / 'resort_anthem').mkdir(parents=True, exist_ok=True)
                (menus / 'resort_anthem' / name).write_bytes(name.encode())
                self.assertEqual(D.page_container(self.root, 'resort_anthem', 309), name.encode())

    def test_what_an_iso_needs_is_said_first(self):
        for home in D.home_games.HOMES:
            for name in ('.megamix/installed.json', 'songs/%s/index.txt' % home.style, 'songs/old_version/index.txt', D.REMOD, D.BIND, *('EMPRESS/MODULES/' + m for m in D.MODULES)):
                (self.root / name).parent.mkdir(parents=True, exist_ok=True)
                (self.root / name).touch()
            iso = self.root.parent / 'x.iso'
            with self.assertRaisesRegex(D.Problem, 'skins/menus/%s/launcher.bin, skins/menus/%s/page.bin, skins/menus/%s/save.ico' % (home.look, home.look, home.look)):
                D.checked(self.root, iso)
            (self.root / 'skins/menus' / home.look).mkdir(parents=True)
            for name in (D.ART, D.sirius_page.FILE, D.ICON):
                (self.root / (name % home.look)).touch()
            self.assertIs(D.checked(self.root, iso), home)
            (self.root / 'songs' / home.style / 'index.txt').unlink()

    def test_the_runtime_reads_the_disc(self):
        exe = self.root / 'vdisc'
        subprocess.run(['gcc', '-m32', '-std=gnu11', '-w', '-I', OFFDISC, OFFDISC / 'test_vdisc_disc.c', '-o', exe], check=True)
        subprocess.run([exe], check=True, stdout=subprocess.DEVNULL)


class Folder(unittest.TestCase):
    def test_your_readme_is_a_file_for_a_pc(self):
        with tempfile.TemporaryDirectory() as t:
            mine, wide = Path(t) / 'SIRIUS PS2.nfo', Path(t) / 'wide.txt'
            mine.write_bytes(b'one\ntwo\r\nthree')
            wide.write_bytes('one\ntwo'.encode('utf-16'))
            self.assertEqual(D.readme_text(mine), b'one\r\ntwo\r\nthree')
            self.assertEqual(D.readme_text(wide), wide.read_bytes())

    def test_the_builder_says_what_is_missing(self):
        with tempfile.TemporaryDirectory() as t:
            folder = Path(t) / 'game'
            v = dict(megamix=str(folder), image='', remod='')
            self.assertEqual(builder_core.image_problem(v), 'x_image_remod')
            self.assertIsNone(builder_core.image_problem(dict(v, remod='chosen.zip')))
            (folder / 'remod').mkdir(parents=True)
            (folder / 'remod' / builder_core.REMOD_NAME).touch()
            self.assertIsNone(builder_core.image_problem(v))
            self.assertEqual([builder_core.image_file(dict(v, **more)) for more in ({}, {'dual': True}, {'dual': True, 'image': str(Path(t) / 'SIRIUS.DVD5.ISO')}, {'dual': True, 'image': str(Path(t) / 'x.iso')})],
                             [str(Path(t) / n) for n in ('SIRIUS.DVD5.ISO', 'SIRIUS.DVD9.ISO', 'SIRIUS.DVD9.ISO', 'x.iso')])
            self.assertEqual(builder_core.image_file(dict(v, dual=True, images=home_games.LINCLE.images)), str(Path(t) / 'LINCLE.DVD9.ISO'))
            for wrong in (str(folder / 'x.iso'), str(Path(t) / 'x.bin')):
                self.assertEqual(builder_core.image_problem(dict(v, image=wrong)), 'x_image')



class FileTable(unittest.TestCase):
    def test_the_games_number_finds_every_added_files_entry(self):
        """The game comes with twelve times a file's number; an added file has eight bytes (songdb.S FILE_ENTRY)."""
        source = (Path(__file__).resolve().parent.parent / 'offdisc' / 'songdb.S').read_text(encoding='utf-8')
        macro = source[source.index('.macro FILE_ENTRY'):]
        high, low = (int(re.search(r'%s [^#\n]*(0x\w+)' % op, macro)[1], 16) for op in ('lui', 'ori'))
        self.assertTrue(all(12 * n * (high << 16 | low) % 2 ** 32 == 8 * n for n in range(65536)))


if __name__ == '__main__':
    unittest.main()
