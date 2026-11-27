#!/usr/bin/env python3
"""swap-anywhere spike (research only; the lead, 2026-11-26: "I had the same momentum bug occur when I warped to start").
The station (the MARS demo with rule anywhere), New as Soma: he walks left, his menu opens mid-step and Swap is chosen
(the live copy is stored while he moves), Samus comes in still; then START, L, LEFT, LEFT (Warp), A: MARS's warp to
start reloads the EWRAM copy of the file in use. Samus's place, pose and velocity are logged every frame from the A
until 300 frames later. Outputs under build/swap-anywhere/warp/.

    python3 tools/spikes/swap-anywhere/warp_probe.py [walk|still]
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


def f_where(t):
    return [t.read(W.F_X, 16), t.read(W.F_Y, 16), bool(t.read(SOMA_SWITCH, 8)), t.read(0x03000BDE, 16),
            t.read(0x03000BE0, 16), t.read(W.F_POSE, 8), t.read(0x0300125E, 16), t.read(0x03001260, 16)]


def main():
    move = sys.argv[1] if len(sys.argv) > 1 else "walk"
    out = os.path.join(ROOT, "build", "swap-anywhere", "warp", move)
    os.makedirs(out, exist_ok=True)
    img, info = M.image("anywhere", MARS_DEMO_BASE, soma_on_station=True)
    P = []
    s = Session(out, "S", img, info, b"\xff" * T.SRAM_SIZE, P)
    p = s.open()
    t = p.t
    log = []
    wait_screen(p)
    choose(p, "A", "A", "DOWN")
    launch(p, "fusion", "New as Soma", P)
    W.ride_in(p, P, "ride")
    p.run(30)
    k = "LEFT" if move == "walk" else "none"
    p.keys(k)
    p.run(20)
    log.append(["walking", f_where(t)])
    p.keys("START" if k == "none" else k + "+START")
    p.run(3)
    p.keys(k)
    p.run(60)
    p.keys("UP" if k == "none" else "UP+" + k)
    p.run(3)
    p.keys(k)
    p.run(12)
    p.keys("A" if k == "none" else "A+" + k)
    M.reentry(p, P, "Soma -> Samus", "fusion")
    log.append(["samus in", f_where(t)])
    p.run(60)
    log.append(["samus still", f_where(t)])
    p.press("START", 3, 90)
    p.press("L", 3, 60)
    p.press("LEFT", 3, 8)
    p.press("LEFT", 3, 8)
    log.append(["on warp", f_where(t)])
    p.keys("A")
    p.run(2)
    p.keys("none")
    for i in range(300):
        p.run(1)
        log.append([i, f_where(t)])
    t.shot(os.path.join(out, "end.png"))
    json.dump({"log": log, "problems": P}, open(os.path.join(out, "log.json"), "w"))
    prev = None
    for f, w in log:
        if w != prev:
            print(f, w)
        prev = w
    print("problems", P)
    t.close()


if __name__ == "__main__":
    main()
