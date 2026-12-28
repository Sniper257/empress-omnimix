"""SIRIUS's whole pictures: behind a good result, and those of CLASS MODE's results.

The arcade has them in folders of their own (sys/r01 .. r05, d01 .. d09) without animations; the PS2's containers hold the
same kind of picture, with the boxes for the numbers at the same places.
"""
import re
import struct

SIZE = 640, 480
RESULTS = {'r01': 'RE_00', 'r03': 'RE_06', 'r04': 'RE_10'}          # the arcade's sixteen are these three
RESULT_ORDER = 'RE_00', 'RE_10', 'RE_06', 'RE_00', 'RE_10'          # about as often as there
# EMPRESS's characters, each in two versions, and EMPRESS PLACE's; 9 and 18 to 22 announce songs of her own events
CHARACTERS = *range(4, 9), 16, 17, *range(23, 29), *range(10, 16)
KYU = {'SP': 7, 'DP': 5}
RANKS = [('SP', 31, 38), ('DP', 50, 55)]                            # 1st kyu's container (the others follow), 1st dan's
CLASS = {**{first + k: '%s%dKYU' % (style, k + 1) for style, first, _ in RANKS for k in range(KYU[style])},
         **{dan + k: '%sSYODAN' % style if not k else '%s%dDAN' % (style, k + 1) for style, _, dan in RANKS for k in range(11)},
         49: 'SP_FAILE', 66: 'DP_FAILE'}
FOLDERS = *RESULTS, *('d%02d' % n for n in range(1, 10))


def pictures(folder, tools):
    """{name: image} of a folder whose system.idx has no animations."""
    from PIL import Image
    data = (folder / 'system.idx').read_bytes()[4:]
    rects = struct.unpack_from('<I', data, 4)[0]
    cut = tools.cutter(folder, data, rects)
    names = [(m[1].decode(), struct.unpack('<H', m[2])[0]) for m in re.finditer(rb'([A-Z][A-Z0-9_]{2,})\0(..)', data, re.S)]
    return {name: Image.alpha_composite(Image.new('RGBA', SIZE, (0, 0, 0, 255)), cut(n)) for name, n in names if cut(n).size == SIZE}


def every(source, tools):
    """The pictures of all the folders that are there."""
    return {name: image for folder in FOLDERS if (source / folder / 'system.idx').is_file() for name, image in pictures(source / folder, tools).items()}


def made(originals, there, tools):
    """{container: its bytes}, those whose picture is there."""
    out, known = {}, {}
    wanted = {**{n: RESULT_ORDER[i % len(RESULT_ORDER)] for i, n in enumerate(CHARACTERS)}, **CLASS}
    for number, name in wanted.items():
        if name not in there:
            continue
        native = tools.N.Native(originals[number])
        if any(s.size != SIZE for s in native.sprites):
            raise ValueError('unknown picture %d' % number)
        kind = name, len(native.sprites), sum(len(a.records) for a in native.animations)
        if kind not in known:
            for sprite in native.sprites:
                sprite.image = there[name]
            known[kind] = native.packed()
        out[number] = known[kind]
    return out
