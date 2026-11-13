#!/usr/bin/env python3
"""samus-water spike: how Aria's own Soma moves in water, the yardstick for Samus (the lead's rule of 2026-11-12:
"Samus should float like Soma without gravity suit, with it she should sink like Soma does with Skula").

The MARS demo image of this tree (make demo-mars). New as SOMA (the demo's 100% Soma: every soul owned), then 00-05
(the pool on the demo's route) by Aria's room request, dropped above the water. Per frame: his room position and
speed (16.16 px), the animation (index in Aria's list), the equipped yellow soul (0x0201326B). Sessions:
    python3 tools/spikes/samus-water/soma_water.py drop  [YELLOW]   # fall in, rest, walk, jump; YELLOW none|undine|skula
Writes build/samus-water/<session>.json and screenshots. Research only, < 60 s a session."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from emu_checks import adventure_play as AP  # noqa: E402
from emu_checks import heroes_play as H  # noqa: E402
from emu_checks.crossing_progress import aria_room_request  # noqa: E402
from emu_checks.soma_life import ARIA_ANIMS  # noqa: E402
import layout  # noqa: E402
import sram_trace as T  # noqa: E402

OUT = os.path.join(ROOT, "build", "samus-water")
IMG = os.environ.get("SW_IMG") or os.path.join(ROOT, "build", "demo-mars", "combined.gba")
A_ENT, CAM = 0x020004E4, (0x0200A09A, 0x0200A09E)
YELLOW = 0x0201326B
YELLOWS = {"none": None, "undine": 1, "skula": 2}   # the slot holds soul + 1 (0: none; measured)


def s32(v):
    return v - (1 << 32) if v & 0x80000000 else v


def main():
    sess = sys.argv[1]
    yname = sys.argv[2] if len(sys.argv) > 2 else "none"
    x0, y0 = int(os.environ.get("SW_X", "250")), int(os.environ.get("SW_Y", "300"))
    os.makedirs(OUT, exist_ok=True)
    tag = "%s-%s" % (sess, yname)
    t = T.Tracer(IMG, os.path.join(OUT, "tmp-" + tag), timeout=58)
    P = []
    p = AP.Play(t, P)
    res = {"image": os.path.relpath(IMG, ROOT), "yellow": yname, "start": [x0, y0]}
    try:
        t.sram_load(b"\xff" * T.SRAM_SIZE)
        t.cmd("reset")
        t.clear_trace()
        H.new_game(p, 1, P, "New as SOMA")
        p.run(60)
        res["yellow_at_new"] = t.read(YELLOW, 8)
        lst = bytes(t.mem(ARIA_ANIMS + layout.load().aria_delta, 4 * 128))
        ptrs = [int.from_bytes(lst[i:i + 4], "little") for i in range(0, len(lst), 4)]
        if YELLOWS[yname] is not None:
            t.write(YELLOW, 8, YELLOWS[yname])
        aria_room_request(t, 0, 5, x0, y0)
        p.run(40)

        def row(k):
            e = bytes(t.mem(A_ENT + 0x40, 0x10))
            v = [s32(int.from_bytes(e[i:i + 4], "little")) / 65536.0 for i in range(0, 16, 4)]
            a = t.read(A_ENT + 0x68, 32)
            return {"k": k, "x": round(v[0] + t.read(CAM[0], 16), 3), "y": round(v[1] + t.read(CAM[1], 16), 3),
                    "vx": round(v[2], 4), "vy": round(v[3], 4), "anim": ptrs.index(a) if a in ptrs else None}
        rows = []
        plan = {"drop": [("none", 120, "rest"), ("LEFT", 40, "walk-left"), ("none", 30, "stop"), ("A", 30, "jump-held"),
                         ("none", 60, "after-jump"), ("DOWN", 30, "down"), ("RIGHT", 40, "walk-right"),
                         ("none", 40, "end")],
                "jump": [("none", 20, "rest"), ("LEFT", 40, "walk-left"), ("none", 60, "settle"), ("A", 1, "tap"),
                         ("none", 70, "after-tap"), ("A", 40, "held"), ("none", 70, "after-held"),
                         ("LEFT+A", 50, "left-jump"), ("none", 50, "end")]}[sess]
        k = 0
        for keys, n, what in plan:
            t.keys(keys)
            for _ in range(n):
                t.run(1)
                r = row(k)
                r["phase"] = what
                rows.append(r)
                k += 1
            t.shot(os.path.join(OUT, "%s-%s.png" % (tag, what)))
        t.keys("none")
        res["rows"] = rows
        res["yellow_after"] = t.read(YELLOW, 8)
    finally:
        t.close()
    res["problems"] = P
    with open(os.path.join(OUT, tag + ".json"), "w") as f:
        json.dump(res, f, indent=0)
    print(tag, "rows", len(res.get("rows", [])), "problems", P)


if __name__ == "__main__":
    main()
