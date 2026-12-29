"""More notes for a chart of the arcade's: sounds of the music that no key plays go onto free keys. The rules are those of
2dxtra's Kiraku, the easier of its two sets (urafumen.cc of 7.2.0, licenses/2dxtra-MIT.txt), its result the same to the byte."""
import struct
from bisect import bisect_right, insort

NOTE, SAMPLE, END, MUSIC, BAR, COUNT = 0, 2, 6, 7, 12, 16
KEYS, SCRATCH, SPINS = range(7), 7, 107
APART, SAME_APART = 250, 80                             # ms between a key's notes; where both have the same sound
CROWDED, EASY_GAP, STEP = 50, 350, 10                   # a key's notes closer than EASY_GAP add a point for every STEP ms: how many are too many
BARS = 8                                                # are filled at a time
ORDER = (6, 4, 2, 0, 5, 1), (0, 2, 4, 6, 1, 5)          # the key that is taken where several are as good, by turns
FIELDS = '<iBbh'


class Sound:
    __slots__ = 'at', 'sound', 'held', 'lane'           # lane None: of the music

    def __init__(self, at, sound, held=0, lane=None):
        self.at, self.sound, self.held, self.lane = at, sound & 0xffff, held & 0xffff, lane


def heard(events):
    """What sounds when, but for the music's first: the track that goes on under all of it."""
    out, on, first = [], {}, True
    for at, kind, lane, value in events:
        if kind == MUSIC:
            if not first:
                out.append(Sound(at, value))
            first = False
        elif kind == SAMPLE and 0 <= lane <= 8:
            on[lane] = value
        elif kind == NOTE:
            lane = SCRATCH if lane == SPINS else lane
            if 0 <= lane <= SCRATCH:
                out.append(Sound(at, on.get(lane, 0), value, lane))
    return out


class Filling:
    def __init__(self, sounds):
        self.sounds, self.done, self.turn = sounds, 0, 0
        self.notes = [[i for i, s in enumerate(sounds) if s.lane == lane] for lane in range(SCRATCH + 1)]

    def often(self, length):
        """[(sound, how often)] of the next `length` ms, the most frequent last."""
        sounds, found, i = self.sounds, [], self.done
        start = sounds[i].at if i < len(sounds) else 0
        while i < len(sounds) and sounds[i].at - start < length:
            if sounds[i].lane is None:
                k = next((k for k, (sound, _) in enumerate(found) if sound == sounds[i].sound), None)
                if k is None:
                    found.insert(0, [sounds[i].sound, 1])
                elif found[k][1] < 255:
                    found[k][1] += 1
                    for k in range(k + 1, len(found)):
                        if found[k - 1][1] > found[k][1]:
                            found[k - 1], found[k] = found[k], found[k - 1]
            i += 1
        self.done = i
        return found

    def room(self, i, lane, free, last):
        """ms since the key is free if the sound has room on it, else None."""
        gap = self.sounds[i].at - free[lane]
        return gap if gap >= (SAME_APART if last[lane] == self.sounds[i].sound else APART) else None

    def before_next(self, i, lane):
        notes = self.notes[lane]
        k = bisect_right(notes, i)
        after = self.sounds[notes[k]].at if k < len(notes) else 0
        return after == 0 or after - self.sounds[i].at >= APART

    def places(self, sound, times, free, last):
        """The song's first `times` such sounds of the music, with what is on the keys before each: when they are free, their last sound."""
        for i, s in enumerate(self.sounds):
            if s.lane is not None:
                free[s.lane], last[s.lane] = s.at + s.held, s.sound
            elif s.sound == sound:
                yield i
                times -= 1
                if not times:
                    return

    def fitting(self, sound, times, free, last):
        """How many of them each key could take, None if one would be too crowded."""
        takes, points = [0] * len(KEYS), [0] * len(KEYS)
        for i in self.places(sound, times, free, last):
            for lane in KEYS:
                gap = self.room(i, lane, free, last)
                if gap is None:
                    continue
                if gap >= EASY_GAP:
                    points[lane] = max(points[lane] - (gap - EASY_GAP) // STEP, 0)
                else:
                    points[lane] += (EASY_GAP - gap) // STEP
                    if points[lane] > CROWDED:
                        return None
                if self.before_next(i, lane):
                    takes[lane] += 1
                    free[lane], last[lane] = self.sounds[i].at, sound
        return takes

    def put(self, sound, times, lane, free, last):
        for i in self.places(sound, times, free, last):
            if self.room(i, lane, free, last) is not None and self.before_next(i, lane):
                free[lane], last[lane] = self.sounds[i].at, sound
                self.sounds[i].lane = lane
                insort(self.notes[lane], i)

    def fill(self, length):
        order, latest = ORDER[self.turn], None
        for sound, times in reversed(self.often(length)):
            keys = [0] * 8, [0xffff] * 8                # as 2dxtra does, `put` goes on from where `fitting` ended: fewer notes
            takes = self.fitting(sound, times, *keys)
            if takes:
                takes = [n + (n > 0 and lane != latest) for lane, n in enumerate(takes)]
                lane = max(order, key=takes.__getitem__)
                if takes[lane]:
                    self.put(sound, times, lane, *keys)
                    latest = lane
        self.turn ^= 1


def written(sounds):
    """The events of the keys' notes with their sounds, each set halfway since the key's last note, and of the music's."""
    out, free, on = [], [0] * 8, [None] * 8
    for s in sounds:
        if s.lane is None:
            out.append((s.at, MUSIC, 0, s.sound))
        elif s.lane != SCRATCH:
            if on[s.lane] != s.sound:
                out.append((free[s.lane] + (s.at - free[s.lane] >> 1), SAMPLE, s.lane, s.sound))
                on[s.lane] = s.sound
            out.append((s.at, NOTE, s.lane, s.held))
            free[s.lane] = s.at + s.held
    return out


def harder(chart):
    """A single play chart's bytes with more notes."""
    events = []
    for event in struct.iter_unpack(FIELDS, chart):
        if event[1] == END:
            break
        events.append(event)
    else:
        raise ValueError('the chart has no end')
    end = event[0]
    sounds = heard(events)
    filling, had = Filling(sounds), sum(s.lane is not None for s in sounds)
    bars = [at for at, kind, _, _ in events if kind == BAR][BARS - 1::BARS]
    for since, at in zip([0] + bars, bars + [end]):
        filling.fill(at - since)
    more, out, track = sum(s.lane is not None for s in sounds) - had, [], False
    for at, kind, lane, value in events:
        if kind in (NOTE, SAMPLE) and lane not in (SCRATCH, SPINS) or kind == MUSIC and track:
            continue
        track |= kind == MUSIC
        out.append((at, kind, lane, value + more if kind == COUNT and lane == 0 else value))
    out += written(sounds) + [(end, END, 0, 0)]
    out[1:] = sorted(reversed(out[1:]), key=lambda e: e[0])
    return b''.join(struct.pack('<iBbH', *e[:3], e[3] & 0xffff) for e in out)
