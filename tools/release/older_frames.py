#!/usr/bin/env python3
"""The play frames of the SIRIUS, Resort Anthem and Lincle arcades (gmframe*) -> MEGAMIX/skins/frames.

  py older_frames.py ARCADE_FOLDER MEGAMIX

They are made for 640x480 with the lanes, keys and displays where EMPRESS's narrow frame (data1 67) has them, so they
take its place as they are, for either player or both; the game goes on drawing its own numbers. The art is one picture
per frame here, as it stands once its opening is over, cut up to open as EMPRESS's frames do. frame.if is for the
narrow lane, wide.if and wide_2p.if (data1 69 and 70) for the wide one of either side. Double play has three: double.if
(68) for the narrow lanes, double_left.if and double_wide.if (71 and 72) for TYPE A and B of the wide ones. *_black.if
have empty lanes for the black lane mod.

SIRIUS: a folder per frame with 0.gcz, one packed sheet, and system.idx, its sprites and animations, laid out as in the
PS2's containers. The other two: a TXP2 file per frame, drawn by the AFP renderer; its displays are marked in red.
"""
import argparse
import hashlib
import re
import struct
import sys
from itertools import combinations
from pathlib import Path
from typing import Callable, NamedTuple

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import arcade_frame as F  # noqa: E402
from fast_lzss import lzss  # noqa: E402
from arcade_import import older_graphics  # noqa: E402

SIRIUS = {'sirius': 0, 'sirius_black': 6, 'iidx_red': 1, 'happy_sky': 2, 'distorted': 3, 'gold': 4, 'dj_troopers': 5}
RESORT = {'resort_anthem': 0, 'resort_anthem_red': 1, 'resort_anthem_blue': 2, 'resort_anthem_silver': 3}
LINCLE = {'lincle': 0, 'lincle_silver': 1, 'lincle_purple': 2}         # its 3 is Resort Anthem's
OUT = 'skins/frames'
BLACK = 0, 0, 0
LANE, SIDE = (25, 0, 144, 321), 446         # 1P's lane; 2P's is the same mirrored, 446 to the right
KEYS = 10, 323, 171, 53                     # 1P's turntable and keys as the game places sprites 12..15, 2P's 449 right
KEYS_2P = 459
PERCENT_SIGN = 0, 29, 8, 53                 # of 2P's gauge, in the corner of its keys' picture
FILES = 'frame', 'wide', 'wide_2p', 'double', 'double_left', 'double_wide'
SHUTTERS = ('GG_SHILED1', 'GG_SHILED2', 'PAR_SHILED1', 'PAR_SHILED2', 'VJ_SHILED_L', 'VJ_SHILED_R', 'VJ_SHILED_U', 'VJ_SHILED_D',
            'DPGG_SHILED1', 'DPGG_SHILED2', 'PAR_DP_SHILED1', 'PAR_DP_SHILED2')         # over the displays
# the arcade's callbacks -> EMPRESS's (0x201560), front to back
CALLBACKS = ((403, 0), (402, 1), (212, 2), (211, 3), (210, 4), (209, 5), (208, 6), (205, 7), (206, 8), (207, 9), (110, 10),
             (109, 11), (112, 12), (111, 13), (108, 14), (105, 15), (106, 16), (107, 17), (2, 18), (3, 19), (4, 20), (1, 21))
KEY_CALLBACKS = (24, 10), (25, KEYS_2P)     # they draw sprites 12 / 13 and 15 / 14, by the side of the turntable
LANE_CALLBACKS = (30, LANE[0]), (31, LANE[0] + SIDE)
LETTERS = 'letters.if'                      # the SIRIUS arcade's in place of container 183
EFFECT = 104, 12                            # the game's words for an effect
# EMPRESS's callbacks on Resort Anthem's displays: x, y, pivot; MOVED: by how much a frame's own differ
RESORT_CALLS = {0: (443, 336, 46, 30), 1: (197, 336, 46, 30), 2: (448, 449, 1, 1), 12: (192, 449, 1, 1), 3: (464, 424, 0, 0),
                13: (212, 424, 0, 0), 4: (498, 428, 0, 0), 5: (498, 413, 0, 0), 10: (82, 428, 0, 0), 11: (52, 413, 0, 0),
                6: (613, 381, 0, 0), 14: (23, 381, 0, 0), 7: (418, 351, 0, 0), 8: (427, 351, 0, 0), 9: (440, 351, 0, 0),
                15: (178, 351, 0, 0), 16: (187, 351, 0, 0), 17: (200, 351, 0, 0), 18: (298, 453, 0, 0), 19: (313, 453, 0, 0),
                20: (328, 453, 0, 0), 21: (320, 430, 52, 6)}
SIRIUS_MOVED = {2: (0, -1), 3: (-1, 1), 4: (0, -1), **dict.fromkeys((7, 8, 9), (-1, 0)), 12: (0, -1)}
GOTHIC_MOVED = {2: (0, 1), 3: (-4, -1), 4: (0, 1), 10: (0, 1), 12: (-1, 1), 13: (-1, -1),
                **dict.fromkeys((18, 19, 20), (0, 1)), 21: (0, 4)}
MOVED = {'sirius': SIRIUS_MOVED, 'sirius_black': SIRIUS_MOVED, 'iidx_red': {2: (-1, 0)},
         'happy_sky': {2: (-1, 0), 4: (-2, -1), 5: (-2, 0)},
         'distorted': {2: (-1, 0), 4: (-2, -1), 5: (-2, 0), 10: (1, 0), 11: (1, 0)},
         'resort_anthem': {3: (-1, -1), 13: (-1, -1)},
         'lincle': {2: (0, 2), 4: (-2, 0), 5: (-2, -1), 10: (2, 0), 11: (2, -1), 12: (0, 2), 13: (1, 0), 21: (0, 4)},
         'lincle_silver': {**GOTHIC_MOVED, 4: (0, 0), 10: (-1, 0), 11: (-1, 0)}, 'lincle_purple': GOTHIC_MOVED}


class Opening(NamedTuple):
    """How a frame comes in. What slides: (frame, how much of the way is left), then px up (frame, px); opacities: the high byte is
    how much stays of what is there."""
    lower: tuple                            # the lower plates, from the sides
    middle: tuple                           # and the one between them, from below; none: as the lower ones
    border: tuple                           # from above
    upper: tuple                            # the plates with the gauge and the keys
    keys: tuple                             # the keys themselves
    grow: tuple                             # the lane out of the keys
    flash: object                           # on what is there: opacities, or those of each kind of part (none: it stays as it is)
    shown: dict                             # the displays: narrow's number -> frame
    fades: tuple = ()                       # opacities of the middle and the upper ones
    sunk: tuple = ()                        # of the lower and the upper ones: px up


def times(groups):
    return {n: at for at, numbers in groups.items() for n in numbers}


# EMPRESS's times: the borders drop in, the lower plates come from the sides and from below, those with the keys after them, then
# the lane grows out of the keys and the displays light up.
SLIDE = (0, 1), (8, .172), (10, .086), (14, .029), (16, 0)
LATER = tuple((10 + t, left) for t, left in SLIDE)
EMPRESS = Opening(SLIDE, SLIDE, ((0, 1), (4, .408), (10, .114), (14, 0)), LATER, LATER,
                  ((26, 100, 0), (30, 100, 37), (32, 100, 64), (34, 100, 80), (36, 100, 92), (38, 100, 98), (40, 100, 100)),
                  ((30, 0x643e), (40, 0x6400)),
                  times({30: (5, 6, 7, 10, 11, 14, 15), 32: (0, 1, 2, 3, 8, 12, 13, 16, 18), 34: (4, 9, 17, 19), 36: (20,), 38: (21,)}))
# SIRIUS's own (SINGLE of its gmframe0 and 6): the plate with BPM and those with the gauge come out of the dark
THERE = (0, 0),
SIRIUS_WAY = Opening(((0, 1), (12, 1), (17, .151), (20, .067), (23, 0)), THERE, ((0, 1), (23, 1), (34, 0)), ((14, 0),), ((5, 0),), ((26, 100, 0), (40, 100, 100)),
                     {'lower': ((48, 0x6401), (49, 0x6463), (50, 0x6400), (51, 0x6401), (52, 0x6463), (55, 0x6400)),
                      'upper': ((44, 0x6401), (46, 0x6463), (48, 0x6463), (51, 0x6400)),
                      'border': ((49, 0x6400), (51, 0x6463), (52, 0x6401), (53, 0x6463), (55, 0x6400)),
                      'middle': ((29, 0x643c), (32, 0x6400), (33, 0x6400), (34, 0x643c), (44, 0x643c))},
                     times({30: (6, 14), 32: (2, 3, 12, 13, 18), 33: (0, 1), 34: (19,), 36: (20,), 37: (5, 11), 39: (21,), 40: (4, 7, 8, 9, 10, 15, 16, 17)}),
                     (((0, 0x6301), (29, 100)), ((14, 0x6301), (18, 0x6301), (31, 0x163))), (((31, 5), (35, 0)), ((31, 16), (40, 0))))


