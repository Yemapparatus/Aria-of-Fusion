#!/usr/bin/env python3
"""soma-combat lab: which station arrivals give Soma room for a whole jump (his is 51.75 px) and a flat floor, for the
air-swing comparison with Aria. Per arrival: the rise of a held jump on the spot, the unit's ceiling counter, the floor
height over a walk to each side, live sprites, a screenshot.
    python3 tools/spikes/soma-combat/headroom.py 0x2 0x3 0xA
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lab as L  # noqa: E402


def main(arrs):
    lab = L.Lab("headroom", None, variant="lab-headroom")
    t = lab.t
    try:
        lab.new_soma()
        for a in arrs:
            r = lab.to_station(a)
            y0 = lab.fusion_row()["y"]
            x0 = lab.fusion_row()["x"]
            c0 = t.read(0x03006028, 8)
            t.keys("A")
            ys = []
            for _ in range(40):
                t.run(1)
                ys.append(lab.fusion_row()["y"])
            t.keys("none")
            t.run(40)
            walk = {}
            for k in ("RIGHT", "LEFT"):
                t.keys(k)
                rows = []
                for _ in range(50):
                    t.run(1)
                    rows.append(lab.fusion_row())
                t.keys("none")
                t.run(10)
                walk[k] = (round(rows[-1]["x"] - x0, 1), sorted({round(q["y"], 1) for q in rows}),
                           t.read(0x0300002D, 8))
            spr = [i for i in range(24) if t.read(0x03000140 + i * 0x38, 16) & 1]
            t.shot(os.path.join(lab.out, "arr-%02x.png" % a))
            print(hex(a), r["on"], "x0 %.1f y0 %.1f rise %.2f ceil %d" % (x0, y0, y0 - min(ys), t.read(0x03006028, 8) - c0),
                  walk, "sprites", spr, "room", t.read(0x0300002D, 8))
    finally:
        lab.close()


if __name__ == "__main__":
    main([int(a, 0) for a in sys.argv[1:]] or [2, 3, 0xA])
