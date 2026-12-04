import arcade_layers as L


def test_eligible_names():
    assert L.eligible('01') == ('01', True)
    assert L.eligible('03_1_3') == ('03', True)
    assert L.eligible('04_2_fine') == ('04', False)
    assert L.eligible('05_2_3_1_1') == ('05', True)
    assert L.eligible('x_sun') == ('x_sun', True)


def test_schedule_waits_for_a_note_after_each_clip():
    notes = list(range(1000, 60000, 250))
    plan = L.schedule({'01': 120, '02': 300}, notes, 26036, 60000)
    assert plan[0][0] == 1000 and plan == L.schedule({'01': 120, '02': 300}, notes, 26036, 60000)
    for (t0, c0), (t1, _) in zip(plan, plan[1:]):
        gap = t1 - (t0 + {'01': 120, '02': 300}[c0] * 1000 / 60)
        assert 1000 <= gap < 3000 + 250                                  # 60..179 frames, then the next note
    assert all(t in notes for t, _ in plan)


def test_clips_of_reads_slots_one_to_eight():
    entry = bytearray(0x800)
    for k, name in ((0, b'00'), (1, b'01'), (2, b'02_3_4'), (5, b'06')):
        entry[L.SLOTS_AT + k * L.SLOT_LEN:L.SLOTS_AT + k * L.SLOT_LEN + len(name)] = name
    assert L.clips_of(bytes(entry)) == ['01', '06']
