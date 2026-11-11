#!/usr/bin/env python3
"""Verifier's emulator check (port-mars-bounds.md, "Independent verification"): on the seeded MARS demo image, put
Samus at a tube end by a RAM-poked room load (gCurrentArea, gLastDoorUsed, ColorFadingStart(6) fields,
gSubGameMode1 = LOADING_ROOM, as ConnectionCheckAreaConnection does), then walk away from the tube with simple
inputs (hold a direction, shoot, jump), first without Screw Attack, then (re-arrived) with it. Records room, x, y.

    python3 tools/spikes/mars-bounds/walk_tubes.py IMAGE AREA DOOR DIR [label]
DIR is RIGHT or LEFT (away from the tube). Outputs build/verify-mars-bounds/walk-<label>.json and screenshots.
"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import sram_trace  # noqa: E402

MODE, SUB1, AREA, ROOM, DOOR = 0x03000BDE, 0x03000BE0, 0x0300002C, 0x0300002D, 0x0300002E
X, Y = 0x0300125A, 0x0300125C
FADING = 0x03004E58                       # gColorFading (mf linker.ld)
from emu_checks import fusion_save as FS  # noqa: E402
EQ12 = FS.ENERGY + 12
SCREW = int(os.environ.get("CLEAR", "0x08"), 0)   # misc bits cleared in the first walk (0x08 Screw; 0x0F also Hi-Jump, Speed, Space Jump)
JUMP = int(os.environ.get("JUMP", "14"))


def main():
    img, area, door, d = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
    label = sys.argv[5] if len(sys.argv) > 5 else "a%dd%d" % (area, door)
    out = os.path.join(ROOT, "build", "verify-mars-bounds")
    os.makedirs(out, exist_ok=True)
    t = sram_trace.Tracer(img, os.path.join(out, "scratch-" + label), timeout=58)
    res = {"image": os.path.relpath(img, ROOT), "area": area, "door": door, "dir": d}

    def st():
        return {"area": t.read(AREA, 8), "room": t.read(ROOM, 8), "x": t.read(X, 16), "y": t.read(Y, 16),
                "sub1": t.read(SUB1, 16)}

    def playing():
        return t.read(MODE, 16) == 1 and t.read(SUB1, 16) == 2

    def arrive():
        t.write(AREA, 8, area)
        t.write(DOOR, 8, door)
        t.write(FADING, 32, 6)
        t.write(FADING + 4, 8, 0)
        t.write(SUB1, 16, 3)
        t.run(10)
        for _ in range(80):
            t.run(5)
            if playing():
                break
        t.run(30)
        return st()

    def walk(tag):
        trail = []
        for i in range(600):
            k = d
            ph = i % 60
            if ph < JUMP:
                k = d + "+A"           # spin jump forward
            elif 30 <= ph < 32:
                k = d + "+B"           # shoot hatches
            t.keys(k)
            t.run(1)
            if i % 60 == 59:
                trail.append(st())
        t.keys("none")
        t.run(20)
        t.shot(os.path.join(out, "walk-%s-%s.png" % (label, tag)))
        return trail

    try:
        t.run(8)
        t.press("A", 3, 8)
        t.press("A", 3, 8)
        for _ in range(60):
            t.run(5)
            if playing():
                break
        t.run(30)
        res["new"] = st()
        kit = t.read(EQ12, 8)
        res["kit_eq12"] = kit
        t.write(EQ12, 8, kit & ~SCREW)
        res["arrive_noscrew"] = arrive()
        res["walk_noscrew"] = walk("noscrew")
        t.write(EQ12, 8, kit)
        res["arrive_screw"] = arrive()
        res["walk_screw"] = walk("screw")
    finally:
        t.close()
    json.dump(res, open(os.path.join(out, "walk-%s.json" % label), "w"), indent=1)
    for k in ("new", "arrive_noscrew", "arrive_screw"):
        print(k, res.get(k))
    for k in ("walk_noscrew", "walk_screw"):
        print(k, [(s["area"], s["room"], s["x"], s["y"]) for s in res.get(k, [])])


main()