class Way(NamedTuple):
    """How a part at the left comes, those at the right the other way round: (frame, px beside, px below), then (frame, degrees) round
    a corner of the plates' (none: it does not turn), opacities, and when it flashes."""
    path: tuple = ((0, 0, 0),)
    turn: tuple = ()
    corner: tuple = (0, 0)                  # 1: the plate's inner end; row
    fade: tuple = ()
    flash: int = 0


class Moves(NamedTuple):
    """How the frame of an older style comes in, as in its own arcade's (SINGLE and DOUBLE of its gmframe*). What only slides out
    from behind a plate comes with that one."""
    lower: Way
    middle: Way
    border: Way                             # with the turntable's plate
    plate: Way                              # the keys'
    gauge: Way
    grow: tuple                             # the lane out of the keys, or
    lane: tuple                             # where it comes from
    there: tuple                            # when the keys are at their place, in single and double play
    shown: dict
    row: int                                # where the keys' plate ends and the gauge's begins
    percent: str                            # which of them the percentage box is on
    pane: Way                               # double play: the windows' borders, the one between the lanes, keys' and gauge's plate
    centre: Way
    double_plate: Way
    double_gauge: Way
    double_grow: object                     # there, the lanes: as grow, () as lane, or a Way


def dropped(*heights):
    return tuple((t, 0, -y) for t, y in heights)


def grown(start, end):
    return (start, 100, 0), (end, 100, 100)


SIDES = Way(((5, -254, 0), (23, 0, 0)))
RISE = Way(((0, 0, 80), (15, 0, 0)))
GOLD_SHOWN = {**SIRIUS_WAY.shown, **times({30: (5, 7, 11, 15), 32: (8, 16), 34: (4, 9, 10, 17)})}
MOVES = {
    'iidx_red': Moves(Way(((0, -247, 0), (15, 0, 0))), RISE, *[Way(turn=((0, -90), (20, 0)), corner=(0, 387))] * 2, Way(((15, 0, 58), (27, 0, 0))),
                      grown(20, 36), (), (20, 21), SIRIUS_WAY.shown, 387, 'plate',
                      Way(((9, -302, 0), (19, 0, 0))), Way(dropped((11, 339), (28, 0))), Way(dropped((0, 388), (21, 0))), Way(dropped((21, 46), (32, 0))), grown(21, 37)),
    'happy_sky': Moves(SIDES, RISE, *[Way(dropped((0, 371), (5, 281), (10, 186), (14, 116), (17, 70), (19, 45), (21, 24), (22, 16), (23, 9), (24, 4), (26, 0)))] * 2,
                       Way(((15, 0, 146), (18, 0, 94), (20, 0, 60), (22, 0, 29), (23, 0, 17), (24, 0, 8), (25, 0, 2), (26, 0, 0)), fade=((20, 0x6400), (26, 100))),
                       grown(26, 40), (), (26, 20), SIRIUS_WAY.shown, 368, 'gauge',
                       Way(((0, -302, 0), (20, 0, 0))), Way(dropped((0, 368), (17, 0))), Way(((0, -302, 0), (20, 0, 0))), Way(dropped((21, 44), (32, 0))), grown(21, 40)),
    'distorted': Moves(SIDES._replace(flash=38), RISE._replace(flash=35),
                       Way(((10, -54, 0), (15, -32, 0), (19, -15, 0), (22, -5, 0), (23, -3, 0), (24, -1, 0), (25, 0, 0)), flash=50),
                       Way(dropped((29, 46), (31, 30), (33, 13), (34, 7), (35, 2), (36, 0)), flash=47),
                       Way(((15, 0, 0),), ((15, -90), (29, 0)), (1, 413), ((15, 0x6400), (19, 100)), 41),
                       grown(26, 40), (), (36, 37), SIRIUS_WAY.shown, 368, 'gauge',
                       Way(((0, -302, 0), (9, -132, 0), (12, -78, 0), (14, -47, 0), (16, -22, 0), (17, -13, 0), (18, -6, 0), (19, -1, 0), (20, 0, 0)), flash=47),
                       Way(dropped((0, 369), (5, 228), (9, 122), (12, 54), (14, 21), (15, 10), (16, 3), (17, 0)), flash=50),
                       Way(dropped((24, 44), (37, 0)), flash=44),
                       Way(((22, 0, 46), (26, 0, 29), (29, 0, 16), (31, 0, 9), (32, 0, 6), (33, 0, 3), (34, 0, 1), (35, 0, 0)), flash=41), grown(21, 40)),
    'gold': Moves(SIDES._replace(flash=41), RISE._replace(flash=35), Way(((10, -55, 0), (19, 0, 0)), flash=50), Way(dropped((29, 46), (36, 0)), flash=47),
                  Way(((15, 0, 0),), ((15, -90), (19, -56), (22, -32), (24, -18), (26, -7), (27, -3), (28, 0)), (1, 406), ((15, 0x6400), (22, 100)), 44),
                  grown(26, 40), (), (36, 26), GOLD_SHOWN, 368, 'gauge',
                  Way(((0, -302, 0), (20, 0, 0)), flash=47), Way(dropped((0, 375), (5, 229), (9, 123), (12, 55), (14, 22), (15, 11), (16, 4), (17, 0)), flash=50),
                  Way(dropped((20, 44), (25, -2), (26, 0)), flash=44), Way(((20, 0, 46), (30, 0, -2), (32, 0, 0)), flash=41), Way(((0, -302, 0), (20, 0, 0)))),
    'dj_troopers': Moves(SIDES, RISE, Way(((15, 0, 481), (30, 0, 0))), Way(((25, 0, 47), (34, 0, 0))), Way(((15, -241, 0), (25, 0, 0), (28, 0, 3), (30, 0, 0))),
                         (), dropped((15, 325), (20, 185), (24, 79), (26, 38), (27, 22), (28, 10), (29, 3), (30, 0)), (34, 35),
                         {**GOLD_SHOWN, **times({35: (7, 15), 37: (8, 16), 38: (6, 14), 39: (9, 17)})}, 368, 'gauge',
                         Way(((8, -302, 0), (14, -184, 0), (19, -91, 0), (22, -44, 0), (24, -21, 0), (25, -12, 0), (26, -5, 0), (28, 0, 0))), Way(((29, 0, 0),), fade=((29, 0x6400), (41, 100))),
                         Way(((30, 0, 10), (35, 0, 0)), fade=((30, 0x6400), (35, 100))), Way(((20, 0, 46), (30, 0, -2), (32, 0, 0))), ()),
}
OPENINGS = {'sirius': SIRIUS_WAY, 'sirius_black': SIRIUS_WAY, **MOVES}
FLASH = 0x6433
EMBLEM = 42                                 # the game's own turntable emblem begins to show
UNFADED, GLOWS = (6, 14), (0, 1)            # the gauges; what glows over the percentage


def mirrored(*boxes):
    return boxes + tuple((F.SIZE[0] - x1, y0, F.SIZE[0] - x0, y1) for x0, y0, x1, y1 in boxes)


# displays too bright for the game's glowing digits, darkened
RESORT_PERCENT = (172, 347, 214, 370), (412, 347, 455, 370)
BRIGHT = {'sirius': mirrored((174, 353, 211, 372), (50, 412, 153, 428), (80, 428, 153, 446), (159, 440, 234, 460)),
          'sirius_black': mirrored((174, 353, 211, 372), (159, 440, 234, 460)),
          **dict.fromkeys(RESORT, RESORT_PERCENT),
          'resort_anthem': RESORT_PERCENT + mirrored((52, 411, 143, 428), (80, 428, 143, 445))}

# The wide lane's frame, for 1P: the lower plates stay, lane and keys get EMPRESS's wide columns and the gauge plate is
# drawn out at columns without lettering. {column here: column there}
WIDE_LANE = 41, 0, 233, 321
LANE_COLUMNS = {25: 41, 55: 90, 73: 118, 87: 142, 105: 170, 119: 194, 137: 222, 151: 246, 169: 274}
KEY_COLUMNS = {55: 90, 71: 114, 87: 141, 103: 166, 119: 193, 135: 218, 151: 245, 167: 270, 171: 276}     # to the end of the lane's edge
PLATE, BOX = 367, 374                       # rows: the gauge plate's top, the percentage box's end
PLATE_SHIFT, BOX_SHIFT, GAUGE_SHIFT = 11, 104, 161
INSET = 16                                  # how far in the frame's outside edge stands: the border, the keys' plate, the gauge's and the lower ones alike
KEY_CAP, GAUGE_CAP = (15, 55, 90), (12, 23, 34)         # what goes in as it is; the rest up to there, and where that ends
INSIDE = {'lincle': 266, 'lincle_silver': 264, 'lincle_purple': 264}    # the lower plates' halves come nearer by columns of the empty
LOWER = 2, 3, 4, 5, 10, 11, 12, 13          # window over BPM, in front of the lettering there; their displays
# rows of the lower plates' top, columns to draw out: by 120 and 30, or by all at the first
SEAMS = {'sirius': (396, 163, 190), 'sirius_black': (396, 163, 190), 'distorted': (404, 150, 190), 'resort_anthem': (403, 140, 190),
         'resort_anthem_red': (409, 140, 190), 'resort_anthem_blue': (409, 140, 190), 'resort_anthem_silver': (409, 128, None),
         'lincle': (402, 140, 190), 'lincle_silver': (405, 140, 190), 'lincle_purple': (403, 140, 190)}
