#!/usr/bin/env python3
"""soma-combat lab: UP+B on the station, per frame: Fusion's input words, the unit's soul counters, Samus's ammunition
and Fusion's projectile slots; then R, SELECT and the other Fusion controls, with HUD screenshots.
    python3 tools/spikes/soma-combat/probe_soul.py [--base mars-demo] [--tag T]
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lab as L  # noqa: E402

PROJ, EQ = 0x03000960, 0x03001310


def row(t):
    w = t.mem(L.SOMA_W, 0x30)
    pr = t.mem(PROJ, 16 * 0x20)
    eq = t.mem(EQ, 16)
    d = t.mem(L.SAMUS, 0x10)
    return {"in": t.read(0x030011E8, 16), "new": t.read(0x030011EC, 16), "souls": w[0x20], "slot": w[0x21],
            "mp": t.read(0x03006032, 16), "missiles": eq[4] | eq[5] << 8, "pb": eq[6], "whl": d[8], "newproj": d[9],
            "cool": d[10], "proj": [(i, pr[i * 0x20], pr[i * 0x20 + 0x0F]) for i in range(16) if pr[i * 0x20] & 1],
            "hl": [t.read(0x030008C5, 8), t.read(0x030008C6, 8)]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base")
    ap.add_argument("--tag")
    ap.add_argument("--missiles", type=int)
    a = ap.parse_args()
    tag = a.tag or "probe-soul" + L.C.base_suffix(a.base)
    lab = L.Lab(tag, a.base, variant="lab-" + tag)
    t, out = lab.t, {}
    try:
        lab.new_soma()
        out["station"] = lab.to_station(0x0001)
        if a.missiles is not None:
            t.write(EQ + 4, 16, a.missiles)
            t.write(EQ + 2, 16, a.missiles)
        t.run(5)
        t.shot(os.path.join(lab.out, "hud-0-rest.png"))
        seq = [("pre", "RIGHT", 50), ("pre-rest", None, 10), ("soul", "UP+B", 2), ("soul-rest", None, 40), ("r", "R", 30), ("r-b", "R+B", 2), ("r-rest", "R", 30),
               ("rel", None, 20), ("select", "SELECT", 4), ("sel-rest", None, 20), ("b", "B", 2), ("b-rest", None, 40),
               ("down-air", "A", 12), ("down-air2", "DOWN", 10), ("down-rest", None, 40), ("l", "L", 4),
               ("l-rest", None, 30), ("rb2", "R+B", 2), ("rb2-rest", None, 40), ("up", "UP", 20), ("up-rest", None, 10)]
        rows = []
        for name, k, n in seq:
            t.keys(k)
            for f in range(n):
                t.run(1)
                r = row(t)
                r.update(seq=name, f=f)
                rows.append(r)
                if f in (1, 12) :
                    t.shot(os.path.join(lab.out, "hud-%s-%02d.png" % (name, f)))
        t.keys("none")
        out["rows"] = rows
    finally:
        lab.close()
    lab.save("probe.json", out)
    last = None
    for r in rows:
        key = (r["seq"], r["souls"], r["mp"] // 4, r["missiles"], r["pb"], r["whl"], tuple(map(tuple, r["proj"])), tuple(r["hl"]))
        if key != last:
            print({k: r[k] for k in ("seq", "f", "in", "new", "souls", "slot", "mp", "missiles", "pb", "whl", "proj", "hl")})
            last = key


if __name__ == "__main__":
    main()
