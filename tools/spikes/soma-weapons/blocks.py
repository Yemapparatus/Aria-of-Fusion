#!/usr/bin/env python3
"""soma-weapons: a shot block and a missile block poked into the live clipdata of Sector 1 room 21, then hit by a
sword swing, a heavy swing and the thrown soul. The clip value for each behaviour is looked up at run time in the
room's own behaviour table (gTilemapAndClipPointers.pClipBehaviors), so no ROM data is written here.

    SOMA_ARRIVAL=s1-save-room python3 tools/spikes/soma-weapons/blocks.py shot|missile
Prints the block's clip value before and after each step. One session, under 60 s.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import run as R  # noqa: E402

BEHAV = {"shot": 0x10, "missile": 0x16, "shotctl": 0x10}   # shotctl: control, no attack pressed   # CLIP_BEHAVIOR_SHOT_BLOCK_NEVER_REFORM, _MISSILE_BLOCK_NEVER_REFORM (mf enum)
BG = 0x03000084                           # gBackgroundsData: +0x18 pClipDecomp, +0x1C clipdataWidth
TCP = 0x03004DDC                          # gTilemapAndClipPointers: +8 pClipBehaviors
COL, ROW = 11, 37                         # one block to the left of Soma at chest height, where the walk stops


def main(kind):
    t = R.T.Tracer(R.IMG, os.path.join(R.OUT, "tmp"), timeout=58)
    out = {"kind": kind, "steps": []}
    try:
        t.cmd("reset")
        t.frames(900, [(R.F_MODE, 16)], (R.F_MODE, 16, "==", 1))
        t.run(30)
        t.write(R.FLAG, 8, 1)
        log = []
        R.run_keys(t, [("LEFT", 3), ("none", 10), ("B", 4), ("none", 60), ("LEFT", 120), ("none", 10), ("LEFT", 2),
                       ("en", 1), ("spr 1 -2000", 1), ("none", 5)], log)
        pclip, width = t.read(BG + 0x18, 32), t.read(BG + 0x1C, 16)
        pbeh = t.read(TCP + 8, 32)
        want = BEHAV[kind]
        clip = next(c for c in range(0x100) if t.read(pbeh + 2 * c, 16) == want)
        addr = pclip + 2 * (ROW * width + COL)
        out.update(room=t.read(R.F_ROOM, 8), x=t.read(R.X, 16), y=t.read(R.Y, 16), clip_value=clip,
                   was=t.read(addr, 16), width=width)
        t.write(addr, 16, clip)

        def step(name, plan):
            R.run_keys(t, plan, log)
            out["steps"].append({"step": name, "clip": t.read(addr, 16), "x": t.read(R.X, 16)})
            t.shot(os.path.join(R.OUT, "blocks-%s-%s.png" % (kind, name)))

        step("poked", [("none", 2)])
        if kind == "shotctl":
            step("wait", [("none", 150)])
            return
        step("sword", [("w 3", 1), ("en", 1), ("B", 2), ("none", 40)])
        step("heavy", [("w 18", 1), ("en", 1), ("B", 2), ("none", 50)])
        step("soul", [("en", 1), ("UP+B", 2), ("none", 40)])
    finally:
        t.close()
        save(out, kind)


def save(out, kind):
    with open(os.path.join(R.OUT, "blocks-%s.json" % kind), "w") as f:
        json.dump(out, f)
    print(json.dumps(out))


if __name__ == "__main__":
    main(sys.argv[1])
