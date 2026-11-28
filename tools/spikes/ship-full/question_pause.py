#!/usr/bin/env python3
"""Spike (lane S of batch 16): START while the landing's question ("Swap characters?", src/aria/swap.c
aria_landing_frame) is up in 05-07, and again while the ship's touch asks it: does Aria's pause menu open over it
(gEwramData+0x64 = 6), and what is on the screen after the pause closes. The ship-garden image, New at the landing.

    python3 tools/spikes/ship-full/question_pause.py [soma|samus]   # -> build/ship-full/question-HERO/
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "..")))
import projconfig  # noqa: E402
from emu_checks import _common as C  # noqa: E402
from emu_checks import ship_garden as G  # noqa: E402

MENU, HOLD = 0x02000064, 0x0200042C


def snap(t):
    return {"menu": t.read(MENU, 8), "hold": t.read(HOLD, 32) & 1, "landing": t.read(G.LANDING, 8),
            "x": G.sx(t.read(G.PX, 16))}


def try_start(R, out, tag):
    t, p = R.t, R.p
    rec = {"before": snap(t)}
    p.press("START", 2, 50)
    rec["after_start"] = snap(t)
    t.shot(os.path.join(out, tag + "-1-start.png"))
    for _ in range(5):
        if t.read(MENU, 8) != 6:
            break
        p.press("B", 2, 40)
    p.run(30)
    rec["closed"] = snap(t)
    t.shot(os.path.join(out, tag + "-2-closed.png"))
    return rec


def main(argv):
    hero = argv[0] if argv else "soma"
    base = os.path.join(projconfig.BUILD, "ship-full")
    C.set_out(base)
    out = os.path.join(base, "question-" + hero)
    os.makedirs(out, exist_ok=True)
    R = G.Run("question-pause-" + hero, hero)
    t = R.start()
    res = {}
    try:
        R.landing()
        R.p.run(14)
        res["landing"] = try_start(R, out, "landing")
        R.answer("stay")
        R.p.run(40)
        res["touch_asked"] = R.touch()
        R.p.run(14)
        res["touch"] = try_start(R, out, "touch")
        R.answer("stay")
        R.p.run(30)
        t.shot(os.path.join(out, "3-answered.png"))
        res["end"] = snap(t)
    finally:
        t.close()
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main(sys.argv[1:])
