#!/usr/bin/env python3
"""Lane SX (m14-sox.md 12.3): why a red soul's throw takes nothing from the vulnerable Omega in sox-omega-souls.

    python3 tools/spikes/sox/omega_red.py [DIST_PX ...]

One tracer session on sox.py's image: sox-omega's start to the Omega vulnerable; then for each distance, the
Skeleton's bone thrown (UP+B) with him held on the floor before the Omega, and every frame: his spears (combat.c Cmb
+0x28, six struct Spear: on, x, y in Fusion sub-pixels << 8), the Omega's box (SpriteData +0x0A top, +0x0C bottom, +0x0E
left, +0x10 right, from its y, x), its health and its +0x34 bits. Written to build/sox/omega-red/result.json.
"""
import json
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import sram_trace as T  # noqa: E402
from emu_checks import adventure_play as AP  # noqa: E402
from emu_checks import soma_boss as B  # noqa: E402
from emu_checks import soma_sax as S  # noqa: E402
from emu_checks import sox as X  # noqa: E402


def box(t, i):
    b = bytes(t.mem(B.SPRITES + 0x38 * i, 0x38))
    y, x = struct.unpack_from("<HH", b, 2)
    top, bot, lft, rgt = struct.unpack_from("<hhhh", b, 0x0A)
    return {"x": x, "y": y, "box": [x + lft, x + rgt, y + top, y + bot], "hp": struct.unpack_from("<H", b, 0x14)[0],
            "p34": b[0x34], "pose": b[0x24]}


def spears(t):
    raw = bytes(t.mem(0x03006200 + 0x28, 6 * 0x18))
    out = []
    for k in range(6):
        on = raw[k * 0x18]
        if on:
            x, y = struct.unpack_from("<ii", raw, k * 0x18 + 4)
            out.append([k, on, x >> 8, y >> 8])
    return out


def main(argv):
    dists = [int(a) for a in argv] or [48, 24]
    out = os.path.join(ROOT, "build", "sox", "omega-red")
    os.makedirs(out, exist_ok=True)
    mut = os.environ.get("SOX_MUTATE", "")        # omegasouls: the image without the change (what hurt it before)
    img = X.image("sox-omega-red", mut if mut == "omegasouls" else "")
    out = os.path.join(out, mut or "now")
    os.makedirs(out, exist_ok=True)
    res, problems = {}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    t = T.Tracer(img, os.path.join(out, "tmp"), timeout=170)
    P = []
    p = AP.Play(t, P)
    try:
        om = X.to_vulnerable(t, p, P, want, res)
        t.run(40)
        floor_y = t.read(B.F_Y, 16)
        res["floor_y"] = floor_y
        for a, v in ((X.R_RED, X.SKELETON), (X.LIVE_RED, X.SKELETON)):
            t.write(a, 8, v)
        for d in dists:
            om = B.find(t, X.OMEGA)
            left = t.read(B.F_X, 16) < om["x"]

            def hold():
                q = B.find(t, X.OMEGA)
                t.write(B.F_X, 16, q["x"] - 4 * d if left else q["x"] + 4 * d)
                t.write(B.F_Y, 16, floor_y)
            hold()
            t.keys("RIGHT" if left else "LEFT")
            t.run(1)
            t.keys("none")
            for i in range(20):
                S.keep(t)
                hold()
                t.run(1)
            rows = []
            for i in range(90):
                S.keep(t)
                hold()
                t.keys("UP+B" if i < 3 else "none")
                t.run(1)
                q = B.find(t, X.OMEGA)
                rows.append({"f": i, "hero": [t.read(B.F_X, 16), t.read(B.F_Y, 16)], "spears": spears(t),
                             "omega": box(t, q["i"]) if q else None})
            t.keys("none")
            res["d%d" % d] = rows
            hp = [r["omega"]["hp"] for r in rows if r["omega"]]
            print("dist %d px: hero %r omega box %r hp %d -> %d; spears seen %r" % (
                d, rows[5]["hero"], rows[5]["omega"]["box"], hp[0], hp[-1],
                [(r["f"], r["spears"]) for r in rows if r["spears"]][::6][:8]))
    finally:
        t.close()
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1)
    print("problems:", problems)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
