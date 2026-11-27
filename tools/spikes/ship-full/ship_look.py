#!/usr/bin/env python3
"""Spike (lane S of batch 16): the full-size ship in 05-07, looked at. The ship-garden image (tools/emu_checks/
ship_garden.py), New at the landing for HERO: screenshots while it comes down and lowers the hero, at the question,
standing; then the hero walks out from under it and back, stands in the beam, is taken up, asked (the beam's question),
answers Cancel and is lowered again. Per frame: the phase, the ship's origin, the window, the hero's place, the
question's state. Numbers and screenshots under build/ship-full/look-HERO/.

    python3 tools/spikes/ship-full/ship_look.py [soma|samus]
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "..")))
import projconfig  # noqa: E402
from emu_checks import _common as C  # noqa: E402
from emu_checks import ship_garden as G  # noqa: E402


def row(t, i):
    return {"i": i, "phase": t.read(G.ST + 2, 8), "timer": t.read(G.ST + 3, 8), "y": G.sx(t.read(G.ST + 6, 16)),
            "win": bool(t.read(G.DISPCNT, 16) & 0x2000), "wv": t.read(G.WIN0V, 16), "px": G.sx(t.read(G.PX, 16)),
            "py": G.sx(t.read(G.PY, 16)), "landing": t.read(G.LANDING, 8), "hold": t.read(0x0200042C, 32) & 1,
            "a074": t.read(0x0200A074, 8)}


def main(argv):
    hero = argv[0] if argv else "soma"
    base = os.path.join(projconfig.BUILD, "ship-full")
    C.set_out(base)
    out = os.path.join(base, "look-" + hero)
    os.makedirs(out, exist_ok=True)
    R = G.Run("ship-look-" + hero, hero)
    t = R.start()
    rows = []
    shots = {10: "1-coming", 40: "2-coming", 75: "3-landed", 95: "4-lowering", 115: "5-lowering"}
    try:
        for i in range(400):
            t.run(1)
            r = row(t, i)
            rows.append(r)
            if i in shots:
                t.shot(os.path.join(out, shots[i] + ".png"))
            if r["landing"] == 2:
                break
        R.p.run(14)
        t.shot(os.path.join(out, "6-question.png"))
        R.answer("stay")
        R.p.run(40)
        t.shot(os.path.join(out, "7-standing.png"))
        rows.append(dict(row(t, -1), what="after save"))
        # out from under the hatch and back, then stand still
        R.p.keys("RIGHT")
        R.p.run(30)
        R.p.keys("none")
        R.p.run(10)
        R.p.keys("LEFT")
        for _ in range(240):
            R.p.run(1)
            if abs(G.sx(t.read(G.PX, 16)) - G.CX) <= 4:
                break
        R.p.keys("none")
        shots = {20: "8-beam-coming", 50: "9-locked", 90: "10-taken-up", 110: "11-taken-up"}
        for i in range(400):
            t.run(1)
            r = row(t, 1000 + i)
            rows.append(r)
            if i in shots:
                t.shot(os.path.join(out, shots[i] + ".png"))
            if r["landing"] == 2:
                break
        R.p.run(14)
        t.shot(os.path.join(out, "12-beam-question.png"))
        R.p.press("B", 2, 2)
        for i in range(120):
            t.run(1)
            r = row(t, 2000 + i)
            rows.append(r)
            if i == 30:
                t.shot(os.path.join(out, "13-lowered-again.png"))
        t.shot(os.path.join(out, "14-after.png"))
    finally:
        t.close()
    with open(os.path.join(out, "rows.json"), "w") as f:
        json.dump(rows, f)
    last = None
    for r in rows:
        k = (r["phase"], r["landing"], r["win"], r["hold"])
        if k != last:
            print(r)
            last = k


if __name__ == "__main__":
    main(sys.argv[1:])
