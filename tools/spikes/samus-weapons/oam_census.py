#!/usr/bin/env python3
"""samus-weapons spike: which OBJ tiles and palette rows Fusion's own weapons use on the station (hardware OAM read
every frame while each weapon is used), so that the castle side knows what it must provide. Baseline MARS demo image.
Output: build/samus-weapons/census/census.json: per probe, the set of (tile, palette row, width, height) of every OAM
entry that is on screen, split into her body (tiles < 0x80) and the rest minus the HUD entries seen while idle."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, HERE)
from emu_checks import _common as C  # noqa: E402
from emu_checks import frontend_common as F  # noqa: E402
import sram_trace as T  # noqa: E402

SIZES = {(0, 0): (8, 8), (0, 1): (16, 16), (0, 2): (32, 32), (0, 3): (64, 64), (1, 0): (16, 8), (1, 1): (32, 8),
         (1, 2): (32, 16), (1, 3): (64, 32), (2, 0): (8, 16), (2, 1): (8, 32), (2, 2): (16, 32), (2, 3): (32, 64)}


def oam(t):
    d = t.mem(0x07000000, 0x400)
    out = set()
    for i in range(128):
        a0, a1, a2 = (d[i * 8] | d[i * 8 + 1] << 8, d[i * 8 + 2] | d[i * 8 + 3] << 8, d[i * 8 + 4] | d[i * 8 + 5] << 8)
        if (a0 & 0x300) == 0x200:
            continue
        y, x = a0 & 0xFF, a1 & 0x1FF
        if y >= 160 and y < 192:
            continue
        w, h = SIZES[(a0 >> 14, a1 >> 14)]
        out.add((a2 & 0x3FF, a2 >> 12, w, h, (a0 >> 8) & 3, (a0 >> 10) & 3))
    return out


def collect(t, n, keys):
    t.keys(keys)
    s = set()
    for _ in range(n):
        t.run(1)
        s |= oam(t)
    return s


def main():
    out = os.path.join(ROOT, "build", "samus-weapons", "census")
    os.makedirs(out, exist_ok=True)
    from repro import baseline_image
    img = sys.argv[1] if len(sys.argv) > 1 else baseline_image()
    S = C.savelayout.load()
    t = T.Tracer(img, os.path.join(out, "tmp"))
    res = {}
    try:
        t.sram_load(bytes([0xFF]) * S.chip_size)
        t.cmd("reset")
        F.wait_screen(t)
        for k in ("A", "A", "UP", "A"):
            F.key(t, k)
        t.until(900, 0x03000BDE, 16, "==", 1)
        t.run(200)
        collect(t, 40, "RIGHT")
        idle = collect(t, 30, "none")
        hud = {e for e in idle if e[0] >= 0x80}
        probes = [("beam", [(4, "B"), (40, "none")]),
                  ("missile", [(10, "R"), (4, "R+B"), (60, "R"), (20, "none")]),
                  ("charge", [(100, "B"), (60, "none")]),
                  ("morph", [(6, "DOWN"), (6, "none"), (6, "DOWN"), (20, "none")]),
                  ("bomb", [(4, "B"), (130, "none")]),
                  ("power_bomb", [(10, "R"), (4, "R+B"), (40, "R"), (220, "none")]),
                  ("unmorph", [(6, "UP"), (10, "none"), (6, "UP"), (20, "none")]),
                  ("screw", [(20, "RIGHT"), (20, "RIGHT+A"), (60, "none")]),
                  ("spin-left", [(30, "LEFT"), (24, "LEFT+A"), (60, "none")])]
        for name, steps in probes:
            s = set()
            for n, k in steps:
                s |= collect(t, n, k)
            body = sorted(e for e in s if e[0] < 0x80)
            rest = sorted(e for e in s if e[0] >= 0x80 and e not in hud)
            res[name] = {"body_pal_rows": sorted({e[1] for e in body}),
                         "body_tiles_row2_3": sorted({(e[0], e[1], e[2], e[3]) for e in body if e[0] >= 0x40}),
                         "rest": rest}
        res["hud"] = sorted(hud)
        res["obj_pal"] = t.mem(0x05000200, 0x200).hex()
        res["dispcnt"] = t.read(0x04000000, 16)
    finally:
        t.close()
    json.dump(res, open(os.path.join(out, "census.json"), "w"), indent=1)
    for k, v in res.items():
        if isinstance(v, dict):
            print(k, "body pal", v["body_pal_rows"], "cannon", [(hex(a), b, c, d) for a, b, c, d in v["body_tiles_row2_3"]])
            print("   rest", [(hex(e[0]), "p%d" % e[1], "%dx%d" % (e[2], e[3]), "m%d%d" % (e[4], e[5])) for e in v["rest"]])
    print("hud", [(hex(e[0]), e[1], e[2], e[3]) for e in res["hud"]], "dispcnt", hex(res["dispcnt"]))


if __name__ == "__main__":
    main()
