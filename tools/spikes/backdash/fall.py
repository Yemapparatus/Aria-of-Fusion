#!/usr/bin/env python3
"""Soma's fall after the top of a jump in plain vanilla Aria (the yardstick for the station's; m3-heroes.md section 5).

    python3 tools/spikes/backdash/fall.py      (from the repository root; output build/backdash/fall.json)

Every ability soul given. From x 200 of 00-00: a full jump (A held), jumps let go after 1, 6 and 12 frames, a double
jump at the top, a Hippogryph rise and its fall. Per frame: y, vy, the animation."""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bd_lib as B  # noqa: E402

out = os.path.join(B.ROOT, "build", "backdash")
t, d = B.boot("vanilla", out, "fall")
res = {}
try:
    lst = B.anim_list(t, d)
    for o, v in ((0x02013392, 0x11), (0x02013393, 0x11), (0x02013394, 0x11), (0x02013396, 0x3F)):
        t.write(o, 8, v)
    t.run(60)
    for name, seq, n in (("full", [(0, "A"), (40, "none")], 70), ("tap1", [(0, "A"), (1, "none")], 40),
                         ("hold6", [(0, "A"), (6, "none")], 50), ("hold12", [(0, "A"), (12, "none")], 60),
                         ("double", [(0, "A"), (22, "none"), (24, "A"), (50, "none")], 100),
                         ("hippo", [(0, "UP"), (2, "UP+L"), (4, "none")], 110)):
        rows, keys = [], dict(seq)
        for f in range(n):
            if f in keys:
                t.keys(keys[f])
            t.run(1)
            s = B.state(t, d, lst)
            rows.append([f, round(s["y"], 4), round(s["vy"], 5), s["anim"]])
        res[name] = rows
        t.keys("none")
        t.run(60)
finally:
    t.close()
with open(os.path.join(out, "fall.json"), "w") as f:
    json.dump(res, f)
print("ok", list(res))
