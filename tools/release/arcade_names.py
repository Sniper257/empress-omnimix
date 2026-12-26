"""The names of the arcade's customize options (note skins, judgements, explosions, lane covers, lane beams), read from
the player's own bm2dx.dll, so a newer game's come out by themselves.

The game keeps each option's names as a table of pointers in file order (notes00, notes01 ..), and a second table of
plain ones for its test menu. The PS2's fonts are ASCII: a Japanese name is put into English when it is made of the
menu's own few words (WORDS), else its plain one is taken. Tables are found by their first two names.
"""
import struct
from functools import lru_cache
from pathlib import Path

LONGEST = 27                    # the launcher's and the runtime's name fields
TABLES = {'notes': (('通常ノーツ', 'ゴージャス'), ('DEFAULT', 'GORGEOUS')),
          'judge': (('デフォルト', 'デジタル'), ('DEFAULT', 'DIGITAL')),
          'bombs': (('デフォルト', '初代'), ('DEFAULT', '1ST')),
          'covers': (('デフォルト', 'SigSig'), ('DEFAULT', 'SIGSIG')),
          'beams': (('デフォルト', 'オレンジ'), ('DEFAULT', 'ORANGE'))}
OWN = {'judge': 1, 'bombs': 9, 'beams': 1}      # the first ones, which EMPRESS has under the same names: marked (AC)
WORDS = {'デフォルト': 'Default', '通常ノーツ': 'Default', 'ゴージャス': 'Gorgeous', 'アクア': 'Aqua', 'ギャル': 'Gal',
         'フォトン': 'Photon', 'パステル': 'Pastel', 'シンプルカラー': 'Simple Color', 'ライト': 'Light', 'バブル': 'Bubble',
         'フルーティ': 'Fruity', 'デジタル': 'Digital', 'スマート': 'Smart', 'メタリックブルー': 'Metallic Blue',
         'テクノ': 'Techno', 'ワイヤー': 'Wire', 'オンリーワンジャッジ': 'Only One Judge', '電光掲示板風': 'Electronic Board',
         'セグメント': 'Segment', '初代': '1st Style', 'オンリーワンボム': 'Only One Bomb', 'BISTROVERボム': 'BISTROVER Bomb',
         'いいねフラッシュ': 'Nice Flash', 'オレンジ': 'Orange', 'ピンク': 'Pink', 'モノクロ': 'Monochrome',
         'ライトニング': 'Lightning', 'オンリーワンビーム': 'Only One Beam', 'コピュライト': 'Copu-light', 'CBビーム': 'CB Beam',
         'フレネルビーム': 'Fresnel Beam', '内部フレーム': 'Internal Frame', '空': 'Sky', 'タオル': 'Towel', 'コスモス': 'Cosmos',
         '迷彩': 'Camouflage', 'オンリーワンカバー': 'Only One Cover', 'レジャーランド': 'Leisure Land'}


class Program:
    """The strings and pointers of a 64-bit Windows program."""

    def __init__(self, data):
        import numpy as np
        self.data = data
        pe, = struct.unpack_from('<I', data, 0x3c)
        count, = struct.unpack_from('<H', data, pe + 6)
        optional, = struct.unpack_from('<H', data, pe + 20)
        self.base, = struct.unpack_from('<Q', data, pe + 48)
        rows = [struct.unpack_from('<8s4I', data, pe + 24 + optional + 40 * i) for i in range(count)]
        self.sections = [(self.base + va, at, min(size, len(data) - at)) for _, _, va, size, at in rows if at]
        at, size = next((at, size) for name, _, va, size, at in rows if name.rstrip(b'\0') == b'.data')
        self.pointers = np.frombuffer(data, '<u8', size // 8, at)

    def text(self, address):
        for start, at, size in self.sections:
            if start <= address < start + size:
                raw = self.data[at + address - start:at + address - start + 200].split(b'\0')[0]
                try:
                    return raw.decode('cp932')
                except UnicodeDecodeError:
                    return None
        return None

    def addresses(self, text):
        """Where the text stands, as a string of its own or as the end of a longer one."""
        raw, found, at = text.encode('cp932') + b'\0', [], -1
        while (at := self.data.find(raw, at + 1)) >= 0:
            found += [start + at - offset for start, offset, size in self.sections if offset <= at < offset + size]
        return found

    def table(self, first, second):
        """The names of the pointer table that begins with those two; it ends where the next one's first name comes."""
        import numpy as np
        for k in np.flatnonzero(np.isin(self.pointers[1:], np.array(self.addresses(second), '<u8'))):
            if self.text(int(self.pointers[k])) != first:
                continue
            names = [first]
            for p in self.pointers[k + 1:]:
                name = self.text(int(p))
                if name is None or name in ('デフォルト', '通常ノーツ', 'DEFAULT'):
                    break
                names.append(name)
            return names
        return []


def printable(name):
    return bool(name.strip()) and name.isascii() and name.isprintable() and not name.startswith('[[')


def chosen(name, plain):
    """The name to show, or None: the game's own, in English where WORDS has it, or else its plain one."""
    if name in WORDS:
        return WORDS[name]
    for word in ('レジャーランド',):                    # the one that stands inside others' names
        name = name.replace(word, WORDS[word])
    name = name.replace('†', ' ').strip()
    if printable(name) and len(name) <= LONGEST:
        return name
    if printable(plain):
        return plain[:LONGEST].strip()
    return name[:LONGEST].strip() if printable(name) else None


@lru_cache(maxsize=None)
def read(contents):
    """{option: [name or None by file number]} of the arcade folder's program; empty without one we can read."""
    program = next((p for p in (Path(contents) / 'modules' / 'bm2dx.dll', Path(contents) / 'bm2dx.dll') if p.is_file()), None)
    if not program:
        return {}
    try:
        code = Program(program.read_bytes())
        out = {}
        for option, (own, plain) in TABLES.items():
            names, plains = code.table(*own), code.table(*plain)
            plains += [''] * (len(names) - len(plains))
            out[option] = [chosen(n, p) for n, p in zip(names, plains)]
        return out
    except (OSError, struct.error, StopIteration, ValueError) as e:
        print('%s: no customize names (%s)' % (program.name, e), flush=True)
        return {}


def names(contents, option, numbers, fallback):
    """{number: name}, no two alike (the settings are picked by name); fallback: '%'-format for a number without one."""
    known = read(str(contents)).get(option, [])
    out, used = {}, set()
    for n in sorted(numbers):
        name = (known[n] if n < len(known) else None) or fallback % n
        if n < OWN.get(option, 0):
            name = name[:LONGEST - 5] + ' (AC)'
        base, copy = name, 1
        while name.lower() in used:
            copy += 1
            name = '%s (%d)' % (base[:LONGEST - 5], copy)
        used.add(name.lower())
        out[n] = name
    return out


def contents_of(path):
    """The arcade folder an .ifs file of its data belongs to."""
    path = Path(path)
    return next((p for p in path.parents if (p / 'modules').is_dir() or (p / 'bm2dx.dll').is_file()), path.parent)


def rename(skin, name):
    """The name line of a converted skin's skin.txt, when the program now gives another."""
    lines = skin.read_text(encoding='utf-8').splitlines()
    renamed = ['name ' + name if l.startswith('name ') else l for l in lines]
    if renamed != lines:
        skin.write_text('\n'.join(renamed) + '\n', encoding='utf-8')
