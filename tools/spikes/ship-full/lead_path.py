#!/usr/bin/env python3
"""Spike (lane S of batch 16, the lead's second report, 2026-11-27: "Soma can still move and do inputs during Hammer's
custom dialogue. This still totally messes up on screen graphics if you pause and unpause during this"). The lead's
path: seed 1's release image and the landing's save made by lane I3's finale.py flight (Continue in 05-07), then
Hammer: per frame while his boxes are up, the hero's place, the hold (gEwramData+0x42C bit 0), the pause bits
(gEwramData+0xA074), the in-game menu byte, the dialogue's state, Hammer's scene state, our ship's phase and the
landing's question state. Keys: LEFT, RIGHT, B, A (jump? or next page), START, START.

    python3 tools/spikes/ship-full/lead_path.py IMAGE LANDING.sav OUT_DIR [plan]
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "..")))
import sram_trace as T  # noqa: E402
from emu_checks import adventure_play as AP  # noqa: E402
from emu_checks import hammer_garden as HG  # noqa: E402
from emu_checks import ship_garden as G  # noqa: E402

HOLD, A074, MENU, TEXT_STATE = 0x0200042C, 0x0200A074, 0x02000064, 0x02000414


def snap(t, i=None, k=None):
    hs = HG.hammers(t)
    return {"i": i, "k": k, "x": G.sx(t.read(G.PX, 16)), "y": G.sx(t.read(G.PY, 16)), "hold": t.read(HOLD, 32) & 0x221,
            "a074": t.read(A074, 8) & 3, "menu": t.read(MENU, 8), "text": t.read(TEXT_STATE, 8) & 0xF,
            "ham": hs[0][1] if hs else None, "phase": t.read(G.ST + 2, 8), "landing": t.read(G.LANDING, 8),
            "player_input": t.read(0x0200001C, 16)}


def main(argv):
    img, sav, out = argv[:3]
    plan = argv[3] if len(argv) > 3 else "walk"
    os.makedirs(out, exist_ok=True)
    t = T.Tracer(img, os.path.join(out, "tmp"), timeout=170)
    p = AP.Play(t, [])
    rows = []
    try:
        t.sram_load(open(sav, "rb").read())
        t.cmd("reset")
        AP.wait_screen(p)
        AP.choose(p, "A")
        AP.launch(p, "aria", "Continue", [])
        p.run(60)
        rows.append(dict(snap(t), what="continued"))
        t.shot(os.path.join(out, "0-continued.png"))
        # to Hammer
        p.keys("LEFT")
        last, still = None, 0
        for i in range(400):
            p.run(1)
            x = G.sx(t.read(G.PX, 16))
            if x <= HG.HAMMER_X + 16:
                break
            still = still + 1 if x == last else 0
            last = x
            if still > 6:
                p.keys("LEFT+A")
                p.run(4)
                p.keys("LEFT")
                still = 0
        p.keys("none")
        p.run(20)
        rows.append(dict(snap(t), what="beside him", hammers=HG.hammers(t)))
        t.cmd("watch 0x0200042C 0x02000430 %s" % os.path.abspath(os.path.join(out, "watch-42c.txt")))
        p.press("UP", 2, 0)
        seq = (["none"] * 20 + ["LEFT"] * 20 + ["none"] * 5 + ["RIGHT"] * 20 + ["B", "B", "none", "none"] * 5
               + ["DOWN+B"] * 4 + ["none"] * 10 + ["START", "START"] + ["none"] * 40 + ["START", "START"]
               + ["none"] * 40 + ["LEFT"] * 20 + ["A", "A"] + ["none"] * 30 + ["LEFT"] * 20 + ["A", "A"]
               + ["none"] * 30 + ["RIGHT"] * 20 + ["A", "A"] + ["none"] * 60)
        shots = {45: "1-after-left", 70: "2-after-right", 100: "3-after-b", 112: "4-start", 154: "5-start-again",
                 196: "6-page2-left", 230: "7-after-a"}
        for i, k in enumerate(seq):
            t.keys(k)
            p.run(1)
            s = snap(t, i, k)
            rows.append(s)
            if i in shots:
                t.shot(os.path.join(out, shots[i] + ".png"))
            if i == 30:
                t.cmd("watch off")
        t.keys("none")
        p.run(30)
        t.shot(os.path.join(out, "8-end.png"))
        rows.append(dict(snap(t), what="end"))
    finally:
        t.close()
    with open(os.path.join(out, "rows.json"), "w") as f:
        json.dump(rows, f)
    last = None
    for r in rows:
        key = tuple(r.get(n) for n in ("x", "y", "hold", "a074", "menu", "text", "ham", "phase", "landing"))
        if key != last:
            print(json.dumps(r))
            last = key


if __name__ == "__main__":
    main(sys.argv[1:])
