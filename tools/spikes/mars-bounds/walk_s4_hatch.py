#!/usr/bin/env python3
"""Verifier: tube 12's S4 end (area 4 room 23, door 77). Arrive by RAM poke on the demo image with Hi-Jump, Speed
Booster, Space Jump and Screw Attack removed, place her on the upper floor in front of the hatch by a position poke, then walk left to door 48's
red hatch shooting. Once with security levels cleared, once with all of them.

    python3 tools/spikes/mars-bounds/walk_s4_hatch.py IMAGE
"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import sram_trace  # noqa: E402
from emu_checks import fusion_save as FS  # noqa: E402

MODE, SUB1, AREA, ROOM, DOOR, X, Y = 0x03000BDE, 0x03000BE0, 0x0300002C, 0x0300002D, 0x0300002E, 0x0300125A, 0x0300125C
EQ = FS.ENERGY
out = os.path.join(ROOT, "build", "verify-mars-bounds")
t = sram_trace.Tracer(sys.argv[1], os.path.join(out, "scratch-s4hatch"), timeout=58)
res = {}
st = lambda: {"area": t.read(AREA, 8), "room": t.read(ROOM, 8), "x": t.read(X, 16), "y": t.read(Y, 16)}  # noqa
playing = lambda: t.read(MODE, 16) == 1 and t.read(SUB1, 16) == 2  # noqa


def arrive():
    t.write(AREA, 8, 4); t.write(DOOR, 8, 77); t.write(0x03004E58, 32, 6); t.write(0x03004E5C, 8, 0)
    t.write(SUB1, 16, 3); t.run(10)
    for _ in range(80):
        t.run(5)
        if playing():
            break
    t.run(30)


def go(tag):
    arrive()
    t.write(X, 16, 1400); t.write(Y, 16, 575); t.run(20)   # placed on the upper floor (row 9) at block 21.9
    res[tag + "_up"] = st()
    trail = []
    for i in range(420):
        t.keys("LEFT+B" if i % 20 < 2 else "LEFT"); t.run(1)
        if i % 60 == 59:
            trail.append(st())
        if t.read(ROOM, 8) != 23:
            break
    t.keys("none"); t.run(30)
    res[tag + "_left"] = trail
    res[tag + "_end"] = st()
    t.shot(os.path.join(out, "s4hatch-%s.png" % tag))


try:
    t.run(8); t.press("A", 3, 8); t.press("A", 3, 8)
    for _ in range(60):
        t.run(5)
        if playing():
            break
    t.run(30)
    misc, sec = t.read(EQ + 12, 8), t.read(EQ + 13, 8)
    res["kit"] = [misc, sec]
    t.write(EQ + 12, 8, misc & ~0x0F)
    t.write(EQ + 13, 8, 0)
    go("sec0")
    t.write(EQ + 13, 8, sec)
    go("secall")
finally:
    t.close()
json.dump(res, open(os.path.join(out, "s4hatch.json"), "w"), indent=1)
for k, v in res.items():
    print(k, v)