SEAM = 405, 150, 190
GAP, TRIM = (238, 402), 474                 # over the BPM display, filled with the top of 2P's score plate from x 474 on
FAR_EDGE = (615, 618), (622, 640)           # 2P's border without the slot of its progress bar, beside the movie
FAR_JOINT, FAR_MIRROR = 290, 80             # below: what is above, there and back, for the joint to 2P's plates
MARKED, MARKER_ROW, CELL = ('sirius', 'sirius_black'), 376, 7       # frames with a red marker over the gauge's bar 40, a wide lane's bar
# the wide frames' callbacks: the narrow one's display and how far right it went; 2P's
WIDE_CALLS = ({0: (1, BOX_SHIFT), 1: (2, 0), 2: (10, 0), 3: (11, 0), 4: (12, 0), 5: (13, 0), 6: (14, PLATE_SHIFT),
               **{n: (n + 8, BOX_SHIFT) for n in (7, 8, 9)}, **{n: (n + 8, 0) for n in range(10, 14)}},
              {0: (0, -BOX_SHIFT), 1: (2, 0), 2: (4, 0), 3: (5, 0), 4: (12, 0), 5: (3, 0), 6: (6, -PLATE_SHIFT - 2),
               **{n: (n, -BOX_SHIFT) for n in (7, 8, 9)}, **{n: (n + 8, 0) for n in range(10, 14)}})

# Double play. The centred lanes of the arcades are where EMPRESS's are (68); for 71 they go left with what is around them.
DOUBLE_LANES, DOUBLE_KEYS, DOUBLE_LEFT = (153, 343), (138, 331), 128
WIDE_LANES, WIDE_KEYS = (60, 347), (49, 335)
PANES = tuple((x, y, x + 117, y + 179) for x in (17, 505) for y in (28, 220))       # the windows for the movie
PANE_BAR = 200, 228                         # rows of the bar between them
LABEL = 264, 376                            # the gauge's lettering, and where it ends if that is in the lower plates; SIRIUS's arcade has it on
FEET_ENDS = {'iidx_red': 409, 'happy_sky': 409, 'distorted': 410, 'gold': 409, 'dj_troopers': 410}     # a foot of the gauge plate
LABEL_FEET = {**FEET_ENDS, 'resort_anthem_silver': 413}
GAUGE_PARTS = 'DP_GG', 'DPGG_', 'DP_JOINT', 'SP_UNIT2'
UNDER = 12                                  # rows that what stands over the lower plates goes on behind them
# SIRIUS's lower plates carry the gauge plate's feet on two raised parts, which go with it: rows, columns with their slopes, an even one;
# their ends: the first column, that where the slope at the top starts, its row, the last row beside which the borders' feet stood
SEATS, FEET, EVEN, ENDS = (396, 402), (128, 215, 425, 512), 100, (5, 22, 399, 452)
# number of a display in 68 and 71: the narrow frame's; 72's: 68's
DOUBLE = {0: 1, 1: 2, 2: 12, 3: 3, 4: 11, 5: 10, 6: 14, 7: 15, 8: 16, 9: 17, 10: 18, 11: 19, 12: 20, 13: 21}
DOUBLE_WIDE = {**{n: n for n in DOUBLE}, 1: 2, 2: 1, 6: 7, 7: 8, 8: 9, 9: 6}
DOUBLE_CALLBACKS = {402: 0, 401: 0, 212: 1, 112: 2, 311: 3, 309: 4, 310: 5, 308: 6, 305: 7, 306: 8, 307: 9, 2: 10, 3: 11, 4: 12, 1: 13}
RESORT_DOUBLE = {0: (320, 310, 32, 28), 1: (448, 449, 1, 1), 2: (192, 449, 1, 1), 3: (465, 424, 0, 0), 4: (51, 428, 0, 0),
                 5: (503, 428, 0, 0), 6: (220, 380, 0, 0), 7: (301, 335, 0, 0), 8: (310, 335, 0, 0), 9: (323, 335, 0, 0),
                 10: (298, 452, 0, 0), 11: (313, 452, 0, 0), 12: (328, 452, 0, 0), 13: (320, 433, 52, 6)}
DOUBLE_BPM, DOUBLE_PERCENT = (10, 11, 12), (7, 8, 9)
DOUBLE_RED = {4: (1, -2), 5: (58, -2), **dict.fromkeys(DOUBLE_BPM, (0, 1)), 13: (0, -1)}
DOUBLE_GOTHIC = {1: (0, 1), 2: (0, 1), 3: (-4, -1), 4: (1, -5), 5: (-1, -5), **dict.fromkeys(DOUBLE_PERCENT, (-3, -4)),
                 **dict.fromkeys(DOUBLE_BPM, (0, 1)), 13: (0, 1)}
DOUBLE_SIRIUS = {5: (0, -1), **dict.fromkeys(DOUBLE_PERCENT, (0, 1))}
DOUBLE_MOVED = {'sirius': DOUBLE_SIRIUS, 'sirius_black': DOUBLE_SIRIUS, 'happy_sky': {2: (-1, 0), 4: (-1, 0)},
                'distorted': {2: (-1, 0), 5: (0, -1)},
                'resort_anthem': {3: (-1, -1), 4: (0, -13), 5: (0, -13), **dict.fromkeys(DOUBLE_PERCENT, (0, -3)),
                                  **dict.fromkeys(DOUBLE_BPM, (0, 1)), 13: (0, -2)},
                **dict.fromkeys(('resort_anthem_red', 'resort_anthem_blue', 'resort_anthem_silver'), DOUBLE_RED),
                'lincle': {1: (0, 2), 2: (0, 2), 4: (1, -9), 5: (-1, -9), **dict.fromkeys(DOUBLE_PERCENT, (0, -4)),
                           **dict.fromkeys(DOUBLE_BPM, (0, 1))},
                'lincle_silver': DOUBLE_GOTHIC, 'lincle_purple': DOUBLE_GOTHIC}
DOUBLE_BRIGHT = {'sirius': ((300, 336, 340, 354), *mirrored((158, 446, 226, 467))),
                 **dict.fromkeys(RESORT, ((300, 328, 340, 353),)), 'resort_anthem': ((300, 328, 340, 350),)}
DOUBLE_BRIGHT['sirius_black'] = DOUBLE_BRIGHT['sirius']
# where the gauge plate is drawn out for 72, (from, to, by) of the left and right half: past the lettering
GAUGE_CUTS = {'sirius': ((305, 306, 75), (365, 366, 45), (396, 397, 30)), 'gold': ((271, 272, 75), (367, 368, 75)),
              'dj_troopers': ((222, 268, 75), (368, 418, 75)), 'resort_anthem_red': ((258, 259, 75), (383, 384, 75)),
              'resort_anthem_silver': ((256, 257, 75), (383, 384, 75)), 'lincle': ((240, 241, 75), (368, 369, 75)),
              'lincle_silver': ((222, 312, 75), (328, 418, 75))}
GAUGE_CUTS.update(sirius_black=GAUGE_CUTS['sirius'], resort_anthem_blue=GAUGE_CUTS['resort_anthem_red'],
                  lincle_purple=GAUGE_CUTS['lincle_silver'])
GAUGE_CUT = (240, 241, 75), (398, 399, 75)
ORNATE = {'lincle_silver': 357, 'lincle_purple': 357}   # rows: the keys' end, where what is under them goes over the gauge
OUTER_CUTS = {'distorted': (163, 190), 'resort_anthem_silver': (190, 191), 'lincle_silver': (140, 205), 'lincle_purple': (140, 205)}


def sheet(data):
    """The picture of a .gcz: LZSS over a header and 32-bit B G R A."""
    import numpy as np
    from PIL import Image
    raw = lzss(data[4:], struct.unpack_from('<I', data)[0])
    if raw[:2] != b'GC':
        raise ValueError('not a GCZ picture')
    w, h = struct.unpack_from('>2H', raw, 12)
    px = np.frombuffer(raw, np.uint8, w * h * 4, 24).reshape(h, w, 4)
    return Image.fromarray(px[:, :, [2, 1, 0, 3]].copy())


