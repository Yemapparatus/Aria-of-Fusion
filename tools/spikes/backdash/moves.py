#!/usr/bin/env python3
"""Soma's back-dash, slide and Hippogryph in plain vanilla Aria (the yardstick for the station; docs/design/m3-heroes.md
section 5). Every ability soul given (owned once, switched on). From x 200 facing right in 00-00:

    python3 tools/spikes/backdash/moves.py vanilla|demo      (from the repository root)

Trials: back-dash; slide (DOWN+A), slide then A at frames 4 and 10, slide with DOWN let go at frame 6; Hippogryph on
the ground (UP+L), in the air (A, then L at frames 6 and 14), and L in the air at the top of a double jump. Per frame:
position, speeds, animation, facing, the m4a channels, OAM entries 0-31 (attributes), BLDCNT/BLDALPHA.
Output: build/backdash/moves-<kind>.json and screenshots."""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bd_lib as B  # noqa: E402

kind = sys.argv[1]
out = os.path.join(B.ROOT, "build", "backdash")
os.makedirs(out, exist_ok=True)
t, d = B.boot(kind, out, "moves-" + kind)
res = {"kind": kind}


def norm(p):
    return p - d if d and 0x08000000 + d <= p < 0x0A000000 else p


def snd():
    m = bytes(t.mem(B.SND + 0x50, 12 * 0x40))
    return [(i, m[i * 0x40], hex(norm(int.from_bytes(m[i * 0x40 + 0x24:i * 0x40 + 0x28], "little"))))
            for i in range(12) if m[i * 0x40]]


def oam():
    m = bytes(t.mem(0x07000000, 32 * 8))
    return [[int.from_bytes(m[i * 8 + k:i * 8 + k + 2], "little") for k in (0, 2, 4)] for i in range(32)
            if (int.from_bytes(m[i * 8:i * 8 + 2], "little") & 0x0300) != 0x0200]


def x():
    return B.state(t, d, lst)["x"]


def goto(xt):
    if x() > xt:
        t.keys("LEFT")
        for _ in range(400):
            t.run(1)
            if x() <= xt - 20:
                break
    t.keys("RIGHT")
    for _ in range(400):
        t.run(1)
        if x() >= xt:
            break
    t.keys("none")
    t.run(40)


def trial(tag, plan, n=60, shots=()):
    rows = []
    k = None
    for f in range(n):
        if f in plan:
            k = plan[f]
            t.keys(k)
        t.run(1)
        s = B.state(t, d, lst)
        del s["e"]
        s.update({"f": f, "k": k, "snd": snd(), "oam": oam(), "bld": [t.read(0x04000050, 16), t.read(0x04000052, 16)]})
        rows.append(s)
        if f in shots:
            t.shot(os.path.join(out, "moves-%s-%s-%02d.png" % (kind, tag, f)))
    t.keys("none")
    t.run(40)
    res[tag] = rows


try:
    lst = B.anim_list(t, d)
    for o, v in ((0x02013392, 0x11), (0x02013393, 0x11), (0x02013394, 0x11), (0x02013396, 0x3F)):
        t.write(o, 8, v)
    t.run(2)
    goto(200)
    trial("backdash", {0: "L", 2: "none"}, 40, shots=(2, 5, 9))
    for tag, plan in (("slide", {0: "DOWN", 2: "DOWN+A", 4: "DOWN"}),
                      ("slide_a4", {0: "DOWN", 2: "DOWN+A", 4: "DOWN", 6: "DOWN+A", 18: "none"}),
                      ("slide_a10", {0: "DOWN", 2: "DOWN+A", 4: "DOWN", 12: "DOWN+A", 24: "none"}),
                      ("slide_up6", {0: "DOWN", 2: "DOWN+A", 4: "DOWN", 8: "none"})):
        goto(200)
        trial(tag, plan, 60, shots=(6, 12) if tag == "slide" else ())
        t.keys("none")
        t.run(20)
    goto(200)
    trial("hippo_ground", {0: "UP", 2: "UP+L", 4: "none"}, 80, shots=(6, 14, 24))
    for a in (6, 14):
        goto(200)
        trial("hippo_air%d" % a, {0: "A", a: "A+L", a + 2: "A", 30: "none"}, 90)
    goto(200)
    trial("hippo_after_dj", {0: "A", 22: "none", 24: "A", 40: "A+L", 42: "none"}, 100)
finally:
    t.close()
with open(os.path.join(out, "moves-%s.json" % kind), "w") as f:
    json.dump(res, f)
print(kind, "trials", [k for k in res if k != "kind"])
