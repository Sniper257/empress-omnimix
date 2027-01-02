"""The SIRIUS arcade's sounds for its look (sirius_menus.py): EMPRESS's sound files with the arcade's in them.

Its sys_sound.ssp numbers its sounds as the PS2 game's banks do, only with others between: many are the same recordings,
which tells which is which. Bank 1 (file 1) has 1 to 5 as the arcade's 21 to 25, 9 as 31, 11 to 13 as 33 to 35, bank 0
(file 2) 9 and 10 as 44 and 45. The sounds that differ and stand between those are replaced; of the menu music, song
select's (3) is known from the arcade's program, the title's (6) and START's sound (28) from a recording of the machine, mode
select's (2) is by its place in the list; records, statistics and rivals keep it playing (launcher, MENU_MUSIC).
The rest of what the menus play has the arcade's nearest in length and tone that nothing else plays, where there is one.
The results' music and ticks are the arcade's own already.
"""
from pathlib import Path

import arcade_voices
import keysound_bank
import older_sounds
import select_music

PER_SOUND = 20                                          # slots
VOLUMES = {1: {22: 90}}                                 # of slots without one; as the arcade's to its cursor (31), slot 9 here
BANKS = {1: {6: 27, 7: 29, 8: 30, 15: 30, 19: 37,       # file: {EMPRESS's sound: the arcade's}; GAME OVER, OK, back
             16: 31, 18: 31, 17: 29, 20: 46, 24: 47,    # a value's change, OK; by length and tone: song select's
             22: 58},                                   # nothing in EMPRESS's: a page of PARTY MODE's stories (party_screens.c)
         2: {1: 4, 2: 5,                                # the menus' two loops, picked by ear by the project's owner
             3: 26, 4: 28,                              # a song's pick and the mode's; the start from FREE's menu
             5: 42, 6: 40, 7: 53}}                         # the first event's pick, PARALLEL ROTATION's gate; by length and tone: a jingle
ONCE = {2: (6,)}                                        # EMPRESS's sound of her gate goes on until PLACE is there, the arcade's ends by itself
CHOSEN = 2, 11, 'sirius'                                # file, slot: what CUSTOMIZE's voice says when it is chosen (0x2651c0), its call
ROOM = 1 << 16
SAME = {1: ((7, 17), (8, 15), (16, 18))}                # {file: slots with the same sound: kept once}
JINGLES = {1: {23: (59, 17, 44032), 10: (43, 17, None)}}        # {file: {a slot that plays nothing of its own: (the arcade's, the slot it is as loud as, its bytes, else what is left)}}:
                                                        # an event of PARTY MODE was won; a pick in the small menu after the results (launcher, RESULT_PICK).
                                                        # Not in file 2: a sample more there moves every sound of song select that comes after it, the folders' voices too
PARTY = (13, 15, 16, 17, 18, 19, 20)                    # PARTY MODE's music, from the arcade's program: the choice of an event, its stories', the result
MUSIC = {44: 3, 48: 2}                                  # file: loop. Song select, the menus
LISTS = {**{'event%d' % i: n for i, n in enumerate((8, 9, 10, 11, 12, 7))}, 'course': 13}     # PARALLEL ROTATION's folders, the first event, COURSE SELECT
PICKS = 50, 51, 52, 53, 54                              # a song's pick in those folders (arcade_voices.py)
SELECTS = 61, 62, 63, 64                                # slots: the select music of dj TAKA, L.E.D., SUPER STAR and Galdeira
PICK_BANK, PICK_SOUND = 3, 1                            # the file with TAKA's pick in EMPRESS, its one sound
TITLE = {52: 6}                                         # played once; the screen goes on after 26 seconds, the arcade's as EMPRESS's
FILES = (*BANKS, *MUSIC, *TITLE)


def find(data, place=older_sounds.PLACES[0]):
    ssp = Path(data) / place.split('/', 1)[1] / older_sounds.FILE
    return ssp if ssp.is_file() and older_sounds.table(ssp) else None


def picks(ssp, megamix):
    """{pickN: a bank for the sound of a pick with the select music N, selectN: that music}; the last bank is for EMPRESS's own."""
    empress = lambda file: select_music.empress(megamix, file).read_bytes()
    own = select_music.alone(empress(PICK_BANK), PICK_SOUND, empress(select_music.SYSTEM_BANK), select_music.DECIDE_SLOT)
    room = (select_music.LARGEST_BANK - len(own)) // 2 + keysound_bank.read(own)['samples'][0]['bytes']          # of each of its two channels
    out = {'pick%d' % (len(SELECTS) + 1): own}
    for n, slot in enumerate(SELECTS, 1):
        jingle = older_sounds.sound(ssp, older_sounds.SELECTS[17][slot])
        out['pick%d' % n] = select_music.with_sounds(own, {PICK_SOUND: jingle}, room, select_music.LARGEST_BANK)
        out['select%d' % n] = select_music.stream(older_sounds.sound(ssp, slot))
    return out


def made(ssp, megamix):
    """{file, or partyN for PARTY MODE's music: bytes}."""
    sound = lambda n: older_sounds.sound(ssp, n * PER_SOUND)
    out = {file: select_music.with_sounds(select_music.empress(megamix, file).read_bytes(), {a: sound(b) for a, b in slots.items()}, once=ONCE.get(file, ()))
           for file, slots in BANKS.items()}
    file, slot, call = CHOSEN
    voices = Path(ssp).with_name('sys_voice.2dx')
    if voices.is_file():
        out[file] = select_music.with_sounds(out[file], {slot: arcade_voices.calls(voices, arcade_voices.SIRIUS_CALLS)[call]}, ROOM,
                                             select_music.empress(megamix, file).stat().st_size)
    for file, slots in JINGLES.items():
        own = select_music.empress(megamix, file).read_bytes()
        out[file] = select_music.once(out[file], SAME[file])
        for slot, (n, like, room) in slots.items():
            out[file] = select_music.with_another(out[file], slot, like, sound(n), len(own), own, room or len(own) - len(out[file]) - 16)
    for file, volumes in VOLUMES.items():
        bank = bytearray(out[file])
        for slot, volume in volumes.items():
            bank[slot * 16 + 12] = volume                   # keysound_bank.py: a row's bytes
        out[file] = bytes(bank)
    out.update((file, select_music.stream(sound(n))) for file, n in {**MUSIC, **LISTS}.items())
    out.update((file, select_music.stream(sound(n), repeats=False)) for file, n in TITLE.items())
    out.update(picks(ssp, megamix))
    out.update(('party%d' % i, select_music.stream(sound(n))) for i, n in enumerate(PARTY))
    return out
