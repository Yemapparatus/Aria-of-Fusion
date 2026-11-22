#!/usr/bin/env python3
"""Lane SX, round R2 (docs/design/m14-sox.md 3; the lead's answer 4, 2026-11-22: "Soma should be able to reach it just
fine via the platforms in the middle of the room"): where the Ice Beam Core-X rests in Main Deck room 13 (Fusion's own
place, the room's Core-X target), and the room's surfaces around it, found by dropping Soma.

    python3 tools/spikes/sox/platforms.py TAG

sox-steal's start (tools/emu_checks/sox.py to_core), the core's eye ended; once the core rests (pose 0x37) its place
is logged; then, for x from 560 to 1600 sub-pixels every 32 and for drop heights y0 in DROPS, Soma is put at (x, y0)
with no speed and run 40 frames: where he stands then (his feet) is a surface (or the floor). Screenshots with the
camera on the core. Writes build/sox/platforms-<TAG>/log.json. Emulator only (mGBA through tools/sram_trace.py).
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, TOOLS)
from emu_checks import _common as C  # noqa: E402
from emu_checks import adventure_play as AP  # noqa: E402
from emu_checks import soma_boss as B  # noqa: E402
from emu_checks import soma_sax as S  # noqa: E402
from emu_checks import sox as X  # noqa: E402
import projconfig  # noqa: E402
import sram_trace as T  # noqa: E402

DROPS = [int(v) for v in os.environ.get("DROPS", "640,900,1150,1400,1650").split(",")]
SOMA_VY = 0x03006010


def main():
    tag = sys.argv[1]
    out = os.path.join(projconfig.BUILD, "sox", "platforms-" + tag)
    os.makedirs(out, exist_ok=True)
    C._STATE["out"] = out
    img = X.image("sox-platforms", "")
    res, problems = {}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    t = T.Tracer(img, os.path.join(out, "tmp"), timeout=170)
    P = []
    p = AP.Play(t, P)
    try:
        X.to_core(t, p, P, want, res, out)
        eye = B.find(t, S.ICE_EYE, sec=True)
        if eye:
            t.write(B.SPRITES + 0x38 * eye["i"] + 0x14, 16, 0)
        rest = None
        for i in range(700):
            t.write(B.F_X, 16, S.FLOOR_FAR[0])
            t.write(B.F_Y, 16, S.FLOOR_FAR[1])
            t.write(S.SOMA_HP, 16, 9999)
            t.run(1)
            c = B.find(t, S.ICE_CORE)
            if c and c["pose"] == X.WAIT_POSE:
                rest = c
                break
        res["rest"] = rest and {k: rest[k] for k in ("x", "y", "pose")}
        res["target"] = [s for s in B.sprites(t) if s["id"] == 0x0E]
        surf = {}
        for y0 in DROPS:
            for x in range(560, 1601, 32):
                t.write(B.F_X, 16, x)
                t.write(B.F_Y, 16, y0)
                t.write(SOMA_VY, 32, 0)
                t.run(40)
                fx, fy = t.read(B.F_X, 16), t.read(B.F_Y, 16)
                surf.setdefault(x, set()).add(fy)
                c = B.find(t, S.ICE_CORE)
                if c and c["pose"] != X.WAIT_POSE:
                    res.setdefault("disturbed", [x, y0, c["pose"]])
            t.write(B.F_X, 16, 1056)
            t.write(B.F_Y, 16, y0)
            t.run(2)
            t.shot(os.path.join(out, "drop-%d.png" % y0))
        res["surfaces"] = {x: sorted(v) for x, v in sorted(surf.items())}
    finally:
        t.close()
    with open(os.path.join(out, "log.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    print(json.dumps({"rest": res.get("rest"), "target": res.get("target"), "disturbed": res.get("disturbed"),
                      "problems": problems}, default=str))
    for x, v in res["surfaces"].items():
        print(x, v)


if __name__ == "__main__":
    main()