class Index:
    """A system.idx: rects, names, records and the first record of every animation."""
    def __init__(self, data):
        self.data = data[4:]
        self.records = struct.unpack_from('<I', self.data, 16)[0]
        at = max(m.end() for m in re.finditer(rb'\xff\xff\xff\xff.{32}', self.data, re.S))
        names = [(m[1].decode(), struct.unpack('<H', m[2])[0]) for m in re.finditer(rb'([A-Z0-9_]+)\0(..)', self.data[at:], re.S)]
        first = [n for n, _ in names].index('DOUBLE')
        self.names, self.animations = [n for n, _ in names[:first]], dict(names[first:])
        self.rects = [struct.unpack_from('<4H', self.data, 0x1b8 + 8 * n) for n in range(len(self.names))]

    def animation(self, number):
        at = self.records + 36 * number
        while True:
            record = struct.unpack_from('<6HI2h4I', self.data, at)
            if record[1] == 0xffff:
                return
            yield record
            at += 36

    def within(self, kind, what):
        """The names of the sprites that a record shows."""
        if kind == 2:
            return {n for r in self.animation(what) for n in self.within(*r[:2])}
        return {self.names[what]} if kind == 0 else set()

    def key(self, at, frame, size):
        """The values of a key list at a frame; each key is its frame and size - 1 values, 0xffff ends it."""
        value = None
        while True:
            key = struct.unpack_from('<%dh' % size, self.data, at)
            if key[0] == -1:
                return value[1:]
            if value is None or key[0] <= frame:
                value = key
            at += 2 * size


