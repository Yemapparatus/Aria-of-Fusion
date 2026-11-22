#!/usr/bin/env python3
"""Lane SX, round R2 (docs/design/m14-sox.md 3; the lead's answer 4: "Soma should be able to reach it just fine via the
platforms in the middle of the room"): the hops from Main Deck room 13's floor to the Core-X's resting place, tried one
by one with and without Malphas's double jump, after the core rests at Fusion's own place (room13.py's map:
the floor's top y 1856; the low left platform, blocks 6-11, top 1600; the wall step, block 7, top 1472; the middle
platforms, blocks 11-14 and 19-22, top 1152; the core at (1054, 891)).

    python3 tools/spikes/sox/hops.py TAG

Each hop: Soma put standing at (x0, y0), his ability bits set (soma.c +0x22), then KEYS frame by frame (a list of
(frames, keys)); his place logged every frame; where he stands at the end, and whether the core took the steal's pose.
Writes build/sox/hops-<TAG>/log.json. Emulator only (mGBA through tools/sram_trace.py).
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

SOMA_ABIL, SOMA_VX, SOMA_VY = 0x03006022, 0x0300600C, 0x03006010
DJ = 4

HOPS = [
    # name, abilities, start (x, y), keys [(frames, keys)]
    ("floor-jump", 0, (1054, 1855), [(40, "A"), (40, "none")]),
    ("floor-to-low", 0, (840, 1855), [(2, "LEFT"), (24, "LEFT+A"), (40, "LEFT")]),
    ("floor-to-low-dj", DJ, (840, 1855), [(2, "LEFT"), (20, "LEFT+A"), (3, "LEFT"), (20, "LEFT+A"), (40, "LEFT")]),
    ("low-to-step", 0, (600, 1599), [(2, "LEFT"), (20, "LEFT+A"), (40, "LEFT")]),
    ("step-to-middle", 0, (480, 1471), [(2, "RIGHT"), (24, "RIGHT+A"), (60, "RIGHT")]),
    ("step-to-middle-dj", DJ, (480, 1471), [(2, "RIGHT"), (20, "RIGHT+A"), (3, "RIGHT"), (22, "RIGHT+A"), (60, "RIGHT")]),
    ("middle-to-core", 0, (880, 1151), [(10, "RIGHT"), (24, "RIGHT+A"), (40, "none")]),
]


def main():
    tag = sys.argv[1]
    only = sys.argv[2:]
    out = os.path.join(projconfig.BUILD, "sox", "hops-" + tag)
    os.makedirs(out, exist_ok=True)
    C._STATE["out"] = out
    img = X.image("sox-hops", "steal")             # (no steal: the core stays where it rests while he hops)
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
        for i in range(700):
            t.write(B.F_X, 16, S.FLOOR_FAR[0])
            t.write(B.F_Y, 16, S.FLOOR_FAR[1])
            t.write(S.SOMA_HP, 16, 9999)
            t.run(1)
            c = B.find(t, S.ICE_CORE)
            if c and c["pose"] == X.WAIT_POSE:
                res["rest"] = {k: c[k] for k in ("x", "y")}
                break
        for name, abil, (x0, y0), keys in HOPS:
            if only and name not in only:
                continue
            c = B.find(t, S.ICE_CORE)
            if c and c["pose"] != X.WAIT_POSE:
                res[name] = {"skipped": "the core left", "core": c}
                continue
            t.write(SOMA_ABIL, 8, abil)
            t.write(B.F_X, 16, x0)
            t.write(B.F_Y, 16, y0)
            t.write(SOMA_VY, 32, 0)
            t.keys("none")
            t.run(20)
            path = []
            for n, k in keys:
                t.keys(k)
                for i in range(n):
                    t.run(1)
                    path.append((t.read(B.F_X, 16), t.read(B.F_Y, 16)))
            t.keys("none")
            t.run(20)
            c = B.find(t, S.ICE_CORE)
            res[name] = {"start": [t.read(B.F_X, 16), t.read(B.F_Y, 16)] and [x0, y0],
                         "end": [t.read(B.F_X, 16), t.read(B.F_Y, 16)], "top": min(y for _, y in path),
                         "near_core": c and c["pose"], "path": path[::4]}
            t.shot(os.path.join(out, name + ".png"))
    finally:
        t.close()
    with open(os.path.join(out, "log.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    for k, v in res.items():
        if isinstance(v, dict) and "end" in v:
            print(k, "end", v["end"], "top", v["top"], "core pose", v["near_core"])
        else:
            print(k, v)


if __name__ == "__main__":
    main()
