"""Spike (lane PC, 2026-11-22): the yardstick for an elevator ride up, Fusion's own. An image with both hook units and
the hero units on the bare MARS base, crossings/links.json (no elevator end linked), a cold-boot arrival into Sector
4's elevator room (fusion:md-s4-elev-s4) for the hero; once stopped, UP on the platform rides Fusion's own elevator up
into the Main Deck's room 26. Every frame from the ride's start: Fusion's mode, area, room, the hero's pose, x, y and
the camera (gBg1XPosition, gBg1YPosition); pictures every 20 frames.

    python3 tools/spikes/m15-playtest/elevator_vanilla.py [samus|soma]
Outputs in build/m15-playtest/elevator-vanilla/.
"""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from emu_checks import _common as C  # noqa: E402
import projconfig  # noqa: E402
import sram_trace as T  # noqa: E402

OUT = os.path.join(projconfig.BUILD, "m15-playtest", "elevator-vanilla")
os.makedirs(OUT, exist_ok=True)
C._STATE["out"] = OUT
F_MODE, F_SUB1, F_AREA, F_ROOM = 0x03000BDE, 0x03000BE0, 0x0300002C, 0x0300002D
F_X, F_Y, F_POSE = 0x0300125A, 0x0300125C, 0x03001245
CAM_X, CAM_Y = 0x03001228, 0x0300122A


def row(t, i):
    return (i, t.read(F_MODE, 16), t.read(F_SUB1, 16), t.read(F_AREA, 8), t.read(F_ROOM, 8), t.read(F_POSE, 8),
            t.read(F_X, 16), t.read(F_Y, 16), t.read(CAM_X, 16), t.read(CAM_Y, 16))


def main():
    hero = sys.argv[1] if len(sys.argv) > 1 else "samus"
    start, key, room = (sys.argv[2], sys.argv[3], int(sys.argv[4])) if len(sys.argv) > 4 else ("md-s4-elev-s4", "UP", 26)
    img, info = C.build_variant("elev-vanilla-%s-%s" % (hero, start), units="all", hero_units=True,
                                cold_boot_arrival="fusion:" + start, cold_boot_hero=hero,
                                **C.base_opts("mars"))
    t = T.Tracer(img, os.path.join(OUT, "tmp-" + hero))
    rows = []
    try:
        t.cmd("reset")
        for i in range(500):
            t.run(1)
            if t.read(F_MODE, 16) == 1 and t.read(F_SUB1, 16) == 2 and t.read(F_POSE, 8) == 57:
                break
        t.run(30)
        for k in ("RIGHT", "LEFT"):             # turn about first, as x_crossings' walk does
            t.keys(k)
            t.run(2)
            t.keys("none")
            t.run(20)
        t.keys(key)
        t.run(20)
        t.keys("none")
        for i in range(700):
            t.run(1)
            rows.append(row(t, i))
            if i % 20 == 0:
                t.shot(os.path.join(OUT, "%s-%s-%03d.png" % (hero, start, i)))
            if rows[-1][4] == room and rows[-1][5] == 57 and i > 50:
                break
    finally:
        t.close()
    with open(os.path.join(OUT, "%s-%s.json" % (hero, start)), "w") as f:
        json.dump(rows, f)
    last = None
    for r in rows:
        if r[1:6] != last or r[0] % 20 == 0:
            print(r)
            last = r[1:6]


if __name__ == "__main__":
    main()
