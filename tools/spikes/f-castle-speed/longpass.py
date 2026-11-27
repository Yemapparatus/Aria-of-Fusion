#!/usr/bin/env python3
"""f-castle-speed spike: the long passes of Aria's main loop in a lag.py run made with DETAIL=1, beside what her unit's
counters said on the frames around them (her update's cost, its segments, the resyncs CTL+0x10, the kinds walk's
countdown 0x0203DC29, Aria's cells read CTL+0xF0, CTL+0x40).

    python3 tools/spikes/f-castle-speed/longpass.py build/f-castle-speed/<tag> [N] [MIN]"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import flib  # noqa: E402

d = sys.argv[1]
n = int(sys.argv[2]) if len(sys.argv) > 2 else 1
lim = int(sys.argv[3]) if len(sys.argv) > 3 else 228
st = [(int(f[0]), int(f[6])) for f in (ln.split() for ln in open(os.path.join(d, "stamps-%d.txt" % n))) if len(f) >= 7]
rows = {r[0]: r for r in json.load(open(os.path.join(d, "detail-%d.json" % n)))}
hist = {}
for ((f0, _), (f1, v1)), w in zip(zip(st, st[1:]), flib.pass_work(st)):
    hist[w // 20 * 20] = hist.get(w // 20 * 20, 0) + 1
    if w >= lim:
        around = [rows.get(f) for f in range(f0, f1 + 2)]
        print("pass ending frame %d: %d lines" % (f1, w))
        for r in around:
            if r:
                # frame, aria, update, hook, 9 segs, resyncs, kinds wait, cells made, ctl40
                print("   f%d upd %d hook %d segs %s resync %d kw %d cells %d c40 %02X end %d updates %d" %
                      (r[0], r[2], r[3], r[4:13], r[13], r[14], r[15], r[16], r[17], r[18]))
print("histogram (lines, passes):", sorted(hist.items()))
