#!/usr/bin/env python3
"""swap-anywhere spike (research only; the lead's 2026-11-23 report: "If I pause when actively walking, and then use
the swap feature, the character continues moving during the loading animation, phasing through walls"). The hero
walks (or runs, jumps), the pause opens mid-step with the direction still held, Swap is chosen, and the hero's place is
logged every frame from the choice until 120 frames after the incoming hero is in play. Outputs under
build/swap-anywhere/moving/.

    python3 tools/spikes/swap-anywhere/moving_probe.py castle|station [soma|samus] [hold|release] [walk|jump]
"""
import json
import os
import sys

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from emu_checks import demo_world as W  # noqa: E402
from emu_checks import swap_menu as M  # noqa: E402
from emu_checks.adventure_play import MARS_DEMO_BASE, Session, choose, launch, wait_screen  # noqa: E402
from emu_checks.heroes_play import HOOK, SOMA_SWITCH  # noqa: E402
import sram_trace as T  # noqa: E402


def a_where(t):
    return [W.a_x(t), t.read(0x020004E4 + 0x46, 16), t.read(HOOK, 32) == 0x56495331, t.read(0x02000064, 8)]


def f_where(t):
    return [t.read(W.F_X, 16), t.read(W.F_Y, 16), bool(t.read(SOMA_SWITCH, 8)), t.read(0x03000BDE, 16),
            t.read(0x03000BE0, 16), t.read(W.F_POSE, 8), t.read(0x0300125E, 16), t.read(0x03001260, 16)]


def main():
    world = sys.argv[1]
    first = sys.argv[2] if len(sys.argv) > 2 else ("soma" if world == "castle" else "samus")
    hold = (sys.argv[3] if len(sys.argv) > 3 else "hold") == "hold"
    move = sys.argv[4] if len(sys.argv) > 4 else "walk"
    tag = "-".join([world, first, "hold" if hold else "release", move])
    out = os.path.join(ROOT, "build", "swap-anywhere", "moving", tag)
    os.makedirs(out, exist_ok=True)
    if world == "castle":
        img, info = M.image("anywhere")
    else:
        img, info = M.image("anywhere", MARS_DEMO_BASE, soma_on_station=True)
    P = []
    s = Session(out, "S", img, info, b"\xff" * T.SRAM_SIZE, P)
    p = s.open()
    t = p.t
    where = a_where if world == "castle" else f_where
    wait_screen(p)
    if world == "castle":
        choose(p, "A", "A", "DOWN")
        launch(p, "aria", "New as Soma", P)
        p.aria_ctl(300)
        p.run(200)
        if first == "samus":                      # to Samus first, standing
            M.aria_menu_onto_swap(p)
            M.press_a_swap(p, P, "to samus", "aria")
        d = "LEFT"
    else:
        choose(p, "A", "A", "UP" if first == "samus" else "DOWN")
        launch(p, "fusion", "New", P)
        W.ride_in(p, P, "ride")
        p.run(30)
        d = "LEFT"
    log = []
    key = d + ("+A" if move == "jump" else "")
    if move.startswith("run"):
        p.keys(d)
        p.run(90)                               # her full speed
    p.keys(d)
    p.run(20)
    if move == "jump":
        p.keys(key)
        p.run(6)
    if move == "slide":                       # Soma's slide (DOWN + A), the pause mid-slide
        p.keys("DOWN+A")
        p.run(4)
        key = "DOWN"
    log.append(["walking", where(t)])
    k = (key if hold else "none")
    # the pause, mid-step, the direction held
    p.keys(key + "+START" if hold else "START")
    p.run(3)
    p.keys(k)
    p.run(60)
    log.append(["paused", where(t)])
    if world == "castle" or first == "soma":
        p.keys(("UP+" + k) if hold else "UP")
        p.run(3)
        p.keys(k)
        p.run(12)
    else:
        p.keys(("L+" + k) if hold else "L")
        p.run(3)
        p.keys(k)
        p.run(60)
        p.keys(("LEFT+" + k) if hold and k != "LEFT" else "LEFT")
        p.run(3)
        p.keys(k)
        p.run(8)
        if move.endswith("warp"):                 # on to Warp (the dialogue's first answer)
            p.keys("LEFT")
            p.run(3)
            p.keys(k)
            p.run(8)
    log.append(["on swap", where(t)])
    p.keys(("A+" + k) if hold and "A" not in k else "A")
    p.run(2)
    p.keys(k)
    for i in range(400):
        p.run(1)
        log.append([i, where(t)])
    p.keys("none")
    p.run(60)
    log.append(["end", where(t)])
    t.shot(os.path.join(out, "end.png"))
    json.dump(log, open(os.path.join(out, "log.json"), "w"))
    # print the changes only
    prev = None
    for f, w in log:
        if w != prev:
            print(f, w)
        prev = w
    t.close()


if __name__ == "__main__":
    main()
