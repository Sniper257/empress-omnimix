"""EMPRESS's screens in the look of the Lincle arcade, as resort_screens.py, whose makers it uses with this arcade's names."""
from functools import partial

import resort_screens as R

TITLE = dict(halved=('lens_f',), smooth=('bg00',), login='logo_taiki', back=('bg00', 'bg01'),
             without=('txt_e_amu', 'coin', 'start', 'paseli_on', 'paseli_off', 'm_paseli', 'm_ketai', 'm_e_amu', 'event_mark', 'event_mark_open',
                      *('event_mark_p%d' % n for n in range(2, 7))))
RESULT_HALVED = 'light_orange', 'orangeball', 'lostball', 'yellowball2'
RESULTS = [n.replace('goli', 'expert') for n in R.RESULT]
GAME_OVER = dict(halved=('lens_f', 'big_ring', 'chara', 'chara_back'), smooth=('bg', 'bg_circle'))

# of a stage in EXPERT or CLASS, by what is left of the gauge: all that this arcade puts behind a result
WHOLE = {10 + k: ('result_gaugelevel%d' % (k + 1), 'bg00') for k in range(6)}

BUILD = {3: partial(R.title, **TITLE), 2: partial(R.result, halved=RESULT_HALVED, clips=RESULTS), 308: partial(R.game_over, **GAME_OVER),
         **{n: R.whole(name) for n, name in WHOLE.items()}}
