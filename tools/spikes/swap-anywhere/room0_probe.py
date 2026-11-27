#!/usr/bin/env python3
"""swap-anywhere spike (research only; docs/design/m15-swap-anywhere.md 8): a swap from Samus's pause in Main Deck
room 0 (the docking bay), away from the ship. The goal image of goal-mimic (the Samus playtest mode's starts: New as
Samus under the ship), her walk left, L, Swap: where Soma stands after the re-entry. Outputs under
build/swap-anywhere/room0/.

    python3 tools/spikes/swap-anywhere/room0_probe.py
"""
import json
import os
import sys

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from emu_checks import goal_station as G  # noqa: E402
from emu_checks.adventure_play import Session, choose, launch, wait_screen  # noqa: E402
from emu_checks.swap_menu import f_where, open_l, CURSOR_X  # noqa: E402
from emu_checks.heroes_play import SOMA_SWITCH  # noqa: E402
import sram_trace as T  # noqa: E402

OUT = os.path.join(ROOT, "build", "swap-anywhere", "room0")


def main():
    os.makedirs(OUT, exist_ok=True)
    img, info = G.image("swapany-room0")
    P = []
    s = Session(OUT, "S", img, info, b"\xff" * T.SRAM_SIZE, P)
    p = s.open()
    t = p.t
    wait_screen(p)
    choose(p, "A", "A", "UP")
    launch(p, "fusion", "New as Samus", P)
    p.fusion_playing(600)
    p.run(200)
    res = {"start": f_where(t)}
    p.keys("LEFT")
    p.run(90)
    p.keys("none")
    p.run(30)
    res["before"] = f_where(t)
    t.shot(os.path.join(OUT, "0-before.png"))
    res["dialog"] = open_l(p)
    p.press("LEFT", 2, 8)
    res["cx"] = t.read(CURSOR_X, 16)
    p.press("A", 2, 0)
    for i in range(400):
        p.run(1)
        if t.read(SOMA_SWITCH, 8) and t.read(0x03000BDE, 16) == 1 and t.read(0x03000BE0, 16) == 2:
            break
    p.run(60)
    res["after"] = f_where(t)
    t.shot(os.path.join(OUT, "1-after.png"))
    res["problems"] = P
    print(json.dumps(res))
    t.close()


if __name__ == "__main__":
    main()
