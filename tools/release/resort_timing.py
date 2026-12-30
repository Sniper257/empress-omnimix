"""FAST and SLOW on Resort Anthem's and Lincle's result screens, as in sirius_timing.py: these arcades count neither. They stand beside the judgements
where its diagonal title leaves room. The numbers are the runtime's (fast_slow.c, fs_result_plates)."""
from dataclasses import replace

import sirius_timing
from native_anim import ANIMATION, SPRITE

WIDTH, EDGE, GAP = 112, 8, 2                           # of a plate; before its word; from the plate beside it
F_OF_FAN = 22, 7, 33, 17
BESIDE = {'1p_pikagre': 'FAST', '1p_gre': 'SLOW', '2p_good': 'FAST', '2p_bad': 'SLOW'}
LINCLE = {'1p_pikagre': 'FAST', '1p_gre': 'SLOW', '2p_pikagre': 'FAST', '2p_gre': 'SLOW'}     # whose title stands upright, lower


def plates(art, animations, where=BESIDE):
    """They come in, light up and go with the plates that they stand beside (where)."""
    shapes = sirius_timing.letters(*(art.image(n) for n in ('1p_gre', '1p_good', 'nr_missco')))
    shapes['F'] = sirius_timing.strokes(art.image('1p_fan'), F_OF_FAN)
    beside = {}
    for (name, *_), sprite in art.pictures.made.items():
        own = (name or '').removeprefix('failed_')
        if own in where:
            second = own.startswith('2p')
            made = sirius_timing.plate(art.image(name), sirius_timing.word(where[own], shapes), second, WIDTH, EDGE)
            beside[id(sprite)] = replace(sprite, image=made), second
    seen, todo = set(), list(animations)
    while todo:
        animation = todo.pop()
        if id(animation) in seen:
            continue
        seen.add(id(animation))
        new = []
        for r in animation.records:
            new.append(r)
            if r.kind == ANIMATION:
                todo.append(r.what)
            elif r.kind == SPRITE and id(r.what) in beside:
                sprite, second = beside[id(r.what)]
                new.append(replace(r, what=sprite, keys=[list(k) for k in r.keys]).moved(-WIDTH - GAP if second else r.what.image.width + GAP, 0))
        animation.records = new