def settled(index, picture, name, gauge=None):
    """(picture, {the arcade's callback: (x, y, pivot x, pivot y)}) of an animation at its last frame, without its lanes; gauge: only
    what belongs to the gauge plate, or only the rest."""
    from PIL import Image, ImageOps
    calls = {}

    def draw(number, dx, dy, out, gauge=None):
        records = [r for r in index.animation(number) if gauge is None or gauge == any(n.startswith(GAUGE_PARTS) for n in index.within(*r[:2]))]
        frame = max((r[5] for r in records), default=0) - 1
        for kind, what, _, _, start, end, _, px, py, place, zoom, alpha, _ in reversed(records):
            if not start <= frame < end:
                continue
            x, y = index.key(place, frame, 4)[:2]
            x, y = x + dx, y + dy
            if kind == 3:
                calls[what] = x, y, px, py
            elif kind == 2:
                out = draw(what, x - px, y - py, out)
            elif index.names[what] not in SHUTTERS:
                zx, zy = index.key(zoom, frame, 4)[:2] if zoom else (100, 100)
                seen = index.key(alpha, frame, 2)[0] & 255 if alpha else 100
                left, top, w, h = index.rects[what]
                piece = picture.crop((left, top, left + w, top + h))
                if zx < 0:
                    piece, px, zx = ImageOps.mirror(piece), w - px, -zx
                if (zx, zy) != (100, 100):
                    piece = piece.resize((max(1, w * zx // 100), max(1, h * zy // 100)))
                if seen < 100:
                    piece.putalpha(piece.getchannel('A').point(lambda v: v * seen // 100))
                layer = Image.new('RGBA', F.SIZE)
                layer.paste(piece, (x - px * zx // 100, y - py * zy // 100))
                out = Image.alpha_composite(out, layer)
        return out

    return draw(index.animations[name], 0, 0, Image.new('RGBA', F.SIZE), gauge), calls


def moved(calls, name, table=MOVED):
    by = table.get(name, {})
    return {n: (*map(sum, zip(at, by.get(n, (0, 0)))), *at[2:]) for n, at in calls.items()}


def sirius(files, name):
    """((picture, displays) for single play, the same for double play with [what else there is, the gauge plate] if its foot is moved)"""
    index, picture = Index(files[1]), sheet(files[0])
    single, calls = settled(index, picture, 'SINGLE')
    double, places = settled(index, picture, 'DOUBLE')
    layers = [settled(index, picture, 'DOUBLE', gauge)[0] for gauge in (False, True)] if name in FEET_ENDS else None
    return ((single, moved({ours: calls[theirs] for theirs, ours in CALLBACKS}, name)),
            (double, moved({ours: places[theirs] for theirs, ours in DOUBLE_CALLBACKS.items() if theirs in places}, name, DOUBLE_MOVED), layers))


def whole_moves(tags):
    """A move that names a place but no zoom or turn means 1 and 0: these files leave what is usual out, where bemani's renderer
    keeps the last values. Here they are filled in."""
    from bemani.format.afp import AP2DefineSpriteTag, AP2PlaceObjectTag
    for tag in tags:
        if isinstance(tag, AP2DefineSpriteTag):
            whole_moves(tag.tags)
        elif isinstance(tag, AP2PlaceObjectTag) and tag.update and tag.transform is not None:
            has = lambda name: getattr(tag.transform, '_Matrix__%s_set' % name)
            if has('translate_xy') and not has('3d_grid'):
                tag.transform._Matrix__scale_set = tag.transform._Matrix__rotate_set = True


class Txp2:
    """A TXP2 file loaded for drawing (arcade_frame.rendered), its red marks hidden."""
    def __init__(self, data):
        import afp_blend
        import arcade_layers  # noqa: F401 - it finds the bemani package
        from bemani.format.afp import AFPRenderer, TXP2File
        from bemani.format.afp.types import Color
        afp_blend.install()
        try:
            file = TXP2File(data)
        except Exception as e:              # the reader's own errors have no type
            raise ValueError(e) from e
        self.r = AFPRenderer({}, {}, {})            # its defaults are shared by every renderer
        for shape in file.shapes:
            for part in shape.draw_params:
                if part.region is None and part.blend and (part.blend.r, part.blend.g, part.blend.b) == (1, 0, 0):
                    part.blend = Color(0., 0., 0., 0.)
            self.r.add_shape(shape.name, shape)
        for name, region in zip(file.regionmap.entries, file.texture_to_region):
            img = file.textures[region.textureno].img
            self.r.add_texture(name, img.crop((region.left // 2, region.top // 2, region.right // 2, region.bottom // 2)))
        for swf in file.swfdata:
            swf.parse()
            whole_moves(swf.tags)
            self.r.add_swf(swf.exported_name, swf)

    def length(self, clip):
        return next(len(s.frames) for s in self.r.swfs.values() if s.exported_name == clip)


def txp2(files, name, hidden=()):
    """hidden: pictures that are left out."""
    file = Txp2(files[0])
    for picture in {*hidden} & {*file.r.textures}:
        file.r.textures[picture] = file.r.textures[picture].convert('RGBA').point(lambda v: 0)
    single, double = F.rendered(file, 'single'), F.rendered(file, 'double')
    _, y, w, h = LANE
    for img, lanes in ((single, (LANE[0], LANE[0] + SIDE)), (double, DOUBLE_LANES)):
        for left in lanes:                          # some lanes stop short of the top
            line = lambda row: img.crop((left, row, left + w, row + 1))
            top = next(row for row in range(h) if line(row).tobytes() == line(100).tobytes())
            for row in range(top):
                img.paste(line(100), (left, row))
    return (single, moved(RESORT_CALLS, name)), (double, moved(RESORT_DOUBLE, name, DOUBLE_MOVED), None)


def solid(img, beside=(162, 478)):
    """Hard edges: glows stay where only black is behind them, not over the movie (between these columns)."""
    import numpy as np
    from PIL import Image
    a = np.asarray(img).astype(float)
    alpha = a[:, :, 3]
    least = np.full(alpha.shape, 1)
    least[:416, slice(*beside)] = 128
    out = np.dstack([a[:, :, :3] * alpha[:, :, None] / 255, np.where(alpha >= least, 255, 0)])
    return Image.fromarray(out.astype(np.uint8))


def readable(img, boxes, speeds):
    """Dark displays for digits the game draws as light: boxes and those of the hi-speeds, a pixel larger than the
    floating hi-speed (20 pixels wide from x - 2 on; the game's own number has 16 from x)."""
    from PIL import Image, ImageDraw
    draw = ImageDraw.Draw(img)
    for box in boxes:
        part = img.crop(box).convert('RGB')
        img.paste(Image.blend(part, Image.new('RGB', part.size, F.DARK), .78), box)
    for x, y, *_ in speeds:
        draw.rectangle((x - 3, y - 1, x + 18, y + 7), fill=F.DARK + (255,))
    return img


def rimless(picture, x, x0, x1):
    """Column x over the columns x0 to x1, where the rim of the turntable that moved would be left."""
    picture.paste(picture.crop((x, 0, x + 1, 45)).resize((x1 - x0, 45)), (x0, 0))


def keys(img):
    """Sprites 12..15: 1P's turntable and keys, with the turntable at the other side, then 2P's likewise."""
    x, y, w, h = KEYS
    one, two = (img.crop((left, y, left + w, y + h)) for left in (x, KEYS_2P))
    row = lambda left, right: img.crop((left, y, right, y + 45))
    one_turned, two_turned = one.copy(), two.copy()
    one_turned.paste(row(469, 624), (469 - SIDE - x, 0))
    two_turned.paste(row(16, 171), (16 + SIDE - KEYS_2P, 0))
    rimless(one_turned, 7, 8, 13)
    rimless(two_turned, 164, 158, 163)
    two_turned.paste(two.crop(PERCENT_SIGN), PERCENT_SIGN)
    return one, one_turned, two, two_turned


def away(box):
    """How far a part comes: from the nearer side, or from below in the middle."""
    x, y, w, _ = box
    if x + w <= F.SIZE[0] // 2 or x == 0:
        return -x - w, 0
    return (F.SIZE[0] - x, 0) if x >= F.SIZE[0] // 2 or x + w == F.SIZE[0] else (0, F.SIZE[1] - y)


def way(far, ease, up=()):
    """(frame, px beside, px below) of something that comes from `far`; up: how much higher it stands until then."""
    at = lambda points, t: next((v0 + (v1 - v0) * (t - t0) / (t1 - t0) for (t0, v0), (t1, v1) in zip(points, points[1:]) if t0 <= t < t1), points[0][1] if t < points[0][0] else points[-1][1])
    return tuple((t, round(far[0] * at(ease, t)), round(far[1] * at(ease, t)) - (round(at(up, t)) if up else 0)) for t in sorted({t for t, *_ in (*ease, *up)}))


def cuts(seam, borders, edges, upper, lower, come):
    """[(box, how it comes)]: a frame but for its lanes. seam = the row of the lower plates' top."""
    down = lambda x0, x1: (x0, seam, x1 - x0, F.SIZE[1] - seam)
    middle, above = come.fades or ((), ())
    sunk, risen = come.sunk or ((), ())
    start = come.upper[0][0]
    light = lambda kind: come.flash.get(kind, ()) if isinstance(come.flash, dict) else come.flash
    out = [(box, dict(path=way((0, -box[1] - box[3]), come.border), light=light('border'))) for box in borders]
    out += [((x, *LANE[1:2], 2, LANE[3] + 1), dict(start=come.grow[0][0], zoom=come.grow)) for x in edges]
    out += [((x, y - 1, w, h + 1), dict(path=way(away((x, y, w, h)), come.upper, risen), start=start, alpha=above, light=light('upper'))) for x, y, w, h in upper]
    for box in (down(*x) for x in lower):
        far = away(box)
        out.append((box, dict(path=way(far, come.middle), alpha=middle, light=light('middle')) if not far[0] else dict(path=way(far, come.lower, sunk), light=light('lower'))))
    return out


def arriving(box, way, right=False, end=0):
    """A part and how it comes; end: how far from the edge of the screen the plates of its side go."""
    far = -1 if right else 1
    how = dict(path=tuple((t, far * x, y) for t, x, y in way.path), start=way.path[0][0])
    if way.turn:
        x = way.corner[0] * end
        how.update(turn=tuple((t, far * a) for t, a in way.turn), pivot=((F.SIZE[0] - x if right else x) - box[0], way.corner[1] - box[1]))
    if way.fade:
        how['alpha'] = way.fade
    if way.flash:
        how['flash'] = way.flash
    return box, how


def other(box):
    return F.SIZE[0] - box[0] - box[2], *box[1:]


def opposite(box, how):
    """The same at the other side of the screen."""
    how = {**how, **({'path': tuple((t, -x, y) for t, x, y in how['path'])} if 'path' in how else {})}
    if 'turn' in how:
        how.update(turn=tuple((t, -a) for t, a in how['turn']), pivot=(box[2] - how['pivot'][0], how['pivot'][1]))
    return how


def lane_way(come, double=False, right=False):
    """How the lanes come."""
    grow = come.double_grow if double else come.grow
    if isinstance(grow, Way):
        return arriving((0, 0), grow._replace(flash=0), right)[1]
    return dict(start=grow[0][0], zoom=grow) if grow else dict(start=come.lane[0][0], path=come.lane)


def lower_parts(come, seam):
    high = F.SIZE[1] - seam
    return [arriving((0, seam, 240, high), come.lower), arriving((400, seam, 240, high), come.lower, True), arriving((240, seam, 160, high), come.middle)]


def side_parts(come, seam, border, table, inner, end, right=False):
    """Single play, one side: [(how far behind, part)]: the border, the turntable's plate up to `table`, the keys' to `inner`, the
    percentage box and the gauge to `end`."""
    top, high = LANE[3], come.row - LANE[3]
    plates = [('border', 0, table), ('plate', table, inner), (come.percent, inner, end)]
    if come.border == come.plate:                           # they come as one, in front of the others
        plates[:2] = [('border', 0, inner)]
    if come.percent == 'plate':
        plates = [(plates[0][0], 0, end)]
    boxes = [('border', (0, 0, border, top + 1)), *((name, (x0, top, x1 - x0, high)) for name, x0, x1 in plates), ('gauge', (0, come.row, end, seam - come.row))]
    behind = {'border': 0, 'gauge': 1, 'plate': 2}
    return [(behind[name], arriving(other(box) if right else box, getattr(come, name), right, end)) for name, box in boxes]


def single_parts(come, seam, edges, *halves):
    """Those in front first: the borders, the lower plates, the lanes' edges, the gauges', the keys'."""
    level = lambda *n: [part for at in n for behind, part in halves if behind == at]
    return level(0) + lower_parts(come, seam) + [((x, *LANE[1:2], 2, LANE[3] + 1), lane_way(come)) for x in edges] + level(1, 2)


def double_parts(come, how, seam):
    """Double play: what is between the lanes, beside them, and under them."""
    x0, x1 = how.lanes
    middle = (x0 + how.width + x1) // 2
    out = [arriving(box, come.centre) if box[0] < middle < box[0] + box[2] else arriving(box, come.pane, box[0] > middle) for box in how.borders(seam)]
    for x, y, w, h in how.upper(seam):
        right = x > middle - w // 2
        out += [arriving((x, y - 1, w, come.row - y + 1), come.double_plate, right), arriving((x, come.row, w, seam - come.row), come.double_gauge, right)]
    return out + lower_parts(come, seam)


def footed(img, *lanes):
    """Black under the lanes: the game's end a row over the keys, where the movie would show. lanes = (x, width)."""
    img = img.copy()
    for x, width in lanes:
        img.paste(BLACK + (255,), (x, LANE[3], x + width, LANE[3] + 1))
    return img


def part(kind, number, box, blend=0, start=0, zoom=(), pivot=(0, 0), flash=0, light=(), **way):
    x, y, _, h = box
    px, py = (0, h) if zoom else pivot                      # it grows from its foot
    return F.Record(kind, number, x + px, y + py, blend, px, py, start, zoom=zoom, **way)


def opened(first, parts, come, order):
    """The records of a frame's parts, the first one sprite number first; those that slide flash when they are there. order: what each
    was in the list, those in front first."""
    if isinstance(come, Moves):
        parts = [(first + n, *parts[n]) for n in sorted(range(len(parts)), key=order.__getitem__)]
        flash = [F.Record(0, n, *box[:2], 2, start=how['flash'], end=how['flash'] + 2, alpha=((how['flash'], FLASH),)) for n, box, how in parts if 'flash' in how]
        return flash + [part(0, n, box, 2 if how.get('alpha') else 0, **how) for n, box, how in parts]
    flash = [F.Record(0, first + n, *box[:2], 2, start=how['light'][0][0], end=how['light'][-1][0], alpha=how['light'])
             for n, (box, how) in enumerate(parts) if how.get('light')]
    return flash + [part(0, first + n, box, 2 if how.get('alpha') else 0, **how) for n, (box, how) in enumerate(parts)]


def display(come, number, narrow, x, y, px, py):
    """The record of a number callback; narrow = what the narrow frame calls it."""
    start = come.shown[narrow]
    if narrow in UNFADED:
        return F.Record(3, number, x, y, 0, px, py, start)
    alpha = (start, 0x6400), (start + 6, 0x6464 if narrow in GLOWS else 100)
    return F.Record(3, number, x, y, 2, px, py, start, alpha=alpha)


def container(img, calls, seam, black=False, come=EMPRESS):
    from PIL import Image
    x, y, w, h = LANE
    lane = Image.new('RGBA', (w, h), BLACK + (255,)) if black else img.crop((x, y, x + w, y + h))
    blank = Image.new('RGBA', (1, 1))
    first = [blank] * 3 + [lane] + [blank] * 8 + list(keys(img))
    img = footed(img, (x, w), (x + SIDE, w))
    records = [display(come, n, n, *calls[n]) for _, n in CALLBACKS]
    if isinstance(come, Moves):
        parts = single_parts(come, seam - 1, (169, 469), *(p for right in (False, True) for p in side_parts(come, seam - 1, 25, 54, 171, 240, right)))
        records += [F.Record(3, n, x, KEYS[1], start=come.there[0]) for n, x in KEY_CALLBACKS]
        records += [part(3, n, (x, *LANE[1:]), **lane_way(come)) for n, x in LANE_CALLBACKS]
        return pictured(img, first, parts, records, come)
    parts = cuts(seam - 1, ((0, 0, 25, 322), (615, 0, 25, 322)), (169, 469),
                 ((0, 322, 240, seam - 323), (400, 322, 240, seam - 323)), ((0, 240), (400, 640), (240, 400)), come)
    records += [F.Record(3, n, x, KEYS[1], start=come.keys[0][0], path=way((-240 if x < F.SIZE[0] // 2 else 240, 0), come.keys))
                for n, x in KEY_CALLBACKS]
    records += [part(3, n, (x, *LANE[1:]), start=come.grow[0][0], zoom=come.grow) for n, x in LANE_CALLBACKS]
    return pictured(img, first, parts, records, come)


MOST_TRIED = 11                             # parts; more take too long, the smallest ones stay together


def pictured(img, first, parts, records, come):
    """The container of the first sprites and a frame's parts, on the two sheets that take the least memory."""
    best, chosen = F.SIZE[0] * 2048, ()
    large = sorted(sorted(range(len(parts)), key=lambda n: -parts[n][0][2] * parts[n][0][3])[:MOST_TRIED])
    for some in (c for k in range(min(len(parts), MOST_TRIED + 1)) for c in combinations(large, k)):
        rest = tuple(box[2:] for n, (box, _) in enumerate(parts) if n not in some)
        cost = sum(w * h for w, h in rest)              # at least; the first sheet often costs too much already
        for sizes, least in ((tuple([p.size for p in first] + [parts[n][0][2:] for n in some]), 0), (rest, cost)):
            fits = F.packed(sizes) if cost < best else None
            cost = cost - least + fits[0] * fits[1] if fits else best
        if cost < best:
            best, chosen = cost, some
    order = [*chosen, *(n for n in range(len(parts)) if n not in chosen)]
    parts = [parts[n] for n in order]
    pictures = [img.crop((x, y, x + w, y + h)) for (x, y, w, h), _ in parts]
    return F.container([first + pictures[:len(chosen)], pictures[len(chosen):]], records + opened(len(first), parts, come, order))


def marked(img, name, bar):
    """The marker as wide as a bar of the wide gauge and over it: x of the bar. The red part of the trough begins there."""
    if name not in MARKED:
        return
    px = img.load()
    red = lambda x, y: px[x, y][0] > 120 and px[x, y][1] < 60
    at = [x for x in range(bar - CELL, bar + 2 * CELL) if red(x, MARKER_ROW)]
    for y in range(PLATE, SEAMS[name][0] - 1) if len(at) > 1 else ():
        mark, beside = px[at[1], y] if red(at[1], y) else None, px[at[-1] + 2, y]
        if mark or y > MARKER_ROW:
            for x in range(min(bar, at[0]), max(bar + CELL, at[-1] + 1)):
                px[x, y] = mark if mark and bar < x < bar + CELL - 1 else beside


def inset(img, name):
    """The narrow frame's lower plates, either half nearer to the middle by INSET columns, those whose ends are the most alike."""
    import numpy as np
    seam = SEAMS.get(name, SEAM)[0]
    a = np.asarray(img)[seam:].astype(int)
    out = img.copy()
    at = min(range(246, INSIDE.get(name, 285) - INSET), key=lambda x: sum(np.abs(b[:, x - 1:x + 1] - b[:, x + INSET - 1:x + INSET + 1]).sum() for b in (a, a[:, ::-1])))
    for x, there in (0, 0), (F.SIZE[0] - 1, F.SIZE[0] - INSET):         # what goes on to the screen's end: smoke, a glow
        out.paste(img.crop((x, seam, x + 1, F.SIZE[1])).resize((INSET, F.SIZE[1] - seam)), (there, seam))
    out.paste(img.crop((0, seam, at, F.SIZE[1])), (INSET, seam))
    out.paste(img.crop((F.SIZE[0] - at, seam, *F.SIZE)), (F.SIZE[0] - at - INSET, seam))
    return out


def widened(img, name, bar=307):
    """1P's wide frame out of the narrow one."""
    from PIL import Image, ImageDraw
    seam, first, second = SEAMS.get(name, SEAM)
    img, out = inset(img, name), Image.new('RGBA', F.SIZE)

    def put(x0, y0, x1, y1, x, width=None):
        piece = img.crop((x0, y0, x1, y1))
        if width:
            piece = piece.resize((width, y1 - y0), Image.NEAREST if y0 == 0 or x1 - x0 == 1 else Image.BILINEAR)
        out.paste(piece, (x, y0))

    def columns(there, y0, y1):
        for (x0, a), (x1, b) in zip(there.items(), list(there.items())[1:]):
            put(x0, y0, x1, y1, a, b - a)

    def cap(how, y0, y1):
        kept, last, there = how
        out.paste((0, 0, 0, 0), (0, y0, there, y1))
        put(0, y0, kept, y1, INSET)
        put(kept, y0, last, y1, INSET + kept, there - INSET - kept)

    put(0, seam, *F.SIZE, 0)
    put(0, 0, 25, 322, INSET)
    put(169, 0, 171, 322, 274)
    x = 603
    for x0, x1 in FAR_EDGE:
        put(x0, 0, x1, 322, x)
        for y in range(FAR_JOINT, seam):
            back = (y - FAR_JOINT) % (2 * FAR_MIRROR)
            row = FAR_JOINT - 1 - min(back, 2 * FAR_MIRROR - 1 - back)
            out.paste(img.crop((x0, row, x1, row + 1)), (x, y))
        x += x1 - x0
    columns(LANE_COLUMNS, 0, 322)
    put(0, PLATE, first, seam, PLATE_SHIFT)
    cap(GAUGE_CAP, PLATE, seam)
    put(first - 1, PLATE, first, seam, PLATE_SHIFT + first, GAUGE_SHIFT + 229 - PLATE_SHIFT - first)
    if second:
        put(first, BOX, second, seam, first + GAUGE_SHIFT - 30)
        put(second - 1, BOX, second, seam, second + GAUGE_SHIFT - 30, 30)
    put(second or first, BOX, 240, seam, (second or first) + GAUGE_SHIFT)
    put(226, PLATE, 240, BOX, 226 + GAUGE_SHIFT)
    cap(KEY_CAP, 322, PLATE)
    turntable = Image.new('L', (74, 50))                    # drawn out evenly, which leaves it round, its middle at x 63
    ImageDraw.Draw(turntable).ellipse((24, 0, 72, 48), fill=255)
    out.paste(img.crop((0, 322, 55, 372)).resize((74, 50), Image.BILINEAR), (16, 322), turntable)   # (older_disc_hook, songdb.S), down over the plate
    put(171, 322, 240, BOX, 171 + BOX_SHIFT)
    columns(KEY_COLUMNS, 322, PLATE)
    marked(out, name, bar)
    px = out.load()
    half = (GAP[1] - GAP[0]) // 2
    for n, x in enumerate(range(*GAP)):
        y = seam
        while not px[x, y][3]:
            px[x, y] = px[TRIM + min(n, 2 * half - 1 - n), y]
            y += 1
    for y, above in ((seam, 1), (PLATE, 1), (seam - 1, -1)):  # a dark line where a cut shows
        for x in range(F.SIZE[0] if y == seam else 402):
            if px[x, y][3] and not px[x, y - above][3]:
                px[x, y - above] = BLACK + (255,)
    return out


def wide_container(img, calls, name, side, black=False, effect=100):
    """effect: how wide the words for an effect are, percent."""
    come = OPENINGS.get(name, EMPRESS)
    from PIL import Image, ImageOps
    if side:                                                # drawn mirrored, so that its lettering is not
        img = ImageOps.mirror(widened(ImageOps.mirror(img), name, 306))
    else:
        img = widened(img, name)
    seam = SEAMS.get(name, SEAM)[0]
    parts = () if isinstance(come, Moves) else cuts(seam - 1, ((0, 0, 41, 322), (603, 0, 25, seam - 1)), (274,), ((0, 322, 402, seam - 323),),
                                                    ((0, 240), (400, 640), (240, 400)), come)
    turned = lambda box: other(box) if side else box
    if isinstance(come, Moves):
        parts = single_parts(come, seam - 1, (274,), *side_parts(come, seam - 1, 41, 90, 276, 402), (0, arriving((603, 0, 25, seam - 1), come.border, True, 640)))
        if side:
            parts = [(other(box), opposite(box, how)) for box, how in parts]
    elif side:
        parts = [(turned(box), {**how, 'path': tuple((t, -dx, dy) for t, dx, dy in how['path'])} if 'path' in how else how)
                 for box, how in parts]
    x, y, w, h = turned(WIDE_LANE)
    lane = Image.new('RGBA', (w, h), BLACK + (255,)) if black else img.crop((x, y, x + w, y + h))
    records = []
    for n, (narrow, dx) in WIDE_CALLS[side].items():
        x_there, *place = calls[narrow]
        records.append(display(come, n, narrow, x_there + dx + (narrow in LOWER) * (INSET if x_there < F.SIZE[0] // 2 else -INSET), *place))
        if narrow == 21 and effect != 100:
            records[-1] = records[-1]._replace(zoom=((records[-1].start, effect, 100),))
    records.append(part(0, 2, (x, y, w, h), **(lane_way(come) if isinstance(come, Moves) else dict(start=come.grow[0][0], zoom=come.grow))))
    img = footed(img, (x, w))
    blank = Image.new('RGBA', (1, 1))                       # its lane is sprite 2
    return pictured(img, [blank, blank, lane], parts, records, come)


def double(img):
    """The double frame, black wherever no movie shows."""
    from PIL import Image
    img = solid(img, (0, F.SIZE[0]))
    out = Image.new('RGBA', F.SIZE, BLACK + (255,))
    for pane in PANES:
        out.paste((0, 0, 0, 0), pane)
    out.alpha_composite(img)
    return out


def barless(img):
    """Without what holds the bar between the windows, for a frame with one window or none."""
    out = img.copy()
    top, bottom = PANE_BAR
    for x0, x1 in (132, 140), (500, 508), (616, 624):
        out.paste(img.crop((x0, top, x1, top + 1)).resize((x1 - x0, bottom - top)), (x0, top))
    return out


def seated(out, img, name, left, right):
    """The gauge plate's feet with what is under them, left and right columns further, and nothing of the borders that are not
    there beside the lower plates. A foot over their slope at the left has the corner full under it."""
    if name not in MARKED:
        return
    top, bottom = SEATS
    a, b, c, d = FEET
    out.paste(img.crop((EVEN, top, EVEN + 1, bottom)).resize((F.SIZE[0] - 2 * EVEN, bottom - top)), (EVEN, top))
    out.paste(img.crop((b, top, c, bottom)).resize((c + right - b - left, bottom - top), 0), (b + left, top))
    out.paste(img.crop((a, top, b, bottom)), (a + left, top))
    out.paste(img.crop((c, top, d, bottom)), (c + right, top))
    edge, slope, top, bottom = ENDS
    if a + left < edge:
        there = SEATS[1], top + slope - edge + 2
        out.paste(out.crop((slope + 3, there[0], slope + 4, there[1])).resize((slope + 3 - edge, there[1] - there[0])), (edge, there[0]))
        out.paste(BLACK + (255,), (edge, SEATS[0], edge + 1, there[1]))
        slope = edge
    for y in range(SEATS[0], bottom):
        x = max(edge, slope - max(0, y - top))
        out.paste(BLACK + (255,), (0, y, x, y + 1))
        if right > 0:
            out.paste(BLACK + (255,), (F.SIZE[0] - x, y, F.SIZE[0], y + 1))


def rested(out, layers, name, by, across):
    """What is over the lower plates goes on behind them, between these columns, where they leave room; the gauge plate's foot with its
    lettering, by columns to the left, lies on them."""
    from PIL import Image
    if not layers:
        return
    seam, bottom, black = SEAMS.get(name, SEAM)[0], FEET_ENDS[name], BLACK + (255,)
    px, plates, gauge = out.load(), *(layer.getchannel('A').load() for layer in layers)
    for x in range(*across):
        room = next((y for y in range(seam, seam + UNDER) if plates[x, y] > 127 or gauge[x, y] > 127), None)
        last = next((y for y in range(seam - 1, seam - 6, -1) if max(px[x, y][:3]) > 24), None)      # over its dark edge
        if room and last and room - seam > 2:
            for y in range(last + 1, room):
                px[x, y] = px[x, last]
    if by:
        foot = layers[1].crop((by, seam, F.SIZE[0], bottom))
        mask = foot.getchannel('A').point(lambda v: 255 * (v > 127))
        out.paste(Image.new('RGBA', foot.size, black), (0, seam + 1), mask)
        out.paste(foot, (0, seam), mask)


def double_left(img, name, layers=None):
    """The lanes and their gauge at the left, one large window at the right."""
    from PIL import Image
    img, seam = barless(img), SEAMS.get(name, SEAM)[0]
    out = Image.new('RGBA', F.SIZE, BLACK + (255,))
    window, middle, by = PANES[2][0], 563, DOUBLE_LEFT
    side = img.crop((window, 0, F.SIZE[0], seam))
    side.paste(side.crop((0, 150, PANES[2][2] - window, 151)).resize((PANES[2][2] - window, PANE_BAR[1] - PANE_BAR[0])), (0, PANE_BAR[0]))
    out.paste(side.crop((0, 0, middle - window, seam)), (window - by, 0))
    out.paste(side.crop((middle - window, 0, middle - window + 1, seam)).resize((by, seam)), (middle - by, 0))
    out.paste(side.crop((middle - window, 0, *side.size)), (middle, 0))
    out.paste(img.crop((PANES[0][2], 0, window + 1, seam)), (PANES[0][2] - by, 0))
    out.alpha_composite(img.crop((0, seam, *F.SIZE)), (0, seam))
    (x0, x1), bottom = LABEL, LABEL_FEET.get(name)
    if bottom:
        out.paste(img.crop((x0 - 6, seam, x0 - 5, bottom)).resize((x1 - x0, bottom - seam)), (x0, seam))
        if not layers:
            out.paste(img.crop((x0, seam, x1, bottom)), (x0 - by, seam))
    seated(out, img, name, -by, -by)
    rested(out, layers, name, by, (6, 383))
    return out


def double_wide(img, name, layers=None):
    """EMPRESS's wide lanes in the middle: widened's lane and keys for the left half, mirrored for the right one."""
    from PIL import Image, ImageDraw, ImageOps
    seam = SEAMS.get(name, SEAM)[0]
    out = Image.new('RGBA', F.SIZE, BLACK + (255,))
    img = Image.alpha_composite(out, barless(img))
    middle, there, left, top = F.SIZE[0] // 2, WIDE_LANES[0] - WIDE_LANE[0], 134, ORNATE.get(name, PLATE)
    turntable = Image.new('L', (74, 50))
    ImageDraw.Draw(turntable).ellipse((24, 0, 72, 48), fill=255)

    def half(img):
        out = Image.new('RGBA', (middle, seam))

        def put(x0, y0, x1, y1, x, width, how=Image.BILINEAR):
            out.paste(img.crop((x0, y0, x1, y1)).resize((width, y1 - y0), how), (x, y0))

        def columns(here, y0, y1, how):
            for (x0, a), (x1, b) in zip(here.items(), list(here.items())[1:]):
                put(x0 + DOUBLE_LEFT, y0, x1 + DOUBLE_LEFT, y1, a + there, b - a, how)

        out.paste(BLACK + (255,), (0, 0, middle, top))
        put(left, 0, 153, 322, 41, 19)
        columns(LANE_COLUMNS, 0, 322, Image.NEAREST)
        put(297, 0, middle, 322, 293, 27)
        corner = img.crop((128, 322, 183, 372)).resize((74, 50), Image.BILINEAR)
        out.paste(corner.crop((6, 0, 74, top - 322)), (41, 322))
        out.paste(corner, (35, 322), turntable)
        columns({**KEY_COLUMNS, 171: 280}, 322, top, Image.BILINEAR)
        put(299, 322, middle, BOX, 299, middle - 299)
        return out

    x0, x1 = OUTER_CUTS.get(name, (163, 164))
    here, x = left, 44
    for a, b, more in (x0, x1, 15), *GAUGE_CUTS.get(name, GAUGE_CUT), (F.SIZE[0] - x1, F.SIZE[0] - x0, 15), (F.SIZE[0] - left,) * 2 + (0,):
        out.paste(img.crop((here, top, a, seam)), (x, top))
        x += a - here
        if more:
            out.paste(img.crop((a, top, b, seam)).resize((b - a + more, seam - top), Image.BILINEAR), (x, top))
            x += b - a + more
        here = b
    out.alpha_composite(half(img), (0, 0))
    out.alpha_composite(ImageOps.mirror(half(ImageOps.mirror(img))), (middle, 0))
    out.paste(img.crop((0, seam, *F.SIZE)), (0, seam))
    seated(out, img, name, 44 - left, left - 44)
    rested(out, layers, name, 0, (44, 596))
    marked(out, name, 418)
    return out


class Double(NamedTuple):
    """What tells the three double layouts apart. Displays: number here -> (number in 68, how far right it went)."""
    draw: Callable
    lanes: tuple
    width: int
    box: tuple                              # the percentage box, between the turntables' and keys' pictures
    keys: tuple                             # their x, their width, the first one's sprite
    lane: int                               # sprite
    calls: tuple                            # callbacks of the lanes
    borders: Callable                       # of the lower plates' top
    upper: Callable
    displays: dict


HALVES = lambda h: ((0, 322, 320, h - 322), (320, 322, 320, h - 322))
DOUBLES = {
    'double': Double(lambda img, name, layers: img, DOUBLE_LANES, 144, (299, 341), (DOUBLE_KEYS, 171, 0x10), 2, (18, 19),
                     lambda h: ((0, 0, 138, h), (138, 0, 15, 322), (297, 0, 46, 322), (487, 0, 15, 322), (502, 0, 138, h)),
                     lambda h: ((138, 322, 182, h - 322), (320, 322, 182, h - 322)), {n: (n, 0) for n in DOUBLE}),
    'double_left': Double(double_left, (25, 215), 144, (171, 213), ((10, 203), 171, 0x15), 6, (18, 19),
                          lambda h: ((0, 0, 25, 322), (169, 0, 46, 322), (359, 0, 15, 322), (374, 0, 266, h)),
                          lambda h: ((0, 322, 374, h - 322),), {n: (n, -DOUBLE_LEFT if n in (0, 6, 7, 8, 9) else 0) for n in DOUBLE}),
    'double_wide': Double(double_wide, WIDE_LANES, 233, (299, 341), (WIDE_KEYS, 256, 0xe), 5, (22, 23),
                          lambda h: ((0, 0, 60, 322), (293, 0, 54, 322), (580, 0, 60, 322)), HALVES,
                          {n: (at, -75 if at == 6 else 0) for n, at in DOUBLE_WIDE.items()})}


def double_keys(img, how):
    """As keys(): both halves' turntable and keys, with the turntable at either side of them. The box stays as it is."""
    (left, right), width, _ = how.keys
    y, h, turn = KEYS[1], KEYS[3], how.lanes[1] - how.lanes[0]
    one, two = (img.crop((x, y, x + width, y + h)) for x in how.keys[0])
    one_turned, two_turned = one.copy(), two.copy()
    x = how.lanes[1] - 2
    one_turned.paste(img.crop((x, y, x + how.width + 11, y + 45)), (x - turn - left, 0))
    x = how.lanes[0] - 9
    two_turned.paste(img.crop((x, y, x + how.width + 11, y + 45)), (x + turn - right, 0))
    if width == KEYS[2]:
        rimless(one_turned, 7, 8, 13)
        rimless(two_turned, 164, 158, 163)
    inner = how.box[0] - left
    one_turned.paste(one.crop((inner, 0, width, h)), (inner, 0))
    two_turned.paste(two.crop((0, 0, how.box[1] - right, h)), (0, 0))
    return [one, one_turned, two, two_turned]


def double_container(img, calls, name, file, black=False, layers=None):
    come = OPENINGS.get(name, EMPRESS)
    from PIL import Image
    how, seam = DOUBLES[file], SEAMS.get(name, SEAM)[0]
    img = how.draw(img, name, layers)
    _, y, _, h = LANE
    x, at = how.lanes[0], how.keys[2]
    first = [Image.new('RGBA', (1, 1))] * at + double_keys(img, how)
    first[how.lane] = Image.new('RGBA', (how.width, h), BLACK + (255,)) if black else img.crop((x, y, x + how.width, y + h))
    img = footed(img, *((x, how.width) for x in how.lanes))
    records = [display(come, n, DOUBLE[at], calls[at][0] + dx, *calls[at][1:]) for n, (at, dx) in how.displays.items()]
    if isinstance(come, Moves):
        records += [F.Record(3, n, x, KEYS[1], start=come.there[1]) for n, x in zip((16, 17), how.keys[0])]
        records += [part(3, n, (x, y, how.width, h), **lane_way(come, True, x > how.lanes[0])) for n, x in zip(how.calls, how.lanes)]
        return pictured(img, first, double_parts(come, how, seam - 1), records, come)
    parts = cuts(seam - 1, how.borders(seam - 1), (), how.upper(seam - 1), ((0, 240), (400, 640), (240, 400)), come)
    slides = [away(box)[0] for box in how.upper(seam - 1)]
    records += [F.Record(3, n, x, KEYS[1], start=come.keys[0][0], path=way((far, 0), come.keys))
                for n, x, far in zip((16, 17), how.keys[0], slides * 2 if len(slides) == 1 else slides)]
    records += [part(3, n, (x, y, how.width, h), start=come.grow[0][0], zoom=come.grow) for n, x in zip(how.calls, how.lanes)]
    return pictured(img, first, parts, records, come)


def effect_off(source):
    """The arcade's words for no effect: EMPRESS shows nothing then, and its own words over them when there is one."""
    if (source / 'gameparts.bin').is_file():
        return next(t for n, t in Txp2((source / 'gameparts.bin').read_bytes()).r.textures.items() if n.endswith('_ef_off'))
    data = (source / 'gameparts' / 'system.idx').read_bytes()[4:]
    number = struct.unpack('<H', re.search(rb'\0EF_OFF\0(..)', data, re.S)[1])[0]
    x, y, w, h = struct.unpack_from('<4H', data, struct.unpack_from('<I', data, 4)[0] + 8 * number)
    return sheet((source / 'gameparts' / ('%d.gcz' % (y // 1024))).read_bytes()).crop((x, y % 1024, x + w, y % 1024 + h))


def worded(img, words, place):
    """The frame with these in the middle of its effector display."""
    if words:
        x, y, px, py = place
        img.alpha_composite(words, (x - px + EFFECT[0] // 2 - words.width // 2, y - py + EFFECT[1] // 2 - words.height // 2))
    return img


def play(source):
    """The maker of the play screen for the PS2 game of this folder's arcade."""
    import lincle_play
    import resort_play
    return lincle_play if source.name == 'graphic' else resort_play


def frames(source, home=False):
    """[(name, reader, its files)] of an arcade's graphics folder. home: also the frame that Lincle has of Resort Anthem's."""
    if (source / 'gmframe0.bin').is_file():
        style = RESORT if source.name != 'graphic' else {**LINCLE, **play(source).OTHERS} if home else LINCLE
        return [(name, txp2, [source / ('gmframe%d.bin' % n)]) for name, n in style.items()]
    return [(name, sirius, [source / ('gmframe%d' % n) / f for f in ('0.gcz', 'system.idx')]) for name, n in SIRIUS.items()]


def lettering(source, megamix, home=False):
    """The SIRIUS arcade's own letters for its frames, Resort Anthem's and Lincle's for those of their PS2 games; None without them or EMPRESS's container."""
    if not home and not (source / 'gameparts' / 'system.idx').is_file():
        return None
    import native_anim
    import sirius_menus
    import sirius_play
    try:
        own = sirius_menus.own_containers(megamix, (sirius_play.CONTAINER,))[sirius_play.CONTAINER]
        native = native_anim.Native(own)
        if home:
            import resort_screens
            play(source).framed(native, lambda name: resort_screens.Art((source / (name + '.bin')).read_bytes()))
            return native.packed()
        return sirius_play.container(native, sirius_menus.Arcade(source / 'gameparts'), True)
    except sirius_menus.FAILURES:
        return None


def build(folder, megamix, progress=print, home=False):
    """home: for Resort Anthem or Lincle as a PS2 game, with its own letters."""
    source = older_graphics(folder)
    if not source:
        progress('no SIRIUS, Resort Anthem or Lincle play frames in %s' % folder)
        return False
    try:
        words = effect_off(source).convert('RGBA')
    except (OSError, StopIteration, TypeError, ValueError, struct.error):
        words = None
    letters = lettering(source, megamix, home)
    tools = hashlib.sha256(Path(__file__).read_bytes() + Path(F.__file__).read_bytes() + (words.tobytes() if words else b'') + (letters or b'')).digest()
    files_of = [f + b + '.if' for f in FILES for b in ('', '_black')] + [LETTERS] * bool(letters)
    narrower = play(source).WIDE_EFFECT if home else {}
    for name, reader, files in frames(source, home):
        out = Path(megamix) / OUT / name
        try:
            data = [f.read_bytes() for f in files]
            stamp = hashlib.sha256(tools + b''.join(data)).hexdigest()
            if (out / F.STAMP).is_file() and (out / F.STAMP).read_text() == stamp and all((out / f).is_file() for f in files_of):
                progress('%s: unchanged' % name)
                continue
            (img, calls), (two, places, layers) = reader(data, name, play(source).HIDDEN) if home else reader(data, name)
            img, two, made = solid(img), double(two), {}
            if letters:
                made[LETTERS] = letters
                if home:
                    calls, places = play(source).placed(calls, places, name)
            else:
                dark = name in SIRIUS                       # its hi-speed boxes are white
                img = worded(readable(img, BRIGHT.get(name, ()), [calls[n] for n in (3, 13) if dark]), words, calls[21])
                two = worded(readable(two, DOUBLE_BRIGHT.get(name, ()), [places[3]] if dark else ()), words, places[13])
            for black, mark in ((False, ''), (True, '_black')):
                made['frame%s.if' % mark] = container(img, calls, SEAMS.get(name, SEAM)[0], black, OPENINGS.get(name, EMPRESS))
                for side in (0, 1):
                    made['%s%s.if' % (FILES[1 + side], mark)] = wide_container(img, calls, name, side, black, narrower.get(name, 100))
                for file in DOUBLES:
                    made['%s%s.if' % (file, mark)] = double_container(two, places, name, file, black, layers)
            made[F.STAMP] = stamp.encode()
        except Exception as e:  # noqa: BLE001 - one frame we cannot read must not stop the others
            progress('%s: skipped (%s)' % (name, e))
            continue
        out.mkdir(parents=True, exist_ok=True)
        (out / LETTERS).unlink(missing_ok=True)
        for file, content in made.items():
            tmp = out / (file + '.tmp')
            tmp.write_bytes(content)
            tmp.replace(out / file)
        progress('%s: made' % name)
    return True


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('arcade', type=Path)
    p.add_argument('megamix', type=Path)
    a = p.parse_args(argv)
    return 0 if build(a.arcade, a.megamix) else 1


if __name__ == '__main__':
    sys.exit(main())
