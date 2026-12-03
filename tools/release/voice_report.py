#!/usr/bin/env python3
"""How hard each chart of some arcade songs drives the game's keysound player, in the native (EMPRESS) layout.

  python3 voice_report.py ARCADE_DATA 23082 23056 ...      (the batch's arcade folder, then song ids)

Per chart, from its autoplay (every note sound and BGM sound the bank plays; the backing track is the stream):
  voices      the most sounds playing at once (the game has 22)
  starts      the most sounds started in any 1 s
  bgm         of those, BGM sounds (the legacy layout premixes these; that fixed STARLiGHT)
  KB/s        the most sample data started in any 1 s (stereo SPU-ADPCM)
  >8 >11 >14  seconds with more than 8, 11, 14 sounds playing at once
  st>70       seconds inside a 1 s span that starts more than 70 sounds (arcade_convert.RUSH_STARTS)
--timeline SPA prints that chart of each song in 5 s steps: the most at once, sounds and BGM sounds started, KB.
STARLiGHT (23082) glitches in the native layout and ARCANA (23056) does not, both at 15 voices: compare their other
columns to find the measure that tells such songs apart. Per-chart keysound files (music_data +0x684) are not read
here: those charts are counted with the song's own file.
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import arcade_batch as B  # noqa: E402
import arcade_convert as C  # noqa: E402


def main(argv=None):
    p = argparse.ArgumentParser(description='Keysound load per chart, native layout')
    p.add_argument('arcade', type=Path, help='folder searched for <id>.ifs files and <id>/ song folders')
    p.add_argument('ids', type=int, nargs='+')
    p.add_argument('--timeline', metavar='CHART', help='also print this chart (e.g. SPA) of each song in 5 s steps')
    a = p.parse_args(argv)
    sources = B.find_sources(a.arcade)
    print('%-6s %-5s %6s %6s %6s %7s %6s %6s %6s %6s' % ('song', 'chart', 'voices', 'starts', 'bgm', 'KB/s',
                                                         '>8', '>11', '>14', 'st>%d' % C.RUSH_STARTS))
    lines = []
    for sid in a.ids:
        src = sources.get(sid)
        if src is None:
            print('%-6d not found under %s' % (sid, a.arcade))
            continue
        try:
            load = C.native_load(src)
        except Exception as e:  # noqa: BLE001 - report and go on
            print('%-6d %s: %s' % (sid, type(e).__name__, e))
            continue
        for name in sorted(load, key=lambda n: (n[:2], 'BNHAXL'.find(n[2]) if len(n) > 2 else 9)):
            v = load[name]
            print('%-6d %-5s %6d %6d %6d %7d %6.1f %6.1f %6.1f %6.1f' % (
                sid, name, v['voices'], v['starts'], v['bgm_starts'], v['kbps'],
                v['over8_s'], v['over11_s'], v['over14_s'], v['rush_s']))
            if a.timeline and name == a.timeline.upper():
                lines.append((sid, name, v['timeline']))
    for sid, name, line in lines:
        print()
        print('%d %s, 5 s steps:  from  at-once  starts  bgm   KB' % (sid, name))
        for ms, at_once, starts, bgm, kb in line:
            print('%22d:%02d %8d %7d %4d %5d' % (ms // 60000, ms // 1000 % 60, at_once, starts, bgm, kb))
    return 0


if __name__ == '__main__':
    sys.exit(main())
