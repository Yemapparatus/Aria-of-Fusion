#!/usr/bin/env python3
"""samus-castle spike: the great gear's surface is a circle, and a hero jumps up through it.

Read from the ROM (vanilla 0x0805A748, the shape's own floor): the surface is y = cy - sqrt(r*r - dx*dx) for
|dx| <= r - 6, and the function answers nothing while the hero's y velocity (its entity +0x4C) is negative --
which is what makes the gear a one-way platform. Section 23 had the surface as a flat line, measured from Aria's
own hero at seven x, and the lead met that as "their platform doesn't match the curve of their visual geometry"
and "I bump my head on the top from the bottom".

This drops each hero at several x across the gear in 06-10 and records where its feet come to rest, beside what
the circle says; then it puts her under the gear and jumps.

    python3 tools/spikes/samus-castle/gear.py
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "tools"))
import lib as L  # noqa: E402

SHAPE = 0x0201316C
ROOM = (6, 10)
DXS = (-48, -32, -16, 0, 16, 32, 48)
OUT = os.path.join(L.OUT, "gear")


def shape(t):
    obj = t.read(SHAPE, 32)
    if not obj:
        return None
    cx = L.sx(t.read(obj + 0x42, 16)) + t.read(L.CAM_X, 16)
    cy = L.sx(t.read(obj + 0x46, 16)) + t.read(L.CAM_Y, 16)
    r = L.sx(t.read(obj + 0x18, 16))
    return {"obj": "0x%08X" % obj, "cx": cx, "cy": cy, "r": r}


def feet(t, samus):
    return t.read(L.SD + 0x18, 16) / 4.0 if samus else float(L.hero_xy(t)[1])


def put(t, samus, x, y):
    for _ in range(5):
        if samus:
            t.write(L.SD + 0x16, 16, (x + 64) * 4)
            t.write(L.SD + 0x18, 16, y * 4)
        else:
            t.write(L.P0 + 0x42, 16, (x - t.read(L.CAM_X, 16)) & 0xFFFF)
            t.write(L.P0 + 0x46, 16, (y - t.read(L.CAM_Y, 16)) & 0xFFFF)
        t.run(1)


def one(hero, defines=None, tag=None):
    samus = hero == "samus"
    img, _ = L.build("gear-" + (tag or hero), hero, defines=defines)
    s = L.Sess(img, OUT, tag or hero)
    res = {"hero": hero}
    try:
        if not L.wait_play(s.t, samus):
            return {"error": "never reached play"}
        if not L.goto(s, samus, ROOM[0], ROOM[1], 96, 160):
            return {"error": "never reached %02d-%02d" % ROOM}
        t = s.t
        sh = shape(t)
        res["shape"] = sh
        if not sh:
            return res
        rows = []
        for dx in DXS:
            g = shape(t)
            want = g["cy"] - int(math.isqrt(max(0, g["r"] * g["r"] - dx * dx)))
            put(t, samus, g["cx"] + dx, want - 12)
            t.run(45)
            g2 = shape(t)
            f = feet(t, samus)
            rows.append({"dx": dx, "feet": f, "centre y": g2["cy"], "above the centre": g2["cy"] - f,
                         "the circle says": g2["cy"] - int(math.isqrt(max(0, g2["r"] ** 2 - dx * dx))),
                         "off by": round(f - (g2["cy"] - int(math.isqrt(max(0, g2["r"] ** 2 - dx * dx)))), 2)})
        res["drops"] = rows
        s.shot("rest")
        # from inside the solid band: solid from every side holds her up, a one-way platform lets her through
        g = shape(t)
        surf = g["cy"] - g["r"]
        put(t, samus, g["cx"], surf + 6)
        ys = []
        for _ in range(40):
            t.run(1)
            ys.append(feet(t, samus))
        res["from inside the band"] = {"put at": surf + 6, "surface": surf, "ended": ys[-1],
                                       "held above the centre": g["cy"] - ys[-1],
                                       "fell through": ys[-1] > surf + 40,
                                       "every 4": [round(v, 2) for v in ys[::4]]}
        s.shot("inside")
    finally:
        s.close()
    return res


def main():
    os.makedirs(OUT, exist_ok=True)
    out = {}
    for hero in ("soma", "samus"):
        out[hero] = one(hero)
    out["samus-solid"] = one("samus", {"SM_MUT_SHAPE_SOLID": 1}, "samus-solid")
    L.dump(os.path.join(OUT, "gear.json"), out)
    for hero, r in out.items():
        print("==", hero)
        if "error" in r:
            print("  ", r["error"]); continue
        print("   shape", r["shape"])
        for row in r.get("drops", []):
            print("    dx %4d  feet %8.2f  centre %4d  above %6.2f  circle says %4d  off by %6.2f"
                  % (row["dx"], row["feet"], row["centre y"], row["above the centre"],
                     row["the circle says"], row["off by"]))
        print("   inside:", r.get("from inside the band"))
    print("json:", os.path.join(OUT, "gear.json"))


if __name__ == "__main__":
    main()
