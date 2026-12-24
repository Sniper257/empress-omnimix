import struct
from types import SimpleNamespace

import arcade_layers as L

LENGTHS = {'01': 120, '02': 300, 'seq_01a': 600}
NOTES = list(range(1000, 60000, 250))


def test_clip_ranges():
    assert L.clip_ranges('01') == ('01', [])
    assert L.clip_ranges('04_2_fine') == ('04', [(2, 999)])
    assert L.clip_ranges('05_2_3_10_12') == ('05', [(2, 3), (10, 12)])
    assert L.clip_ranges('x_sun') == ('x_sun', [])


def slots(*names):
    entry = bytearray(0x800)
    for k, name in enumerate(names):
        struct.pack_into('32s', entry, L.SLOTS_AT + k * L.SLOT_LEN, name)
    return bytes(entry)


def test_clips_of_reads_slots_one_to_eight():
    assert L.clips_of(slots(b'00', b'01', b'02_3_4', b'', b'06')) == (False, [('01', []), ('02', [(3, 4)]), ('06', [])])
    assert L.clips_of(slots(b'00', b'seq', b'01')) == (True, [('01', [])])
    assert L.clips_of(slots(b'00', b'seq_boss')) == (False, [])
    assert L.clips_of(slots(b'00')) == (False, [])


def test_schedule_waits_for_a_note_after_each_clip():
    clips = [('01', []), ('02', [])]
    plan = L.schedule(LENGTHS, clips, [], NOTES, [0], 26036, 60000)
    assert plan[0][0] == 1000 and plan == L.schedule(LENGTHS, clips, [], NOTES, [0], 26036, 60000)
    for (t0, c0), (t1, _) in zip(plan, plan[1:]):
        assert 1000 <= t1 - (t0 + LENGTHS[c0] * 1000 / 60) < 3000 + 250          # 60..179 frames, then the next note
    assert all(t in NOTES for t, _ in plan)


def test_schedule_keeps_clips_to_their_measures():
    bars = list(range(0, 60000, 2000))
    plan = L.schedule(LENGTHS, [('01', [(5, 9)]), ('02', [(20, 999)])], [], NOTES, bars, 1, 60000)
    assert {c for _, c in plan} == {'01', '02'}
    assert all(10000 <= t < 20000 if c == '01' else t >= 40000 for t, c in plan)


def test_timed_clips_start_on_time_and_hold_key_presses_off():
    timed = [(30100.0, 'seq_01a'), (0.0, 'seq_01a')]
    plan = L.schedule(LENGTHS, [('02', [])], timed, NOTES, [0], 3, 60000)
    starts = [t for t, c in plan if c == 'seq_01a']
    assert starts == [0.0, 30100.0] and plan == sorted(plan)
    assert not any(c == '02' and s <= t < s + 11000 for t, c in plan for s in starts)
    assert L.schedule(LENGTHS, [], timed, [], [], 3, 60000) == sorted(timed)


def test_timeline_takes_the_good_version_of_each_label():
    layers = L.Layers.__new__(L.Layers)
    labels = {'djlv_c_01': 0, 'seq_01': 0, 'seq_02': 420, 'seq_03': 886}
    layers.r = SimpleNamespace(swfs={'x': SimpleNamespace(exported_name='seq', labels=labels)})
    layers.names = {'seq', 'seq_01a', 'seq_01b', 'seq_02_1p', 'seq_02_2p'}
    assert layers.timeline(0) == [(0, 'seq_01a'), (7000, 'seq_02_1p')]
    assert layers.timeline(60) == [(1000, 'seq_01a'), (8000, 'seq_02_1p')]
