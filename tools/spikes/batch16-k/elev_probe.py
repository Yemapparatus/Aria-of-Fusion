#!/usr/bin/env python3
"""batch16-k spike (research only; lane K, R2 batch 16; the lead, 2026-11-27: "Major bug: I swapped characters mid
elevator ride and got stuck, so forbid that"). The station demo image (MARS demo, swap rule anywhere, Soma's New on the
station): a swap asked for during an elevator ride, and what follows. Prints, every 10 frames after the swap, the
hero, room, place, pose and sub-mode. Outputs under build/batch16-k/elev/<case>/.

    python3 tools/spikes/batch16-k/elev_probe.py samus-down-menu | samus-up-lr | soma-down-menu | soma-up-lr
"""
import json
import os
import sys

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from emu_checks import demo_world as W  # noqa: E402
from emu_checks import swap_menu as M  # noqa: E402
from emu_checks.adventure_play import MARS_DEMO_BASE, Session, choose, launch, wait_screen  # noqa: E402
from emu_checks.heroes_play import SOMA_SWITCH  # noqa: E402
import sram_trace as T  # noqa: E402

POSE_RIDE = 0x17
SUB = 0x03000BE0


def state(t):
    return {"soma": bool(t.read(SOMA_SWITCH, 8)), "room": [t.read(0x0300002C, 8), t.read(0x0300002D, 8)],
            "x": t.read(W.F_X, 16), "y": t.read(W.F_Y, 16), "pose": t.read(W.F_POSE, 8), "sub": t.read(SUB, 16)}


def main():
    case = sys.argv[1]
    hero, direction, how = case.split("-")
    out = os.path.join(ROOT, "build", "batch16-k", "elev", case)
    os.makedirs(out, exist_ok=True)
    img, info = M.image("anywhere", MARS_DEMO_BASE, soma_on_station=True)
    P, res = [], {"case": case}
    s = Session(out, "S", img, info, b"\xff" * T.SRAM_SIZE, P)
    p = s.open()
    t = p.t
    try:
        wait_screen(p)
        choose(p, "A", "A", "UP" if hero == "samus" else "DOWN")
        launch(p, "fusion", "New", P)
        if direction == "down":
            p.until(lambda r: t.read(W.F_POSE, 8) == POSE_RIDE, 200)
            p.run(20)
        else:
            W.ride_in(p, P, "ride in")
            p.run(30)
            res["platform"] = state(t)
            p.press("LEFT", 1, 20)                      # out of the facing pose, still over the platform
            res["standing"] = state(t)
            p.press("UP", 2, 0)
            p.until(lambda r: t.read(W.F_POSE, 8) == POSE_RIDE, 60)
            p.run(20)
        res["riding"] = state(t)
        if how == "menu":
            if hero == "samus":
                res["dialog"] = M.open_l(p)
                p.press("LEFT", 2, 8)
            else:
                res["menu"] = M.soma_menu_onto_swap(p)
            t.keys("A")
            p.run(3)
            t.keys("none")
        else:
            t.keys("L+R")
            p.run(70)
            t.keys("none")
        trail = []
        for k in range(60):
            p.run(10)
            trail.append(state(t))
            if k % 15 == 0:
                t.shot(os.path.join(out, "after-%03d.png" % (k * 10)))
        res["trail"] = trail
        # can the hero move? 60 frames of RIGHT, then of LEFT
        before = state(t)
        t.keys("RIGHT")
        p.run(60)
        t.keys("LEFT")
        p.run(60)
        t.keys("none")
        res["moved"] = [before, state(t)]
        t.shot(os.path.join(out, "end.png"))
    finally:
        r = s.close()
        res["session"] = {k: r.get(k) for k in ("frames", "violations")}
    res["problems"] = P
    print(json.dumps(res))


if __name__ == "__main__":
    main()
