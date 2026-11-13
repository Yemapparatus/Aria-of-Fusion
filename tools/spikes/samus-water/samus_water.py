#!/usr/bin/env python3
"""samus-water spike: Samus in 00-05's pool (src/samus/samus.c, the water's line; docs/design/m5-samus-water.md).
The MARS demo image of this tree (make demo-mars): New as SAMUS, the ride and crossing, 00-05 by Aria's room request
on the platform over the pool; her Gravity Suit taken away unless SUIT=1. Per frame her room position (her x less
X_OFF 64), Fusion's y velocity (1/32 px, up +), standing status, pose, and the unit's water state (0x0203F7C0).
    python3 tools/spikes/samus-water/samus_water.py PLAN [suit]   # PLAN drop | ball | under
Writes build/samus-water/samus-<plan>[-suit].json and screenshots. Research only, < 60 s."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "spikes", "samus-speed"))
import slib as S  # noqa: E402

OUT = os.path.join(ROOT, "build", "samus-water")
SD = S.SB + 0x1244
WAT = 0x0203F7C0
PLANS = {
    "drop": [("none", 20, "rest"), ("LEFT", 45, "walk-off"), ("none", 70, "settle"), ("RIGHT", 40, "swim-right"),
             ("none", 20, "stop"), ("A", 30, "jump"), ("none", 60, "fall-back"), ("LEFT+A", 40, "jump-left"),
             ("LEFT", 30, "out"), ("none", 20, "end")],
    "ball": [("none", 20, "rest"), ("LEFT", 45, "walk-off"), ("none", 70, "settle"), ("DOWN", 6, "crouch"),
             ("none", 4, "c2"), ("DOWN", 6, "morph"), ("none", 60, "ball"), ("RIGHT", 30, "roll"), ("UP", 6, "unmorph"),
             ("none", 60, "standing"), ("none", 10, "end")],
    "under": [("none", 90, "rise"), ("RIGHT", 30, "swim"), ("none", 30, "end")],
}


def s16(v):
    return v - 0x10000 if v & 0x8000 else v


def main():
    plan, suit = sys.argv[1], len(sys.argv) > 2 and sys.argv[2] == "suit"
    tag = "samus-%s%s" % (plan, "-suit" if suit else "")
    s = S.Sess(S.image("mars"), OUT, tag, timeout=58)
    t = s.t
    res = {"plan": plan, "suit": suit}
    try:
        S.new_samus_to_castle(s)
        eq = t.read(S.EQ + 0x0C, 8)
        res["suit_bits_before"] = eq
        if not suit:
            t.write(S.EQ + 0x0C, 8, eq & ~0x20)
        x0 = int(os.environ.get("SW_X", "250"))
        res["room_ok"] = S.goto_room(s, 0, 5, x0, int(os.environ.get("SW_Y", "300")))

        def row(k, what):
            return {"k": k, "phase": what, "x": t.read(SD + 0x16, 16) / 4.0 - 64, "y": t.read(SD + 0x18, 16) / 4.0,
                    "vy": s16(t.read(SD + 0x1C, 16)) / 32.0, "st": t.read(SD + 0x20, 8), "pose": t.read(SD + 1, 8),
                    "ws": t.read(WAT + 1, 8), "depth": t.read(WAT + 2, 8), "bob": s16(t.read(WAT + 4, 16)) / 256.0,
                    "line": s16(t.read(WAT + 0xA, 16))}
        rows, k = [], 0
        for keys, n, what in PLANS[plan]:
            t.keys(keys)
            for _ in range(n):
                t.run(1)
                rows.append(row(k, what))
                k += 1
            s.shot(what)
        t.keys("none")
        res["rows"] = rows
        res["counters"] = {"frames": t.read(WAT + 0xC, 32), "sinks": t.read(WAT + 0x10, 32),
                           "rises": t.read(WAT + 0x14, 32)}
        res["aria_frame"] = t.read(S.A_FRAME, 32)
    finally:
        s.close()
    res["problems"] = s.P
    S.dump(os.path.join(OUT, tag + ".json"), res)
    print(tag, "rows", len(res.get("rows", [])), "problems", s.P, res.get("counters"))


if __name__ == "__main__":
    main()
