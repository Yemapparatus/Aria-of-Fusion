#!/usr/bin/env python3
"""samus-castle spike: walking across the great gear, and falling onto it, frame by frame (m5 section 29).

The lead, 2026-11-15: "I can see that they have the curved geometry now, but Samus still falls through when she
tries to walk on them". Dropping on it was measured in gear.py and settles on the circle; this holds a direction
and records every frame: where her feet are, what the circle says under her centre and under each foot edge, her
pose, her y velocity, whether Fusion thinks she is on the ground, and the unit's own counters (the surface row
stair_snap found, its snaps, the asks the shape answered). It also drops her onto the arc from 12 and 32 px up
at seven x, which is how the exact-row answer of 29.3 was measured.

    python3 tools/spikes/samus-castle/gearwalk.py [soma|samus|both] [NAME=VALUE ...]

Any NAME=VALUE arguments are build defines, so a mutation can be walked beside the repair:

    python3 tools/spikes/samus-castle/gearwalk.py samus SM_MUT_EDGE_GRACE=1    # the fault, frame by frame
    python3 tools/spikes/samus-castle/gearwalk.py samus SM_MUT_SHAPE_EDGES=1   # probes at their own x
    python3 tools/spikes/samus-castle/gearwalk.py samus SHAPE_BAND=64          # the whole inside as floor

What it found: with the pixel of grace of m5 27 she leaves the ground the first frame she runs and slides out of
the bottom of the gear; without it, and with the arc asked about at her centre, she walks 75 px across it with
her feet on the circle and never leaves the ground. 06-10 has enemies of its own, so a walk can end in a
knockback (pose 0x11, mf SPOSE_GETTING_HURT); the checks retry, this prints what happened.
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
OUT = os.path.join(L.OUT, "gearwalk")
FRAMES = 36
EDGES = (-8, -4, 0, 4, 8)


CAM_X16, CAM_Y16 = 0x0200A098, 0x0200A09C


def s32(v):
    return v - (1 << 32) if v & 0x80000000 else v


def px16(v):
    return v >> 16 if v >= 0 else -((-v) >> 16)


def shape(t):
    """Its centre exactly as the unit reads it: the 16.16 words plus the 16.16 camera, towards zero."""
    obj = t.read(SHAPE, 32)
    if not obj:
        return None
    return {"obj": obj,
            "cx": px16(s32(t.read(obj + 0x40, 32)) + s32(t.read(CAM_X16, 32))),
            "cy": px16(s32(t.read(obj + 0x44, 32)) + s32(t.read(CAM_Y16, 32))),
            "r": L.sx(t.read(obj + 0x18, 16))}


def circle(g, x):
    if not g:
        return None
    dx = abs(x - g["cx"])
    if dx > g["r"] - 6:
        return None
    return g["cy"] - int(math.isqrt(g["r"] * g["r"] - dx * dx))


def put(t, samus, x, y):
    for _ in range(4):
        if samus:
            t.write(L.SD + 0x16, 16, (x + 64) * 4)
            t.write(L.SD + 0x18, 16, y * 4)
            t.write(L.SD + 0x1C, 16, 0)
        else:
            t.write(L.P0 + 0x42, 16, (x - t.read(L.CAM_X, 16)) & 0xFFFF)
            t.write(L.P0 + 0x46, 16, (y - t.read(L.CAM_Y, 16)) & 0xFFFF)
        t.run(1)


def sample(t, samus, g):
    if samus:
        x = t.read(L.SD + 0x16, 16) / 4.0 - 64
        y = t.read(L.SD + 0x18, 16) / 4.0
        pose = t.read(L.SD + 1, 8)
        ground = t.read(L.SD + 0x20, 8)
        yv = L.sx(t.read(L.SD + 0x1C, 16))
    else:
        x, y = L.hero_xy(t)
        pose = t.read(L.P0 + 0x58, 8)
        ground = t.read(0x02013190, 32) and 1
        yv = t.read(L.P0 + 0x4C, 32)
        yv = yv - (1 << 32) if yv & 0x80000000 else yv
    row = {"x": round(x, 2), "y": round(y, 2), "pose": pose, "ground": ground, "yv": yv,
           "hp": t.read(L.EQ, 16) if samus else t.read(L.BLK + 0x1E, 16)}
    if samus:
        row["asks"] = t.read(L.CTL + 0xDC, 32)
        row["surface row"] = t.read(L.CTL + 0xD0, 16)
        row["snap before"] = t.read(L.CTL + 0xD4, 32)
        row["snap after"] = t.read(L.CTL + 0xD8, 32)
        row["grounded then"] = t.read(L.CTL + 0xE4, 32)
    row["circle"] = {d: circle(g, int(x) + d) for d in EDGES}
    return row


def walk(s, samus, dx0, key):
    t = s.t
    g = shape(t)
    y0 = circle(g, g["cx"] + dx0)
    put(t, samus, g["cx"] + dx0, y0 - 10)
    t.run(40)
    rows = [sample(t, samus, shape(t))]
    t.keys(key)
    for _ in range(FRAMES):
        t.run(1)
        rows.append(sample(t, samus, shape(t)))
    t.keys("none")
    t.run(20)
    rows.append(sample(t, samus, shape(t)))
    return {"from dx": dx0, "key": key, "put at": y0 - 10, "centre": (g["cx"], g["cy"]), "r": g["r"],
            "frames": rows}


def fall(s, samus, dx0, h):
    """A real fall onto the arc from h px above it: where do her feet come to rest?"""
    t = s.t
    if samus:
        t.write(L.SD + 5, 8, 0xFF)
    g = shape(t)
    y0 = circle(g, g["cx"] + dx0)
    put(t, samus, g["cx"] + dx0, y0 - h)
    rows = []
    for _ in range(50):
        t.run(1)
        rows.append(sample(t, samus, shape(t)))
    g2 = shape(t)
    want = circle(g2, int(rows[-1]["x"]))
    return {"from dx": dx0, "h": h, "circle": want, "feet": rows[-1]["y"],
            "off by": round(rows[-1]["y"] + 0.25 - want, 2) if want else None, "ground": rows[-1]["ground"],
            "every 5": [(r["x"], r["y"], r["ground"]) for r in rows[::5]]}


def one(hero, defines=None, tag=None):
    samus = hero == "samus"
    img, _ = L.build("gearwalk-" + (tag or hero), hero, defines=defines)
    s = L.Sess(img, OUT, tag or hero)
    res = {"hero": hero}
    try:
        if not L.wait_play(s.t, samus):
            return {"error": "never reached play"}
        if not L.goto(s, samus, ROOM[0], ROOM[1], 96, 160):
            return {"error": "never reached %02d-%02d" % ROOM}
        res["shape"] = shape(s.t)
        res["falls"] = [fall(s, samus, dx, h) for h in (12, 32) for dx in (-48, -32, -16, 0, 16, 32, 48)]
        try:
            res["walks"] = [walk(s, samus, -40, "RIGHT"), walk(s, samus, 40, "LEFT")]
        except Exception as e:
            res["walks error"] = repr(e)
        s.shot("after")
    finally:
        s.close()
    return res


def show(r):
    if "error" in r:
        print("  ", r["error"]); return
    for f in r.get("falls", []):
        print("  -- fell from dx %+d, %d px up: feet %.2f, the circle says %s, off by %s, on the ground %s"
              % (f["from dx"], f["h"], f["feet"], f["circle"], f["off by"], f["ground"]))
    for w in r.get("walks", []):
        print("  -- from dx %+d holding %s   centre %s r %d" % (w["from dx"], w["key"], w["centre"], w["r"]))
        last = None
        for i, f in enumerate(w["frames"]):
            c = f["circle"]
            mark = ""
            if last is not None and f["y"] - last > 2.0:
                mark = "  <-- dropped %.2f" % (f["y"] - last)
            print("    %3d x %7.2f y %7.2f pose %02X gnd %d yv %6d  surf %5s snap %s/%s asks %s  circle %s%s"
                  % (i, f["x"], f["y"], f["pose"], f["ground"], f["yv"],
                     f.get("surface row", "-"), f.get("snap before", "-"), f.get("snap after", "-"),
                     f.get("asks", "-"),
                     " ".join("%s" % ("--" if c[d] is None else c[d] - (w["centre"][1])) for d in EDGES), mark)
                  + ("  hp %d" % f["hp"] if i == 0 or f["hp"] != w["frames"][i - 1]["hp"] else ""))
            last = f["y"]


def main():
    os.makedirs(OUT, exist_ok=True)
    which = sys.argv[1] if len(sys.argv) > 1 else "both"
    defs = {}
    for a in sys.argv[2:]:
        k, _, v = a.partition("=")
        defs[k] = int(v, 0) if v else 1
    tag = (which + "-" + "-".join("%s%s" % (k, v) for k, v in defs.items())) if defs else None
    out = {}
    for hero in (("soma", "samus") if which == "both" else (which,)):
        out[hero + ("-" + tag if tag else "")] = one(hero, defs or None, (hero + "-" + tag) if tag else None)
    L.dump(os.path.join(OUT, "gearwalk.json"), out)
    for hero, r in out.items():
        print("==", hero)
        show(r)
    print("json:", os.path.join(OUT, "gearwalk.json"))


if __name__ == "__main__":
    main()
